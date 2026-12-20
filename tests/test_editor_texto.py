"""Pruebas de app/editor_texto.py (Tareas 3, 4 y 5 del diseno).

La plataforma offscreen de Qt la fija tests/conftest.py antes de
importar los modulos de la aplicacion.
"""

# pyright: reportMissingImports=false

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QKeyEvent, QFont, QTextCharFormat, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from editor_texto import (
    BarraFormato, EditorTextoInline, TAMANOS, calcular_altura_editor,
    documento_a_fragmentos, tamano_editor_a_pdf, tamano_pdf_a_editor,
)
from formato_html import CARPETA_FUENTES_WINDOWS, tipografias_disponibles

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])


def test_documento_a_fragmentos_con_negrita_en_dos():
    editor = EditorTextoInline()
    editor.setPlainText("uno dos tres")

    # Seleccionar la palabra "dos" (posiciones 4 a 7)
    cursor = editor.textCursor()
    cursor.setPosition(4)
    cursor.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)

    formato_negrita = QTextCharFormat()
    formato_negrita.setFontWeight(QFont.Weight.Bold)
    cursor.mergeCharFormat(formato_negrita)

    fragmentos = documento_a_fragmentos(editor.document())

    con_dos = [f for f in fragmentos if "dos" in f["texto"]]
    assert len(con_dos) == 1
    assert con_dos[0]["negrita"] is True

    sin_negrita = [f for f in fragmentos if not f["negrita"]]
    assert any("uno" in f["texto"] for f in sin_negrita)
    assert any("tres" in f["texto"] for f in sin_negrita)


def test_esc_emite_cancelado():
    editor = EditorTextoInline()
    recibidos = []
    editor.cancelado.connect(lambda: recibidos.append("cancelado"))
    evento = QKeyEvent(
        QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier
    )
    editor.keyPressEvent(evento)
    assert recibidos == ["cancelado"]


def test_ctrl_enter_emite_aceptado():
    editor = EditorTextoInline()
    recibidos = []
    editor.aceptado.connect(lambda: recibidos.append("aceptado"))
    evento = QKeyEvent(
        QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier
    )
    editor.keyPressEvent(evento)
    assert recibidos == ["aceptado"]


def test_barra_negrita_aplica_solo_a_la_seleccion():
    editor = EditorTextoInline()
    editor.setPlainText("uno dos tres")
    barra = BarraFormato(editor)

    # Seleccionar la palabra "dos" (posiciones 4 a 7)
    cursor = editor.textCursor()
    cursor.setPosition(4)
    cursor.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)

    # Activar el boton Negrita de la barra
    barra.boton_negrita.toggle()

    fragmentos = documento_a_fragmentos(editor.document())
    con_dos = [f for f in fragmentos if "dos" in f["texto"]]
    assert len(con_dos) == 1
    assert con_dos[0]["negrita"] is True

    sin_negrita = [f for f in fragmentos if not f["negrita"]]
    assert any("uno" in f["texto"] for f in sin_negrita)
    assert any("tres" in f["texto"] for f in sin_negrita)


def test_barra_refleja_negrita_del_cursor():
    editor = EditorTextoInline()
    editor.setPlainText("uno dos tres")

    # Poner "dos" en negrita con un cursor de Qt directamente
    cursor = editor.textCursor()
    cursor.setPosition(4)
    cursor.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)
    formato = QTextCharFormat()
    formato.setFontWeight(QFont.Weight.Bold)
    cursor.mergeCharFormat(formato)

    # Dejar el cursor en "uno" (sin negrita) y recien ahi crear la barra
    cursor_uno = editor.textCursor()
    cursor_uno.setPosition(1)
    editor.setTextCursor(cursor_uno)

    barra = BarraFormato(editor)
    assert not barra.boton_negrita.isChecked()

    # Mover el cursor dentro de "dos": el boton debe marcarse solo
    cursor_dos = editor.textCursor()
    cursor_dos.setPosition(5)
    editor.setTextCursor(cursor_dos)
    assert barra.boton_negrita.isChecked()


def test_barra_aplicar_color_a_la_seleccion():
    editor = EditorTextoInline()
    editor.setPlainText("uno dos tres")
    barra = BarraFormato(editor)

    cursor = editor.textCursor()
    cursor.setPosition(4)
    cursor.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)

    # Las pruebas usan solo aplicar_color; el dialogo no se abre nunca
    barra.aplicar_color(QColor(200, 10, 50))

    fragmentos = documento_a_fragmentos(editor.document())
    con_dos = [f for f in fragmentos if "dos" in f["texto"]]
    assert con_dos[0]["color"] == (200, 10, 50)


