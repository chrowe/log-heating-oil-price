// How old the latest price is, for the stale-data warning (issue #38).
//
// The scraper writes a row every day, even when the price hasn't changed, so
// a missing day means the scrape failed or didn't run, not that Eastrise
// skipped a weekend. Rows are dated by Vermont's day (issue #14), so "today"
// is Vermont's day too, whatever the viewer's time zone.

// A normal day's price is 0 days old after the 2 PM scrape and 1 day old
// before it. 2 days old means at least one daily scrape didn't land.
export const STALE_AFTER_DAYS = 2;

const DAY_MS = 24 * 60 * 60 * 1000;

// Today's date in Vermont as UTC midnight, to match how the page parses CSV dates.
export function vermontToday(now = new Date()) {
  const [year, month, day] = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit"
  }).format(now).split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

// Whole days from `latest` (a UTC-midnight Date) to Vermont's today.
export function daysOld(latest, now = new Date()) {
  return Math.round((vermontToday(now) - latest) / DAY_MS);
}

export function isStale(days) {
  return days >= STALE_AFTER_DAYS;
}

export function ageLabel(days) {
  if (days <= 0) return "today";
  if (days === 1) return "yesterday";
  return `${days} days ago`;
}
