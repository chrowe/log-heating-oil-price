import assert from "node:assert/strict";
import {test} from "node:test";
import {parseDealers, parseEia, parsePrices} from "../docs/components/data.js";

test("parsePrices reads dates as UTC midnight and keeps full precision", () => {
  const rows = parsePrices("date,price\n2026-11-29,4.4020\n2026-11-30,4.3875\n");
  assert.equal(rows.length, 2);
  assert.equal(rows[1].date.toISOString(), "2026-11-30T00:00:00.000Z");
  assert.equal(rows[1].price, 4.3875);
});

test("parseDealers keeps zip, dealer and gallons as text", () => {
  const [row] = parseDealers("date,zip,dealer,gallons,price\n2026-11-30,05602,Energy Co-op of Vermont,125 gallons,4.7\n");
  assert.deepEqual({...row, date: row.date.toISOString()}, {
    date: "2026-11-30T00:00:00.000Z", zip: "05602", dealer: "Energy Co-op of Vermont", gallons: "125 gallons", price: 4.7
  });
});

test("parseEia reads area and price", () => {
  const [row] = parseEia("date,area,price\n2026-11-23,New England,5.394\n");
  assert.equal(row.date.toISOString(), "2026-11-23T00:00:00.000Z");
  assert.equal(row.area, "New England");
  assert.equal(row.price, 5.394);
});
