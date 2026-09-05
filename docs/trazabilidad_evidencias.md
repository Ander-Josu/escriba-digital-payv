# Trazabilidad por evidencias

La trazabilidad por evidencias permite revisar de donde sale cada campo PAyV
generado por la IA.

## Objetivo

Cuando el modelo estructura la entrevista, puede devolver un bloque adicional:

```json
{
  "evidencias": {
    "edad": ["Tiene 96 anos."],
    "familiaYPersonasImportantes": ["Recuerda con carino a su marido."]
  }
}
```

Cada evidencia debe ser un fragmento literal o casi literal de la transcripción.
No se usa para rellenar el PDF, sino para ayudar a la revisión humana.

## Implementacion

- `src/evidence.py` extrae y normaliza las evidencias.
- La app muestra un panel de "Trazabilidad por evidencias" en la revisión humana.
- Se guarda un JSON adicional con:
  - metadata,
  - datos PAyV normalizados,
  - evidencias por campo,
  - transcripción revisada.

## Limitaciones

- Si el modelo local no devuelve evidencias, el sistema sigue funcionando.
- Las evidencias no prueban por si solas que el campo sea correcto; solo ayudan
  a revisar el origen de la información.
- La persona revisora debe comprobar que el fragmento justifica realmente el
  campo generado.


