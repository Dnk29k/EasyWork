"""Módulo de lógica de negocio para la gestión de cuadrantes, turnos y tareas de centros."""
import logging
from backend.database import get_db_connection
from backend.generators.excel_generator import ExcelGenerator

logger = logging.getLogger(__name__)

class CuadrantesModule:
    @staticmethod
    def registrar_centro_completo(nombre: str, direccion: str, tipo: str, 
                                  turnos: list, zonas: list) -> int:
        """
        Registra un centro completo junto con sus turnos y zonas de limpieza iniciales.
        turnos: lista de diccionarios [{'tipo': 'mañana', 'hora_inicio': '07:00', 'hora_fin': '14:00'}]
        zonas: lista de diccionarios [{'nombre': 'Aulas', 'superficie_m2': 120.0, 'tipo_suelo': 'terrazo'}]
        """
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            # 1. Insertar Centro
            cursor.execute(
                "INSERT INTO centros (nombre, direccion, tipo) VALUES (?, ?, ?)",
                (nombre, direccion, tipo)
            )
            centro_id = cursor.lastrowid

            # 2. Insertar Turnos
            for turno in turnos:
                conn.execute(
                    "INSERT INTO turnos (centro_id, tipo, hora_inicio, hora_fin) VALUES (?, ?, ?, ?)",
                    (centro_id, turno['tipo'], turno.get('hora_inicio'), turno.get('hora_fin'))
                )

            # 3. Insertar Zonas
            for zona in zonas:
                conn.execute(
                    "INSERT INTO zonas (centro_id, nombre, superficie_m2, tipo_suelo) VALUES (?, ?, ?, ?)",
                    (centro_id, zona['nombre'], zona.get('superficie_m2', 0), zona.get('tipo_suelo', 'terrazo'))
                )

            conn.commit()
            return centro_id
        except Exception as e:
            logger.error(f"Error al registrar centro completo: {e}")
            raise e
        finally:
            conn.close()

    @staticmethod
    def asociar_tarea_a_zona(zona_id: int, descripcion: str, frecuencia: str, 
                             turno_exclusivo_id: int = None, duracion_minutos: int = 0) -> int:
        """Registra una tarea asociada a una zona de limpieza."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO tareas (zona_id, descripcion, frecuencia, turno_exclusivo_id, duracion_minutos)
                VALUES (?, ?, ?, ?, ?)
                """,
                (zona_id, descripcion, frecuencia, turno_exclusivo_id, duracion_minutos)
            )
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            logger.error(f"Error al asociar tarea: {e}")
            raise e
        finally:
            conn.close()

    @classmethod
    def generar_cuadrante_mensual(cls, centro_id: int, mes: int, anio: int) -> str:
        """
        Consulta la configuración del centro (zonas, tareas y turnos) y compila
        las tareas por turno y los días correspondientes para generar un Excel imprimible.
        Retorna la ruta local del archivo Excel generado.
        """
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            
            # Obtener nombre del centro
            cursor.execute("SELECT nombre FROM centros WHERE id = ?", (centro_id,))
            centro_row = cursor.fetchone()
            if not centro_row:
                raise ValueError("Centro no encontrado.")
            centro_nombre = centro_row["nombre"]

            # Obtener todos los turnos del centro
            cursor.execute("SELECT id, tipo FROM turnos WHERE centro_id = ?", (centro_id,))
            turnos = [dict(r) for r in cursor.fetchall()]

            # Estructurar los datos por turno para enviarlos al generador
            turnos_datos = {}
            
            for turno in turnos:
                turno_id = turno["id"]
                turno_tipo = turno["tipo"].capitalize() # Mañana / Tarde
                
                # Obtener las tareas asociadas a las zonas de este centro que correspondan a este turno
                # (tareas con turno_exclusivo_id = turno_id o tareas con turno_exclusivo_id IS NULL)
                cursor.execute(
                    """
                    SELECT t.id as tarea_id, t.descripcion, t.frecuencia, t.turno_exclusivo_id, z.nombre as zona_nombre
                    FROM tareas t
                    JOIN zonas z ON t.zona_id = z.id
                    WHERE z.centro_id = ? AND (t.turno_exclusivo_id = ? OR t.turno_exclusivo_id IS NULL)
                    """,
                    (centro_id, turno_id)
                )
                tareas = cursor.fetchall()
                
                turno_tareas_list = []
                for t in tareas:
                    frecuencia = t["frecuencia"].lower()
                    
                    # Decidir en qué días de la semana aplica según la frecuencia
                    dias = []
                    if "diaria" in frecuencia or "diario" in frecuencia:
                        dias = ["Lun", "Mar", "Mié", "Jue", "Vie"]
                    elif "l/m/v" in frecuencia or "lunes" in frecuencia and "miercoles" in frecuencia:
                        dias = ["Lun", "Mié", "Vie"]
                    elif "m/j" in frecuencia or "martes" in frecuencia and "jueves" in frecuencia:
                        dias = ["Mar", "Jue"]
                    elif "semanal" in frecuencia:
                        # Por defecto, viernes para limpiezas semanales
                        dias = ["Vie"]
                    elif "mensual" in frecuencia:
                        # Por defecto, primer lunes
                        dias = ["Lun"]
                    else:
                        # Si no coincide, poner de lunes a viernes
                        dias = ["Lun", "Mar", "Mié", "Jue", "Vie"]

                    exclusivo = t["turno_exclusivo_id"] is not None

                    turno_tareas_list.append({
                        "zona": t["zona_nombre"],
                        "descripcion": t["descripcion"],
                        "frecuencia": t["frecuencia"],
                        "dias": dias,
                        "exclusivo": exclusivo
                    })
                
                turnos_datos[turno_tipo] = turno_tareas_list

            # Generar Excel final
            excel_path = ExcelGenerator.generar_cuadrante_excel(centro_nombre, mes, anio, turnos_datos)
            return excel_path

        except Exception as e:
            logger.error(f"Error al generar cuadrante mensual del centro: {e}")
            raise e
        finally:
            conn.close()
