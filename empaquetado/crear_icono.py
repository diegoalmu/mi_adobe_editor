"""
crear_icono.py - Icono PROVISIONAL del programa para el .exe de Windows
=======================================================================

Dibuja una hoja con la esquina doblada, una franja roja "PDF" y un lapiz,
sobre un cuadro azul, y la guarda como `.ico` con todos los tamanos que
usa Windows. Lo llama `generar_exe.py`; el resultado va en `build/`, que
no se sube al repositorio.

Es provisional: el definitivo lo disena Diego y se usa con
`generar_exe.py --icono ruta\\al\\icono.ico`.
"""

import os

from PIL import Image, ImageDraw, ImageFont


# Se dibuja en grande y Pillow lo reduce a cada tamano.
LADO = 1024
TAMANOS = (16, 20, 24, 32, 40, 48, 64, 128, 256)

AZUL = (31, 78, 140, 255)
BLANCO = (255, 255, 255, 255)
GRIS = (196, 208, 224, 255)
ROJO = (200, 40, 45, 255)
AMARILLO = (247, 181, 40, 255)
MADERA = (240, 214, 170, 255)
GRAFITO = (50, 50, 50, 255)


def dibujar_icono():
    """La imagen del icono (RGBA, LADO x LADO, fondo transparente)."""
    imagen = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    lapiz = ImageDraw.Draw(imagen)
    lapiz.rounded_rectangle((16, 16, 1008, 1008), radius=190, fill=AZUL)

    # Hoja con la esquina superior derecha doblada.
    lapiz.polygon(
        [(230, 130), (620, 130), (800, 310), (800, 894), (230, 894)], fill=BLANCO
    )
    lapiz.polygon([(620, 130), (800, 310), (620, 310)], fill=GRIS)

    # Franja "PDF".
    lapiz.rectangle((150, 420, 700, 650), fill=ROJO)
    try:
        fuente = ImageFont.truetype("arialbd.ttf", 215)
    except OSError:
        fuente = ImageFont.load_default(215)
    lapiz.text((425, 535), "PDF", font=fuente, fill=BLANCO, anchor="mm")

    # Lapiz en diagonal: punta abajo a la izquierda.
    lapiz.polygon([(850, 520), (945, 615), (665, 895), (570, 800)], fill=AMARILLO)
    lapiz.polygon([(570, 800), (665, 895), (520, 945)], fill=MADERA)
    lapiz.polygon([(540, 880), (585, 925), (520, 945)], fill=GRAFITO)
    return imagen


def guardar_icono(ruta):
    """Guarda el icono provisional en `ruta` (.ico) y devuelve la ruta."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    dibujar_icono().save(ruta, sizes=[(lado, lado) for lado in TAMANOS])
    return ruta
