import assert from "node:assert/strict";
import {test} from "node:test";
import {readFileSync} from "node:fs";
import {csvParse} from "d3-dsv";
import {eventsInRange, parseEvents} from "../docs/events.js";

const day = s => new Date(`${s}T00:00:00Z`);
const iso = d => d.toISOString().slice(0, 10);

test("parses dates as UTC midnight and sorts by date", () => {
  const events = parseEvents([
    {date: "2026-03-04", label: "Spike"},
    {date: "2022-02-24", label: "Invasion"}
  ]);
  assert.deepEqual(events.map(d => iso(d.date)), ["2022-02-24", "2026-03-04"]);
  assert.equal(events[0].date.getUTCHours(), 0);
  assert.equal(events[0].label, "Invasion");
});

test("skips rows with a bad date or no label", () => {
  const events = parseEvents([
    {date: "2022-02-30x", label: "Bad date"},
    {date: "", label: "No date"},
    {date: "2023-01-01", label: "  "},
    {date: " 2024-09-19 ", label: " Moved "}
  ]);
  assert.deepEqual(events.map(d => [iso(d.date), d.label]), [["2024-09-19", "Moved"]]);
});

test("keeps only events inside the chart's range, ends included", () => {
  const events = parseEvents([
    {date: "2022-02-24", label: "A"},
    {date: "2024-09-19", label: "B"},
    {date: "2026-03-04", label: "C"}
  ]);
  assert.deepEqual(eventsInRange(events, day("2024-09-19"), day("2026-03-04")).map(d => d.label), ["B", "C"]);
  assert.deepEqual(eventsInRange(events, day("2024-09-20"), day("2026-03-03")), []);
});

test("every row in events.csv is valid", () => {
  const rows = csvParse(readFileSync(new URL("../docs/data/events.csv", import.meta.url), "utf8"));
  assert.ok(rows.length > 0);
  assert.equal(parseEvents(rows).length, rows.length);
});
