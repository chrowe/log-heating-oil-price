import assert from "node:assert/strict";
import {test} from "node:test";
import {formatShare, onePerDay, shareHigher} from "../docs/percentile.js";

const day = s => new Date(`${s}T00:00:00Z`);
const rows = list => list.map(([date, price]) => ({date: day(date), price}));

test("counts days with a higher price than the latest day", () => {
  const r = shareHigher(rows([
    ["2023-01-01", 5.0], ["2023-01-02", 4.0], ["2023-01-03", 3.0], ["2023-01-04", 3.5]
  ]), 90);
  // 5.0 and 4.0 are higher than 3.5; 3.0 and 3.5 itself aren't.
  assert.equal(r.higher, 2);
  assert.equal(r.days, 4);
  assert.equal(r.share, 0.5);
});

test("picks the latest day by date, not row order", () => {
  const r = shareHigher(rows([["2023-01-03", 3.0], ["2023-01-01", 5.0], ["2023-01-02", 4.0]]), 90);
  assert.equal(r.latest.price, 3.0);
  assert.equal(r.higher, 2);
});

test("uses full precision: 3.4049 is lower than 3.405", () => {
  const r = shareHigher(rows([["2023-01-01", 3.405], ["2023-01-02", 3.4049]]), 90);
  assert.equal(r.higher, 1);
});

test("a same-price day is not counted as higher", () => {
  const r = shareHigher(rows([["2023-01-01", 3.5], ["2023-01-02", 3.5]]), 90);
  assert.equal(r.higher, 0);
});

test("counts a duplicated date once, keeping the later row", () => {
  const r = rows([["2023-01-01", 9.0], ["2023-01-01", 2.0], ["2023-01-02", 3.0]]);
  assert.equal(onePerDay(r).length, 2);
  assert.equal(shareHigher(r, 90).higher, 0);
});

test("90 days includes the latest day and the 89 before it", () => {
  const r = shareHigher(rows([
    ["2023-01-01", 9.0], // 90 days before the latest: out
    ["2023-01-02", 8.0], // 89 days before: in
    ["2023-04-01", 3.0]  // Jan 1 + 90 days (2023 isn't a leap year)
  ]), 90);
  assert.equal(r.days, 2);
  assert.equal(r.higher, 1);
});

test("365 days includes the latest day and the 364 before it", () => {
  const r = shareHigher(rows([
    ["2023-01-01", 9.0], // 365 days before the latest: out
    ["2023-01-02", 8.0], // 364 days before: in
    ["2024-01-01", 3.0]
  ]), 365);
  assert.equal(r.days, 2);
  assert.equal(r.higher, 1);
});

test("no rows gives null", () => {
  assert.equal(shareHigher([], 90), null);
});

test("formats as a whole percent, rounding down", () => {
  assert.equal(formatShare(0.62), "62%");
  assert.equal(formatShare(0.996), "99%");
  assert.equal(formatShare(0), "0%");
});
