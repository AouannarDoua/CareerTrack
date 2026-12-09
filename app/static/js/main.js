/* =========================================================================
   CareerTrack — shared front-end behaviour
   ========================================================================= */
(function () {
  "use strict";

  const CSRF_TOKEN = document.querySelector('meta[name="csrf-token"]')?.content || "";

  /* ---------- Safe text helper (prevents XSS when building HTML) ---------- */
  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  /* ---------- Fetch wrapper: CSRF header, JSON, error handling ---------- */
  async function apiFetch(url, options = {}) {
    const opts = {
      method: options.method || "GET",
      credentials: "same-origin",
      headers: { Accept: "application/json", "X-Requested-With": "fetch", ...(options.headers || {}) },
    };
    if (opts.method !== "GET") {
      opts.headers["X-CSRFToken"] = CSRF_TOKEN;
    }
    if (options.body !== undefined) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(options.body);
    }
    let response;
    try {
      response = await fetch(url, opts);
    } catch (networkError) {
      const error = new Error("Erreur réseau : impossible de joindre le serveur.");
      error.status = 0;
      throw error;
    }
    let data = null;
    const type = response.headers.get("Content-Type") || "";
    if (type.includes("application/json")) {
      try { data = await response.json(); } catch (e) { data = null; }
    }
    if (!response.ok) {
      const messages = {
        400: "Requête invalide ou jeton de sécurité expiré. Rechargez la page.",
        401: "Votre session a expiré. Veuillez vous reconnecter.",
        403: "Action non autorisée.",
        404: "Élément introuvable.",
        422: "Données invalides.",
        429: "Trop de requêtes. Patientez un instant.",
        500: "Erreur serveur. Réessayez plus tard.",
      };
      const error = new Error((data && data.error) || messages[response.status] || "Une erreur est survenue.");
      error.status = response.status;
      error.data = data;
      if (response.status === 401) {
        setTimeout(() => { window.location.href = "/auth/login"; }, 1500);
      }
      throw error;
    }
    return data;
  }

  /* ---------- Toasts ---------- */
  const TOAST_STYLES = {
    success: { icon: "bi-check-circle-fill", color: "var(--ct-success)" },
    danger: { icon: "bi-x-circle-fill", color: "var(--ct-danger)" },
    error: { icon: "bi-x-circle-fill", color: "var(--ct-danger)" },
    warning: { icon: "bi-exclamation-triangle-fill", color: "var(--ct-warning)" },
    info: { icon: "bi-info-circle-fill", color: "var(--ct-info)" },
    message: { icon: "bi-info-circle-fill", color: "var(--ct-primary)" },
  };

  function decorateToast(el, category) {
    const style = TOAST_STYLES[category] || TOAST_STYLES.info;
    el.style.setProperty("--toast-color", style.color);
    el.querySelector(".toast-icon")?.classList.add(style.icon);
    const close = () => {
      el.classList.add("hide");
      setTimeout(() => el.remove(), 260);
    };
    el.querySelector(".toast-close")?.addEventListener("click", close);
    setTimeout(close, category === "danger" || category === "error" ? 7000 : 4500);
  }

  function showToast(message, category = "success") {
    const stack = document.getElementById("toastStack");
    if (!stack) return;
    const el = document.createElement("div");
    el.className = "ct-toast";
    el.setAttribute("role", "status");
    el.innerHTML = '<i class="bi toast-icon"></i><div class="toast-msg"></div>' +
      '<button type="button" class="toast-close" aria-label="Fermer"><i class="bi bi-x-lg"></i></button>';
    el.querySelector(".toast-msg").textContent = message;
    stack.appendChild(el);
    decorateToast(el, category);
  }

  document.querySelectorAll("[data-flash]").forEach((el) => decorateToast(el, el.dataset.category));

  /* ---------- Confirmation modal for destructive forms ---------- */
  const confirmModalEl = document.getElementById("confirmModal");
  let pendingForm = null;
  if (confirmModalEl && window.bootstrap) {
    const modal = bootstrap.Modal.getOrCreateInstance(confirmModalEl);
    document.addEventListener("submit", (event) => {
      const form = event.target;
      if (!(form instanceof HTMLFormElement) || !form.dataset.confirm || form.dataset.confirmed === "true") return;
      event.preventDefault();
      pendingForm = form;
      confirmModalEl.querySelector("[data-confirm-message]").textContent = form.dataset.confirm;
      confirmModalEl.querySelector("[data-confirm-title]").textContent = form.dataset.confirmTitle || "Confirmer l'action";
      modal.show();
    });
    confirmModalEl.querySelector("[data-confirm-accept]").addEventListener("click", () => {
      if (!pendingForm) return;
      pendingForm.dataset.confirmed = "true";
      modal.hide();
      if (typeof pendingForm.requestSubmit === "function") pendingForm.requestSubmit();
      else pendingForm.submit();
    });
    confirmModalEl.addEventListener("hidden.bs.modal", () => {
      if (pendingForm && pendingForm.dataset.confirmed !== "true") pendingForm = null;
    });
  }

  /* ---------- Sidebar (collapsible on desktop, off-canvas on mobile) ---------- */
  const SIDEBAR_KEY = "careertrack-sidebar-collapsed";
  const isMobile = () => window.matchMedia("(max-width: 991.98px)").matches;
  try {
    if (localStorage.getItem(SIDEBAR_KEY) === "1") document.body.classList.add("sidebar-collapsed");
  } catch (e) { /* storage unavailable */ }

  document.querySelectorAll("[data-sidebar-toggle]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (isMobile()) {
        document.body.classList.toggle("sidebar-open");
      } else {
        const collapsed = document.body.classList.toggle("sidebar-collapsed");
        try { localStorage.setItem(SIDEBAR_KEY, collapsed ? "1" : "0"); } catch (e) { /* ignore */ }
        window.dispatchEvent(new Event("resize"));
      }
    });
  });
  document.querySelectorAll("[data-sidebar-close]").forEach((el) =>
    el.addEventListener("click", () => document.body.classList.remove("sidebar-open"))
  );
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") document.body.classList.remove("sidebar-open");
  });

  /* ---------- Theme toggle ---------- */
  function refreshThemeIcons() {
    const dark = window.CareerTrackTheme?.current() === "dark";
    document.querySelectorAll("[data-theme-icon]").forEach((icon) => {
      icon.classList.toggle("bi-moon-stars", !dark);
      icon.classList.toggle("bi-sun", dark);
    });
  }
  refreshThemeIcons();
  document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const theme = window.CareerTrackTheme.toggle();
      refreshThemeIcons();
      const url = document.body.dataset.themeUrl;
      if (url) {
        try { await apiFetch(url, { method: "POST", body: { theme } }); }
        catch (err) { showToast("Le thème n'a pas pu être enregistré : " + err.message, "warning"); }
      }
    });
  });

  /* ---------- Password visibility + strength meter ---------- */
  document.querySelectorAll("[data-password-toggle]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = document.getElementById(btn.dataset.passwordToggle);
      if (!input) return;
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.querySelector("i").className = show ? "bi bi-eye-slash" : "bi bi-eye";
      btn.setAttribute("aria-label", show ? "Masquer le mot de passe" : "Afficher le mot de passe");
    });
  });
  document.querySelectorAll('input[data-strength="true"]').forEach((input) => {
    const bar = input.closest(".mb-3")?.querySelector("[data-strength-bar]");
    if (!bar) return;
    input.addEventListener("input", () => {
      const v = input.value;
      let score = 0;
      if (v.length >= 8) score++;
      if (/[A-Za-z]/.test(v) && /\d/.test(v)) score++;
      if (/[A-Z]/.test(v) && /[a-z]/.test(v)) score++;
      if (/[^A-Za-z0-9]/.test(v) || v.length >= 12) score++;
      const colors = ["var(--ct-danger)", "var(--ct-danger)", "var(--ct-warning)", "var(--ct-success)", "var(--ct-success)"];
      bar.style.width = (score * 25) + "%";
      bar.style.backgroundColor = colors[score];
    });
  });

  /* ---------- Client-side validation (Bootstrap) ---------- */
  document.querySelectorAll("form.needs-validation").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!form.checkValidity()) {
        event.preventDefault();
        event.stopImmediatePropagation();
        form.classList.add("was-validated");
        const firstInvalid = form.querySelector(":invalid");
        firstInvalid?.focus();
        showToast("Veuillez corriger les champs signalés.", "warning");
      }
    }, true);
  });

  /* ---------- Broken company logos fall back to initials ---------- */
  document.querySelectorAll("img[data-logo-fallback]").forEach((img) => {
    img.addEventListener("error", () => {
      const span = img.parentElement;
      if (span) span.textContent = img.dataset.logoFallback;
    }, { once: true });
  });

  /* ---------- Quick status change (applications table / detail) ---------- */
  document.querySelectorAll("select[data-quick-status]").forEach((select) => {
    select.dataset.previous = select.value;
    paintStatusSelect(select);
    select.addEventListener("change", async () => {
      const previous = select.dataset.previous;
      select.disabled = true;
      try {
        const data = await apiFetch(select.dataset.url, { method: "POST", body: { status: select.value } });
        select.dataset.previous = data.status;
        paintStatusSelect(select, data.status_color);
        showToast(data.message, "success");
      } catch (err) {
        select.value = previous;
        paintStatusSelect(select);
        showToast(err.message, "danger");
      } finally {
        select.disabled = false;
      }
    });
  });

  function paintStatusSelect(select, color) {
    const option = select.options[select.selectedIndex];
    const c = color || option?.dataset.color;
    if (c) {
      select.style.color = c;
      select.style.borderColor = c;
      select.style.backgroundColor = "color-mix(in srgb, " + c + " 10%, transparent)";
    }
  }

  /* ---------- Contact list filtered by the selected company ---------- */
  const companySelect = document.querySelector("select[data-company-select]");
  const contactSelect = document.querySelector("select[data-contact-select]");
  if (companySelect && contactSelect) {
    const urlTemplate = contactSelect.dataset.contactsUrl; // contains /0/
    const refreshContacts = async (keepValue) => {
      const companyId = companySelect.value;
      const current = keepValue ? contactSelect.value : "0";
      contactSelect.innerHTML = '<option value="0">— Aucun contact —</option>';
      if (!companyId || companyId === "0") return;
      try {
        const data = await apiFetch(urlTemplate.replace("/0/", "/" + encodeURIComponent(companyId) + "/"));
        data.contacts.forEach((c) => {
          const opt = document.createElement("option");
          opt.value = String(c.id);
          opt.textContent = c.position ? c.full_name + " — " + c.position : c.full_name;
          contactSelect.appendChild(opt);
        });
        if ([...contactSelect.options].some((o) => o.value === current)) contactSelect.value = current;
      } catch (err) {
        showToast("Impossible de charger les contacts : " + err.message, "danger");
      }
    };
    companySelect.addEventListener("change", () => refreshContacts(false));
    refreshContacts(true);
  }

  /* ---------- Reminder completion toggle (AJAX with form fallback) ---------- */
  document.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-reminder-toggle]");
    if (!button) return;
    event.preventDefault();
    const item = button.closest("[data-reminder-item]");
    button.disabled = true;
    try {
      const data = await apiFetch(button.dataset.url, { method: "POST", body: {} });
      if (item) {
        item.classList.toggle("completed", data.reminder.is_completed);
        item.style.opacity = "0.4";
        setTimeout(() => { item.style.opacity = ""; }, 300);
      }
      showToast(data.message, "success");
      document.dispatchEvent(new Event("ct:notifications-refresh"));
      if (button.dataset.reload === "true") setTimeout(() => window.location.reload(), 600);
    } catch (err) {
      showToast(err.message, "danger");
    } finally {
      button.disabled = false;
    }
  });

  /* ---------- Clickable table rows ---------- */
  document.querySelectorAll("tr[data-href]").forEach((row) => {
    row.addEventListener("click", (event) => {
      if (event.target.closest("a, button, select, input, form, label")) return;
      window.location.href = row.dataset.href;
    });
    row.style.cursor = "pointer";
  });

  /* ---------- Auto-submit filters ---------- */
  document.querySelectorAll("form[data-autosubmit] select").forEach((select) => {
    select.addEventListener("change", () => select.form.requestSubmit ? select.form.requestSubmit() : select.form.submit());
  });

  /* ---------- "Previous page" buttons (error pages) ---------- */
  document.querySelectorAll("[data-history-back]").forEach((link) => {
    link.addEventListener("click", (event) => {
      if (window.history.length > 1) {
        event.preventDefault();
        window.history.back();
      }
    });
  });

  /* ---------- Bootstrap tooltips ---------- */
  if (window.bootstrap) {
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach((el) => new bootstrap.Tooltip(el));
  }

  window.CareerTrack = { apiFetch, showToast, escapeHtml, csrfToken: CSRF_TOKEN };
})();
