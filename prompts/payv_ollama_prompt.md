# Prompt PAyV Ollama

Version compacta para modelos locales pequenos.

Objetivo: convertir una transcripcion revisada en JSON PAyV, evitando texto
adicional y reduciendo la probabilidad de respuestas largas o no estructuradas.

Reglas:

- Devolver solo JSON valido.
- Todos los valores deben ser strings.
- No usar listas ni objetos anidados.
- No inventar informacion.
- Usar cadena vacia cuando falte un dato.
- No transformar el PAyV en un informe clinico centrado en deficits.
- Mantener foco en identidad, preferencias, rutinas, vinculos, historia de vida
  y forma de trato deseada.
