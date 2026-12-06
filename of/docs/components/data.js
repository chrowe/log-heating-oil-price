// Loading the price data, shared by every page (issue #40), so each page reads
// the CSVs the same way. The CSVs are fetched from main when the page loads,
// not at build time, so the site isn't stuck at the last build.
import {csvParse} from "d3-dsv";
import {utcParse} from "d3-time-format";

const RAW = "https://raw.githubusercontent.com/chrowe/log-heating-oil-price/main";
export const PRICES_URL = `${RAW}/data/irving_oil_prices.csv`;
export const DEALERS_URL = `${RAW}/data/oil_prices_by_dealer.csv`;
export const EIA_URL = `${RAW}/data/eia_heating_oil.csv`;

// Dates are "YYYY-MM-DD" strings. Parse them as UTC midnight (and format them
// in UTC), so they don't show up a day early in US time zones.
export const parseDate = utcParse("%Y-%m-%d");

// Irving's daily price: [{date, price}], full precision (round only for
// display, issue #18).
export function parsePrices(text) {
  return csvParse(text, row => ({date: parseDate(row.date), price: +row.price}));
}

// Every dealer's quote, from both zip codes (issue #30):
// [{date, zip, dealer, gallons, price}]. dealers.js merges them into series.
export function parseDealers(text) {
  return csvParse(text, row => ({date: parseDate(row.date), zip: row.zip, dealer: row.dealer, gallons: row.gallons, price: +row.price}));
}

// EIA's weekly Vermont and New England averages (issue #36): [{date, area, price}].
export function parseEia(text) {
  return csvParse(text, row => ({date: parseDate(row.date), area: row.area, price: +row.price}));
}

async function fetchText(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Couldn't load ${url}: ${response.status}`);
  return response.text();
}

export const loadPrices = async () => parsePrices(await fetchText(PRICES_URL));
export const loadDealers = async () => parseDealers(await fetchText(DEALERS_URL));
// An empty list if the EIA CSV isn't there (yet), so the rest of the page works.
export async function loadEia() {
  const response = await fetch(EIA_URL);
  return response.ok ? parseEia(await response.text()) : [];
}
