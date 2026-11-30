// See https://observablehq.com/framework/config for documentation.
export default {
  // The project’s title; used in the sidebar and webpage titles.
  title: "Oil Prices",

  // The home page (index.md) is listed first in the sidebar as "Overview";
  // the other pages follow in this order (issue #40).
  home: "Overview",
  pages: [
    {name: "Seasons", path: "/seasons"},
    {name: "Market", path: "/market"}
  ],

  // Some additional configuration options and their defaults:
  // theme: "default", // try "light", "dark", "slate", etc.
  // header: "", // what to show in the header (HTML)
  // footer: "Built with Observable.", // what to show in the footer (HTML)
  // toc: true, // whether to show the table of contents
  // pager: true, // whether to show previous & next links in the footer
  root: "docs", // path to the source root for preview
  // output: "dist", // path to the output root for build
  // search: true, // activate search
};
