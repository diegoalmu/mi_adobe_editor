"""
Mi-Adobe-PDF - Editor de PDF de escritorio (Python + PySide6 + PyMuPDF)
=======================================================================

Estado actual del programa:
    - Visor con scroll continuo (todas las paginas apiladas, como Adobe
      Reader) e indicador fijo "Pagina X de Y" que se actualiza solo.
    - Herramientas de anotacion: resaltar, subrayar, tachar, texto libre,
      rectangulo, linea, circulo y firma por imagen.
    - Edicion de contenido existente: texto, imagenes y formas de color
      (al elegir la herramienta "Editar contenido" se ven los recuadros).
    - Gestion de paginas: rotar, eliminar, insertar en blanco y reordenar
      con cuadricula de miniaturas (estilo panel de Adobe Acrobat).
    - Archivo: unir PDFs, dividir por paginas, exportar a PNG, comprimir,
      convertir a Word (.docx) y OCR para hacer el PDF buscable.
    - Formularios: panel lateral "Campos del formulario" para llenar los
      campos que ya trae el PDF (texto, casillas, opciones y listas),
      con deshacer y con seleccion al dar clic sobre un campo.
    - Seguridad: agregar y quitar contrasena.

Como funciona el visor:
    - Todas las paginas se muestran apiladas, una debajo de otra, y te
      desplazas con la rueda del mouse / la barra de scroll.
    - Las herramientas de anotacion saben sobre CUAL pagina especifica
      estas dibujando, sin importar cual sea la "pagina actual" del
      indicador de la barra de herramientas.
"""

import sys
import os
import bisect
import tempfile
import fitz  # PyMuPDF

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QScrollArea, QToolBar, QFileDialog,
    QMessageBox, QComboBox, QInputDialog, QLineEdit, QRubberBand, QStatusBar,
    QWidget, QVBoxLayout, QDialog, QListWidget, QListWidgetItem, QPushButton,
    QHBoxLayout, QAbstractItemView, QDoubleSpinBox, QCheckBox, QToolTip,
    QColorDialog, QFormLayout,
)
from PySide6.QtGui import (
    QPixmap, QImage, QAction, QIcon, QColor, QPainter, QPen,
    QFont, QTextCharFormat, QTextCursor, QKeySequence, QShortcut,
)
from PySide6.QtCore import (
    Qt, QRect, QSize, QPoint, Signal, QTranslator, QLibraryInfo, QLocale,
)

from dialogo_firma_certificado import DialogoFirmaCertificado
from dialogo_nuevo_campo import DialogoNuevoCampo
from editor_texto import (
    BarraFormato, EditorTextoInline, calcular_altura_editor,
    documento_a_fragmentos, tamano_pdf_a_editor,
)
from formato_html import (
    CARPETA_FUENTES_WINDOWS, cabe_texto_con_formato, css_tipografias,
    fragmentos_a_html, insertar_texto_con_formato, tipografias_disponibles,
)
from formularios import (
    crear_campo, escribir_valor, es_solo_xfa, listar_campos,
    rect_para_campo, sugerir_nombre, validar_nombre_nuevo,
)
from historial import HistorialCambios
import convertir_a_pdf
import firma_certificado
import notas
import objetos
import redaccion
import sellos
import tablas_excel
import texto_movible
from panel_formularios import PanelFormularios


# =========================================================================
# DIALOGO PARA REORDENAR PAGINAS (arrastrar y soltar)
# =========================================================================

