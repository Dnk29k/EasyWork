"""Configuración central de LimpiaGest."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno desde un archivo .env si existe
load_dotenv()

# Rutas del sistema
BASE_DIR = Path(__file__).parent.parent.resolve()
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "limpigest.db"
TEMPLATES_DIR = BASE_DIR / "backend" / "templates"

# Asegurar que los directorios necesarios existen
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

# API Keys (se leen de .env o variables de entorno)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Configuración del Servidor
HOST = "127.0.0.1"  # Ejecución en local
PORT = 8080

# Google Drive API
DRIVE_ROOT_FOLDER = "LimpiaGest"
