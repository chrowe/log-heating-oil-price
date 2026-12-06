import assert from "node:assert/strict";
import {test} from "node:test";
import {chartLines, dailyValues, dealerKey, hiddenFromParams, initialShown, searchWithShown, tooltipRows} from "../docs/combined.js";

const day = s => new Date(`${s}T00:00:00Z`);
const iso = d => d.toISOString().slice(0, 10);

const dealers = [
  {date: day("2026-11-02"), zip: "05048", dealer: "Irving Oil", gallons: "300 gallons", price: 4.50, label: "Irving Oil"},
  {date: day("2026-11-02"), zip: "05602", dealer: "Trono Fuels", gallons: "300 gallons", price: 4.90, label: "Trono Fuels"},
  {date: day("2026-11-02"), zip: "05602", dealer: "Energy Co-op of Vermont", gallons: "125 gallons", price: 4.80, label: "Energy Co-op of Vermont"},
  {date: day("2026-11-03"), zip: "05602", dealer: "Energy Co-op of Vermont", gallons: "125 gallons", price: 4.70, label: "Energy Co-op of Vermont"}
];
const lines = chartLines(dealers);
const keys = lines.map(l => l.key);

test("lines: Irving, its average, both EIA areas, then other dealers by name", () => {
  assert.deepEqual(keys, ["irving", "avg", "vt", "ne", "coop", "trono"]);
  assert.deepEqual(lines.map(l => l.label), [
    "Irving (Eastrise)", "30-day average and range", "EIA Vermont", "EIA New England", "Energy Co-op of Vermont", "Trono Fuels"
  ]);
});

test("a dealer keeps its colour when another dealer is added or dropped", () => {
  const color = ls => Object.fromEntries(ls.map(l => [l.key, l.color]));
  assert.equal(color(chartLines(dealers)).vt, color(chartLines([])).vt);
  // Colours follow alphabetical order of dealer names in the data, so they
  // only shift if a dealer that sorts earlier joins.
  assert.notEqual(color(lines).coop, color(lines).trono);
});

test("Irving split by zip is kept as dealer lines", () => {
  const split = chartLines([{...dealers[0], label: "Irving Oil (05602)"}]);
  assert.deepEqual(split.map(l => l.key).slice(4), ["irving-oil-05602"]);
});

test("dealerKey makes a slug for unknown dealers", () => {
  assert.equal(dealerKey("Trono Fuels"), "trono");
  assert.equal(dealerKey("Bob's Oil & Gas"), "bob-s-oil-gas");
});

const oil = [
  {date: day("2026-10-01"), price: 4.00},
  {date: day("2026-10-15"), price: 5.00},
  {date: day("2026-11-02"), price: 4.50}
];
const eia = [
  {date: day("2026-10-26"), area: "Vermont", price: 5.10},
  {date: day("2026-11-02"), area: "Vermont", price: 5.00},
  {date: day("2026-11-02"), area: "New England", price: 5.20}
];
const rows = dailyValues({oil, eia, dealers, lines, start: day("2026-10-30"), end: day("2026-11-09")});
const on = s => rows.find(r => iso(r.date) === s).values;

test("one row per day from start to end", () => {
  assert.equal(rows.length, 11);
  assert.equal(iso(rows[0].date), "2026-10-30");
  assert.equal(iso(rows.at(-1).date), "2026-11-09");
});

test("Irving and dealers: that day's price, or null", () => {
  assert.deepEqual(on("2026-11-02").irving, {price: 4.50});
  assert.equal(on("2026-11-01").irving, null);
  assert.deepEqual(on("2026-11-02").coop, {price: 4.80, gallons: "125 gallons"});
  assert.equal(on("2026-11-03").trono, null);
});

test("average and range use the day and the 29 before it", () => {
  // Oct 30: Oct 1 to Oct 30 has 4.00 and 5.00.
  assert.deepEqual(on("2026-10-30").avg, {price: 4.5, min: 4.0, max: 5.0});
  // Oct 31: Oct 2 on, so Oct 1 drops out.
  assert.deepEqual(on("2026-10-31").avg, {price: 5.0, min: 5.0, max: 5.0});
  // Nov 2: 5.00 and 4.50.
  assert.deepEqual(on("2026-11-02").avg, {price: 4.75, min: 4.5, max: 5.0});
});

test("average is null when none of the 30 days has a price", () => {
  const r = dailyValues({oil: [{date: day("2026-01-01"), price: 4}], eia: [], dealers: [], lines, start: day("2026-01-30"), end: day("2026-01-31")});
  assert.deepEqual(r[0].values.avg, {price: 4, min: 4, max: 4});
  assert.equal(r[1].values.avg, null);
});

