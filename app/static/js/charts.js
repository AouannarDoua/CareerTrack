/* CareerTrack — Chart.js factory (theme-aware, shared by dashboard and analytics). */
(function () {
  "use strict";
  const PALETTE = ["#4F46E5", "#818CF8", "#0EA5E9", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899",
    "#14B8A6", "#F97316", "#6366F1", "#84CC16", "#06B6D4", "#A855F7", "#64748B"];
  const instances = {};

  function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  function applyDefaults() {
    if (!window.Chart) return;
    Chart.defaults.font.family = "Inter, system-ui, sans-serif";
    Chart.defaults.font.size = 12;
    Chart.defaults.color = cssVar("--ct-text-secondary") || "#64748B";
    Chart.defaults.borderColor = cssVar("--ct-border") || "#E2E8F0";
    Chart.defaults.plugins.legend.labels.usePointStyle = true;
    Chart.defaults.plugins.legend.labels.boxWidth = 8;
    Chart.defaults.plugins.tooltip.backgroundColor = "#0F172A";
    Chart.defaults.plugins.tooltip.padding = 10;
    Chart.defaults.plugins.tooltip.cornerRadius = 8;
    Chart.defaults.plugins.tooltip.titleFont = { weight: "600" };
    Chart.defaults.maintainAspectRatio = false;
  }

  function isEmpty(values) {
    return !values || !values.length || values.every((v) => !v);
  }

  function mount(id, config, values) {
    const canvas = document.getElementById(id);
    if (!canvas) return;
    const box = canvas.closest(".chart-box");
    if (instances[id]) { instances[id].destroy(); delete instances[id]; }
    if (isEmpty(values)) { box?.classList.add("is-empty"); return; }
    box?.classList.remove("is-empty");
    instances[id] = new Chart(canvas, config);
  }

  function gradient(ctx, color) {
    const chart = ctx.chart;
    const { ctx: c, chartArea } = chart;
    if (!chartArea) return color;
    const g = c.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
    g.addColorStop(0, color + "55");
    g.addColorStop(1, color + "00");
    return g;
  }

  const gridScale = () => ({
    grid: { color: cssVar("--ct-border"), drawTicks: false },
    border: { display: false },
    ticks: { padding: 8, precision: 0 },
    beginAtZero: true,
  });
  const plainScale = () => ({ grid: { display: false }, border: { display: false }, ticks: { padding: 6 } });

  const builders = {
    doughnut(data) {
      const surface = cssVar("--ct-surface") || "#fff";
      return {
        type: "doughnut",
        data: { labels: data.labels, datasets: [{ data: data.values, backgroundColor: data.colors || PALETTE, borderColor: surface, borderWidth: 3, hoverOffset: 6 }] },
        options: { cutout: "68%", plugins: { legend: { position: "right" } } },
      };
    },
    bar(data, opts = {}) {
      return {
        type: "bar",
        data: {
          labels: data.labels,
          datasets: [{
            label: opts.label || "Candidatures",
            data: data.values,
            backgroundColor: opts.multicolor ? data.labels.map((_, i) => PALETTE[i % PALETTE.length]) : (opts.color || "#4F46E5"),
            borderRadius: 7, borderSkipped: false, maxBarThickness: 36,
          }],
        },
        options: {
          indexAxis: opts.horizontal ? "y" : "x",
          plugins: { legend: { display: false } },
          scales: opts.horizontal ? { x: gridScale(), y: plainScale() } : { x: plainScale(), y: gridScale() },
        },
      };
    },
    line(data, opts = {}) {
      const color = opts.color || "#4F46E5";
      return {
        type: "line",
        data: {
          labels: data.labels,
          datasets: [{
            label: opts.label || "Total cumulé", data: data.values, borderColor: color, borderWidth: 2.5,
            backgroundColor: (ctx) => gradient(ctx, color), fill: true, tension: 0.35,
            pointRadius: 3, pointHoverRadius: 6, pointBackgroundColor: color,
          }],
        },
        options: { plugins: { legend: { display: false } }, scales: { x: plainScale(), y: gridScale() }, interaction: { intersect: false, mode: "index" } },
      };
    },
    polar(data) {
      return {
        type: "polarArea",
        data: { labels: data.labels, datasets: [{ data: data.values, backgroundColor: data.labels.map((_, i) => PALETTE[i % PALETTE.length] + "CC"), borderWidth: 0 }] },
        options: { plugins: { legend: { position: "right" } }, scales: { r: { grid: { color: cssVar("--ct-border") }, ticks: { display: false } } } },
      };
    },
  };

  /**
   * Render charts. `specs` is a list of {canvas, dataset, type, options}.
   * The datasets come from compute_statistics() (see analytics_service.py).
   */
  let lastRender = null;
  function render(stats, specs) {
    if (!window.Chart) return;
    applyDefaults();
    lastRender = { stats, specs };
    specs.forEach((spec) => {
      const data = stats.charts[spec.dataset];
      if (!data) return;
      mount(spec.canvas, builders[spec.type](data, spec.options || {}), data.values);
    });
  }

  document.addEventListener("ct:themechange", () => {
    if (lastRender) setTimeout(() => render(lastRender.stats, lastRender.specs), 50);
  });

  window.CareerTrackCharts = { render };
})();
