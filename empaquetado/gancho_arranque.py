"""
gancho_arranque.py - Se ejecuta dentro del .exe, antes que app/main.py
======================================================================

Es un "runtime hook" de PyInstaller: `generar_exe.py` lo mete en el
.exe. Prepara dos cosas que solo hacen falta en el programa empaquetado,
para no tocar el codigo de la app:

1. **Tesseract incluido:** agrega al PATH del programa (no al de
   Windows) la carpeta `tesseract` que va dentro del paquete, para que
   ocrmypdf lo encuentre sin instalar nada en la PC.
2. **Sin ventanas negras:** el .exe no tiene consola, y Windows abriria
   una por cada programa de consola que se lance (Tesseract en cada
   pagina del OCR, LibreOffice). Se lanzan todos con CREATE_NO_WINDOW.
"""

import os
import subprocess
import sys


def _agregar_tesseract_al_path():
    carpeta = os.path.join(sys._MEIPASS, "tesseract")  # type: ignore[attr-defined]
    os.environ["PATH"] = carpeta + os.pathsep + os.environ.get("PATH", "")


def _lanzar_programas_sin_consola():
    iniciar_original = subprocess.Popen.__init__

    def iniciar_sin_consola(self, *args, **kwargs):
        kwargs["creationflags"] = (
            kwargs.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
        )
        iniciar_original(self, *args, **kwargs)

    subprocess.Popen.__init__ = iniciar_sin_consola


_agregar_tesseract_al_path()
_lanzar_programas_sin_consola()
