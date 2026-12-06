// Drag-to-zoom for Plot line charts (issue #26), shared by every page.
// Plot has no brush, so addZoom puts d3's brush on Plot's SVG: a drag calls
// onZoom(selection in pixels, Plot's x scale), and two clicks or taps within
// 400 ms (a double-click or double-tap) call onReset. Both come through the
// brush, which takes the pointer over the chart, so mouse and touch work the
// same. The selection is cleared at once, since the chart redraws for the new
// range. A drag narrower than a day does nothing (see brushToRange in range.js).
import * as d3 from "npm:d3";
import {html} from "npm:htl";
import {sameRange} from "../range.js";

export function addZoom(plot, onZoom, onReset) {
  const x = plot.scale("x");
  const y = plot.scale("y");
  // With a title, Plot returns a <figure>; the chart is its <svg>.
  const svg = plot instanceof SVGSVGElement ? plot : plot.querySelector("svg");
  const layer = d3.select(svg).append("g").attr("class", "range-brush");
  let lastClick = 0;
  const brush = d3.brushX()
    .extent([[Math.min(...x.range), Math.min(...y.range)], [Math.max(...x.range), Math.max(...y.range)]])
    .on("end", ({selection, sourceEvent}) => {
      if (!sourceEvent) return; // our own brush.clear below
      if (!selection) {
        // A click or tap without a drag.
        const now = Date.now();
        if (now - lastClick < 400) { lastClick = 0; onReset(); } else lastClick = now;
        return;
      }
      layer.call(brush.clear);
      onZoom(selection, x);
    });
  layer.call(brush);
  return plot;
}

// "Showing <start> – <end>" and a Reset zoom button, at the chart's top
// right, only while zoomed in.
export function zoomStatus(range, full, reset, format) {
  const zoomed = !sameRange(range, full);
  // Two separate children (not one template), so the flex gap applies
  // between the text and the button.
  return html`<div class="zoom-status">${zoomed ? html`<span>Showing ${format(range.start)} – ${format(range.end)}</span>` : ""}${zoomed ? html`<button type="button" onclick=${reset}>Reset zoom</button>` : ""}</div>`;
}

export const zoomHint = () => html`<p class="zoom-hint">Drag across the chart to zoom in. Double-click or double-tap it to zoom back out.</p>`;
export const formatLongDay = d3.utcFormat("%b %-d, %Y");
