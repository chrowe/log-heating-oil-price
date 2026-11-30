// The price chart's date range (issue #26): {start, end}, both UTC-midnight
// Dates like the price data. The brush, the Start and End inputs, the preset
// buttons, the URL (?start=YYYY-MM-DD&end=YYYY-MM-DD) and localStorage all go
// through these functions, so the rules live in one place.
//
// `full` is the whole data range, {start: first price date, end: latest price
// date}. A range always has start < end and lies inside `full`.
//
// When an end of the range is the same as the data's end, it is left out of
// the URL and saved range. That way "everything since 2025-01-01" keeps
// showing new prices on later days, instead of stopping at the day it was saved.

const DAY_MS = 24 * 60 * 60 * 1000;
const isoDate = /^\d{4}-\d{2}-\d{2}$/;

// "YYYY-MM-DD" to a UTC-midnight Date, or null if it isn't a real date.
// Checking the round trip rejects dates like 2025-02-30, which Date would
// quietly roll over into March.
export function parseDay(value) {
  if (typeof value !== "string" || !isoDate.test(value)) return null;
  const date = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(+date) && formatDay(date) === value ? date : null;
}

// A Date to "YYYY-MM-DD", in UTC so it isn't a day early in US time zones.
export function formatDay(date) {
  return date.toISOString().slice(0, 10);
}

// The nearest UTC midnight. A brush edge lands anywhere in a day.
export function roundToDay(date) {
  return new Date(Math.round(+date / DAY_MS) * DAY_MS);
}

const sameDay = (a, b) => +a === +b;
const clampDate = (date, full) => new Date(Math.min(Math.max(+date, +full.start), +full.end));

// The range if it is usable as given (inside the data, start before end),
// otherwise null. Used for the Start and End inputs: while someone is typing
// a year, the input briefly holds dates like 0002-01-01, and those should be
// ignored rather than snapped to the first price date under their cursor.
export function validRange(range, full) {
  if (!range?.start || !range?.end) return null;
  const {start, end} = range;
  if (Number.isNaN(+start) || Number.isNaN(+end)) return null;
  if (start < full.start || end > full.end || start >= end) return null;
  return {start, end};
}

// The range moved inside the data, or null if nothing is left of it (for
// example, both dates after the latest price). Used for links and the saved
// range, which may be older than the data or edited by hand.
export function clampRange(range, full) {
  if (!range?.start || !range?.end) return null;
  return validRange({start: clampDate(range.start, full), end: clampDate(range.end, full)}, full);
}

// Read a range from a query string ("?start=...&end=...") or URLSearchParams.
// A missing or invalid date means that end of the data. Returns null when
// neither date is valid, so the caller falls back to the next source, and also
// when the dates leave no range (start not before end, after clamping).
export function rangeFromParams(search, full) {
  const params = new URLSearchParams(search ?? "");
  const start = parseDay(params.get("start"));
  const end = parseDay(params.get("end"));
  if (!start && !end) return null;
  return clampRange({start: start ?? full.start, end: end ?? full.end}, full);
}

// The query string for a range, without the "?": only the ends that differ
// from the data's ends. The full range gives "".
export function rangeToParams(range, full) {
  const params = new URLSearchParams();
  if (!sameDay(range.start, full.start)) params.set("start", formatDay(range.start));
  if (!sameDay(range.end, full.end)) params.set("end", formatDay(range.end));
  return params.toString();
}

// The page's query string with start and end replaced by this range's, and
// any other parameters left alone. Returns "" or "?...".
export function searchWithRange(search, range, full) {
  const params = new URLSearchParams(search ?? "");
  params.delete("start");
  params.delete("end");
  for (const [key, value] of new URLSearchParams(rangeToParams(range, full))) params.set(key, value);
  const text = params.toString();
  return text === "" ? "" : `?${text}`;
}

// Which range to show when the page loads: a link's range first, then the
// range saved in this browser (stored as a query string, like the link), then
// everything. `source` says which one won, for checking.
export function initialRange(search, saved, full) {
  const fromUrl = rangeFromParams(search, full);
  if (fromUrl) return {range: fromUrl, source: "url"};
  const fromSaved = rangeFromParams(saved, full);
  if (fromSaved) return {range: fromSaved, source: "saved"};
  return {range: {start: full.start, end: full.end}, source: "full"};
}

// The same day `months` months earlier or later, in UTC. Days that don't exist
// in the target month go to its last day (Mar 31 minus a month is Feb 28 or 29).
export function addUTCMonths(date, months) {
  const target = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth() + months, 1));
  const lastDay = new Date(Date.UTC(target.getUTCFullYear(), target.getUTCMonth() + 1, 0)).getUTCDate();
  target.setUTCDate(Math.min(date.getUTCDate(), lastDay));
  return target;
}

// The preset buttons, counted back from the latest price date. "All" is also
// the reset: it is the full range, so it clears the dates from the URL.
export const presets = ["1M", "3M", "1Y", "All"];
const presetMonths = {"1M": 1, "3M": 3, "1Y": 12};

export function presetRange(name, full) {
  if (name === "All") return {start: full.start, end: full.end};
  const months = presetMonths[name];
  if (months === undefined) throw new Error(`Unknown preset: ${name}`);
  return clampRange({start: addUTCMonths(full.end, -months), end: full.end}, full);
}

// A brush selection [x0, x1] in pixels to a range, using the chart's x scale
// `invert`. Edges are rounded to whole days. Returns null for a selection
// narrower than a day, which is more likely a slip than a choice.
export function brushToRange([x0, x1], invert, full) {
  return clampRange({start: roundToDay(invert(x0)), end: roundToDay(invert(x1))}, full);
}

// Ranges are equal when both ends are the same day.
export function sameRange(a, b) {
  return sameDay(a.start, b.start) && sameDay(a.end, b.end);
}

// The preset whose range matches `range` ("All" at the full range), or null
// after a drag or typed dates that match none. With less data than a preset,
// that preset and "All" are the same range; "All" wins.
export function activePreset(range, full) {
  if (sameRange(range, full)) return "All";
  return presets.find(name => {
    const preset = presetRange(name, full);
    return preset !== null && sameRange(preset, range);
  }) ?? null;
}
