// Which months are usually cheapest? (issue #34)
//
// Each day's price is shown relative to its heating season's average (+8%
// means 8% above that season's average), not in dollars, so the 2022 and 2026
// spikes don't swamp the month-to-month pattern.
//
// Rows are {date, price} with dates as UTC-midnight Dates, as the page parses them.

import {onePerDay} from "./percentile.js";

// Months in heating season order, July to June, for the x axis. Calendar order
// (Jan..Dec) would split one winter across both ends of the chart.
export const SEASON_MONTHS = ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun"];

// Seasons with fewer priced days than this are left out: before 2022–23 there
// are only a handful of prices a year, too few for a fair season average.
export const MIN_SEASON_DAYS = 30;

// A heating season runs July 1 to June 30 and is named by the year it starts
// in: 2025-07-01 through 2026-06-30 is 2025. Uses UTC, like the page's dates.
// (Kept here rather than shared, so this module stands on its own.)
export function seasonStartYear(date) {
  const year = date.getUTCFullYear();
  return date.getUTCMonth() >= 6 ? year : year - 1;
}

// "2025–26" for the season starting in 2025.
export function seasonLabel(startYear) {
  return `${startYear}–${String((startYear + 1) % 100).padStart(2, "0")}`;
}

// Full month names, for the chart's tooltip and the cheapest month card.
export const fullMonth = {Jul: "July", Aug: "August", Sep: "September", Oct: "October", Nov: "November", Dec: "December", Jan: "January", Feb: "February", Mar: "March", Apr: "April", May: "May", Jun: "June"};

// The seasons used, as text: "2022–23 to 2024–25", one label, or "no
// complete seasons yet". Takes relativeToSeason's `seasons`.
export function seasonSpan(seasons) {
  if (seasons.length === 0) return "no complete seasons yet";
  if (seasons.length === 1) return seasons[0].label;
  return `${seasons[0].label} to ${seasons[seasons.length - 1].label}`;
}

// The month's short name, e.g. "Jan", in UTC.
export function monthName(date) {
  return SEASON_MONTHS[(date.getUTCMonth() + 6) % 12];
}

// One row per priced day, with `relative` = price / season average - 1, for
// the seasons that are complete and have at least minDays priced days.
//
// A season is complete once the data reaches its last day (June 30). The
// season still under way is left out, because its average so far only covers
// the cheaper summer and autumn months, which would make every month look
// expensive relative to it.
//
// The average is over the priced days, at full precision (issue #18).
// Returns {rows, seasons}, where seasons lists each season used with its
// label, priced days and average price, oldest first.
export function relativeToSeason(rows, {minDays = MIN_SEASON_DAYS} = {}) {
  const days = onePerDay(rows).filter(d => Number.isFinite(d.price));
  if (days.length === 0) return {rows: [], seasons: []};
  const latest = days.reduce((a, b) => (b.date > a.date ? b : a)).date;

  const bySeason = new Map();
  for (const d of days) {
    const start = seasonStartYear(d.date);
    if (!bySeason.has(start)) bySeason.set(start, []);
    bySeason.get(start).push(d);
  }

  const out = [];
  const seasons = [];
  for (const start of [...bySeason.keys()].sort((a, b) => a - b)) {
    const seasonDays = bySeason.get(start);
    const lastDay = new Date(Date.UTC(start + 1, 5, 30));
    if (latest < lastDay || seasonDays.length < minDays) continue;
    const average = seasonDays.reduce((sum, d) => sum + d.price, 0) / seasonDays.length;
    const label = seasonLabel(start);
    seasons.push({start, label, days: seasonDays.length, average});
    for (const d of seasonDays) {
      out.push({date: d.date, price: d.price, season: label, month: monthName(d.date), relative: d.price / average - 1});
    }
  }
  out.sort((a, b) => a.date - b.date);
  return {rows: out, seasons};
}

// The value at quantile p of sorted numbers, interpolating between neighbours
// (the same method as d3.quantile, which Plot's box plot uses).
function quantileSorted(sorted, p) {
  const i = (sorted.length - 1) * p;
  const lo = Math.floor(i);
  const hi = Math.min(lo + 1, sorted.length - 1);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (i - lo);
}

// For the "cheapest month" card and the chart's tooltip: each month's median,
// lower and upper quartile (the middle half), and lowest and highest value of
// `relative`, in July–June order, plus the month with the lowest median.
// Months with no rows are left out. Returns
// {months: [{month, median, q1, q3, min, max, days}], cheapest} (cheapest is
// null when there are no rows).
export function monthSummary(rows) {
  const byMonth = new Map(SEASON_MONTHS.map(m => [m, []]));
  for (const d of rows) byMonth.get(d.month)?.push(d.relative);
  const months = SEASON_MONTHS
    .filter(m => byMonth.get(m).length > 0)
    .map(m => {
      const values = byMonth.get(m).sort((a, b) => a - b);
      return {month: m, median: quantileSorted(values, 0.5), q1: quantileSorted(values, 0.25), q3: quantileSorted(values, 0.75), min: values[0], max: values[values.length - 1], days: values.length};
    });
  const cheapest = months.length === 0 ? null : months.reduce((a, b) => (b.median < a.median ? b : a));
  return {months, cheapest};
}
