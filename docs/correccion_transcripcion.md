# Corrección automática de transcripción

La app incluye un paso opcional para corregir la transcripción antes de generar
el JSON PAyV.

## Objetivo

Reducir el tiempo de revision manual corrigiendo:

- acentos,
- puntuación,
- mayúsculas,
- errores ortográficos evidentes,
- separacion basica de frases.

## Regla principal

La corrección mejora la forma del texto, no el contenido.

No debe:

- inventar datos,
- resumir la entrevista,
- cambiar nombres propios si no hay seguridad,
- añadir fechas, familiares, diagnósticos o preferencias no mencionadas.

## Uso en la app

En el paso `2 · Revisar transcripción`, pulsa:

```text
Corregir ortografía y puntuación
```

Puedes elegir:

- `Local con Ollama`
- `API de OpenAI`

La transcripción corregida se guarda en `data/interim/transcriptions/` y pasa a
ser el texto revisable sobre el que se genera el PAyV.




