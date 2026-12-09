/* CareerTrack — in-app notification bell (overdue and upcoming reminders). */
(function () {
  "use strict";
  const menu = document.querySelector("[data-notifications-url]");
  if (!menu || !window.CareerTrack) return;

  const { apiFetch, escapeHtml } = window.CareerTrack;
  const countBadge = document.querySelector("[data-notif-count]");
  const sidebarBadge = document.querySelector("[data-notif-sidebar-count]");
  const list = menu.querySelector("[data-notif-list]");
  const url = menu.dataset.notificationsUrl;
  const REFRESH_MS = 60000;

  function setCount(count) {
    [countBadge, sidebarBadge].forEach((badge) => {
      if (!badge) return;
      badge.textContent = count > 99 ? "99+" : String(count);
      badge.classList.toggle("d-none", count === 0);
    });
  }

  function render(data) {
    setCount(data.count);
    if (!data.items.length) {
      list.innerHTML = '<div class="notif-empty"><i class="bi bi-check2-circle fs-3 d-block mb-1 text-success"></i>' +
        "Aucun rappel en retard ou imminent.</div>";
      return;
    }
    list.innerHTML = data.items.map((item) => {
      const color = item.is_overdue ? "var(--ct-danger)" : "var(--ct-warning)";
      const state = item.is_overdue ? '<span class="overdue-label">En retard</span>' : "Bientôt";
      return '<a class="notif-item" href="' + escapeHtml(item.url) + '">' +
        '<span class="notif-dot" style="background:' + color + '"></span>' +
        '<span class="flex-grow-1 min-w-0"><span class="d-block fw-semibold text-truncate">' + escapeHtml(item.title) + "</span>" +
        '<span class="d-block small text-secondary">' + escapeHtml(item.type_label) + " · " + escapeHtml(item.date_label) + " · " + state + "</span></span></a>";
    }).join("") + (data.count > data.items.length
      ? '<div class="notif-empty small">+ ' + (data.count - data.items.length) + " autre(s) rappel(s)</div>" : "");
  }

  async function load() {
    try {
      render(await apiFetch(url));
    } catch (err) {
      list.innerHTML = '<div class="notif-empty text-danger small">' + escapeHtml(err.message) + "</div>";
    }
  }

  load();
  setInterval(() => { if (!document.hidden) load(); }, REFRESH_MS);
  document.addEventListener("ct:notifications-refresh", load);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) load(); });
})();