class DialogoReordenarPaginas(QDialog):
    """
    Ventana emergente con una CUADRICULA de miniaturas, una por pagina
    (igual que el panel de paginas de Adobe Acrobat). El usuario arrastra
    las miniaturas para cambiar el orden. Al aceptar, se devuelve la
    nueva lista de indices de pagina (en el orden nuevo).
    """

    def __init__(self, documento, zoom_miniatura=0.25, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Reordenar paginas (arrastra para mover)")
        self.resize(950, 700)

        layout_principal = QVBoxLayout(self)

        ayuda = QLabel(
            "Intenta arrastrar las miniaturas para moverlas. Si tu sistema no lo permite "
            "bien (a veces pasa en Linux), selecciona una miniatura con un clic y usa los "
            "botones de abajo para moverla."
        )
        ayuda.setWordWrap(True)
        layout_principal.addWidget(ayuda)

        self.lista = QListWidget()
        # --- Esto es lo que convierte la lista en una CUADRICULA tipo Acrobat ---
        self.lista.setViewMode(QListWidget.IconMode)   # miniaturas en vez de filas de texto
        self.lista.setFlow(QListWidget.LeftToRight)     # se acomodan de izquierda a derecha
        self.lista.setWrapping(True)                    # y saltan de renglon automaticamente
        self.lista.setResizeMode(QListWidget.Adjust)     # se reacomoda si cambias el tamano de la ventana
        self.lista.setMovement(QListWidget.Static)       # evita mover "libre" (eso no reordena); asi el arrastre SI reordena la lista
        self.lista.setDragDropMode(QAbstractItemView.InternalMove)
        self.lista.setDragEnabled(True)
        self.lista.setAcceptDrops(True)
        self.lista.setDropIndicatorShown(True)
        self.lista.setDefaultDropAction(Qt.MoveAction)
        self.lista.setSelectionMode(QAbstractItemView.SingleSelection)
        self.lista.setSpacing(12)
        self.lista.setIconSize(QSize(130, 170))
        self.lista.setUniformItemSizes(True)
        layout_principal.addWidget(self.lista)

        matriz = fitz.Matrix(zoom_miniatura, zoom_miniatura)
        for numero, pagina in enumerate(documento):
            pix = pagina.get_pixmap(matrix=matriz)
            imagen_qt = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
            miniatura = QPixmap.fromImage(imagen_qt)

            item = QListWidgetItem(QIcon(miniatura), str(numero + 1))
            item.setTextAlignment(Qt.AlignHCenter)
            item.setData(Qt.UserRole, numero)  # guardamos el indice ORIGINAL de esta pagina
            item.setFlags(item.flags() | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled | Qt.ItemIsSelectable | Qt.ItemIsEnabled)
            self.lista.addItem(item)

        fila_botones = QHBoxLayout()
        boton_mover_izq = QPushButton("<-- Mover")
        boton_mover_der = QPushButton("Mover -->")
        boton_mover_izq.clicked.connect(self.mover_izquierda)
        boton_mover_der.clicked.connect(self.mover_derecha)
        fila_botones.addWidget(QLabel("Selecciona una miniatura (clic sobre ella) y muevela:"))
        fila_botones.addWidget(boton_mover_izq)
        fila_botones.addWidget(boton_mover_der)
        layout_principal.addLayout(fila_botones)

        fila_botones_finales = QHBoxLayout()
        boton_aceptar = QPushButton("Aplicar nuevo orden")
        boton_cancelar = QPushButton("Cancelar")
        boton_aceptar.clicked.connect(self.accept)
        boton_cancelar.clicked.connect(self.reject)
        fila_botones_finales.addWidget(boton_cancelar)
        fila_botones_finales.addWidget(boton_aceptar)
        layout_principal.addLayout(fila_botones_finales)

    def mover_izquierda(self):
        """Mueve la miniatura seleccionada una posicion antes en el orden."""
        fila = self.lista.currentRow()
        if fila > 0:
            item = self.lista.takeItem(fila)
            self.lista.insertItem(fila - 1, item)
            self.lista.setCurrentRow(fila - 1)

    def mover_derecha(self):
        """Mueve la miniatura seleccionada una posicion despues en el orden."""
        fila = self.lista.currentRow()
        if 0 <= fila < self.lista.count() - 1:
            item = self.lista.takeItem(fila)
            self.lista.insertItem(fila + 1, item)
            self.lista.setCurrentRow(fila + 1)

    def obtener_nuevo_orden(self):
        """Devuelve la lista de indices originales, en el orden final que quedo tras arrastrar."""
        return [self.lista.item(i).data(Qt.UserRole) for i in range(self.lista.count())]


# =========================================================================
# DIALOGO PARA POSICIONAR/REDIMENSIONAR UNA IMAGEN
# =========================================================================

class DialogoPosicionarImagen(QDialog):
    """
    Deja elegir DONDE va la imagen (posicion X/Y) y que TAMANO tiene
    (ancho/alto, en puntos del PDF), en vez de forzarla siempre dentro
    del cuadro exacto de la imagen que se esta reemplazando.
    """

    def __init__(self, x, y, ancho, alto, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Posicion y tamano de la imagen")
        self.resize(320, 260)

        layout_principal = QVBoxLayout(self)
        formulario = QFormLayout()

        self.spin_x = QDoubleSpinBox()
        self.spin_x.setRange(0, 5000)
        self.spin_x.setValue(x)
        formulario.addRow("Posicion X:", self.spin_x)

        self.spin_y = QDoubleSpinBox()
        self.spin_y.setRange(0, 5000)
        self.spin_y.setValue(y)
        formulario.addRow("Posicion Y:", self.spin_y)

        self.spin_ancho = QDoubleSpinBox()
        self.spin_ancho.setRange(1, 5000)
        self.spin_ancho.setValue(ancho)
        formulario.addRow("Ancho:", self.spin_ancho)

        self.spin_alto = QDoubleSpinBox()
        self.spin_alto.setRange(1, 5000)
        self.spin_alto.setValue(alto)
        formulario.addRow("Alto:", self.spin_alto)

        self.check_proporcion = QCheckBox("Mantener proporcion original de la imagen")
        self.check_proporcion.setChecked(True)
        formulario.addRow(self.check_proporcion)

        layout_principal.addLayout(formulario)

        self.usar_clic = False
        boton_usar_clic = QPushButton("📍 Usar clic en la pagina (mas facil)")
        boton_usar_clic.clicked.connect(self.al_elegir_con_clic)
        layout_principal.addWidget(boton_usar_clic)

        ayuda = QLabel(
            "Tip: 'Posicion X/Y' es la esquina superior izquierda, medida "
            "desde la esquina superior izquierda de la pagina. Si no quieres "
            "calcular numeros, usa el boton de arriba y luego da clic en la "
            "pagina donde quieras la imagen."
        )
        ayuda.setWordWrap(True)
        ayuda.setStyleSheet("color: #666; font-style: italic;")
        layout_principal.addWidget(ayuda)

        fila_botones = QHBoxLayout()
        boton_cancelar = QPushButton("Cancelar")
        boton_aceptar = QPushButton("Colocar imagen")
        boton_cancelar.clicked.connect(self.reject)
        boton_aceptar.clicked.connect(self.accept)
        fila_botones.addWidget(boton_cancelar)
        fila_botones.addWidget(boton_aceptar)
        layout_principal.addLayout(fila_botones)

    def al_elegir_con_clic(self):
        self.usar_clic = True
        self.accept()

    def obtener_valores(self):
        return {
            "x": self.spin_x.value(),
            "y": self.spin_y.value(),
            "ancho": self.spin_ancho.value(),
            "alto": self.spin_alto.value(),
            "mantener_proporcion": self.check_proporcion.isChecked(),
            "usar_clic": self.usar_clic,
        }


ESPACIO_ENTRE_PAGINAS = 15  # pixeles de separacion visual entre una pagina y la siguiente

# Arrastre de hasta 3 pixeles que aun cuenta como un simple CLIC
# (DISENO_SELECCIONAR_OBJETOS.md, Tarea 3: clic selecciona; Tarea 4:
# un arrastre menor a 3 pixeles cuenta como clic y no mueve nada)
UMBRAL_CLIC_PIXELES = 3


# =========================================================================
# ETIQUETA_PDF: una instancia por cada pagina dibujada en pantalla.
# =========================================================================

class EtiquetaPDF(QLabel):
    """
    Muestra UNA pagina del PDF y detecta clics/arrastres de mouse sobre ELLA
    para colocar anotaciones. Cada instancia "sabe" su propio numero de
    pagina (self.numero_pagina), asi que no importa que haya muchas
    paginas en pantalla a la vez: siempre se anota la correcta.

    Tambien puede guardar una copia "limpia" de su imagen (sin cuadros
    dibujados encima) para poder mostrar/quitar los recuadros de texto
    detectados sin tener que volver a leer el PDF cada vez.
    """

    # Envia: (numero_de_pagina, rectangulo_en_pixeles_de_esa_pagina)
    seleccion_lista = Signal(int, QRect)
    # Igual que seleccion_lista pero con Ctrl pulsado: en la herramienta
    # "Editar contenido" alterna/selecciona con recuadro; las demas
    # herramientas la reciben reenviada a al_seleccionar_rectangulo.
    seleccion_con_ctrl = Signal(int, QRect)
    # Doble clic sobre la pagina (DISENO_SELECCIONAR_OBJETOS.md, Tarea 3)
    doble_clic = Signal(int, QRect)

    def __init__(self, numero_pagina: int, editor: "EditorPDF | None" = None):
        super().__init__()
        self.numero_pagina = numero_pagina
        # La ventana que atiende el arrastre de objetos (Tarea 4): con
        # ella la etiqueta pregunta en que zona esta el raton y le pasa
        # los movimientos. None solo si la etiqueta se crea sin ventana
        # (en el programa siempre se crea con una).
        self.editor = editor
        self.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.punto_inicio = None
        self.ctrl_pulsado = False  # si el arrastre/clic empezo con Ctrl
        self.arrastando = False    # si el raton esta moviendo la seleccion (Tarea 4)
        self.rubber_band = QRubberBand(QRubberBand.Rectangle, self)
        self.pixmap_limpio = None  # se llena cada vez que se dibuja la pagina normalmente
        # Movimientos del raton SIN boton: hace falta para cambiar el
        # cursor al pasar sobre las asas y sobre la seleccion (Tarea 4).
        self.setMouseTracking(True)

    def mousePressEvent(self, evento):
        self.punto_inicio = evento.position().toPoint()
        self.ctrl_pulsado = bool(
            evento.modifiers() & Qt.KeyboardModifier.ControlModifier
        )
        # Tarea 4: si el clic cayo sobre un asa o DENTRO de un objeto
        # seleccionado, empieza el arrastre de objetos y NO se dibuja el
        # recuadro de seleccion. Con Ctrl nunca: Ctrl + clic y
        # Ctrl + arrastrar siguen significando lo de la Tarea 3.
        if not self.ctrl_pulsado and self.editor is not None:
            if self.editor.iniciar_arrastre(self.numero_pagina, self.punto_inicio):
                self.arrastando = True
                return
        self.rubber_band.setGeometry(QRect(self.punto_inicio, QSize()))
        self.rubber_band.show()

    def mouseMoveEvent(self, evento):
        punto = evento.position().toPoint()
        if self.punto_inicio is None:
            # Sin boton presionado: solo cambia el cursor (Tarea 4) y
            # muestra el texto de la nota que este debajo (DISENO_NOTAS.md)
            self._actualizar_cursor(punto)
            self._actualizar_globo_de_nota(evento, punto)
            return
        if self.arrastando:
            # Tarea 4: mientras se arrastra solo se dibuja el contorno
            # nuevo (la pagina se redibuja recien al soltar)
            if self.editor is not None:
                self.editor.actualizar_arrastre(self.numero_pagina, punto)
            return
        rect = QRect(self.punto_inicio, punto).normalized()
        self.rubber_band.setGeometry(rect)

    def mouseReleaseEvent(self, evento):
        if self.punto_inicio is None:
            return
        punto = evento.position().toPoint()
        rect = QRect(self.punto_inicio, punto).normalized()
        self.rubber_band.hide()
        inicio = self.punto_inicio
        arrastando = self.arrastando
        ctrl_pulsado = self.ctrl_pulsado
        self.punto_inicio = None
        self.ctrl_pulsado = False
        self.arrastando = False

        if arrastando and self.editor is not None:
            dx = punto.x() - inicio.x()
            dy = punto.y() - inicio.y()
            if (
                abs(dx) < UMBRAL_CLIC_PIXELES
                and abs(dy) < UMBRAL_CLIC_PIXELES
            ):
                # Tarea 4: un arrastre menor a 3 pixeles cuenta como CLIC
                # y no mueve nada; el clic de abajo hace lo de siempre.
                self.editor.cancelar_arrastre()
            else:
                self.editor.terminar_arrastre(self.numero_pagina, punto)
                return

        # Ya no exigimos un tamano minimo: un simple CLIC (sin arrastrar)
        # tambien cuenta, para poder dar clic directo sobre un recuadro
        # de texto ya detectado, sin tener que arrastrar nada.
        if ctrl_pulsado:
            self.seleccion_con_ctrl.emit(self.numero_pagina, rect)
        else:
            self.seleccion_lista.emit(self.numero_pagina, rect)

    def mouseDoubleClickEvent(self, evento):
        # El doble clic llega entre la segunda pulsacion y su liberacion:
        # se limpia el arrastre en curso para que el release posterior no
        # emita nada mas, y se avia la ventana con el punto del clic.
        self.rubber_band.hide()
        self.punto_inicio = None
        self.ctrl_pulsado = False
        if self.arrastando:
            self.arrastando = False
            if self.editor is not None:
                self.editor.cancelar_arrastre()
        punto = evento.position().toPoint()
        self.doble_clic.emit(self.numero_pagina, QRect(punto, QSize()))

    def _actualizar_globo_de_nota(self, evento, punto):
        """Muestra en un globo el texto de la nota bajo el raton, o lo quita."""
        if self.editor is None:
            return
        texto = self.editor.texto_de_nota_en(self.numero_pagina, punto)
        if texto:
            QToolTip.showText(evento.globalPosition().toPoint(), texto, self)
        elif QToolTip.isVisible():
            QToolTip.hideText()

    def _actualizar_cursor(self, punto):
        """Tarea 4: cursor de mover o de redimensionar al pasar por encima.

        Pregunta en que zona esta el punto (asa, dentro de la seleccion
        o en otro lado) y pone la flecha que corresponde; si no hay
        zona, vuelve a la flecha normal.
        """
        if self.editor is None:
            return
        zona = self.editor.zona_de_arrastre(self.numero_pagina, punto)
        if zona is None:
            if self.cursor().shape() != Qt.CursorShape.ArrowCursor:
                self.unsetCursor()
            return
        modo, asa = zona
        if modo == "mover" or asa is None:
            self.setCursor(Qt.CursorShape.SizeAllCursor)
            return
        # Flechas de redimensionar: diagonales en las esquinas,
        # horizontales en los lados izquierdo/derecho y verticales
        # en los lados norte/sur.
        cursores = {
            "ni": Qt.CursorShape.SizeFDiagCursor,
            "n": Qt.CursorShape.SizeVerCursor,
            "nd": Qt.CursorShape.SizeBDiagCursor,
            "d": Qt.CursorShape.SizeHorCursor,
            "sd": Qt.CursorShape.SizeBDiagCursor,
            "s": Qt.CursorShape.SizeVerCursor,
            "si": Qt.CursorShape.SizeFDiagCursor,
            "i": Qt.CursorShape.SizeHorCursor,
        }
        self.setCursor(cursores.get(asa, Qt.CursorShape.ArrowCursor))


# =========================================================================
# VENTANA PRINCIPAL
# =========================================================================

# Tamano con el que abre la ventana principal, si cabe en la pantalla.
TAMANO_NORMAL = QSize(1100, 850)
# Pixeles que se dejan libres para la barra de titulo y los bordes, que
# Windows pone por fuera del tamano que pide el programa.
MARGEN_VENTANA = 60


def tamano_inicial(espacio_libre):
    """El tamano normal, o uno menor si no cabe en `espacio_libre` (QSize).

    `espacio_libre` es la pantalla sin la barra de tareas. Sin este
    limite, en pantallas bajas la barra de titulo (con minimizar,
    maximizar y cerrar) queda fuera de la pantalla.
    """
    return TAMANO_NORMAL.boundedTo(
        espacio_libre - QSize(MARGEN_VENTANA, MARGEN_VENTANA)
    )


class EditorPDF(QMainWindow):

    HERRAMIENTAS = [
        "Ninguna (solo ver)",
        "Resaltar",
        "Subrayar",
        "Tachar",
        "Marcar para redactar",
        "Texto libre",
        "Nota (comentario)",
        "Sello de texto",
        "Sello de imagen",
        "Rectangulo",
        "Linea",
        "Circulo",
        "Firma (imagen)",
        "Firmar con certificado",
        "Crear campo de texto",
        "Crear casilla",
        "Crear campo de firma",
        "Editar contenido (texto e imagenes)",
    ]

    # Nombre de la herramienta en el desplegable -> tipo de campo que
    # crea (DISENO_CREAR_CAMPOS.md, Tarea 3). Estas tres herramientas
    # NO son anotaciones: al_seleccionar_rectangulo las manda con
    # crear_campo_desde_seleccion y se sale antes del bloque de
    # anotaciones, por eso no estan en `descripcion_cambio`.
    HERRAMIENTAS_CREAR_CAMPO = {
        "Crear campo de texto": "texto",
        "Crear casilla": "casilla",
        "Crear campo de firma": "firma",
    }

    def __init__(self):
        super().__init__()

        self.documento = None
        self.ruta_actual = None
        self.ruta_firma = None          # ruta a la imagen de firma cargada por el usuario
        self.accion_pendiente_por_clic = None  # si no es None, el PROXIMO clic en la pagina ejecuta esto
        self.zoom = 1.5
        self.pagina_actual = 0          # pagina que se considera "visible" ahora mismo
        self.etiquetas_paginas = []      # lista de EtiquetaPDF, una por pagina
        self.offsets_top = []            # posicion vertical (en pixeles) donde empieza cada pagina

        # Historial de Deshacer/Rehacer (DISENO_DESHACER.md): copias del
        # documento en memoria, vaciadas al abrir o cerrar un PDF.
        self.historial = HistorialCambios()
        # Regla 5: si el documento tiene contrasena (de usuario o solo
        # de permisos), Deshacer y Rehacer quedan deshabilitados.
        self.documento_protegido = False

        # Edicion de texto en linea sobre un parrafo (herramienta "Editar
        # contenido"): si editor_texto_inline no es None, hay una edicion
        # activa y los demas controles no deben tocar la pagina.
        self.editor_texto_inline = None  # EditorTextoInline encima del parrafo
        self.barra_formato = None        # BarraFormato debajo de la barra principal
        self.parrafo_editando = None     # {"pagina": int, "bbox": fitz.Rect} del parrafo activo

        # Seleccion de objetos con la herramienta "Editar contenido"
        # (DISENO_SELECCIONAR_OBJETOS.md, Tarea 3): None, o
        # {"pagina": int, "objetos": [diccionarios de objetos.py]} con
        # objetos de UNA sola pagina (al seleccionar en otra se vacia).
        self.seleccion = None

        # Arrastre del raton sobre la seleccion (Tarea 4): None, o
        # {"pagina", "modo" ("mover" | "redimensionar"), "asa",
        # "inicio" (QPoint en pixeles), "base" (QPixmap sin la
        # seleccion, para pintar solo el contorno nuevo)}.
        self.arrastre = None

        self.setWindowTitle("Mi Adobe PDF")
        pantalla = QApplication.primaryScreen()
        if pantalla is not None:
            self.resize(tamano_inicial(pantalla.availableGeometry().size()))
        else:
            self.resize(TAMANO_NORMAL)

        # --- Contenedor vertical donde se apilan TODAS las paginas ---
        self.contenedor = QWidget()
        self.layout_paginas = QVBoxLayout(self.contenedor)
        self.layout_paginas.setAlignment(Qt.AlignHCenter)
        self.layout_paginas.setSpacing(ESPACIO_ENTRE_PAGINAS)

        self.area_scroll = QScrollArea()
        self.area_scroll.setWidget(self.contenedor)
        self.area_scroll.setWidgetResizable(True)
        self.area_scroll.verticalScrollBar().valueChanged.connect(self.al_hacer_scroll)
        self.setCentralWidget(self.area_scroll)

        # --- Panel lateral con los campos del formulario (Tarea 4 del
        # diseno DISENO_FORMULARIOS.md): se crea oculto y vacio, y
        # cargar_documento decide si mostrarlo a la derecha segun los
        # campos del PDF que se abra. ---
        self.panel_formularios = PanelFormularios(self)
        self.addDockWidget(
            Qt.DockWidgetArea.RightDockWidgetArea, self.panel_formularios
        )
        self.panel_formularios.valor_cambiado.connect(
            self.al_cambiar_valor_campo
        )
        self.panel_formularios.hide()

        self.setStatusBar(QStatusBar())
        self.crear_menu_archivo()
        self.crear_menus_y_barras()
        self.actualizar_ayuda()
        self.actualizar_indicador_pagina()

        self.contenedor.setLayout(self.layout_paginas)
        etiqueta_vacia = QLabel("Abre un PDF con el boton 'Abrir PDF'")
        etiqueta_vacia.setAlignment(Qt.AlignCenter)
        self.layout_paginas.addWidget(etiqueta_vacia)

    # ---------------------------------------------------------------
    # MENU SUPERIOR (Archivo, Paginas, Herramientas, Seguridad)
    # ---------------------------------------------------------------

    def crear_menu_archivo(self):
        menu_archivo = self.menuBar().addMenu("Archivo")

        self.agregar_a_menu(menu_archivo, "Abrir PDF...", self.abrir_pdf)
        self.agregar_a_menu(menu_archivo, "Crear PDF desde imagenes...", self.crear_pdf_desde_imagenes)
        self.agregar_a_menu(menu_archivo, "Crear PDF desde Word...", self.crear_pdf_desde_word)
        menu_archivo.addSeparator()
        self.agregar_a_menu(menu_archivo, "Guardar", self.guardar)
        self.agregar_a_menu(menu_archivo, "Guardar como...", self.guardar_como)
        menu_archivo.addSeparator()
        self.agregar_a_menu(menu_archivo, "Convertir a Word (.docx)...", self.convertir_a_word)
        self.agregar_a_menu(menu_archivo, "Exportar tablas a Excel (.xlsx)...", self.exportar_tablas_a_excel)
        self.agregar_a_menu(menu_archivo, "Hacer PDF buscable (OCR)...", self.hacer_ocr)
        menu_archivo.addSeparator()
        self.agregar_a_menu(menu_archivo, "Cerrar documento", self.cerrar_documento)
        menu_archivo.addSeparator()
        self.agregar_a_menu(menu_archivo, "Salir del programa", self.close)

        # El menu Editar va ENTRE Archivo y Paginas (DISENO_DESHACER.md)
        self.crear_menu_editar()

        menu_paginas = self.menuBar().addMenu("Paginas")
        self.agregar_a_menu(menu_paginas, "Rotar pagina actual", self.rotar_pagina)
        self.agregar_a_menu(menu_paginas, "Eliminar pagina actual", self.eliminar_pagina)
        self.agregar_a_menu(menu_paginas, "Insertar pagina en blanco", self.insertar_pagina_blanco)
        menu_paginas.addSeparator()
        self.agregar_a_menu(menu_paginas, "Reordenar paginas...", self.reordenar_paginas)

        menu_herramientas = self.menuBar().addMenu("Herramientas")
        self.agregar_a_menu(menu_herramientas, "Unir PDFs...", self.unir_pdfs)
        self.agregar_a_menu(menu_herramientas, "Dividir PDF...", self.dividir_pdf)
        self.agregar_a_menu(menu_herramientas, "Exportar a imagenes...", self.exportar_imagenes)
        self.agregar_a_menu(menu_herramientas, "Comprimir PDF...", self.comprimir_pdf)
        menu_herramientas.addSeparator()
        self.agregar_a_menu(menu_herramientas, "Buscar texto para redactar...", self.buscar_texto_para_redactar)
        self.agregar_a_menu(menu_herramientas, "Aplicar redacciones...", self.aplicar_redacciones)
        menu_herramientas.addSeparator()
        self.agregar_a_menu(menu_herramientas, "Cargar imagen de firma...", self.cargar_firma)

        menu_seguridad = self.menuBar().addMenu("Seguridad")
        self.agregar_a_menu(menu_seguridad, "Agregar contrasena...", self.agregar_contrasena)
        self.agregar_a_menu(menu_seguridad, "Quitar contrasena...", self.quitar_contrasena)

        # El menu Formularios va al final de la barra (Tarea 4 del
        # diseno DISENO_FORMULARIOS.md)
        self.crear_menu_formularios()

    def agregar_a_menu(self, menu, texto, funcion):
        accion = QAction(texto, self)
        accion.triggered.connect(funcion)
        menu.addAction(accion)
        return accion

    # ---------------------------------------------------------------
    # MENU EDITAR: DESHACER Y REHACER (DISENO_DESHACER.md)
    # ---------------------------------------------------------------

    def crear_menu_editar(self):
        """Crea el menu Editar con las acciones Deshacer y Rehacer.

        Ambas arrancan deshabilitadas: no hay nada que deshacer hasta
        que se registre un cambio. Los atajos son los de todo el
        sistema (Ctrl+Z y Ctrl+Y).
        """
        menu_editar = self.menuBar().addMenu("Editar")

        self.accion_deshacer = QAction("Deshacer", self)
        self.accion_deshacer.setShortcut(QKeySequence.StandardKey.Undo)
        self.accion_deshacer.triggered.connect(self.deshacer_cambio)
        self.accion_deshacer.setEnabled(False)
        menu_editar.addAction(self.accion_deshacer)

        self.accion_rehacer = QAction("Rehacer", self)
        self.accion_rehacer.setShortcut(QKeySequence.StandardKey.Redo)
        self.accion_rehacer.triggered.connect(self.rehacer_cambio)
        self.accion_rehacer.setEnabled(False)
        menu_editar.addAction(self.accion_rehacer)

    def actualizar_acciones_editar(self):
        """Pone la descripcion en el menu y habilita o apaga las acciones.

        El texto de cada accion dice que se va a deshacer o rehacer
        ("Deshacer: Rotar pagina"). Quedan deshabilitadas cuando no hay
        nada en el historial, cuando el documento tiene contrasena
        (regla 5: la copia en memoria se guarda sin cifrar) o cuando
        hay una edicion de texto en linea abierta (regla 6: ahi Ctrl+Z
        lo maneja el cuadro de texto con el comportamiento de Qt).
        """
        if self.historial.puede_deshacer():
            self.accion_deshacer.setText(
                f"Deshacer: {self.historial.descripcion_deshacer()}"
            )
        else:
            self.accion_deshacer.setText("Deshacer")

        if self.historial.puede_rehacer():
            self.accion_rehacer.setText(
                f"Rehacer: {self.historial.descripcion_rehacer()}"
            )
        else:
            self.accion_rehacer.setText("Rehacer")

        documento_con_contrasena = self.documento_protegido
        edicion_en_linea_abierta = self.editor_texto_inline is not None
        puede_usarlas = (
            not documento_con_contrasena and not edicion_en_linea_abierta
        )
        self.accion_deshacer.setEnabled(
            puede_usarlas and self.historial.puede_deshacer()
        )
        self.accion_rehacer.setEnabled(
            puede_usarlas and self.historial.puede_rehacer()
        )

    def registrar_cambio(self, descripcion):
        """Guarda una copia del documento ANTES de aplicar un cambio.

        Lo llaman las operaciones que modifican el documento abierto
        (Tarea 3 del diseno). Si la operacion falla o el usuario la
        cancela, se quita la copia con `self.historial.descartar_ultimo()`
        para que Deshacer no "deshaga" algo que nunca paso (regla 4).
        """
        if self.documento is None:
            return
        self.historial.registrar(self.documento, descripcion)
        self.actualizar_acciones_editar()

    def deshacer_cambio(self):
        """Regresa el documento al estado anterior al ultimo cambio (Ctrl+Z)."""
        if (
            self.documento is None
            or self.editor_texto_inline is not None
            or self.documento_protegido
            or not self.historial.puede_deshacer()
        ):
            return
        descripcion = self.historial.descripcion_deshacer()
        nuevo_documento = self.historial.deshacer(self.documento)
        if nuevo_documento is None:
            return
        self._restaurar_documento(nuevo_documento)
        self.statusBar().showMessage(f"Deshecho: {descripcion}", 5000)

    def rehacer_cambio(self):
        """Vuelve a aplicar el ultimo cambio deshecho (Ctrl+Y)."""
        if (
            self.documento is None
            or self.editor_texto_inline is not None
            or self.documento_protegido
            or not self.historial.puede_rehacer()
        ):
            return
        descripcion = self.historial.descripcion_rehacer()
        nuevo_documento = self.historial.rehacer(self.documento)
        if nuevo_documento is None:
            return
        self._restaurar_documento(nuevo_documento)
        self.statusBar().showMessage(f"Rehecho: {descripcion}", 5000)

    def _restaurar_documento(self, nuevo_documento):
        """Reemplaza el documento por uno restaurado y redibuja todo.

        Se usa al deshacer y al rehacer: se cierra el documento actual,
        se conserva la pagina visible (ajustada si ya no existe), se
        redibujan todas las paginas, se recarga el panel de formularios
        (para que muestre los valores restaurados, Tarea 4 del diseno)
        y, si la herramienta "Editar contenido" esta activa, se vuelven
        a dibujar los recuadros (lo hace dibujar_todas_las_paginas).
        """
        self.cancelar_edicion_texto()
        # Deshacer, rehacer y revertir cambian el documento: la seleccion
        # de objetos apunta a datos que ya no existen (Tarea 3).
        self.seleccion = None
        if self.documento is not None:
            self.documento.close()
        self.documento = nuevo_documento
        self.pagina_actual = max(
            0, min(self.pagina_actual, len(self.documento) - 1)
        )
        self.dibujar_todas_las_paginas()
        self.ir_a_pagina(self.pagina_actual)
        self._recargar_panel_formularios()
        self.actualizar_acciones_editar()

    def _revertir_cambio_fallido(self):
        """Restaura el documento al estado anterior a un cambio que fallo.

        Se usa cuando la operacion fallo DESPUES de haber modificado el
        PDF (por ejemplo, al escribir el texto de la edicion en linea o
        al agregar una anotacion): ahi descartar la copia no basta,
        porque el documento ya quedo a medias. Se deshace el cambio
        registrado, se restaura el documento con _restaurar_documento y
        despues se vacia la pila de Rehacer: ese "cambio" nunca existio.
        """
        if self.documento is None:
            return
        nuevo_documento = self.historial.deshacer(self.documento)
        if nuevo_documento is None:
            return
        self._restaurar_documento(nuevo_documento)
        self.historial.vaciar_rehacer()
        self.actualizar_acciones_editar()

    # ---------------------------------------------------------------
    # PANEL DE FORMULARIOS: campos que YA trae el PDF (Tarea 4 del
    # diseno DISENO_FORMULARIOS.md)
    # ---------------------------------------------------------------

    def crear_menu_formularios(self):
        """Crea el menu Formularios con la accion "Mostrar campos".

        La accion es conmutable (checkable): al marcarla se muestra el
        panel lateral y al desmarcarla se oculta; ademas se queda
        sincronizada si el usuario cierra el panel con su boton X.
        Arranca deshabilitada: no hay nada que mostrar hasta que se
        abra un PDF con campos.
        """
        menu_formularios = self.menuBar().addMenu("Formularios")

        self.accion_mostrar_campos = QAction("Mostrar campos", self)
        self.accion_mostrar_campos.setCheckable(True)
        self.accion_mostrar_campos.setChecked(False)
        self.accion_mostrar_campos.setEnabled(False)
        # Marcar/desmarcar la accion muestra/oculta el panel...
        self.accion_mostrar_campos.toggled.connect(
            self.panel_formularios.setVisible
        )
        # ...y cerrar el panel (boton X del dock) desmarca la accion.
        self.panel_formularios.visibilityChanged.connect(
            self.accion_mostrar_campos.setChecked
        )
        menu_formularios.addAction(self.accion_mostrar_campos)

    def al_cambiar_valor_campo(self, nombre, valor):
        """Escribe en el PDF un valor que cambio el usuario en el panel.

        Al recibir `valor_cambiado(nombre, valor)` del panel (Tarea 4
        del diseno):

        - Si el valor es igual al que ya tiene el campo en el documento
          no se registra cambio ni se escribe nada (asi el historial de
          Deshacer no se llena con pasos vacios).
        - Si es distinto, se guarda la copia para Deshacer ANTES de
          escribir ("Llenar campo: <nombre>"), se escribe con
          `formularios.escribir_valor` y se redibuja la pagina del
          campo para que el valor se vea en pantalla.
        - Si la escritura falla, se revierte el cambio registrado
          (`_revertir_cambio_fallido`, que ademas recarga el panel con
          los valores reales del documento) y se avisa con un mensaje
          de error.
        """
        if self.documento is None:
            return
        campo = self._campo_de_formulario(nombre)
        if campo is None:
            return
        if self._valor_ya_esta_en_el_documento(campo, valor):
            return
        self.registrar_cambio(f"Llenar campo: {nombre}")
        try:
            escribir_valor(self.documento, campo, valor)
        except Exception as error:
            # el documento pudo quedar a medias: se revierte el cambio
            # registrado y se vacia el rehacer (nunca existio)
            self._revertir_cambio_fallido()
            QMessageBox.critical(
                self, "No se pudo llenar el campo", str(error)
            )
            return
        # El campo puede estar repetido en varias paginas: se redibuja
        # cada una donde aparece.
        for num_pagina in sorted(set(campo["paginas"])):
            self.redibujar_pagina_individual(num_pagina)

    def _campo_de_formulario(self, nombre):
        """Diccionario del campo del formulario con ese nombre, o `None`."""
        if self.documento is None:
            return None
        for campo in listar_campos(self.documento):
            if campo["nombre"] == nombre:
                return campo
        return None

    def _valor_ya_esta_en_el_documento(self, campo, valor):
        """`True` si el documento ya tiene ese valor en ese campo.

        Sirve para no registrar ni escribir nada cuando el panel avisa
        de un campo cuyo valor no cambio de verdad. En las casillas se
        compara como encendido/apagado (bool), y en los demas tipos
        como texto.
        """
        if campo["tipo"] == "casilla":
            return bool(campo["valor"]) == bool(valor)
        return str(campo["valor"]) == str(valor)

    def _recargar_panel_formularios(self):
        """Vuelve a leer en el panel los campos del documento actual.

        Se llama al abrir, deshacer, rehacer y cerrar un documento (y
        tambien cuando una escritura falla, porque el documento se
        revierte), para que el panel siempre muestre los valores
        reales del PDF. Devuelve la lista de campos cargada.
        """
        if self.documento is None:
            campos = []
        else:
            campos = listar_campos(self.documento)
        self.panel_formularios.cargar(campos)
        self.accion_mostrar_campos.setEnabled(bool(campos))
        return campos

    def _mostrar_panel_formularios(self, mostrar):
        """Muestra u oculta el panel de campos y sincroniza la accion."""
        self.accion_mostrar_campos.setChecked(mostrar)
        self.panel_formularios.setVisible(mostrar)

    def _seleccionar_campo_en_punto(self, numero_pagina, rect_pdf):
        """Si el clic cayo dentro de un campo, lo selecciona en el panel.

        Se usa con la herramienta "Ninguna (solo ver)" (Tarea 4 del
        diseno): el punto del clic se compara con el rectangulo de
        cada aparicion del campo en esa pagina, para saber "cual es
        cual" sin escribir directamente sobre la pagina.
        """
        if self.documento is None or not self.panel_formularios.isVisible():
            return
        punto = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5
        for campo in listar_campos(self.documento):
            for num_aparicion, pagina_del_campo in enumerate(campo["paginas"]):
                if pagina_del_campo != numero_pagina:
                    continue
                if campo["rects"][num_aparicion].contains(punto):
                    self.panel_formularios.seleccionar(campo["nombre"])
                    return

    # ---------------------------------------------------------------
    # BARRA DE HERRAMIENTAS (solo lo de uso constante: zoom, pagina, herramienta activa)
    # ---------------------------------------------------------------

    def crear_menus_y_barras(self):
        barra = QToolBar("Principal")
        barra.setMovable(False)
        self.addToolBar(barra)

        # --- Indicador de pagina, SIEMPRE visible en la barra (se actualiza con el scroll) ---
        self.etiqueta_indicador = QLabel("  Pagina 0 de 0  ")
        self.etiqueta_indicador.setStyleSheet(
            "font-weight: bold; padding: 2px 8px; background: #e0e0e0; border-radius: 4px;"
        )
        barra.addWidget(self.etiqueta_indicador)

        self.agregar_boton(barra, "Zoom -", self.zoom_menos)
        self.agregar_boton(barra, "Zoom +", self.zoom_mas)
        barra.addSeparator()

        barra.addWidget(QLabel(" Herramienta: "))
        self.combo_herramienta = QComboBox()
        self.combo_herramienta.addItems(self.HERRAMIENTAS)
        self.combo_herramienta.currentTextChanged.connect(self.al_cambiar_herramienta)
        barra.addWidget(self.combo_herramienta)

        # --- Atajos de la SELECCION (DISENO_SELECCIONAR_OBJETOS.md,
        # Tarea 3): Supr borra lo seleccionado y Esc lo quita. Son
        # atajos de la VENTANA: Qt avisa primero al widget con foco
        # (evento ShortcutOverride) y los campos de texto del panel y el
        # editor en linea aceptan ese aviso, asi que sus teclas siguen
        # funcionando normalmente. ---
        self.atajo_borrar_seleccion = QShortcut(QKeySequence(Qt.Key.Key_Delete), self)
        self.atajo_borrar_seleccion.setContext(Qt.ShortcutContext.WindowShortcut)
        self.atajo_borrar_seleccion.activated.connect(self.borrar_seleccion)

        self.atajo_quitar_seleccion = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self.atajo_quitar_seleccion.setContext(Qt.ShortcutContext.WindowShortcut)
        self.atajo_quitar_seleccion.activated.connect(self.quitar_seleccion)

    def agregar_boton(self, barra, texto, funcion):
        accion = QAction(texto, self)
        accion.triggered.connect(funcion)
        barra.addAction(accion)
        return accion

    def al_cambiar_herramienta(self, herramienta_nueva):
        """Se dispara cada vez que el usuario cambia la herramienta del desplegable."""
        # Cambiar de herramienta vacia la seleccion de objetos (Tarea 3)
        self.seleccion = None
        self.actualizar_ayuda()
        # Activamos/desactivamos los recuadros azules automaticos de texto
        # solo cuando entramos o salimos de "Editar contenido (texto e imagenes)".
        self.alternar_cajas_de_texto(herramienta_nueva == "Editar contenido (texto e imagenes)")

    def actualizar_ayuda(self, *_):
        herramienta = self.combo_herramienta.currentText() if hasattr(self, "combo_herramienta") else "Ninguna (solo ver)"
        mensajes = {
            "Ninguna (solo ver)": "Modo lectura: solo estas viendo el PDF.",
            "Resaltar": "Arrastra el mouse sobre el texto que quieras resaltar en amarillo.",
            "Subrayar": "Arrastra el mouse sobre el texto que quieras subrayar.",
            "Tachar": "Arrastra el mouse sobre el texto que quieras tachar.",
            "Texto libre": "Arrastra un cuadro donde quieras escribir texto nuevo.",
            "Nota (comentario)": "Clic donde quieras una nota para escribirla; clic sobre una nota para cambiar su texto (si lo dejas vacio, se borra). Pasa el raton sobre una nota para leerla.",
            "Sello de texto": "Clic (o arrastra un cuadro) donde quieras el sello y elige el texto (APROBADO, PAGADO...) o escribe uno propio. Clic sobre un sello para borrarlo.",
            "Sello de imagen": "Clic (o arrastra un cuadro) donde quieras el sello y elige la imagen (PNG o JPG). Clic sobre un sello para borrarlo.",
            "Marcar para redactar": "Arrastra un cuadro sobre lo que quieras borrar de verdad (queda marcado en rojo); clic sobre una marca la quita. Despues: Herramientas -> Aplicar redacciones.",
            "Rectangulo": "Arrastra para dibujar un rectangulo.",
            "Linea": "Arrastra desde el inicio hasta el final de la linea.",
            "Circulo": "Arrastra para dibujar un circulo/ovalo.",
            "Firma (imagen)": "Arrastra un cuadro donde quieras colocar tu firma (cargala antes con 'Cargar firma...').",
            "Firmar con certificado": "Clic (o arrastra un cuadro) donde quieras ver la firma; elige tu e.firma (.cer + .key) o tu .p12 y la contrasena. El PDF firmado se guarda en un archivo nuevo.",
            "Crear campo de texto": "Arrastra un cuadro (o da un clic) donde quieras el campo de texto; en la ventana que se abre pones su nombre.",
            "Crear casilla": "Arrastra un cuadro (o da un clic) donde quieras la casilla; en la ventana que se abre pones su nombre.",
            "Crear campo de firma": "Arrastra un cuadro (o da un clic) donde quieras el campo de firma; en la ventana que se abre pones su nombre.",
            "Editar contenido (texto e imagenes)": "AZUL = texto, VERDE = imagen, NARANJA = forma: clic selecciona, Ctrl + clic agrega o quita, Ctrl + arrastrar selecciona con recuadro, arrastrar mueve, cuadritos cambian el tamano, Supr borra, doble clic edita el texto o abre el menu, Esc quita la seleccion.",
        }
        self.statusBar().showMessage(mensajes.get(herramienta, ""))

    def cargar_firma(self):
        """Elige la imagen (PNG/JPG) que se usara como firma en la herramienta 'Firma (imagen)'."""
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Selecciona la imagen de tu firma", "",
            "Imagenes (*.png *.jpg *.jpeg)"
        )
        if ruta:
            self.ruta_firma = ruta
            self.statusBar().showMessage(f"Firma cargada: {os.path.basename(ruta)}", 5000)
            QMessageBox.information(
                self, "Firma cargada",
                "Listo. Ahora elige la herramienta 'Firma (imagen)' en el desplegable "
                "y arrastra un cuadro sobre el documento donde quieras colocarla."
            )

    def actualizar_indicador_pagina(self):
        total = len(self.documento) if self.documento else 0
        actual = (self.pagina_actual + 1) if total else 0
        self.etiqueta_indicador.setText(f"  Pagina {actual} de {total}  ")

    # ---------------------------------------------------------------
    # ABRIR Y DIBUJAR TODAS LAS PAGINAS (scroll continuo)
    # ---------------------------------------------------------------

    def abrir_pdf(self):
        ruta_archivo, _ = QFileDialog.getOpenFileName(
            self, "Selecciona un archivo PDF", "", "Archivos PDF (*.pdf)"
        )
        if not ruta_archivo:
            return
        try:
            documento = fitz.open(ruta_archivo)

            if documento.needs_pass:
                contrasena, ok = QInputDialog.getText(
                    self, "PDF protegido",
                    "Este PDF tiene contrasena. Escribela para abrirlo:",
                    QLineEdit.Password,
                )
                if not ok or not documento.authenticate(contrasena):
                    QMessageBox.critical(self, "Error", "Contrasena incorrecta o cancelada.")
                    return

            self.cargar_documento(documento, ruta_archivo)
        except Exception as error:
            QMessageBox.critical(self, "Error al abrir el archivo", str(error))

    # ---------------------------------------------------------------
    # CREAR UN PDF NUEVO DESDE IMAGENES O DESDE WORD
    # (DISENO_CONVERTIR_A_PDF.md, Tarea 2)
    # ---------------------------------------------------------------

    def crear_pdf_desde_imagenes(self):
        """Elige una o varias imagenes y abre en el editor un PDF nuevo con ellas.

        Las imagenes van ordenadas por nombre de archivo, una por pagina
        tamano carta. El PDF nuevo no tiene nombre: se guarda con
        "Guardar como".
        """
        rutas, _ = QFileDialog.getOpenFileNames(
            self, "Elige las imagenes", "", "Imagenes (*.png *.jpg *.jpeg)"
        )
        if not rutas:
            return
        rutas = sorted(rutas, key=lambda ruta: os.path.basename(ruta).lower())
        try:
            documento = convertir_a_pdf.imagenes_a_pdf(rutas)
        except Exception as error:
            QMessageBox.critical(self, "No se pudo crear el PDF", str(error))
            return
        self._abrir_pdf_nuevo(documento, f"PDF creado con {len(rutas)} imagenes")

    def crear_pdf_desde_word(self):
        """Elige un documento de Word y abre en el editor el PDF que hace LibreOffice."""
        if convertir_a_pdf.buscar_libreoffice() is None:
            QMessageBox.information(
                self, "Falta LibreOffice", convertir_a_pdf.MENSAJE_SIN_LIBREOFFICE
            )
            return
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Elige el documento de Word", "",
            "Documentos (*.docx *.doc *.odt *.rtf)",
        )
        if not ruta:
            return
        self.statusBar().showMessage("Convirtiendo con LibreOffice, espera un momento...")
        QApplication.processEvents()
        try:
            documento = convertir_a_pdf.word_a_pdf(ruta)
        except Exception as error:
            self.statusBar().clearMessage()
            QMessageBox.critical(self, "No se pudo convertir a PDF", str(error))
            return
        self.statusBar().clearMessage()
        self._abrir_pdf_nuevo(documento, f"PDF creado desde {os.path.basename(ruta)}")

    def _abrir_pdf_nuevo(self, documento, mensaje):
        """Muestra un PDF recien creado (sin nombre) y recuerda guardarlo."""
        if self.editor_texto_inline is not None:
            self.cancelar_edicion_texto()
        self.cargar_documento(documento, None)
        self.statusBar().showMessage(
            f"{mensaje}. Usa 'Guardar como' para guardarlo.", 8000
        )

    def cargar_documento(self, documento, ruta):
        """Muestra un documento ya abierto en el visor.

        Vacia el historial de Deshacer/Rehacer (regla 2 del diseno:
        abrir otro documento empieza el historial de cero) y carga el
        panel de formularios (Tarea 4 del diseno
        DISENO_FORMULARIOS.md): con campos se muestra a la derecha,
        sin campos se oculta, y si el PDF es solo XFA se avisa que no
        se puede llenar con este programa.
        """
        self.documento = documento
        self.ruta_actual = ruta
        self.pagina_actual = 0
        # Abrir otro documento vacia la seleccion de objetos (Tarea 3)
        self.seleccion = None
        # Regla 5 del diseno: si el PDF tiene contrasena (de usuario o
        # solo de permisos, que se abre sin pedirla), Deshacer y
        # Rehacer quedan deshabilitados, porque la copia en memoria se
        # guardaria sin cifrar y al guardar se perdia la contrasena.
        self.documento_protegido = bool(
            documento.needs_pass or documento.metadata.get("encryption")
        )
        self.historial.vaciar()
        self.dibujar_todas_las_paginas()
        self.actualizar_acciones_editar()

        # Con campos, el panel se muestra solo a la derecha; sin
        # campos se oculta (Tarea 4 del diseno). Si el PDF es solo
        # XFA (formato viejo de Adobe LiveCycle) se avisa que no se
        # puede llenar con este programa.
        if es_solo_xfa(documento):
            QMessageBox.warning(
                self,
                "Formulario XFA",
                "Este formulario usa XFA y no se puede llenar con este "
                "programa.",
            )
        campos = self._recargar_panel_formularios()
        self._mostrar_panel_formularios(bool(campos))

    def dibujar_todas_las_paginas(self):
        """Borra lo que hubiera dibujado y vuelve a crear una EtiquetaPDF por cada pagina."""

        # Redibujar destruye las etiquetas: si hay una edicion de texto en
        # linea encima de una pagina, se cancela ANTES (el documento no se
        # toco, hasta que el usuario de ACEPTAR).
        self.cancelar_edicion_texto()

        # Limpiar el contenedor
        while self.layout_paginas.count():
            item = self.layout_paginas.takeAt(0)
            if item is None:
                break
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self.etiquetas_paginas = []
        self.offsets_top = []

        if self.documento is None or len(self.documento) == 0:
            return

        matriz_zoom = fitz.Matrix(self.zoom, self.zoom)
        posicion_y = 0

        for numero, pagina in enumerate(self.documento):
            try:
                pixmap_fitz = pagina.get_pixmap(matrix=matriz_zoom)
                imagen_qt = QImage(
                    pixmap_fitz.samples, pixmap_fitz.width, pixmap_fitz.height,
                    pixmap_fitz.stride, QImage.Format_RGB888,
                )
                pixmap_qt = QPixmap.fromImage(imagen_qt)

                etiqueta = EtiquetaPDF(numero, self)
                etiqueta.setPixmap(pixmap_qt)
                etiqueta.pixmap_limpio = pixmap_qt
                etiqueta.setFixedSize(pixmap_qt.size())
                etiqueta.seleccion_lista.connect(self.al_seleccionar_rectangulo)
                etiqueta.seleccion_con_ctrl.connect(self.al_seleccionar_con_ctrl)
                etiqueta.doble_clic.connect(self.al_doble_clic)

                self.layout_paginas.addWidget(etiqueta)
                self.etiquetas_paginas.append(etiqueta)
                self.offsets_top.append(posicion_y)
                posicion_y += pixmap_qt.height() + ESPACIO_ENTRE_PAGINAS
            except Exception as error:
                # Si ESTA pagina en particular tiene algo corrupto/raro en el PDF,
                # no tumbamos todo el programa: mostramos un aviso solo en su lugar
                # y seguimos dibujando el resto de las paginas con normalidad.
                etiqueta_error = QLabel(
                    f"No se pudo dibujar la pagina {numero + 1}\n(el PDF tiene algo "
                    f"dañado en esta pagina)\n\nDetalle: {error}"
                )
                etiqueta_error.setAlignment(Qt.AlignCenter)
                etiqueta_error.setStyleSheet(
                    "background: #fff3cd; border: 1px solid #ffc107; padding: 20px;"
                )
                etiqueta_error.setFixedSize(400, 150)
                self.layout_paginas.addWidget(etiqueta_error)
                self.etiquetas_paginas.append(None)  # ocupa el lugar, pero no es una pagina real
                self.offsets_top.append(posicion_y)
                posicion_y += 150 + ESPACIO_ENTRE_PAGINAS

        self.pagina_actual = max(0, min(self.pagina_actual, len(self.documento) - 1))
        self.actualizar_indicador_pagina()
        self.setWindowTitle(f"Mi Adobe PDF - {len(self.documento)} paginas")

        # Si el usuario ya tenia activa la herramienta de editar texto,
        # dibujamos de una vez los recuadros sobre las paginas nuevas.
        if hasattr(self, "combo_herramienta") and self.combo_herramienta.currentText() == "Editar contenido (texto e imagenes)":
            self.alternar_cajas_de_texto(True)

    def al_hacer_scroll(self, valor_scroll):
        """Se dispara cada vez que el usuario mueve la barra de scroll (o hace scroll con la rueda)."""
        if not self.offsets_top:
            return
        # bisect encuentra, de forma eficiente, cual es la ultima pagina
        # cuyo offset_top es menor o igual al scroll actual = la pagina visible arriba.
        indice = bisect.bisect_right(self.offsets_top, valor_scroll) - 1
        indice = max(0, min(indice, len(self.offsets_top) - 1))
        if indice != self.pagina_actual:
            self.pagina_actual = indice
            self.actualizar_indicador_pagina()

    def ir_a_pagina(self, numero_pagina):
        if not self.offsets_top:
            return
        numero_pagina = max(0, min(numero_pagina, len(self.offsets_top) - 1))
        self.area_scroll.verticalScrollBar().setValue(self.offsets_top[numero_pagina])
        self.pagina_actual = numero_pagina
        self.actualizar_indicador_pagina()

    def zoom_mas(self):
        self.cancelar_edicion_texto()  # cambiar el zoom redibuja todo
        self.zoom += 0.2
        self.dibujar_todas_las_paginas()
        self.ir_a_pagina(self.pagina_actual)

    def zoom_menos(self):
        if self.zoom > 0.4:
            self.cancelar_edicion_texto()  # cambiar el zoom redibuja todo
            self.zoom -= 0.2
            self.dibujar_todas_las_paginas()
            self.ir_a_pagina(self.pagina_actual)

    # ---------------------------------------------------------------
    # ANOTACIONES
    # ---------------------------------------------------------------

    def al_seleccionar_rectangulo(self, numero_pagina: int, rect_pixeles: QRect):
        if self.documento is None:
            return

        x0 = rect_pixeles.left() / self.zoom
        y0 = rect_pixeles.top() / self.zoom
        x1 = rect_pixeles.right() / self.zoom
        y1 = rect_pixeles.bottom() / self.zoom
        rect_pdf = fitz.Rect(x0, y0, x1, y1)

        # Con una edicion de texto en linea abierta, el UNICO clic con
        # efecto es sobre un parrafo (el mismo u otro): se intenta
        # aceptar la edicion actual y abrir el editor en ese parrafo,
        # como en Acrobat. Los demas clics no hacen nada.
        if self.editor_texto_inline is not None:
            if self.combo_herramienta.currentText() != "Editar contenido (texto e imagenes)":
                return
            punto = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5
            if self.encontrar_parrafo_en_punto(self.documento[numero_pagina], punto) is None:
                return  # clic fuera de parrafos: no hace nada
            if not self.aceptar_edicion_texto():
                return  # no cabe: ya se aviso, seguimos en la edicion actual
            # La pagina ya quedo redibujada con el texto aceptado: se
            # vuelve a buscar el parrafo en el punto del clic (pudo
            # moverse) y se abre el editor ahi.
            parrafo = self.encontrar_parrafo_en_punto(self.documento[numero_pagina], punto)
            if parrafo is None:
                return
            self.editar_parrafo_encontrado(numero_pagina, self.documento[numero_pagina], parrafo)
            return

        # Si hay una accion esperando a que el usuario de clic en la pagina
        # (por ejemplo, "elige donde poner la imagen"), este es ESE clic:
        # ejecutamos la accion pendiente y no seguimos con el flujo normal.
        if self.accion_pendiente_por_clic is not None:
            accion = self.accion_pendiente_por_clic
            self.accion_pendiente_por_clic = None
            self.statusBar().clearMessage()
            accion(numero_pagina, rect_pdf.tl)
            return

        herramienta = self.combo_herramienta.currentText()
        if herramienta == "Ninguna (solo ver)":
            # En modo solo lectura el unico efecto de un clic puede ser
            # seleccionar en el panel el campo del formulario sobre el
            # que cayo (Tarea 4 del diseno), para saber cual es cual.
            self._seleccionar_campo_en_punto(numero_pagina, rect_pdf)
            return

        # Notas tipo "sticky note" (DISENO_NOTAS.md, Tarea 2): un clic
        # crea una nota o cambia la que ya esta ahi. Se salen ANTES del
        # bloque de anotaciones: el paso de Deshacer se registra solo si
        # el usuario acepta la ventana con un cambio real.
        if herramienta == "Nota (comentario)":
            punto = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5
            self.poner_o_editar_nota(numero_pagina, punto)
            return

        # Redaccion permanente (DISENO_REDACCION.md, Tarea 2): el cuadro
        # solo MARCA; se borra de verdad con "Aplicar redacciones".
        if herramienta == "Marcar para redactar":
            self.marcar_o_quitar_redaccion(numero_pagina, rect_pixeles, rect_pdf)
            return

        # Firma digital con certificado (DISENO_FIRMA_CERTIFICADO.md,
        # Tarea 2): no es una anotacion ni deja paso de Deshacer; el
        # resultado se guarda en un archivo NUEVO y se abre.
        if herramienta == "Firmar con certificado":
            self.firmar_con_certificado(numero_pagina, rect_pdf)
            return

        # Sellos de texto y de imagen (DISENO_SELLOS.md, Tarea 2): igual
        # que las notas, se salen ANTES del bloque de anotaciones y el
        # paso de Deshacer se registra solo si hay un cambio real.
        if herramienta in ("Sello de texto", "Sello de imagen"):
            tipo = "texto" if herramienta == "Sello de texto" else "imagen"
            self.poner_o_borrar_sello(numero_pagina, rect_pdf, tipo)
            return

        # Crear campos de formulario nuevos (DISENO_CREAR_CAMPOS.md,
        # Tarea 3): se salen ANTES del bloque de anotaciones y no
        # entran en el diccionario `descripcion_cambio`. La copia de
        # Deshacer se registra despues, dentro de
        # crear_campo_en_documento, cuando el usuario acepta la
        # ventana "Nuevo campo".
        if herramienta in self.HERRAMIENTAS_CREAR_CAMPO:
            self.crear_campo_desde_seleccion(
                numero_pagina,
                rect_pdf,
                self.HERRAMIENTAS_CREAR_CAMPO[herramienta],
            )
            return

        pagina = self.documento[numero_pagina]

        # Tarea 3 del diseno: ANTES de cada cambio se registra una copia
        # del documento; si la operacion falla o el usuario la cancela,
        # la copia se descarta (regla 4), para que Deshacer no "deshaga"
        # algo que nunca paso. "Editar contenido" no registra aqui: su
        # cambio cuenta recien al ACEPTAR la edicion en linea.
        descripcion_cambio = {
            "Resaltar": "Resaltar",
            "Subrayar": "Subrayar",
            "Tachar": "Tachar",
            "Texto libre": "Texto libre",
            "Rectangulo": "Rectangulo",
            "Linea": "Linea",
            "Circulo": "Circulo",
            "Firma (imagen)": "Firma",
        }.get(herramienta)
        if descripcion_cambio is not None:
            self.registrar_cambio(descripcion_cambio)

        try:
            if herramienta == "Resaltar":
                pagina.add_highlight_annot(rect_pdf)
            elif herramienta == "Subrayar":
                pagina.add_underline_annot(rect_pdf)
            elif herramienta == "Tachar":
                pagina.add_strikeout_annot(rect_pdf)
            elif herramienta == "Rectangulo":
                pagina.add_rect_annot(rect_pdf)
            elif herramienta == "Circulo":
                pagina.add_circle_annot(rect_pdf)
            elif herramienta == "Linea":
                pagina.add_line_annot(rect_pdf.top_left, rect_pdf.bottom_right)
            elif herramienta == "Texto libre":
                texto, ok = QInputDialog.getText(self, "Texto libre", "Escribe el texto:")
                if not ok or not texto:
                    # el usuario cancelo o dejo el texto vacio: la copia
                    # registrada no cuenta (regla 4)
                    if descripcion_cambio is not None:
                        self.historial.descartar_ultimo()
                        self.actualizar_acciones_editar()
                    return
                pagina.add_freetext_annot(rect_pdf, texto, fontsize=12)
            elif herramienta == "Firma (imagen)":
                if not self.ruta_firma:
                    if descripcion_cambio is not None:
                        self.historial.descartar_ultimo()
                        self.actualizar_acciones_editar()
                    QMessageBox.information(
                        self, "Falta cargar la firma",
                        "Primero dale clic a 'Cargar firma...' y elige tu imagen."
                    )
                    return
                pagina.insert_image(rect_pdf, filename=self.ruta_firma)
            elif herramienta == "Editar contenido (texto e imagenes)":
                # Tarea 3: un CLIC selecciona (imagen/forma), abre el
                # editor (texto) o quita la seleccion (vacio); un
                # ARRASTRE sigue abriendo lo de siempre segun el centro.
                if (
                    rect_pixeles.width() < UMBRAL_CLIC_PIXELES
                    and rect_pixeles.height() < UMBRAL_CLIC_PIXELES
                ):
                    self.clic_en_contenido(numero_pagina, pagina, rect_pdf)
                else:
                    self.editar_contenido_en_punto(numero_pagina, pagina, rect_pdf)

            # Solo hace falta re-dibujar la pagina afectada, no todas (mas rapido)
            self.redibujar_pagina_individual(numero_pagina)

            # Si seguimos en modo "Editar contenido (texto e imagenes)", refrescamos los
            # recuadros de ESA pagina (las posiciones pudieron cambiar).
            self.refrescar_recuadros_pagina(numero_pagina)
        except Exception as error:
            # la operacion fallo DESPUES de tocar el PDF: el documento
            # pudo quedar a medias, asi que se revierte el cambio
            # registrado y se vacia el rehacer (ese cambio nunca existio)
            if descripcion_cambio is not None:
                self._revertir_cambio_fallido()
            QMessageBox.critical(self, "No se pudo agregar la anotacion", str(error))

    # ---------------------------------------------------------------
    # NOTAS TIPO "STICKY NOTE" (DISENO_NOTAS.md, Tarea 2)
    # ---------------------------------------------------------------

    def poner_o_editar_nota(self, numero_pagina, punto):
        """Clic con la herramienta "Nota (comentario)" en `punto` (PDF).

        Sobre una nota abre su texto para cambiarlo (vacio = borrarla);
        en otro lugar abre la ventana para escribir una nota nueva.
        Cancelar, o aceptar sin cambiar nada, no toca el documento ni
        deja paso de Deshacer. Cada cambio es UN paso de Deshacer.
        """
        if self.documento is None:
            return
        pagina = self.documento[numero_pagina]
        nota = notas.nota_en_punto(pagina, punto)
        texto_actual = nota["texto"] if nota is not None else ""
        titulo = "Cambiar nota" if nota is not None else "Nota nueva"
        texto, ok = QInputDialog.getMultiLineText(
            self, titulo,
            "Texto de la nota (dejalo vacio para borrarla):"
            if nota is not None else "Escribe la nota:",
            texto_actual,
        )
        if not ok:
            return
        if nota is None and not texto.strip():
            return  # nota nueva vacia: no se crea nada
        if nota is not None and texto == texto_actual:
            return  # sin cambios: no se registra nada

        if nota is None:
            descripcion = "Agregar nota"
        elif not texto.strip():
            descripcion = "Borrar nota"
        else:
            descripcion = "Cambiar nota"
        self.registrar_cambio(descripcion)
        try:
            pagina = self.documento[numero_pagina]
            if nota is None:
                notas.crear_nota(pagina, punto, texto)
            else:
                notas.cambiar_texto_nota(pagina, nota["xref"], texto)
        except Exception as error:
            self._revertir_cambio_fallido()
            QMessageBox.critical(self, "No se pudo guardar la nota", str(error))
            return
        self.redibujar_pagina_individual(numero_pagina)
        self.statusBar().showMessage(
            {"Agregar nota": "Nota agregada", "Cambiar nota": "Nota cambiada",
             "Borrar nota": "Nota borrada"}[descripcion],
            5000,
        )

    # ---------------------------------------------------------------
    # REDACCION PERMANENTE (DISENO_REDACCION.md, Tarea 2)
    # ---------------------------------------------------------------

    def _cambio_de_redaccion(self, descripcion, cambio):
        """Registra UN paso de Deshacer, ejecuta `cambio()` y repinta todo.

        Devuelve lo que devuelva `cambio`, o None si fallo (ahi se revierte
        el documento y se avisa).
        """
        if self.documento is None:
            return None
        self.registrar_cambio(descripcion)
        try:
            resultado = cambio()
        except Exception as error:
            self._revertir_cambio_fallido()
            QMessageBox.critical(self, "No se pudo redactar", str(error))
            return None
        self.dibujar_todas_las_paginas()
        return resultado

    def marcar_o_quitar_redaccion(self, numero_pagina, rect_pixeles, rect_pdf):
        """Cuadro con "Marcar para redactar": lo marca; clic sobre una marca la quita."""
        documento = self.documento
        if documento is None:
            return
        es_clic = (
            rect_pixeles.width() < UMBRAL_CLIC_PIXELES
            and rect_pixeles.height() < UMBRAL_CLIC_PIXELES
        )
        if es_clic:
            centro = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5
            marca = redaccion.marca_en_punto(documento[numero_pagina], centro)
            if marca is None:
                self.statusBar().showMessage(
                    "Arrastra un cuadro sobre lo que quieras redactar.", 5000
                )
                return
            self._cambio_de_redaccion(
                "Quitar marca de redaccion",
                lambda: redaccion.quitar_marca(documento[numero_pagina], marca["xref"]),
            )
            self.statusBar().showMessage("Marca quitada.", 5000)
            return
        try:
            # Se valida ANTES de registrar el paso de Deshacer.
            caja = fitz.Rect(rect_pdf) & documento[numero_pagina].rect
            if caja.width < redaccion.LADO_MINIMO or caja.height < redaccion.LADO_MINIMO:
                raise ValueError("El cuadro para redactar es demasiado chico.")
        except ValueError as error:
            self.statusBar().showMessage(str(error), 5000)
            return
        self._cambio_de_redaccion(
            "Marcar para redactar",
            lambda: redaccion.marcar_area(documento[numero_pagina], rect_pdf),
        )
        self.statusBar().showMessage(
            "Marcado. Se borra de verdad con Herramientas -> Aplicar redacciones.", 8000
        )

    def buscar_texto_para_redactar(self):
        """Marca todas las apariciones de un texto (todas las paginas)."""
        documento = self.documento
        if documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        texto, ok = QInputDialog.getText(
            self, "Buscar texto para redactar",
            "Texto que quieres borrar en todo el documento (un RFC, un telefono...):",
        )
        if not ok or not texto.strip():
            return
        # Primero se cuenta sin tocar nada: sin apariciones no hay paso de Deshacer.
        cuantas = sum(
            len(documento[i].search_for(texto.strip()))
            for i in range(len(documento))
        )
        if cuantas == 0:
            QMessageBox.information(
                self, "Sin resultados", f"No se encontro \"{texto.strip()}\" en el documento."
            )
            return
        marcadas = self._cambio_de_redaccion(
            "Marcar texto para redactar",
            lambda: redaccion.marcar_texto(documento, texto),
        )
        if marcadas is not None:
            QMessageBox.information(
                self, "Texto marcado",
                f"Se marcaron {marcadas} apariciones. Revisa las marcas rojas y "
                "despues usa Herramientas -> Aplicar redacciones.",
            )

    def aplicar_redacciones(self, preguntar=True):
        """Borra de verdad lo que hay debajo de todas las marcas (pregunta antes).

        Devuelve True si se aplicaron (o no habia nada que aplicar con
        `preguntar=False`), False si el usuario dijo que no.
        """
        documento = self.documento
        if documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return False
        cuantas = redaccion.contar_marcas(documento)
        if cuantas == 0:
            if preguntar:
                QMessageBox.information(
                    self, "Sin marcas",
                    "No hay nada marcado para redactar. Usa la herramienta "
                    "\"Marcar para redactar\" o Herramientas -> Buscar texto para redactar.",
                )
            return True
        if preguntar:
            respuesta = QMessageBox.question(
                self, "Aplicar redacciones",
                f"Se borrara de verdad lo que hay en {cuantas} marcas (texto, "
                "imagen y dibujos debajo) y quedara un cuadro negro. Al guardar, "
                "no se podra recuperar. ¿Continuar?",
            )
            if respuesta != QMessageBox.StandardButton.Yes:
                return False
        aplicadas = self._cambio_de_redaccion(
            "Aplicar redacciones",
            lambda: redaccion.aplicar_redacciones(documento),
        )
        if aplicadas is None:
            return False
        self.statusBar().showMessage(f"Se aplicaron {aplicadas} redacciones.", 8000)
        return True

    def _confirmar_redacciones_antes_de_guardar(self):
        """Antes de guardar: si hay marcas sin aplicar, pregunta si se aplican.

        Devuelve False si el usuario cancela el guardado.
        """
        if self.documento is None:
            return True
        cuantas = redaccion.contar_marcas(self.documento)
        if cuantas == 0:
            return True
        respuesta = QMessageBox.question(
            self, "Marcas sin aplicar",
            f"Hay {cuantas} marcas de redaccion sin aplicar: el texto debajo "
            "todavia se puede leer y copiar. ¿Aplicarlas antes de guardar?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
            | QMessageBox.StandardButton.Cancel,
        )
        if respuesta == QMessageBox.StandardButton.Cancel:
            return False
        if respuesta == QMessageBox.StandardButton.Yes:
            return self.aplicar_redacciones(preguntar=False)
        return True

    # ---------------------------------------------------------------
    # FIRMA CON CERTIFICADO (DISENO_FIRMA_CERTIFICADO.md, Tarea 2)
    # ---------------------------------------------------------------

    # Tamano (pt) del recuadro de la firma cuando solo se da un clic.
    TAMANO_FIRMA_CERTIFICADO = (200, 60)

    def recuadro_de_firma(self, numero_pagina, rect_pdf):
        """El recuadro donde se vera la firma: el arrastrado o, con un clic,
        200 x 60 pt centrados en el clic, sin salirse de la pagina."""
        assert self.documento is not None
        pagina = self.documento[numero_pagina].rect
        ancho, alto = self.TAMANO_FIRMA_CERTIFICADO
        if rect_pdf.width >= sellos.LADO_MINIMO_ARRASTRE and rect_pdf.height >= sellos.LADO_MINIMO_ARRASTRE:
            return fitz.Rect(rect_pdf) & pagina
        centro = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5
        x0 = min(max(centro.x - ancho / 2, 0), max(pagina.width - ancho, 0))
        y0 = min(max(centro.y - alto / 2, 0), max(pagina.height - alto, 0))
        return fitz.Rect(x0, y0, x0 + ancho, y0 + alto) & pagina

    def firmar_con_certificado(self, numero_pagina, rect_pdf):
        """Pide el certificado, firma y guarda el PDF firmado en un archivo nuevo.

        Se firma el documento tal como se ve (con los cambios sin
        guardar). El archivo original no se toca; el firmado se abre en
        el editor. Cancelar en cualquier paso no cambia nada.
        """
        if self.documento is None:
            return
        documento = self.documento
        recuadro = self.recuadro_de_firma(numero_pagina, rect_pdf)
        if not self._confirmar_redacciones_antes_de_guardar():
            return
        dialogo = DialogoFirmaCertificado(self)
        if dialogo.exec() != QDialog.DialogCode.Accepted or dialogo.firmante is None:
            return
        if self.ruta_actual:
            base, _ = os.path.splitext(self.ruta_actual)
            sugerido = base + "_firmado.pdf"
        else:
            sugerido = "documento_firmado.pdf"
        ruta, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF firmado como", sugerido, "Archivos PDF (*.pdf)"
        )
        if not ruta:
            return
        if not ruta.lower().endswith(".pdf"):
            ruta += ".pdf"
        if self.ruta_actual and os.path.abspath(ruta) == os.path.abspath(self.ruta_actual):
            QMessageBox.warning(
                self, "Elige otro nombre",
                "El PDF firmado se guarda en un archivo nuevo: elige un nombre "
                "distinto al del PDF abierto.",
            )
            return
        self.statusBar().showMessage("Firmando, espera un momento...")
        QApplication.processEvents()
        try:
            firmado = firma_certificado.firmar_pdf(
                documento.tobytes(garbage=3, deflate=True),
                dialogo.firmante, numero_pagina, recuadro, dialogo.motivo,
            )
            with open(ruta, "wb") as archivo:
                archivo.write(firmado)
        except Exception as error:
            self.statusBar().clearMessage()
            QMessageBox.critical(self, "No se pudo firmar", str(error))
            return
        if self.editor_texto_inline is not None:
            self.cancelar_edicion_texto()
        self.cargar_documento(fitz.open(ruta), ruta)
        self.statusBar().showMessage(
            f"PDF firmado y guardado en {ruta}. Si lo cambias y lo guardas, "
            "la firma deja de ser valida.", 10000,
        )

    def _confirmar_guardar_con_firmas(self):
        """Antes de guardar un PDF con firmas digitales, avisa que se invalidan.

        Devuelve False si el usuario prefiere no guardar.
        """
        if self.documento is None or not firma_certificado.tiene_firmas(self.documento):
            return True
        respuesta = QMessageBox.question(
            self, "PDF firmado",
            "Este PDF tiene firmas digitales. Si lo guardas, las firmas dejan "
            "de ser validas (Acrobat dira que el documento cambio despues de "
            "firmarse). ¿Guardar de todos modos?",
        )
        return respuesta == QMessageBox.StandardButton.Yes

    # ---------------------------------------------------------------
    # SELLOS DE TEXTO Y DE IMAGEN (DISENO_SELLOS.md, Tarea 2)
    # ---------------------------------------------------------------

    def poner_o_borrar_sello(self, numero_pagina, rect_pdf, tipo):
        """Clic o cuadro con "Sello de texto" (`tipo="texto"`) o "Sello de imagen".

        Un CLIC sobre un sello existente (de cualquier tipo) pregunta si
        se borra. En otro lugar, o con un cuadro arrastrado, pide el texto
        (lista en espanol o texto propio) o la imagen y pone el sello.
        Cancelar no toca el documento ni deja paso de Deshacer.
        """
        if self.documento is None:
            return
        pagina = self.documento[numero_pagina]
        centro = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5
        es_clic = (
            rect_pdf.width < sellos.LADO_MINIMO_ARRASTRE
            and rect_pdf.height < sellos.LADO_MINIMO_ARRASTRE
        )
        existente = sellos.sello_en_punto(pagina, centro) if es_clic else None
        if existente is not None:
            respuesta = QMessageBox.question(
                self, "Borrar sello", "¿Borrar este sello?"
            )
            if respuesta != QMessageBox.StandardButton.Yes:
                return
            self._aplicar_sello(
                numero_pagina, "Borrar sello",
                lambda pagina_actual: sellos.borrar_sello(
                    pagina_actual, existente["xref"]
                ),
            )
            return

        if tipo == "texto":
            nombres = [nombre for nombre, _ in sellos.SELLOS_DE_TEXTO]
            texto, ok = QInputDialog.getItem(
                self, "Sello de texto",
                "Elige el sello o escribe otro:", nombres, 0, True,
            )
            if not ok or not texto.strip():
                return
            self._aplicar_sello(
                numero_pagina, "Agregar sello",
                lambda pagina_actual: sellos.poner_sello_de_texto(
                    pagina_actual, rect_pdf, texto
                ),
            )
            return

        ruta, _ = QFileDialog.getOpenFileName(
            self, "Elige la imagen del sello", "",
            "Imagenes (*.png *.jpg *.jpeg)",
        )
        if not ruta:
            return
        self._aplicar_sello(
            numero_pagina, "Agregar sello",
            lambda pagina_actual: sellos.poner_sello_de_imagen(
                pagina_actual, rect_pdf, ruta
            ),
        )

    def _aplicar_sello(self, numero_pagina, descripcion, cambio):
        """Registra UN paso de Deshacer, aplica `cambio(pagina)` y repinta."""
        if self.documento is None:
            return
        self.registrar_cambio(descripcion)
        try:
            cambio(self.documento[numero_pagina])
        except Exception as error:
            self._revertir_cambio_fallido()
            QMessageBox.critical(self, "No se pudo poner el sello", str(error))
            return
        self.redibujar_pagina_individual(numero_pagina)
        self.statusBar().showMessage(
            "Sello borrado" if descripcion == "Borrar sello" else "Sello agregado",
            5000,
        )

    def texto_de_nota_en(self, numero_pagina, punto_pixeles):
        """El texto de la nota bajo el raton (pixeles del visor), o None.

        Lo usa la EtiquetaPDF para mostrar el globo con el texto al pasar
        el raton por encima de una nota, con cualquier herramienta.
        """
        if self.documento is None or not 0 <= numero_pagina < len(self.documento):
            return None
        punto = fitz.Point(punto_pixeles.x() / self.zoom, punto_pixeles.y() / self.zoom)
        nota = notas.nota_en_punto(self.documento[numero_pagina], punto, margen=0)
        if nota is None:
            return None
        return nota["texto"]

    # ---------------------------------------------------------------
    # SELECCION DE OBJETOS (DISENO_SELECCIONAR_OBJETOS.md, Tarea 3):
    # clic selecciona, Ctrl + clic alterna, Ctrl + arrastrar selecciona
    # por recuadro, Supr borra, Esc quita y el doble clic abre el menu
    # de la imagen o el cambio de color de la forma.
    # ---------------------------------------------------------------

    def _rect_pdf_de_pixeles(self, rect_pixeles):
        """Rectangulo en pixeles del visor convertido a coordenadas de PDF."""
        x0 = rect_pixeles.left() / self.zoom
        y0 = rect_pixeles.top() / self.zoom
        x1 = rect_pixeles.right() / self.zoom
        y1 = rect_pixeles.bottom() / self.zoom
        return fitz.Rect(x0, y0, x1, y1)

    def al_seleccionar_con_ctrl(self, numero_pagina, rect_pixeles):
        """Ctrl + clic o Ctrl + arrastrar sobre la pagina (senal NUEVA).

        Solo tiene efecto con la herramienta "Editar contenido" y sin
        edicion de texto en linea abierta. En cualquier otro caso se
        reenvia a al_seleccionar_rectangulo, para que las demas
        herramientas se comporten exactamente igual que siempre
        (seleccion_lista no se toco).
        """
        if self.documento is None:
            return
        if (
            self.editor_texto_inline is not None
            or self.accion_pendiente_por_clic is not None
            or self.combo_herramienta.currentText()
            != "Editar contenido (texto e imagenes)"
        ):
            self.al_seleccionar_rectangulo(numero_pagina, rect_pixeles)
            return

        rect_pdf = self._rect_pdf_de_pixeles(rect_pixeles)
        pagina = self.documento[numero_pagina]

        if (
            rect_pixeles.width() < UMBRAL_CLIC_PIXELES
            and rect_pixeles.height() < UMBRAL_CLIC_PIXELES
        ):
            # Ctrl + clic: agrega UN objeto a la seleccion o lo quita
            # si ya estaba. Sigue tomando solo las formas de 15 pt o
            # mas: el clic no toma las figuras chicas (Tarea 4b). Los
            # parrafos tambien entran (DISENO_MOVER_TEXTO.md, Tarea 2).
            punto = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5
            objeto = objetos.objeto_en_punto(
                self.objetos_seleccionables(pagina), punto
            )
            if objeto is None:
                return  # sin objeto debajo: la seleccion no cambia
            self.alterar_seleccion(numero_pagina, objeto)
            return

        # Ctrl + arrastrar: la seleccion pasa a ser los objetos que
        # quedan COMPLETAMENTE dentro del recuadro (si no queda ninguno,
        # se queda sin seleccion). Ademas de las formas grandes entran
        # las FIGURAS CHICAS de cualquier tamano (con
        # tamano_minimo=0 `listar_formas` no filtra): no tienen
        # recuadro naranja, pero si contorno punteado y se pueden borrar
        # con Supr (Tarea 4b). Tambien entran los parrafos que quedan
        # completos dentro (DISENO_MOVER_TEXTO.md, Tarea 2).
        objetos_pagina = self.objetos_seleccionables(
            pagina,
            objetos.listar_imagenes(pagina)
            + objetos.listar_formas(pagina, tamano_minimo=0),
        )
        nuevos = objetos.objetos_dentro(objetos_pagina, rect_pdf)
        self.seleccion = (
            {"pagina": numero_pagina, "objetos": nuevos} if nuevos else None
        )
        self.refrescar_recuadros_pagina(numero_pagina)

    def alterar_seleccion(self, numero_pagina, objeto):
        """Ctrl + clic: agrega `objeto` a la seleccion o lo quita si ya estaba.

        Si la seleccion era de OTRA pagina, empieza de cero con este
        objeto (por diseno la seleccion es de una sola pagina).
        """
        if self.seleccion is not None and self.seleccion["pagina"] == numero_pagina:
            for indice, actual in enumerate(self.seleccion["objetos"]):
                if self._mismo_objeto(actual, objeto):
                    del self.seleccion["objetos"][indice]
                    if not self.seleccion["objetos"]:
                        self.seleccion = None
                    break
            else:
                self.seleccion["objetos"].append(objeto)
        else:
            self.seleccion = {"pagina": numero_pagina, "objetos": [objeto]}
        self.refrescar_recuadros_pagina(numero_pagina)

    @staticmethod
    def _mismo_objeto(objeto_a, objeto_b):
        """Si dos diccionarios apuntan al mismo elemento del PDF."""
        if objeto_a["tipo"] != objeto_b["tipo"]:
            return False
        if (
            objeto_a["tipo"] == "imagen"
            and objeto_a.get("xref") != objeto_b.get("xref")
        ):
            return False
        return fitz.Rect(objeto_a["bbox"]) == fitz.Rect(objeto_b["bbox"])

    def objetos_seleccionables(self, pagina, objetos_base=None):
        """Imagenes, formas y AL FINAL los parrafos de la pagina (DISENO_MOVER_TEXTO.md).

        `objetos_base` son las imagenes y formas (por omision
        `objetos.listar_objetos(pagina)`). Los parrafos de
        `obtener_todos_los_parrafos` van al final convertidos en objetos
        de texto: `objeto_en_punto` toma el ULTIMO que contiene el punto,
        asi que un titulo encima de un banner se elige antes que el banner.
        """
        if objetos_base is None:
            objetos_base = objetos.listar_objetos(pagina)
        textos = texto_movible.objetos_de_texto(
            pagina, self.obtener_todos_los_parrafos(pagina)
        )
        return list(objetos_base) + textos

    def clic_en_contenido(self, numero_pagina, pagina, rect_pdf):
        """Un CLIC (sin arrastrar) con la herramienta "Editar contenido".

        Sobre una imagen, una forma o un PARRAFO selecciona el objeto
        (DISENO_MOVER_TEXTO.md, Tarea 2: el editor en linea del texto
        ahora se abre con doble clic, igual que el menu de la imagen y
        el color de la forma). En un lugar vacio se quita la seleccion
        y no se muestra ningun aviso.
        """
        punto = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5
        objeto = objetos.objeto_en_punto(self.objetos_seleccionables(pagina), punto)
        if objeto is not None:
            self.seleccion = {"pagina": numero_pagina, "objetos": [objeto]}
            return
        self.seleccion = None

    def al_doble_clic(self, numero_pagina, rect_pixeles):
        """Doble clic sobre la pagina con la herramienta "Editar contenido".

        En un PARRAFO abre el editor en linea (DISENO_MOVER_TEXTO.md,
        Tarea 2), en una IMAGEN el menu Reemplazar/Eliminar y en una
        FORMA el cambio de color. En un lugar vacio muestra el aviso
        "No se encontro nada editable ahi". Con el editor de texto en
        linea abierto no hace nada.
        """
        if self.documento is None:
            return
        if (
            self.combo_herramienta.currentText()
            != "Editar contenido (texto e imagenes)"
        ):
            return
        if self.editor_texto_inline is not None:
            return

        rect_pdf = self._rect_pdf_de_pixeles(rect_pixeles)
        punto = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5
        pagina = self.documento[numero_pagina]
        objeto = objetos.objeto_en_punto(self.objetos_seleccionables(pagina), punto)
        if objeto is not None and objeto["tipo"] == "texto":
            # El primer clic del doble clic ya lo selecciono: se quita la
            # seleccion y se abre el editor sobre ese mismo parrafo.
            self.seleccion = None
            parrafo = next(
                (
                    candidato
                    for candidato in self.obtener_todos_los_parrafos(pagina)
                    if fitz.Rect(candidato["bbox"]) == objeto["bbox"]
                ),
                None,
            )
            self.refrescar_recuadros_pagina(numero_pagina)
            if parrafo is not None:
                self.editar_parrafo_encontrado(numero_pagina, pagina, parrafo)
            return
        if objeto is not None:
            # La seleccion se quita ANTES de abrir las opciones: si el
            # usuario reemplaza o borra, el diccionario guardado quedaria
            # apuntando a datos viejos.
            self.seleccion = None
            if objeto["tipo"] == "imagen":
                self.editar_imagen(pagina, objeto)
            else:
                self.editar_forma(pagina, objeto)
            # El documento pudo cambiar (o no): se repinta la pagina y
            # los recuadros igual que hace el clic sencillo.
            self.redibujar_pagina_individual(numero_pagina)
            self.refrescar_recuadros_pagina(numero_pagina)
            return
        QMessageBox.information(
            self, "No se encontro nada editable ahi",
            "Ahi no hay texto, imagen, ni forma de color detectados (fijate "
            "en los recuadros: AZUL=texto, VERDE=imagen, NARANJA=forma de "
            "color; da clic DENTRO de alguno).\n\n"
            "(Si el PDF es una imagen escaneada, primero usa Archivo -> "
            "Hacer PDF buscable (OCR), y guarda ese resultado antes de editarlo)."
        )

    def borrar_seleccion(self):
        """Supr: borra todos los objetos seleccionados (Tarea 3).

        Toda la seleccion se borra en UN SOLO paso de Deshacer. Antes
        de registrar nada se avisa si borrar una forma se llevaria los
        dibujos que estan completamente dentro de ella, o si una imagen
        tiene otra encimada; si el usuario dice que no en CUALQUIERA de
        los avisos, no se borra nada. Esos avisos viven en
        `_confirmar_antes_de_modificar` (el mismo que usa
        `terminar_arrastre`): ahi esta tambien la correccion de la
        errata "perdara" -> "perdera" (Tarea 4b).
        """
        if (
            self.documento is None
            or self.seleccion is None
            or self.editor_texto_inline is not None
        ):
            return
        numero_pagina = self.seleccion["pagina"]
        objetos_seleccion = list(self.seleccion["objetos"])
        if not objetos_seleccion:
            return

        # --- Avisos ANTES de registrar nada (reglas del diseno) ---
        if not self._confirmar_antes_de_modificar(
            self.documento[numero_pagina], objetos_seleccion
        ):
            return

        # Un solo paso de Deshacer para toda la seleccion.
        if len(objetos_seleccion) == 1:
            descripcion = f"Borrar {objetos_seleccion[0]['tipo']}"
        else:
            descripcion = f"Borrar {len(objetos_seleccion)} objetos"
        self.registrar_cambio(descripcion)
        try:
            for objeto in objetos_seleccion:
                # Trampa 1: despues de borrar hay que volver a pedir la
                # pagina, porque el objeto guardado en memoria quedo viejo.
                pagina = self.documento[numero_pagina]
                objetos.borrar_objeto(pagina, objeto)
        except Exception as error:
            # fallo DESPUES de tocar el PDF: se revierte el documento
            # completo y el cambio fallido no queda ni para deshacer
            self._revertir_cambio_fallido()
            QMessageBox.critical(self, "No se pudo borrar", str(error))
            return

        self.seleccion = None
        self.redibujar_pagina_individual(numero_pagina)
        self.refrescar_recuadros_pagina(numero_pagina)
        self.statusBar().showMessage(
            f"Se borraron {len(objetos_seleccion)} objetos", 5000
        )

    def quitar_seleccion(self):
        """Esc: quita la seleccion de objetos (Tarea 3).

        Si hay un editor de texto en linea abierto, lo cierra en su
        lugar (mismo efecto que el Esc del propio editor).
        """
        if self.editor_texto_inline is not None:
            self.cancelar_edicion_texto()
            return
        if self.seleccion is None:
            return
        numero_pagina = self.seleccion["pagina"]
        self.seleccion = None
        self.refrescar_recuadros_pagina(numero_pagina)

    # ---------------------------------------------------------------
    # MOVER Y REDIMENSIONAR CON EL RATON (DISENO_SELECCIONAR_OBJETOS.md,
    # Tarea 4): arrastrar desde DENTRO de la seleccion la mueve, jalar
    # un asa (cuadrito) la redimensiona, el cursor avisa en que zona
    # esta el raton y mientras se arrastra solo se pinta el contorno
    # nuevo. Toda la politica vive aqui; la EtiquetaPDF solo pregunta
    # la zona y reenvia los eventos del raton.
    # ---------------------------------------------------------------

    def _rect_pixeles_de_bbox(self, bbox):
        """`bbox` de PDF convertido a rectangulo en pixeles del visor."""
        return QRect(
            int(bbox.x0 * self.zoom), int(bbox.y0 * self.zoom),
            int(bbox.width * self.zoom), int(bbox.height * self.zoom),
        )

    def _rect_seleccion_pixeles(self, numero_pagina):
        """Rectangulo (pixeles) que envuelve TODA la seleccion de esa pagina.

        Devuelve `None` si no hay seleccion o si es de otra pagina.
        """
        if self.seleccion is None or self.seleccion["pagina"] != numero_pagina:
            return None
        rects = [
            self._rect_pixeles_de_bbox(objeto["bbox"])
            for objeto in self.seleccion["objetos"]
        ]
        if not rects:
            return None
        envolvente = QRect(rects[0])
        for rect in rects[1:]:
            envolvente = envolvente.united(rect)
        return envolvente

    def _seleccion_movible(self):
        """True si TODOS los objetos seleccionados se pueden mover (Tarea 4)."""
        if self.seleccion is None or not self.seleccion["objetos"]:
            return False
        return all(objeto.get("movible") for objeto in self.seleccion["objetos"])

    def zona_de_arrastre(self, numero_pagina, punto):
        """En que zona del raton esta `punto` (pixeles) de ESA pagina.

        Devuelve:
        - `("asa", nombre)` si cayo sobre un cuadrito de redimensionar
          (solo hay asas con UN unico objeto movible seleccionado);
        - `("mover", None)` si cayo DENTRO de la seleccion;
        - `None` en cualquier otro caso (sin seleccion, otra
          herramienta, edicion de texto en linea abierta, accion
          pendiente, otra pagina...): ahi no se arrastra nada.

        Es barato: solo lee la seleccion y el zoom, sin tocar el PDF.
        """
        if (
            self.documento is None
            or self.arrastre is not None
            or self.editor_texto_inline is not None
            or self.accion_pendiente_por_clic is not None
            or self.combo_herramienta.currentText()
            != "Editar contenido (texto e imagenes)"
            or self.seleccion is None
            or self.seleccion["pagina"] != numero_pagina
            or not self.seleccion["objetos"]
        ):
            return None
        rect = self._rect_seleccion_pixeles(numero_pagina)
        if rect is None:
            return None
        # Primero las ASAS: cada cuadrito esta centrado en el contorno,
        # o sea que la mitad de afuera queda FUERA del rect de la
        # seleccion y hay que mirarla antes de exigir estar dentro.
        # Solo hay asas DIBUJADAS con un unico objeto movible (igual
        # que en dibujar_seleccion), asi que solo ahi se detectan.
        objetos_seleccion = self.seleccion["objetos"]
        if len(objetos_seleccion) == 1 and objetos_seleccion[0].get("movible"):
            for nombre, rect_asa in self._rects_de_asas(rect).items():
                if rect_asa.contains(punto):
                    return ("asa", nombre)
        # Se engorda 1 px por lado: los bordes derecho e inferior de
        # QRect quedan fuera de contains() y el raton cae ahi seguido.
        if not rect.adjusted(-1, -1, 1, 1).contains(punto):
            return None
        return ("mover", None)

    def iniciar_arrastre(self, numero_pagina, punto):
        """El raton bajo el boton sobre la seleccion: ¿empieza un arrastre?

        Devuelve True si hay un arrastre que atender (la EtiquetaPDF no
        dibuja entonces el recuadro de seleccion). Si no hay seleccion
        en ese punto o la herramienta no corresponde, devuelve False y
        el clic sigue haciendo lo de siempre (Tarea 3). Se puede
        iniciar aunque la seleccion no sea movible: al soltar se avisa
        en la barra de estado y no se toca el documento.
        """
        zona = self.zona_de_arrastre(numero_pagina, punto)
        if zona is None:
            return False
        _, asa = zona
        # Copia de la pagina con los recuadros y SIN la seleccion: es la
        # base de la vista previa, para pintar solo el contorno nuevo
        # sin volver a renderizar el PDF en cada movimiento.
        self.arrastre = {
            "pagina": numero_pagina,
            "modo": "redimensionar" if asa is not None else "mover",
            "asa": asa,
            "inicio": QPoint(punto),
            "base": self._pixmap_de_cajas(numero_pagina),
        }
        return True

    def _rects_de_arrastre_pdf(self, punto):
        """Como quedarian los objetos seleccionados al soltar en `punto`.

        Devuelve una lista de rectangulos en PUNTOS DE PDF (uno por
        objeto seleccionado, en el mismo orden) o `None` si no hay
        arrastre valido o la seleccion no es movible.
        """
        if (
            self.arrastre is None
            or self.seleccion is None
            or not self._seleccion_movible()
        ):
            return None
        dx = (punto.x() - self.arrastre["inicio"].x()) / self.zoom
        dy = (punto.y() - self.arrastre["inicio"].y()) / self.zoom
        try:
            if self.arrastre["modo"] == "redimensionar":
                # Solo hay asas con un unico objeto movible (Tarea 4).
                objeto = self.seleccion["objetos"][0]
                return [
                    objetos.rect_por_asa(
                        fitz.Rect(objeto["bbox"]), self.arrastre["asa"], dx, dy
                    )
                ]
            rects = []
            for objeto in self.seleccion["objetos"]:
                bbox = fitz.Rect(objeto["bbox"])
                rects.append(
                    fitz.Rect(bbox.x0 + dx, bbox.y0 + dy, bbox.x1 + dx, bbox.y1 + dy)
                )
            return rects
        except ValueError:
            return None

    def actualizar_arrastre(self, numero_pagina, punto):
        """Vista previa mientras se arrastra (Tarea 4).

        Dibuja SOLO el contorno nuevo de la seleccion en su posicion
        provisoria: se parte de la copia guardada al empezar (pagina +
        recuadros, sin seleccion) y se pintan los rectangulos punteados
        encima. Si la seleccion no es movible o no hay copia, no hace
        nada (el documento nunca se toca hasta soltar).
        """
        if self.arrastre is None or self.arrastre["pagina"] != numero_pagina:
            return
        base = self.arrastre["base"]
        etiqueta = self.etiquetas_paginas[numero_pagina]
        if base is None or etiqueta is None:
            return
        rects_pdf = self._rects_de_arrastre_pdf(punto)
        if rects_pdf is None:
            return
        resultado = QPixmap(base)
        pintor = QPainter(resultado)
        lapiz = QPen(QColor(0, 0, 0))
        lapiz.setStyle(Qt.PenStyle.DashLine)
        lapiz.setWidth(2)
        pintor.setPen(lapiz)
        for rect_pdf in rects_pdf:
            pintor.drawRect(self._rect_pixeles_de_bbox(rect_pdf))
        pintor.end()
        etiqueta.setPixmap(resultado)

    def terminar_arrastre(self, numero_pagina, punto):
        """Suelta el raton con un arrastre valido: aplica el cambio (Tarea 4).

        UN solo paso de Deshacer para toda la seleccion. Si algun
        objeto no es movible no se toca el documento y se avisa en la
        barra de estado; si el usuario rechaza un aviso previo, tampoco
        (y la copia registrada nunca llega a contar).
        """
        arrastre = self.arrastre
        if arrastre is None or arrastre["pagina"] != numero_pagina:
            return
        # Se calcula ANTES de limpiar el estado, porque
        # _rects_de_arrastre_pdf lee self.arrastre.
        rects_finales = self._rects_de_arrastre_pdf(punto)
        self.arrastre = None
        if self.documento is None or self.seleccion is None:
            return

        # Vuelve la vista a la seleccion de siempre (se habia pintado
        # la vista previa con el contorno en la posicion provisoria).
        self.refrescar_recuadros_pagina(numero_pagina)

        if not self._seleccion_movible():
            self.statusBar().showMessage(
                "Esta seleccion tiene objetos que no se pueden mover "
                "(formas que no son rectangulos simples, imagenes o "
                "textos girados): no se movio nada.",
                5000,
            )
            return

        if rects_finales is None:
            # No se pudo calcular el rectangulo final (por ejemplo, una
            # forma sin tamano): no se toca el documento.
            return

        objetos_seleccion = list(self.seleccion["objetos"])
        # --- Avisos ANTES de registrar nada: los MISMOS que al borrar
        # (viven en _confirmar_antes_de_modificar, sin copias) ---
        if not self._confirmar_antes_de_modificar(
            self.documento[numero_pagina], objetos_seleccion
        ):
            return

        if arrastre["modo"] == "redimensionar":
            descripcion = f"Cambiar tamano de {objetos_seleccion[0]['tipo']}"
        elif len(objetos_seleccion) == 1:
            descripcion = f"Mover {objetos_seleccion[0]['tipo']}"
        else:
            descripcion = f"Mover {len(objetos_seleccion)} objetos"
        self.registrar_cambio(descripcion)
        try:
            # Tarea 4b: UN solo movimiento para toda la seleccion
            # (primero se borran todos, despues se colocan todos; ver
            # objetos.mover_objetos y la trampa 3 del diseno).
            planes = list(zip(objetos_seleccion, rects_finales))
            resultado = objetos.mover_objetos(
                self.documento, numero_pagina, planes,
                redimensionar=arrastre["modo"] == "redimensionar",
            )
            # Trampa 4: el rectangulo PEDIDO no es el real (difiere
            # fracciones de punto). Primero se anota el que devolvio
            # mover_objetos (para texto, el que ocupan sus renglones) y
            # despues se refina con `bbox_real` de la pagina pedida de
            # nuevo, para que el contorno punteado y el SIGUIENTE
            # movimiento usen la posicion REAL (no la pedida).
            for objeto, bbox_nuevo in zip(objetos_seleccion, resultado["bboxes"]):
                objeto["bbox"] = fitz.Rect(bbox_nuevo)
            pagina_nueva = self.documento[numero_pagina]
            for objeto in objetos_seleccion:
                objeto["bbox"] = objetos.bbox_real(pagina_nueva, objeto)
        except ValueError as error:
            # Un texto que no cabe (DISENO_MOVER_TEXTO.md, Tarea 3):
            # mover_objetos avisa ANTES de tocar la pagina. Igual se
            # revierte por seguridad, y el cambio no queda para deshacer.
            self._revertir_cambio_fallido()
            if "no cabe" in str(error):
                self.statusBar().showMessage("El texto no cabe en ese tamaño", 5000)
            else:
                QMessageBox.critical(self, "No se pudo mover", str(error))
            return
        except Exception as error:
            # fallo DESPUES de tocar el PDF: se revierte el documento
            # completo y el cambio fallido no queda ni para deshacer
            self._revertir_cambio_fallido()
            QMessageBox.critical(self, "No se pudo mover", str(error))
            return

        self.redibujar_pagina_individual(numero_pagina)
        self.refrescar_recuadros_pagina(numero_pagina)
        if resultado["fuente_perdida"]:
            # Aviso del diseno: no es un dialogo y no detiene nada.
            self.statusBar().showMessage(
                "No se pudo conservar la fuente original de este texto", 5000
            )
        elif len(objetos_seleccion) == 1:
            self.statusBar().showMessage(
                f"Se movio 1 {objetos_seleccion[0]['tipo']}", 5000
            )
        else:
            self.statusBar().showMessage(
                f"Se movieron {len(objetos_seleccion)} objetos", 5000
            )

    def cancelar_arrastre(self):
        """Descarta el arrastre en curso sin tocar el documento (Tarea 4).

        Se usa cuando el arrastre fue menor a 3 pixeles (cuenta como
        clic) o cuando llega un doble clic en medio del arrastre.
        """
        if self.arrastre is None:
            return
        numero_pagina = self.arrastre["pagina"]
        self.arrastre = None
        # Se repinta la pagina con su seleccion de siempre, porque la
        # vista previa dejo el contorno pintado en la posicion
        # provisoria.
        self.refrescar_recuadros_pagina(numero_pagina)

    def _confirmar_antes_de_modificar(self, pagina, objetos_seleccion):
        """Avisos que aparecen ANTES de borrar o mover (Tareas 3 y 4).

        Por cada forma seleccionada avisa si el cambio se llevaria los
        dibujos que estan dentro de ella, y por cada imagen si tiene
        otra encimada. Devuelve False si el usuario dice que no en
        CUALQUIERA de los avisos: ahi no se toca el documento.

        Es el UNICO lugar con estos avisos: lo usan `borrar_seleccion`
        (Supr) y `terminar_arrastre` (Tarea 4b, que dejo de tener su
        propia copia).
        """
        for objeto in objetos_seleccion:
            if objeto["tipo"] == "forma":
                afectados = objetos.dibujos_afectados(pagina, objeto)
                if afectados > 0:
                    respuesta = QMessageBox.question(
                        self,
                        "Tambien se borraran otros dibujos",
                        f"Se borraran {afectados} dibujos que estan dentro "
                        "de esta forma. ¿Continuar?",
                    )
                    if respuesta != QMessageBox.StandardButton.Yes:
                        return False
            elif objeto["tipo"] == "imagen":
                encimadas = objetos.imagenes_encimadas(pagina, objeto)
                if encimadas > 0:
                    respuesta = QMessageBox.question(
                        self,
                        "Otra imagen se encima con esta",
                        "Otra imagen se encima con esta y perdera la parte "
                        "encimada. ¿Continuar?",
                    )
                    if respuesta != QMessageBox.StandardButton.Yes:
                        return False
        return True

    def redibujar_pagina_individual(self, numero_pagina):
        if self.documento is None:
            return
        etiqueta_objetivo = self.etiquetas_paginas[numero_pagina]
        if etiqueta_objetivo is None:
            return  # esta pagina tuvo un error al dibujarse originalmente, no hay donde redibujar
        try:
            pagina = self.documento[numero_pagina]
            matriz_zoom = fitz.Matrix(self.zoom, self.zoom)
            pixmap_fitz = pagina.get_pixmap(matrix=matriz_zoom)
            imagen_qt = QImage(
                pixmap_fitz.samples, pixmap_fitz.width, pixmap_fitz.height,
                pixmap_fitz.stride, QImage.Format_RGB888,
            )
            pixmap_qt = QPixmap.fromImage(imagen_qt)
            etiqueta_objetivo.pixmap_limpio = pixmap_qt
            etiqueta_objetivo.setPixmap(pixmap_qt)
        except Exception as error:
            QMessageBox.warning(self, "No se pudo actualizar la vista", str(error))

    def _pixmap_de_cajas(self, numero_pagina):
        """COPIA de la pagina con solo los recuadros de colores (sin seleccion).

        Devuelve `None` si la pagina no se puede repintar (pagina con
        error al dibujarse o sin pixmap limpio). Lo usan
        `refrescar_recuadros_pagina` y la vista previa del arrastre
        (Tarea 4): mientras se arrastra se parte de aqui para pintar
        SOLO el contorno nuevo, sin volver a renderizar el PDF.
        """
        if self.documento is None:
            return None
        etiqueta = self.etiquetas_paginas[numero_pagina]
        if etiqueta is None or etiqueta.pixmap_limpio is None:
            return None
        pagina = self.documento[numero_pagina]
        parrafos = self.obtener_todos_los_parrafos(pagina)
        imagenes = self.obtener_todas_las_imagenes(pagina)
        formas = self.obtener_formas_de_color(pagina)
        return self.dibujar_cajas_de_texto(
            etiqueta.pixmap_limpio, parrafos, imagenes, formas
        )

    def refrescar_recuadros_pagina(self, numero_pagina):
        """Vuelve a dibujar los recuadros de texto/imagen/forma de ESA pagina.

        Solo aplica si la herramienta activa sigue siendo "Editar
        contenido"; si no, no hace nada.
        """
        if self.documento is None:
            return
        if self.combo_herramienta.currentText() != "Editar contenido (texto e imagenes)":
            return
        etiqueta = self.etiquetas_paginas[numero_pagina]
        pixmap = self._pixmap_de_cajas(numero_pagina)
        if etiqueta is None or pixmap is None:
            return
        # La seleccion se dibuja encima de los recuadros (Tarea 3)
        etiqueta.setPixmap(self.dibujar_seleccion(pixmap, numero_pagina))

    # ---------------------------------------------------------------
    # CREAR CAMPOS DE FORMULARIO NUEVOS (DISENO_CREAR_CAMPOS.md,
    # Tarea 3): las herramientas "Crear campo de texto", "Crear
    # casilla" y "Crear campo de firma"
    # ---------------------------------------------------------------

    def crear_campo_desde_seleccion(self, numero_pagina, rect_pdf, tipo):
        """Flujo completo para crear un campo donde el usuario marco.

        1. `rect_para_campo` ajusta el cuadro: tamano estandar si solo
           hubo un clic, casilla cuadrada si arrastro, y recorte a los
           limites de la pagina. Si el resultado no sirve (por ejemplo
           un clic pegado al borde), se avisa y no pasa nada.
        2. Se abre la ventana "Nuevo campo" con un nombre ya sugerido
           y "Varias lineas" marcada si el cuadro mide 40 pt o mas de
           alto. Si el usuario la cancela, no se registra ningun
           cambio (la copia de Deshacer se guarda despues de aceptar).
        3. `crear_campo_en_documento` crea el campo y actualiza la
           vista y el panel.
        """
        if self.documento is None:
            return
        try:
            rect = rect_para_campo(
                tipo, rect_pdf, self.documento[numero_pagina].rect
            )
        except ValueError as error:
            QMessageBox.warning(self, "No se pudo crear el campo", str(error))
            return

        dialogo = DialogoNuevoCampo(
            tipo,
            sugerir_nombre(self.documento, tipo),
            rect.height >= 40,
            lambda nombre: validar_nombre_nuevo(self.documento, nombre),
            self,
        )
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        nombre, multilinea = dialogo.obtener_valores()
        self.crear_campo_en_documento(
            numero_pagina, tipo, nombre, rect, multilinea
        )

    def crear_campo_en_documento(
        self, numero_pagina, tipo, nombre, rect, multilinea=False
    ):
        """Crea el campo en el documento y actualiza la vista y el panel.

        Esta separado de la ventana "Nuevo campo" para poder probarlo
        sin ventanas modales (Tarea 3 del diseno):

        1. `registrar_cambio` guarda la copia para Deshacer ANTES de
           tocar el documento.
        2. `crear_campo` valida todo antes de escribir: si falla, se
           revierte el cambio registrado (nunca llego a existir) y se
           avisa con `QMessageBox.critical`.
        3. Si sale bien: se redibuja la pagina, se recarga el panel de
           formularios, se muestra y queda seleccionado el campo
           nuevo.

        Devuelve `True` si el campo se creo y `False` si no.
        """
        if self.documento is None:
            return False
        self.registrar_cambio(f"Crear campo: {nombre}")
        try:
            crear_campo(
                self.documento, numero_pagina, tipo, nombre, rect, multilinea
            )
        except Exception as error:
            self._revertir_cambio_fallido()
            QMessageBox.critical(self, "No se pudo crear el campo", str(error))
            return False
        self.redibujar_pagina_individual(numero_pagina)
        self._recargar_panel_formularios()
        self._mostrar_panel_formularios(True)
        self.panel_formularios.seleccionar(nombre)
        return True

    # ---------------------------------------------------------------
    # PAGINAS (rotar/eliminar/insertar actuan sobre self.pagina_actual,
    # la que este marcada en el indicador en ese momento)
    # ---------------------------------------------------------------

    def obtener_lineas_de_pagina(self, pagina):
        """Devuelve TODAS las lineas de texto de la pagina, ordenadas de arriba a abajo."""
        info = pagina.get_text("dict")
        lineas = []
        for bloque in info.get("blocks", []):
            if bloque.get("type") != 0:
                continue
            for linea in bloque.get("lines", []):
                texto = "".join(span["text"] for span in linea["spans"])
                if not texto.strip():
                    continue
                primer_span = linea["spans"][0]
                lineas.append({
                    "bbox": fitz.Rect(linea["bbox"]),
                    "texto": texto,
                    "size": primer_span["size"],
                    "color": primer_span["color"],
                    "font": primer_span.get("font", ""),
                    "origen": primer_span.get("origin"),  # punto EXACTO de la linea base original
                })
        lineas.sort(key=lambda l: l["bbox"].y0)
        return lineas

    # IMPORTANTE: este numero decide cuando dos lineas pegadas se consideran
    # "el mismo parrafo" vs "parrafos distintos". Se ajusto usando documentos
    # reales: un espacio normal ENTRE lineas de un mismo parrafo es muy chico
    # (2-3 puntos); el espacio ENTRE parrafos distintos suele ser bastante
    # mayor (8+ puntos). 0.5 veces la altura de la linea separa bien ambos casos
    # en la mayoria de documentos (Word, Canva, InDesign).
    # IMPORTANTE: estos ajustes deciden cuando dos lineas pegadas se consideran
    # "el mismo parrafo" vs "parrafos distintos".
    #
    # Aprendizaje real (con documentos reales del usuario): el ESPACIADO entre
    # lineas casi nunca sirve para detectar el fin de un parrafo, porque muchos
    # documentos (Word, InDesign) usan el MISMO interlineado entre parrafos que
    # dentro de un parrafo (sin renglon en blanco de por medio).
    #
    # La senal que SI funciona: en un parrafo normal, todas las lineas llegan
    # casi hasta el mismo margen derecho ("linea llena"), EXCEPTO la ULTIMA
    # linea del parrafo, que termina antes porque ahi se acaba el texto.
    # Por eso: si la linea anterior NO llego a su margen derecho tipico,
    # asumimos que ahi terminaba un parrafo, y la siguiente linea (aunque
    # tenga el mismo tamano/margen izquierdo) empieza uno nuevo.
    TOLERANCIA_MARGEN_IZQUIERDO = 40
    TOLERANCIA_MARGEN_DERECHO = 20
    MULTIPLICADOR_ESPACIO_MAXIMO = 1.8  # si el hueco es MUCHO mayor a una linea, sin duda es otro parrafo

    # Ancho minimo (en puntos) para que una linea pueda considerarse parte de
    # un PARRAFO que sigue en la siguiente linea. Evita el error de mezclar
    # etiquetas cortas sueltas (ej. "Terminado", "Pantalla" en una ficha
    # tecnica) que por casualidad comparten tamano/margen y estan cerca,
    # pero NO son continuacion la una de la otra.
    ANCHO_MINIMO_PARA_CONTINUAR = 120

    def lineas_son_compatibles(self, a, b):
        mismo_tamano = abs(a["size"] - b["size"]) < 1.0
        mismo_margen = abs(a["bbox"].x0 - b["bbox"].x0) < self.TOLERANCIA_MARGEN_IZQUIERDO
        return mismo_tamano and mismo_margen

    def combinar_lineas_en_parrafo(self, lineas_del_grupo):
        seleccionadas = sorted(lineas_del_grupo, key=lambda l: l["bbox"].y0)
        bbox_total = seleccionadas[0]["bbox"]
        for l in seleccionadas[1:]:
            bbox_total |= l["bbox"]
        return {
            "bbox": bbox_total,
            "texto": " ".join(l["texto"] for l in seleccionadas),
            "size": seleccionadas[0]["size"],
            "color": seleccionadas[0]["color"],
            "font": seleccionadas[0]["font"],
            "num_lineas": len(seleccionadas),
            "origen": seleccionadas[0]["origen"],  # solo se usa si num_lineas == 1
        }

    def obtener_todos_los_parrafos(self, pagina):
        """
        Recorre TODA la pagina de arriba a abajo y arma la lista de parrafos,
        uniendo lineas consecutivas mientras: tengan el mismo tamano/margen
        izquierdo, el espacio entre ellas sea normal, Y la linea anterior haya
        llegado hasta su margen derecho tipico (si no llego, ahi termino un parrafo).
        """
        lineas = self.obtener_lineas_de_pagina(pagina)
        if not lineas:
            return []

        grupos = [[lineas[0]]]
        ancho_tipico_grupo = lineas[0]["bbox"].x1

        for anterior, actual in zip(lineas, lineas[1:]):
            espacio = actual["bbox"].y0 - anterior["bbox"].y1
            espacio_normal = espacio < anterior["bbox"].height * self.MULTIPLICADOR_ESPACIO_MAXIMO
            linea_anterior_llego_al_margen = (
                ancho_tipico_grupo - anterior["bbox"].x1
            ) < self.TOLERANCIA_MARGEN_DERECHO
            # La linea anterior debe ser "larga" de verdad para confiar en que
            # es texto corrido (evita mezclar etiquetas cortas sueltas).
            linea_anterior_es_larga = anterior["bbox"].width >= self.ANCHO_MINIMO_PARA_CONTINUAR

            if (
                self.lineas_son_compatibles(anterior, actual)
                and espacio_normal
                and linea_anterior_llego_al_margen
                and linea_anterior_es_larga
            ):
                grupos[-1].append(actual)
                ancho_tipico_grupo = max(ancho_tipico_grupo, actual["bbox"].x1)
            else:
                grupos.append([actual])
                ancho_tipico_grupo = actual["bbox"].x1

        return [self.combinar_lineas_en_parrafo(grupo) for grupo in grupos]

    def encontrar_parrafo_en_punto(self, pagina, punto):
        """Encuentra, dentro de todos los parrafos de la pagina, el que contiene ese punto."""
        for parrafo in self.obtener_todos_los_parrafos(pagina):
            bbox = parrafo["bbox"]
            if bbox.x0 - 2 <= punto.x <= bbox.x1 + 2 and bbox.y0 - 2 <= punto.y <= bbox.y1 + 2:
                return parrafo
        return None

    def obtener_todas_las_imagenes(self, pagina):
        """Devuelve las imagenes de la pagina como diccionarios de objeto.

        Cada diccionario trae ademas de los campos de siempre ('bbox' y
        'xref') los nuevos del diseno: 'tipo' y 'movible'. El filtro lo
        hace `objetos.listar_imagenes`: se saltan las que no se pueden
        identificar (xref 0) y los FANTASMAS de 1x1 que deja
        `pagina.delete_image`.

        OJO (trampa 1): quien llame aqui despues de un cambio tiene que
        volver a pedir la pagina con `self.documento[numero_pagina]`.
        """
        return objetos.listar_imagenes(pagina)

    # Una pagina puede tener CIENTOS de formas vectoriales chiquitas (las
    # lineas de una grafica, por ejemplo). Solo nos interesan los RELLENOS
    # DE COLOR grandes (banners, fondos), no cada segmento de linea suelto.
    ANCHO_MINIMO_FORMA = 15
    ALTO_MINIMO_FORMA = 15

    def obtener_formas_de_color(self, pagina):
        """
        Devuelve los RECTANGULOS DE COLOR (rellenos solidos, sin contar lineas
        ni bordes) que sean lo bastante grandes como para ser un "banner" o
        "fondo" editable de verdad, con su color de relleno actual.
        """
        formas = []
        for dibujo in pagina.get_drawings():
            if dibujo.get("type") != "f" or dibujo.get("fill") is None:
                continue
            rect = fitz.Rect(dibujo["rect"])
            if rect.width >= self.ANCHO_MINIMO_FORMA and rect.height >= self.ALTO_MINIMO_FORMA:
                formas.append({"bbox": rect, "color": dibujo["fill"]})
        return formas

    def dibujar_cajas_de_texto(self, pixmap_base, parrafos, imagenes=None, formas=None):
        """
        Devuelve una COPIA del pixmap con un recuadro AZUL alrededor de cada
        parrafo de texto, VERDE alrededor de cada imagen, y NARANJA alrededor
        de cada forma/rectangulo de color grande (banners, fondos) - igual
        que el modo "Editar PDF" de Acrobat marca cada elemento seleccionable.
        """
        resultado = QPixmap(pixmap_base)
        pintor = QPainter(resultado)

        if formas:
            lapiz_forma = QPen(QColor(255, 127, 39))  # naranja
            lapiz_forma.setWidth(2)
            pintor.setPen(lapiz_forma)
            for forma in formas:
                bbox = forma["bbox"]
                rect_pixeles = QRect(
                    int(bbox.x0 * self.zoom), int(bbox.y0 * self.zoom),
                    int(bbox.width * self.zoom), int(bbox.height * self.zoom),
                )
                pintor.drawRect(rect_pixeles)

        lapiz_texto = QPen(QColor(30, 144, 255))  # azul
        lapiz_texto.setWidth(2)
        pintor.setPen(lapiz_texto)
        for parrafo in parrafos:
            bbox = parrafo["bbox"]
            rect_pixeles = QRect(
                int(bbox.x0 * self.zoom), int(bbox.y0 * self.zoom),
                int(bbox.width * self.zoom), int(bbox.height * self.zoom),
            )
            pintor.drawRect(rect_pixeles)

        if imagenes:
            lapiz_imagen = QPen(QColor(34, 177, 76))  # verde
            lapiz_imagen.setWidth(2)
            pintor.setPen(lapiz_imagen)
            for imagen in imagenes:
                bbox = imagen["bbox"]
                rect_pixeles = QRect(
                    int(bbox.x0 * self.zoom), int(bbox.y0 * self.zoom),
                    int(bbox.width * self.zoom), int(bbox.height * self.zoom),
                )
                pintor.drawRect(rect_pixeles)

        pintor.end()
        return resultado

    def dibujar_seleccion(self, pixmap_base, numero_pagina):
        """COPIA del pixmap con la seleccion de ESA pagina dibujada encima.

        Contorno punteado alrededor de cada objeto seleccionado, por
        ENCIMA de los recuadros de colores. Si hay UN solo objeto y se
        puede mover, ademas se dibujan sus 8 cuadritos (4 esquinas y 4
        lados) de 8x8 pixeles. Si no hay seleccion o la seleccion es de
        otra pagina, devuelve el pixmap tal cual.
        """
        if self.seleccion is None or self.seleccion["pagina"] != numero_pagina:
            return pixmap_base
        objetos_seleccion = self.seleccion["objetos"]
        if not objetos_seleccion:
            return pixmap_base

        resultado = QPixmap(pixmap_base)
        pintor = QPainter(resultado)
        lapiz = QPen(QColor(0, 0, 0))
        lapiz.setStyle(Qt.PenStyle.DashLine)
        lapiz.setWidth(2)
        pintor.setPen(lapiz)
        for objeto in objetos_seleccion:
            bbox = objeto["bbox"]
            rect_pixeles = QRect(
                int(bbox.x0 * self.zoom), int(bbox.y0 * self.zoom),
                int(bbox.width * self.zoom), int(bbox.height * self.zoom),
            )
            pintor.drawRect(rect_pixeles)

        # Los cuadritos van SOLO con un unico objeto movible (jalarlos
        # con el raton es la Tarea 4; aqui solo se dibujan).
        if len(objetos_seleccion) == 1 and objetos_seleccion[0].get("movible"):
            bbox = objetos_seleccion[0]["bbox"]
            self._dibujar_asas(
                pintor,
                QRect(
                    int(bbox.x0 * self.zoom), int(bbox.y0 * self.zoom),
                    int(bbox.width * self.zoom), int(bbox.height * self.zoom),
                ),
            )

        pintor.end()
        return resultado

    @staticmethod
    def _rects_de_asas(rect):
        """Los 8 rectangulos de 8x8 pixeles de las asas, con su nombre.

        Esquinas ("ni", "nd", "sd", "si") y lados ("n", "d", "s", "i"),
        cada uno centrado en su punto del contorno; el centro del
        rectangulo no es un asa. El mismo metodo sirve para DIBUJAR los
        cuadritos y para saber en que asa cayo el raton (Tarea 4), asi
        las dos cosas nunca se desincronizan.
        """
        x_izq = rect.left()
        x_med = rect.left() + rect.width() // 2
        x_der = rect.left() + rect.width()
        y_arr = rect.top()
        y_med = rect.top() + rect.height() // 2
        y_aba = rect.top() + rect.height()
        puntos = {
            "ni": (x_izq, y_arr),
            "n": (x_med, y_arr),
            "nd": (x_der, y_arr),
            "i": (x_izq, y_med),
            "d": (x_der, y_med),
            "si": (x_izq, y_aba),
            "s": (x_med, y_aba),
            "sd": (x_der, y_aba),
        }
        return {
            nombre: QRect(x - 4, y - 4, 8, 8)
            for nombre, (x, y) in puntos.items()
        }

    @staticmethod
    def _dibujar_asas(pintor, rect):
        """Los 8 cuadritos de 8x8 pixeles centrados en esquinas y lados."""
        pintor.setPen(QPen(QColor(0, 0, 0)))
        pintor.setBrush(QColor(255, 255, 255))
        for rect_asa in EditorPDF._rects_de_asas(rect).values():
            pintor.drawRect(rect_asa)

    def alternar_cajas_de_texto(self, activar):
        """
        Se llama cuando el usuario elige (o deja de elegir) la herramienta
        "Editar contenido (texto e imagenes)". Si se activa, dibuja
        automaticamente un recuadro azul sobre cada parrafo de texto, uno
        verde sobre cada imagen, y uno naranja sobre cada forma/banner de
        color, en todas las paginas visibles. Si se desactiva, regresa las
        paginas a su vista normal.
        """
        if self.documento is None:
            return
        for numero, etiqueta in enumerate(self.etiquetas_paginas):
            if etiqueta is None or etiqueta.pixmap_limpio is None:
                continue
            if activar:
                pagina = self.documento[numero]
                parrafos = self.obtener_todos_los_parrafos(pagina)
                imagenes = self.obtener_todas_las_imagenes(pagina)
                formas = self.obtener_formas_de_color(pagina)
                pixmap = self.dibujar_cajas_de_texto(
                    etiqueta.pixmap_limpio, parrafos, imagenes, formas
                )
                # La seleccion (si es de ESTA pagina) se dibuja encima
                etiqueta.setPixmap(self.dibujar_seleccion(pixmap, numero))
            else:
                # Se apaga tambien el cursor de mover/redimensionar
                # (Tarea 4) que la etiqueta pudo haber dejado puesto.
                etiqueta.unsetCursor()
                etiqueta.setPixmap(etiqueta.pixmap_limpio)

    def muestrear_color_de_fondo(self, pagina, bbox):
        """
        En vez de asumir que el fondo detras del texto siempre es blanco
        (que rompia titulos con fondo de color, como banners azules),
        tomamos una "foto" chiquita justo a los lados del texto y leemos
        de que color es el fondo ahi de verdad.
        """
        try:
            margen = 6
            clip = fitz.Rect(
                max(0, bbox.x0 - margen), bbox.y0,
                min(pagina.rect.width, bbox.x1 + margen), bbox.y1,
            )
            if clip.width <= 0 or clip.height <= 0:
                return (1, 1, 1)
            pix = pagina.get_pixmap(clip=clip, matrix=fitz.Matrix(2, 2))
            y_medio = max(0, min(pix.height - 1, pix.height // 2))
            color_izquierda = pix.pixel(1, y_medio)
            color_derecha = pix.pixel(max(0, pix.width - 2), y_medio)

            # Nos quedamos con el que este MAS LEJOS de blanco puro, porque
            # si uno de los dos lados cayo fuera del banner/fondo de color
            # (por accidente) va a salir blanco y no nos sirve.
            def distancia_a_blanco(c):
                return sum(255 - v for v in c[:3])

            elegido = color_izquierda if distancia_a_blanco(color_izquierda) >= distancia_a_blanco(color_derecha) else color_derecha
            return tuple(v / 255 for v in elegido[:3])
        except Exception:
            return (1, 1, 1)  # si algo falla, blanco es el valor seguro de siempre

    def calcular_espacio_disponible_vertical(self, pagina, bbox_objetivo):
        """
        Mide cuanto espacio libre hay ARRIBA y ABAJO de un bbox, antes de
        chocar con la linea de texto mas cercana en esa direccion (que no
        sea parte del propio parrafo). Sirve para nunca invadir texto vecino
        al agregar margen de seguridad.
        """
        espacio_arriba = None
        espacio_abajo = None
        for linea in self.obtener_lineas_de_pagina(pagina):
            b = linea["bbox"]
            if b.y1 <= bbox_objetivo.y0 + 0.5:
                hueco = bbox_objetivo.y0 - b.y1
                if espacio_arriba is None or hueco < espacio_arriba:
                    espacio_arriba = hueco
            elif b.y0 >= bbox_objetivo.y1 - 0.5:
                hueco = b.y0 - bbox_objetivo.y1
                if espacio_abajo is None or hueco < espacio_abajo:
                    espacio_abajo = hueco
        return espacio_arriba, espacio_abajo

    def editar_contenido_en_punto(self, numero_pagina, pagina, rect_pdf):
        """
        ARRASTRE (no un clic) con la herramienta "Editar contenido":
        decide si el centro del recuadro cayo sobre una IMAGEN, un
        PARRAFO DE TEXTO, o una FORMA/BANNER DE COLOR, y manda a la
        funcion correspondiente. Asi el usuario no tiene que elegir un
        modo distinto para cada cosa, como en Acrobat.

        Los CLICS ya no pasan por aqui: van a `clic_en_contenido`
        (Tarea 3), que selecciona en vez de abrir el menu. Por lo mismo,
        si el arrastre no cae sobre nada aqui ya NO se avisa: el aviso
        "No se encontro nada editable ahi" es solo con doble clic.
        """
        punto = rect_pdf.tl + (rect_pdf.br - rect_pdf.tl) * 0.5

        for imagen in self.obtener_todas_las_imagenes(pagina):
            if imagen["bbox"].contains(punto):
                self.editar_imagen(pagina, imagen)
                return

        parrafo = self.encontrar_parrafo_en_punto(pagina, punto)
        if parrafo is not None:
            self.editar_parrafo_encontrado(numero_pagina, pagina, parrafo)
            return

        for forma in self.obtener_formas_de_color(pagina):
            if forma["bbox"].contains(punto):
                self.editar_forma(pagina, forma)
                return

        # Nada editable en el centro del arrastre: sin aviso (el aviso
        # "No se encontro nada editable" ahora es solo con doble clic).

    def editar_forma(self, pagina, forma):
        """
        Cambia el color de relleno de una forma/banner, PRESERVANDO cualquier
        texto que estuviera dibujado encima (se guarda antes de borrar, y se
        vuelve a escribir despues, en su mismo lugar exacto).
        """
        bbox = forma["bbox"]
        color_actual = QColor(*[int(c * 255) for c in forma["color"]])

        color_nuevo = QColorDialog.getColor(color_actual, self, "Elige el nuevo color de la forma")
        if not color_nuevo.isValid():
            return

        # Tarea 3 del diseno: registrar ANTES de tocar el PDF; si el
        # cambio falla despues de aplicarse, se revierte el documento.
        self.registrar_cambio("Cambiar color de forma")
        try:
            # Guardamos cualquier texto que este ENCIMA de esta forma, para
            # poder volver a escribirlo despues (si no, se perderia).
            texto_encima = [
                linea for linea in self.obtener_lineas_de_pagina(pagina)
                if bbox.intersects(linea["bbox"])
            ]

            color_normalizado = (color_nuevo.redF(), color_nuevo.greenF(), color_nuevo.blueF())
            pagina.add_redact_annot(bbox, fill=color_normalizado)
            pagina.apply_redactions()
            pagina.clean_contents()  # evita referencias colgando tras editar

            for linea in texto_encima:
                codigo_color = linea["color"]
                color_texto = (
                    ((codigo_color >> 16) & 255) / 255,
                    ((codigo_color >> 8) & 255) / 255,
                    (codigo_color & 255) / 255,
                )
                nombre_fuente = linea["font"].lower()
                if "bold" in nombre_fuente and ("italic" in nombre_fuente or "oblique" in nombre_fuente):
                    fuente = "hebi"
                elif "bold" in nombre_fuente:
                    fuente = "hebo"
                elif "italic" in nombre_fuente or "oblique" in nombre_fuente:
                    fuente = "heit"
                else:
                    fuente = "helv"
                pagina.insert_text(
                    linea["origen"], linea["texto"], fontsize=linea["size"],
                    fontname=fuente, color=color_texto,
                )
        except Exception as error:
            # el fallo pudo ocurrir DESPUES de aplicar la redaccion: el
            # documento quedo a medias, asi que se revierte el cambio
            # registrado y se vacia el rehacer (ese cambio nunca existio)
            self._revertir_cambio_fallido()
            QMessageBox.critical(self, "Error al cambiar el color", str(error))

    def editar_parrafo_encontrado(self, numero_pagina, pagina, parrafo):
        """
        Abre el cuadro editable EN LINEA sobre un parrafo YA detectado (la
        busqueda del parrafo la hace editar_contenido_en_punto o el clic
        en otro parrafo): un EditorTextoInline encima del parrafo (hijo
        de su EtiquetaPDF, con la geometria del parrafo multiplicada por
        el zoom) y una BarraFormato NUEVA debajo de la barra principal.
        El fondo del cuadro es OPACO y del color real de la pagina (no se
        ve el texto original debajo); el cuadro no tiene scrollbars y
        crece hacia abajo conforme se escribe, hasta el espacio libre
        debajo del parrafo. El texto del PDF se escribe recien cuando el
        usuario da ACEPTAR; mientras tanto, el documento sigue intacto.
        """
        # Un solo editor a la vez: si ya habia una edicion abierta, se
        # cierra primero (sin tocar el documento).
        self.cancelar_edicion_texto()

        etiqueta = self.etiquetas_paginas[numero_pagina]
        if etiqueta is None:
            return  # esta pagina tuvo un error al dibujarse originalmente

        bbox = parrafo["bbox"]

        # El editor crece entre la altura del parrafo original y el
        # espacio libre debajo (si no hay texto despues, hasta el borde
        # inferior de la pagina), todo en pixeles del visor.
        _, espacio_abajo = self.calcular_espacio_disponible_vertical(pagina, bbox)
        if espacio_abajo is None:
            espacio_abajo = max(0.0, pagina.rect.height - bbox.y1)
        altura_minima = bbox.height * self.zoom
        altura_maxima = altura_minima + espacio_abajo * self.zoom

        # --- Cuadro editable encima del parrafo (hijo de su EtiquetaPDF) ---
        editor = EditorTextoInline(etiqueta)
        editor.setGeometry(
            int(bbox.x0 * self.zoom),
            int(bbox.y0 * self.zoom),
            max(1, int(bbox.width * self.zoom)),
            max(1, int(altura_minima)),
        )
        editor.setPlainText(parrafo["texto"])

        # Fondo OPACO con el color real de la pagina medido a los lados
        # del parrafo (para que no se vea el texto original debajo).
        color_fondo = self.muestrear_color_de_fondo(pagina, bbox)
        editor.pintar_fondo(tuple(int(c * 255) for c in color_fondo))

        # Formato inicial del texto: la PRIMERA tipografia disponible (la
        # fuente original del PDF no se conserva, ver diseno), el tamano
        # del parrafo convertido a puntos del editor, el color del texto,
        # y negrita/cursiva segun la fuente original.
        disponibles = tipografias_disponibles(CARPETA_FUENTES_WINDOWS)
        familia_inicial = disponibles[0] if disponibles else "Arial"
        codigo_color = parrafo["color"]
        color_texto = QColor(
            (codigo_color >> 16) & 255, (codigo_color >> 8) & 255, codigo_color & 255,
        )
        nombre_fuente = parrafo["font"].lower()
        formato_inicial = QTextCharFormat()
        formato_inicial.setFontFamilies([familia_inicial])
        formato_inicial.setFontPointSize(
            tamano_pdf_a_editor(parrafo["size"], self.zoom, self._dpi_logica())
        )
        formato_inicial.setFontWeight(
            QFont.Weight.Bold if "bold" in nombre_fuente else QFont.Weight.Normal
        )
        formato_inicial.setFontItalic(
            "italic" in nombre_fuente or "oblique" in nombre_fuente
        )
        formato_inicial.setForeground(color_texto)
        cursor = editor.textCursor()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.setCharFormat(formato_inicial)

        editor.aceptado.connect(self.aceptar_edicion_texto)
        editor.cancelado.connect(self.cancelar_edicion_texto)
        # El editor crece hacia abajo cuando el texto crece (sin scrollbars)
        editor.document().documentLayout().documentSizeChanged.connect(
            self._ajustar_altura_editor
        )
        self.editor_texto_inline = editor
        self.barra_formato = None
        self.parrafo_editando = {
            "pagina": numero_pagina,
            "bbox": bbox,
            "altura_minima": altura_minima,
            "altura_maxima": altura_maxima,
        }
        self._ajustar_altura_editor()
        editor.show()
        editor.setFocus()

        # --- Barra de formato NUEVA, debajo de la barra principal ---
        barra = BarraFormato(editor, zoom=self.zoom, dpi_logica=self._dpi_logica())
        barra.aceptar.connect(self.aceptar_edicion_texto)
        barra.cancelar.connect(self.cancelar_edicion_texto)
        self.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, barra)

        self.barra_formato = barra

        # Regla 6 del diseno: mientras esta edicion este abierta,
        # Deshacer y Rehacer del documento quedan deshabilitados.
        self.actualizar_acciones_editar()

    def _ajustar_altura_editor(self):
        """Hace crecer el editor hacia abajo conforme crece el texto.

        La altura queda limitada por calcular_altura_editor entre la del
        parrafo original (minima) y el parrafo mas el espacio libre
        debajo (maxima), todo ya en pixeles del visor. Solo cambia la
        altura; la posicion y el ancho se quedan iguales.
        """
        if self.editor_texto_inline is None or self.parrafo_editando is None:
            return
        editor = self.editor_texto_inline
        altura_contenido = editor.document().size().height()
        altura = calcular_altura_editor(
            altura_contenido,
            self.parrafo_editando["altura_minima"],
            self.parrafo_editando["altura_maxima"],
        )
        geometria = editor.geometry()
        editor.setGeometry(
            geometria.x(), geometria.y(), geometria.width(), int(altura)
        )

    def _dpi_logica(self):
        """DPI logico de la pantalla (96 si no hay pantalla, por ejemplo en pruebas)."""
        pantalla = QApplication.primaryScreen()
        if pantalla is not None:
            return float(pantalla.logicalDotsPerInch())
        return 96.0

    def aceptar_edicion_texto(self):
        """Escribe el texto del editor en el PDF (si cabe) y cierra la edicion.

        Devuelve True si escribio y cerro; False si no cabio (o hubo un
        error) y la edicion sigue abierta. El rectangulo del PDF usa la
        ALTURA FINAL del editor (que pudo crecer hacia abajo) convertida
        a puntos PDF; el ancho es el del parrafo original.
        """
        if self.editor_texto_inline is None or self.parrafo_editando is None:
            return False
        if self.documento is None:
            self.cancelar_edicion_texto()
            return False

        numero_pagina = self.parrafo_editando["pagina"]
        pagina = self.documento[numero_pagina]
        bbox = self.parrafo_editando["bbox"]

        # El editor puede haber crecido hacia abajo: su altura final en
        # pixeles, convertida a puntos PDF (1 punto PDF = zoom pixeles
        # en el visor), es la del rectangulo donde se escribe el texto.
        altura_editor_px = self.editor_texto_inline.geometry().height()
        rect_destino = fitz.Rect(
            bbox.x0, bbox.y0, bbox.x1, bbox.y0 + altura_editor_px / self.zoom
        )

        # Fragmentos del editor -> HTML, con los tamanos ya en puntos PDF
        fragmentos = documento_a_fragmentos(
            self.editor_texto_inline.document(), self.zoom, self._dpi_logica()
        )
        html = fragmentos_a_html(fragmentos)

        # CSS con las fuentes de Windows; si la carpeta no existe (por
        # ejemplo en Linux), se deja sin CSS y MuPDF usa sus fuentes de
        # respaldo: el programa nunca truena por una fuente faltante.
        css = ""
        archivo = None
        if os.path.isdir(CARPETA_FUENTES_WINDOWS):
            css = css_tipografias(CARPETA_FUENTES_WINDOWS)
            archivo = fitz.Archive(CARPETA_FUENTES_WINDOWS)

        # PRIMERO probamos si cabe, en un documento temporal descartable,
        # SIN tocar el documento real. Solo avisa cuando ya NO queda
        # espacio libre debajo para crecer mas.
        # Tarea 3 del diseno: el cambio "Editar texto" se registra antes
        # de tocar el PDF; si no cabe o falla, la copia se descarta
        # (regla 4) y el editor sigue abierto.
        self.registrar_cambio("Editar texto")
        if not cabe_texto_con_formato(rect_destino, html, css, archivo):
            self.historial.descartar_ultimo()
            self.actualizar_acciones_editar()
            QMessageBox.warning(
                self, "El texto no cabe en el cuadro",
                "El texto no cabe ni usando todo el espacio libre debajo "
                "del parrafo. Reduce el tamano de letra (en la barra de "
                "formato) o divide el texto, y vuelve a intentar.\n\n"
                "No se modifico el documento (tu texto original sigue "
                "intacto) y el editor sigue abierto.",
            )
            return False

        color_de_fondo = self.muestrear_color_de_fondo(pagina, bbox)
        try:
            # Tapamos el parrafo original con su color de fondo real...
            pagina.add_redact_annot(bbox, fill=color_de_fondo)
            pagina.apply_redactions()
            pagina.clean_contents()  # evita referencias colgando tras editar
            # ...y escribimos el HTML con formato mixto en ese lugar,
            # con la altura en que quedo el editor.
            insertar_texto_con_formato(pagina, rect_destino, html, css, archivo)
        except Exception as error:
            # la operacion fallo DESPUES de tocar el PDF (redaccion ya
            # aplicada): el documento pudo quedar a medias, asi que se
            # revierte el cambio registrado y se vacia el rehacer (ese
            # cambio nunca existio)
            self._revertir_cambio_fallido()
            QMessageBox.critical(self, "Error al escribir el texto", str(error))
            return False

        self.cerrar_edicion_texto()
        self.redibujar_pagina_individual(numero_pagina)
        self.refrescar_recuadros_pagina(numero_pagina)
        return True

    def cancelar_edicion_texto(self):
        """Cierra el editor y la barra de formato SIN tocar el documento."""
        self.cerrar_edicion_texto()

    def cerrar_edicion_texto(self):
        """Quita la barra de formato y destruye el editor activo (si hay uno)."""
        if self.barra_formato is not None:
            self.removeToolBar(self.barra_formato)
            self.barra_formato.deleteLater()
            self.barra_formato = None
        if self.editor_texto_inline is not None:
            self.editor_texto_inline.deleteLater()
            self.editor_texto_inline = None
        self.parrafo_editando = None
        # Ya no hay edicion en linea: vuelven a poder usarse Deshacer y
        # Rehacer del documento (regla 6 del diseno).
        self.actualizar_acciones_editar()

    def editar_imagen(self, pagina, imagen):
        """Muestra opciones para reemplazar o eliminar una imagen detectada."""
        opciones = QMessageBox(self)
        opciones.setWindowTitle("Editar imagen")
        opciones.setText("¿Que quieres hacer con esta imagen?")
        opciones.addButton("Reemplazar imagen...", QMessageBox.ActionRole)
        opciones.addButton("Eliminar imagen", QMessageBox.DestructiveRole)
        opciones.addButton("Cancelar", QMessageBox.RejectRole)
        opciones.exec()

        # IMPORTANTE: comparamos por TEXTO del boton, no por identidad del
        # objeto ("es este boton") - en PySide6, comparar identidad de un
        # boton contra lo que devuelve clickedButton() puede fallar de forma
        # silenciosa y hacer que no se ejecute nada al hacer clic.
        boton_presionado = opciones.clickedButton()
        texto_boton = boton_presionado.text() if boton_presionado else ""

        try:
            if texto_boton == "Reemplazar imagen...":
                ruta_nueva, _ = QFileDialog.getOpenFileName(
                    self, "Selecciona la imagen nueva", "",
                    "Imagenes (*.png *.jpg *.jpeg)"
                )
                if not ruta_nueva:
                    return

                bbox = imagen["bbox"]
                dialogo_posicion = DialogoPosicionarImagen(
                    bbox.x0, bbox.y0, bbox.width, bbox.height, parent=self
                )
                if dialogo_posicion.exec() != QDialog.Accepted:
                    return
                datos = dialogo_posicion.obtener_valores()

                # Tarea 3 del diseno: el usuario ya decidio y no cancelo
                # nada; se registra la copia ANTES de tocar el PDF. Si la
                # operacion falla despues de borrar la imagen vieja, se
                # revierte el documento completo (regla 4).
                self.registrar_cambio("Reemplazar imagen")
                try:
                    # Borramos la imagen vieja de una vez (haya elegido clic o numeros)
                    objetos.borrar_objeto(pagina, imagen)

                    if datos["usar_clic"]:
                        self.accion_pendiente_por_clic = lambda num_pag, punto: self.colocar_imagen_en_punto(
                            num_pag, punto, ruta_nueva, datos["ancho"], datos["alto"], datos["mantener_proporcion"]
                        )
                        self.statusBar().showMessage(
                            "Ahora da clic en la pagina donde quieras la esquina "
                            "superior izquierda de la imagen nueva..."
                        )
                        return

                    nuevo_rect = fitz.Rect(
                        datos["x"], datos["y"],
                        datos["x"] + datos["ancho"], datos["y"] + datos["alto"],
                    )
                    pagina.insert_image(
                        nuevo_rect, filename=ruta_nueva,
                        keep_proportion=datos["mantener_proporcion"],
                    )
                except Exception:
                    # el fallo ocurrio DESPUES de borrar la imagen vieja
                    # (el documento quedo sin ella): se revierte el cambio
                    # registrado y se vacia el rehacer antes de re-lanzar
                    self._revertir_cambio_fallido()
                    raise
            elif texto_boton == "Eliminar imagen":
                respuesta = QMessageBox.question(self, "Confirmar", "¿Eliminar esta imagen del documento?")
                if respuesta != QMessageBox.Yes:
                    return
                # Tarea 3 del diseno: copia registrada antes del borrado;
                # si el borrado falla a medias, se revierte el documento
                # (regla 4).
                self.registrar_cambio("Eliminar imagen")
                try:
                    objetos.borrar_objeto(pagina, imagen)
                except Exception:
                    # el borrado pudo quedar a medias: se revierte el
                    # cambio registrado y se vacia el rehacer
                    self._revertir_cambio_fallido()
                    raise
            else:
                return  # Cancelar
        except Exception as error:
            QMessageBox.critical(self, "Error al editar la imagen", str(error))

    def colocar_imagen_en_punto(self, numero_pagina, punto, ruta, ancho, alto, mantener_proporcion):
        """Coloca una imagen ya elegida en el punto donde el usuario dio clic (esquina superior izquierda)."""
        if self.documento is None:
            return
        pagina = self.documento[numero_pagina]
        nuevo_rect = fitz.Rect(punto.x, punto.y, punto.x + ancho, punto.y + alto)
        try:
            pagina.insert_image(nuevo_rect, filename=ruta, keep_proportion=mantener_proporcion)
            self.redibujar_pagina_individual(numero_pagina)
            if self.combo_herramienta.currentText() == "Editar contenido (texto e imagenes)":
                parrafos = self.obtener_todos_los_parrafos(pagina)
                imagenes = self.obtener_todas_las_imagenes(pagina)
                formas = self.obtener_formas_de_color(pagina)
                etiqueta = self.etiquetas_paginas[numero_pagina]
                if etiqueta is not None and etiqueta.pixmap_limpio is not None:
                    etiqueta.setPixmap(self.dibujar_cajas_de_texto(etiqueta.pixmap_limpio, parrafos, imagenes, formas))
        except Exception as error:
            QMessageBox.critical(self, "Error al colocar la imagen", str(error))

    def rotar_pagina(self):
        if self.documento is None:
            return
        self.registrar_cambio("Rotar pagina")
        pagina = self.documento[self.pagina_actual]
        pagina.set_rotation((pagina.rotation + 90) % 360)
        self.dibujar_todas_las_paginas()
        self.ir_a_pagina(self.pagina_actual)

    def eliminar_pagina(self):
        if self.documento is None:
            return
        if len(self.documento) == 1:
            QMessageBox.warning(self, "Aviso", "No puedes eliminar la unica pagina del documento.")
            return
        respuesta = QMessageBox.question(
            self, "Confirmar", f"¿Eliminar la pagina {self.pagina_actual + 1}?"
        )
        if respuesta == QMessageBox.Yes:
            # Tarea 3 del diseno: registrar despues de confirmar, antes
            # de borrar (si el usuario cancela, no queda copia de mas).
            self.registrar_cambio("Eliminar pagina")
            self.documento.delete_page(self.pagina_actual)
            self.dibujar_todas_las_paginas()
            self.ir_a_pagina(self.pagina_actual)

    def insertar_pagina_blanco(self):
        if self.documento is None:
            return
        self.registrar_cambio("Insertar pagina")
        self.documento.new_page(pno=self.pagina_actual + 1)
        self.pagina_actual += 1
        self.dibujar_todas_las_paginas()
        self.ir_a_pagina(self.pagina_actual)

    def reordenar_paginas(self):
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        if len(self.documento) < 2:
            QMessageBox.information(self, "Aviso", "Necesitas al menos 2 paginas para reordenar.")
            return

        dialogo = DialogoReordenarPaginas(self.documento, parent=self)
        if dialogo.exec() == QDialog.Accepted:
            nuevo_orden = dialogo.obtener_nuevo_orden()
            # Tarea 3 del diseno: el usuario acepto el nuevo orden; se
            # registra la copia ANTES de reconstruir el documento.
            self.registrar_cambio("Reordenar paginas")
            try:
                # Document.select() reconstruye el documento dejando SOLO las
                # paginas de esa lista, y EN ESE ORDEN. Como pasamos todas las
                # paginas (solo que revueltas), el resultado es "reordenar".
                self.documento.select(nuevo_orden)
                self.pagina_actual = 0
                self.dibujar_todas_las_paginas()
                self.ir_a_pagina(0)
                QMessageBox.information(self, "Listo", "Orden aplicado. Recuerda usar 'Guardar como' para conservarlo.")
            except Exception as error:
                # select() pudo dejar el documento a medias: se revierte
                # el cambio registrado y se vacia el rehacer (ese cambio
                # nunca existio)
                self._revertir_cambio_fallido()
                QMessageBox.critical(self, "Error al reordenar", str(error))

    # ---------------------------------------------------------------
    # GUARDAR / EXPORTAR / COMPRIMIR (sin cambios respecto a la version anterior)
    # ---------------------------------------------------------------

    def guardar_como(self):
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        # Guardar mientras hay una edicion en linea pendiente la cancela
        # (el texto no aceptado no se escribe en el PDF).
        self.cancelar_edicion_texto()
        # Marcas de redaccion sin aplicar (DISENO_REDACCION.md, Tarea 2)
        if not self._confirmar_redacciones_antes_de_guardar():
            return
        # Firmas digitales que se invalidan (DISENO_FIRMA_CERTIFICADO.md)
        if not self._confirmar_guardar_con_firmas():
            return
        ruta_destino, _ = QFileDialog.getSaveFileName(self, "Guardar como", "", "Archivos PDF (*.pdf)")
        if not ruta_destino:
            return
        if not ruta_destino.lower().endswith(".pdf"):
            ruta_destino += ".pdf"
        try:
            self.documento.save(ruta_destino, deflate=True, garbage=3)
            QMessageBox.information(self, "Listo", f"Guardado en:\n{ruta_destino}")
        except Exception as error:
            QMessageBox.critical(self, "Error al guardar", str(error))

    def guardar(self):
        """Sobreescribe el archivo original con los cambios actuales."""
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        # Guardar mientras hay una edicion en linea pendiente la cancela
        # (el texto no aceptado no se escribe en el PDF).
        self.cancelar_edicion_texto()
        if not self.ruta_actual:
            # Si el PDF no vino de un archivo en disco (poco probable aqui), usamos "Guardar como"
            self.guardar_como()
            return
        # Marcas de redaccion sin aplicar (DISENO_REDACCION.md, Tarea 2)
        if not self._confirmar_redacciones_antes_de_guardar():
            return
        # Firmas digitales que se invalidan (DISENO_FIRMA_CERTIFICADO.md)
        if not self._confirmar_guardar_con_firmas():
            return
        try:
            carpeta = os.path.dirname(self.ruta_actual) or "."
            # PyMuPDF no permite guardar en el MISMO archivo que ya esta abierto para lectura,
            # asi que guardamos primero en un archivo temporal en la misma carpeta...
            descriptor, ruta_temporal = tempfile.mkstemp(suffix=".pdf", dir=carpeta)
            os.close(descriptor)
            self.documento.save(ruta_temporal, deflate=True, garbage=3)
            self.documento.close()
            # ...y luego reemplazamos el original por ese temporal.
            os.replace(ruta_temporal, self.ruta_actual)
            # Volvemos a abrir el archivo ya guardado para seguir trabajando sobre el
            self.documento = fitz.open(self.ruta_actual)
            self.dibujar_todas_las_paginas()
            self.ir_a_pagina(min(self.pagina_actual, len(self.documento) - 1))
            self.statusBar().showMessage(f"Guardado: {self.ruta_actual}", 5000)
        except Exception as error:
            QMessageBox.critical(self, "Error al guardar", str(error))

    def cerrar_documento(self):
        """Cierra el PDF actual sin guardar (pide confirmacion) y deja la ventana vacia."""
        if self.documento is None:
            return
        respuesta = QMessageBox.question(
            self, "Cerrar documento",
            "¿Cerrar el documento actual? Si tienes cambios sin guardar, se perderan."
        )
        if respuesta != QMessageBox.Yes:
            return

        # Ya se confirmo el cierre: si habia una edicion en linea, se
        # descarta su texto pendiente y se quita la barra de formato.
        self.cancelar_edicion_texto()

        self.documento.close()
        self.documento = None
        self.ruta_actual = None
        self.pagina_actual = 0
        self.documento_protegido = False
        # Cerrar el documento vacia el historial (regla 2 del diseno)
        self.historial.vaciar()
        self.dibujar_todas_las_paginas()  # como documento es None, esto deja el panel vacio

        # Sin documento no hay campos que mostrar: el panel se vacia
        # y se oculta (Tarea 4 del diseno)
        self._recargar_panel_formularios()
        self._mostrar_panel_formularios(False)

        etiqueta_vacia = QLabel("Abre un PDF con el menu Archivo -> Abrir PDF")
        etiqueta_vacia.setAlignment(Qt.AlignCenter)
        self.layout_paginas.addWidget(etiqueta_vacia)

        self.setWindowTitle("Mi Adobe PDF")
        self.actualizar_indicador_pagina()
        self.actualizar_acciones_editar()

    def convertir_a_word(self):
        """Convierte el PDF actual (con los cambios que tengas hechos) a un archivo Word (.docx)."""
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return

        ruta_destino, _ = QFileDialog.getSaveFileName(
            self, "Guardar como Word", "", "Documentos Word (*.docx)"
        )
        if not ruta_destino:
            return
        if not ruta_destino.lower().endswith(".docx"):
            ruta_destino += ".docx"

        try:
            from pdf2docx import Converter
        except ImportError:
            QMessageBox.critical(
                self, "Falta una libreria",
                "Falta instalar 'pdf2docx'. En tu terminal (con el venv activado) ejecuta:\n\n"
                "pip install -r requirements.txt"
            )
            return

        ruta_temporal = None
        try:
            self.statusBar().showMessage("Convirtiendo a Word, espera un momento...")
            QApplication.processEvents()  # refresca la ventana para que se vea el mensaje antes de la espera

            # pdf2docx necesita un ARCHIVO en disco como entrada, asi que primero
            # guardamos el documento actual (con tus anotaciones/cambios) en un PDF temporal.
            carpeta_temporal = tempfile.gettempdir()
            descriptor, ruta_temporal = tempfile.mkstemp(suffix=".pdf", dir=carpeta_temporal)
            os.close(descriptor)
            self.documento.save(ruta_temporal)

            convertidor = Converter(ruta_temporal)
            convertidor.convert(ruta_destino)
            convertidor.close()

            self.statusBar().showMessage("Conversion terminada.", 5000)
            QMessageBox.information(
                self, "Listo",
                f"Word guardado en:\n{ruta_destino}\n\n"
                "Nota: en documentos con diseños complicados (tablas raras, columnas, "
                "PDFs escaneados sin texto real) el formato puede no quedar identico."
            )
        except Exception as error:
            self.statusBar().clearMessage()
            QMessageBox.critical(self, "Error al convertir", str(error))
        finally:
            if ruta_temporal and os.path.exists(ruta_temporal):
                os.remove(ruta_temporal)

    def exportar_tablas_a_excel(self):
        """Guarda las tablas del PDF actual (con sus cambios) en un .xlsx (DISENO_EXCEL.md, Tarea 2).

        Primero busca las tablas: si no hay ninguna avisa y no pregunta
        donde guardar. Despues pide la ruta (agrega `.xlsx` si falta) y
        dice cuantas tablas guardo.
        """
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        self.statusBar().showMessage("Buscando tablas, espera un momento...")
        QApplication.processEvents()
        try:
            tablas = tablas_excel.tablas_del_documento(self.documento)
        except Exception as error:
            self.statusBar().clearMessage()
            QMessageBox.critical(self, "No se pudieron leer las tablas", str(error))
            return
        self.statusBar().clearMessage()
        if not tablas:
            QMessageBox.information(
                self, "Sin tablas",
                "No se encontraron tablas en este PDF.\n\n"
                "Solo se reconocen tablas con texto real; si el PDF es "
                "escaneado, primero usa Archivo -> Hacer PDF buscable (OCR). "
                "Las tablas sin ninguna linea pueden no reconocerse.",
            )
            return

        ruta_destino, _ = QFileDialog.getSaveFileName(
            self, "Guardar tablas en Excel", "", "Libros de Excel (*.xlsx)"
        )
        if not ruta_destino:
            return
        if not ruta_destino.lower().endswith(".xlsx"):
            ruta_destino += ".xlsx"
        try:
            tablas_excel.guardar_tablas_en_excel(tablas, ruta_destino)
        except Exception as error:
            QMessageBox.critical(self, "No se pudo guardar el Excel", str(error))
            return
        cuantas = "1 tabla" if len(tablas) == 1 else f"{len(tablas)} tablas"
        self.statusBar().showMessage(f"Se guardaron {cuantas} en Excel.", 5000)
        QMessageBox.information(
            self, "Listo",
            f"Se guardaron {cuantas} (una hoja por tabla) en:\n{ruta_destino}",
        )

    def hacer_ocr(self):
        """
        Le agrega al PDF una capa de texto invisible (reconocido por OCR) sobre
        las paginas que sean solo imagen (escaneadas), para que ese texto se
        pueda seleccionar, copiar y buscar. Las paginas que YA tengan texto
        se dejan intactas (no se tocan ni se re-escanean).
        """
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        ruta_destino, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF con OCR como", "", "Archivos PDF (*.pdf)"
        )
        if not ruta_destino:
            return
        if not ruta_destino.lower().endswith(".pdf"):
            ruta_destino += ".pdf"

        ruta_pdf_temporal = None
        try:
            import ocrmypdf

            descriptor, ruta_pdf_temporal = tempfile.mkstemp(suffix=".pdf")
            os.close(descriptor)
            self.documento.save(ruta_pdf_temporal)

            self.statusBar().showMessage(
                "Aplicando OCR... esto puede tardar varios segundos por pagina, espera."
            )
            QApplication.processEvents()

            ocrmypdf.ocr(
                ruta_pdf_temporal,
                ruta_destino,
                language="spa+eng",   # reconoce texto en espanol e ingles
                deskew=True,          # endereza paginas escaneadas torcidas
                skip_text=True,       # si una pagina YA tiene texto, no la toca
                progress_bar=False,
            )
            QMessageBox.information(self, "Listo", f"PDF con OCR guardado en:\n{ruta_destino}")
        except ImportError:
            QMessageBox.critical(
                self, "Falta instalar componentes",
                "Falta 'ocrmypdf'. Con tu (venv) activado:\n\n"
                "pip install ocrmypdf\n\n"
                "Y en el sistema (una sola vez):\n"
                "sudo apt install tesseract-ocr tesseract-ocr-spa ghostscript -y"
            )
        except Exception as error:
            QMessageBox.critical(self, "Error al aplicar OCR", str(error))
        finally:
            if ruta_pdf_temporal and os.path.exists(ruta_pdf_temporal):
                os.remove(ruta_pdf_temporal)
            self.statusBar().clearMessage()

    def unir_pdfs(self):
        rutas, _ = QFileDialog.getOpenFileNames(
            self, "Selecciona 2 o mas PDFs, EN EL ORDEN en que se deben unir",
            "", "Archivos PDF (*.pdf)"
        )
        if len(rutas) < 2:
            QMessageBox.information(self, "Aviso", "Selecciona al menos 2 archivos.")
            return
        ruta_destino, _ = QFileDialog.getSaveFileName(self, "Guardar PDF unido como", "", "Archivos PDF (*.pdf)")
        if not ruta_destino:
            return
        if not ruta_destino.lower().endswith(".pdf"):
            ruta_destino += ".pdf"
        try:
            resultado = fitz.open()
            for ruta in rutas:
                with fitz.open(ruta) as origen:
                    resultado.insert_pdf(origen)
            resultado.save(ruta_destino)
            resultado.close()
            QMessageBox.information(self, "Listo", f"PDFs unidos en:\n{ruta_destino}")
        except Exception as error:
            QMessageBox.critical(self, "Error al unir", str(error))

    def dividir_pdf(self):
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        carpeta_destino = QFileDialog.getExistingDirectory(self, "Elige carpeta donde guardar las paginas")
        if not carpeta_destino:
            return
        try:
            base = os.path.splitext(os.path.basename(self.ruta_actual or "documento"))[0]
            for i in range(len(self.documento)):
                nuevo = fitz.open()
                nuevo.insert_pdf(self.documento, from_page=i, to_page=i)
                nombre = os.path.join(carpeta_destino, f"{base}_pagina_{i + 1}.pdf")
                nuevo.save(nombre)
                nuevo.close()
            QMessageBox.information(self, "Listo", f"{len(self.documento)} paginas guardadas en:\n{carpeta_destino}")
        except Exception as error:
            QMessageBox.critical(self, "Error al dividir", str(error))

    def exportar_imagenes(self):
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        carpeta_destino = QFileDialog.getExistingDirectory(self, "Elige carpeta donde guardar las imagenes")
        if not carpeta_destino:
            return
        try:
            base = os.path.splitext(os.path.basename(self.ruta_actual or "documento"))[0]
            matriz_zoom = fitz.Matrix(2.0, 2.0)
            for i, pagina in enumerate(self.documento):
                pix = pagina.get_pixmap(matrix=matriz_zoom)
                nombre = os.path.join(carpeta_destino, f"{base}_pagina_{i + 1}.png")
                pix.save(nombre)
            QMessageBox.information(self, "Listo", f"Imagenes guardadas en:\n{carpeta_destino}")
        except Exception as error:
            QMessageBox.critical(self, "Error al exportar", str(error))

    def comprimir_pdf(self):
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        ruta_destino, _ = QFileDialog.getSaveFileName(self, "Guardar PDF comprimido como", "", "Archivos PDF (*.pdf)")
        if not ruta_destino:
            return
        if not ruta_destino.lower().endswith(".pdf"):
            ruta_destino += ".pdf"
        try:
            self.documento.save(ruta_destino, deflate=True, garbage=4, clean=True)
            tamano_kb = os.path.getsize(ruta_destino) / 1024
            QMessageBox.information(self, "Listo", f"PDF comprimido guardado ({tamano_kb:.1f} KB):\n{ruta_destino}")
        except Exception as error:
            QMessageBox.critical(self, "Error al comprimir", str(error))

    # ---------------------------------------------------------------
    # SEGURIDAD (sin cambios respecto a la version anterior)
    # ---------------------------------------------------------------

    def agregar_contrasena(self):
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        contrasena, ok = QInputDialog.getText(self, "Agregar contrasena", "Nueva contrasena:", QLineEdit.Password)
        if not ok or not contrasena:
            return
        ruta_destino, _ = QFileDialog.getSaveFileName(self, "Guardar PDF protegido como", "", "Archivos PDF (*.pdf)")
        if not ruta_destino:
            return
        if not ruta_destino.lower().endswith(".pdf"):
            ruta_destino += ".pdf"
        try:
            self.documento.save(
                ruta_destino, encryption=fitz.PDF_ENCRYPT_AES_256,
                user_pw=contrasena, owner_pw=contrasena,
            )
            QMessageBox.information(self, "Listo", f"PDF protegido guardado en:\n{ruta_destino}")
        except Exception as error:
            QMessageBox.critical(self, "Error", str(error))

    def quitar_contrasena(self):
        if self.documento is None:
            QMessageBox.information(self, "Aviso", "Primero abre un PDF.")
            return
        ruta_destino, _ = QFileDialog.getSaveFileName(self, "Guardar PDF sin contrasena como", "", "Archivos PDF (*.pdf)")
        if not ruta_destino:
            return
        if not ruta_destino.lower().endswith(".pdf"):
            ruta_destino += ".pdf"
        try:
            self.documento.save(ruta_destino)
            QMessageBox.information(self, "Listo", f"PDF sin contrasena guardado en:\n{ruta_destino}")
        except Exception as error:
            QMessageBox.critical(self, "Error", str(error))


# =========================================================================
# PUNTO DE ENTRADA
# =========================================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Cargamos la traduccion oficial de Qt al espanol, para que los dialogos
    # nativos (Guardar, Abrir, Cancelar, etc.) tambien salgan en espanol
    # y no se queden en ingles como vienen por defecto.
    traductor = QTranslator()
    ruta_traducciones = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if traductor.load(QLocale(QLocale.Language.Spanish), "qtbase", "_", ruta_traducciones):
        app.installTranslator(traductor)

    ventana = EditorPDF()
    ventana.show()
    sys.exit(app.exec())
