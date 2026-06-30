"""Generador de hojas de cálculo Excel (.xlsx) con estilo visual profesional utilizando openpyxl."""
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Estilos de diseño profesional corporativo
FONT_NAME = "Segoe UI"
COLOR_PRIMARY_DARK = "1B365D"  # Azul Marino Oscuro para cabeceras principales
COLOR_PRIMARY_LIGHT = "F0F4F8" # Azul muy claro para filas zebra
COLOR_SECONDARY = "4A90E2"     # Azul medio para subcabeceras
COLOR_ALERT_RED = "FFD2D2"     # Rojo suave para anomalías
COLOR_ALERT_GREEN = "D4EDDA"   # Verde suave para OK
COLOR_WHITE = "FFFFFF"

# Bordes finos
BORDER_THIN = Border(
    left=Side(style='thin', color='D0D0D0'),
    right=Side(style='thin', color='D0D0D0'),
    top=Side(style='thin', color='D0D0D0'),
    bottom=Side(style='thin', color='D0D0D0')
)

class ExcelGenerator:
    @staticmethod
    def autoajustar_columnas(ws):
        """Ajusta automáticamente el ancho de las columnas de una hoja de trabajo."""
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val = str(cell.value or '')
                # Si contiene salto de línea, usar la línea más larga
                val_lines = val.split('\n')
                for line in val_lines:
                    if len(line) > max_len:
                        max_len = len(line)
            # Agregar un margen de seguridad
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    @classmethod
    def generar_pedido_excel(cls, centro_nombre: str, mes: int, anio: int, productos: list, anomalias: list = None) -> str:
        """
        Genera un Excel profesional con el pedido de un centro específico.
        productos: lista de diccionarios [{'nombre': '...', 'cantidad': X, 'unidad': '...'}]
        anomalias: lista de nombres de productos que tienen consumo anómalo
        Retorna la ruta del archivo generado.
        """
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Pedido"
        ws.views.sheetView[0].showGridLines = True

        # Nombre del mes en español
        meses_es = ["", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", 
                     "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
        mes_nombre = meses_es[mes] if 1 <= mes <= 12 else str(mes)

        # 1. TÍTULO Y CABECERA DEL INFORME
        ws.merge_cells("A1:D1")
        ws["A1"] = f"PEDIDO MENSUAL DE MATERIALES Y QUÍMICOS"
        ws["A1"].font = Font(name=FONT_NAME, size=16, bold=True, color=COLOR_WHITE)
        ws["A1"].fill = PatternFill(start_color=COLOR_PRIMARY_DARK, end_color=COLOR_PRIMARY_DARK, fill_type="solid")
        ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 40

        # Info del Centro
        ws["A3"] = "Centro de Limpieza:"
        ws["A3"].font = Font(name=FONT_NAME, size=11, bold=True)
        ws["B3"] = centro_nombre
        ws["B3"].font = Font(name=FONT_NAME, size=11)

        ws["C3"] = "Período:"
        ws["C3"].font = Font(name=FONT_NAME, size=11, bold=True)
        ws["D3"] = f"{mes_nombre} {anio}"
        ws["D3"].font = Font(name=FONT_NAME, size=11)

        ws.row_dimensions[3].height = 20

        # 2. CABECERA DE TABLA
        headers = ["Producto", "Cantidad Solicitada", "Unidad", "Estado / Alerta"]
        for col_idx, text in enumerate(headers, 1):
            cell = ws.cell(row=5, column=col_idx)
            cell.value = text
            cell.font = Font(name=FONT_NAME, size=11, bold=True, color=COLOR_WHITE)
            cell.fill = PatternFill(start_color=COLOR_SECONDARY, end_color=COLOR_SECONDARY, fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = BORDER_THIN
        ws.row_dimensions[5].height = 25

        # 3. CONTENIDO DE LA TABLA
        anomalias_set = set(anomalias) if anomalias else set()
        
        start_row = 6
        for idx, prod in enumerate(productos):
            current_row = start_row + idx
            
            c_prod = ws.cell(row=current_row, column=1, value=prod['nombre'])
            c_cant = ws.cell(row=current_row, column=2, value=prod['cantidad'])
            c_unit = ws.cell(row=current_row, column=3, value=prod['unidad'])
            c_status = ws.cell(row=current_row, column=4)
            
            # Formatos básicos
            c_prod.font = Font(name=FONT_NAME, size=10)
            c_prod.alignment = Alignment(horizontal="left", vertical="center")
            
            c_cant.font = Font(name=FONT_NAME, size=10)
            c_cant.alignment = Alignment(horizontal="right", vertical="center")
            
            c_unit.font = Font(name=FONT_NAME, size=10)
            c_unit.alignment = Alignment(horizontal="center", vertical="center")
            
            c_status.font = Font(name=FONT_NAME, size=10)
            c_status.alignment = Alignment(horizontal="center", vertical="center")

            # Aplicar bordes
            for col in range(1, 5):
                ws.cell(row=current_row, column=col).border = BORDER_THIN

            # Zebra Striping (Filas alternas de color suave)
            row_fill_color = COLOR_PRIMARY_LIGHT if idx % 2 == 1 else COLOR_WHITE
            
            # Resaltar anomalías (ej: consumo excesivo)
            if prod['nombre'] in anomalias_set:
                c_status.value = "⚠️ Consumo Elevado"
                c_status.font = Font(name=FONT_NAME, size=10, bold=True, color="9C0006")
                fill_anomalia = PatternFill(start_color=COLOR_ALERT_RED, end_color=COLOR_ALERT_RED, fill_type="solid")
                
                # Pintar toda la fila de la anomalía en rojo suave
                for col in range(1, 5):
                    ws.cell(row=current_row, column=col).fill = fill_anomalia
            else:
                c_status.value = "Normal"
                c_status.font = Font(name=FONT_NAME, size=10, color="155724")
                fill_ok = PatternFill(start_color=row_fill_color, end_color=row_fill_color, fill_type="solid")
                for col in range(1, 5):
                    ws.cell(row=current_row, column=col).fill = fill_ok
                    
            ws.row_dimensions[current_row].height = 20

        # Autoajustar columnas
        cls.autoajustar_columnas(ws)

        # Ruta temporal de salida (dentro del workspace, en data/uploads temporalmente)
        from backend.config import UPLOADS_DIR
        filename = f"pedido_{centro_nombre.lower().replace(' ', '_')}_{mes}_{anio}.xlsx"
        filepath = os.path.join(UPLOADS_DIR, filename)
        wb.save(filepath)
        return filepath

    @classmethod
    def generar_cuadrante_excel(cls, centro_nombre: str, mes: int, anio: int, turnos_datos: dict) -> str:
        """
        Genera un Excel profesional con los cuadrantes de tareas de un centro.
        turnos_datos: diccionario estructurado:
        {
          'Mañana': [{'zona': 'Aulas', 'dias': ['Lun', 'Mar', 'Mié', 'Jue', 'Vie'], 'frecuencia': 'Diaria', 'exclusivo': True}],
          'Tarde': [...]
        }
        Crea una pestaña (Sheet) por cada turno.
        """
        wb = openpyxl.Workbook()
        # Eliminar pestaña por defecto
        wb.remove(wb.active)

        meses_es = ["", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", 
                     "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
        mes_nombre = meses_es[mes] if 1 <= mes <= 12 else str(mes)
        dias_semana_cabecera = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

        for turno_nombre, tareas_list in turnos_datos.items():
            if not tareas_list:
                continue
                
            ws = wb.create_sheet(title=f"Turno {turno_nombre}")
            ws.views.sheetView[0].showGridLines = True

            # 1. Cabecera principal del turno
            ws.merge_cells("A1:I1")
            ws["A1"] = f"CUADRANTE DE LIMPIEZA - TURNO {turno_nombre.upper()}"
            ws["A1"].font = Font(name=FONT_NAME, size=14, bold=True, color=COLOR_WHITE)
            ws["A1"].fill = PatternFill(start_color=COLOR_PRIMARY_DARK, end_color=COLOR_PRIMARY_DARK, fill_type="solid")
            ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[1].height = 35

            # Info
            ws["A3"] = "Centro:"
            ws["A3"].font = Font(name=FONT_NAME, size=11, bold=True)
            ws["B3"] = centro_nombre
            
            ws["D3"] = "Mes:"
            ws["D3"].font = Font(name=FONT_NAME, size=11, bold=True)
            ws["E3"] = f"{mes_nombre} {anio}"
            
            ws.row_dimensions[3].height = 20

            # 2. Cabecera de la tabla de tareas
            headers = ["Zona / Tarea"] + dias_semana_cabecera + ["Frecuencia"]
            for col_idx, text in enumerate(headers, 1):
                cell = ws.cell(row=5, column=col_idx)
                cell.value = text
                cell.font = Font(name=FONT_NAME, size=10, bold=True, color=COLOR_WHITE)
                cell.fill = PatternFill(start_color=COLOR_SECONDARY, end_color=COLOR_SECONDARY, fill_type="solid")
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = BORDER_THIN
            ws.row_dimensions[5].height = 25

            # 3. Listar tareas
            for idx, tarea in enumerate(tareas_list):
                current_row = 6 + idx
                
                # Celda de tarea descripción
                desc = f"{tarea['zona']} - {tarea['descripcion']}" if 'descripcion' in tarea else tarea['zona']
                c_desc = ws.cell(row=current_row, column=1, value=desc)
                c_desc.font = Font(name=FONT_NAME, size=9, bold=True if 'exclusivo' in tarea and tarea['exclusivo'] else False)
                c_desc.alignment = Alignment(horizontal="left", vertical="center")
                
                # Marcar los días de la semana correspondientes
                dias_asociados = [d.lower()[:3] for d in tarea.get('dias', [])] # ['lun', 'mar']
                
                dias_map = {
                    "lun": 2, "mar": 3, "mie": 4, "mié": 4, "jue": 5, "vie": 6, "sab": 7, "sáb": 7, "dom": 8
                }
                
                # Rellenar columnas de días de la semana
                for col in range(2, 9):
                    cell = ws.cell(row=current_row, column=col)
                    cell.border = BORDER_THIN
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    
                for dia_abrev, col_pos in dias_map.items():
                    if dia_abrev in dias_asociados:
                        cell = ws.cell(row=current_row, column=col_pos)
                        cell.value = "✓"
                        cell.font = Font(name=FONT_NAME, size=11, bold=True, color="155724")
                        cell.fill = PatternFill(start_color=COLOR_ALERT_GREEN, end_color=COLOR_ALERT_GREEN, fill_type="solid")

                # Frecuencia
                c_frec = ws.cell(row=current_row, column=9, value=tarea.get('frecuencia', 'Diaria'))
                c_frec.font = Font(name=FONT_NAME, size=9)
                c_frec.alignment = Alignment(horizontal="center", vertical="center")
                c_frec.border = BORDER_THIN

                # Pintar bordes de la fila
                for col in range(1, 10):
                    cell = ws.cell(row=current_row, column=col)
                    cell.border = BORDER_THIN
                    if not cell.fill.start_color.rgb:  # Si no tiene color de día marcado
                        row_color = COLOR_PRIMARY_LIGHT if idx % 2 == 1 else COLOR_WHITE
                        cell.fill = PatternFill(start_color=row_color, end_color=row_color, fill_type="solid")

                ws.row_dimensions[current_row].height = 22

            # Nota al pie de tareas exclusivas si existen
            exclusivas = [t for t in tareas_list if t.get('exclusivo')]
            if exclusivas:
                footer_row = 6 + len(tareas_list) + 2
                ws.merge_cells(start_row=footer_row, start_column=1, end_row=footer_row, end_column=9)
                footer_cell = ws.cell(row=footer_row, column=1)
                nombres_exclusivos = ", ".join([e['zona'] for e in exclusivas])
                footer_cell.value = f"🔒 TAREAS EXCLUSIVAS DE ESTE TURNO: {nombres_exclusivos}"
                footer_cell.font = Font(name=FONT_NAME, size=10, bold=True, color="856404")
                footer_cell.fill = PatternFill(start_color="FFF3CD", end_color="FFF3CD", fill_type="solid")
                footer_cell.alignment = Alignment(horizontal="left", vertical="center")
                footer_cell.border = BORDER_THIN
                ws.row_dimensions[footer_row].height = 25

            cls.autoajustar_columnas(ws)

        if not wb.sheetnames:
            # Pestaña de respaldo vacía
            wb.create_sheet(title="Sin turnos")

        from backend.config import UPLOADS_DIR
        filename = f"cuadrante_{centro_nombre.lower().replace(' ', '_')}_{mes}_{anio}.xlsx"
        filepath = os.path.join(UPLOADS_DIR, filename)
        wb.save(filepath)
        return filepath
