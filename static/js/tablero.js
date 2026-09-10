(function () {
  const nodo = document.getElementById("datos-grafica");
  const canvas = document.getElementById("grafica-periodo");
  if (!nodo || !canvas || typeof Chart === "undefined") return;

  const grafica = JSON.parse(nodo.textContent || "{}");
  const filas = grafica.filas || [];
  const reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const etiquetas = filas.map((f) => f.etiqueta);
  const valores = filas.map((f) => f.venta);
  const colores = filas.map((f) => (f.pico ? "#e8893a" : "#6a4634"));
  const crema = "#f6eadc";
  const dim = "#d7c3ae";
  const rejilla = "rgba(246, 234, 220, 0.08)";
  const picoTxt = grafica.leyenda_pico || "Pico";
  const restoTxt = grafica.leyenda_resto || "Resto";

  const fmt = new Intl.NumberFormat("es-MX", {
    style: "currency",
    currency: "MXN",
    minimumFractionDigits: 2,
  });

  Chart.defaults.color = dim;
  Chart.defaults.borderColor = rejilla;
  Chart.defaults.font.family = '"Segoe UI", Calibri, Arial, sans-serif';
  Chart.defaults.font.size = 13;

  new Chart(canvas, {
    type: "bar",
    data: {
      labels: etiquetas,
      datasets: [
        {
          label: "Venta",
          data: valores,
          backgroundColor: colores,
          borderWidth: 0,
          borderRadius: 4,
          maxBarThickness: filas.length > 16 ? 22 : 36,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: reducir ? 0 : 600, easing: "easeOutQuart" },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#231811",
          titleColor: crema,
          bodyColor: crema,
          borderColor: "#e8893a",
          borderWidth: 1,
          padding: 10,
          displayColors: false,
          callbacks: {
            title: (items) => {
              if (!items[0]) return "";
              const fila = filas[items[0].dataIndex];
              const nombre = (fila && (fila.etiqueta_hover || fila.etiqueta)) || items[0].label;
              const monto = fmt.format((fila && fila.venta) || items[0].parsed.y || 0);
              return nombre + " · " + monto;
            },
            label: (item) => {
              const fila = filas[item.dataIndex];
              return fila && fila.pico ? picoTxt : restoTxt;
            },
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: {
            color: dim,
            maxRotation: 0,
            autoSkip: false,
            callback: function (_valor, indice) {
              const fila = filas[indice];
              if (!fila) return "";
              return fila.mostrar_etiqueta === false ? "" : fila.etiqueta;
            },
          },
        },
        y: {
          beginAtZero: true,
          grid: { color: rejilla },
          ticks: {
            color: dim,
            callback: (v) => fmt.format(v).replace(".00", ""),
          },
        },
      },
    },
  });
})();
