// Major events drawn on the price chart (issue #35). The list is kept by hand
// in docs/data/events.csv (date,label), so it doesn't need to be complete.
//
// Dates are parsed as UTC midnight, like the price data, so a rule lines up
// with that day's price in US time zones.

const isoDate = /^\d{4}-\d{2}-\d{2}$/;

// Turn CSV rows ({date: "YYYY-MM-DD", label}) into {date: Date, label},
// sorted by date. Rows with a bad date or no label are skipped rather than
// breaking the chart.
export function parseEvents(rows) {
  return rows
    .map(row => ({date: (row.date ?? "").trim(), label: (row.label ?? "").trim()}))
    .filter(row => isoDate.test(row.date) && row.label !== "")
    .map(row => ({date: new Date(`${row.date}T00:00:00Z`), label: row.label}))
    .filter(row => !Number.isNaN(+row.date))
    .sort((a, b) => a.date - b.date);
}

// The events on or between start and end, so the chart only shows events
// inside its date range.
export function eventsInRange(events, start, end) {
  return events.filter(d => d.date >= start && d.date <= end);
}
