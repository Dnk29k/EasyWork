// ==========================================================================
// LÓGICA DE CONTROL DEL FRONTEND (CLIENTE SPA)
// ==========================================================================

const API_BASE = "http://localhost:8080/api";

// Estado global de la vista activa
let centrosList = [];
let ultimoPedidoId = null;
let ultimaLicitacionData = null;
let fotosLicitacionGuardadas = [];

document.addEventListener("DOMContentLoaded", () => {
    // Inicializar navegación lateral
    setupNavigation();
    
    // Cargar configuraciones del sistema y centros
    cargarAjustes();
    cargarCentros();
    
    // Inicializar zonas Drag and Drop
    setupDragAndDrop();
    
    // Escuchar envíos de formularios
    setupFormListeners();
});

// 1. CONTROL DE NAVEGACIÓN Y TABS
function setupNavigation() {
    const navItems = document.querySelectorAll(".nav-item");
    navItems.forEach(item => {
        item.addEventListener("click", () => {
            // Desactivar anterior
            document.querySelectorAll(".nav-item").forEach(i => i.classList.remove("active"));
            document.querySelectorAll(".content-section").forEach(s => s.classList.remove("active"));
            
            // Activar actual
            item.classList.add("active");
            const target = item.getAttribute("data-target");
            document.getElementById(target).classList.add("active");
        });
    });
}

function switchTab(tabId) {
    // Navegación forzada por código
    const button = document.querySelector(`[data-target="${tabId}"]`);
    if (button) button.click();
}

// 2. CARGA DE DATOS DESDE EL BACKEND
async function cargarCentros() {
    try {
        const response = await fetch(`${API_BASE}/centros`);
        if (!response.ok) throw new Error("Error al obtener centros.");
        centrosList = await response.json();
        
        // Rellenar selectores del DOM
        const selectInventario = document.getElementById("select-centro-inventario");
        const selectCuadrante = document.getElementById("select-centro-cuadrante");
        
        // Resetear
        selectInventario.innerHTML = '<option value="">Selecciona un centro...</option>';
        selectCuadrante.innerHTML = '<option value="">Selecciona un centro...</option>';
        
        centrosList.forEach(c => {
            const opt1 = document.createElement("option");
            opt1.value = c.id;
            opt1.textContent = c.nombre;
            selectInventario.appendChild(opt1);
            
            const opt2 = document.createElement("option");
            opt2.value = c.id;
            opt2.textContent = c.nombre;
            selectCuadrante.appendChild(opt2);
        });

        // Actualizar estadísticas del Home
        document.getElementById("num-centros-stat").textContent = centrosList.length;

    } catch (error) {
        console.error(error);
    }
}

async function cargarAjustes() {
    try {
        const response = await fetch(`${API_BASE}/settings`);
        if (!response.ok) throw new Error("Error al cargar ajustes.");
        const data = await response.json();
        
        // Actualizar UI de Ajustes
        const keyInput = document.getElementById("ajuste-gemini-key");
        if (data.gemini_configured) {
            keyInput.placeholder = "•••••••••••••••••••••••• (Configurada)";
            document.getElementById("status-gemini-bullet").textContent = "🟢";
            document.getElementById("status-gemini-texto").textContent = "Conectado y Activo";
        } else {
            document.getElementById("status-gemini-bullet").textContent = "🔴";
            document.getElementById("status-gemini-texto").textContent = "Sin Configurar";
        }

        const driveBullet = document.getElementById("status-drive-bullet");
        const driveText = document.getElementById("status-drive-texto");
        const driveStatHome = document.getElementById("status-drive-stat");
        
        if (data.drive_configured) {
            driveBullet.textContent = "🟢";
            driveText.textContent = "Sincronización Activa";
            driveStatHome.textContent = "Activo";
        } else {
            driveBullet.textContent = "🔴";
            driveText.textContent = "Desactivado (Falta client_secrets.json)";
            driveStatHome.textContent = "Inactivo";
        }
    } catch (error) {
        console.error(error);
    }
}

