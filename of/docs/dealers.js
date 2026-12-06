// Dealer price comparison (issue #30).
//
// data/oil_prices_by_dealer.csv has one row per day, zip code and dealer. Rows here
// are {date, zip, dealer, gallons, price}, with `date` parsed as UTC midnight.
//
// Dealers quote different minimum deliveries (Energy Co-op 125 gallons, the
// others 300). We compare the quoted prices as they are and show the gallons
// next to each one, so the difference is visible (decided at Batch 4 planning).

// One series per dealer. Irving is listed in both zip codes at the same price,
// so it's shown once. If a dealer's price ever differs between zip codes on the
// same day, that dealer gets one series per zip, labelled "Dealer (zip)".
export function dealerSeries(rows) {
  // Same-day duplicates (issue #15): the later row wins, like the scraper.
  const byKey = new Map();
  for (const row of rows) byKey.set(`${+row.date}|${row.zip}|${row.dealer}`, row);
  const unique = [...byKey.values()];

  const pricesByDealerDay = new Map();
  for (const row of unique) {
    const key = `${row.dealer}|${+row.date}`;
    if (!pricesByDealerDay.has(key)) pricesByDealerDay.set(key, new Set());
    pricesByDealerDay.get(key).add(row.price);
  }
  const splitDealers = new Set();
  for (const [key, prices] of pricesByDealerDay) {
    if (prices.size > 1) splitDealers.add(key.split("|")[0]);
  }

  const seen = new Set();
  const result = [];
  for (const row of unique) {
    const label = splitDealers.has(row.dealer) ? `${row.dealer} (${row.zip})` : row.dealer;
    const key = `${label}|${+row.date}`;
    if (seen.has(key)) continue;
    seen.add(key);
    result.push({...row, label});
  }
  return result.sort((a, b) => a.date - b.date || a.label.localeCompare(b.label));
}

// For the chart: add a row with price NaN on each day the scraper ran but a
// dealer had no price, so the line breaks there instead of drawing a price
// that wasn't quoted. Days with no rows at all (the scrape didn't run) aren't
// filled in, matching the Irving chart, which also joins across those.
export function withGaps(series) {
  const days = [...new Set(series.map(d => +d.date))].sort((a, b) => a - b);
  const labels = [...new Set(series.map(d => d.label))];
  const have = new Set(series.map(d => `${d.label}|${+d.date}`));
  const gaps = [];
  for (const label of labels) {
    for (const day of days) {
      if (!have.has(`${label}|${day}`)) {
        gaps.push({date: new Date(day), label, dealer: label, gallons: "", price: NaN});
      }
    }
  }
  return [...series, ...gaps].sort((a, b) => a.date - b.date || a.label.localeCompare(b.label));
}

// "300 gallons" -> "300 gal", for compact labels.
export function shortGallons(gallons) {
  return String(gallons).replace(/\s*gallons?\b/i, " gal").trim();
}

// The latest day's quotes, cheapest first, and how Irving compares.
// Returns null when there are no rows.
export function cheapestToday(series) {
  if (series.length === 0) return null;
  const latest = Math.max(...series.map(d => +d.date));
  const quotes = series
    .filter(d => +d.date === latest && Number.isFinite(d.price))
    .sort((a, b) => a.price - b.price || a.label.localeCompare(b.label));
  const cheapest = quotes[0];
  const irving = quotes.find(d => d.dealer === "Irving Oil");
  return {date: new Date(latest), quotes, cheapest, irving, irvingComparison: irvingComparison(quotes)};
}

// A sentence like "Irving is $0.30 below Energy Co-op of Vermont", comparing
// Irving with the cheapest other dealer. Null if Irving or nobody else quoted.
export function irvingComparison(quotes, formatPrice = p => `$${p.toFixed(2)}`) {
  const irving = quotes.find(d => d.dealer === "Irving Oil");
  const others = quotes.filter(d => d.dealer !== "Irving Oil");
  if (!irving || others.length === 0) return null;
  const rival = others.reduce((a, b) => (b.price < a.price ? b : a));
  const diff = irving.price - rival.price;
  // Prices are shown to the cent, so call a gap under half a cent the same.
  if (Math.abs(diff) < 0.005) return `Irving is the same price as ${rival.label}`;
  return `Irving is ${formatPrice(Math.abs(diff))} ${diff < 0 ? "below" : "above"} ${rival.label}`;
}
