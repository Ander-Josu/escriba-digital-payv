// Interfaz del demostrador. De momento: comprobar el backend, el micrófono y preparar el menú.

const estadoServidor = document.getElementById("estado-servidor");
const estadoMicrofono = document.getElementById("estado-microfono");
const aviso = document.getElementById("aviso");

async function comprobarServidor() {
  try {
    const respuesta = await fetch("/api/salud");
    if (!respuesta.ok) throw new Error(`HTTP ${respuesta.status}`);
    const datos = await respuesta.json();
    estadoServidor.textContent = `Conectado al servidor (versión ${datos.version})`;
    estadoServidor.className = "estado estado--ok";
  } catch (error) {
    estadoServidor.textContent = "No hay conexión con el servidor";
    estadoServidor.className = "estado estado--error";
  }
}

function comprobarMicrofono() {
  // El navegador solo permite el micrófono en un contexto seguro (HTTPS o localhost).
  const seguro = window.isSecureContext;
  const disponible = Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
  const grabadorDisponible = typeof window.MediaRecorder !== "undefined";

  if (seguro && disponible && grabadorDisponible) {
    estadoMicrofono.textContent = "Micrófono disponible para grabar";
    estadoMicrofono.className = "estado estado--ok";
  } else if (!seguro) {
    estadoMicrofono.textContent = "Micrófono no disponible: la conexión no es segura (se necesita HTTPS)";
    estadoMicrofono.className = "estado estado--error";
  } else {
    estadoMicrofono.textContent = "Este navegador no permite grabar audio";
    estadoMicrofono.className = "estado estado--error";
  }
}

document.querySelectorAll("[data-accion]").forEach((boton) => {
  boton.addEventListener("click", () => {
    aviso.textContent = `«${boton.textContent}» todavía no está implementado.`;
  });
});

comprobarServidor();
comprobarMicrofono();