// 3. EVENTOS DRAG & DROP
function setupDragAndDrop() {
    // Drop zone para pedidos
    const dropPedido = document.getElementById("drop-zone-pedido");
    const filePedido = document.getElementById("file-pedido");
    
    dropPedido.addEventListener("click", () => filePedido.click());
    filePedido.addEventListener("change", () => {
        if (filePedido.files.length > 0) {
            document.getElementById("file-pedido-name").textContent = `📄 ${filePedido.files[0].name}`;
        }
    });

    // Drop zone para licitaciones
    const dropLicitacion = document.getElementById("drop-zone-licitacion");
    const filesLicitacion = document.getElementById("files-licitacion");
    
    dropLicitacion.addEventListener("click", () => filesLicitacion.click());
    filesLicitacion.addEventListener("change", () => {
        const count = filesLicitacion.files.length;
        if (count > 0) {
            document.getElementById("files-licitacion-names").textContent = `📸 ${count} fotos seleccionadas`;
        }
    });

    // Eventos dragover/dragleave sutiles
    [dropPedido, dropLicitacion].forEach(zone => {
        zone.addEventListener("dragover", (e) => {
            e.preventDefault();
            zone.classList.add("dragover");
        });
        zone.addEventListener("dragleave", () => {
            zone.classList.remove("dragover");
        });
        zone.addEventListener("drop", (e) => {
            e.preventDefault();
            zone.classList.remove("dragover");
            const input = zone.querySelector("input[type='file']");
            if (e.dataTransfer.files.length > 0) {
                input.files = e.dataTransfer.files;
                
                // Disparar evento manual
                const event = new Event('change');
                input.dispatchEvent(event);
            }
        });
    });
}

