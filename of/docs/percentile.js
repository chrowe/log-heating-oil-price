// How the latest price compares with past days, for the percentile card (issue #32).
//
// Rows are {date, price} with dates as UTC-midnight Dates, as the page parses them.

// Daily scraping started in 2022. The 2020–21 rows are a few manual entries,
// months apart, so they aren't a fair sample of "days" and are left out.
export const HISTORY_START = new Date(Date.UTC(2022, 2, 1)); // March 1, 2022

const DAY_MS = 24 * 60 * 60 * 1000;

// One row per date. If a date appears twice, the later row wins, the same
// rule the scraper uses when it rewrites the CSV (issue #15).
export function onePerDay(rows) {
  const byDate = new Map();
  for (const row of rows) byDate.set(+row.date, row);
  return [...byDate.values()];
}

// The share of days, from `since` to the latest date (inclusive), whose price
// was higher than the latest day's. The latest day counts in the total, so
// the lowest price ever gives just under 100%, never exactly 100%.
// Uses full-precision prices (issue #18). Returns null with no rows.
export function shareHigher(rows, since = HISTORY_START) {
  const days = onePerDay(rows).filter(d => d.date >= since);
  if (days.length === 0) return null;
  const latest = days.reduce((a, b) => (b.date > a.date ? b : a));
  const higher = days.filter(d => d.price > latest.price).length;
  return {share: higher / days.length, higher, days: days.length, latest};
}

// The same, for the 365 days ending on the latest date.
export function shareHigherLastYear(rows) {
  const days = onePerDay(rows);
  if (days.length === 0) return null;
  const latestDate = days.reduce((a, b) => (b.date > a.date ? b : a)).date;
  return shareHigher(days, new Date(latestDate - 364 * DAY_MS));
}

// "62%". Rounds down so a price that beats 99.6% of days doesn't read "100%".
export function formatShare(share) {
  return `${Math.floor(share * 100)}%`;
}
