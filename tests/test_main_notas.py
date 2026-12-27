"""Pruebas de la herramienta "Nota (comentario)" en app/main.py (DISENO_NOTAS.md, Tarea 2).

La plataforma offscreen la fija tests/conftest.py. La ventana para
escribir la nota (`QInputDialog.getMultiLineText`) se reemplaza con
monkeypatch para que las pruebas no se queden esperando. El zoom de
pruebas es 1.0: pixeles del visor == puntos del PDF.
"""

import fitz
from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QApplication, QInputDialog

import notas
from main import EditorPDF

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])

HERRAMIENTA_NOTA = "Nota (comentario)"


def _ventana():
    documento = fitz.open()
    documento.new_page(width=595, height=842)
    ventana = EditorPDF()
    ventana.show()
    ventana.cargar_documento(documento, None)
    ventana.combo_herramienta.setCurrentText(HERRAMIENTA_NOTA)
    ventana.zoom = 1.0
    return ventana


def _cerrar(ventana):
    if ventana.documento is not None:
        ventana.documento.close()
    ventana.close()


def _respuesta(monkeypatch, texto, ok=True, recibidos=None):
    """Hace que la ventana de la nota conteste `texto` (y guarda lo que mostro)."""
    def falsa(_padre, _titulo, _etiqueta, texto_inicial="", *args, **kwargs):
        if recibidos is not None:
            recibidos.append(texto_inicial)
        return texto, ok
    monkeypatch.setattr(QInputDialog, "getMultiLineText", staticmethod(falsa))


def _notas(ventana):
    assert ventana.documento is not None
    return notas.listar_notas(ventana.documento[0])


def _clic(x, y):
    return QRect(x, y, 1, 1)


def test_la_herramienta_esta_en_el_desplegable():
    ventana = _ventana()
    try:
        assert ventana.combo_herramienta.currentText() == HERRAMIENTA_NOTA
    finally:
        _cerrar(ventana)


def test_clic_en_vacio_crea_la_nota_con_un_paso_de_deshacer(monkeypatch):
    ventana = _ventana()
    try:
        _respuesta(monkeypatch, "Llamar al cliente\nel lunes")
        ventana.al_seleccionar_rectangulo(0, _clic(200, 300))
        assert [n["texto"] for n in _notas(ventana)] == ["Llamar al cliente\nel lunes"]
        assert ventana.historial.descripcion_deshacer() == "Agregar nota"

        ventana.deshacer_cambio()
        assert _notas(ventana) == []
    finally:
        _cerrar(ventana)


def test_cancelar_o_dejar_vacio_no_crea_nada(monkeypatch):
    ventana = _ventana()
    try:
        _respuesta(monkeypatch, "algo", ok=False)
        ventana.al_seleccionar_rectangulo(0, _clic(200, 300))
        _respuesta(monkeypatch, "   ")
        ventana.al_seleccionar_rectangulo(0, _clic(200, 300))
        assert _notas(ventana) == []
        assert ventana.historial.descripcion_deshacer() is None
    finally:
        _cerrar(ventana)


def test_clic_sobre_la_nota_muestra_su_texto_y_lo_cambia(monkeypatch):
    ventana = _ventana()
    try:
        _respuesta(monkeypatch, "viejo")
        ventana.al_seleccionar_rectangulo(0, _clic(200, 300))
        recibidos = []
        _respuesta(monkeypatch, "nuevo", recibidos=recibidos)
        ventana.al_seleccionar_rectangulo(0, _clic(205, 305))
        assert recibidos == ["viejo"]
        assert [n["texto"] for n in _notas(ventana)] == ["nuevo"]
        assert ventana.historial.descripcion_deshacer() == "Cambiar nota"
    finally:
        _cerrar(ventana)


def test_vaciar_el_texto_borra_la_nota_y_ctrl_z_la_regresa(monkeypatch):
    ventana = _ventana()
    try:
        _respuesta(monkeypatch, "se va")
        ventana.al_seleccionar_rectangulo(0, _clic(200, 300))
        _respuesta(monkeypatch, "")
        ventana.al_seleccionar_rectangulo(0, _clic(205, 305))
        assert _notas(ventana) == []
        assert ventana.historial.descripcion_deshacer() == "Borrar nota"

        ventana.deshacer_cambio()
        assert [n["texto"] for n in _notas(ventana)] == ["se va"]
    finally:
        _cerrar(ventana)


def test_aceptar_sin_cambios_no_deja_paso_de_deshacer(monkeypatch):
    ventana = _ventana()
    try:
        _respuesta(monkeypatch, "igual")
        ventana.al_seleccionar_rectangulo(0, _clic(200, 300))
        ventana.al_seleccionar_rectangulo(0, _clic(205, 305))
        assert ventana.historial.puede_deshacer()
        ventana.deshacer_cambio()
        assert ventana.historial.descripcion_deshacer() is None
    finally:
        _cerrar(ventana)


def test_texto_de_nota_en_el_icono_y_none_lejos(monkeypatch):
    ventana = _ventana()
    try:
        _respuesta(monkeypatch, "para leer")
        ventana.al_seleccionar_rectangulo(0, _clic(200, 300))
        nota = _notas(ventana)[0]
        centro = nota["bbox"].tl + (8, 8)
        assert ventana.texto_de_nota_en(0, QPoint(int(centro.x), int(centro.y))) == "para leer"
        assert ventana.texto_de_nota_en(0, QPoint(400, 600)) is None
    finally:
        _cerrar(ventana)
