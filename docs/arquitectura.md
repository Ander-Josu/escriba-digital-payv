# Arquitectura

El proyecto se organiza como un pipeline de datos:

```text
audio -> transcripción -> revisión humana -> JSON PAyV -> revisión humana -> PDF/DOCX
```

La app principal está en `app/streamlit_app.py`. Su responsabilidad es mostrar
la interfaz, gestionar el estado de Streamlit y coordinar las llamadas al
pipeline.

La lógica reutilizable vive en `src/`:

- `config.py`: rutas, nombres de modelos, configuración de ffmpeg y chequeos de entorno.
- `audio_io.py`: guardado del audio y persistencia de transcripciones.
- `transcription.py`: carga de Whisper y transcripción de audio.
- `payv_schema.py`: campos, etiquetas y normalización del formulario PAyV.
- `quality.py`: métricas de completitud y advertencias para revisión humana.
- `evidence.py`: trazabilidad entre campos PAyV y fragmentos de transcripción.
- `payv_generation.py`: llamadas a OpenAI/Ollama, prompts y parseo de JSON.
- `pdf_writer.py`: lectura de campos y escritura del PDF editable.
- `docx_writer.py`: generación de un DOCX editable para revisión profesional.
- `demo.py`: carga de casos sintéticos para presentación.

Esta separación permite probar y explicar cada fase por separado:

```text
Streamlit
  -> audio_io
  -> transcription
  -> payv_generation
  -> payv_schema
  -> pdf_writer
  -> docx_writer
  -> demo
```

El esquema PAyV se valida con Pydantic antes de guardar el JSON o generar el
PDF. Esto evita que una respuesta incompleta, con tipos inesperados o campos
mal formados avance silenciosamente por el pipeline.

La integración terminológica clínica queda fuera del flujo principal porque el
objetivo actual es generar un PAyV narrativo y revisable, no un documento
puramente clínico.



