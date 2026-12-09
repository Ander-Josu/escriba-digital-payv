# Decisiones del demostrador móvil (rama `demo-movil`)

Registro breve de decisiones técnicas y funcionales. Cada entrada indica fecha, decisión y motivo.

## 2026-12-04 — Rama `demo-movil` en el repositorio existente
- **Decisión:** desarrollar la demo en la rama `demo-movil`, sin modificar `main` ni la app Streamlit.
- **Motivo:** reutilizar `src/` (esquema, evidencias, calidad, prompts) sin romper el prototipo existente.

## 2026-12-04 — FastAPI + PWA sin framework de frontend
- **Decisión:** backend FastAPI en `api/`; interfaz HTML/CSS/JS en `web/`, servida por el mismo backend.
- **Motivo:** Streamlit no permite una PWA móvil adecuada. Un único origen evita problemas de CORS y simplifica HTTPS.

## 2026-12-04 — Dependencias separadas
- **Decisión:** `requirements-demo.txt` propio, sin torch ni Whisper local. Python 3.13 en `.venv`.
- **Motivo:** para la demo en el móvil sin portátil, la transcripción y la IA irán por un proveedor intercambiable, que está pendiente de decidir.

## 2026-12-04 — Tests de la demo en `tests_demo/`
- **Decisión:** separar los tests de la demo de los de `tests/` (Streamlit).
- **Motivo:** el entorno de la demo no instala las dependencias de la app original.

## 2026-12-04 — Pruebas en el móvil durante el desarrollo
- **Decisión:** el móvil accede al portátil por la red local (punto de acceso del propio móvil) en `http://IP:8000`. El micrófono se habilita con el flag de Chrome `unsafely-treat-insecure-origin-as-secure`, solo para esa dirección.
- **Motivo:** no exponer nada a Internet mientras desarrollamos. Si la IP cambia, hay que actualizar el flag. Para demos sin portátil hará falta HTTPS real (fase de despliegue).

## 2026-12-04 — Sin caché en desarrollo
- **Decisión:** el backend envía `Cache-Control: no-store` en todas las respuestas, y `index.html` carga `app.js?v=N`.
- **Motivo:** Chrome en Android seguía usando versiones antiguas de `app.js`. Al desplegar habrá que revisarlo, porque una PWA instalada necesita caché controlada mediante el service worker.

## 2026-12-05 — Grabación de audio en el navegador
- **Decisión:** grabación con MediaRecorder (webm/opus preferente), revisión antes de enviar y endpoint de prueba `/api/audio/prueba` que no guarda el audio. Límite de 25 MB (unos 20–25 minutos a ~1 MB/min).
- **Motivo:** validar la captura antes de integrar la transcripción. Probado en el portátil (localhost): 2 minutos ≈ 2,1 MB.

## 2026-12-05 — Proveedor de IA sin coste
- **Decisión:** usar el plan gratuito de Groq (Whisper Large v3 para transcribir y un modelo de lenguaje grande para redactar), detrás de una interfaz intercambiable.
- **Motivo:** mantener el coste en cero. Whisper no separa hablantes: la IA deducirá los papeles por el contexto y el profesional podrá corregirlos.

## 2026-12-05 — Transcripción con Groq (Whisper Large v3)
- **Decisión:** módulo `api/transcripcion.py` con proveedor intercambiable; endpoint `/api/transcribir`. El audio se procesa en memoria y no se guarda. La clave va solo en `.env` (`GROQ_API_KEY`) y se comprueba con `scripts/comprobar_groq.py`.
- **Resultado probado:** 24 s de audio transcritos en 0,9 s, con buena fidelidad. Errores: «Zanuri» en lugar de «Zeanuri» (corregido a mano) y «Arantxa» en lugar de «Arantza». Reconoció «Nerea». El texto es editable; mejora prevista: pasar nombres y lugares conocidos como pista al transcribir.

