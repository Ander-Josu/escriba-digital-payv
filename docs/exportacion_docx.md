# Exportacion a DOCX

La exportacion a DOCX complementa al PDF. El PDF funciona bien como documento
final o evidencia de entrega, mientras que el DOCX es más útil para revision
profesional, correcciones y acuerdos de equipo.

## Caracteristicas

- Se genera desde los mismos datos revisados y validados que el PDF.
- Usa un formato editable con secciones claras.
- Incluye datos básicos, contenido narrativo del PAyV y una zona final de
  revisión profesional.
- Se guarda en `data/outputs/docx/`.

## Modulo responsable

La logica vive en `src/docx_writer.py`.

La app Streamlit solo llama a:

```python
generar_docx_payv(informe_revisado, carpeta_salida)
```

Esto mantiene separada la interfaz de usuario de la generación documental.

## Uso recomendado

1. Generar el JSON con IA.
2. Revisar los campos en Streamlit.
3. Confirmar la revisión humana.
4. Generar DOCX revisable.
5. Abrir el DOCX en Word o LibreOffice para correcciones finales.


