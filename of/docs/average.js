// Daily rows for the 30-day average and min–max band on the price chart (issue #33).
//
// Plot's window transform counts rows, not days, and the CSV has gaps (22 gaps
// of more than 3 days, mostly in 2022). So this adds a blank row (price null)
// for every missing day. With `strict: false`, Plot's window reducers skip the
// blanks, so a window of 30 rows is a window of 30 days.
//
// Rows are {date, price} with dates as UTC-midnight Dates, as the page parses them.

import {onePerDay} from "./percentile.js";

const DAY_MS = 24 * 60 * 60 * 1000;

// One row per day from the first date to the last, in date order. Days with
// no price get {date, price: null}. If a date appears twice, the later row
// wins, as in the scraper (issue #15).
export function everyDay(rows) {
  const byDate = new Map(onePerDay(rows).map(d => [+d.date, d]));
  if (byDate.size === 0) return [];
  const first = Math.min(...byDate.keys());
  const last = Math.max(...byDate.keys());
  const days = [];
  for (let t = first; t <= last; t += DAY_MS) {
    days.push(byDate.get(t) ?? {date: new Date(t), price: null});
  }
  return days;
}

// The days the chart needs from `start` on: the shown days plus the
// windowDays - 1 before them, so the first shown day still has a full window.
export function forWindow(days, start, windowDays) {
  const from = new Date(+start - (windowDays - 1) * DAY_MS);
  return days.filter(d => d.date >= from);
}
