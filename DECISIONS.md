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

## Pendientes
- Proveedor de transcripción y de modelo de lenguaje (coste, calidad, castellano/euskera).
- Modelo de datos por aportaciones (fuente, evidencia, estado) y estructura de apartados del PAyV.
- Aviso `StarletteDeprecationWarning` sobre `httpx` en el cliente de tests: revisar al actualizar dependencias.