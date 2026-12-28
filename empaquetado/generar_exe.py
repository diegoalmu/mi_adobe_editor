"""
generar_exe.py - Genera el .exe de Windows con PyInstaller
==========================================================

Uso, desde la carpeta del proyecto y con el Python del `venv` de Windows:

    venv\\Scripts\\python empaquetado\\generar_exe.py

Opciones:

    --tesseract CARPETA   donde esta Tesseract (si no es la normal)
    --icono ARCHIVO.ico   icono propio en lugar del provisional

El resultado queda en `dist\\mi_adobe_editor\\mi_adobe_editor.exe`. Los
pasos completos estan en `EMPAQUETADO.md`.
"""

import argparse
import glob
import os
import shutil
import struct
import sys

import PyInstaller.__main__

from crear_icono import guardar_icono


NOMBRE = "mi_adobe_editor"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMPAQUETADO = os.path.join(RAIZ, "empaquetado")
CARPETA_BUILD = os.path.join(RAIZ, "build")
TESSERACT_NORMAL = r"C:\Program Files\Tesseract-OCR"

# Idiomas que pide hacer_ocr() en app/main.py ("spa+eng") y "osd", que usa
# Tesseract para saber cuanto esta torcida la pagina.
IDIOMAS = ("spa", "eng", "osd")

# Librerias de las que PyInstaller no detecta solo todos los archivos.
LIBRERIAS_COMPLETAS = ("pymupdf", "pdf2docx", "ocrmypdf", "pyhanko", "pyhanko_certvalidator")

# Tipo de recurso de Windows "grupo de iconos" (RT_GROUP_ICON).
GRUPO_DE_ICONOS = 14


def revisar_tesseract(origen):
    """Termina con un aviso si en `origen` falta Tesseract o algun idioma."""
    programa = os.path.join(origen, "tesseract.exe")
    if not os.path.exists(programa):
        sys.exit(
            f"No se encontro Tesseract en {origen}.\n"
            "Instalalo con:  winget install -e --id UB-Mannheim.TesseractOCR\n"
            "o indica su carpeta con --tesseract."
        )
    for idioma in IDIOMAS:
        datos = os.path.join(origen, "tessdata")
        if not os.path.exists(os.path.join(datos, f"{idioma}.traineddata")):
            sys.exit(
                f"A Tesseract le falta el idioma '{idioma}': descarga "
                f"{idioma}.traineddata de "
                "https://github.com/tesseract-ocr/tessdata_fast y ponlo en "
                f"{datos}"
            )


def copiar_tesseract(origen, destino):
    """Copia al paquete ya generado solo lo que hace falta de Tesseract.

    Va despues de PyInstaller: si se le pasa como datos, repite las DLL
    de Tesseract en otra carpeta y el paquete pesa 150 MB de mas.
    """
    datos = os.path.join(origen, "tessdata")
    destino_datos = os.path.join(destino, "tessdata")
    os.makedirs(destino_datos)
    for ruta in [os.path.join(origen, "tesseract.exe"), *glob.glob(os.path.join(origen, "*.dll"))]:
        shutil.copy2(ruta, destino)
    for idioma in IDIOMAS:
        shutil.copy2(os.path.join(datos, f"{idioma}.traineddata"), destino_datos)
    shutil.copy2(os.path.join(datos, "pdf.ttf"), destino_datos)
    for carpeta in ("configs", "tessconfigs"):
        shutil.copytree(os.path.join(datos, carpeta), os.path.join(destino_datos, carpeta))
    licencia = os.path.join(origen, "doc", "LICENSE")
    if os.path.exists(licencia):
        shutil.copy2(licencia, os.path.join(destino, "LICENSE"))


def preparar_icono_de_ventana(ruta_ico):
    """Crea el recurso IDI_ICON1, que es el icono que Qt pone en las ventanas.

    PyInstaller guarda las imagenes del .ico en el .exe con los numeros
    1, 2, 3..., pero les pone un nombre que Qt no busca. Este archivo es
    un indice con el nombre que Qt si busca y que apunta a las mismas
    imagenes. Un .ico guarda 16 bytes por imagen (los ultimos 4 dicen en
    que parte del archivo esta); el recurso guarda 14 (los ultimos 2 son
    el numero de la imagen).
    """
    with open(ruta_ico, "rb") as archivo:
        contenido = archivo.read()
    reservado, tipo, cuantas = struct.unpack_from("<HHH", contenido, 0)
    indice = struct.pack("<HHH", reservado, tipo, cuantas)
    for numero in range(cuantas):
        entrada = contenido[6 + 16 * numero:6 + 16 * numero + 12]
        indice += entrada + struct.pack("<H", numero + 1)
    ruta = os.path.join(CARPETA_BUILD, "icono_de_ventana.bin")
    with open(ruta, "wb") as archivo:
        archivo.write(indice)
    return ruta


def main():
    if sys.platform != "win32":
        sys.exit("Este script es solo para Windows; para Linux ve EMPAQUETADO.md.")
    opciones = argparse.ArgumentParser(description="Genera el .exe de Windows.")
    opciones.add_argument("--tesseract", default=TESSERACT_NORMAL)
    opciones.add_argument("--icono")
    elegidas = opciones.parse_args()

    os.makedirs(CARPETA_BUILD, exist_ok=True)
    revisar_tesseract(elegidas.tesseract)
    if elegidas.icono:
        icono = os.path.abspath(elegidas.icono)
    else:
        icono = guardar_icono(os.path.join(CARPETA_BUILD, "icono_provisional.ico"))
    icono_de_ventana = preparar_icono_de_ventana(icono)

    argumentos = [
        os.path.join(RAIZ, "app", "main.py"),
        "--name", NOMBRE,
        "--windowed", "--onedir", "--noconfirm",
        "--distpath", os.path.join(RAIZ, "dist"),
        "--workpath", CARPETA_BUILD,
        "--specpath", CARPETA_BUILD,
        "--icon", icono,
        "--resource", f"{icono_de_ventana},{GRUPO_DE_ICONOS},IDI_ICON1",
        "--runtime-hook", os.path.join(EMPAQUETADO, "gancho_arranque.py"),
    ]
    for libreria in LIBRERIAS_COMPLETAS:
        argumentos += ["--collect-all", libreria]
    PyInstaller.__main__.run(argumentos)
    paquete = os.path.join(RAIZ, "dist", NOMBRE)
    copiar_tesseract(elegidas.tesseract, os.path.join(paquete, "_internal", "tesseract"))
    print("Listo:", os.path.join(paquete, NOMBRE + ".exe"))


if __name__ == "__main__":
    main()
