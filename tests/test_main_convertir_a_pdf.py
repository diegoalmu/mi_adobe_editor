"""Pruebas de los menus "Crear PDF desde imagenes/Word" de app/main.py
(DISENO_CONVERTIR_A_PDF.md, Tarea 2).

La plataforma offscreen la fija tests/conftest.py. Las ventanas de
elegir archivos y los avisos se reemplazan con monkeypatch. La prueba
con LibreOffice real se salta si no esta instalado.
"""

import fitz
import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

import convertir_a_pdf
from main import EditorPDF

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])


def _imagen(tmp_path, nombre, ancho=60, alto=40):
    ruta = tmp_path / nombre
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, ancho, alto))
    pixmap.set_rect(pixmap.irect, (0, 128, 0))
    pixmap.save(str(ruta))
    return str(ruta)


def _avisos(monkeypatch):
    mensajes = []
    for nombre in ("information", "critical"):
        monkeypatch.setattr(
            QMessageBox, nombre,
            staticmethod(lambda _p, titulo, texto, *a, **k: mensajes.append((titulo, texto))),
        )
    return mensajes


def test_crear_pdf_desde_imagenes_lo_abre_ordenado_y_sin_nombre(monkeypatch, tmp_path):
    b = _imagen(tmp_path, "b_horizontal.png", 90, 30)
    a = _imagen(tmp_path, "a_vertical.png", 30, 90)
    monkeypatch.setattr(
        QFileDialog, "getOpenFileNames", staticmethod(lambda *x, **k: ([b, a], ""))
    )
    ventana = EditorPDF()
    try:
        ventana.crear_pdf_desde_imagenes()
        assert ventana.documento is not None
        assert len(ventana.documento) == 2
        assert ventana.ruta_actual is None
        # a_vertical va primero (orden por nombre): pagina vertical
        assert ventana.documento[0].rect.height > ventana.documento[0].rect.width
        assert ventana.documento[1].rect.width > ventana.documento[1].rect.height
        assert "Guardar como" in ventana.statusBar().currentMessage()
    finally:
        ventana.close()


def test_cancelar_la_eleccion_de_imagenes_no_hace_nada(monkeypatch):
    monkeypatch.setattr(
        QFileDialog, "getOpenFileNames", staticmethod(lambda *x, **k: ([], ""))
    )
    ventana = EditorPDF()
    try:
        ventana.crear_pdf_desde_imagenes()
        assert ventana.documento is None
    finally:
        ventana.close()


def test_imagen_rota_avisa_y_no_cambia_el_documento(monkeypatch, tmp_path):
    mensajes = _avisos(monkeypatch)
    rota = tmp_path / "rota.png"
    rota.write_text("no es imagen")
    monkeypatch.setattr(
        QFileDialog, "getOpenFileNames", staticmethod(lambda *x, **k: ([str(rota)], ""))
    )
    ventana = EditorPDF()
    try:
        ventana.crear_pdf_desde_imagenes()
        assert ventana.documento is None
        assert mensajes and "rota.png" in mensajes[-1][1]
    finally:
        ventana.close()


def test_word_sin_libreoffice_dice_como_instalarlo(monkeypatch):
    mensajes = _avisos(monkeypatch)
    llamadas = []
    monkeypatch.setattr(convertir_a_pdf, "buscar_libreoffice", lambda: None)
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName",
        staticmethod(lambda *x, **k: llamadas.append(x) or ("", "")),
    )
    ventana = EditorPDF()
    try:
        ventana.crear_pdf_desde_word()
        assert llamadas == []  # ni siquiera pide el archivo
        assert mensajes and mensajes[-1][0] == "Falta LibreOffice"
        assert "apt install libreoffice-writer-nogui" in mensajes[-1][1]
    finally:
        ventana.close()


@pytest.mark.skipif(
    convertir_a_pdf.buscar_libreoffice() is None, reason="LibreOffice no esta instalado"
)
def test_word_con_libreoffice_abre_el_pdf(monkeypatch, tmp_path):
    import docx  # viene con pdf2docx
    ruta = tmp_path / "carta.docx"
    archivo = docx.Document()
    archivo.add_paragraph("Hola desde Word")
    archivo.save(str(ruta))
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", staticmethod(lambda *x, **k: (str(ruta), ""))
    )
    ventana = EditorPDF()
    try:
        ventana.crear_pdf_desde_word()
        assert ventana.documento is not None
        assert "Hola desde Word" in str(ventana.documento[0].get_text())
    finally:
        ventana.close()
