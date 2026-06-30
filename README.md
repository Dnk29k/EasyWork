# LimpiaGest 🧹✨
### Sistema Inteligente de Gestión de Limpieza y Licitaciones

LimpiaGest es una aplicación de escritorio local diseñada específicamente para facilitar y automatizar el trabajo diario de gestión de servicios de limpieza. Pensado para ser **ultra sencillo de utilizar** (sin configuraciones complejas de terminales o servidores), permite procesar visitas a nuevos centros, generar cuadrantes de trabajo, controlar inventarios mediante Inteligencia Artificial y sincronizar todo de manera transparente con Google Drive.

El sistema funciona al 100% de manera local y con coste mensual de 0 €, utilizando el PC del usuario y las APIs gratuitas de Google Gemini.

---

## 🚀 Guía de Inicio Rápido (Para Alberto)

Si es la primera vez que usas LimpiaGest en tu ordenador, sigue estos sencillos pasos:

### 1. Instalación Inicial (Solo la primera vez)
1. **Instalar Python:** Descarga e instala la última versión de [Python 3.12+ para Windows](https://www.python.org/downloads/). 
   > [!IMPORTANT]
   > Durante la instalación, es **obligatorio** marcar la casilla que dice **"Add Python.exe to PATH"** en la primera ventana del instalador. Si no lo haces, el sistema no podrá funcionar.
2. **Preparar el programa:** Abre la carpeta del proyecto y haz **doble clic** sobre el archivo `setup_inicial.bat`. 
   * Verás una ventana negra instalando todo automáticamente. Espera a que finalice y te pida pulsar una tecla para cerrar.

### 2. Uso Diario (Cómo abrir la aplicación)
* Para abrir LimpiaGest todos los días, simplemente haz **doble clic** en el archivo **`LimpiaGest.bat`**.
* Se abrirá automáticamente una ventana en tu navegador web (Google Chrome o el que uses por defecto) con el panel de control listo.
* *Nota: No cierres la pequeña ventana negra que aparece de fondo mientras uses el programa; es el motor que lo hace funcionar.*

---

## 🛠️ Configuración Inicial (En la pestaña "Ajustes")

Para que el sistema funcione a pleno rendimiento, realiza estas dos configuraciones rápidas desde la pestaña de **Ajustes** en la propia aplicación web:

### A. Clave de Gemini (Inteligencia Artificial)
Para que el lector de fotos de inventario y notas de visitas funcione, necesitas una clave gratuita de Google Gemini:
1. Entra en [Google AI Studio](https://aistudio.google.com/) con tu cuenta de Gmail.
2. Pulsa en **"Get API key"** y crea una clave nueva.
3. Cópiala y pégala en el campo correspondiente en la pestaña **Ajustes** de LimpiaGest.

### B. Copias de seguridad en Google Drive (Opcional)
Si deseas que todos los cuadrantes, albaranes y presentaciones generados se guarden solos en tu nube de Google Drive:
1. Coloca el archivo de credenciales de Google Drive (`client_secrets.json`) en la carpeta raíz del proyecto.
2. Al iniciar la aplicación, la sincronización se activará automáticamente de manera transparente.

---

## 📂 Módulos del Sistema

La herramienta se divide en cuatro apartados muy fáciles de identificar en el menú superior:

### 1. 📋 Licitaciones (Generador de PowerPoint)
* **¿Qué hace?**: Permite redactar notas de visitas a nuevos centros públicos (por ejemplo, colegios de la Junta de Andalucía) y adjuntar fotos tomadas con el móvil.
* **Resultado**: La Inteligencia Artificial analiza el texto y las imágenes, clasifica las superficies, extrae los problemas detectados y genera una **presentación de PowerPoint (.pptx) profesional** estructurada, con tablas de superficies y un elegante dossier fotográfico listo para enviar al cliente.

### 2. 📅 Cuadrantes (Generador de Excel)
* **¿Qué hace?**: Permite crear y gestionar centros, sus diferentes zonas (ej. Aulas, Baños, Pasillos) y turnos (Mañana, Tarde).
* **Resultado**: Genera de forma automatizada un cuadrante mensual en formato **Excel (.xlsx)** con un diseño premium y limpio, garantizando que no existan tareas solapadas ni turnos incompatibles.

### 3. 📦 Inventario con IA (OCR e Historial)
* **¿Qué hace?**: Permite subir una foto de un albarán arrugado o un pedido mensual escrito a mano por las limpiadoras en un papel.
* **Resultado**: La IA lee el manuscrito, normaliza los nombres de los productos según tu catálogo (ej. "lejia estrella 1l" se asocia correctamente en base de datos) y **compara las cantidades con la media de consumo histórico de los últimos 6 meses** en ese centro. Si hay un desvío inusual, avisa visualmente en color en un archivo **Excel (.xlsx)** generado al instante.

### 4. 🔄 Historial y Aprendizaje Continuo
* El sistema aprende de las correcciones. Si modificas a mano una lectura errónea del lector de IA, la base de datos local lo registra para no volver a cometer el mismo error de lectura la próxima vez.

---

## 💻 Documentación Técnica (Para Desarrolladores / ddaan)

### Arquitectura de Archivos

El proyecto sigue una estructura limpia SPA (Single Page Application) con un backend ligero en Python FastAPI y base de datos SQLite embebida:

```text
Alberto/
│
├── LimpiaGest.bat             # Lanzador de un clic para el usuario
├── setup_inicial.bat          # Script de instalación automática del venv
├── requirements.txt           # Dependencias del proyecto
├── client_secrets.json        # Credenciales de Google Drive (Usuario final)
│
├── backend/
│   ├── main.py                # Servidor FastAPI y Rutas API
│   ├── config.py              # Rutas de carpetas y carga de .env
│   ├── database.py            # Esquema y lógica de base de datos SQLite
│   │
│   ├── ai/
│   │   ├── gemini_client.py   # Integración con Google GenAI API
│   │   ├── prompts.py         # Ingeniería de Prompts adaptada
│   │   └── learning.py        # Algoritmo de feedback / corrección OCR
│   │
│   ├── generators/
│   │   ├── excel_generator.py # Generación de Excel estilizado (openpyxl)
│   │   └── pptx_generator.py  # Generación de Presentaciones (python-pptx)
│   │
│   └── modules/
│       ├── cuadrantes.py      # Lógica de cuadrantes y tareas
│       ├── inventario.py      # Lógica de pedidos e históricos
│       ├── licitaciones.py    # Lógica de análisis de visitas
│       └── drive_sync.py      # Sincronización asíncrona mediante PyDrive2
│
├── frontend/
│   ├── index.html             # Interfaz web SPA
│   ├── index.css              # Estilos personalizados (Premium Dark Mode)
│   └── app.js                 # Lógica interactiva de cliente
│
└── tests/
    └── test_backend.py        # Suite de pruebas unitarias (pytest)
```

### Tecnologías Utilizadas
* **Backend**: Python 3.12, FastAPI (Servidor Web asíncrono), Uvicorn.
* **Base de datos**: SQLite (Integrado mediante `sqlite3` estándar).
* **Generación de documentos**: `python-pptx` (Presentaciones PowerPoint), `openpyxl` y `pandas` (Hojas de cálculo Excel).
* **IA e Imagen**: `google-generativeai` (Gemini 2.5 Flash), `Pillow` (Procesamiento de imágenes).
* **Nube**: `PyDrive2` (Autenticación y subida automatizada de archivos a Google Drive).
* **Frontend**: HTML5, Vanilla CSS3 (sin frameworks de estilo pesados, optimizado con variables y transiciones para look premium), JavaScript Moderno (Fetch API).

### Suite de Pruebas
Puedes comprobar que todos los módulos backend y generadores de documentos funcionan correctamente ejecutando `pytest` desde tu entorno virtual:

```bash
# Activar entorno virtual
venv\Scripts\activate

# Ejecutar test
pytest
```

---

## 🔒 Privacidad y Seguridad
* **Localhost absoluto**: La aplicación corre exclusivamente de manera local en el ordenador del usuario (`127.0.0.1:8080`). No se envían datos sensibles de clientes, cuadrantes o centros a servidores externos de terceros, excepto a la API oficial de Google Gemini para realizar los procesos de Inteligencia Artificial.
* **Control de accesos a Drive**: La vinculación de Google Drive se realiza mediante la API segura de OAuth y los datos de subida quedan restringidos exclusivamente a la carpeta que definas.
