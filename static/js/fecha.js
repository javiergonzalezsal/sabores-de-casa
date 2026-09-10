(function () {
  document.querySelectorAll(".filtro-fecha input[type='date']").forEach((input) => {
    const abrir = () => {
      try {
        if (typeof input.showPicker === "function") {
          input.showPicker();
        }
      } catch (e) {
        input.focus();
      }
    };

    input.addEventListener("mousedown", (ev) => {
      if (ev.button !== 0) return;
      ev.preventDefault();
      input.focus();
      abrir();
    });

    input.addEventListener("click", (ev) => {
      ev.preventDefault();
      abrir();
    });

    input.addEventListener("keydown", (ev) => {
      if (ev.key === "Tab" || ev.key === "Enter" || ev.key === "Escape") return;
      if (ev.key === " " || ev.key === "ArrowDown") {
        ev.preventDefault();
        abrir();
        return;
      }
      ev.preventDefault();
    });
  });
})();
