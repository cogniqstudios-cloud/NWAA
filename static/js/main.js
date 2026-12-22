const byId = (id) => document.getElementById(id);
byId("menu")?.addEventListener("click", (e) =>
  e.target.setAttribute("aria-expanded", byId("nav").classList.toggle("open")),
);
byId("zoom")?.addEventListener("click", () =>
  document.querySelector(".slide").classList.toggle("large"),
);
if (byId("code") && location.hash) {
  byId("code").value = location.hash.slice(1);
  history.replaceState(null, "", location.pathname);
}
byId("filter")?.addEventListener("input", (e) =>
  document
    .querySelectorAll(".member")
    .forEach(
      (m) =>
        (m.style.display = m.textContent
          .toLowerCase()
          .includes(e.target.value.toLowerCase())
          ? ""
          : "none"),
    ),
);
document.querySelectorAll("[data-copy]").forEach(
  (btn) =>
    (btn.onclick = async () => {
      const field = byId(btn.dataset.copy);
      try {
        await navigator.clipboard.writeText(field.value);
        btn.textContent = "Copied";
      } catch {
        field.select();
        btn.textContent = "Press Ctrl+C";
      }
    }),
);
document
  .querySelectorAll("[data-confirm]")
  .forEach((btn) => (btn.onclick = () => confirm(btn.dataset.confirm)));
byId("present")?.addEventListener("click", () => {
  byId("screen").querySelector("p").textContent = byId("spoken").value;
  byId("screen").showModal();
});
const paper = byId("paper");
if (paper) {
  let timer,
    dirty = false,
    busy = false;
  const status = byId("save");
  async function save() {
    if (busy || !dirty) return;
    busy = true;
    dirty = false;
    status.textContent = "Saving…";
    const data = new FormData(paper);
    data.set("action", "automatic");
    try {
      const r = await fetch(location.pathname, { method: "POST", body: data });
      if (!r.ok) throw Error();
      paper.elements.revision.value = (await r.json()).revision;
      status.textContent = dirty ? "Unsaved changes" : "Draft saved";
    } catch {
      dirty = true;
      status.textContent =
        "Save failed. Keep this tab open and check your connection or session.";
    } finally {
      busy = false;
      if (dirty && status.textContent === "Unsaved changes")
        timer = setTimeout(save, 1000);
    }
  }
  paper.addEventListener("input", () => {
    dirty = true;
    status.textContent = "Unsaved changes";
    clearTimeout(timer);
    timer = setTimeout(save, 1000);
  });
  paper.addEventListener("submit", (e) => {
    if (busy) {
      e.preventDefault();
      status.textContent = "Saving. Please try again in a moment.";
      return;
    }
    clearTimeout(timer);
    dirty = false;
  });
  window.addEventListener("beforeunload", (e) => {
    if (dirty || busy) {
      e.preventDefault();
      e.returnValue = "";
    }
  });
}
