// How the latest price compares with recent days, for the percentile card (issue #32).
//
// This is a percentile rank over a trailing window, like a stock's 52-week
// range: recent days say more about what's a good price now than 2022 does.
//
// Rows are {date, price} with dates as UTC-midnight Dates, as the page parses them.

const DAY_MS = 24 * 60 * 60 * 1000;

// One row per date. If a date appears twice, the later row wins, the same
// rule the scraper uses when it rewrites the CSV (issue #15).
export function onePerDay(rows) {
  const byDate = new Map();
  for (const row of rows) byDate.set(+row.date, row);
  return [...byDate.values()];
}

// The share of days in the `windowDays` days ending on the latest date (the
// latest day and the windowDays - 1 before it) whose price was higher than the
// latest day's. The latest day counts in the total, so the lowest price in the
// window gives just under 100%, never exactly 100%. Days at the same price
// don't count as higher. Uses full-precision prices (issue #18).
// Returns null with no rows.
export function shareHigher(rows, windowDays) {
  const all = onePerDay(rows);
  if (all.length === 0) return null;
  const latest = all.reduce((a, b) => (b.date > a.date ? b : a));
  const since = new Date(latest.date - (windowDays - 1) * DAY_MS);
  const days = all.filter(d => d.date >= since);
  const higher = days.filter(d => d.price > latest.price).length;
  return {share: higher / days.length, higher, days: days.length, latest};
}

// "62%". Rounds down so a price that beats 99.6% of days doesn't read "100%".
export function formatShare(share) {
  return `${Math.floor(share * 100)}%`;
}
