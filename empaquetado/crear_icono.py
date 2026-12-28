"""
crear_icono.py - Icono del programa para el .exe de Windows
===========================================================

Guarda aqui el diseno que eligio Diego (2026-12-27), escrito como SVG:
cuadro rojo, hoja blanca con la esquina doblada, "PDF" y una pluma. Qt lo
dibuja en grande y Pillow lo guarda como `.ico` con todos los tamanos que
usa Windows. Lo llama `generar_exe.py`; el resultado va en `build/`, que
no se sube al repositorio.
"""

import os

from PIL import Image
from PySide6.QtCore import QByteArray
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


# Se dibuja en grande y Pillow lo reduce a cada tamano.
LADO = 1024
TAMANOS = (16, 20, 24, 32, 40, 48, 64, 128, 256)

DISENO = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 160">
  <rect width="160" height="160" rx="32" fill="#C8372D"/>
  <path d="M44 30 H100 L120 50 V130 H44 Z" fill="#FFFFFF"/>
  <path d="M100 30 V50 H120 Z" fill="#F2C4BF"/>
  <text x="78" y="84" text-anchor="middle" font-family="Segoe UI"
        font-size="22" font-weight="bold" fill="#C8372D">PDF</text>
  <path d="M66 116 L106 76 L114 84 L74 124 L62 128 Z" fill="#2B2B2B"/>
  <path d="M106 76 L110 72 L118 80 L114 84 Z" fill="#F2B233"/>
</svg>
"""


def dibujar_icono():
    """La imagen del icono (RGBA, LADO x LADO, fondo transparente)."""
    # Qt necesita una aplicacion para poder escribir el texto del SVG.
    aplicacion = QGuiApplication.instance() or QGuiApplication([])
    imagen = QImage(LADO, LADO, QImage.Format.Format_RGBA8888)
    imagen.fill(0)
    pintor = QPainter(imagen)
    QSvgRenderer(QByteArray(DISENO.encode("utf-8"))).render(pintor)
    pintor.end()
    del aplicacion
    return Image.frombytes("RGBA", (LADO, LADO), bytes(imagen.constBits()))


def guardar_icono(ruta):
    """Guarda el icono en `ruta` (.ico) y devuelve la ruta."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    dibujar_icono().save(ruta, sizes=[(lado, lado) for lado in TAMANOS])
    return ruta
