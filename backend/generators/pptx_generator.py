"""Generador automático de presentaciones PowerPoint (.pptx) para licitaciones públicas de limpieza."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

# Colores de marca profesionales para la presentación
COLOR_NAVY_DARK = RGBColor(27, 54, 93)     # Azul marino oscuro (#1B365D)
COLOR_NAVY_LIGHT = RGBColor(240, 244, 248) # Fondo azul muy claro
COLOR_ACCENT = RGBColor(74, 144, 226)       # Azul claro acento
COLOR_GRAY_TEXT = RGBColor(100, 100, 100)   # Gris para texto secundario
COLOR_DARK_TEXT = RGBColor(30, 30, 30)      # Negro/Gris oscuro para texto
COLOR_WHITE = RGBColor(255, 255, 255)

class PPTXGenerator:
    @staticmethod
    def _crear_rectangulo_fondo(slide, prs):
        """Dibuja un fondo con estilo profesional en la diapositiva."""
        left = top = Inches(0)
        width = prs.slide_width
        height = prs.slide_height
        rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
        rect.fill.solid()
        rect.fill.fore_color.rgb = COLOR_NAVY_LIGHT
        rect.line.fill.background() # Sin bordes

    @staticmethod
    def _agregar_cabecera(slide, prs, titulo_texto: str):
        """Agrega una barra superior con el título de la diapositiva."""
        # Barra azul marino superior
        left = top = Inches(0)
        width = prs.slide_width
        height = Inches(1.1)
        rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
        rect.fill.solid()
        rect.fill.fore_color.rgb = COLOR_NAVY_DARK
        rect.line.fill.background()

        # Texto del título
        txBox = slide.shapes.add_textbox(Inches(0.5), Inches(0.15), prs.slide_width - Inches(1.0), Inches(0.8))
        tf = txBox.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = titulo_texto.upper()
        p.font.name = "Segoe UI"
        p.font.size = Pt(28)
        p.font.bold = True
        p.font.color.rgb = COLOR_WHITE
        p.alignment = PP_ALIGN.LEFT

    @classmethod
    def generar_presentacion_licitacion(cls, datos_centro: dict, fotos: list = None) -> str:
        """
        Genera una presentación PPTX profesional sobre la propuesta técnica del centro.
        datos_centro: diccionario JSON con la información extraída del centro.
        fotos: lista de rutas locales a imágenes.
        """
        prs = Presentation()
        # Definir formato panorámico 16:9
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        
        blank_layout = prs.slide_layouts[6] # Diseño completamente vacío

        # -------------------------------------------------------------
        # DIAPOSITIVA 1: PORTADA
        # -------------------------------------------------------------
        slide_portada = prs.slides.add_slide(blank_layout)
        # Rectángulo de fondo de portada (azul marino oscuro completo)
        bg = slide_portada.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = COLOR_NAVY_DARK
        bg.line.fill.background()

        # Cuadro de texto principal
        tx_portada = slide_portada.shapes.add_textbox(Inches(1.0), Inches(2.2), prs.slide_width - Inches(2.0), Inches(3.0))
        tf = tx_portada.text_frame
        tf.word_wrap = True
        
        p1 = tf.paragraphs[0]
        p1.text = "PROYECTO TÉCNICO DE LIMPIEZA Y DESINFECCIÓN"
        p1.font.name = "Segoe UI"
        p1.font.size = Pt(20)
        p1.font.bold = True
        p1.font.color.rgb = COLOR_ACCENT
        
        p2 = tf.add_paragraph()
        p2.text = datos_centro.get("nombre_centro", "CENTRO DE LIMPIEZA").upper()
        p2.font.name = "Segoe UI"
        p2.font.size = Pt(44)
        p2.font.bold = True
        p2.font.color.rgb = COLOR_WHITE
        p2.space_before = Pt(10)
        
        p3 = tf.add_paragraph()
        ref = datos_centro.get("referencia", "Licitación Junta de Andalucía")
        p3.text = f"Referencia: {ref}"
        p3.font.name = "Segoe UI"
        p3.font.size = Pt(16)
        p3.font.color.rgb = COLOR_GRAY_TEXT
        p3.space_before = Pt(20)

        # Pie de portada
        tx_pie = slide_portada.shapes.add_textbox(Inches(1.0), Inches(6.0), prs.slide_width - Inches(2.0), Inches(1.0))
        tf_pie = tx_pie.text_frame
        p_pie = tf_pie.paragraphs[0]
        p_pie.text = f"Preparado por: Alberto García — Encargado de Operaciones"
        p_pie.font.name = "Segoe UI"
        p_pie.font.size = Pt(14)
        p_pie.font.color.rgb = COLOR_WHITE

        # -------------------------------------------------------------
        # DIAPOSITIVA 2: DATOS GENERALES DEL CENTRO
        # -------------------------------------------------------------
        slide_datos = prs.slides.add_slide(blank_layout)
        cls._crear_rectangulo_fondo(slide_datos, prs)
        cls._agregar_cabecera(slide_datos, prs, "Datos Generales de la Instalación")

        # Tarjeta de Datos Clave (Izquierda)
        card_width = Inches(5.5)
        card_height = Inches(4.8)
        left = Inches(0.8)
        top = Inches(1.8)
        
        card = slide_datos.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, card_width, card_height)
        card.fill.solid()
        card.fill.fore_color.rgb = COLOR_WHITE
        card.line.color.rgb = COLOR_ACCENT
        card.line.width = Pt(1.5)

        tx_card = slide_datos.shapes.add_textbox(left + Inches(0.3), top + Inches(0.3), card_width - Inches(0.6), card_height - Inches(0.6))
        tf_card = tx_card.text_frame
        tf_card.word_wrap = True

        campos = [
            ("Ubicación", f"{datos_centro.get('direccion', 'No especificada')}, {datos_centro.get('municipio', 'Andalucía')}"),
            ("Tipo de Centro", datos_centro.get("tipo_centro", "No especificado").capitalize()),
            ("Superficie Total", f"{datos_centro.get('superficie_total_m2', 0.0)} m²"),
            ("Número de Plantas", str(datos_centro.get("numero_plantas", 1))),
            ("Estado de Licitación", "Borrador de Propuesta Técnica")
        ]

        for i, (campo, valor) in enumerate(campos):
            p = tf_card.add_paragraph() if i > 0 else tf_card.paragraphs[0]
            p.text = f"{campo}: "
            p.font.name = "Segoe UI"
            p.font.size = Pt(15)
            p.font.bold = True
            p.font.color.rgb = COLOR_NAVY_DARK
            
            # Valor
            run = p.add_run()
            run.text = valor
            run.font.name = "Segoe UI"
            run.font.size = Pt(15)
            run.font.bold = False
            run.font.color.rgb = COLOR_DARK_TEXT
            p.space_after = Pt(20)

        # Caja de Texto de Observaciones (Derecha)
        tx_obs = slide_datos.shapes.add_textbox(Inches(6.8), Inches(1.8), Inches(5.7), Inches(4.8))
        tf_obs = tx_obs.text_frame
        tf_obs.word_wrap = True
        
        p_obs_title = tf_obs.paragraphs[0]
        p_obs_title.text = "OBSERVACIONES Y CONDICIONANTES:"
        p_obs_title.font.name = "Segoe UI"
        p_obs_title.font.size = Pt(16)
        p_obs_title.font.bold = True
        p_obs_title.font.color.rgb = COLOR_NAVY_DARK
        p_obs_title.space_after = Pt(15)

        p_obs_content = tf_obs.add_paragraph()
        p_obs_content.text = datos_centro.get("observaciones", "No se han registrado observaciones especiales durante la visita de inspección inicial al centro.")
        p_obs_content.font.name = "Segoe UI"
        p_obs_content.font.size = Pt(14)
        p_obs_content.font.color.rgb = COLOR_DARK_TEXT
        p_obs_content.line_spacing = 1.3

        # -------------------------------------------------------------
        # DIAPOSITIVA 3: ANÁLISIS DE SUPERFICIES Y SUELOS (TABLA)
        # -------------------------------------------------------------
        slide_tabla = prs.slides.add_slide(blank_layout)
        cls._crear_rectangulo_fondo(slide_tabla, prs)
        cls._agregar_cabecera(slide_tabla, prs, "Análisis de Zonas y Tipología de Suelos")

        # Zonas
        zonas = datos_centro.get("zonas", [])
        if zonas:
            rows = len(zonas) + 1
            cols = 4
            left = Inches(0.8)
            top = Inches(1.8)
            width = Inches(11.7)
            height = Inches(0.5 * rows)
            
            table_shape = slide_tabla.shapes.add_table(rows, cols, left, top, width, height)
            table = table_shape.table
            
            # Anchos de columnas
            table.columns[0].width = Inches(3.0) # Nombre Zona
            table.columns[1].width = Inches(2.2) # Superficie
            table.columns[2].width = Inches(3.0) # Tipo Suelo
            table.columns[3].width = Inches(3.5) # Frecuencia

            # Cabeceras
            headers = ["Zona / Dependencia", "Superficie Estimada", "Tipo de Pavimento", "Frecuencia Propuesta"]
            for col_idx, text in enumerate(headers):
                cell = table.cell(0, col_idx)
                cell.fill.solid()
                cell.fill.fore_color.rgb = COLOR_NAVY_DARK
                cell.text = text
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER
                p.font.name = "Segoe UI"
                p.font.size = Pt(14)
                p.font.bold = True
                p.font.color.rgb = COLOR_WHITE

            # Filas de datos
            for row_idx, zona in enumerate(zonas, 1):
                # Zona
                cell = table.cell(row_idx, 0)
                cell.text = zona.get("nombre", "Zona")
                
                # Superficie
                cell_sup = table.cell(row_idx, 1)
                sup = zona.get("superficie_m2", 0.0)
                cell_sup.text = f"{sup} m²" if sup > 0 else "N/D"
                
                # Suelo
                cell_suelo = table.cell(row_idx, 2)
                cell_suelo.text = zona.get("tipo_suelo", "Terrazo").capitalize()
                
                # Frecuencia
                cell_frec = table.cell(row_idx, 3)
                cell_frec.text = zona.get("frecuencia_limpieza", "Diaria").capitalize()

                # Formatear filas de datos
                for c_idx in range(cols):
                    c = table.cell(row_idx, c_idx)
                    p = c.text_frame.paragraphs[0]
                    p.alignment = PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT
                    p.font.name = "Segoe UI"
                    p.font.size = Pt(12)
                    p.font.color.rgb = COLOR_DARK_TEXT
                    
                    # Zebra striping
                    c.fill.solid()
                    if row_idx % 2 == 1:
                        c.fill.fore_color.rgb = COLOR_NAVY_LIGHT
                    else:
                        c.fill.fore_color.rgb = COLOR_WHITE
        else:
            # Mensaje si no hay zonas
            tx = slide_tabla.shapes.add_textbox(Inches(1.0), Inches(3.0), Inches(11.33), Inches(2.0))
            tx.text_frame.text = "No se especificaron zonas estructuradas del centro en las notas."

        # -------------------------------------------------------------
        # DIAPOSITIVA 4: INFORME FOTOGRÁFICO
        # -------------------------------------------------------------
        # Si se envían fotos, creamos diapositivas adicionales de fotos organizadas
        if fotos and len(fotos) > 0:
            # Dividir en diapositivas con máximo 2 fotos por diapositiva para no saturar
            fotos_por_slide = 2
            chunks = [fotos[i:i + fotos_por_slide] for i in range(0, len(fotos), fotos_por_slide)]
            
            for index_chunk, chunk in enumerate(chunks, 1):
                slide_foto = prs.slides.add_slide(blank_layout)
                cls._crear_rectangulo_fondo(slide_foto, prs)
                cls._agregar_cabecera(slide_foto, prs, f"Informe Fotográfico de Inspección (Parte {index_chunk})")
                
                num_fotos = len(chunk)
                if num_fotos == 1:
                    # 1 foto grande centrada
                    try:
                        foto_path = chunk[0]
                        slide_foto.shapes.add_picture(foto_path, Inches(3.0), Inches(1.8), Inches(7.33), Inches(4.5))
                        # Pie de foto
                        tx = slide_foto.shapes.add_textbox(Inches(3.0), Inches(6.4), Inches(7.33), Inches(0.8))
                        tx.text_frame.text = "Vista general de las instalaciones tomada en la inspección."
                        p = tx.text_frame.paragraphs[0]
                        p.alignment = PP_ALIGN.CENTER
                        p.font.name = "Segoe UI"
                        p.font.size = Pt(12)
                        p.font.italic = True
                    except Exception as img_err:
                        logger.error(f"Error al insertar imagen {foto_path}: {img_err}")
                else:
                    # 2 fotos side-by-side
                    # Foto 1 (Izquierda)
                    try:
                        foto_path_1 = chunk[0]
                        slide_foto.shapes.add_picture(foto_path_1, Inches(0.8), Inches(1.8), Inches(5.5), Inches(4.2))
                    except Exception as img_err:
                        logger.error(f"Error al insertar foto 1 {foto_path_1}: {img_err}")
                        
                    # Foto 2 (Derecha)
                    try:
                        foto_path_2 = chunk[1]
                        slide_foto.shapes.add_picture(foto_path_2, Inches(7.0), Inches(1.8), Inches(5.5), Inches(4.2))
                    except Exception as img_err:
                        logger.error(f"Error al insertar foto 2 {foto_path_2}: {img_err}")

                    # Pies de foto
                    tx1 = slide_foto.shapes.add_textbox(Inches(0.8), Inches(6.1), Inches(5.5), Inches(0.8))
                    tx1.text_frame.text = "Instalaciones - Vista Zona A"
                    p1 = tx1.text_frame.paragraphs[0]
                    p1.alignment = PP_ALIGN.CENTER
                    p1.font.name = "Segoe UI"
                    p1.font.size = Pt(11)
                    p1.font.italic = True
                    p1.font.color.rgb = COLOR_GRAY_TEXT

                    tx2 = slide_foto.shapes.add_textbox(Inches(7.0), Inches(6.1), Inches(5.5), Inches(0.8))
                    tx2.text_frame.text = "Instalaciones - Vista Zona B"
                    p2 = tx2.text_frame.paragraphs[0]
                    p2.alignment = PP_ALIGN.CENTER
                    p2.font.name = "Segoe UI"
                    p2.font.size = Pt(11)
                    p2.font.italic = True
                    p2.font.color.rgb = COLOR_GRAY_TEXT

        # -------------------------------------------------------------
        # DIAPOSITIVA FINAL: MAQUINARIA Y PRODUCTOS PROPUESTOS
        # -------------------------------------------------------------
        slide_final = prs.slides.add_slide(blank_layout)
        cls._crear_rectangulo_fondo(slide_final, prs)
        cls._agregar_cabecera(slide_final, prs, "Plan y Medios Técnicos de Ejecución")

        # Dos tarjetas
        # Tarjeta Izquierda (Productos Químicos)
        card_w = Inches(5.5)
        card_h = Inches(4.8)
        
        c_izq = slide_final.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.8), card_w, card_h)
        c_izq.fill.solid()
        c_izq.fill.fore_color.rgb = COLOR_WHITE
        c_izq.line.color.rgb = COLOR_ACCENT
        
        tx_izq = slide_final.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(5.1), Inches(4.4))
        tf_izq = tx_izq.text_frame
        tf_izq.word_wrap = True
        
        p = tf_izq.paragraphs[0]
        p.text = "PRODUCTOS Y DESINFECTANTES AUTORIZADOS:"
        p.font.name = "Segoe UI"
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = COLOR_NAVY_DARK
        p.space_after = Pt(15)

        items_quimicos = [
            "Detergentes neutros concentrados con etiqueta Ecolabel.",
            "Desinfectantes virucidas homologados por el Ministerio de Sanidad.",
            "Limpiadores específicos para pavimentos de terrazo/gres.",
            "Desincrustantes ácidos suaves para zonas húmedas (baños/cocinas).",
            "Tratamientos protectores abrillantadores antideslizantes."
        ]
        for item in items_quimicos:
            p_item = tf_izq.add_paragraph()
            p_item.text = f"• {item}"
            p_item.font.name = "Segoe UI"
            p_item.font.size = Pt(11.5)
            p_item.font.color.rgb = COLOR_DARK_TEXT
            p_item.space_after = Pt(8)

        # Tarjeta Derecha (Maquinaria y Equipos)
        c_der = slide_final.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.0), Inches(1.8), card_w, card_h)
        c_der.fill.solid()
        c_der.fill.fore_color.rgb = COLOR_WHITE
        c_der.line.color.rgb = COLOR_ACCENT
        
        tx_der = slide_final.shapes.add_textbox(Inches(7.2), Inches(2.0), Inches(5.1), Inches(4.4))
        tf_der = tx_der.text_frame
        tf_der.word_wrap = True

        p_der = tf_der.paragraphs[0]
        p_der.text = "MAQUINARIA Y EQUIPAMIENTO DE LIMPIEZA:"
        p_der.font.name = "Segoe UI"
        p_der.font.size = Pt(14)
        p_der.font.bold = True
        p_der.font.color.rgb = COLOR_NAVY_DARK
        p_der.space_after = Pt(15)

        items_maquinaria = [
            "Fregadoras automáticas con conductor acompañante (según m²).",
            "Rotativas abrillantadoras monodisco para tratamiento de suelos.",
            "Aspiradores industriales de polvo y agua con filtros HEPA.",
            "Carros de limpieza ergonómicos de doble cubo (sistema de código de color).",
            "Mopas de microfibra de alta captación electrostática."
        ]
        for item in items_maquinaria:
            p_item = tf_der.add_paragraph()
            p_item.text = f"• {item}"
            p_item.font.name = "Segoe UI"
            p_item.font.size = Pt(11.5)
            p_item.font.color.rgb = COLOR_DARK_TEXT
            p_item.space_after = Pt(8)

        # Guardar presentación
        from backend.config import UPLOADS_DIR
        import re
        nombre_clean = re.sub(r'[^a-zA-Z0-9]', '_', datos_centro.get("nombre_centro", "centro").lower())
        filename = f"licitacion_{nombre_clean}.pptx"
        filepath = os.path.join(UPLOADS_DIR, filename)
        prs.save(filepath)
        return filepath
