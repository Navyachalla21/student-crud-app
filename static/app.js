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
