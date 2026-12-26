"""Pruebas de los parrafos como objetos en app/main.py (DISENO_MOVER_TEXTO.md).

Tarea 2: clic selecciona un parrafo, doble clic abre el editor en
linea, Ctrl + arrastrar toma banner y titulo juntos, y Supr borra un
parrafo en un solo paso de Deshacer.

La plataforma offscreen de Qt la fija tests/conftest.py. El PDF se crea
en memoria con una fuente INCRUSTADA (receta del diseno), nunca la
ficha de Tecnoled. El zoom de pruebas es 1.0: pixeles del visor ==
puntos del PDF.
"""

import fitz
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication

import objetos
from main import EditorPDF

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])

HERRAMIENTA_CONTENIDO = "Editar contenido (texto e imagenes)"
BANNER = fitz.Rect(60, 80, 420, 130)
TITULO = "CTNW-500W"
PARRAFO = "Parrafo suelto de prueba"


def _documento():
    """Un banner azul con un titulo blanco encima y un parrafo suelto abajo."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    pagina.draw_rect(BANNER, color=None, fill=(0.0, 0.3, 0.8))
    pagina.insert_font(fontname="MiFuente", fontbuffer=fitz.Font("helv").buffer)
    pagina.insert_text((80, 112), TITULO, fontname="MiFuente", fontsize=18, color=(1, 1, 1))
    pagina.insert_text((80, 300), PARRAFO, fontname="MiFuente", fontsize=12)
    return fitz.open("pdf", documento.tobytes())


def _ventana():
    ventana = EditorPDF()
    ventana.show()
    ventana.cargar_documento(_documento(), None)
    ventana.combo_herramienta.setCurrentText(HERRAMIENTA_CONTENIDO)
    ventana.zoom = 1.0
    return ventana


def _cerrar(ventana):
    if ventana.documento is not None:
        ventana.documento.close()
    ventana.close()


def _clic(x, y):
    return QRect(x, y, 1, 1)


def _texto(ventana):
    assert ventana.documento is not None
    return str(ventana.documento[0].get_text()).replace("\xa0", " ")


def test_clic_sobre_titulo_encima_del_banner_selecciona_el_texto(monkeypatch):
    llamado = []
    monkeypatch.setattr(
        EditorPDF, "editar_parrafo_encontrado", lambda *args: llamado.append(args)
    )
    ventana = _ventana()
    try:
        ventana.al_seleccionar_rectangulo(0, _clic(100, 105))
        assert ventana.seleccion is not None
        seleccion = ventana.seleccion["objetos"]
        assert len(seleccion) == 1
        assert seleccion[0]["tipo"] == "texto"
        assert seleccion[0]["movible"] is True
        assert llamado == []
        assert ventana.editor_texto_inline is None
    finally:
        _cerrar(ventana)


def test_doble_clic_sobre_parrafo_abre_el_editor():
    ventana = _ventana()
    try:
        # Primer clic del doble clic: selecciona; el doble clic edita.
        ventana.al_seleccionar_rectangulo(0, _clic(100, 296))
        ventana.al_doble_clic(0, _clic(100, 296))
        assert ventana.editor_texto_inline is not None
        assert PARRAFO in ventana.editor_texto_inline.toPlainText()
        assert ventana.seleccion is None
        ventana.cancelar_edicion_texto()
    finally:
        _cerrar(ventana)


def test_ctrl_arrastrar_sobre_banner_toma_banner_y_titulo():
    ventana = _ventana()
    try:
        ventana.al_seleccionar_con_ctrl(0, QRect(50, 70, 380, 70))
        assert ventana.seleccion is not None
        tipos = sorted(objeto["tipo"] for objeto in ventana.seleccion["objetos"])
        assert tipos == ["forma", "texto"]
    finally:
        _cerrar(ventana)


def test_ctrl_clic_agrega_un_parrafo_a_la_seleccion():
    ventana = _ventana()
    try:
        ventana.al_seleccionar_rectangulo(0, _clic(100, 105))
        ventana.al_seleccionar_con_ctrl(0, _clic(100, 296))
        assert ventana.seleccion is not None
        assert len(ventana.seleccion["objetos"]) == 2
    finally:
        _cerrar(ventana)


def test_supr_borra_un_parrafo_en_un_paso_de_deshacer():
    ventana = _ventana()
    try:
        ventana.al_seleccionar_rectangulo(0, _clic(100, 296))
        ventana.borrar_seleccion()

        assert PARRAFO not in _texto(ventana)
        assert TITULO in _texto(ventana)
        assert ventana.historial.descripcion_deshacer() == "Borrar texto"
        assert ventana.documento is not None
        assert len(objetos.listar_formas(ventana.documento[0])) == 1

        ventana.deshacer_cambio()
        assert PARRAFO in _texto(ventana)
    finally:
        _cerrar(ventana)
