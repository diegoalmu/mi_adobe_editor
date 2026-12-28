"""Pruebas del tamano con el que abre la ventana principal de app/main.py.

La plataforma offscreen la fija tests/conftest.py.
"""

from PySide6.QtCore import QSize
from PySide6.QtWidgets import QApplication

from main import MARGEN_VENTANA, TAMANO_NORMAL, EditorPDF, tamano_inicial

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])


def test_en_una_pantalla_grande_abre_con_el_tamano_normal():
    assert tamano_inicial(QSize(1920, 1040)) == TAMANO_NORMAL


def test_en_una_pantalla_baja_se_reduce_solo_el_alto():
    # La pantalla de Diego: 1536 x 864 menos la barra de tareas.
    assert tamano_inicial(QSize(1536, 816)) == QSize(1100, 816 - MARGEN_VENTANA)


def test_la_ventana_cabe_en_la_pantalla():
    ventana = EditorPDF()
    libre = ventana.screen().availableGeometry()
    assert ventana.width() + MARGEN_VENTANA <= libre.width()
    assert ventana.height() + MARGEN_VENTANA <= libre.height()
