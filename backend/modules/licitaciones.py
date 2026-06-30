"""Módulo para el procesamiento de visitas a nuevos centros y generación de presentaciones PPTX."""
import os
import json
import logging
from backend.database import get_db_connection
from backend.ai.gemini_client import GeminiClient
from backend.ai.prompts import PROMPT_VISITA_CENTRO
from backend.generators.pptx_generator import PPTXGenerator

logger = logging.getLogger(__name__)

class LicitacionesModule:
    def __init__(self, gemini_client: GeminiClient = None):
        self.gemini = gemini_client or GeminiClient()

    async def procesar_visita_centro(self, notas: str, fotos_paths: list = None) -> dict:
        """
        Procesa las notas de la visita tomadas por el encargado.
        Opcionalmente, utiliza una de las fotos para mejorar la contextualización del análisis del centro.
        Retorna la estructura de datos JSON del centro.
        """
        prompt = PROMPT_VISITA_CENTRO.format(notas=notas)
        
        try:
            # Si hay fotos disponibles, usamos la primera foto para el análisis multimodal
            if fotos_paths and len(fotos_paths) > 0:
                first_photo = fotos_paths[0]
                datos_centro = await self.gemini.analizar_imagen(first_photo, prompt, esperar_json=True)
            else:
                # Si no hay fotos, hacemos una llamada solo de texto a Gemini
                datos_centro = await self.gemini.generar_texto(prompt, esperar_json=True)
                
            return datos_centro
            
        except Exception as e:
            logger.error(f"Error al procesar la visita del centro: {e}")
            raise e

    def guardar_y_generar_propuesta(self, datos_centro: dict, fotos_paths: list = None) -> tuple[int, str]:
        """
        Almacena la licitación en SQLite y genera la presentación PPTX final.
        Retorna la tupla (licitacion_id, pptx_path).
        """
        conn = get_db_connection()
        try:
            nombre_centro = datos_centro.get("nombre_centro", "Centro Desconocido")
            referencia = datos_centro.get("referencia", "Licitación Junta de Andalucía")
            datos_str = json.dumps(datos_centro)
            
            # 1. Generar la presentación PPTX utilizando el generador
            pptx_path = PPTXGenerator.generar_presentacion_licitacion(datos_centro, fotos_paths)
            
            # 2. Guardar en SQLite
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO licitaciones (nombre_centro, referencia, datos_centro, pptx_path, fecha_visita, estado)
                VALUES (?, ?, ?, ?, CURRENT_DATE, 'generado')
                """,
                (nombre_centro, referencia, datos_str, pptx_path)
            )
            licitacion_id = cursor.lastrowid
            conn.commit()
            
            return licitacion_id, pptx_path
            
        except Exception as e:
            logger.error(f"Error al guardar y generar propuesta técnica: {e}")
            raise e
        finally:
            conn.close()
