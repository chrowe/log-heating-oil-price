import assert from "node:assert/strict";
import {test} from "node:test";
import {
  activePreset, addUTCMonths, brushToRange, clampRange, formatDay, initialRange, parseDay, presetRange,
  rangeFromParams, rangeToParams, roundToDay, sameRange, searchWithRange, validRange
} from "../docs/range.js";

const day = s => new Date(`${s}T00:00:00Z`);
const iso = r => r && [formatDay(r.start), formatDay(r.end)];
const full = {start: day("2022-01-10"), end: day("2026-11-28")};

test("parseDay reads YYYY-MM-DD as UTC midnight and rejects anything else", () => {
  assert.equal(+parseDay("2025-03-01"), Date.UTC(2025, 2, 1));
  for (const bad of ["2025-02-30", "2025-13-01", "2025-3-1", "20250301", "", " 2025-03-01", "2025-03-01T05:00", null, undefined]) {
    assert.equal(parseDay(bad), null, String(bad));
  }
});

test("formatDay uses UTC, so the date doesn't move in US time zones", () => {
  // 2025-03-01 00:00 UTC is still Feb 28 in New York; the day must stay Mar 1.
  assert.equal(formatDay(day("2025-03-01")), "2025-03-01");
  assert.equal(formatDay(parseDay("2025-12-31")), "2025-12-31");
});

test("roundToDay goes to the nearest UTC midnight", () => {
  assert.equal(formatDay(roundToDay(new Date("2025-03-01T11:59:00Z"))), "2025-03-01");
  assert.equal(formatDay(roundToDay(new Date("2025-03-01T12:01:00Z"))), "2025-03-02");
});

test("validRange keeps ranges inside the data with start before end", () => {
  assert.deepEqual(iso(validRange({start: day("2024-01-01"), end: day("2024-06-01")}, full)), ["2024-01-01", "2024-06-01"]);
  assert.deepEqual(iso(validRange(full, full)), ["2022-01-10", "2026-11-28"]);
});

test("validRange rejects half-typed, reversed, empty and out-of-range dates", () => {
  assert.equal(validRange({start: day("0002-01-01"), end: full.end}, full), null);
  assert.equal(validRange({start: day("2024-06-01"), end: day("2024-01-01")}, full), null);
  assert.equal(validRange({start: day("2024-06-01"), end: day("2024-06-01")}, full), null);
  assert.equal(validRange({start: null, end: full.end}, full), null);
  assert.equal(validRange({start: new Date(NaN), end: full.end}, full), null);
  assert.equal(validRange({start: full.start, end: day("2026-11-29")}, full), null);
});

test("clampRange moves dates inside the data, or gives null if nothing is left", () => {
  assert.deepEqual(iso(clampRange({start: day("2020-01-01"), end: day("2030-01-01")}, full)), ["2022-01-10", "2026-11-28"]);
  assert.deepEqual(iso(clampRange({start: day("2025-01-01"), end: day("2030-01-01")}, full)), ["2025-01-01", "2026-11-28"]);
  assert.equal(clampRange({start: day("2027-01-01"), end: day("2028-01-01")}, full), null);
  assert.equal(clampRange({start: day("2025-06-01"), end: day("2025-01-01")}, full), null);
});

test("rangeFromParams reads start and end; a missing end means the end of the data", () => {
  assert.deepEqual(iso(rangeFromParams("?start=2025-01-01&end=2026-03-31", full)), ["2025-01-01", "2026-03-31"]);
  assert.deepEqual(iso(rangeFromParams("start=2025-01-01", full)), ["2025-01-01", "2026-11-28"]);
  assert.deepEqual(iso(rangeFromParams(new URLSearchParams("end=2024-01-01"), full)), ["2022-01-10", "2024-01-01"]);
});

test("rangeFromParams ignores bad dates and clamps out-of-range ones", () => {
  assert.equal(rangeFromParams("", full), null);
  assert.equal(rangeFromParams(null, full), null);
  assert.equal(rangeFromParams("?start=nope&end=2025-02-30", full), null);
  // One bad date is dropped; the other is still used.
  assert.deepEqual(iso(rangeFromParams("?start=2025-01-01&end=nope", full)), ["2025-01-01", "2026-11-28"]);
  assert.deepEqual(iso(rangeFromParams("?start=1999-01-01&end=2030-01-01", full)), ["2022-01-10", "2026-11-28"]);
  // Nothing left after clamping, or reversed: not usable.
  assert.equal(rangeFromParams("?start=2027-01-01", full), null);
  assert.equal(rangeFromParams("?start=2025-06-01&end=2025-01-01", full), null);
});

