"""
editor_texto.py - Cuadro editable y barra de formato del editor inline
======================================================================

Clase EditorTextoInline (un QTextEdit sin marco que se pone encima de un
parrafo del PDF, con fondo opaco del mismo color que el de la pagina, y
con las barras de desplazamiento siempre apagadas: crece hacia abajo
conforme se escribe), clase BarraFormato (el QToolBar con selector de
tipografia y tamano, botones de Negrita, Cursiva y Subrayado, boton de
color, Aceptar y Cancelar), la funcion documento_a_fragmentos, que
convierte el contenido del QTextEdit en la lista de fragmentos que
consume formato_html.fragmentos_a_html, la funcion pura
calcular_altura_editor, que limita la altura del editor entre el
parrafo original y el espacio libre, y las funciones tamano_pdf_a_editor
/ tamano_editor_a_pdf, que convierten los tamanos de puntos PDF (los
del documento) a puntos de letra de Qt (los del editor) segun el zoom
del visor y el DPI logico de la pantalla.

El codigo usa nombres COMPLETOS de los enums de Qt (por ejemplo
Qt.Key.Key_Escape o QFont.Weight.Bold) para que pyright no reporte
errores por enums cortos.
"""

from PySide6.QtCore import QEvent, QLocale, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QDoubleValidator, QFont, QTextCharFormat
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QColorDialog,
    QFrame,
    QPushButton,
    QTextEdit,
    QToolBar,
    QToolButton,
)

from formato_html import CARPETA_FUENTES_WINDOWS, tipografias_disponibles


