"""Sistema de aprendizaje progresivo basado en correcciones históricas del usuario."""
import json
import logging
from backend.database import get_db_connection

logger = logging.getLogger(__name__)

class LearningSystem:
    @staticmethod
    def registrar_correccion(tipo: str, entrada_original: dict | str, 
                             salida_incorrecta: dict | str, salida_correcta: dict | str):
        """
        Almacena una corrección realizada por el usuario.
        tipo: 'ocr' (para inventario), 'licitacion' (para presentaciones), 'cuadrante'
        """
        conn = get_db_connection()
        try:
            entrada_str = json.dumps(entrada_original) if isinstance(entrada_original, dict) else str(entrada_original)
            incorrecta_str = json.dumps(salida_incorrecta) if isinstance(salida_incorrecta, dict) else str(salida_incorrecta)
            correcta_str = json.dumps(salida_correcta) if isinstance(salida_correcta, dict) else str(salida_correcta)
            
            conn.execute(
                """
                INSERT INTO correcciones (tipo, entrada, salida_incorrecta, salida_correcta)
                VALUES (?, ?, ?, ?)
                """,
                (tipo, entrada_str, incorrecta_str, correcta_str)
            )
            conn.commit()
            logger.info(f"Corrección registrada correctamente para el tipo '{tipo}'.")
        except Exception as e:
            logger.error(f"Error al registrar la corrección: {e}")
        finally:
            conn.close()

    @staticmethod
    def obtener_ejemplos_para_prompt(tipo: str, limite: int = 5) -> str:
        """
        Obtiene las últimas correcciones de la base de datos y las formatea
        como una cadena para ser inyectada en el prompt del sistema (Few-Shot Prompting).
        """
        conn = get_db_connection()
        ejemplos_texto = ""
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT salida_incorrecta, salida_correcta 
                FROM correcciones 
                WHERE tipo = ? 
                ORDER BY fecha DESC 
                LIMIT ?
                """,
                (tipo, limite)
            )
            rows = cursor.fetchall()
            
            if rows:
                ejemplos_texto = "\nREGLAS APRENDIDAS DE CORRECCIONES ANTERIORES DEL USUARIO (Síguelas estrictamente):\n"
                for index, row in enumerate(rows, 1):
                    try:
                        inc = json.loads(row['salida_incorrecta'])
                        cor = json.loads(row['salida_correcta'])
                        
                        # Extraer diferencias de nombres o productos si aplica a OCR
                        if tipo == "ocr":
                            # Comparar productos incorrectos vs correctos para sugerir mapeos
                            inc_prod = {p['nombre'].lower(): p for p in inc.get('productos', [])}
                            cor_prod = {p['nombre'].lower(): p for p in cor.get('productos', [])}
                            
                            for k, v in cor_prod.items():
                                # Si un producto cambió de nombre o cantidad
                                for inc_k, inc_v in inc_prod.items():
                                    # Mismo producto pero escrito diferente
                                    if inc_v['cantidad'] == v['cantidad'] and inc_k != k:
                                        ejemplos_texto += f"- Cuando leas '{inc_v['nombre']}', el usuario prefiere llamarlo '{v['nombre']}'.\n"
                                    # Diferencia en cantidad
                                    elif inc_k == k and inc_v['cantidad'] != v['cantidad']:
                                        ejemplos_texto += f"- Si la lectura de '{v['nombre']}' parece dar {inc_v['cantidad']}, verifica si en realidad indica {v['cantidad']}.\n"
                        else:
                            # Formato genérico para otros tipos
                            ejemplos_texto += f"Ejemplo de corrección {index}:\n  Incorrecto: {row['salida_incorrecta']}\n  Correcto: {row['salida_correcta']}\n"
                    except Exception as parse_error:
                        # Si no es JSON válido, agregarlo como texto libre
                        ejemplos_texto += f"- El usuario corrigió '{row['salida_incorrecta']}' por '{row['salida_correcta']}'.\n"
            
        except Exception as e:
            logger.error(f"Error al obtener correcciones para el prompt: {e}")
        finally:
            conn.close()
            
        return ejemplos_texto
