/* CareerTrack — theme management (loaded in <head> to avoid a flash of the wrong theme). */
(function () {
  "use strict";
  var STORAGE_KEY = "careertrack-theme";
  var root = document.documentElement;

  function readStored() {
    try { return localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }
  function store(theme) {
    try { localStorage.setItem(STORAGE_KEY, theme); } catch (e) { /* storage unavailable */ }
  }

  // Authenticated users: the theme saved in MySQL wins. Visitors: local preference.
  if (root.getAttribute("data-theme-source") === "server") {
    store(root.getAttribute("data-bs-theme") || "light");
  } else {
    var saved = readStored();
    if (saved === "dark" || saved === "light") {
      root.setAttribute("data-bs-theme", saved);
    }
  }

  window.CareerTrackTheme = {
    current: function () { return root.getAttribute("data-bs-theme") === "dark" ? "dark" : "light"; },
    apply: function (theme) {
      root.setAttribute("data-bs-theme", theme);
      store(theme);
      document.dispatchEvent(new CustomEvent("ct:themechange", { detail: { theme: theme } }));
    },
    toggle: function () {
      var next = this.current() === "dark" ? "light" : "dark";
      this.apply(next);
      return next;
    }
  };
})();
