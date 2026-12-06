// The combined price chart on Overview (issue #86): Irving's daily price, its
// 30-day average and min–max band, EIA's weekly Vermont and New England
// averages and every other dealer, each with an on/off toggle, and one tooltip
// that reads every line that's on at the hovered date.
//
// This module holds the rules the page needs: which lines there are, what
// each line's value is on a given day, the tooltip's text, and how the
// toggles are kept in the link (?hide=vt,ne) and in this browser.
//
// Dates are UTC-midnight Dates, as components/data.js parses them.

import {onePerDay} from "./percentile.js";

const DAY_MS = 24 * 60 * 60 * 1000;

// Short keys for the link. Dealers not listed here get a key made from their
// name (see dealerKey), so a new dealer still gets a line.
const KNOWN_DEALER_KEYS = {
  "Energy Co-op of Vermont": "coop",
  "Trono Fuels": "trono"
};

// Short names for the tooltip, so it stays narrow on a phone. The checkboxes
// keep the full names.
const KNOWN_DEALER_SHORT = {
  "Energy Co-op of Vermont": "Co-op",
  "Trono Fuels": "Trono"
};

// Each line's colour is a CSS variable set in index.md's <style>, with light
// and dark values, so a line keeps its colour when others are turned off.
// Dealers without their own variable take the next of the spare colours.
const KNOWN_DEALER_COLORS = {
  "Energy Co-op of Vermont": "var(--line-coop)",
  "Trono Fuels": "var(--line-trono)"
};
const SPARE_COLORS = ["#9887ef", "#e76624", "#eb6263"];

