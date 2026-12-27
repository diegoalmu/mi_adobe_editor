"""
dialogo_firma_certificado.py - Ventana "Firmar con certificado"
===============================================================

Clase DialogoFirmaCertificado (un QDialog), segun el diseno
`DISENO_FIRMA_CERTIFICADO.md` (Tarea 2). Pide:

- El tipo de certificado: **e.firma del SAT** (`.cer` + `.key`) o
  **archivo .p12 / .pfx**. Cada archivo tiene su boton "Elegir...".
- La **contrasena** (se escribe con puntos) y un **motivo** opcional.

Al dar "Firmar" la ventana intenta abrir el certificado con
`firma_certificado`. Si algo falla (contrasena, pareja, vigencia) se
muestra el aviso en espanol y la ventana sigue abierta para corregir.
Si sale bien, `firmante` y `motivo` quedan listos para que main.py
firme. La ventana NO toca el documento.

La contrasena y las rutas viven solo en esta ventana: nada se guarda
(ni en archivos de configuracion ni en el historial).
"""

from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

import firma_certificado


class DialogoFirmaCertificado(QDialog):
    """Pide certificado, contrasena y motivo; al aceptar deja `firmante` listo."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Firmar con certificado")
        self.firmante = None
        self.motivo = ""

        self.opcion_efirma = QRadioButton("e.firma del SAT (.cer + .key)")
        self.opcion_p12 = QRadioButton("Archivo .p12 / .pfx")
        self.opcion_efirma.setChecked(True)
        grupo = QButtonGroup(self)
        grupo.addButton(self.opcion_efirma)
        grupo.addButton(self.opcion_p12)

        self.campo_cer = QLineEdit()
        self.campo_key = QLineEdit()
        self.campo_p12 = QLineEdit()
        self.campo_contrasena = QLineEdit()
        self.campo_contrasena.setEchoMode(QLineEdit.EchoMode.Password)
        self.campo_motivo = QLineEdit()
        self.campo_motivo.setPlaceholderText("Opcional, por ejemplo: Acepto los terminos")

        self.formulario = QFormLayout()
        self.formulario.addRow("Certificado (.cer):", self._con_boton(
            self.campo_cer, "Elige el certificado (.cer)", "Certificado (*.cer)"))
        self.formulario.addRow("Llave privada (.key):", self._con_boton(
            self.campo_key, "Elige la llave privada (.key)", "Llave privada (*.key)"))
        self.formulario.addRow("Archivo .p12 / .pfx:", self._con_boton(
            self.campo_p12, "Elige el archivo .p12 / .pfx", "Certificado (*.p12 *.pfx)"))
        self.formulario.addRow("Contrasena:", self.campo_contrasena)
        self.formulario.addRow("Motivo:", self.campo_motivo)

        self.botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        boton_firmar = self.botones.button(QDialogButtonBox.StandardButton.Ok)
        boton_firmar.setText("Firmar")
        self.botones.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        self.botones.accepted.connect(self.intentar_firmar)
        self.botones.rejected.connect(self.reject)

        aviso = QLabel(
            "La contrasena no se guarda. El PDF firmado se guarda en un archivo nuevo."
        )
        aviso.setWordWrap(True)

        diseno = QVBoxLayout(self)
        diseno.addWidget(self.opcion_efirma)
        diseno.addWidget(self.opcion_p12)
        diseno.addLayout(self.formulario)
        diseno.addWidget(aviso)
        diseno.addWidget(self.botones)

        self.opcion_efirma.toggled.connect(self._mostrar_campos)
        self._mostrar_campos()

    def _con_boton(self, campo, titulo, filtro):
        contenedor = QWidget()
        fila = QHBoxLayout(contenedor)
        fila.setContentsMargins(0, 0, 0, 0)
        boton = QPushButton("Elegir...")

        def elegir():
            ruta, _ = QFileDialog.getOpenFileName(self, titulo, "", filtro)
            if ruta:
                campo.setText(ruta)

        boton.clicked.connect(elegir)
        fila.addWidget(campo)
        fila.addWidget(boton)
        return contenedor

    def _mostrar_campos(self):
        es_efirma = self.opcion_efirma.isChecked()
        # Filas 0 y 1: .cer y .key; fila 2: .p12 (ver __init__).
        self.formulario.setRowVisible(0, es_efirma)
        self.formulario.setRowVisible(1, es_efirma)
        self.formulario.setRowVisible(2, not es_efirma)

    def cargar_firmante(self):
        """Abre el certificado elegido. `ValueError` en espanol si algo falla."""
        contrasena = self.campo_contrasena.text()
        if self.opcion_efirma.isChecked():
            cer = self.campo_cer.text().strip()
            key = self.campo_key.text().strip()
            if not cer or not key:
                raise ValueError("Elige el certificado (.cer) y la llave privada (.key).")
            return firma_certificado.cargar_firmante_efirma(cer, key, contrasena)
        p12 = self.campo_p12.text().strip()
        if not p12:
            raise ValueError("Elige el archivo .p12 / .pfx.")
        return firma_certificado.cargar_firmante_p12(p12, contrasena)

    def intentar_firmar(self):
        """Boton "Firmar": si el certificado abre bien, cierra la ventana."""
        try:
            self.firmante = self.cargar_firmante()
        except ValueError as error:
            self.firmante = None
            QMessageBox.warning(self, "No se pudo usar el certificado", str(error))
            return
        self.motivo = self.campo_motivo.text().strip()
        self.campo_contrasena.clear()
        self.accept()
