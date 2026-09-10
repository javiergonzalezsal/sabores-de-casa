(function () {
  const grid = document.getElementById("grid-platillos");
  const form = document.getElementById("form-comanda");
  const hiddenId = document.getElementById("platillo_id");
  const texto = document.getElementById("seleccion-texto");
  const precio = document.getElementById("seleccion-precio");
  const cantidad = document.getElementById("cantidad");
  const btn = document.getElementById("btn-registrar");
  const chips = document.getElementById("chips-cat");
  const vacio = document.getElementById("sin-categoria");
  if (!grid || !form) return;

  const FILTRO_KEY = "sabores_comanda_cat";
  const fmt = new Intl.NumberFormat("es-MX", {
    style: "currency",
    currency: "MXN",
    minimumFractionDigits: 2,
  });

  let precioUnitario = 0;
  let filtroActual = "todos";

  function categoriaDe(el) {
    return (el.getAttribute("data-cat") || "").trim();
  }

  function leerFiltroGuardado() {
    try {
      return sessionStorage.getItem(FILTRO_KEY) || "todos";
    } catch (e) {
      return "todos";
    }
  }

  function guardarFiltro(cat) {
    try {
      sessionStorage.setItem(FILTRO_KEY, cat);
    } catch (e) {
      /* el filtro sigue aplicando en esta página */
    }
  }

  function aplicarFiltro(cat) {
    const filtro = cat || "todos";
    filtroActual = filtro;
    let visibles = 0;
    grid.querySelectorAll(".platillo-btn").forEach((b) => {
      const coincide = filtro === "todos" || categoriaDe(b) === filtro;
      b.hidden = !coincide;
      b.classList.toggle("is-oculto", !coincide);
      b.style.display = coincide ? "" : "none";
      if (coincide) visibles += 1;
    });
    if (vacio) vacio.hidden = visibles > 0;
    if (chips) {
      chips.querySelectorAll(".chip").forEach((c) => {
        c.classList.toggle("activo", categoriaDe(c) === filtro);
      });
    }
    guardarFiltro(filtro);
  }

  function actualizarTotal() {
    const n = Number(cantidad.value || 0);
    if (!hiddenId.value || n < 1) {
      precio.textContent = "";
      return;
    }
    precio.textContent = fmt.format(precioUnitario * n);
  }

  grid.addEventListener("click", (ev) => {
    const boton = ev.target.closest(".platillo-btn");
    if (!boton || boton.hidden || boton.classList.contains("is-oculto")) return;
    grid.querySelectorAll(".platillo-btn").forEach((b) => b.classList.remove("activo"));
    boton.classList.add("activo");
    hiddenId.value = boton.dataset.id;
    texto.textContent = boton.dataset.nombre;
    precioUnitario = Number(boton.dataset.precio || 0);
    btn.disabled = false;
    actualizarTotal();
    aplicarFiltro(filtroActual);
  });

  document.querySelectorAll(".btn-step").forEach((b) => {
    b.addEventListener("click", () => {
      const paso = Number(b.dataset.step);
      const n = Math.min(50, Math.max(1, Number(cantidad.value || 1) + paso));
      cantidad.value = String(n);
      actualizarTotal();
    });
  });
  cantidad.addEventListener("input", actualizarTotal);

  if (chips) {
    chips.addEventListener("click", (ev) => {
      const chip = ev.target.closest(".chip");
      if (!chip) return;
      aplicarFiltro(categoriaDe(chip));
    });
    let inicial = leerFiltroGuardado();
    if (!chips.querySelector('.chip[data-cat="' + inicial + '"]')) {
      inicial = "todos";
    }
    aplicarFiltro(inicial);
  }

  form.addEventListener("submit", (ev) => {
    if (!hiddenId.value) {
      ev.preventDefault();
      texto.textContent = "Elige un platillo a la izquierda";
    }
  });
})();