test("EIA: the week in effect, for up to 6 days after it starts", () => {
  assert.deepEqual(on("2026-10-30").vt, {price: 5.10, week: day("2026-10-26")});
  assert.deepEqual(on("2026-11-01").vt, {price: 5.10, week: day("2026-10-26")});
  assert.deepEqual(on("2026-11-02").vt, {price: 5.00, week: day("2026-11-02")});
  assert.deepEqual(on("2026-11-08").vt, {price: 5.00, week: day("2026-11-02")});
  // No newer week: a week later there's no price (EIA stops in summer).
  assert.equal(on("2026-11-09").vt, null);
  assert.equal(on("2026-10-30").ne, null);
});

const formats = {
  formatPrice: p => `$${p.toFixed(2)}`,
  formatWeek: iso,
  shortGallons: g => g.replace(" gallons", " gal")
};

const short = list => list.map(({label, value, detail}) => [label, value, detail]);

test("tooltip lists only the lines that are on, in line order, with short names", () => {
  assert.deepEqual(short(tooltipRows(rows.find(r => iso(r.date) === "2026-11-02"), lines, ["coop", "irving", "vt", "avg"], formats)), [
    ["Irving", "$4.50", ""],
    ["30-day avg", "$4.75", "$4.50–$5.00"],
    ["EIA VT", "$5.00", "wk of 2026-11-02"],
    ["Co-op", "$4.80", "125 gal"]
  ]);
});

test("tooltip rows carry the line's key and colour for the swatch", () => {
  const [row] = tooltipRows(rows[0], lines, ["vt"], formats);
  assert.equal(row.key, "vt");
  assert.equal(row.color, lines.find(l => l.key === "vt").color);
});

test("tooltip shows gallons only when they aren't 300", () => {
  const nov2 = rows.find(r => iso(r.date) === "2026-11-02");
  assert.deepEqual(short(tooltipRows(nov2, lines, ["trono"], formats)), [["Trono", "$4.90", ""]]);
});

test("tooltip says no price for a line with none that day", () => {
  assert.deepEqual(short(tooltipRows(rows.find(r => iso(r.date) === "2026-11-03"), lines, ["irving", "trono"], formats)), [
    ["Irving", "no price", ""],
    ["Trono", "no price", ""]
  ]);
});

test("an unknown dealer's tooltip name is its full name", () => {
  const [line] = chartLines([{...dealers[1], label: "Bob's Oil"}]).slice(4);
  assert.equal(line.short, "Bob's Oil");
});

test("hide in the link: known keys only; no parameter gives null", () => {
  assert.deepEqual(hiddenFromParams("?hide=vt,ne,nope", keys), ["vt", "ne"]);
  assert.deepEqual(hiddenFromParams("?hide=", keys), []);
  assert.equal(hiddenFromParams("?start=2025-01-01", keys), null);
  assert.equal(hiddenFromParams("", keys), null);
});

test("on load: the link wins, then the saved choice, then every line", () => {
  assert.deepEqual(initialShown("?hide=trono", "hide=vt", keys), ["irving", "avg", "vt", "ne", "coop"]);
  assert.deepEqual(initialShown("", "hide=vt", keys), ["irving", "avg", "ne", "coop", "trono"]);
  assert.deepEqual(initialShown("", null, keys), keys);
  // A link with every line on (no hide) falls back to the saved choice, like
  // the date range does.
  assert.deepEqual(initialShown("?start=2025-01-01", "", keys), keys);
});

test("a dealer that's new since a link was made is on", () => {
  assert.deepEqual(initialShown("?hide=vt", null, [...keys, "new-dealer"]), ["irving", "avg", "ne", "coop", "trono", "new-dealer"]);
});

test("searchWithShown sets hide and keeps the date range", () => {
  assert.equal(searchWithShown("?start=2025-01-01", ["irving", "avg", "coop", "trono"], keys), "?start=2025-01-01&hide=vt,ne");
  assert.equal(searchWithShown("?hide=vt&start=2025-01-01", keys, keys), "?start=2025-01-01");
  assert.equal(searchWithShown("?hide=vt", keys, keys), "");
  assert.equal(searchWithShown("", [], keys), "?hide=irving,avg,vt,ne,coop,trono");
});

test("the saved choice round-trips", () => {
  const saved = searchWithShown("", ["irving", "ne"], keys).slice(1);
  assert.deepEqual(initialShown("", saved, keys), ["irving", "ne"]);
});
