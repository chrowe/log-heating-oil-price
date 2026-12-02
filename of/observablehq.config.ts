// See https://observablehq.com/framework/config for documentation.
export default {
  // The project’s title; used in the sidebar and webpage titles.
  title: "Oil Prices",

  // The pages, listed in a menu at the top of every page instead of a
  // sidebar, so it's always visible, including on phones (issue #40). The
  // current page is highlighted. `pages` still sets the order of the
  // previous / next links at the bottom.
  pages: [
    {name: "Seasons", path: "/seasons"},
    {name: "Market", path: "/market"}
  ],
  sidebar: false,
  header: ({path}) => {
    const links = [["Overview", "/index", "/"], ["Seasons", "/seasons", "/seasons"], ["Market", "/market", "/market"]];
    return `<nav class="top-menu"><a class="top-menu-title" href="/">Oil Prices</a>${links
      .map(([name, page, href]) => `<a href="${href}"${path === page ? ' aria-current="page"' : ""}>${name}</a>`)
      .join("")}</nav>`;
  },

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
