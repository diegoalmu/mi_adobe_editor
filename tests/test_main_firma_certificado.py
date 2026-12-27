"""Pruebas de "Firmar con certificado" en app/main.py (DISENO_FIRMA_CERTIFICADO.md, Tarea 2).

Offscreen (tests/conftest.py). La ventana de certificado se reemplaza
por una falsa que ya trae un firmante de prueba; `getSaveFileName` y
`QMessageBox.question` se reemplazan con monkeypatch.
"""

import fitz
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox

import firma_certificado
import main
from main import EditorPDF
from test_firma_certificado import CONTRASENA, _efirma

_aplicacion = QApplication.instance() or QApplication([])


def _ventana(tmp_path):
    ruta = tmp_path / "contrato.pdf"
    documento = fitz.open()
    documento.new_page(width=595, height=842).insert_text((50, 100), "Contrato")
    documento.save(str(ruta))
    ventana = EditorPDF()
    ventana.show()
    ventana.cargar_documento(fitz.open(str(ruta)), str(ruta))
    ventana.combo_herramienta.setCurrentText("Firmar con certificado")
    ventana.zoom = 1.0
    return ventana, ruta


def _cerrar(ventana):
    if ventana.documento is not None:
        ventana.documento.close()
    ventana.close()


def _dialogo_falso(monkeypatch, firmante, aceptar=True):
    class Falso:
        def __init__(self, _padre=None):
            self.firmante = firmante if aceptar else None
            self.motivo = "Acepto"

        def exec(self):
            return QDialog.DialogCode.Accepted if aceptar else QDialog.DialogCode.Rejected

    monkeypatch.setattr(main, "DialogoFirmaCertificado", Falso)


def _guardar_en(monkeypatch, ruta):
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(ruta), ""))
    )


def _contestar(monkeypatch, si, preguntas=None):
    boton = QMessageBox.StandardButton.Yes if si else QMessageBox.StandardButton.No

    def pregunta(*args, **kwargs):
        if preguntas is not None:
            preguntas.append(args[1])
        return boton

    monkeypatch.setattr(QMessageBox, "question", staticmethod(pregunta))


def _firmante(tmp_path):
    cer, key = _efirma(tmp_path)
    return firma_certificado.cargar_firmante_efirma(cer, key, CONTRASENA)


def test_la_herramienta_esta_en_el_desplegable(tmp_path):
    ventana, _ = _ventana(tmp_path)
    assert "Firmar con certificado" in EditorPDF.HERRAMIENTAS
    assert ventana.combo_herramienta.currentText() == "Firmar con certificado"
    _cerrar(ventana)


def test_un_clic_firma_en_un_archivo_nuevo_y_lo_abre(tmp_path, monkeypatch):
    ventana, ruta = _ventana(tmp_path)
    original = ruta.read_bytes()
    destino = tmp_path / "contrato_firmado.pdf"
    _dialogo_falso(monkeypatch, _firmante(tmp_path))
    _guardar_en(monkeypatch, destino)
    ventana.al_seleccionar_rectangulo(0, QRect(300, 700, 1, 1))
    assert ruta.read_bytes() == original  # el original no se toca
    assert ventana.ruta_actual == str(destino)
    firmas = firma_certificado.verificar_firmas(destino.read_bytes())
    assert len(firmas) == 1 and firmas[0]["integra"]
    assert ventana.documento is not None
    widget = next(iter(ventana.documento[0].widgets()))
    caja = fitz.Rect(widget.rect)
    assert abs(caja.width - 200) < 1 and abs(caja.height - 60) < 1
    assert abs(caja.x0 + caja.width / 2 - 300) < 1
    _cerrar(ventana)


def test_un_recuadro_arrastrado_se_respeta(tmp_path, monkeypatch):
    ventana, _ = _ventana(tmp_path)
    recuadro = ventana.recuadro_de_firma(0, fitz.Rect(50, 50, 250, 120))
    assert recuadro == fitz.Rect(50, 50, 250, 120)
    # Un clic en la esquina no se sale de la pagina.
    recuadro = ventana.recuadro_de_firma(0, fitz.Rect(590, 840, 590, 840))
    assert recuadro == fitz.Rect(395, 782, 595, 842)
    _cerrar(ventana)


def test_cancelar_la_ventana_no_hace_nada(tmp_path, monkeypatch):
    ventana, ruta = _ventana(tmp_path)
    _dialogo_falso(monkeypatch, None, aceptar=False)
    llamado = []
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: llamado.append(1) or ("", ""))
    )
    ventana.al_seleccionar_rectangulo(0, QRect(300, 700, 1, 1))
    assert llamado == [] and ventana.ruta_actual == str(ruta)
    _cerrar(ventana)


def test_no_deja_firmar_encima_del_pdf_abierto(tmp_path, monkeypatch):
    ventana, ruta = _ventana(tmp_path)
    original = ruta.read_bytes()
    _dialogo_falso(monkeypatch, _firmante(tmp_path))
    _guardar_en(monkeypatch, ruta)
    avisos = []
    monkeypatch.setattr(
        QMessageBox, "warning", staticmethod(lambda *a, **k: avisos.append(a[1]))
    )
    ventana.al_seleccionar_rectangulo(0, QRect(300, 700, 1, 1))
    assert avisos == ["Elige otro nombre"]
    assert ruta.read_bytes() == original
    _cerrar(ventana)


def _abrir_firmado(tmp_path, monkeypatch):
    ventana, _ = _ventana(tmp_path)
    destino = tmp_path / "contrato_firmado.pdf"
    _dialogo_falso(monkeypatch, _firmante(tmp_path))
    _guardar_en(monkeypatch, destino)
    ventana.al_seleccionar_rectangulo(0, QRect(300, 700, 1, 1))
    return ventana, destino


def test_guardar_un_pdf_firmado_pregunta_y_no_contestar_no_guarda(tmp_path, monkeypatch):
    ventana, destino = _abrir_firmado(tmp_path, monkeypatch)
    firmado = destino.read_bytes()
    preguntas = []
    _contestar(monkeypatch, False, preguntas)
    ventana.guardar()
    assert preguntas == ["PDF firmado"]
    assert destino.read_bytes() == firmado
    _cerrar(ventana)


def test_guardar_un_pdf_firmado_contestando_si_guarda(tmp_path, monkeypatch):
    ventana, destino = _abrir_firmado(tmp_path, monkeypatch)
    firmado = destino.read_bytes()
    _contestar(monkeypatch, True)
    ventana.guardar()
    assert destino.read_bytes() != firmado
    _cerrar(ventana)


def test_guardar_un_pdf_sin_firmas_no_pregunta(tmp_path, monkeypatch):
    ventana, _ = _ventana(tmp_path)
    preguntas = []
    _contestar(monkeypatch, True, preguntas)
    ventana.guardar()
    assert preguntas == []
    _cerrar(ventana)
