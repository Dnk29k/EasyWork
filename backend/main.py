"""Servidor Web FastAPI y endpoints de API para LimpiaGest."""
import os
import shutil
import logging
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.config import BASE_DIR, HOST, PORT, UPLOADS_DIR, GEMINI_API_KEY
from backend.database import get_db_connection, init_db
from backend.ai.gemini_client import GeminiClient
from backend.modules.inventario import InventarioModule
from backend.modules.licitaciones import LicitacionesModule
from backend.modules.cuadrantes import CuadrantesModule
from backend.modules.drive_sync import DriveSyncService

# Logger setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Asegurar base de datos inicializada al arranque
init_db()

# Inicializar servicios
drive_service = DriveSyncService()
drive_service.inicializar()

app = FastAPI(title="LimpiaGest API", version="1.0.0")

# Permitir peticiones CORS locales
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------------------
# MODELOS DE DATOS DE ENTRADA (PYDANTIC)
# -------------------------------------------------------------
class CentroInput(BaseModel):
    nombre: str
    direccion: Optional[str] = ""
    tipo: Optional[str] = "otro"
    turnos: Optional[List[dict]] = []
    zonas: Optional[List[dict]] = []

class TareaInput(BaseModel):
    descripcion: str
    frecuencia: str
    turno_exclusivo_id: Optional[int] = None
    duracion_minutos: Optional[int] = 0

class LineaPedidoInput(BaseModel):
    nombre: str
    cantidad: float
    unidad: str

class ConfirmarPedidoInput(BaseModel):
    pedido_id: int
    productos: List[LineaPedidoInput]

class ConfirmarLicitacionInput(BaseModel):
    datos_centro: dict
    fotos_adjuntas: Optional[List[str]] = []

class SettingsInput(BaseModel):
    gemini_key: str
    drive_active: bool

# -------------------------------------------------------------
# ENDPOINTS DE CONFIGURACIÓN Y AJUSTES
# -------------------------------------------------------------
@app.get("/api/settings")
def get_settings():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as total FROM catalogo")
    catalogo_count = cursor.fetchone()["total"]
    conn.close()

    return {
        "gemini_configured": bool(GEMINI_API_KEY),
        "drive_configured": drive_service.initialized,
        "catalogo_size": catalogo_count
    }

