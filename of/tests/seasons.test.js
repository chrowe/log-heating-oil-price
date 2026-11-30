import assert from "node:assert/strict";
import {test} from "node:test";
import {MIN_SEASON_DAYS, referenceDate, sameDayLastSeason, seasonLabel, seasonRows, seasonStartYear} from "../docs/seasons.js";

const day = s => new Date(`${s}T00:00:00Z`);
const iso = d => d.toISOString().slice(0, 10);
const rows = list => list.map(([date, price]) => ({date: day(date), price}));

// n consecutive daily rows starting on `start`.
function run(start, n, price = 3) {
  const out = [];
  for (let i = 0; i < n; i++) out.push({date: new Date(+day(start) + i * 86400000), price});
  return out;
}

test("seasons run July 1 to June 30", () => {
  assert.equal(seasonStartYear(day("2025-06-30")), 2024);
  assert.equal(seasonStartYear(day("2025-07-01")), 2025);
  assert.equal(seasonStartYear(day("2026-01-15")), 2025);
});

test("labels a season with both years", () => {
  assert.equal(seasonLabel(2025), "2025–26");
  assert.equal(seasonLabel(1999), "1999–00");
});

test("maps each date onto the reference season, keeping the day", () => {
  assert.equal(iso(referenceDate(day("2022-07-01"))), "2003-07-01");
  assert.equal(iso(referenceDate(day("2026-06-30"))), "2004-06-30");
  assert.equal(iso(referenceDate(day("2024-02-29"))), "2004-02-29");
  assert.equal(iso(referenceDate(day("2025-11-29"))), "2003-11-29");
});

test("drops sparse past seasons but keeps the current one", () => {
  const data = [
    ...run("2021-10-01", MIN_SEASON_DAYS - 1),
    ...run("2022-10-01", MIN_SEASON_DAYS),
    ...run("2023-08-01", 3)
  ];
  const seasons = [...new Set(seasonRows(data).map(d => d.season))];
  assert.deepEqual(seasons, ["2022–23", "2023–24"]);
  const current = seasonRows(data).filter(d => d.current).map(d => d.season);
  assert.deepEqual([...new Set(current)], ["2023–24"]);
});

test("rows are sorted by date with one row per day", () => {
  const out = seasonRows(rows([["2023-08-02", 3.2], ["2023-08-01", 3.1], ["2023-08-01", 3.5]]));
  assert.deepEqual(out.map(d => [iso(d.date), d.price]), [["2023-08-01", 3.5], ["2023-08-02", 3.2]]);
});

test("compares with the same date a year earlier", () => {
  const r = sameDayLastSeason(rows([["2024-11-29", 4.0], ["2025-11-29", 3.0]]));
  assert.equal(iso(r.before.date), "2024-11-29");
  assert.ok(Math.abs(r.change - -0.25) < 1e-9);
});

test("uses the closest earlier day within a week, else null", () => {
  const r = sameDayLastSeason(rows([["2024-11-23", 4.0], ["2024-11-30", 9.0], ["2025-11-29", 3.0]]));
  assert.equal(iso(r.before.date), "2024-11-23");
  assert.equal(sameDayLastSeason(rows([["2024-11-21", 4.0], ["2025-11-29", 3.0]])), null);
});

test("February 29 compares with February 28", () => {
  const r = sameDayLastSeason(rows([["2023-02-28", 4.0], ["2024-02-29", 3.0]]));
  assert.equal(iso(r.before.date), "2023-02-28");
});
