const dlg = document.getElementById("confirm");
if (dlg) {
  document.querySelectorAll("[data-delete]").forEach(btn => btn.addEventListener("click", () => {
    document.getElementById("confirm-form").action = btn.dataset.delete;
    document.getElementById("confirm-name").textContent = btn.dataset.name;
    dlg.showModal();
  }));
  document.getElementById("confirm-cancel").addEventListener("click", () => dlg.close());
  dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });
}
setTimeout(() => document.querySelectorAll(".toast").forEach(t => t.classList.add("gone")), 4000);

const f = document.querySelector("[data-courses]");
if (f) {
  const map = JSON.parse(f.dataset.courses), E = f.elements;
  const fill = (sel, opts, ph) => {
    const keep = sel.value || sel.dataset.selected || "";
    sel.dataset.selected = ""; sel.innerHTML = ""; sel.add(new Option(ph, ""));
    opts.forEach(([v, l]) => sel.add(new Option(l, v)));
    sel.value = keep; if (sel.value !== keep) sel.value = "";
  };
  const sems = () => { const y = +E.year.value;
    fill(E.semester, y ? [[2*y-1, "Semester " + (2*y-1)], [2*y, "Semester " + 2*y]] : [], "Choose a semester"); };
  const years = () => { const n = map[E.course.value] || 0;
    fill(E.year, Array.from({length: n}, (_, i) => [i+1, "Year " + (i+1)]), "Choose a year"); sems(); };
  E.course.addEventListener("change", () => { E.year.value = ""; years(); });
  E.year.addEventListener("change", () => { E.semester.value = ""; sems(); });
  years();
}
