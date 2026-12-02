import assert from "node:assert/strict";
import {test} from "node:test";
import {MIN_SEASON_DAYS, SEASON_MONTHS, fullMonth, monthName, relativeToSeason, seasonLabel, seasonSpan, seasonStartYear} from "../docs/months.js";

const day = s => new Date(`${s}T00:00:00Z`);
const DAY_MS = 24 * 60 * 60 * 1000;

// `count` consecutive days from `start`, all at `price`.
function run(start, count, price) {
  return Array.from({length: count}, (_, i) => ({date: new Date(+day(start) + i * DAY_MS), price}));
}

test("a season runs July 1 to June 30, in UTC", () => {
  assert.equal(seasonStartYear(day("2025-07-01")), 2025);
  assert.equal(seasonStartYear(day("2026-06-30")), 2025);
  assert.equal(seasonStartYear(day("2026-01-15")), 2025);
  assert.equal(seasonStartYear(day("2026-07-01")), 2026);
  // Late on June 30 in US time is already July 1 in UTC; UTC decides.
  assert.equal(seasonStartYear(new Date("2026-06-30T23:30:00-05:00")), 2026);
});

test("season labels and month names", () => {
  assert.equal(seasonLabel(2025), "2025–26");
  assert.equal(seasonLabel(2099), "2099–00");
  assert.equal(monthName(day("2026-07-04")), "Jul");
  assert.equal(monthName(day("2026-01-31")), "Jan");
  assert.equal(monthName(day("2026-06-30")), "Jun");
  assert.equal(SEASON_MONTHS.length, 12);
  assert.equal(SEASON_MONTHS[0], "Jul");
});

test("each day is relative to its own season's average, at full precision", () => {
  // 2023–24: Jul–Dec (184 days) at 3, Jan–Jun 2024 (182 days) at 5.
  // 2024–25: about 2, with the last day replaced by 1.9999.
  const rows = [
    ...run("2023-07-01", 184, 3),
    ...run("2024-01-01", 182, 5),
    ...run("2024-07-01", 365, 2.0001),
    {date: day("2025-06-30"), price: 1.9999}
  ];
  const r = relativeToSeason(rows);
  assert.deepEqual(r.seasons.map(s => s.label), ["2023–24", "2024–25"]);
  const first = r.seasons[0];
  assert.equal(first.average, (184 * 3 + 182 * 5) / 366);
  const july = r.rows.find(d => +d.date === +day("2023-07-01"));
  assert.equal(july.month, "Jul");
  assert.equal(july.season, "2023–24");
  assert.equal(july.relative, 3 / first.average - 1);
  assert.ok(july.relative < 0);
  // 2.0001 and 1.9999 aren't rounded to 2.00 before comparing.
  const last = r.rows.find(d => +d.date === +day("2025-06-30"));
  assert.ok(last.relative < 0);
});

test("leaves out seasons with too few priced days", () => {
  const rows = [
    ...run("2021-10-01", MIN_SEASON_DAYS - 1, 3),
    ...run("2022-10-01", MIN_SEASON_DAYS, 4),
    {date: day("2023-07-01"), price: 4}
  ];
  const r = relativeToSeason(rows);
  assert.deepEqual(r.seasons.map(s => [s.label, s.days]), [["2022–23", MIN_SEASON_DAYS]]);
  assert.ok(r.rows.every(d => d.season === "2022–23"));
});

test("leaves out the season still under way", () => {
  const rows = [...run("2025-07-01", 365, 3), ...run("2026-07-01", 100, 4)];
  const r = relativeToSeason(rows);
  assert.deepEqual(r.seasons.map(s => s.label), ["2025–26"]);
  assert.equal(r.rows.length, 365);
});

test("a season counts as complete once the data reaches June 30", () => {
  const before = relativeToSeason(run("2025-07-01", 364, 3)); // ends June 29
  assert.equal(before.seasons.length, 0);
  const on = relativeToSeason(run("2025-07-01", 365, 3)); // ends June 30
  assert.equal(on.seasons.length, 1);
});

test("one row per date: a repeated date uses the later row", () => {
  const rows = [...run("2024-07-01", 365, 3), {date: day("2024-12-01"), price: 6}];
  const r = relativeToSeason(rows);
  assert.equal(r.rows.length, 365);
  assert.equal(r.rows.find(d => +d.date === +day("2024-12-01")).price, 6);
});

test("no rows gives nothing", () => {
  assert.deepEqual(relativeToSeason([]), {rows: [], seasons: []});
});

test("monthSummary gives medians in July–June order and the cheapest month", async () => {
  const {monthSummary} = await import("../docs/months.js");
  const rows = [
    {month: "Jan", relative: 0.1}, {month: "Jan", relative: 0.3},
    {month: "Jul", relative: -0.2}, {month: "Jul", relative: -0.1}, {month: "Jul", relative: 0.0},
    {month: "Mar", relative: 0.05}
  ];
  const {months, cheapest} = monthSummary(rows);
  assert.deepEqual(months.map(m => m.month), ["Jul", "Jan", "Mar"]);
  assert.ok(Math.abs(months[1].median - 0.2) < 1e-12);
  assert.ok(Math.abs(months[0].q1 - -0.15) < 1e-12);
  assert.ok(Math.abs(months[0].q3 - -0.05) < 1e-12);
  assert.equal(months[0].min, -0.2);
  assert.equal(months[0].max, 0.0);
  assert.equal(cheapest.month, "Jul");
  assert.equal(monthSummary([]).cheapest, null);
});

test("seasonSpan names the seasons used", () => {
  assert.equal(seasonSpan([]), "no complete seasons yet");
  assert.equal(seasonSpan([{label: "2022–23"}]), "2022–23");
  assert.equal(seasonSpan([{label: "2022–23"}, {label: "2023–24"}, {label: "2024–25"}]), "2022–23 to 2024–25");
});

test("fullMonth has a name for every month", () => {
  assert.deepEqual(Object.keys(fullMonth), SEASON_MONTHS);
});
