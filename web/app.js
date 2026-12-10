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
const botonSubir = document.getElementById("boton-subir");
const archivoAudio = document.getElementById("archivo-audio");
const bloqueRevision = document.getElementById("bloque-revision");
const reproductor = document.getElementById("reproductor");
const botonEnviar = document.getElementById("boton-enviar");
const botonDescartar = document.getElementById("boton-descartar");
const botonVolver = document.getElementById("boton-volver");
const resultadoEnvio = document.getElementById("resultado-envio");
const bloqueTranscripcion = document.getElementById("bloque-transcripcion");
const textoTranscripcion = document.getElementById("texto-transcripcion");
const datosTranscripcion = document.getElementById("datos-transcripcion");
const cajaAvisosTranscripcion = document.getElementById("caja-avisos-transcripcion");
const listaAvisosTranscripcion = document.getElementById("lista-avisos-transcripcion");
const botonGenerar = document.getElementById("boton-generar");
const estadoGeneracion = document.getElementById("estado-generacion");
const bloqueBorrador = document.getElementById("bloque-borrador");
const cajaAvisos = document.getElementById("caja-avisos");
const listaAvisos = document.getElementById("lista-avisos");
const cajaPendientes = document.getElementById("caja-pendientes");
const listaPendientes = document.getElementById("lista-pendientes");
const formularioPayv = document.getElementById("formulario-payv");
const cajaPropuestas = document.getElementById("caja-propuestas");
const listaPropuestas = document.getElementById("lista-propuestas");
const noMencionado = document.getElementById("no-mencionado");
const datosGeneracion = document.getElementById("datos-generacion");
const casillaRevisado = document.getElementById("casilla-revisado");
const botonPdf = document.getElementById("boton-pdf");
const estadoPdf = document.getElementById("estado-pdf");

// Estructura de la plantilla Proyecto_PAyV.pdf (15 campos en 5 bloques).
const BLOQUES_PAYV = [
  { titulo: "Datos básicos", campos: [
    ["nombreCompleto", "Nombre completo", "corto"],
    ["comoQuiereQueLeLlamen", "Cómo quiere que le llamen", "corto"],
    ["fechaNacimiento", "Fecha de nacimiento", "corto"],
    ["edad", "Edad", "corto"],
    ["idiomaPreferente", "Idioma preferente", "corto"],
    ["unidadConvivencia", "Unidad de convivencia", "corto"],
    ["profesionalReferencia", "Profesional de referencia", "corto"],
    ["fechaElaboracion", "Fecha de elaboración", "corto"],
  ]},
  { titulo: "1 · Quién soy", campos: [
    ["resumenHistoriaVida", "Resumen de mi historia de vida", "largo"],
    ["lugarNacimientoYOtrosLugaresImportantes", "Lugares importantes para mí", "largo"],
  ]},
  { titulo: "2 · Las personas de mi vida", campos: [
    ["familiaYPersonasImportantes", "Familia y personas importantes", "largo"],
    ["trabajoYRolesSignificativos", "Trabajo, roles y experiencias significativas", "largo"],
  ]},
  { titulo: "3 · Mi forma de disfrutar", campos: [
    ["aficionesGustosIntereses", "Aficiones, gustos e intereses", "largo"],
  ]},
  { titulo: "4 · Mis capacidades y mi identidad", campos: [
    ["fortalezasYCapacidades", "Fortalezas y capacidades", "largo"],
    ["valoresEIdentidad", "Valores e identidad", "largo"],
  ]},
];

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
  reproductor.onloadedmetadata = null;
  reproductor.removeAttribute("src");
  cronometro.textContent = "00:00";
  botonGrabar.hidden = false;
  botonSubir.hidden = false;
  archivoAudio.value = "";
  botonDetener.hidden = true;
  bloqueRevision.hidden = true;
  botonEnviar.disabled = false;
  resultadoEnvio.textContent = "";
  bloqueTranscripcion.hidden = true;
  textoTranscripcion.value = "";
  datosTranscripcion.textContent = "";
  listaAvisosTranscripcion.innerHTML = "";
  cajaAvisosTranscripcion.hidden = true;
  reiniciarBorrador();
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
    botonSubir.hidden = true;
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

// --- Audio ya grabado (archivo del móvil o del ordenador) ---
const EXTENSIONES_AUDIO = ["mp3", "m4a", "mp4", "wav", "ogg", "oga", "opus", "webm", "flac", "mpeg", "mpga"];
const TAMANO_MAXIMO_MB = 25;

