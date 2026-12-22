document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-modal-open]").forEach(button => {
    button.addEventListener("click", () => {
      const modal = document.getElementById(button.dataset.modalOpen);
      if (modal) modal.classList.add("show");
    });
  });
  document.querySelectorAll("[data-modal-close]").forEach(button => {
    button.addEventListener("click", () => button.closest(".modal-backdrop")?.classList.remove("show"));
  });
  document.querySelectorAll(".modal-backdrop").forEach(backdrop => {
    backdrop.addEventListener("click", e => {
      if (e.target === backdrop) backdrop.classList.remove("show");
    });
  });
  document.querySelectorAll(".flash button").forEach(button => {
    button.addEventListener("click", () => button.parentElement.remove());
  });
});

  const dueInput = document.querySelector('input[name="due_date"]');
  if (dueInput && !dueInput.value) {
    const d = new Date(); d.setDate(d.getDate() + 14);
    dueInput.value = `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`;
  }
