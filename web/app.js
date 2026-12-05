// Interfaz del demostrador: estado del sistema, navegación y grabación de audio.

// --- Elementos de la página ---
const estadoServidor = document.getElementById("estado-servidor");
const estadoMicrofono = document.getElementById("estado-microfono");
const aviso = document.getElementById("aviso");

const pantallaInicio = document.getElementById("pantalla-inicio");
const pantallaGrabacion = document.getElementById("pantalla-grabacion");

const estadoGrabacion = document.getElementById("estado-grabacion");
const cronometro = document.getElementById("cronometro");
const botonGrabar = document.getElementById("boton-grabar");
const botonDetener = document.getElementById("boton-detener");
const bloqueRevision = document.getElementById("bloque-revision");
const reproductor = document.getElementById("reproductor");
const botonEnviar = document.getElementById("boton-enviar");
const botonDescartar = document.getElementById("boton-descartar");
const botonVolver = document.getElementById("boton-volver");
const resultadoEnvio = document.getElementById("resultado-envio");
const bloqueTranscripcion = document.getElementById("bloque-transcripcion");
const textoTranscripcion = document.getElementById("texto-transcripcion");
const datosTranscripcion = document.getElementById("datos-transcripcion");

// --- Estado de la grabación ---
let grabador = null;
let fragmentos = [];
let audioGrabado = null;
let inicioGrabacion = 0;
let temporizador = null;

// --- Comprobaciones iniciales ---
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

function microfonoDisponible() {
  return (
    window.isSecureContext &&
    Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia) &&
    typeof window.MediaRecorder !== "undefined"
  );
}

function comprobarMicrofono() {
  if (microfonoDisponible()) {
    estadoMicrofono.textContent = "Micrófono disponible para grabar";
    estadoMicrofono.className = "estado estado--ok";
  } else if (!window.isSecureContext) {
    estadoMicrofono.textContent = "Micrófono no disponible: la conexión no es segura (se necesita HTTPS)";
    estadoMicrofono.className = "estado estado--error";
  } else {
    estadoMicrofono.textContent = "Este navegador no permite grabar audio";
    estadoMicrofono.className = "estado estado--error";
  }
}

// --- Navegación entre pantallas ---
function mostrarPantalla(pantalla) {
  pantallaInicio.hidden = pantalla !== "inicio";
  pantallaGrabacion.hidden = pantalla !== "grabacion";
}

document.querySelectorAll("[data-accion]").forEach((boton) => {
  boton.addEventListener("click", () => {
    if (boton.dataset.accion === "nuevo") {
      reiniciarGrabacion();
      mostrarPantalla("grabacion");
      return;
    }
    aviso.textContent = `«${boton.textContent}» todavía no está implementado.`;
  });
});

botonVolver.addEventListener("click", () => {
  if (grabador && grabador.state === "recording") grabador.stop();
  reiniciarGrabacion();
  mostrarPantalla("inicio");
});

// --- Grabación ---
function elegirFormato() {
  // Chrome en Android suele usar webm/opus; Safari usa mp4.
  const candidatos = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
  return candidatos.find((tipo) => MediaRecorder.isTypeSupported(tipo)) || "";
}

function formatearTiempo(milisegundos) {
  const segundos = Math.floor(milisegundos / 1000);
  const mm = String(Math.floor(segundos / 60)).padStart(2, "0");
  const ss = String(segundos % 60).padStart(2, "0");
  return `${mm}:${ss}`;
}

// tipo: "" | "grabando" | "procesando" | "ok" | "error"
function ponerEstado(texto, tipo = "") {
  estadoGrabacion.textContent = texto;
  estadoGrabacion.className = tipo ? `estado-grabacion estado-grabacion--${tipo}` : "estado-grabacion";
}

