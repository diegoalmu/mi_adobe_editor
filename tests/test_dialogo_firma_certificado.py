"""Pruebas de app/dialogo_firma_certificado.py (DISENO_FIRMA_CERTIFICADO.md, Tarea 2).

Offscreen (tests/conftest.py). El aviso `QMessageBox.warning` se
reemplaza con monkeypatch. Los certificados se generan en la prueba.
"""

from PySide6.QtWidgets import QApplication, QMessageBox

from dialogo_firma_certificado import DialogoFirmaCertificado
from test_firma_certificado import CONTRASENA, _efirma, _p12

_aplicacion = QApplication.instance() or QApplication([])


def _avisos(monkeypatch):
    mensajes = []
    monkeypatch.setattr(
        QMessageBox, "warning",
        staticmethod(lambda _padre, _titulo, texto, *a, **k: mensajes.append(texto)),
    )
    return mensajes


def test_arranca_con_efirma_y_oculta_el_p12():
    dialogo = DialogoFirmaCertificado()
    assert dialogo.opcion_efirma.isChecked()
    assert dialogo.formulario.isRowVisible(0) and dialogo.formulario.isRowVisible(1)
    assert not dialogo.formulario.isRowVisible(2)
    dialogo.opcion_p12.setChecked(True)
    assert not dialogo.formulario.isRowVisible(0)
    assert dialogo.formulario.isRowVisible(2)


def test_la_contrasena_se_escribe_con_puntos():
    from PySide6.QtWidgets import QLineEdit
    dialogo = DialogoFirmaCertificado()
    assert dialogo.campo_contrasena.echoMode() == QLineEdit.EchoMode.Password


def test_efirma_correcta_deja_el_firmante_y_borra_la_contrasena(tmp_path, monkeypatch):
    avisos = _avisos(monkeypatch)
    cer, key = _efirma(tmp_path)
    dialogo = DialogoFirmaCertificado()
    dialogo.campo_cer.setText(cer)
    dialogo.campo_key.setText(key)
    dialogo.campo_contrasena.setText(CONTRASENA)
    dialogo.campo_motivo.setText("  Acepto  ")
    dialogo.intentar_firmar()
    assert avisos == []
    assert dialogo.firmante is not None
    assert dialogo.motivo == "Acepto"
    assert dialogo.campo_contrasena.text() == ""
    assert dialogo.result() == DialogoFirmaCertificado.DialogCode.Accepted


def test_contrasena_mal_avisa_y_no_cierra(tmp_path, monkeypatch):
    avisos = _avisos(monkeypatch)
    cer, key = _efirma(tmp_path)
    dialogo = DialogoFirmaCertificado()
    dialogo.campo_cer.setText(cer)
    dialogo.campo_key.setText(key)
    dialogo.campo_contrasena.setText("mal")
    dialogo.intentar_firmar()
    assert len(avisos) == 1 and "contrasena" in avisos[0]
    assert dialogo.firmante is None
    assert dialogo.result() != DialogoFirmaCertificado.DialogCode.Accepted


def test_sin_archivos_avisa(monkeypatch):
    avisos = _avisos(monkeypatch)
    dialogo = DialogoFirmaCertificado()
    dialogo.intentar_firmar()
    assert "Elige el certificado" in avisos[0]
    dialogo.opcion_p12.setChecked(True)
    dialogo.intentar_firmar()
    assert "Elige el archivo .p12" in avisos[1]


def test_p12_correcto(tmp_path, monkeypatch):
    avisos = _avisos(monkeypatch)
    dialogo = DialogoFirmaCertificado()
    dialogo.opcion_p12.setChecked(True)
    dialogo.campo_p12.setText(_p12(tmp_path))
    dialogo.campo_contrasena.setText(CONTRASENA)
    dialogo.intentar_firmar()
    assert avisos == [] and dialogo.firmante is not None