class EditorTextoInline(QTextEdit):
    """Cuadro editable que se coloca encima de un parrafo del PDF.

    Sin marco y con fondo OPACO del mismo color que el de la pagina
    (lo pinta main.py con pintar_fondo, usando el color que
    muestrear_color_de_fondo midio a los lados del parrafo); asi no se
    ve el texto original debajo. Las barras de desplazamiento estan
    siempre apagadas: el cuadro crece hacia abajo conforme se escribe
    (la altura la calcula main.py con calcular_altura_editor). Esc
    emite la senal `cancelado` y Ctrl+Enter emite la senal `aceptado`.
    """

    cancelado = Signal()
    aceptado = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        # Sin scrollbars: el editor crece, no se desplaza (se vera el
        # texto completo mientras quepa en el espacio libre de abajo).
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Mientras no se pinte el fondo real de la pagina, blanco opaco
        self.setStyleSheet("background-color: rgb(255, 255, 255);")

    def pintar_fondo(self, color_rgb):
        """Pinta el fondo del cuadro con el color dado (tupla rgb de 0 a 255)."""
        self.setStyleSheet(
            "background-color: rgb({}, {}, {});".format(
                color_rgb[0], color_rgb[1], color_rgb[2]
            )
        )

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key.Key_Escape:
            self.cancelado.emit()
            return
        if (
            evento.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and evento.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self.aceptado.emit()
            return
        super().keyPressEvent(evento)


# =========================================================================
# BARRA DE FORMATO
# =========================================================================

# Tamanos de letra (en puntos) que ofrece la barra, como en un
# procesador de textos clasico. Son PUNTOS PDF (el PDF usa 72 puntos
# por pulgada); la barra los muestra tal cual y el PDF los recibe tal
# cual. Para mostrarlos en el editor Qt se convierten con las dos
# funciones de abajo.
TAMANOS = [8, 9, 10, 11, 12, 14, 16, 18, 20, 22, 24, 26, 28, 36, 48, 72]


# =========================================================================
# TAMANOS: PUNTOS PDF <-> PUNTOS DEL EDITOR (QT)
# =========================================================================

def tamano_pdf_a_editor(tamano_pdf, zoom, dpi_logica):
    """Convierte un tamano en puntos PDF al tamano en puntos de Qt.

    El visor dibuja la pagina con la matriz (zoom, zoom) y PyMuPDF usa
    72 puntos por pulgada al renderizar, asi que 1 punto PDF ocupa
    `zoom` pixeles en el visor. Qt, en cambio, usa el DPI logico de la
    pantalla (`dpi_logica`, 96 en Windows al 100%): 1 punto de letra Qt
    ocupa `dpi_logica / 72` pixeles. Igualando los dos tamaños para que
    el texto del editor se vea igual que en la página:

        punto_editor = punto_pdf * zoom * 72 / dpi_logica
    """
    return tamano_pdf * zoom * 72.0 / dpi_logica


def tamano_editor_a_pdf(tamano_editor, zoom, dpi_logica):
    """Convierte un tamano en puntos de Qt a puntos PDF (ida y vuelta
    exacto con tamano_pdf_a_editor)."""
    return tamano_editor * dpi_logica / (zoom * 72.0)


# =========================================================================
# ALTURA DEL EDITOR (CRECE HACIA ABAJO, SIN SCROLLBARS)
# =========================================================================

def calcular_altura_editor(altura_contenido, altura_minima, altura_maxima):
    """Devuelve la altura que debe tener el editor, en pixeles.

    El editor crece hacia abajo conforme se escribe, pero nunca:

    - baja de `altura_minima` (la del parrafo original), ni
    - pasa de `altura_maxima` (el parrafo mas el espacio libre debajo;
      si no hay texto despues, hasta el borde inferior de la pagina).

    Si el espacio libre ya no alcanza para el texto (la maxima no
    alcanza), queda en la maxima y main.py avisa al usuario.
    """
    return max(altura_minima, min(altura_contenido, altura_maxima))


class _ValidadorTamano(QDoubleValidator):
    """Validador del campo de tamano: del 4 al 400 con un decimal.

    Ademas del punto decimal admite la COMA, porque en los paises de
    habla hispana se teclea "13,5": 13,5 y 13.5 deben valer lo mismo.
    Antes de validar se cambia la coma por punto; el texto que
    validate() devuelve reemplaza al del QLineEdit (PySide6 pasa el
    texto por referencia), asi que al teclear la coma el campo queda
    normalizado en "13.5" y Qt sigue viendo un numero valido.
    """

    def validate(self, texto, posicion):
        return super().validate(texto.replace(",", "."), posicion)


class BarraFormato(QToolBar):
    """Barra con los controles de formato del editor de texto inline.

    Contiene el selector de tipografia (solo las disponibles en el
    sistema), el de tamano, los botones activables de Negrita, Cursiva y
    Subrayado, el boton de color, y los botones Aceptar y Cancelar. Cada
    control aplica el formato solo a la seleccion del editor (o a lo que
    se escriba despues, si no hay seleccion, como en Word). Al mover el
    cursor del editor, la barra refleja el formato del texto donde esta.

    Los tamanos del selector son PUNTOS PDF (como los que recibe el
    PDF); `zoom` y `dpi_logica` son los del visor, y se usan para
    convertirlos al tamano de letra que el editor Qt necesita (ver
    tamano_pdf_a_editor). El selector de tamano es editable y admite
    cualquier valor entre 4 y 400 con un decimal, con punto o coma
    decimal (13.5 y 13,5 valen lo mismo), ademas de la lista
    TAMANOS. Senales: `aceptar` y `cancelar`.
    """

    aceptar = Signal()
    cancelar = Signal()

    def __init__(self, editor, zoom=1.0, dpi_logica=96.0, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.zoom = zoom
        self.dpi_logica = dpi_logica
        self._color_actual = QColor(0, 0, 0)

        # Selector de tipografia: solo las disponibles en el sistema
        self.combo_tipografia = QComboBox()
        self.combo_tipografia.addItems(
            tipografias_disponibles(CARPETA_FUENTES_WINDOWS)
        )
        self.combo_tipografia.currentTextChanged.connect(self.aplicar_tipografia)
        self.addWidget(self.combo_tipografia)

        # Selector de tamano: EDITABLE, para escribir cualquier tamano
        # (la lista TAMANOS solo sugiere los tipicos). El valor escrito
        # se aplica SOLO con Enter o al salir del campo (editingFinished
        # del lineEdit), y el elegido de la lista con activated; nunca
        # con currentTextChanged, para que al escribir "40" no se
        # aplique "4" de paso. El filtro de eventos instalado abajo
        # selecciona el texto al entrar al campo (como en Word) y
        # restaura el tamano mostrado al salir con texto invalido.
        self.combo_tamano = QComboBox()
        for tamano in TAMANOS:
            self.combo_tamano.addItem(str(tamano))
        self.combo_tamano.setCurrentIndex(TAMANOS.index(11))
        self.combo_tamano.setEditable(True)
        validador = _ValidadorTamano(4.0, 400.0, 1, self.combo_tamano)
        # Locale C: el punto decimal no depende del idioma del
        # sistema; la coma la admite el propio _ValidadorTamano.
        validador.setLocale(QLocale.c())
        self.combo_tamano.setValidator(validador)
        # Ultimo tamano mostrado en el combo: si lo escrito esta vacio
        # o es invalido, el combo vuelve a mostrarlo.
        self._tamano_mostrado = self.combo_tamano.currentText()
        # El editingFinished viene del lineEdit del combo (que
        # setEditable(True) crea); el assert es para pyright, que lo
        # ve como opcional.
        linea_tamano = self.combo_tamano.lineEdit()
        assert linea_tamano is not None
        self._linea_tamano = linea_tamano
        linea_tamano.editingFinished.connect(self.aplicar_tamano_escrito)
        # El filtro se instala en DOS widgets: el lineEdit recibe los
        # clics, pero el lineEdit del combo tiene al combo como
        # focusProxy, asi que los eventos de FOCO (FocusIn y FocusOut)
        # los recibe el combo.
        linea_tamano.installEventFilter(self)
        self.combo_tamano.installEventFilter(self)
        self.combo_tamano.activated.connect(self.aplicar_tamano_elegido)
        self.addWidget(self.combo_tamano)

        # Botones activables: Negrita (N), Cursiva (C) y Subrayado (S)
        self.boton_negrita = QToolButton()
        self.boton_negrita.setText("N")
        self.boton_negrita.setCheckable(True)
        self.boton_negrita.toggled.connect(self.alternar_negrita)
        self.addWidget(self.boton_negrita)

        self.boton_cursiva = QToolButton()
        self.boton_cursiva.setText("C")
        self.boton_cursiva.setCheckable(True)
        self.boton_cursiva.toggled.connect(self.alternar_cursiva)
        self.addWidget(self.boton_cursiva)

        self.boton_subrayado = QToolButton()
        self.boton_subrayado.setText("S")
        self.boton_subrayado.setCheckable(True)
        self.boton_subrayado.toggled.connect(self.alternar_subrayado)
        self.addWidget(self.boton_subrayado)

        # Boton de color: elegir_color abre el dialogo de Windows y
        # aplicar_color hace el trabajo (las pruebas usan solo
        # aplicar_color, nunca abren el dialogo).
        self.boton_color = QPushButton("Color")
        self.boton_color.clicked.connect(self.elegir_color)
        self.addWidget(self.boton_color)

        # Aceptar y Cancelar
        self.boton_aceptar = QPushButton("Aceptar")
        self.boton_aceptar.clicked.connect(lambda: self.aceptar.emit())
        self.addWidget(self.boton_aceptar)

        self.boton_cancelar = QPushButton("Cancelar")
        self.boton_cancelar.clicked.connect(lambda: self.cancelar.emit())
        self.addWidget(self.boton_cancelar)

        # Reflejar el formato del cursor y seguirlo cuando se mueva
        self.editor.cursorPositionChanged.connect(self.actualizar_desde_cursor)
        self.actualizar_desde_cursor()

    def aplicar_tipografia(self, nombre):
        """Aplica la tipografia elegida a la seleccion del editor."""
        if not nombre:
            return
        formato = QTextCharFormat()
        formato.setFontFamilies([nombre])
        self.editor.mergeCurrentCharFormat(formato)

    def aplicar_tamano(self, texto):
        """Aplica al editor el tamano dado en puntos PDF (a la seleccion).

        El texto puede venir escrito a mano (senal editingFinished del
        lineEdit) o elegido de la lista (senal activated). Texto vacio
        o invalido: no aplica nada y el combo vuelve a mostrar el
        tamano actual. Al aplicar, devuelve el foco al editor, que
        conserva su seleccion.
        """
        tamano = self._tamano_valido(texto)
        if tamano is None:
            self.combo_tamano.setEditText(self._tamano_mostrado)
            return
        formato = QTextCharFormat()
        formato.setFontPointSize(
            tamano_pdf_a_editor(tamano, self.zoom, self.dpi_logica)
        )
        self.editor.mergeCurrentCharFormat(formato)
        self._mostrar_tamano(tamano)
        # Si el editingFinished llego al abrirse la lista del combo, el
        # foco se le deja a la lista: robarselo la cerraria y no se
        # podria elegir un tamano del desplegable.
        if QApplication.activePopupWidget() is None:
            self.editor.setFocus()

    def aplicar_tamano_escrito(self):
        """Aplica al editor el tamano escrito en el combo (puntos PDF).

        Senal editingFinished del lineEdit del combo: se dispara con
        Enter y al salir del campo. No se usa currentTextChanged, con
        la que escribir "40" aplicaria "4" de paso.
        """
        self.aplicar_tamano(self.combo_tamano.currentText())

    def aplicar_tamano_elegido(self, indice):
        """Aplica al editor el tamano elegido en la lista (puntos PDF).

        Senal activated del combo: se dispara al elegir un item de la
        lista; NO al programar el indice con setCurrentIndex, que solo
        mueve la lista sin aplicar nada.
        """
        self.aplicar_tamano(self.combo_tamano.itemText(indice))
        # Al llegar aqui la lista todavia puede ser el popup activo, y
        # en ese caso aplicar_tamano deja el foco a la lista; el foco
        # se le devuelve al editor a mano.
        self.editor.setFocus()

    def eventFilter(self, objeto, evento):
        """Filtro de eventos del selector de tamano (lineEdit y combo).

        Se instala en DOS widgets porque el lineEdit del combo tiene
        al combo como focusProxy: los eventos de FOCO (FocusIn y
        FocusOut) los recibe el combo y los del raton el lineEdit.

        Al entrar al campo (foco por clic o por teclado, o el primer
        clic del raton) se selecciona todo el texto, como en Word,
        para que escribir "40" sobre "11" deje "40" y no "1140". El
        selectAll va con QTimer.singleShot(0, ...) para que corra
        despues de que Qt coloque el cursor: si se hace directo, Qt
        lo deshace.

        Al salir con el texto vacio o invalido Qt NO emite
        editingFinished (el validador no lo acepta), asi que aqui el
        combo vuelve a mostrar el tamano actual, _tamano_mostrado.
        """
        tipo = evento.type()
        if tipo in (QEvent.Type.FocusIn, QEvent.Type.MouseButtonPress):
            QTimer.singleShot(0, self._linea_tamano.selectAll)
        elif tipo == QEvent.Type.FocusOut:
            if self._tamano_valido(self.combo_tamano.currentText()) is None:
                self.combo_tamano.setEditText(self._tamano_mostrado)
        return super().eventFilter(objeto, evento)

    def _tamano_valido(self, texto):
        """Tamano en puntos PDF del texto, o None si esta vacio o mal.

        La coma decimal vale lo mismo que el punto: "13,5" y "13.5"
        dan 13.5.
        """
        if not texto:
            return None
        texto = texto.replace(",", ".")
        try:
            tamano = float(texto)
        except ValueError:
            return None
        # El mismo rango que el QDoubleValidator del combo
        if not 4.0 <= tamano <= 400.0:
            return None
        return tamano

    def _mostrar_tamano(self, tamano_pdf):
        """Escribe en el combo el tamano en puntos PDF, con un decimal.

        El tamano real casi nunca esta en la lista TAMANOS, asi que se
        muestra el valor exacto redondeado a un decimal y sin el ".0"
        cuando es entero (48, no 48.0).
        """
        redondeado = round(tamano_pdf, 1)
        if redondeado == int(redondeado):
            texto = str(int(redondeado))
        else:
            texto = str(redondeado)
        self._tamano_mostrado = texto
        self.combo_tamano.setEditText(texto)

    def alternar_negrita(self, activo):
        """Pone o quita negrita en la seleccion del editor."""
        formato = QTextCharFormat()
        if activo:
            formato.setFontWeight(QFont.Weight.Bold)
        else:
            formato.setFontWeight(QFont.Weight.Normal)
        self.editor.mergeCurrentCharFormat(formato)

    def alternar_cursiva(self, activo):
        """Pone o quita cursiva en la seleccion del editor."""
        formato = QTextCharFormat()
        formato.setFontItalic(activo)
        self.editor.mergeCurrentCharFormat(formato)

    def alternar_subrayado(self, activo):
        """Pone o quita subrayado en la seleccion del editor."""
        formato = QTextCharFormat()
        formato.setFontUnderline(activo)
        self.editor.mergeCurrentCharFormat(formato)

    def elegir_color(self):
        """Abre el selector de color de Windows y aplica el elegido."""
        color = QColorDialog.getColor(initial=self._color_actual, parent=self)
        if color.isValid():
            self.aplicar_color(color)

    def aplicar_color(self, color):
        """Aplica el color dado (un QColor) a la seleccion del editor."""
        formato = QTextCharFormat()
        formato.setForeground(color)
        self.editor.mergeCurrentCharFormat(formato)
        self._color_actual = color
        self._pintar_boton_color(color)

    def _pintar_boton_color(self, color):
        """Pinta el boton de color con el color actual, como muestra."""
        self.boton_color.setStyleSheet(
            "background-color: rgb({}, {}, {});".format(
                color.red(), color.green(), color.blue()
            )
        )

    def actualizar_desde_cursor(self):
        """Refleja en la barra el formato del texto donde esta el cursor.

        Los controles bloquean sus senales mientras se actualizan
        (blockSignals), para que marcar un boton no vuelva a aplicar el
        formato al cursor ni dispare un bucle de senales.
        """
        formato = self.editor.textCursor().charFormat()

        controles = (
            self.combo_tipografia,
            self.combo_tamano,
            self.boton_negrita,
            self.boton_cursiva,
            self.boton_subrayado,
        )
        estados = [control.blockSignals(True) for control in controles]
        try:
            familias = formato.fontFamilies()
            if familias:
                indice = self.combo_tipografia.findText(familias[0])
                if indice >= 0:
                    self.combo_tipografia.setCurrentIndex(indice)

            tamano_editor = formato.fontPointSize()
            if tamano_editor:
                # El combo muestra puntos PDF; el editor guarda puntos
                # Qt. Se escribe el tamano real (redondeado a un
                # decimal), que casi nunca esta en la lista TAMANOS.
                tamano_pdf = tamano_editor_a_pdf(
                    tamano_editor, self.zoom, self.dpi_logica
                )
                self._mostrar_tamano(tamano_pdf)

            self.boton_negrita.setChecked(
                formato.fontWeight() >= int(QFont.Weight.Bold)
            )
            self.boton_cursiva.setChecked(formato.fontItalic())
            self.boton_subrayado.setChecked(formato.fontUnderline())

            color = formato.foreground().color()
            if color.isValid():
                self._color_actual = color
                self._pintar_boton_color(color)
        finally:
            for control, estado in zip(controles, estados):
                control.blockSignals(estado)


# =========================================================================
# DOCUMENTO DE QT -> LISTA DE FRAGMENTOS
# =========================================================================

def documento_a_fragmentos(documento_qt, zoom=None, dpi_logica=None):
    """Convierte el documento de un QTextEdit en la lista de fragmentos.

    Cada fragmento es un diccionario con las claves texto, familia,
    tamano, negrita, cursiva, subrayado y color (tupla rgb de 0 a 255),
    el mismo formato que consume formato_html.fragmentos_a_html. Entre
    bloques (parrafos) se agrega un "\\n" al final del ultimo fragmento
    del bloque, para que despues se convierta en <br>. Si un bloque esta
    vacio, se agrega un fragmento que solo contiene el "\\n".

    El editor guarda los tamanos en puntos de Qt, pero el HTML del PDF
    necesita puntos PDF: si se pasan `zoom` y `dpi_logica` (los del
    visor), cada tamano se convierte con tamano_editor_a_pdf. Si no se
    pasan, se copia tal cual (util en pruebas).
    """
    fragmentos = []
    fuente_defecto = documento_qt.defaultFont()

    bloque = documento_qt.begin()
    while bloque.isValid():
        fragmentos_bloque = []

        iterador = bloque.begin()
        while not iterador.atEnd():
            fragmento = iterador.fragment()
            if fragmento.isValid() and fragmento.text():
                formato = fragmento.charFormat()
                familias = formato.fontFamilies()
                familia = familias[0] if familias else fuente_defecto.family()
                tamano = formato.fontPointSize() or fuente_defecto.pointSizeF()
                if zoom is not None and dpi_logica is not None:
                    tamano = tamano_editor_a_pdf(tamano, zoom, dpi_logica)
                color_qt = formato.foreground().color()
                if color_qt.isValid():
                    tupla_color = (color_qt.red(), color_qt.green(), color_qt.blue())
                else:
                    tupla_color = (0, 0, 0)
                fragmentos_bloque.append({
                    "texto": fragmento.text(),
                    "familia": familia,
                    "tamano": tamano,
                    "negrita": formato.fontWeight() >= int(QFont.Weight.Bold),
                    "cursiva": formato.fontItalic(),
                    "subrayado": formato.fontUnderline(),
                    "color": tupla_color,
                })
            iterador += 1

        # Entre bloques se deja un salto de linea (despues sera <br>)
        if bloque.next().isValid():
            if fragmentos_bloque:
                fragmentos_bloque[-1]["texto"] += "\n"
            else:
                fragmentos_bloque.append({
                    "texto": "\n",
                    "familia": fuente_defecto.family(),
                    "tamano": fuente_defecto.pointSizeF(),
                    "negrita": False,
                    "cursiva": False,
                    "subrayado": False,
                    "color": (0, 0, 0),
                })

        fragmentos.extend(fragmentos_bloque)
        bloque = bloque.next()

    return fragmentos
