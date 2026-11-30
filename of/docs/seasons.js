// Season-over-season comparison (issue #31). A heating season runs July 1 to
// June 30, so each line covers one winter.
//
// Rows are {date, price} with dates as UTC-midnight Dates, as the page parses
// them. Everything here uses UTC so dates don't shift by a day in US time zones.

import {onePerDay} from "./percentile.js";

const DAY_MS = 24 * 60 * 60 * 1000;

// Seasons with fewer priced days than this are too sparse to draw as a line
// (before March 2022 the data has only a few prices a year). The current
// season is always kept, however few days it has.
export const MIN_SEASON_DAYS = 30;

// The year a date's season starts in: July 2025 to June 2026 is 2025.
export function seasonStartYear(date) {
  const year = date.getUTCFullYear();
  return date.getUTCMonth() >= 6 ? year : year - 1;
}

// "2025–26"
export function seasonLabel(startYear) {
  return `${startYear}–${String((startYear + 1) % 100).padStart(2, "0")}`;
}

// The same day of the season in a fixed reference season (July 2003 to June
// 2004), so every season shares one x axis with month labels. 2004 is a leap
// year, so February 29 has a place.
export function referenceDate(date) {
  const year = date.getUTCMonth() >= 6 ? 2003 : 2004;
  return new Date(Date.UTC(year, date.getUTCMonth(), date.getUTCDate()));
}

// One row per day with its season, for the chart:
// {date, price, season, current, x}, sorted by date. Sparse past seasons are
// dropped (see MIN_SEASON_DAYS).
export function seasonRows(rows) {
  const days = onePerDay(rows).sort((a, b) => a.date - b.date);
  if (days.length === 0) return [];
  const currentYear = seasonStartYear(days[days.length - 1].date);
  const counts = new Map();
  for (const d of days) {
    const year = seasonStartYear(d.date);
    counts.set(year, (counts.get(year) ?? 0) + 1);
  }
  return days
    .filter(d => {
      const year = seasonStartYear(d.date);
      return year === currentYear || counts.get(year) >= MIN_SEASON_DAYS;
    })
    .map(d => {
      const year = seasonStartYear(d.date);
      return {date: d.date, price: d.price, season: seasonLabel(year), current: year === currentYear, x: referenceDate(d.date)};
    });
}

// The latest price and the price on the same date a year earlier, for the
// line under the chart. If that date has no price, it uses the closest
// earlier day within a week. Returns null if there's no such price.
// February 29 compares with February 28.
export function sameDayLastSeason(rows) {
  const days = onePerDay(rows);
  if (days.length === 0) return null;
  const latest = days.reduce((a, b) => (b.date > a.date ? b : a));
  const y = latest.date.getUTCFullYear() - 1;
  const m = latest.date.getUTCMonth();
  const lastDay = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  const target = new Date(Date.UTC(y, m, Math.min(latest.date.getUTCDate(), lastDay)));
  const byDate = new Map(days.map(d => [+d.date, d]));
  for (let back = 0; back <= 7; back++) {
    const before = byDate.get(+target - back * DAY_MS);
    if (before) return {latest, before, change: latest.price / before.price - 1};
  }
  return null;
}
