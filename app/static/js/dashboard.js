/* CareerTrack — loads statistics from the JSON API and draws the charts
   (used by the dashboard and the analytics page). */
(function () {
  "use strict";
  const root = document.querySelector("[data-stats-url]");
  if (!root || !window.CareerTrack || !window.CareerTrackCharts) return;

  const PAGE_SPECS = {
    dashboard: [
      { canvas: "chartStatus", dataset: "by_status", type: "doughnut" },
      { canvas: "chartMonthly", dataset: "by_month", type: "bar", options: { label: "Candidatures" } },
      { canvas: "chartDomain", dataset: "by_domain", type: "bar", options: { horizontal: true, multicolor: true } },
      { canvas: "chartEvolution", dataset: "evolution", type: "line" },
    ],
    analytics: [
      { canvas: "chartMonthly", dataset: "by_month", type: "bar" },
      { canvas: "chartEvolution", dataset: "evolution", type: "line" },
      { canvas: "chartStatus", dataset: "by_status", type: "doughnut" },
      { canvas: "chartDomain", dataset: "by_domain", type: "bar", options: { horizontal: true, multicolor: true } },
      { canvas: "chartCompany", dataset: "by_company", type: "bar", options: { horizontal: true, color: "#818CF8" } },
      { canvas: "chartSource", dataset: "by_source", type: "polar" },
      { canvas: "chartCountry", dataset: "by_country", type: "bar", options: { multicolor: true } },
    ],
  };

  async function load() {
    root.querySelectorAll(".chart-loading").forEach((el) => el.classList.remove("d-none"));
    try {
      const data = await window.CareerTrack.apiFetch(root.dataset.statsUrl);
      window.CareerTrackCharts.render(data.stats, PAGE_SPECS[root.dataset.page] || []);
    } catch (err) {
      window.CareerTrack.showToast("Impossible de charger les statistiques : " + err.message, "danger");
      root.querySelectorAll(".chart-box").forEach((box) => box.classList.add("is-empty"));
    } finally {
      root.querySelectorAll(".chart-loading").forEach((el) => el.classList.add("d-none"));
    }
  }

  load();
})();
