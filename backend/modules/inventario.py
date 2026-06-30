"""Módulo de gestión de inventario: procesamiento de pedidos OCR y detección de anomalías."""
import os
import json
import logging
from datetime import datetime
from backend.database import get_db_connection
from backend.ai.gemini_client import GeminiClient
from backend.ai.prompts import PROMPT_OCR_PEDIDO
from backend.ai.learning import LearningSystem
from backend.generators.excel_generator import ExcelGenerator

logger = logging.getLogger(__name__)

class InventarioModule:
    def __init__(self, gemini_client: GeminiClient = None):
        self.gemini = gemini_client or GeminiClient()

    async def procesar_foto_pedido(self, imagen_path: str, centro_id: int, mes: int, anio: int) -> dict:
        """
        Procesa una foto de pedido mensual:
        1. OCR con Gemini 2.5 Flash
        2. Normaliza nombres
        3. Detecta anomalías vs histórico
        4. Guarda en SQLite
        5. Retorna los productos estructurados para confirmación
        """
        # 1. Obtener correcciones previas y armar prompt
        correcciones = LearningSystem.obtener_ejemplos_para_prompt(tipo="ocr", limite=5)
        prompt = PROMPT_OCR_PEDIDO.format(correcciones_previas=correcciones)

        # 2. Llamar a Gemini (espera respuesta JSON)
        resultado_ocr = await self.gemini.analizar_imagen(imagen_path, prompt, esperar_json=True)
        
        # 3. Normalizar productos y detectar anomalías
        productos_extraidos = resultado_ocr.get("productos", [])
        productos_normalizados = []
        anomalias = []

        conn = get_db_connection()
        try:
            # Asegurar catálogo básico cargado
            self._asegurar_catalogo_inicial(conn)
            
            for prod in productos_extraidos:
                nombre_crudo = prod.get("nombre", "").strip()
                cantidad = float(prod.get("cantidad", 1))
                unidad = prod.get("unidad", "unidades").strip().lower()
                
                # Normalizar usando catálogo de alias
                nombre_normalizado = self._normalizar_producto(conn, nombre_crudo)
                
                # Detectar si hay desvío de consumo
                es_anomala, nota_anomala = self._es_cantidad_anomala(conn, centro_id, nombre_normalizado, cantidad)
                
                prod_struct = {
                    "nombre": nombre_normalizado,
                    "cantidad": cantidad,
                    "unidad": unidad,
                    "es_anomalia": es_anomala,
                    "nota_anomalia": nota_anomala
                }
                productos_normalizados.append(prod_struct)
                if es_anomala:
                    anomalias.append(nombre_normalizado)
            
            # Guardar el registro de pedido como borrador / pendiente de confirmar
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO pedidos (centro_id, mes, anio, imagen_path, estado)
                VALUES (?, ?, ?, ?, 'pendiente')
                """,
                (centro_id, mes, anio, imagen_path)
            )
            pedido_id = cursor.lastrowid
            
            # Insertar las líneas correspondientes
            for p in productos_normalizados:
                conn.execute(
                    """
                    INSERT INTO pedido_lineas (pedido_id, producto, cantidad, unidad, es_anomalia, nota_anomalia)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (pedido_id, p["nombre"], p["cantidad"], p["unidad"], 1 if p["es_anomalia"] else 0, p["nota_anomalia"])
                )
            conn.commit()

            return {
                "pedido_id": pedido_id,
                "productos": productos_normalizados,
                "anomalias": anomalias,
                "confianza": resultado_ocr.get("confianza", 1.0),
                "notas": resultado_ocr.get("notas", "")
            }

        except Exception as e:
            logger.error(f"Error procesando el pedido de inventario: {e}")
            raise e
        finally:
            conn.close()

    def confirmar_pedido(self, pedido_id: int, productos_corregidos: list) -> str:
        """
        Confirma el pedido final editado por el usuario.
        1. Si hay diferencias, registra la corrección en el LearningSystem.
        2. Actualiza SQLite.
        3. Genera el Excel final de este pedido.
        4. Retorna la ruta física del Excel generado.
        """
        conn = get_db_connection()
        try:
            # Obtener datos originales del pedido
            cursor = conn.cursor()
            cursor.execute("SELECT centro_id, mes, anio, imagen_path FROM pedidos WHERE id = ?", (pedido_id,))
            pedido_row = cursor.fetchone()
            if not pedido_row:
                raise ValueError("No se encuentra el pedido especificado.")
            
            centro_id = pedido_row["centro_id"]
            mes = pedido_row["mes"]
            anio = pedido_row["anio"]
            
            # Obtener el nombre del centro
            cursor.execute("SELECT nombre FROM centros WHERE id = ?", (centro_id,))
            centro_nombre = cursor.fetchone()["nombre"]

            # Obtener líneas que el backend propuso originalmente
            cursor.execute("SELECT producto, cantidad, unidad FROM pedido_lineas WHERE pedido_id = ?", (pedido_id,))
            lineas_originales = [dict(r) for r in cursor.fetchall()]

            # Verificar si hubo corrección por parte del usuario
            original_dict = {"productos": [{"nombre": l["producto"], "cantidad": l["cantidad"], "unidad": l["unidad"]} for l in lineas_originales]}
            corregido_dict = {"productos": [{"nombre": p["nombre"], "cantidad": p["cantidad"], "unidad": p["unidad"]} for p in productos_corregidos]}
            
            if json.dumps(original_dict, sort_keys=True) != json.dumps(corregido_dict, sort_keys=True):
                # Guardar en base de datos para aprendizaje continuo
                LearningSystem.registrar_correccion("ocr", original_dict, original_dict, corregido_dict)

            # Limpiar líneas viejas e insertar las definitivas
            conn.execute("DELETE FROM pedido_lineas WHERE pedido_id = ?", (pedido_id,))
            
            anomalias = []
            for p in productos_corregidos:
                # Recalcular anomalías según valores guardados o actualizados
                es_anomala, nota_anomala = self._es_cantidad_anomala(conn, centro_id, p["nombre"], p["cantidad"])
                
                conn.execute(
                    """
                    INSERT INTO pedido_lineas (pedido_id, producto, cantidad, unidad, es_anomalia, nota_anomalia)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (pedido_id, p["nombre"], p["cantidad"], p["unidad"], 1 if es_anomala else 0, nota_anomala)
                )
                if es_anomala:
                    anomalias.append(p["nombre"])
                
                # Actualizar el catálogo de forma inteligente
                self._agregar_o_actualizar_catalogo(conn, p["nombre"], p["unidad"])

            # Cambiar estado del pedido
            conn.execute("UPDATE pedidos SET estado = 'confirmado' WHERE id = ?", (pedido_id,))
            conn.commit()

            # Generar el Excel
            excel_path = ExcelGenerator.generar_pedido_excel(centro_nombre, mes, anio, productos_corregidos, anomalias)
            
            # TODO: Activar DriveSync para subir el archivo
            return excel_path

        except Exception as e:
            logger.error(f"Error confirmando el pedido: {e}")
            raise e
        finally:
            conn.close()

    def _es_cantidad_anomala(self, conn, centro_id: int, producto_nombre: str, cantidad: float) -> tuple[bool, str]:
        """
        Verifica el histórico de los últimos 6 meses del centro para el producto dado.
        Retorna (es_anomala, motivo).
        """
        cursor = conn.cursor()
        # Obtener consumos previos del mismo producto en este centro
        cursor.execute(
            """
            SELECT pl.cantidad 
            FROM pedido_lineas pl
            JOIN pedidos p ON pl.pedido_id = p.id
            WHERE p.centro_id = ? AND pl.producto = ? AND p.estado = 'confirmado'
            ORDER BY p.anio DESC, p.mes DESC
            LIMIT 6
            """,
            (centro_id, producto_nombre)
        )
        consumos = [r["cantidad"] for r in cursor.fetchall()]
        
        if not consumos:
            # Producto nuevo en este centro
            return True, f"Primer pedido de este producto en el centro."
            
        media = sum(consumos) / len(consumos)
        if media == 0:
            return True, "Consumo inusual"
            
        desvio = (cantidad - media) / media
        
        # Alerta si hay un incremento del 50% o superior sobre la media histórica
        if desvio >= 0.50:
            return True, f"Consumo excede la media histórica en un {int(desvio*100)}% (Media: {media:.1f})."
        
        return False, ""

    def _normalizar_producto(self, conn, nombre_crudo: str) -> str:
        """
        Busca en el catálogo si existe el producto por nombre o en el listado de aliases.
        Retorna el nombre oficial normalizado.
        """
        nombre_clean = nombre_crudo.strip().lower()
        cursor = conn.cursor()
        
        # Buscar coincidencia exacta
        cursor.execute("SELECT nombre FROM catalogo WHERE LOWER(nombre) = ?", (nombre_clean,))
        row = cursor.fetchone()
        if row:
            return row["nombre"]
            
        # Buscar en alias
        cursor.execute("SELECT nombre, aliases FROM catalogo")
        for row in cursor.fetchall():
            aliases_str = row["aliases"]
            if aliases_str:
                try:
                    aliases = json.loads(aliases_str)
                    if nombre_clean in [a.lower() for a in aliases]:
                        return row["nombre"]
                except:
                    pass
                    
        # Si no lo encuentra, capitalizar y usar el crudo como nuevo
        return nombre_crudo.capitalize()

    def _agregar_o_actualizar_catalogo(self, conn, nombre: str, unidad: str):
        """Agrega un producto al catálogo si no existe."""
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, aliases FROM catalogo WHERE nombre = ?", (nombre,))
            row = cursor.fetchone()
            if not row:
                # Insertar nuevo
                conn.execute(
                    "INSERT INTO catalogo (nombre, aliases, unidad, categoria) VALUES (?, ?, ?, ?)",
                    (nombre, json.dumps([]), unidad, "limpieza")
                )
        except Exception as e:
            logger.error(f"Error actualizando catálogo: {e}")

    def _asegurar_catalogo_inicial(self, conn):
        """Carga un catálogo inicial de productos de limpieza por defecto."""
        productos_defecto = [
            ("Lejía", ["lejia", "cloro", "hipoclorito"], "litros", "quimicos"),
            ("Fregasuelos", ["suelos", "fregona", "friegasuelos"], "litros", "quimicos"),
            ("Limpiacristales", ["cristales", "cristal"], "litros", "quimicos"),
            ("Bolsas de basura 100L", ["bolsas grandes", "bolsas de basura", "basura grande"], "paquetes", "materiales"),
            ("Papel higiénico", ["papel", "higienico", "rollos wc"], "rollos", "materiales"),
            ("Bayetas", ["bayeta", "paños", "trapos"], "unidades", "materiales"),
            ("Fregonas", ["fregona", "mocho", "mocha"], "unidades", "utillaje"),
            ("Guantes de nitrilo", ["guantes", "guante latex"], "pares", "materiales"),
            ("Desengrasante", ["grasa", "quitagrasas"], "litros", "quimicos"),
            ("Gel WC", ["wc", "sanitario", "gel baño"], "litros", "quimicos")
        ]
        
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as total FROM catalogo")
        if cursor.fetchone()["total"] == 0:
            for nombre, aliases, unidad, cat in productos_defecto:
                conn.execute(
                    "INSERT INTO catalogo (nombre, aliases, unidad, categoria) VALUES (?, ?, ?, ?)",
                    (nombre, json.dumps(aliases), unidad, cat)
                )
            conn.commit()
