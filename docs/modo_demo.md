# Modo demo de presentación

El modo demo permite presentar el proyecto sin usar audio real, datos sensibles
ni credenciales de modelos externos.

## Objetivo

Facilitar una demostración fluida del flujo completo:

```text
caso sintético -> transcripción revisable -> JSON PAyV -> calidad/evidencias -> PDF/DOCX
```

## Casos disponibles

Los casos viven en `data/evaluation/casos_payv.csv`.

Cada caso contiene:

- `case_id`
- título
- descripción
- transcripción sintética de referencia

Los JSON demo están en `data/evaluation/generated_examples/` con el nombre:

```text
case_XXX_mock.json
```

## Opciones en la app

En Streamlit, el panel **Modo demo de presentación** permite:

- elegir un caso sintético,
- cargar solo la transcripción,
- cargar también un JSON demo para saltar la llamada a OpenAI/Ollama.

Si se carga el JSON demo, la app pasa directamente a la fase de revisión humana,
incluyendo panel de calidad, evidencias y exportación PDF/DOCX.

## Uso recomendado para defensa

1. Abrir la app.
2. Desplegar "Modo demo de presentación".
3. Elegir `case_002` para mostrar un caso completo con aficiones, autonomía y
   posible mención sociosanitaria.
4. Cargar también el JSON demo.
5. Mostrar panel de calidad y evidencias.
6. Generar DOCX revisable.
7. Explicar que el mismo flujo puede partir de audio real o de una entrevista ya
   transcrita.