archivoAudio.addEventListener("change", () => {
  const archivo = archivoAudio.files && archivoAudio.files[0];
  if (!archivo) return;
  const extension = (archivo.name.split(".").pop() || "").toLowerCase();
  const megas = archivo.size / (1024 * 1024);

  reiniciarGrabacion();
  if (!EXTENSIONES_AUDIO.includes(extension)) {
    ponerEstado(`Formato no admitido (.${extension}). Usa MP3, M4A, WAV, OGG, WEBM o FLAC.`, "error");
    return;
  }
  if (megas > TAMANO_MAXIMO_MB) {
    ponerEstado(`El audio ocupa ${megas.toFixed(1)} MB; el máximo es ${TAMANO_MAXIMO_MB} MB (unos 20 minutos).`, "error");
    return;
  }

  audioGrabado = archivo;
  reproductor.src = URL.createObjectURL(archivo);
  reproductor.onloadedmetadata = () => {
    if (Number.isFinite(reproductor.duration)) cronometro.textContent = formatearTiempo(reproductor.duration * 1000);
  };
  bloqueRevision.hidden = false;
  ponerEstado(`Audio cargado: ${archivo.name} (${megas.toFixed(1)} MB). Escúchalo y pulsa Transcribir.`);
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
  const nombreArchivo = audioGrabado.name || `grabacion.${extension}`;
  const formulario = new FormData();
  formulario.append("audio", audioGrabado, nombreArchivo);

  try {
    const respuesta = await fetch("/api/transcribir", { method: "POST", body: formulario });
    const datos = await respuesta.json().catch(() => ({}));
    if (!respuesta.ok) throw new Error(datos.detail || `Error del servidor (HTTP ${respuesta.status})`);

    textoTranscripcion.value = datos.texto;
    const minutos = formatearTiempo(datos.duracion_segundos * 1000);
    datosTranscripcion.textContent =
      `Audio de ${minutos} · procesado en ${datos.segundos_proceso} s · ${datos.proveedor} / ${datos.modelo}`;
    rellenarLista(listaAvisosTranscripcion, cajaAvisosTranscripcion, datos.avisos || []);
    bloqueTranscripcion.hidden = false;
    ponerEstado(
      (datos.avisos || []).length ? "✓ Transcripción lista. Revisa los avisos." : "✓ Transcripción lista. Revísala.",
      "ok",
    );
  } catch (error) {
    ponerEstado("✗ No se pudo transcribir", "error");
    resultadoEnvio.textContent = String(error.message || error);
    botonEnviar.disabled = false;
  } finally {
    botonDescartar.disabled = false;
  }
});

// --- Borrador del PAyV (la IA propone; el profesional revisa y confirma) ---
function reiniciarBorrador() {
  bloqueBorrador.hidden = true;
  formularioPayv.innerHTML = "";
  listaAvisos.innerHTML = "";
  listaPendientes.innerHTML = "";
  cajaAvisos.hidden = true;
  cajaPendientes.hidden = true;
  listaPropuestas.innerHTML = "";
  cajaPropuestas.hidden = true;
  noMencionado.textContent = "";
  datosGeneracion.textContent = "";
  casillaRevisado.checked = false;
  botonPdf.disabled = true;
  botonGenerar.disabled = false;
  estadoGeneracion.textContent = "";
  estadoPdf.textContent = "";
}

function ponerEstadoEn(elemento, texto, tipo = "") {
  elemento.textContent = texto;
  elemento.className = tipo ? `estado-grabacion estado-grabacion--${tipo}` : "estado-grabacion";
}

function rellenarLista(lista, caja, elementos) {
  lista.innerHTML = "";
  elementos.forEach((texto) => {
    const item = document.createElement("li");
    item.textContent = texto;
    lista.appendChild(item);
  });
  caja.hidden = elementos.length === 0;
}