// 4. ENVÍO DE FORMULARIOS E INTEGRACIÓN API
function setupFormListeners() {
    // Procesar pedido (OCR)
    const formOcr = document.getElementById("form-ocr");
    formOcr.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        const btn = document.getElementById("btn-procesar-ocr");
        btn.disabled = true;
        btn.textContent = "Leyendo imagen con IA...";

        const formData = new FormData();
        formData.append("centro_id", document.getElementById("select-centro-inventario").value);
        formData.append("mes", document.getElementById("select-mes-inventario").value);
        formData.append("anio", document.getElementById("input-anio-inventario").value);
        formData.append("foto", document.getElementById("file-pedido").files[0]);

        try {
            const response = await fetch(`${API_BASE}/inventario/procesar`, {
                method: "POST",
                body: formData
            });
            
            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "Error al procesar pedido.");
            }

            const data = await response.json();
            ultimoPedidoId = data.pedido_id;
            
            // Mostrar panel de confirmación y rellenar tabla
            document.getElementById("panel-confirmacion-pedido").style.display = "block";
            document.getElementById("ocr-confidence-val").textContent = `${Math.round(data.confianza * 100)}%`;
            
            const tbody = document.getElementById("tbody-ocr-productos");
            tbody.innerHTML = ""; // Vaciar anterior

            data.productos.forEach((p, idx) => {
                agregarFilaATablaOCR(p.nombre, p.cantidad, p.unidad, p.es_anomalia, p.nota_anomalia);
            });

            // Hacer scroll hasta el panel
            document.getElementById("panel-confirmacion-pedido").scrollIntoView({ behavior: 'smooth' });

        } catch (error) {
            alert(`Error: ${error.message}`);
        } finally {
            btn.disabled = false;
            btn.textContent = "Procesar Imagen con IA";
        }
    });

    // Procesar licitación (visita de inspección)
    const formLicitacion = document.getElementById("form-licitacion");
    formLicitacion.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        const btn = document.getElementById("btn-procesar-licitacion");
        btn.disabled = true;
        btn.textContent = "Analizando visita con IA...";

        const formData = new FormData();
        formData.append("notas", document.getElementById("notas-licitacion").value);
        
        const fileInput = document.getElementById("files-licitacion");
        if (fileInput.files.length > 0) {
            for (let i = 0; i < fileInput.files.length; i++) {
                formData.append("fotos", fileInput.files[i]);
            }
        }

        try {
            const response = await fetch(`${API_BASE}/licitaciones/procesar`, {
                method: "POST",
                body: formData
            });

            if (!response.ok) throw new Error("Error en el análisis de visita.");
            const data = await response.json();
            
            ultimaLicitacionData = data.datos_centro;
            fotosLicitacionGuardadas = data.fotos_guardadas;

            // Rellenar panel de confirmación
            document.getElementById("panel-confirmacion-licitacion").style.display = "block";
            document.getElementById("licit-nombre-centro").value = ultimaLicitacionData.nombre_centro || "";
            document.getElementById("licit-referencia").value = ultimaLicitacionData.referencia || "Licitación Junta de Andalucía";
            document.getElementById("licit-m2").value = ultimaLicitacionData.superficie_total_m2 || 0;
            document.getElementById("licit-plantas").value = ultimaLicitacionData.numero_plantas || 1;

            document.getElementById("panel-confirmacion-licitacion").scrollIntoView({ behavior: 'smooth' });

        } catch (error) {
            alert(`Error: ${error.message}`);
        } finally {
            btn.disabled = false;
            btn.textContent = "Procesar con IA";
        }
    });

    // Guardar nuevo centro
    const formNuevoCentro = document.getElementById("form-nuevo-centro");
    formNuevoCentro.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        const nuevoCentro = {
            nombre: document.getElementById("centro-nombre").value,
            direccion: document.getElementById("centro-direccion").value,
            tipo: document.getElementById("centro-tipo").value,
            turnos: [
                { tipo: "mañana", hora_inicio: "07:00", hora_fin: "14:00" },
                { tipo: "tarde", hora_inicio: "15:00", hora_fin: "21:00" }
            ],
            zonas: [
                { nombre: "Aulas", superficie_m2: 150.0, tipo_suelo: "terrazo" },
                { nombre: "Pasillos", superficie_m2: 80.0, tipo_suelo: "terrazo" },
                { nombre: "Baños", superficie_m2: 50.0, tipo_suelo: "gres" }
            ]
        };

        try {
            const response = await fetch(`${API_BASE}/centros`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(nuevoCentro)
            });

            if (!response.ok) throw new Error("Error al guardar centro.");
            
            alert("Centro guardado correctamente. Ya puedes asignarle cuadrantes o procesar sus pedidos.");
            formNuevoCentro.reset();
            cargarCentros(); // Recargar selectores

        } catch (error) {
            alert(error.message);
        }
    });

    // Guardar ajustes (API Key)
    const formAjustes = document.getElementById("form-ajustes");
    formAjustes.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        const payload = {
            gemini_key: document.getElementById("ajuste-gemini-key").value,
            drive_active: true
        };

        try {
            const response = await fetch(`${API_BASE}/settings`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });

            if (!response.ok) throw new Error("Error al actualizar configuración.");
            
            alert("Ajustes guardados correctamente. Por favor, reinicia la aplicación para aplicarlos.");
            cargarAjustes();

        } catch (error) {
            alert(error.message);
        }
    });
}

// 5. MANIPULACIÓN DE TABLA DE CONFIRMACIÓN OCR
function agregarFilaATablaOCR(nombre = "", cantidad = 1.0, unidad = "litros", esAnomalia = false, notaAnomalia = "") {
    const tbody = document.getElementById("tbody-ocr-productos");
    const tr = document.createElement("tr");
    
    if (esAnomalia) {
        tr.classList.add("anomalia");
        tr.title = notaAnomalia;
    }

    tr.innerHTML = `
        <td><input type="text" value="${nombre}" class="prod-nombre" required></td>
        <td><input type="number" step="any" value="${cantidad}" class="prod-cantidad" required></td>
        <td><input type="text" value="${unidad}" class="prod-unidad" required></td>
        <td><button type="button" class="delete-row-btn" onclick="eliminarFilaOCR(this)">🗑️</button></td>
    `;
    tbody.appendChild(tr);
}

