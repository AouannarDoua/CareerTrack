/* CareerTrack — Kanban drag-and-drop (SortableJS) with secure AJAX persistence.
   If the server refuses the change, the card is moved back to its original position. */
(function () {
  "use strict";
  const board = document.querySelector("[data-kanban-board]");
  if (!board || !window.Sortable || !window.CareerTrack) return;
  const { apiFetch, showToast } = window.CareerTrack;
  const moveUrl = board.dataset.moveUrl;

  function refreshColumn(list) {
    const column = list.closest(".kanban-column");
    const count = list.querySelectorAll(".kanban-card").length;
    const badge = column.querySelector("[data-kanban-count]");
    if (badge) badge.textContent = String(count);
    const empty = list.querySelector(".kanban-empty");
    if (empty) empty.classList.toggle("d-none", count > 0);
  }

  function restore(item, fromList, oldIndex) {
    const cards = [...fromList.querySelectorAll(".kanban-card")].filter((c) => c !== item);
    const reference = cards[oldIndex] || fromList.querySelector(".kanban-empty");
    fromList.insertBefore(item, reference || null);
  }

  board.querySelectorAll("[data-kanban-list]").forEach((list) => {
    refreshColumn(list);
    Sortable.create(list, {
      group: "applications",
      animation: 180,
      draggable: ".kanban-card",
      filter: ".kanban-empty",
      ghostClass: "kanban-ghost",
      chosenClass: "kanban-chosen",
      dragClass: "kanban-drag",
      delayOnTouchOnly: true,
      delay: 120,
      onMove(evt) {
        board.querySelectorAll(".kanban-column").forEach((c) => c.classList.remove("drag-over"));
        evt.to.closest(".kanban-column")?.classList.add("drag-over");
      },
      async onEnd(evt) {
        board.querySelectorAll(".kanban-column").forEach((c) => c.classList.remove("drag-over"));
        const item = evt.item;
        const fromList = evt.from;
        const toList = evt.to;
        refreshColumn(fromList);
        refreshColumn(toList);
        if (fromList === toList) return;

        const newStatus = toList.dataset.status;
        item.classList.add("is-saving");
        try {
          const data = await apiFetch(moveUrl, {
            method: "POST",
            body: { application_id: Number(item.dataset.id), status: newStatus },
          });
          item.style.setProperty("--col-color", data.status_color);
          item.classList.add("just-moved");
          setTimeout(() => item.classList.remove("just-moved"), 400);
          showToast(data.message, "success");
        } catch (err) {
          restore(item, fromList, evt.oldDraggableIndex ?? evt.oldIndex);
          refreshColumn(fromList);
          refreshColumn(toList);
          showToast("Déplacement annulé : " + err.message, "danger");
        } finally {
          item.classList.remove("is-saving");
        }
      },
    });
  });

  /* Quick text filter on the board */
  const filter = document.querySelector("[data-kanban-filter]");
  if (filter) {
    filter.addEventListener("input", () => {
      const term = filter.value.trim().toLowerCase();
      board.querySelectorAll(".kanban-card").forEach((card) => {
        card.classList.toggle("d-none", term && !card.dataset.search.includes(term));
      });
    });
  }
})();