@app.post("/api/settings")
def update_settings(data: SettingsInput):
    # Guardar en archivo .env local
    try:
        env_path = os.path.join(BASE_DIR, ".env")
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(f"GEMINI_API_KEY={data.gemini_key}\n")
            
        # Recargar en caliente
        global GEMINI_API_KEY
        GEMINI_API_KEY = data.gemini_key
        os.environ["GEMINI_API_KEY"] = data.gemini_key
        
        # Reinicializar clientes con la nueva clave
        global drive_service
        drive_service.inicializar()
        
        return {"status": "ok", "message": "Configuración guardada. Reinicia para aplicar."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------------------------------------------
# ENDPOINTS DE GESTIÓN DE CENTROS Y TAREAS
# -------------------------------------------------------------
@app.get("/api/centros")
def get_centros():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM centros WHERE activo = 1 ORDER BY nombre ASC")
    centros = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return centros

@app.post("/api/centros")
def create_centro(centro: CentroInput):
    try:
        centro_id = CuadrantesModule.registrar_centro_completo(
            nombre=centro.nombre,
            direccion=centro.direccion,
            tipo=centro.tipo,
            turnos=centro.turnos,
            zonas=centro.zonas
        )
        return {"status": "ok", "centro_id": centro_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error al registrar centro: {e}")

@app.get("/api/centros/{centro_id}/zonas")
def get_zonas_centro(centro_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM zonas WHERE centro_id = ?", (centro_id,))
    zonas = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return zonas

@app.get("/api/centros/{centro_id}/turnos")
def get_turnos_centro(centro_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM turnos WHERE centro_id = ?", (centro_id,))
    turnos = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return turnos

@app.post("/api/zonas/{zona_id}/tareas")
def add_tarea_zona(zona_id: int, tarea: TareaInput):
    try:
        tarea_id = CuadrantesModule.asociar_tarea_a_zona(
            zona_id=zona_id,
            descripcion=tarea.descripcion,
            frecuencia=tarea.frecuencia,
            turno_exclusivo_id=tarea.turno_exclusivo_id,
            duracion_minutos=tarea.duracion_minutos
        )
        return {"status": "ok", "tarea_id": tarea_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# -------------------------------------------------------------
# ENDPOINTS DE INVENTARIO
# -------------------------------------------------------------
@app.post("/api/inventario/procesar")
async def procesar_inventario(
    centro_id: int = Form(...),
    mes: int = Form(...),
    anio: int = Form(...),
    foto: UploadFile = File(...)
):
    # Guardar archivo temporal
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    temp_path = os.path.join(UPLOADS_DIR, f"temp_{foto.filename}")
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(foto.file, buffer)

    try:
        client = GeminiClient()
        module = InventarioModule(client)
        resultado = await module.procesar_foto_pedido(
            imagen_path=temp_path,
            centro_id=centro_id,
            mes=mes,
            anio=anio
        )
        return resultado
    except Exception as e:
        logger.error(f"Error procesando OCR: {e}")
        raise HTTPException(status_code=500, detail=f"Error en lectura de imagen: {e}")

@app.post("/api/inventario/confirmar")
def confirmar_inventario(data: ConfirmarPedidoInput, background_tasks: BackgroundTasks):
    try:
        module = InventarioModule()
        productos = [{"nombre": p.nombre, "cantidad": p.cantidad, "unidad": p.unidad} for p in data.productos]
        
        # Generar Excel
        excel_path = module.confirmar_pedido(
            pedido_id=data.pedido_id,
            productos_corregidos=productos
        )

        # Enviar a Google Drive en segundo plano si está disponible
        if drive_service.initialized:
            background_tasks.add_task(
                drive_service.subir_archivo,
                ruta_local=excel_path,
                modulo="Inventario",
                subcarpeta_nombre=f"Pedidos_{datetime_now_str()}"
            )

        return {
            "status": "ok",
            "excel_path": excel_path,
            "filename": os.path.basename(excel_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------------------------------------------
# ENDPOINTS DE LICITACIONES / PRESENTACIONES
# -------------------------------------------------------------
@app.post("/api/licitaciones/procesar")
async def procesar_licitacion(
    notas: str = Form(...),
    fotos: List[UploadFile] = File(None)
):
    saved_paths = []
    if fotos:
        for foto in fotos:
            temp_path = os.path.join(UPLOADS_DIR, f"licit_{foto.filename}")
            with open(temp_path, "wb") as buffer:
                shutil.copyfileobj(foto.file, buffer)
            saved_paths.append(temp_path)

    try:
        client = GeminiClient()
        module = LicitacionesModule(client)
        
        # Analizar datos
        datos_centro = await module.procesar_visita_centro(notas, saved_paths)
        return {
            "datos_centro": datos_centro,
            "fotos_guardadas": saved_paths
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/licitaciones/confirmar")
def confirmar_licitacion(data: ConfirmarLicitacionInput, background_tasks: BackgroundTasks):
    try:
        module = LicitacionesModule()
        licitacion_id, pptx_path = module.guardar_y_generar_propuesta(
            datos_centro=data.datos_centro,
            fotos_paths=data.fotos_adjuntas
        )

        # Sincronizar con Drive en background
        if drive_service.initialized:
            background_tasks.add_task(
                drive_service.subir_archivo,
                ruta_local=pptx_path,
                modulo="Presentaciones"
            )

        return {
            "status": "ok",
            "licitacion_id": licitacion_id,
            "pptx_path": pptx_path,
            "filename": os.path.basename(pptx_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------------------------------------------
# ENDPOINTS DE CUADRANTES
# -------------------------------------------------------------
@app.get("/api/cuadrantes/generar")
def generar_cuadrante(centro_id: int, mes: int, anio: int, background_tasks: BackgroundTasks):
    try:
        excel_path = CuadrantesModule.generar_cuadrante_mensual(centro_id, mes, anio)
        
        if drive_service.initialized:
            background_tasks.add_task(
                drive_service.subir_archivo,
                ruta_local=excel_path,
                modulo="Cuadrantes",
                subcarpeta_nombre=f"Centro_{centro_id}"
            )

        return {
            "status": "ok",
            "excel_path": excel_path,
            "filename": os.path.basename(excel_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------------------------------------------
# DESCARGA DE ARCHIVOS LOCALES
# -------------------------------------------------------------
@app.get("/api/descargar")
def descargar_archivo(ruta: str):
    # Validar que el archivo esté en uploads por seguridad
    filename = os.path.basename(ruta)
    secure_path = os.path.join(UPLOADS_DIR, filename)
    if os.path.exists(secure_path):
        return FileResponse(secure_path, filename=filename)
    raise HTTPException(status_code=404, detail="Archivo no encontrado.")

# Helper utilities
def datetime_now_str():
    from datetime import datetime
    return datetime.now().strftime("%Y-%m")

# -------------------------------------------------------------
# SERVIR FRONTEND ESTÁTICO (CHROME LOCALHOST)
# -------------------------------------------------------------
frontend_dir = os.path.join(BASE_DIR, "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
else:
    logger.warning("No se ha encontrado el directorio de frontend. El servidor solo responderá a la API.")

if __name__ == "__main__":
    import uvicorn
    logger.info(f"Iniciando servidor local en http://{HOST}:{PORT}")
    uvicorn.run("backend.main:app", host=HOST, port=PORT, reload=True)
