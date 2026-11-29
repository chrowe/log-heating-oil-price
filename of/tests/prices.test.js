import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {test} from "node:test";
import {greatest, minIndex} from "d3-array";
import {csvParse} from "d3-dsv";
import {utcFormat, utcParse} from "d3-time-format";

// Execute the page's data cells against an unsorted CSV, without fetching live data.
const markdown = (await readFile(new URL("../docs/index.md", import.meta.url), "utf8")).replaceAll("\r\n", "\n");
const cells = [...markdown.matchAll(/^```js\n([\s\S]*?)^```/gm)].map(match => match[1]);
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const run = new AsyncFunction("d3", "fetch", "Inputs", "Generators", cells.join("\n") +
  "\nreturn {oil, currentPriceRow, minPriceRow, formatPrice};");

async function fixture() {
  let dateOptions;
  const result = await run(
    {greatest, minIndex, csvParse, utcFormat, utcParse},
    async () => ({text: async () => "date,price\n2026-11-01,3.3749\n2026-11-02,3.3746\n2026-11-04,5.1000\n2026-11-03,5.1090\n"}),
    {date: options => { dateOptions = options; return options.value; }},
    {input: value => value}
  );
  return {...result, dateOptions};
}

test("CSV prices keep their precision for calculations and plotting", async () => {
  const result = await fixture();
  assert.deepEqual(result.oil.map(row => row.price), [3.3749, 3.3746, 5.1, 5.109]);
});

test("the current price and date input maximum follow the latest date", async () => {
  const result = await fixture();
  assert.equal(result.currentPriceRow.date.toISOString(), "2026-11-04T00:00:00.000Z");
  assert.equal(result.currentPriceRow.price, 5.1);
  assert.equal(result.dateOptions.max, result.currentPriceRow.date);
});

test("the lowest price uses the unrounded minimum", async () => {
  const result = await fixture();
  assert.equal(result.minPriceRow.date.toISOString(), "2026-11-02T00:00:00.000Z");
  assert.equal(result.minPriceRow.price, 3.3746);
});

test("display formatting keeps two decimal places", async () => {
  const result = await fixture();
  assert.equal(result.formatPrice(result.currentPriceRow.price), "5.10");
  assert.equal(result.formatPrice(result.minPriceRow.price), "3.37");
});