function agregarFilaOCR() {
    agregarFilaATablaOCR("", 1.0, "unidades");
}

function eliminarFilaOCR(btn) {
    btn.closest("tr").remove();
}

// 6. CONFIRMACIONES FINALES Y EXPORTACIÓN A EXCEL / PPTX
async function confirmarYGuardarPedido() {
    const filas = document.querySelectorAll("#tbody-ocr-productos tr");
    const productos = [];
    
    filas.forEach(row => {
        productos.push({
            nombre: row.querySelector(".prod-nombre").value,
            cantidad: parseFloat(row.querySelector(".prod-cantidad").value),
            unidad: row.querySelector(".prod-unidad").value
        });
    });

    const payload = {
        pedido_id: ultimoPedidoId,
        productos: productos
    };

    try {
        const response = await fetch(`${API_BASE}/inventario/confirmar`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        if (!response.ok) throw new Error("Error al confirmar el pedido.");
        const data = await response.json();

        // Mostrar link de descarga
        const banner = document.getElementById("resultado-descarga-excel");
        const link = document.getElementById("link-descargar-excel");
        
        banner.style.display = "block";
        link.href = `${API_BASE}/descargar?ruta=${encodeURIComponent(data.excel_path)}`;
        
        alert("✅ Pedido guardado. El Excel ha sido generado y sincronizado a Google Drive.");

    } catch (error) {
        alert(error.message);
    }
}

async function generarPPTXFinal() {
    // Actualizar datos del formulario si se cambiaron manualmente
    ultimaLicitacionData.nombre_centro = document.getElementById("licit-nombre-centro").value;
    ultimaLicitacionData.referencia = document.getElementById("licit-referencia").value;
    ultimaLicitacionData.superficie_total_m2 = parseFloat(document.getElementById("licit-m2").value);
    ultimaLicitacionData.numero_plantas = parseInt(document.getElementById("licit-plantas").value);

    const payload = {
        datos_centro: ultimaLicitacionData,
        fotos_adjuntas: fotosLicitacionGuardadas
    };

    try {
        const response = await fetch(`${API_BASE}/licitaciones/confirmar`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        if (!response.ok) throw new Error("Error al generar la propuesta PowerPoint.");
        const data = await response.json();

        const banner = document.getElementById("resultado-licitacion-pptx");
        const link = document.getElementById("link-descargar-pptx");

        banner.style.display = "block";
        link.href = `${API_BASE}/descargar?ruta=${encodeURIComponent(data.pptx_path)}`;

        alert("✅ Presentación PowerPoint generada correctamente y subida a Drive.");

    } catch (error) {
        alert(error.message);
    }
}

async function generarCuadranteExcel() {
    const centroId = document.getElementById("select-centro-cuadrante").value;
    const mes = document.getElementById("select-mes-cuadrante").value;
    const anio = document.getElementById("input-anio-cuadrante").value;

    if (!centroId) {
        alert("Por favor selecciona un centro.");
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/cuadrantes/generar?centro_id=${centroId}&mes=${mes}&anio=${anio}`);
        if (!response.ok) throw new Error("Error al compilar cuadrante.");
        const data = await response.json();

        const banner = document.getElementById("resultado-cuadrante-excel");
        const link = document.getElementById("link-descargar-cuadrante");

        banner.style.display = "block";
        link.href = `${API_BASE}/descargar?ruta=${encodeURIComponent(data.excel_path)}`;

        alert("✅ Cuadrante mensual creado con éxito y guardado en Drive.");

    } catch (error) {
        alert(error.message);
    }
}