// "Energy Co-op of Vermont" -> "coop"; anything else -> a slug of its label.
export function dealerKey(label) {
  return KNOWN_DEALER_KEYS[label] ?? label.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

// The chart's lines, in toggle and tooltip order. `dealers` is dealerSeries()
// output. Irving is left out of the dealers, since it's the main line (it's
// listed in both zips at the same price). If Irving's price ever differs
// between zips, dealerSeries splits it into "Irving Oil (zip)" series, and
// those are kept as dealer lines.
export function chartLines(dealers) {
  const dealerLabels = [...new Set(dealers.map(d => d.label))]
    .filter(label => label !== "Irving Oil")
    .sort((a, b) => a.localeCompare(b));
  return [
    {key: "irving", label: "Irving (Eastrise)", short: "Irving", kind: "irving", color: "var(--line-irving)"},
    {key: "avg", label: "30-day average and range", short: "30-day avg", kind: "avg", color: "var(--line-avg)"},
    {key: "vt", label: "EIA Vermont", short: "EIA VT", kind: "eia", area: "Vermont", color: "var(--line-vt)"},
    {key: "ne", label: "EIA New England", short: "EIA NE", kind: "eia", area: "New England", color: "var(--line-ne)"},
    ...dealerLabels.map((label, i) => ({
      key: dealerKey(label), label, short: KNOWN_DEALER_SHORT[label] ?? label, kind: "dealer", dealer: label,
      color: KNOWN_DEALER_COLORS[label] ?? SPARE_COLORS[i % SPARE_COLORS.length]
    }))
  ];
}

// One row per day from `start` to `end`, with each line's value that day:
// {date, values: {irving, avg, vt, ne, <dealer keys>}}. A value is null when
// the line has none that day.
//   irving: {price}
//   avg:    {price, min, max}, over the day and the 29 before it, from the
//           days that have a price (the same rule as the old Plot.window
//           version, issue #33). Null when none of the 30 days has one.
//   eia:    {price, week}: the survey week in effect, the latest week that
//           started on or before the day and less than 7 days before it. So a
//           day in summer, when EIA doesn't survey, has none.
//   dealer: {price, gallons}: that day's quote.
export function dailyValues({oil, eia, dealers, lines, start, end}) {
  const irving = new Map(onePerDay(oil).map(d => [+d.date, d.price]));
  const eiaByArea = new Map();
  for (const line of lines.filter(l => l.kind === "eia")) {
    eiaByArea.set(line.key, eia.filter(d => d.area === line.area && Number.isFinite(d.price)).sort((a, b) => a.date - b.date));
  }
  const dealerQuotes = new Map();
  for (const d of dealers) {
    if (Number.isFinite(d.price)) dealerQuotes.set(`${d.label}|${+d.date}`, d);
  }

  const rows = [];
  const eiaCursor = new Map([...eiaByArea.keys()].map(k => [k, -1]));
  for (let t = +start; t <= +end; t += DAY_MS) {
    const values = {};
    for (const line of lines) {
      if (line.kind === "irving") {
        values[line.key] = irving.has(t) ? {price: irving.get(t)} : null;
      } else if (line.kind === "avg") {
        const prices = [];
        for (let u = t - 29 * DAY_MS; u <= t; u += DAY_MS) if (irving.has(u)) prices.push(irving.get(u));
        values[line.key] = prices.length === 0 ? null : {
          price: prices.reduce((a, b) => a + b, 0) / prices.length,
          min: Math.min(...prices),
          max: Math.max(...prices)
        };
      } else if (line.kind === "eia") {
        const weeks = eiaByArea.get(line.key);
        let i = eiaCursor.get(line.key);
        while (i + 1 < weeks.length && +weeks[i + 1].date <= t) i++;
        eiaCursor.set(line.key, i);
        const week = weeks[i];
        values[line.key] = week && t - week.date < 7 * DAY_MS ? {price: week.price, week: week.date} : null;
      } else if (line.kind === "dealer") {
        const quote = dealerQuotes.get(`${line.dealer}|${t}`);
        values[line.key] = quote ? {price: quote.price, gallons: quote.gallons} : null;
      }
    }
    rows.push({date: new Date(t), values});
  }
  return rows;
}

// One tooltip row for one line on one day: {label, value, detail}. label is
// the line's short name, value the price ("no price" when the line has none
// that day) and detail a short muted note under it, or "":
//   avg:    the 30-day range, "$4.71–$5.62"
//   eia:    the survey week, "wk of Nov 16"
//   dealer: the gallons, only when they aren't 300 like Irving's ("125 gal")
export function tooltipEntry(row, line, {formatPrice, formatWeek, shortGallons}) {
  const v = row.values[line.key];
  const entry = {label: line.short ?? line.label, value: "no price", detail: ""};
  if (!v) return entry;
  entry.value = formatPrice(v.price);
  if (line.kind === "avg") entry.detail = `${formatPrice(v.min)}–${formatPrice(v.max)}`;
  if (line.kind === "eia") entry.detail = `wk of ${formatWeek(v.week)}`;
  if (line.kind === "dealer" && !/^300\b/.test(String(v.gallons))) entry.detail = shortGallons(v.gallons);
  return entry;
}

// The tooltip's rows for one day, one per line that's on, in the order of
// `lines`, each with its line's key and colour for the swatch.
export function tooltipRows(row, lines, shownKeys, formats) {
  const shown = new Set(shownKeys);
  return lines.filter(line => shown.has(line.key)).map(line => ({
    key: line.key, kind: line.kind, color: line.color, ...tooltipEntry(row, line, formats)
  }));
}

// --- The toggles in the link and in this browser ---
//
// Every line is on by default (Chris, 2026-12-06), so the link lists the lines
// that are turned off: ?hide=vt,ne. With everything on there's no hide
// parameter at all. Listing what's off, not what's on, means a dealer that
// joins the program later shows up in old links and saved views.

// The hidden keys in a query string, or null when it has no hide parameter.
// Keys that aren't lines (an old dealer, a typo) are dropped.
export function hiddenFromParams(search, keys) {
  const params = new URLSearchParams(search ?? "");
  if (!params.has("hide")) return null;
  const known = new Set(keys);
  return params.get("hide").split(",").filter(key => known.has(key));
}

// Which lines are on when the page loads: the link's first, then this
// browser's saved choice (stored as a query string, like the date range),
// then all of them. Returns the shown keys in line order.
export function initialShown(search, saved, keys) {
  const hidden = hiddenFromParams(search, keys) ?? hiddenFromParams(saved, keys) ?? [];
  return keys.filter(key => !hidden.includes(key));
}

// The page's query string with hide set for these shown keys (or removed when
// every line is on), and any other parameters, like start and end, left
// alone. Returns "" or "?...".
export function searchWithShown(search, shownKeys, keys) {
  const params = new URLSearchParams(search ?? "");
  const shown = new Set(shownKeys);
  const hidden = keys.filter(key => !shown.has(key));
  params.delete("hide");
  if (hidden.length > 0) params.set("hide", hidden.join(","));
  // Keep the commas readable in the link.
  const text = params.toString().replace(/%2C/g, ",");
  return text === "" ? "" : `?${text}`;
}
