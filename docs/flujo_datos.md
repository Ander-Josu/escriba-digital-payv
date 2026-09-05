# Flujo de datos

## Entradas

- Audio grabado desde Streamlit o subido por el usuario.
- Plantilla PDF editable del Plan de Atención y Vida.

## Intermedios

- Transcripción automática en `data/interim/transcriptions/`.
- Transcripción revisada por la persona usuaria dentro de la app.

## Procesados

- JSON PAyV generado y revisado en `data/processed/payv_json/`.

Antes de persistir un JSON PAyV, la estructura se valida con Pydantic para
garantizar que los campos esperados existen y que el PDF recibirá cadenas de
texto.

## Salidas

- PDF cumplimentado en `data/outputs/pdf/`.
- DOCX revisable en `data/outputs/docx/`.

## Control humano

El proyecto incluye dos puntos de revisión humana:

1. Antes de estructurar: corrección automática opcional y revisión humana de la
   transcripción.
2. Antes de generar documentos: revisión de los campos PAyV.