test("rangeToParams leaves out ends that match the data, so open ranges keep up with new prices", () => {
  assert.equal(rangeToParams(full, full), "");
  assert.equal(rangeToParams({start: day("2025-01-01"), end: full.end}, full), "start=2025-01-01");
  assert.equal(rangeToParams({start: day("2025-01-01"), end: day("2026-03-31")}, full), "start=2025-01-01&end=2026-03-31");
  // Saved yesterday as "since 2025-01-01": today it reaches the new latest date.
  const tomorrow = {start: full.start, end: day("2026-11-29")};
  assert.deepEqual(iso(rangeFromParams("start=2025-01-01", tomorrow)), ["2025-01-01", "2026-11-29"]);
});

test("searchWithRange replaces start and end but keeps other parameters", () => {
  const range = {start: day("2025-01-01"), end: day("2026-03-31")};
  assert.equal(searchWithRange("?foo=1&start=2020-01-01", range, full), "?foo=1&start=2025-01-01&end=2026-03-31");
  assert.equal(searchWithRange("?start=2025-01-01", full, full), "");
  assert.equal(searchWithRange("?foo=1&end=2025-01-01", full, full), "?foo=1");
  assert.equal(searchWithRange("", range, full), "?start=2025-01-01&end=2026-03-31");
});

test("initialRange: the link wins, then the saved range, then everything", () => {
  const url = "?start=2025-01-01&end=2025-06-01";
  const saved = "start=2024-01-01";
  assert.deepEqual(initialRange(url, saved, full).source, "url");
  assert.deepEqual(iso(initialRange(url, saved, full).range), ["2025-01-01", "2025-06-01"]);
  assert.deepEqual(initialRange("", saved, full).source, "saved");
  assert.deepEqual(iso(initialRange("", saved, full).range), ["2024-01-01", "2026-11-28"]);
  // A bad link falls back to the saved range.
  assert.deepEqual(initialRange("?start=garbage", saved, full).source, "saved");
  assert.deepEqual(initialRange("", null, full).source, "full");
  assert.deepEqual(initialRange("", "", full).source, "full");
  assert.deepEqual(iso(initialRange("?other=1", "start=2030-01-01", full).range), ["2022-01-10", "2026-11-28"]);
});

test("addUTCMonths keeps the day, or uses the month's last day", () => {
  assert.equal(formatDay(addUTCMonths(day("2026-11-28"), -1)), "2026-10-28");
  assert.equal(formatDay(addUTCMonths(day("2026-03-31"), -1)), "2026-02-28");
  assert.equal(formatDay(addUTCMonths(day("2024-03-31"), -1)), "2024-02-29");
  assert.equal(formatDay(addUTCMonths(day("2024-02-29"), -12)), "2023-02-28");
  assert.equal(formatDay(addUTCMonths(day("2026-01-15"), -3)), "2025-10-15");
});

test("presets count back from the latest price date", () => {
  assert.deepEqual(iso(presetRange("1M", full)), ["2026-10-28", "2026-11-28"]);
  assert.deepEqual(iso(presetRange("3M", full)), ["2026-08-28", "2026-11-28"]);
  assert.deepEqual(iso(presetRange("1Y", full)), ["2025-11-28", "2026-11-28"]);
  assert.deepEqual(iso(presetRange("All", full)), ["2022-01-10", "2026-11-28"]);
  // Less data than the preset: start at the first price.
  const short = {start: day("2026-11-01"), end: day("2026-11-28")};
  assert.deepEqual(iso(presetRange("3M", short)), ["2026-11-01", "2026-11-28"]);
  assert.throws(() => presetRange("2W", full));
});

test("brushToRange turns pixels into whole days inside the data", () => {
  // A fake x scale: pixel 0 is full.start, one pixel per hour.
  const invert = px => new Date(+full.start + px * 3600e3);
  assert.deepEqual(iso(brushToRange([24 * 10 + 3, 24 * 40 - 3], invert, full)), ["2022-01-20", "2022-02-19"]);
  // Narrower than a day rounds to one day: no range.
  assert.equal(brushToRange([24 * 10 + 1, 24 * 10 + 5], invert, full), null);
  // Past the ends of the data: clamped.
  assert.deepEqual(iso(brushToRange([-100, 24 * 5], invert, full)), ["2022-01-10", "2022-01-15"]);
});

test("sameRange compares days", () => {
  assert.equal(sameRange(full, {start: day("2022-01-10"), end: day("2026-11-28")}), true);
  assert.equal(sameRange(full, {start: day("2022-01-11"), end: day("2026-11-28")}), false);
});

test("activePreset names the preset that matches the range, else null", () => {
  assert.equal(activePreset(full, full), "All");
  assert.equal(activePreset(presetRange("3M", full), full), "3M");
  assert.equal(activePreset({start: day("2026-01-01"), end: day("2026-02-01")}, full), null);
  // Less data than three months: 3M is the same as All, and All wins.
  const short = {start: day("2026-11-01"), end: day("2026-11-28")};
  assert.equal(activePreset(short, short), "All");
});
