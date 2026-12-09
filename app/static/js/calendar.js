/* CareerTrack — interactive calendar (FullCalendar) fed by the JSON API. */
(function () {
  "use strict";
  const el = document.getElementById("calendar");
  if (!el || !window.FullCalendar || !window.CareerTrack) return;
  const { apiFetch, showToast } = window.CareerTrack;

  const detailModalEl = document.getElementById("eventModal");
  const reminderModalEl = document.getElementById("reminderModal");
  const detailModal = bootstrap.Modal.getOrCreateInstance(detailModalEl);
  const reminderModal = bootstrap.Modal.getOrCreateInstance(reminderModalEl);
  const reminderForm = document.getElementById("calendarReminderForm");

  const pad = (n) => String(n).padStart(2, "0");
  const toLocalInput = (d) =>
    d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + "T" + pad(d.getHours()) + ":" + pad(d.getMinutes());

  const mobile = window.matchMedia("(max-width: 767.98px)").matches;

  const calendar = new FullCalendar.Calendar(el, {
    locale: "fr",
    firstDay: 1,
    height: "auto",
    initialView: mobile ? "listWeek" : "dayGridMonth",
    headerToolbar: mobile
      ? { left: "prev,next", center: "title", right: "today" }
      : { left: "prev,next today", center: "title", right: "dayGridMonth,timeGridWeek,timeGridDay,listWeek" },
    footerToolbar: mobile ? { center: "dayGridMonth,timeGridWeek,timeGridDay,listWeek" } : undefined,
    buttonText: { today: "Aujourd'hui", month: "Mois", week: "Semaine", day: "Jour", list: "Liste" },
    nowIndicator: true,
    dayMaxEvents: 3,
    eventTimeFormat: { hour: "2-digit", minute: "2-digit", hour12: false },
    slotMinTime: "07:00:00",
    slotMaxTime: "21:00:00",
    events(info, success, failure) {
      const url = el.dataset.eventsUrl + "?start=" + encodeURIComponent(info.startStr.slice(0, 10)) +
        "&end=" + encodeURIComponent(info.endStr.slice(0, 10));
      apiFetch(url).then(success).catch((err) => {
        showToast("Chargement du calendrier impossible : " + err.message, "danger");
        failure(err);
      });
    },
    eventClick(info) {
      info.jsEvent.preventDefault();
      showDetails(info.event);
    },
    dateClick(info) {
      openReminderModal(info.date, info.allDay);
    },
  });
  calendar.render();

  function setText(selector, value) {
    const node = detailModalEl.querySelector(selector);
    if (!node) return;
    node.textContent = value || "—";
    node.closest("[data-row]")?.classList.toggle("d-none", !value);
  }

  function showDetails(event) {
    const p = event.extendedProps;
    const fmt = new Intl.DateTimeFormat("fr-FR", event.allDay
      ? { dateStyle: "full" } : { dateStyle: "full", timeStyle: "short" });
    detailModalEl.querySelector("[data-ev-color]").style.background = event.backgroundColor;
    setText("[data-ev-title]", event.title);
    setText("[data-ev-type]", p.type_label);
    setText("[data-ev-date]", fmt.format(event.start));
    setText("[data-ev-company]", p.company);
    setText("[data-ev-job]", p.job_title);
    setText("[data-ev-status]", p.status);
    setText("[data-ev-description]", p.description);

    const link = detailModalEl.querySelector("[data-ev-link]");
    link.href = p.url || "#";
    link.classList.toggle("d-none", !p.url);
    link.querySelector("span").textContent = p.reminder_id ? "Modifier le rappel" : "Voir la candidature";

    const toggle = detailModalEl.querySelector("[data-ev-toggle]");
    toggle.classList.toggle("d-none", !p.reminder_id);
    if (p.reminder_id) {
      toggle.dataset.url = el.dataset.completeUrl.replace("/0/", "/" + p.reminder_id + "/");
      toggle.querySelector("span").textContent = p.is_completed ? "Marquer comme non terminé" : "Marquer comme terminé";
    }
    detailModal.show();
  }

  detailModalEl.querySelector("[data-ev-toggle]").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const data = await apiFetch(btn.dataset.url, { method: "POST", body: {} });
      showToast(data.message, "success");
      detailModal.hide();
      calendar.refetchEvents();
      document.dispatchEvent(new Event("ct:notifications-refresh"));
    } catch (err) {
      showToast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  });

  function clearErrors() {
    reminderForm.querySelectorAll(".is-invalid").forEach((f) => f.classList.remove("is-invalid"));
    reminderForm.querySelectorAll("[data-error-for]").forEach((f) => { f.textContent = ""; });
  }

  function openReminderModal(date, allDay) {
    reminderForm.reset();
    clearErrors();
    const d = new Date(date);
    if (allDay) d.setHours(9, 0, 0, 0);
    reminderForm.elements["reminder_date"].value = toLocalInput(d);
    reminderModal.show();
  }

  document.querySelectorAll("[data-open-reminder]").forEach((btn) =>
    btn.addEventListener("click", () => openReminderModal(new Date(), true))
  );

  reminderForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors();
    if (!reminderForm.checkValidity()) {
      reminderForm.classList.add("was-validated");
      return;
    }
    const payload = Object.fromEntries(new FormData(reminderForm).entries());
    delete payload.csrf_token;
    const submit = reminderForm.querySelector("[type=submit]");
    submit.disabled = true;
    try {
      const data = await apiFetch(reminderForm.dataset.url, { method: "POST", body: payload });
      showToast(data.message, "success");
      reminderModal.hide();
      reminderForm.classList.remove("was-validated");
      calendar.refetchEvents();
      document.dispatchEvent(new Event("ct:notifications-refresh"));
    } catch (err) {
      const errors = (err.data && err.data.errors) || {};
      Object.entries(errors).forEach(([name, message]) => {
        reminderForm.elements[name]?.classList.add("is-invalid");
        const holder = reminderForm.querySelector('[data-error-for="' + name + '"]');
        if (holder) holder.textContent = message;
      });
      showToast(err.message, "danger");
    } finally {
      submit.disabled = false;
    }
  });
})();
