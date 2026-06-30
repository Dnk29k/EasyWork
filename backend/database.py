"""Inicialización y gestión de la base de datos SQLite para LimpiaGest."""
import sqlite3
from backend.config import DB_PATH

SCHEMA = """
-- Centros de limpieza
CREATE TABLE IF NOT EXISTS centros (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    direccion TEXT,
    tipo TEXT,  -- colegio, hospital, oficina, residencia, otro
    activo BOOLEAN DEFAULT 1,
    fecha_alta TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Zonas de cada centro
CREATE TABLE IF NOT EXISTS zonas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    centro_id INTEGER REFERENCES centros(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    superficie_m2 REAL,
    tipo_suelo TEXT -- terrazo, gres, mármol, vinilo, moqueta, otro
);

-- Turnos por centro
CREATE TABLE IF NOT EXISTS turnos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    centro_id INTEGER REFERENCES centros(id) ON DELETE CASCADE,
    tipo TEXT NOT NULL,  -- mañana, tarde
    hora_inicio TEXT,
    hora_fin TEXT
);

-- Tareas asignadas a zonas
CREATE TABLE IF NOT EXISTS tareas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    zona_id INTEGER REFERENCES zonas(id) ON DELETE CASCADE,
    descripcion TEXT NOT NULL,
    frecuencia TEXT NOT NULL,  -- diaria, semanal, mensual, L/M/V, Mar/Jue, etc.
    turno_exclusivo_id INTEGER REFERENCES turnos(id) ON DELETE SET NULL,  -- NULL indica ambos
    duracion_minutos INTEGER DEFAULT 0
);

-- Pedidos de inventario (histórico)
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    centro_id INTEGER REFERENCES centros(id) ON DELETE CASCADE,
    mes INTEGER NOT NULL,
    anio INTEGER NOT NULL,
    fecha_procesado TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    imagen_path TEXT,
    estado TEXT DEFAULT 'procesado'  -- procesado, corregido, error
);

-- Líneas de pedido (productos)
CREATE TABLE IF NOT EXISTS pedido_lineas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER REFERENCES pedidos(id) ON DELETE CASCADE,
    producto TEXT NOT NULL,
    cantidad REAL NOT NULL,
    unidad TEXT NOT NULL,
    es_anomalia BOOLEAN DEFAULT 0,
    nota_anomalia TEXT
);

-- Catálogo de productos (crece dinámicamente con el uso)
CREATE TABLE IF NOT EXISTS catalogo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    aliases TEXT,  -- JSON array de nombres alternativos (ej: ["lejia", "cloro"])
    unidad TEXT,
    categoria TEXT  -- quimicos, materiales, utillaje
);

-- Correcciones del usuario (para aprendizaje incremental)
CREATE TABLE IF NOT EXISTS correcciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,  -- ocr, cuadrante, presentacion
    entrada TEXT,        -- JSON con la entrada original
    salida_incorrecta TEXT,  -- JSON con lo que el sistema devolvió
    salida_correcta TEXT,    -- JSON con la corrección del usuario
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Licitaciones / presentaciones
CREATE TABLE IF NOT EXISTS licitaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_centro TEXT NOT NULL,
    referencia TEXT,
    datos_centro TEXT,  -- JSON con datos estructurados extraídos
    pptx_path TEXT,
    fecha_visita TEXT,
    fecha_licitacion TEXT,
    estado TEXT DEFAULT 'borrador' -- borrador, generado, presentado
);
"""

def get_db_connection():
    """Obtiene una conexión activa a la base de datos, habilitando claves foráneas."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Crea las tablas según el esquema si no existen."""
    conn = get_db_connection()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
        print("Base de datos inicializada correctamente.")
    except Exception as e:
        print(f"Error al inicializar la base de datos: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