## 2026-12-05 — Generación del borrador PAyV
- **Decisión:** se usan los 15 campos de la plantilla `Proyecto_PAyV.pdf`, sin añadir apartados. Todo se redacta en primera persona; si la transcripción dice expresamente que un dato lo aporta otra persona, se indica («Mi sobrina cuenta que…») y va a «pendientes de confirmar». Las rutinas y preferencias del día a día van en «Aficiones, gustos e intereses».
- **Implementación:** `api/generacion.py` con Groq (`openai/gpt-oss-120b`), salida JSON con esquema estricto y validación Pydantic. Comprobaciones independientes de la IA: evidencias literales, omisiones de frases y datos duplicados, que generan avisos para el profesional.
- **Resultado probado:** caso Arantza correcto en unos 5,5 s. Caso de la sobrina con la atribución correcta; la música de los sesenta cayó una vez en la historia de vida (ajustado en las instrucciones, pendiente de volver a probar).
- **Futuro:** registrar quién y cuándo (fecha y hora) crea o modifica cada PAyV.

## 2026-12-06 — Revisión profesional y PDF
- **Decisión:** pantalla de revisión con los 15 campos editables agrupados como la plantilla, respaldo literal bajo cada campo, avisos y pendientes. El PDF solo se genera si el profesional marca la casilla de revisión (también lo exige el servidor). Se genera en memoria y no se guarda.
- **PDF:** la plantilla limita cada campo a 100 caracteres (`/MaxLen`). Al generar el PDF se quita el límite y, si hace falta, se reduce la letra de 12 a un mínimo de 9 puntos. La plantilla original no se modifica.
- **Groq gratuito:** 8.000 tokens por minuto y 200.000 al día para `gpt-oss-120b` (unas 30–40 generaciones al día). Se usa razonamiento «bajo» y un tope de 3.500 tokens de respuesta. Si Groq rechaza el modo estricto (HTTP 400), se reintenta en modo flexible y después en JSON simple; Pydantic valida siempre.
- **Probado:** caso Miren (1 min 14 s de audio): borrador en 4,2 s; avisos de omisión correctos para salud, medicación y la preferencia de aseo íntimo (después se ajustaron las instrucciones para no omitirla).

## 2026-12-06 — Demo desde el móvil en la misma wifi y copia local de los PDF
- **Decisión:** el móvil graba en la app y el portátil procesa todo; ambos en la misma wifi. Lanzador `Iniciar_demo_movil.bat` (detecta la IP, avisa si la red es pública y arranca el servidor). El flag de Chrome del móvil admite varias direcciones separadas por comas. Plan B si la wifi aísla dispositivos: punto de acceso del móvil.
- **Probado:** flujo completo desde el móvil en la wifi de casa, con descarga del PDF en el propio móvil.
- **Copia local:** cada PDF se guarda también en `documentos_generados/` (con fecha y hora en el nombre), excluida de Git. Se desactiva con `GUARDAR_PDF=0` en `.env`. Además, cada transcripción y cada borrador (con la transcripción ya corregida) se guardan en JSON en `registros_demo/`, excluida de Git, para analizar fallos; el audio no se guarda. Se desactiva con `GUARDAR_REGISTROS=0`. Cambia la decisión anterior de no guardar nada en el servidor: con datos reales habrá que revisar dónde y cuánto tiempo se conservan.

## Pendientes
- Proveedor de transcripción y de modelo de lenguaje (coste, calidad, castellano/euskera).
- Modelo de datos por aportaciones (fuente, evidencia, estado) y estructura de apartados del PAyV.
- Aviso `StarletteDeprecationWarning` sobre `httpx` en el cliente de tests: revisar al actualizar dependencias.
- Acceso desde el móvil por el túnel de Cloudflare: funciona en el portátil, pero el móvil con datos móviles da «No se puede acceder a este sitio web».
- Información de salud, apoyos y medicación: la plantilla no tiene apartados; hoy genera avisos de omisión. Decidir si se añade apartado o va a otro documento.
- Registrar quién y cuándo crea o modifica cada PAyV.
- Actualización de un PAyV existente con un segundo audio y comparación de versiones.
