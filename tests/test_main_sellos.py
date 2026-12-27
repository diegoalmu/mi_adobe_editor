"""Pruebas de las herramientas de sellos en app/main.py (DISENO_SELLOS.md, Tarea 2).

La plataforma offscreen la fija tests/conftest.py. Las ventanas
(`QInputDialog.getItem`, `QFileDialog.getOpenFileName` y
`QMessageBox.question`) se reemplazan con monkeypatch para que las
pruebas no se queden esperando. El zoom de pruebas es 1.0.
"""

import fitz
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog, QMessageBox

import sellos
from main import EditorPDF

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])


def _ventana(herramienta="Sello de texto"):
    documento = fitz.open()
    documento.new_page(width=595, height=842)
    ventana = EditorPDF()
    ventana.show()
    ventana.cargar_documento(documento, None)
    ventana.combo_herramienta.setCurrentText(herramienta)
    ventana.zoom = 1.0
    return ventana


def _cerrar(ventana):
    if ventana.documento is not None:
        ventana.documento.close()
    ventana.close()


def _elegir_texto(monkeypatch, texto, ok=True):
    monkeypatch.setattr(
        QInputDialog, "getItem", staticmethod(lambda *args, **kwargs: (texto, ok))
    )


def _contestar(monkeypatch, si):
    boton = QMessageBox.StandardButton.Yes if si else QMessageBox.StandardButton.No
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *args, **kwargs: boton))


def _sellos(ventana):
    assert ventana.documento is not None
    return sellos.listar_sellos(ventana.documento[0])


def _clic(x, y):
    return QRect(x, y, 1, 1)


def _colores(ventana, rect):
    assert ventana.documento is not None
    pixmap = ventana.documento[0].get_pixmap(clip=rect)
    muestras = pixmap.samples
    return [tuple(muestras[i:i + 3]) for i in range(0, len(muestras), pixmap.n)]


def test_las_dos_herramientas_estan_en_el_desplegable():
    ventana = _ventana()
    try:
        textos = [ventana.combo_herramienta.itemText(i)
                  for i in range(ventana.combo_herramienta.count())]
        assert "Sello de texto" in textos and "Sello de imagen" in textos
    finally:
        _cerrar(ventana)


def test_clic_pone_el_sello_elegido_con_un_paso_de_deshacer(monkeypatch):
    ventana = _ventana()
    try:
        _elegir_texto(monkeypatch, "PAGADO")
        ventana.al_seleccionar_rectangulo(0, _clic(300, 400))
        assert [s["texto"] for s in _sellos(ventana)] == ["PAGADO"]
        assert ventana.historial.descripcion_deshacer() == "Agregar sello"
        ventana.deshacer_cambio()
        assert _sellos(ventana) == []
    finally:
        _cerrar(ventana)


def test_texto_propio_sale_en_rojo(monkeypatch):
    ventana = _ventana()
    try:
        _elegir_texto(monkeypatch, "Entregado")
        ventana.al_seleccionar_rectangulo(0, _clic(300, 400))
        caja = _sellos(ventana)[0]["bbox"]
        rojos = [c for c in _colores(ventana, caja) if c[0] > 150 and c[1] < 60 and c[2] < 60]
        assert len(rojos) > 100
    finally:
        _cerrar(ventana)


def test_cancelar_no_deja_nada(monkeypatch):
    ventana = _ventana()
    try:
        _elegir_texto(monkeypatch, "PAGADO", ok=False)
        ventana.al_seleccionar_rectangulo(0, _clic(300, 400))
        assert _sellos(ventana) == []
        assert ventana.historial.descripcion_deshacer() is None
    finally:
        _cerrar(ventana)


def test_cuadro_arrastrado_pone_el_sello_dentro(monkeypatch):
    ventana = _ventana()
    try:
        _elegir_texto(monkeypatch, "APROBADO")
        ventana.al_seleccionar_rectangulo(0, QRect(100, 100, 300, 200))
        caja = _sellos(ventana)[0]["bbox"]
        assert (fitz.Rect(100, 100, 400, 300) + (-1, -1, 1, 1)).contains(caja)
        assert caja.width > 250
    finally:
        _cerrar(ventana)


def test_sello_de_imagen(monkeypatch, tmp_path):
    ruta = tmp_path / "logo.png"
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 30, 30))
    pixmap.set_rect(pixmap.irect, (0, 0, 255))
    pixmap.save(str(ruta))
    ventana = _ventana("Sello de imagen")
    try:
        monkeypatch.setattr(
            QFileDialog, "getOpenFileName",
            staticmethod(lambda *args, **kwargs: (str(ruta), "")),
        )
        ventana.al_seleccionar_rectangulo(0, _clic(200, 200))
        assert [s["texto"] for s in _sellos(ventana)] == ["logo.png"]
        assert ventana.historial.descripcion_deshacer() == "Agregar sello"
    finally:
        _cerrar(ventana)


def test_clic_sobre_un_sello_y_si_lo_borra_no_lo_deja(monkeypatch):
    ventana = _ventana()
    try:
        _elegir_texto(monkeypatch, "URGENTE")
        ventana.al_seleccionar_rectangulo(0, _clic(300, 400))

        _contestar(monkeypatch, si=False)
        ventana.al_seleccionar_rectangulo(0, _clic(300, 400))
        assert len(_sellos(ventana)) == 1
        assert ventana.historial.descripcion_deshacer() == "Agregar sello"

        _contestar(monkeypatch, si=True)
        ventana.al_seleccionar_rectangulo(0, _clic(300, 400))
        assert _sellos(ventana) == []
        assert ventana.historial.descripcion_deshacer() == "Borrar sello"

        ventana.deshacer_cambio()
        assert [s["texto"] for s in _sellos(ventana)] == ["URGENTE"]
    finally:
        _cerrar(ventana)
