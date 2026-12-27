"""Pruebas de la redaccion permanente en app/main.py (DISENO_REDACCION.md, Tarea 2).

La plataforma offscreen la fija tests/conftest.py. Las ventanas
(`QInputDialog.getText`, `QMessageBox.question/information` y
`QFileDialog.getSaveFileName`) se reemplazan con monkeypatch. Zoom 1.0.
"""

import fitz
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog, QMessageBox

import redaccion
from main import EditorPDF

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])

SECRETO = "Telefono 5512345678"
OTRO = "Texto que se queda"
SI = QMessageBox.StandardButton.Yes
NO = QMessageBox.StandardButton.No
CANCELAR = QMessageBox.StandardButton.Cancel


def _ventana():
    documento = fitz.open()
    pagina = documento.new_page()
    pagina.insert_text((50, 100), SECRETO, fontsize=12)
    pagina.insert_text((50, 140), OTRO, fontsize=12)
    ventana = EditorPDF()
    ventana.show()
    ventana.cargar_documento(documento, None)
    ventana.combo_herramienta.setCurrentText("Marcar para redactar")
    ventana.zoom = 1.0
    return ventana


def _cerrar(ventana):
    if ventana.documento is not None:
        ventana.documento.close()
    ventana.close()


def _texto(ventana):
    assert ventana.documento is not None
    return str(ventana.documento[0].get_text())


def _marcas(ventana):
    assert ventana.documento is not None
    return redaccion.contar_marcas(ventana.documento)


def _contestar(monkeypatch, boton):
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: boton))


def _sin_avisos(monkeypatch):
    avisos = []
    monkeypatch.setattr(
        QMessageBox, "information",
        staticmethod(lambda _p, titulo, texto, *a, **k: avisos.append((titulo, texto))),
    )
    return avisos


def _marcar_secreto(ventana):
    ventana.al_seleccionar_rectangulo(0, QRect(45, 85, 200, 20))


def test_arrastrar_marca_sin_borrar_y_aplicar_borra(monkeypatch):
    _sin_avisos(monkeypatch)
    ventana = _ventana()
    try:
        _marcar_secreto(ventana)
        assert _marcas(ventana) == 1
        assert "5512345678" in _texto(ventana)
        assert ventana.historial.descripcion_deshacer() == "Marcar para redactar"

        _contestar(monkeypatch, SI)
        assert ventana.aplicar_redacciones() is True
        assert "5512345678" not in _texto(ventana)
        assert OTRO in _texto(ventana)
        assert ventana.historial.descripcion_deshacer() == "Aplicar redacciones"

        ventana.deshacer_cambio()
        assert "5512345678" in _texto(ventana)
    finally:
        _cerrar(ventana)


def test_decir_que_no_al_aplicar_no_borra(monkeypatch):
    ventana = _ventana()
    try:
        _marcar_secreto(ventana)
        _contestar(monkeypatch, NO)
        assert ventana.aplicar_redacciones() is False
        assert "5512345678" in _texto(ventana)
        assert _marcas(ventana) == 1
    finally:
        _cerrar(ventana)


def test_clic_sobre_una_marca_la_quita(monkeypatch):
    ventana = _ventana()
    try:
        _marcar_secreto(ventana)
        ventana.al_seleccionar_rectangulo(0, QRect(100, 95, 1, 1))
        assert _marcas(ventana) == 0
        assert ventana.historial.descripcion_deshacer() == "Quitar marca de redaccion"
    finally:
        _cerrar(ventana)


def test_buscar_texto_marca_todas_y_sin_resultados_no_deja_paso(monkeypatch):
    avisos = _sin_avisos(monkeypatch)
    ventana = _ventana()
    try:
        monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("no existe", True)))
        ventana.buscar_texto_para_redactar()
        assert _marcas(ventana) == 0
        assert ventana.historial.descripcion_deshacer() is None
        assert avisos[-1][0] == "Sin resultados"

        monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("5512345678", True)))
        ventana.buscar_texto_para_redactar()
        assert _marcas(ventana) == 1
        assert ventana.historial.descripcion_deshacer() == "Marcar texto para redactar"
    finally:
        _cerrar(ventana)


def test_guardar_con_marcas_pregunta_y_si_aplica_antes(monkeypatch, tmp_path):
    _sin_avisos(monkeypatch)
    ruta = tmp_path / "limpio.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(ruta), "")))
    ventana = _ventana()
    try:
        _marcar_secreto(ventana)
        _contestar(monkeypatch, SI)
        ventana.guardar_como()
        assert ruta.exists()
        guardado = fitz.open(str(ruta))
        assert "5512345678" not in str(guardado[0].get_text())
        assert b"5512345678" not in ruta.read_bytes()
        guardado.close()
    finally:
        _cerrar(ventana)


def test_guardar_y_cancelar_no_guarda(monkeypatch, tmp_path):
    ruta = tmp_path / "no.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(ruta), "")))
    ventana = _ventana()
    try:
        _marcar_secreto(ventana)
        _contestar(monkeypatch, CANCELAR)
        ventana.guardar_como()
        assert not ruta.exists()
        assert _marcas(ventana) == 1
    finally:
        _cerrar(ventana)