function pintarBorrador(borrador) {
  formularioPayv.innerHTML = "";
  BLOQUES_PAYV.forEach((bloque) => {
    const seccion = document.createElement("fieldset");
    seccion.className = "bloque-payv";
    const titulo = document.createElement("h4");
    titulo.textContent = bloque.titulo;
    seccion.appendChild(titulo);

    bloque.campos.forEach(([clave, etiqueta, tipo]) => {
      const valor = borrador.payv[clave] || "";
      const contenedor = document.createElement("label");
      contenedor.className = "campo-payv";
      const nombre = document.createElement("span");
      nombre.textContent = etiqueta;
      const control = document.createElement(tipo === "largo" ? "textarea" : "input");
      control.name = clave;
      control.value = valor;
      if (tipo === "largo") control.rows = Math.max(2, Math.ceil(valor.length / 45));
      if (!valor) {
        control.classList.add("vacio");
        control.placeholder = "Sin información en la grabación";
      }
      contenedor.append(nombre, control);

      const fragmentos = (borrador.evidencias && borrador.evidencias[clave]) || [];
      if (fragmentos.length) {
        const evidencia = document.createElement("p");
        evidencia.className = "evidencia";
        evidencia.textContent = "Respaldo: " + fragmentos.map((f) => `«${f}»`).join(" · ");
        contenedor.appendChild(evidencia);
      }
      seccion.appendChild(contenedor);
    });
    formularioPayv.appendChild(seccion);
  });

  rellenarLista(listaAvisos, cajaAvisos, borrador.avisos || []);
  rellenarLista(listaPendientes, cajaPendientes, borrador.pendientesDeConfirmar || []);
  rellenarLista(listaPropuestas, cajaPropuestas, borrador.propuestasDelEquipo || []);
  noMencionado.textContent = (borrador.noMencionado || []).length
    ? "Sin información en esta grabación: " + borrador.noMencionado.join(", ") + "."
    : "";
  datosGeneracion.textContent = `Generado en ${borrador.segundosProceso} s · ${borrador.modelo}`;
  bloqueBorrador.hidden = false;
}

function leerFormulario() {
  const datos = {};
  formularioPayv.querySelectorAll("input, textarea").forEach((control) => {
    datos[control.name] = control.value.trim();
  });
  return datos;
}

botonGenerar.addEventListener("click", async () => {
  const texto = textoTranscripcion.value.trim();
  if (texto.length < 20) {
    ponerEstadoEn(estadoGeneracion, "La transcripción es demasiado corta para generar un borrador.", "error");
    return;
  }
  reiniciarBorrador();
  botonGenerar.disabled = true;
  ponerEstadoEn(estadoGeneracion, "Generando el borrador… puede tardar unos segundos", "procesando");

  try {
    const respuesta = await fetch("/api/generar-payv", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ transcripcion: texto }),
    });
    const datos = await respuesta.json().catch(() => ({}));
    if (!respuesta.ok) {
      const detalle = Array.isArray(datos.detail) ? "Datos no válidos." : datos.detail;
      throw new Error(detalle || `Error del servidor (HTTP ${respuesta.status})`);
    }
    pintarBorrador(datos);
    ponerEstadoEn(estadoGeneracion, "✓ Borrador listo. Revísalo abajo.", "ok");
    bloqueBorrador.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    ponerEstadoEn(estadoGeneracion, "✗ " + String(error.message || error), "error");
  } finally {
    botonGenerar.disabled = false;
  }
});

casillaRevisado.addEventListener("change", () => {
  botonPdf.disabled = !casillaRevisado.checked;
});

botonPdf.addEventListener("click", async () => {
  if (!casillaRevisado.checked) return;
  botonPdf.disabled = true;
  ponerEstadoEn(estadoPdf, "Preparando el PDF…", "procesando");
  try {
    const respuesta = await fetch("/api/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ payv: leerFormulario(), revisadoPorProfesional: true }),
    });
    if (!respuesta.ok) {
      const datos = await respuesta.json().catch(() => ({}));
      throw new Error(datos.detail || `Error del servidor (HTTP ${respuesta.status})`);
    }
    const archivo = await respuesta.blob();
    const cabecera = respuesta.headers.get("Content-Disposition") || "";
    const nombre = (cabecera.match(/filename="([^"]+)"/) || [])[1] || "PAyV.pdf";
    const enlace = document.createElement("a");
    enlace.href = URL.createObjectURL(archivo);
    enlace.download = nombre;
    document.body.appendChild(enlace);
    enlace.click();
    enlace.remove();
    setTimeout(() => URL.revokeObjectURL(enlace.href), 10000);
    const guardado = respuesta.headers.get("X-Guardado-En");
    let mensaje = `✓ PDF descargado: ${nombre}`;
    if (guardado && guardado !== "error") mensaje += ` · Copia guardada en el portátil: ${guardado}`;
    if (guardado === "error") mensaje += " · No se pudo guardar la copia en el portátil";
    ponerEstadoEn(estadoPdf, mensaje, "ok");
  } catch (error) {
    ponerEstadoEn(estadoPdf, "✗ " + String(error.message || error), "error");
  } finally {
    botonPdf.disabled = !casillaRevisado.checked;
  }
});

// --- Arranque ---
comprobarServidor();
comprobarMicrofono();