function reiniciarGrabacion() {
  clearInterval(temporizador);
  fragmentos = [];
  audioGrabado = null;
  if (reproductor.src) URL.revokeObjectURL(reproductor.src);
  reproductor.removeAttribute("src");
  cronometro.textContent = "00:00";
  botonGrabar.hidden = false;
  botonDetener.hidden = true;
  bloqueRevision.hidden = true;
  botonEnviar.disabled = false;
  resultadoEnvio.textContent = "";
  bloqueTranscripcion.hidden = true;
  textoTranscripcion.value = "";
  datosTranscripcion.textContent = "";
  ponerEstado("Preparado para grabar");
}

botonGrabar.addEventListener("click", async () => {
  if (!microfonoDisponible()) {
    ponerEstado("El micrófono no está disponible en esta conexión.", "error");
    return;
  }
  try {
    const flujo = await navigator.mediaDevices.getUserMedia({ audio: true });
    const formato = elegirFormato();
    grabador = formato ? new MediaRecorder(flujo, { mimeType: formato }) : new MediaRecorder(flujo);
    fragmentos = [];

    grabador.addEventListener("dataavailable", (evento) => {
      if (evento.data && evento.data.size > 0) fragmentos.push(evento.data);
    });

    grabador.addEventListener("stop", () => {
      clearInterval(temporizador);
      flujo.getTracks().forEach((pista) => pista.stop()); // apaga el micrófono
      audioGrabado = new Blob(fragmentos, { type: grabador.mimeType || "audio/webm" });
      reproductor.src = URL.createObjectURL(audioGrabado);
      botonDetener.hidden = true;
      bloqueRevision.hidden = false;
      ponerEstado(`Grabación terminada (${formatearTiempo(Date.now() - inicioGrabacion)}). Escúchala antes de transcribirla.`);
    });

    grabador.start();
    inicioGrabacion = Date.now();
    temporizador = setInterval(() => {
      cronometro.textContent = formatearTiempo(Date.now() - inicioGrabacion);
    }, 250);

    botonGrabar.hidden = true;
    botonDetener.hidden = false;
    ponerEstado("Grabando…", "grabando");
  } catch (error) {
    if (error.name === "NotAllowedError") {
      ponerEstado("Permiso de micrófono denegado. Actívalo en los ajustes del sitio en Chrome.", "error");
    } else {
      ponerEstado(`No se pudo iniciar la grabación (${error.name}).`, "error");
    }
  }
});

botonDetener.addEventListener("click", () => {
  if (grabador && grabador.state === "recording") grabador.stop();
});

botonDescartar.addEventListener("click", reiniciarGrabacion);

// --- Transcripción (el servidor procesa el audio en memoria y no lo guarda) ---
botonEnviar.addEventListener("click", async () => {
  if (!audioGrabado) return;
  botonEnviar.disabled = true;
  botonDescartar.disabled = true;
  resultadoEnvio.textContent = "";
  ponerEstado("Transcribiendo… puede tardar unos segundos", "procesando");

  const extension = audioGrabado.type.includes("mp4") ? "m4a" : audioGrabado.type.includes("ogg") ? "ogg" : "webm";
  const formulario = new FormData();
  formulario.append("audio", audioGrabado, `grabacion.${extension}`);

  try {
    const respuesta = await fetch("/api/transcribir", { method: "POST", body: formulario });
    const datos = await respuesta.json().catch(() => ({}));
    if (!respuesta.ok) throw new Error(datos.detail || `Error del servidor (HTTP ${respuesta.status})`);

    textoTranscripcion.value = datos.texto;
    const minutos = formatearTiempo(datos.duracion_segundos * 1000);
    datosTranscripcion.textContent =
      `Audio de ${minutos} · procesado en ${datos.segundos_proceso} s · ${datos.proveedor} / ${datos.modelo}`;
    bloqueTranscripcion.hidden = false;
    ponerEstado("✓ Transcripción lista. Revísala.", "ok");
  } catch (error) {
    ponerEstado("✗ No se pudo transcribir", "error");
    resultadoEnvio.textContent = String(error.message || error);
    botonEnviar.disabled = false;
  } finally {
    botonDescartar.disabled = false;
  }
});

// --- Arranque ---
comprobarServidor();
comprobarMicrofono();
