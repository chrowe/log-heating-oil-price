// Irving's price against EIA's weekly Vermont and New England averages
// (issue #36). EIA rows are {date, area, price}, dates as UTC-midnight Dates
// (the Monday of the survey week); Irving rows are {date, price}.

const DAY = 864e5;

// Irving's price on `date`, or the closest earlier day within `maxDays`, or null.
export function priceOnOrBefore(oil, date, maxDays = 7) {
  let best = null;
  for (const d of oil) {
    if (d.date <= date && date - d.date <= maxDays * DAY && (best === null || d.date > best.date)) best = d;
  }
  return best;
}

// The latest EIA week for `area`, compared with Irving's price that day (or
// the closest earlier day within a week). Returns {week, area, average,
// irving, saving, share} (saving > 0 means Irving is cheaper; share is the
// saving as a fraction of the average), or null if there's no such week or
// no Irving price near it.
export function savings(oil, eia, area = "Vermont") {
  const rows = eia.filter(d => d.area === area && Number.isFinite(d.price));
  if (rows.length === 0) return null;
  const latest = rows.reduce((a, b) => (b.date > a.date ? b : a));
  const irving = priceOnOrBefore(oil, latest.date);
  if (irving === null) return null;
  const saving = latest.price - irving.price;
  return {week: latest.date, area, average: latest.price, irving, saving, share: saving / latest.price};
}

// EIA rows from `start` on, for the chart.
export function eiaFrom(eia, start) {
  return eia.filter(d => d.date >= start);
}

// Adds a blank row after any week followed by a gap of more than two weeks
// (EIA's weekly survey stops April to September), so the step lines break
// there instead of running flat through the summer. Rows sorted by date.
export function withGaps(eia) {
  const out = [];
  for (const area of new Set(eia.map(d => d.area))) {
    const rows = eia.filter(d => d.area === area).sort((a, b) => a.date - b.date);
    rows.forEach((d, i) => {
      out.push(d);
      const next = rows[i + 1];
      if (next && next.date - d.date > 14 * DAY) out.push({date: new Date(+d.date + 7 * DAY), area, price: NaN});
    });
  }
  return out;
}
