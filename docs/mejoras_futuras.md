# Mejoras futuras

## Diarizacion de hablantes

Actualmente la transcripción no distingue automáticamente entre entrevistador y
persona entrevistada. Para entrevistas reales seria muy util incorporar
diarización de hablantes.

Objetivo:

```text
audio -> transcripción -> identificación de hablantes -> texto estructurado
```

Ejemplo:

```text
Entrevistador: Que actividades le gustan?
Persona: Me gusta escuchar la radio por la manana.
```

Beneficios:

- Separar lo dicho por la persona de lo aportado por profesional o familia.
- Mejorar la trazabilidad por evidencias.
- Evitar atribuir preferencias a la persona cuando en realidad las dice otra
  persona.
- Mejorar la calidad del PAyV y la revisión humana.

Posibles herramientas futuras:

- WhisperX.
- pyannote.audio.
- APIs de transcripción con diarización integrada.

Esta mejora requiere revisar privacidad, consentimiento y coste computacional.


