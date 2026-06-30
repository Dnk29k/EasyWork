"""Servicio de sincronización automática de archivos generados con Google Drive."""
import os
import logging
from pydrive2.auth import GoogleAuth
from pydrive2.drive import GoogleDrive
from backend.config import BASE_DIR, DRIVE_ROOT_FOLDER

logger = logging.getLogger(__name__)

class DriveSyncService:
    def __init__(self):
        self.drive = None
        self.gauth = None
        self.initialized = False
        
    def inicializar(self) -> bool:
        """
        Intenta inicializar la autenticación con Google Drive.
        Busca client_secrets.json en el directorio base.
        Si se autentica con éxito una vez, guarda credentials.txt para futuras ejecuciones sin login.
        """
        client_secrets_path = os.path.join(BASE_DIR, "client_secrets.json")
        if not os.path.exists(client_secrets_path):
            logger.warning(
                "No se encontró 'client_secrets.json'. La sincronización automática con Google Drive no estará activa. "
                "Crea este archivo en la raíz del proyecto para activarla."
            )
            return False

        try:
            # Configurar ruta de credenciales guardadas
            credentials_path = os.path.join(BASE_DIR, "credentials.txt")
            
            self.gauth = GoogleAuth()
            # Cargar credenciales previas
            self.gauth.LoadCredentialsFile(credentials_path)
            
            if self.gauth.credentials is None:
                # Requiere autenticación inicial por navegador
                logger.info("Requiere autenticación con Google Drive por primera vez...")
                self.gauth.LocalWebserverAuth()
            elif self.gauth.access_token_expired:
                # Refrescar token
                logger.info("Refrescando token de acceso expirado de Google Drive...")
                self.gauth.Refresh()
            else:
                # Usar credenciales cargadas
                self.gauth.Authorize()
                
            # Guardar credenciales de sesión actuales
            self.gauth.SaveCredentialsFile(credentials_path)
            self.drive = GoogleDrive(self.gauth)
            self.initialized = True
            logger.info("Sincronización con Google Drive inicializada con éxito.")
            return True
            
        except Exception as e:
            logger.error(f"Error al inicializar la autenticación con Google Drive: {e}")
            return False

    def obtener_o_crear_carpeta(self, nombre_carpeta: str, parent_id: str = None) -> str:
        """Busca una carpeta por nombre en Drive, si no existe la crea. Retorna su ID."""
        if not self.initialized or not self.drive:
            return ""

        query = f"title = '{nombre_carpeta}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        if parent_id:
            query += f" and '{parent_id}' in parents"
            
        try:
            file_list = self.drive.ListFile({'q': query}).GetList()
            if file_list:
                # Carpeta ya existe
                return file_list[0]['id']
            
            # Crear nueva carpeta
            meta = {
                'title': nombre_carpeta,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            if parent_id:
                meta['parents'] = [{'id': parent_id}]
                
            folder = self.drive.CreateFile(meta)
            folder.Upload()
            logger.info(f"Carpeta '{nombre_carpeta}' creada en Google Drive.")
            return folder['id']
            
        except Exception as e:
            logger.error(f"Error al obtener/crear carpeta '{nombre_carpeta}' en Drive: {e}")
            return ""

    def subir_archivo(self, ruta_local: str, modulo: str, subcarpeta_nombre: str = None) -> str:
        """
        Sube un archivo local a Google Drive bajo la carpeta correspondiente al módulo:
        Limpieza / [Inventario | Cuadrantes | Presentaciones] / [Año-Mes / Centro]
        Retorna la URL web del archivo subido en Google Drive o cadena vacía si falla.
        """
        if not self.initialized:
            # Intentar inicializar en caliente por si se configuró después del inicio
            if not self.inicializar():
                logger.warning(f"Sincronización inactiva. El archivo se conserva localmente en: {ruta_local}")
                return ""

        if not os.path.exists(ruta_local):
            logger.error(f"No existe el archivo local para subir: {ruta_local}")
            return ""

        try:
            # 1. Obtener o crear carpeta raíz "LimpiaGest"
            root_id = self.obtener_o_crear_carpeta(DRIVE_ROOT_FOLDER)
            if not root_id:
                return ""

            # 2. Obtener o crear carpeta de módulo (ej. "Inventario")
            mod_id = self.obtener_o_crear_carpeta(modulo, parent_id=root_id)
            if not mod_id:
                return ""

            # 3. Obtener o crear subcarpeta temporal o por centro si se indica
            target_folder_id = mod_id
            if subcarpeta_nombre:
                sub_id = self.obtener_o_crear_carpeta(subcarpeta_nombre, parent_id=mod_id)
                if sub_id:
                    target_folder_id = sub_id

            # 4. Subir el archivo
            nombre_archivo = os.path.basename(ruta_local)
            
            # Comprobar si ya existe para sobrescribirlo y mantener el mismo enlace
            query = f"title = '{nombre_archivo}' and '{target_folder_id}' in parents and trashed = false"
            file_list = self.drive.ListFile({'q': query}).GetList()
            
            if file_list:
                # Sobrescribir existente
                file_drive = file_list[0]
                logger.info(f"Actualizando archivo existente '{nombre_archivo}' en Drive...")
            else:
                # Crear nuevo
                file_drive = self.drive.CreateFile({
                    'title': nombre_archivo,
                    'parents': [{'id': target_folder_id}]
                })
                logger.info(f"Creando nuevo archivo '{nombre_archivo}' en Drive...")
                
            file_drive.SetContentFile(ruta_local)
            file_drive.Upload()
            
            # Obtener el enlace alternativo para compartir/ver
            web_url = file_drive.get('alternateLink', '')
            logger.info(f"Archivo subido con éxito: {web_url}")
            return web_url

        except Exception as e:
            logger.error(f"Error al subir el archivo {ruta_local} a Google Drive: {e}")
            return ""
