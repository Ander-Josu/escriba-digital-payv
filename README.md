# Escriba digital PAyV

**De una entrevista a un borrador revisable de Plan de Atención y Vida.**

Prototipo educativo de IA aplicada al ámbito sociosanitario y gerontológico. Combina transcripción local, estructuración de información y revisión humana para documentar historias de vida, preferencias, vínculos y valores.

Nace de mi experiencia en el ámbito gerontológico y sociosanitario: documentar es necesario, pero también exige tiempo y atención para conservar los matices de cada persona. Mi objetivo es explorar cómo la IA puede apoyar esa tarea manteniendo la voz de la persona y el criterio profesional.

> No está validado para uso clínico real. Los resultados son borradores: requieren revisión y consenso con la persona y el equipo profesional. Las demostraciones utilizan únicamente casos sintéticos.

## Qué permite hacer

- Grabar o subir una entrevista y transcribirla en español con Whisper local.
- Corregir ortografía y puntuación con OpenAI u Ollama.
- Generar y validar un JSON PAyV con Pydantic.
- Revisar campos, advertencias de calidad y fragmentos de evidencia.
- Confirmar la revisión humana y exportar JSON, trazabilidad, PDF y DOCX.
- Mostrar el proceso en modo demo sin clave de API ni servidor Ollama.

## Flujo

```mermaid
flowchart LR
    A[Audio] --> B[Whisper local]
    B --> C[Transcripción revisable]
    C --> D[OpenAI u Ollama]
    D --> E[JSON validado]
    E --> F[Calidad y evidencias]
    F --> G[Revisión humana]
    G --> H[JSON / PDF / DOCX]
    I[Demo sintético] --> C
    I --> E
```

## Tecnologías y estructura

Python · Streamlit · Whisper / PyTorch · OpenAI API · Ollama · Pydantic · pypdf · python-docx · pytest.

```text
app/                 Interfaz Streamlit
src/                 Transcripción, motores, validación y exportación
tests/               Pruebas unitarias y flujo demo
scripts/             Diagnóstico, arranque y evaluación
data/evaluation/     Casos y resultados de referencia sintéticos
prompts/             Referencias de prompts (los activos están en src/)
templates/           Plantilla PDF editable
docs/                Arquitectura, límites, evaluación y demo
```

## Instalación

Requiere Python 3.11 o 3.12. Desde la carpeta del repositorio, en Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

No sobrescribas un `.env` que ya tenga tu configuración. Para siguientes arranques puedes abrir `Abrir_APP_PAYV.bat`. Con el entorno activado también funciona:

```text
streamlit run app/streamlit_app.py
```

En Linux/macOS utiliza `.venv/bin/python` como intérprete. Las rutas de datos y plantillas se resuelven desde el proyecto, independientemente de la carpeta de trabajo.

## Configuración

El archivo `.env` se carga automáticamente y no sobrescribe variables ya definidas en el sistema:

```dotenv
OPENAI_API_KEY=
OLLAMA_URL=http://localhost:11434/api/generate
OLLAMA_MODEL=qwen2.5:3b
WHISPER_MODEL=base
```

- **OpenAI:** requiere tu propia clave y cuota disponible. El uso de la API puede tener coste. La aplicación envía el texto al proveedor al seleccionar este motor.
- **Ollama:** requiere instalar y ejecutar el servicio local y descargar el modelo configurado. Con Ollama instalado: `ollama pull qwen2.5:3b`. La interfaz avisa si el servicio no responde.
- **Whisper:** modelo `base` por defecto en CPU; `small` es configurable. La primera carga descarga el modelo a `data/generated/whisper/`.
- **ffmpeg:** Whisper necesita el ejecutable. La app usa el del PATH o el incluido en `imageio-ffmpeg`, que prepara bajo `bin/ffmpeg/`. Si falla, instala ffmpeg y comprueba `ffmpeg -version`, o reinstala `imageio-ffmpeg`. El paquete `ffmpeg-python` por sí solo no instala el ejecutable.

Nunca publiques `.env`, claves, entrevistas reales o documentos con datos personales.

## Demo en dos minutos

1. Abre **Modo demo de presentación**.
2. Selecciona un caso y mantén marcada la opción de cargar también el JSON demo.
3. Pulsa **Cargar caso demo**. No necesitas llamar a OpenAI ni Ollama.
4. Explora el panel de calidad y las evidencias. Revisa los campos y pulsa **Confirmar revisión humana**.
5. Descarga el JSON y la trazabilidad, o genera PDF y DOCX.

## Tests y evaluación

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts/diagnostico.py
.\.venv\Scripts\python.exe scripts/evaluate_payv_json.py --case-id case_003 --generated-json data/evaluation/generated_examples/case_003_mock.json
```

La suite comprueba normalización, calidad, evidencias, demo, DOCX y campos PDF, incluyendo el flujo Streamlit desde otra carpeta. Los tests de integración de Ollama usan respuestas simuladas. La prueba de un caso precargado no mide la calidad de un modelo en entrevistas nuevas.

Consulta [evaluación](docs/evaluacion.md) y [arquitectura](docs/arquitectura.md).

## Exportaciones y privacidad

Las carpetas se crean automáticamente y están ignoradas por Git:

| Contenido | Ubicación |
|---|---|
| Audio | `data/raw/audio/` |
| Transcripción | `data/interim/transcriptions/` |
| JSON y trazabilidad de generación | `data/processed/payv_json/` |
| PDF y DOCX | `data/outputs/pdf/` y `data/outputs/docx/` |
| CSV de evaluación | `data/evaluation/reports/` |
| Modelos locales | `data/generated/whisper/` |

Los tres JSON de `data/evaluation/generated_examples/` son fixtures sintéticas versionadas. El PDF utiliza `templates/Proyecto_PAyV.pdf`; inspecciona los documentos largos por posibles desbordamientos. DOCX ofrece una alternativa editable.

## Límites y consideraciones éticas

La IA puede omitir, transcribir incorrectamente o inventar información. La presencia de una evidencia propuesta no garantiza que respalde el campo: debe contrastarse con la entrevista. La completitud mide campos presentes, no exactitud ni validez clínica.

El procesamiento local no cifra automáticamente los archivos. Este prototipo no incorpora gestión de usuarios, consentimiento, políticas de retención ni controles suficientes para un despliegue asistencial. No sustituye a profesionales ni toma decisiones clínicas.

## Estado y próximos pasos

Prototipo funcional para aprendizaje y portfolio. Próximos pasos: ampliar evaluación con casos sintéticos, mejorar avisos de proveedores y validar el ajuste de textos largos en PDF. No se presentan cifras de ahorro de tiempo ni precisión clínica no medidas.

Autor: [Ander-Josu](https://github.com/Ander-Josu).

Licencia [MIT](LICENSE). La plantilla se incluye con permiso del autor del proyecto. Las dependencias conservan sus propias licencias.
