"""Cliente para interactuar con la API de Gemini 2.5 Flash."""
import os
import json
import logging
import google.generativeai as genai
from PIL import Image
from backend.config import GEMINI_API_KEY

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GeminiClient:
    def __init__(self, api_key: str = None):
        """Inicializa el cliente de Gemini utilizando la API Key."""
        self.api_key = api_key or GEMINI_API_KEY
        if not self.api_key:
            logger.warning("No se ha configurado la API Key de Gemini. Algunas funciones no estarán disponibles.")
        else:
            genai.configure(api_key=self.api_key)
            
        # El modelo recomendado para coste cero y buen rendimiento multimodal es gemini-2.5-flash
        self.model_name = "gemini-2.5-flash"
        
    def _get_model(self, response_mime_type: str = None):
        """Obtiene una instancia del modelo con configuración opcional de formato."""
        config = {}
        if response_mime_type:
            config["response_mime_type"] = response_mime_type
            
        return genai.GenerativeModel(
            model_name=self.model_name,
            generation_config=config
        )

    async def analizar_imagen(self, imagen_path: str, prompt: str, esperar_json: bool = True) -> dict | str:
        """
        Envía una imagen (pedido o visita) junto con un prompt al modelo multimodal Gemini.
        Si esperar_json es True, fuerza que la respuesta sea estructurada en JSON.
        """
        if not self.api_key:
            raise ValueError("API Key de Gemini no configurada. Configure la clave en los ajustes de la aplicación.")
            
        if not os.path.exists(imagen_path):
            raise FileNotFoundError(f"No se encuentra la imagen en la ruta: {imagen_path}")

        try:
            # Cargar imagen usando PIL
            image = Image.open(imagen_path)
            
            # Obtener el modelo configurado
            mime_type = "application/json" if esperar_json else None
            model = self._get_model(response_mime_type=mime_type)
            
            # Ejecutar llamada asíncrona
            logger.info(f"Enviando imagen {imagen_path} a Gemini para análisis multimodal...")
            response = await model.generate_content_async([prompt, image])
            
            text_response = response.text.strip()
            
            if esperar_json:
                try:
                    # Parsear la respuesta a un diccionario JSON
                    return json.loads(text_response)
                except json.JSONDecodeError as je:
                    logger.error(f"Error al decodificar respuesta JSON de Gemini: {je}. Respuesta cruda: {text_response}")
                    # Intento de rescate si el formato tiene Markdown
                    cleaned = text_response.replace("```json", "").replace("```", "").strip()
                    return json.loads(cleaned)
            
            return text_response
            
        except Exception as e:
            logger.error(f"Error durante el análisis multimodal en Gemini: {e}")
            raise e

    async def generar_texto(self, prompt: str, esperar_json: bool = False) -> dict | str:
        """Genera texto a partir de un prompt escrito."""
        if not self.api_key:
            raise ValueError("API Key de Gemini no configurada.")
            
        try:
            mime_type = "application/json" if esperar_json else None
            model = self._get_model(response_mime_type=mime_type)
            
            logger.info("Enviando prompt a Gemini para generación de texto...")
            response = await model.generate_content_async(prompt)
            text_response = response.text.strip()
            
            if esperar_json:
                try:
                    return json.loads(text_response)
                except json.JSONDecodeError:
                    cleaned = text_response.replace("```json", "").replace("```", "").strip()
                    return json.loads(cleaned)
                    
            return text_response
            
        except Exception as e:
            logger.error(f"Error durante la generación de texto en Gemini: {e}")
            raise e