def test_barra_tipografias_solo_las_disponibles():
    barra = BarraFormato(EditorTextoInline())
    esperadas = tipografias_disponibles(CARPETA_FUENTES_WINDOWS)
    assert barra.combo_tipografia.count() == len(esperadas)
    for indice, nombre in enumerate(esperadas):
        assert barra.combo_tipografia.itemText(indice) == nombre


def test_tamano_pdf_y_editor_ida_y_vuelta():
    for tamano_pdf in (8, 12, 24, 72):
        for zoom in (0.5, 1.0, 1.5, 2.0):
            editor = tamano_pdf_a_editor(tamano_pdf, zoom, 96.0)
            assert editor > 0
            # La conversion inversa debe devolver el mismo punto PDF
            assert abs(tamano_editor_a_pdf(editor, zoom, 96.0) - tamano_pdf) < 1e-9

    # A 96 DPI y zoom 1, 12 puntos PDF son 9 puntos de Qt (factor 0.75)
    assert abs(tamano_pdf_a_editor(12, 1.0, 96.0) - 9.0) < 1e-9


def test_calcular_altura_editor_limita_entre_minima_y_maxima():
    # El contenido comodo cabe entre los limites: se queda tal cual
    assert calcular_altura_editor(50, 20, 100) == 50
    # El contenido es mas chico que el parrafo original: no baja del piso
    assert calcular_altura_editor(10, 20, 100) == 20
    # El contenido pasa del espacio libre: se queda en el techo
    assert calcular_altura_editor(200, 20, 100) == 100
    # Si el techo quedo por debajo del piso (caso raro), gana el piso
    assert calcular_altura_editor(200, 120, 100) == 120


# =========================================================================
# TAMANO EDITABLE EN LA BARRA DE FORMATO
# =========================================================================

# Las ventanas de prueba se guardan aqui para que Qt no las destruya
# mientras corre la prueba (el editor y la barra son sus hijos).
_ventanas_de_prueba = []


def _barra_con_seleccion():
    """Editor con "uno dos tres" y "dos" seleccionado, y su barra.

    La ventana se muestra y se activa para que el foco funcione en la
    plataforma offscreen (mismo truco que test_panel_formularios.py).
    El processEvents deja pasar ya la activación de la ventana, que si
    no llega encolada y al procesarla dentro de una prueba Qt devuelve
    el foco al editor.
    """
    ventana = QWidget()
    caja = QVBoxLayout(ventana)
    editor = EditorTextoInline()
    barra = BarraFormato(editor)
    editor.setPlainText("uno dos tres")
    caja.addWidget(editor)
    caja.addWidget(barra)
    ventana.show()
    QApplication.setActiveWindow(ventana)
    QApplication.processEvents()
    cursor = editor.textCursor()
    cursor.setPosition(4)
    cursor.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)
    _ventanas_de_prueba.append(ventana)
    return editor, barra


def _linea_de_tamano(barra):
    """LineEdit del combo de tamano (setEditable(True) siempre lo crea).

    lineEdit() lo devuelve como opcional para pyright; el assert
    comprueba que ahi siempre este.
    """
    linea = barra.combo_tamano.lineEdit()
    assert linea is not None
    return linea


