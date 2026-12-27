"""Pruebas del menu "Exportar tablas a Excel" de app/main.py (DISENO_EXCEL.md, Tarea 2).

La plataforma offscreen la fija tests/conftest.py. Las ventanas
(`QFileDialog.getSaveFileName` y `QMessageBox.information`) se
reemplazan con monkeypatch para que las pruebas no se queden esperando.
"""

import fitz
from openpyxl import load_workbook
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from main import EditorPDF

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])


def _documento(con_tabla=True):
    documento = fitz.open()
    pagina = documento.new_page()
    if con_tabla:
        for i, fila in enumerate([["Clave", "Precio"], ["CTNW-500W", "$1,200.00"]]):
            for j, texto in enumerate(fila):
                rect = fitz.Rect(50 + j * 150, 100 + i * 25, 200 + j * 150, 125 + i * 25)
                pagina.draw_rect(rect, color=(0, 0, 0), width=1)
                pagina.insert_text((rect.x0 + 4, rect.y1 - 8), texto, fontsize=11)
    return documento


def _ventana(documento):
    ventana = EditorPDF()
    ventana.cargar_documento(documento, None)
    return ventana


def _avisos(monkeypatch):
    mensajes = []
    monkeypatch.setattr(
        QMessageBox, "information",
        staticmethod(lambda _padre, titulo, texto, *args, **kwargs: mensajes.append((titulo, texto))),
    )
    return mensajes


def _guardar_en(monkeypatch, ruta, llamadas=None):
    def falsa(*args, **kwargs):
        if llamadas is not None:
            llamadas.append(args)
        return (ruta, "")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(falsa))


def test_el_menu_existe():
    ventana = _ventana(_documento())
    try:
        textos = [
            accion.text()
            for menu in ventana.menuBar().actions()
            if menu.menu() is not None
            for accion in menu.menu().actions()  # type: ignore[union-attr]
        ]
        assert "Exportar tablas a Excel (.xlsx)..." in textos
    finally:
        ventana.close()


def test_exporta_y_agrega_la_extension(monkeypatch, tmp_path):
    mensajes = _avisos(monkeypatch)
    _guardar_en(monkeypatch, str(tmp_path / "cotizacion"))
    ventana = _ventana(_documento())
    try:
        ventana.exportar_tablas_a_excel()
        ruta = tmp_path / "cotizacion.xlsx"
        assert ruta.exists()
        hoja = load_workbook(ruta).active
        assert hoja is not None
        assert hoja["A2"].value == "CTNW-500W"
        assert hoja["B2"].value == 1200
        assert mensajes and mensajes[-1][0] == "Listo"
        assert "1 tabla" in mensajes[-1][1]
    finally:
        ventana.close()


def test_sin_tablas_avisa_y_no_pregunta_donde_guardar(monkeypatch, tmp_path):
    mensajes = _avisos(monkeypatch)
    llamadas = []
    _guardar_en(monkeypatch, str(tmp_path / "nada.xlsx"), llamadas)
    ventana = _ventana(_documento(con_tabla=False))
    try:
        ventana.exportar_tablas_a_excel()
        assert llamadas == []
        assert not (tmp_path / "nada.xlsx").exists()
        assert mensajes and mensajes[-1][0] == "Sin tablas"
    finally:
        ventana.close()


def test_cancelar_no_crea_nada(monkeypatch, tmp_path):
    mensajes = _avisos(monkeypatch)
    _guardar_en(monkeypatch, "")
    ventana = _ventana(_documento())
    try:
        ventana.exportar_tablas_a_excel()
        assert list(tmp_path.iterdir()) == []
        assert mensajes == []
    finally:
        ventana.close()
