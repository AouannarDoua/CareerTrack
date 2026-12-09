/* CareerTrack — analytics period selector. */
(function () {
  "use strict";
  const form = document.getElementById("periodForm");
  if (!form) return;
  const select = form.querySelector("#period");
  const ranges = form.querySelectorAll(".custom-range");
  select.addEventListener("change", () => {
    const custom = select.value === "custom";
    ranges.forEach((el) => el.classList.toggle("d-none", !custom));
    if (!custom) form.requestSubmit ? form.requestSubmit() : form.submit();
  });
  form.addEventListener("submit", () => {
    if (select.value !== "custom") ranges.forEach((el) => el.querySelectorAll("input").forEach((i) => { i.disabled = true; }));
  });
})();
