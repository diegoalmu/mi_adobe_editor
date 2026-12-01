"""Pruebas de la creacion de campos en app/main.py (Tarea 3 del
diseno `DISENO_CREAR_CAMPOS.md`).

La plataforma offscreen de Qt la fija tests/conftest.py antes de
importar los modulos de la aplicacion. El PDF de prueba se crea en
memoria, igual que en test_main_formularios.py.

El import va sin prefijo de paquete (from main import EditorPDF) porque
asi corre el programa.
"""

import fitz
import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

import main as modulo_main
from formularios import listar_campos
from main import EditorPDF

# Se importa del mismo sitio que formularios.py, por que pyright no
# las ve re-exportadas en el paquete principal de PyMuPDF.
from pymupdf.mupdf import PDF_WIDGET_TYPE_TEXT

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])

# Las tres herramientas nuevas, en el orden del desplegable.
HERRAMIENTAS_NUEVAS = [
    "Crear campo de texto",
    "Crear casilla",
    "Crear campo de firma",
]


def _documento_blanco():
    """PDF en memoria sin campos de formulario."""
    documento = fitz.open()
    documento.new_page(width=595, height=842)
    return documento


def _documento_con_campo():
    """PDF en memoria con un campo de texto llamado "nombre_cliente"."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    widget = fitz.Widget()
    setattr(widget, "field_name", "nombre_cliente")
    setattr(widget, "field_type", PDF_WIDGET_TYPE_TEXT)
    setattr(widget, "rect", fitz.Rect(72, 72, 250, 92))
    pagina.add_widget(widget)
    return documento


def _documento_de(ventana):
    """El documento de la ventana, comprobando que exista (para pyright)."""
    assert ventana.documento is not None
    return ventana.documento


def _nombres_en_documento(ventana):
    """Nombres de los campos que tenga el documento de la ventana."""
    return [campo["nombre"] for campo in listar_campos(_documento_de(ventana))]


def _cerrar_documento_de(ventana):
    """Cierra el documento que quede abierto en la ventana (si hay uno).

    Ojo: deshacer y rehacer REEMPLAZAN el documento por una copia
    restaurada, asi que el original pudo haberse cerrado ya.
    """
    if ventana.documento is not None:
        ventana.documento.close()


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_crear_campo_en_documento_lo_crea_y_muestra_el_panel():
    """En un PDF sin campos, crear_campo_en_documento crea un campo de
    texto: el documento lo tiene, el panel se muestra y lo lista, y la
    accion "Mostrar campos" queda habilitada."""
    ventana = EditorPDF()
    documento = _documento_blanco()
    try:
        ventana.show()
        QApplication.setActiveWindow(ventana)
        ventana.cargar_documento(documento, None)
        panel = ventana.panel_formularios

        # Sin campos el panel esta oculto y la accion deshabilitada.
        assert not panel.isVisible()
        assert not ventana.accion_mostrar_campos.isEnabled()

        rect = fitz.Rect(72, 72, 272, 94)
        creado = ventana.crear_campo_en_documento(
            0, "texto", "texto_1", rect
        )

        assert creado is True
        assert _nombres_en_documento(ventana) == ["texto_1"]
        assert panel.isVisible()
        assert ventana.accion_mostrar_campos.isEnabled()
        assert "texto_1" in panel.controles
        # El campo nuevo queda seleccionado en el panel.
        assert panel._resaltado == "texto_1"
        # Y el paso queda registrado en Deshacer.
        assert ventana.historial.descripcion_deshacer() == (
            "Crear campo: texto_1"
        )
        assert ventana.accion_deshacer.isEnabled()
    finally:
        _cerrar_documento_de(ventana)
        ventana.close()


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_deshacer_quita_el_campo_creado_y_rehacer_lo_regresa():
    """Ctrl+Z quita el campo del documento y del panel; Ctrl+Y lo
    vuelve a poner."""
    ventana = EditorPDF()
    documento = _documento_blanco()
    try:
        ventana.show()
        QApplication.setActiveWindow(ventana)
        ventana.cargar_documento(documento, None)
        panel = ventana.panel_formularios
        rect = fitz.Rect(72, 72, 272, 94)

        ventana.crear_campo_en_documento(0, "texto", "texto_1", rect)
        assert _nombres_en_documento(ventana) == ["texto_1"]
        assert "texto_1" in panel.controles

        ventana.deshacer_cambio()
        assert _nombres_en_documento(ventana) == []
        assert "texto_1" not in panel.controles
        assert not ventana.historial.puede_deshacer()

        ventana.rehacer_cambio()
        assert _nombres_en_documento(ventana) == ["texto_1"]
        assert "texto_1" in panel.controles
        assert panel.isVisible()
        assert ventana.accion_mostrar_campos.isEnabled()
    finally:
        _cerrar_documento_de(ventana)
        ventana.close()


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_nombre_repetido_devuelve_false_sin_cambiar_nada(monkeypatch):
    """Con un nombre repetido: devuelve False, el documento no cambia
    y no queda paso en Deshacer (el cambio se revierte)."""
    mensajes = []
    monkeypatch.setattr(
        QMessageBox, "critical", lambda *args, **kwargs: mensajes.append(args)
    )
    ventana = EditorPDF()
    documento = _documento_con_campo()
    try:
        ventana.show()
        QApplication.setActiveWindow(ventana)
        ventana.cargar_documento(documento, None)

        rect = fitz.Rect(72, 110, 272, 132)
        # El mismo nombre que ya trae el PDF (con otras mayusculas:
        # tambien cuenta como repetido).
        creado = ventana.crear_campo_en_documento(
            0, "casilla", "NOMBRE_CLIENTE", rect
        )

        assert creado is False
        # El documento sigue con su unico campo, sin nada nuevo.
        assert _nombres_en_documento(ventana) == ["nombre_cliente"]
        # No queda paso en Deshacer ni en Rehacer.
        assert not ventana.historial.puede_deshacer()
        assert not ventana.historial.puede_rehacer()
        assert not ventana.accion_deshacer.isEnabled()
        # Se aviso el error con QMessageBox.critical.
        assert len(mensajes) == 1
        assert mensajes[0][1] == "No se pudo crear el campo"
    finally:
        _cerrar_documento_de(ventana)
        ventana.close()


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_fallo_inesperado_de_crear_campo_revuelve_todo(monkeypatch):
    """Si crear_campo lanza una excepcion que no es ValueError (por
    ejemplo un RuntimeError de PyMuPDF), el metodo la trata igual: el
    documento queda sin el campo, no queda paso en Deshacer y se avisa
    con QMessageBox.critical."""

    def _fallar(*args, **kwargs):
        raise RuntimeError("fallo simulado de crear_campo")

    monkeypatch.setattr(modulo_main, "crear_campo", _fallar)
    mensajes = []
    monkeypatch.setattr(
        QMessageBox, "critical", lambda *args, **kwargs: mensajes.append(args)
    )
    ventana = EditorPDF()
    documento = _documento_blanco()
    try:
        ventana.show()
        QApplication.setActiveWindow(ventana)
        ventana.cargar_documento(documento, None)

        rect = fitz.Rect(72, 72, 272, 94)
        creado = ventana.crear_campo_en_documento(
            0, "texto", "texto_1", rect
        )

        assert creado is False
        # El documento sigue sin ningun campo.
        assert _nombres_en_documento(ventana) == []
        # No queda paso en Deshacer (el registro se revirtio).
        assert not ventana.historial.puede_deshacer()
        assert not ventana.accion_deshacer.isEnabled()
        # Se aviso el error una sola vez.
        assert len(mensajes) == 1
        assert mensajes[0][1] == "No se pudo crear el campo"
    finally:
        _cerrar_documento_de(ventana)
        ventana.close()


def test_las_tres_herramientas_nuevas_estan_en_el_desplegable():
    """Las tres herramientas aparecen en el combo, juntas y justo
    antes de "Editar contenido (texto e imagenes)"."""
    ventana = EditorPDF()
    try:
        herramientas = [
            ventana.combo_herramienta.itemText(i)
            for i in range(ventana.combo_herramienta.count())
        ]
        for nombre in HERRAMIENTAS_NUEVAS:
            assert nombre in herramientas

        posicion = herramientas.index(HERRAMIENTAS_NUEVAS[0])
        assert herramientas[posicion : posicion + 3] == HERRAMIENTAS_NUEVAS
        assert (
            herramientas[posicion + 3]
            == "Editar contenido (texto e imagenes)"
        )
    finally:
        ventana.close()
