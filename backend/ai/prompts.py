"""Definiciones de prompts en español optimizados para el sector de limpieza."""

PROMPT_OCR_PEDIDO = """
Eres el sistema OCR multimodal de LimpiaGest, especializado en el sector de limpieza.
Analiza detenidamente la imagen adjunta, que representa un pedido mensual de productos de limpieza redactado a mano o en un albarán/documento impreso por una limpiadora en un centro.

Extrae TODOS los productos del pedido, sus cantidades y unidades.

Debes responder ÚNICAMENTE con un JSON válido que siga esta estructura exacta:
{{
  "productos": [
    {{
      "nombre": "Lejía",
      "cantidad": 10.0,
      "unidad": "litros"
    }},
    {{
      "nombre": "Bolsas de basura 100L",
      "cantidad": 5.0,
      "unidad": "paquetes"
    }}
  ],
  "confianza": 0.95,
  "notas": "Notas sobre legibilidad o dudas del pedido"
}}

REGLAS DE EXTRACCIÓN:
1. Normaliza los nombres de productos comunes en español (ej: "lejia" -> "Lejía", "fregasuelos" -> "Fregasuelos", "bolsas basura" -> "Bolsas de basura").
2. Si la cantidad no está clara o es ambigua (ej. "unas bolsas"), estima un número lógico o indícalo en el campo "notas".
3. Identifica correctamente la unidad de medida (ej: litros, botellas, paquetes, rollos, unidades, cajas, pares).
4. No te inventes productos. Si no puedes leer algo, agrégalo a "notas" y pon confianza baja.

{correcciones_previas}
"""

PROMPT_VISITA_CENTRO = """
Eres el Asistente de Operaciones de Limpieza para Licitaciones Públicas de la Junta de Andalucía.
A partir de la información de texto (notas tomadas por el encargado durante su visita de inspección) y opcionalmente analizando las imágenes de las dependencias, debes generar una ficha de análisis estructurada del centro que sale a licitación.

Notas de la visita tomadas por el encargado Alberto García:
{notas}

Debes responder ÚNICAMENTE con un JSON válido estructurado así:
{{
  "nombre_centro": "Nombre del centro (colegio, instituto, oficina, etc.)",
  "direccion": "Dirección física (si se menciona)",
  "municipio": "Municipio/Localidad (si se menciona)",
  "tipo_centro": "colegio | hospital | oficina | residencia | otro",
  "superficie_total_m2": 0.0, -- Superficie total estimada en m2
  "numero_plantas": 1,
  "zonas": [
    {{
      "nombre": "Nombre de la zona (ej: Aulas, Baños, Pasillos, Gimnasio, Cocina)",
      "superficie_m2": 0.0, -- Si se menciona o estima
      "tipo_suelo": "terrazo | gres | mármol | vinilo | moqueta | cemento | madera | otro",
      "necesidades_especiales": ["Detalle de tareas o necesidades especiales como tratamientos de abrillantado, grifería especial, etc."],
      "frecuencia_limpieza": "diaria | semanal | mensual | puntual"
    }}
  ],
  "observaciones": "Observaciones generales sobre accesibilidad, horarios o condicionantes."
}}

REGLAS:
- Extrae metrajes exactos si se mencionan. Si no se mencionan pero hay pistas, haz una estimación lógica o déjalo en 0.
- Normaliza los tipos de suelo en base a las opciones comunes especificadas.
- Identifica cualquier necesidad especial (ej: desinfección profunda, abrillantado necesario, zonas acristaladas altas, etc.).
"""
