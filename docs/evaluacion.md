# Evaluacion del PAyV generado

El objetivo de esta fase es medir la calidad del JSON PAyV generado por la IA.
La evaluación no pretende decidir si el documento es clínicamente válido; sirve
para detectar errores de extraccion, omisiones e invenciones de forma
sistematica.

## Dataset

El dataset inicial esta en `data/evaluation/`:

- `casos_payv.csv`: casos sintéticos con transcripción de referencia.
- `campos_esperados_payv.csv`: valores esperados por campo PAyV.
- `generated_examples/`: ejemplos de JSON generados o simulados.
- `reports/`: resultados de evaluación campo a campo.

Los casos son sintéticos para poder presentar y probar el proyecto sin datos
reales de personas.

## Metodo

Cada campo se evalua con dos criterios:

- `exact_match`: coincidencia literal tras normalizar mayúsculas, acentos y
  puntuación.
- `contiene_terminos_requeridos`: comprueba que el texto generado contiene los
  terminos clave definidos para ese campo.

La segunda metrica es mas util para campos narrativos, donde no esperamos una
frase idéntica sino que aparezca la información esencial.

## Ejecucion

Ejemplo:

```powershell
python scripts/evaluate_payv_json.py `
  --case-id case_003 `
  --generated-json data/evaluation/generated_examples/case_003_mock.json
```

El script genera un resumen en terminal y un CSV con resultados por campo en
`data/evaluation/reports/`.

## Metricas iniciales

- `score_medio`: media de acierto por campo.
- `exactitud_literal`: proporcion de campos con coincidencia literal.
- `cobertura_terminos`: proporcion de campos que contienen todos los terminos
  requeridos.
- `campos_con_faltantes`: numero de campos donde falta algun termino clave.

## Siguientes mejoras

- Comparar OpenAI vs Ollama usando los mismos casos.
- Anadir revisión humana como etiqueta final.
- Medir campos inventados, no solo campos omitidos.
- Incluir tiempo de procesamiento y longitud de transcripción.



