// An HTML tooltip for a Plot chart (issue #86). Plot's own tip draws text in
// SVG, which can't show colour swatches or line up the prices in a column,
// and cuts long rows off. So the chart has a pointer mark (Plot.pointerX on a
// rule), which sets plot.value to the hovered row and fires "input", and this
// shows render(row) in a box at the top of the chart, beside the rule: to its
// right in the left half of the chart, to its left in the right half. Plot's
// pointer also handles click or tap to keep it in place.
import {html} from "npm:htl";

export function addHoverTooltip(plot, render, {x: xField = "date"} = {}) {
  const x = plot.scale("x");
  // With a title, Plot returns a <figure> around the <svg>; the box goes in
  // the figure, so the title and subtitle stay above it. Without a title (the Overview
  // chart has its title in the card), the <svg> is wrapped in a <div>.
  const svg = plot instanceof SVGSVGElement ? plot : plot.querySelector("svg");
  const root = plot instanceof SVGSVGElement ? html`<div class="hover-root">${plot}</div>` : plot;
  root.style.position = "relative";
  const box = html`<div class="hover-tooltip" hidden></div>`;
  root.append(box);
  plot.addEventListener("input", () => {
    const row = plot.value;
    if (row == null) { box.hidden = true; return; }
    box.replaceChildren(render(row));
    box.hidden = false;
    const px = x.apply(row[xField]);
    const middle = (Math.min(...x.range) + Math.max(...x.range)) / 2;
    // An <svg> has no offsetLeft/offsetTop, so measure it against the root.
    const rootBox = root.getBoundingClientRect();
    const svgBox = svg.getBoundingClientRect();
    box.style.left = `${svgBox.left - rootBox.left + px}px`;
    box.style.top = `${svgBox.top - rootBox.top + Math.min(...plot.scale("y").range) + 4}px`;
    box.style.transform = px > middle ? "translateX(calc(-100% - 8px))" : "translateX(8px)";
  });
  return root;
}
