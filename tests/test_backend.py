"""Pruebas unitarias e integradas para validar el backend y los generadores de LimpiaGest."""
import os
import shutil
import pytest
from backend.database import get_db_connection, init_db
from backend.generators.excel_generator import ExcelGenerator
from backend.generators.pptx_generator import PPTXGenerator
from backend.modules.cuadrantes import CuadrantesModule

@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    """Inicializa la base de datos para los tests."""
    init_db()
    yield

def test_database_connection():
    """Verifica que la conexión a SQLite se realice correctamente y las tablas existan."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row["name"] for row in cursor.fetchall()]
    conn.close()
    
    assert "centros" in tables
    assert "zonas" in tables
    assert "tareas" in tables
    assert "pedidos" in tables
    assert "pedido_lineas" in tables

def test_excel_generator_pedido():
    """Valida la generación de una hoja Excel para un pedido."""
    centro = "Centro Test"
    mes = 7
    anio = 2026
    productos = [
        {"nombre": "Lejía", "cantidad": 5.0, "unidad": "litros"},
        {"nombre": "Fregasuelos", "cantidad": 2.0, "unidad": "litros"}
    ]
    anomalias = ["Lejía"]

    excel_path = ExcelGenerator.generar_pedido_excel(centro, mes, anio, productos, anomalias)
    assert os.path.exists(excel_path)
    assert excel_path.endswith(".xlsx")
    
    # Limpieza
    if os.path.exists(excel_path):
        os.remove(excel_path)

def test_excel_generator_cuadrante():
    """Valida la generación del Excel de cuadrante mensual con pestañas por turno."""
    centro = "Centro Test"
    mes = 7
    anio = 2026
    turnos_datos = {
        "Mañana": [
            {"zona": "Aulas", "descripcion": "Limpieza general", "frecuencia": "Diaria", "dias": ["Lun", "Mar", "Mié", "Jue", "Vie"], "exclusivo": True}
        ],
        "Tarde": [
            {"zona": "Baños", "descripcion": "Desinfección", "frecuencia": "L/M/V", "dias": ["Lun", "Mié", "Vie"], "exclusivo": False}
        ]
    }

    excel_path = ExcelGenerator.generar_cuadrante_excel(centro, mes, anio, turnos_datos)
    assert os.path.exists(excel_path)
    assert excel_path.endswith(".xlsx")
    
    # Limpieza
    if os.path.exists(excel_path):
        os.remove(excel_path)

def test_pptx_generator():
    """Valida que el generador de PowerPoint cree un archivo PPTX correcto."""
    datos_centro = {
        "nombre_centro": "Colegio Test",
        "direccion": "Calle Falsa 123",
        "municipio": "Sevilla",
        "tipo_centro": "colegio",
        "superficie_total_m2": 500.0,
        "numero_plantas": 2,
        "zonas": [
            {"nombre": "Aulas", "superficie_m2": 300.0, "tipo_suelo": "terrazo", "frecuencia_limpieza": "diaria"},
            {"nombre": "Baños", "superficie_m2": 50.0, "tipo_suelo": "gres", "frecuencia_limpieza": "diaria"}
        ],
        "observaciones": "Observaciones de test"
    }

    pptx_path = PPTXGenerator.generar_presentacion_licitacion(datos_centro)
    assert os.path.exists(pptx_path)
    assert pptx_path.endswith(".pptx")
    
    # Limpieza
    if os.path.exists(pptx_path):
        os.remove(pptx_path)

def test_cuadrantes_module_flow():
    """Prueba el flujo completo del módulo de cuadrantes en base de datos."""
    conn = get_db_connection()
    # Limpiar centros de test previos
    conn.execute("DELETE FROM centros WHERE nombre = 'Colegio de Test Cuadrantes'")
    conn.commit()
    conn.close()

    # 1. Registrar centro
    centro_id = CuadrantesModule.registrar_centro_completo(
        nombre="Colegio de Test Cuadrantes",
        direccion="Calle Principal 10",
        tipo="colegio",
        turnos=[{"tipo": "mañana", "hora_inicio": "08:00", "hora_fin": "15:00"}],
        zonas=[{"nombre": "Aulas", "superficie_m2": 100.0, "tipo_suelo": "terrazo"}]
    )
    assert centro_id > 0

    # Obtener zona_id insertado
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM zonas WHERE centro_id = ?", (centro_id,))
    zona_id = cursor.fetchone()["id"]
    conn.close()

    # 2. Asociar tarea
    tarea_id = CuadrantesModule.asociar_tarea_a_zona(
        zona_id=zona_id,
        descripcion="Barrer y fregar",
        frecuencia="Diaria"
    )
    assert tarea_id > 0

    # 3. Generar Excel
    excel_path = CuadrantesModule.generar_cuadrante_mensual(centro_id, 7, 2026)
    assert os.path.exists(excel_path)
    
    # Limpieza final
    if os.path.exists(excel_path):
        os.remove(excel_path)
        
    conn = get_db_connection()
    conn.execute("DELETE FROM centros WHERE id = ?", (centro_id,))
    conn.commit()
    conn.close()
