// Interfaz del demostrador. De momento: comprobar el backend y preparar el menú.

const estadoServidor = document.getElementById("estado-servidor");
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

document.querySelectorAll("[data-accion]").forEach((boton) => {
  boton.addEventListener("click", () => {
    aviso.textContent = `«${boton.textContent}» todavía no está implementado.`;
  });
});

comprobarServidor();