def _tamano_pdf_de(editor, texto):
    """Tamano en puntos PDF del fragmento que contiene el texto dado.

    Sin zoom (1.0) y con el DPI logico por defecto (96), los mismos
    que usa BarraFormato.
    """
    fragmentos = documento_a_fragmentos(editor.document(), 1.0, 96.0)
    con_texto = [f for f in fragmentos if texto in f["texto"]]
    assert con_texto
    return con_texto[0]["tamano"]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_tamano_escrito_40_con_enter_se_aplica():
    """Escribir 40 y Enter aplica 40 puntos PDF a la seleccion."""
    editor, barra = _barra_con_seleccion()
    linea = _linea_de_tamano(barra)
    linea.setFocus()
    linea.setText("")
    QTest.keyClicks(linea, "40")
    QTest.keyClick(linea, Qt.Key.Key_Enter)

    assert _tamano_pdf_de(editor, "dos") == 40
    # El foco vuelve al editor y la seleccion no se pierde
    assert editor.hasFocus()
    assert editor.textCursor().hasSelection()


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_elegir_48_de_la_lista_se_aplica():
    """Elegir 48 en la lista aplica 48 puntos PDF a la seleccion."""
    editor, barra = _barra_con_seleccion()
    antes = _tamano_pdf_de(editor, "dos")

    # Mover el indice solo cambia la lista: el formato no se toca (con
    # la senal anterior, currentTextChanged, si se tocaba).
    indice = TAMANOS.index(48)
    barra.combo_tamano.setCurrentIndex(indice)
    assert _tamano_pdf_de(editor, "dos") == antes

    # En offscreen no se puede hacer clic en el desplegable, asi que
    # se emite la senal que dispara ese clic.
    barra.combo_tamano.activated.emit(indice)

    assert _tamano_pdf_de(editor, "dos") == 48
    # El combo escribe el tamano sin ".0" (48, no 48.0)
    barra.actualizar_desde_cursor()
    assert barra.combo_tamano.currentText() == "48"


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_tamano_escrito_invalido_no_cambia_nada():
    """Escribir "abc" o dejar el campo vacio no aplica nada y el
    combo vuelve a mostrar el tamano actual."""
    editor, barra = _barra_con_seleccion()
    barra.combo_tamano.activated.emit(TAMANOS.index(12))
    tamano_actual = _tamano_pdf_de(editor, "dos")
    assert tamano_actual == 12

    linea = _linea_de_tamano(barra)
    # El validador no deja escribir "abc" a mano, asi que se pone el
    # texto y se dispara la senal que usarian Enter o el salir del campo
    linea.setText("abc")
    linea.editingFinished.emit()
    assert _tamano_pdf_de(editor, "dos") == tamano_actual
    assert barra.combo_tamano.currentText() == "12"

    linea.setText("")
    linea.editingFinished.emit()
    assert _tamano_pdf_de(editor, "dos") == tamano_actual
    assert barra.combo_tamano.currentText() == "12"


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_actualizar_desde_cursor_muestra_un_tamano_fuera_de_la_lista():
    """El combo muestra el tamano real (13.5), no el mas cercano (14)."""
    editor, barra = _barra_con_seleccion()
    formato = QTextCharFormat()
    formato.setFontPointSize(
        tamano_pdf_a_editor(13.5, barra.zoom, barra.dpi_logica)
    )
    cursor = editor.textCursor()
    cursor.mergeCharFormat(formato)

    barra.actualizar_desde_cursor()

    assert 13.5 not in TAMANOS
    assert barra.combo_tamano.currentText() == "13.5"


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_tamano_selecciona_todo_al_entrar_al_campo():
    """Al dar foco al campo con "11" su texto queda seleccionado.

    Como en Word: al escribir encima la seleccion se reemplaza y no
    se concatena. El selectAll llega con QTimer.singleShot(0, ...),
    asi que hace falta una vuelta del bucle de eventos (processEvents).
    """
    editor, barra = _barra_con_seleccion()
    linea = _linea_de_tamano(barra)
    assert barra.combo_tamano.currentText() == "11"

    linea.setFocus()
    QApplication.processEvents()

    assert not editor.hasFocus()
    assert linea.hasSelectedText()
    assert linea.selectedText() == "11"


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_tamano_escrito_40_sobre_11_con_enter_se_aplica():
    """Escribir "40" encima de "11" deja "40" (no "1140") y Enter aplica 40."""
    editor, barra = _barra_con_seleccion()
    linea = _linea_de_tamano(barra)
    linea.setFocus()
    QApplication.processEvents()
    assert linea.selectedText() == "11"

    QTest.keyClicks(linea, "40")
    # La seleccion se reemplazo: quedo "40", no "1140"
    assert linea.text() == "40"
    QTest.keyClick(linea, Qt.Key.Key_Enter)

    assert _tamano_pdf_de(editor, "dos") == 40


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_tamano_abc_al_salir_del_campo_vuelve_al_tamano_actual():
    """Salir del campo con "abc" (texto invalido) muestra de nuevo el
    tamano actual."""
    editor, barra = _barra_con_seleccion()
    barra.combo_tamano.activated.emit(TAMANOS.index(12))
    tamano_actual = _tamano_pdf_de(editor, "dos")
    assert tamano_actual == 12

    linea = _linea_de_tamano(barra)
    linea.setFocus()
    QApplication.processEvents()
    # El validador no deja escribir "abc" a mano, asi que se pone el
    # texto directamente y se quita el foco (el foco lo tiene el combo,
    # porque el lineEdit lo tiene como focusProxy).
    linea.setText("abc")
    editor.setFocus()

    assert barra.combo_tamano.currentText() == "12"
    assert _tamano_pdf_de(editor, "dos") == tamano_actual


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_tamano_con_coma_decimal_se_aplica():
    """Teclear "13,5" y Enter aplica 13.5: la coma vale lo mismo que
    el punto, con el validador en locale C."""
    editor, barra = _barra_con_seleccion()
    linea = _linea_de_tamano(barra)
    linea.setFocus()
    QApplication.processEvents()

    QTest.keyClicks(linea, "13,5")
    QTest.keyClick(linea, Qt.Key.Key_Enter)

    assert abs(_tamano_pdf_de(editor, "dos") - 13.5) < 1e-9
    assert barra.combo_tamano.currentText() == "13.5"
