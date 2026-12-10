document.addEventListener("DOMContentLoaded", () => {
  const formsEliminar = document.querySelectorAll(".form-eliminar-lectura");
  formsEliminar.forEach((form) => {
    form.addEventListener("submit", (e) => {
      const ok = confirm(
        "¿Seguro que deseas eliminar esta lectura? Se recalculará el consumo de las lecturas posteriores."
      );
      if (!ok) {
        e.preventDefault();
      }
    });
  });

  const btnLimpiar = document.getElementById("btn-limpiar-filtros");
  if (btnLimpiar) {
    btnLimpiar.addEventListener("click", () => {
      window.location.href = window.location.pathname;
    });
  }
});