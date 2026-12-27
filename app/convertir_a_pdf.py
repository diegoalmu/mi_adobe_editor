"""
convertir_a_pdf.py - Crear un PDF nuevo desde imagenes o desde Word
===================================================================

Funciones para armar un PDF nuevo con una o varias imagenes (PNG, JPG)
y para convertir un documento de Word (.docx, .doc, .odt, .rtf) con
LibreOffice, siguiendo `DISENO_CONVERTIR_A_PDF.md` (Tarea 1). Este
modulo NO crea ventanas: se prueba sin Qt con
`tests/test_convertir_a_pdf.py`.

Las dos funciones devuelven un `fitz.Document` EN MEMORIA (sin archivo
en disco): main.py lo abre en el editor y el usuario lo guarda con
"Guardar como".
"""

import os
import shutil
import subprocess
import tempfile

import fitz  # PyMuPDF


# Pagina tamano carta (8.5 x 11 pulgadas) y margen de media pulgada.
ANCHO_CARTA = 612
ALTO_CARTA = 792
MARGEN = 36

# Extensiones de documento que se mandan a LibreOffice.
EXTENSIONES_WORD = (".docx", ".doc", ".odt", ".rtf")

# Segundos que se espera a LibreOffice antes de darse por vencido.
TIEMPO_MAXIMO_LIBREOFFICE = 120

# Lugares donde suele quedar LibreOffice en Windows (en Linux basta el PATH).
_RUTAS_WINDOWS = (
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
)

MENSAJE_SIN_LIBREOFFICE = (
    "Para convertir Word a PDF hace falta LibreOffice, y no esta instalado.\n\n"
    "En Linux (Debian/Ubuntu), en una terminal:\n"
    "    sudo apt install libreoffice-writer-nogui\n\n"
    "En Windows: instala LibreOffice desde https://es.libreoffice.org/descarga/"
)


def imagenes_a_pdf(rutas):
    """Un PDF nuevo con una pagina tamano carta por imagen, en el orden dado.

    Cada pagina es vertical u horizontal segun la imagen, y la imagen va
    dentro de un margen de media pulgada, centrada y sin deformarse.
    Antes de crear nada se leen TODAS las imagenes: si alguna no se puede
    leer, `ValueError` con su nombre. Lista vacia: `ValueError`.
    """
    if not rutas:
        raise ValueError("No se eligio ninguna imagen.")
    tamanos = []
    for ruta in rutas:
        try:
            imagen = fitz.Pixmap(ruta)
        except Exception as error:
            raise ValueError(
                f"No se pudo leer la imagen {os.path.basename(ruta)}: {error}"
            ) from error
        tamanos.append((imagen.width, imagen.height))

    documento = fitz.open()
    for ruta, (ancho, alto) in zip(rutas, tamanos):
        if ancho > alto:
            pagina = documento.new_page(width=ALTO_CARTA, height=ANCHO_CARTA)
        else:
            pagina = documento.new_page(width=ANCHO_CARTA, height=ALTO_CARTA)
        area = pagina.rect + (MARGEN, MARGEN, -MARGEN, -MARGEN)
        # keep_proportion=True (el valor normal) centra sin deformar.
        pagina.insert_image(area, filename=ruta, keep_proportion=True)
    return documento


def buscar_libreoffice():
    """La ruta del programa `soffice` de LibreOffice, o None si no esta instalado."""
    for nombre in ("soffice", "libreoffice"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    for ruta in _RUTAS_WINDOWS:
        if os.path.exists(ruta):
            return ruta
    return None


def word_a_pdf(ruta, programa=None):
    """Convierte un documento de Word con LibreOffice y lo devuelve como PDF en memoria.

    Trabaja en una carpeta temporal que se borra al terminar, con un
    perfil de LibreOffice propio (asi no choca con un LibreOffice que el
    usuario tenga abierto). `ValueError` en espanol si no hay LibreOffice
    (con el comando para instalarlo), si el archivo no es de Word o si la
    conversion falla.
    """
    if not os.path.isfile(ruta):
        raise ValueError(f"No existe el archivo {os.path.basename(ruta)}.")
    if not ruta.lower().endswith(EXTENSIONES_WORD):
        raise ValueError(
            "Ese archivo no es un documento de Word (.docx, .doc, .odt o .rtf)."
        )
    programa = programa or buscar_libreoffice()
    if programa is None:
        raise ValueError(MENSAJE_SIN_LIBREOFFICE)

    carpeta = tempfile.mkdtemp(prefix="mi_adobe_word_")
    try:
        perfil = "file://" + os.path.join(carpeta, "perfil").replace("\\", "/")
        if not perfil.startswith("file:///"):
            perfil = perfil.replace("file://", "file:///", 1)  # rutas de Windows
        try:
            resultado = subprocess.run(
                [
                    programa, f"-env:UserInstallation={perfil}", "--headless",
                    "--convert-to", "pdf", "--outdir", carpeta, ruta,
                ],
                capture_output=True, text=True, timeout=TIEMPO_MAXIMO_LIBREOFFICE,
            )
        except subprocess.TimeoutExpired as error:
            raise ValueError("LibreOffice tardo demasiado en convertir el documento.") from error
        except OSError as error:
            raise ValueError(f"No se pudo abrir LibreOffice: {error}") from error

        nombre_pdf = os.path.splitext(os.path.basename(ruta))[0] + ".pdf"
        ruta_pdf = os.path.join(carpeta, nombre_pdf)
        if resultado.returncode != 0 or not os.path.exists(ruta_pdf):
            detalle = (resultado.stderr or resultado.stdout or "").strip()
            raise ValueError(
                "LibreOffice no pudo convertir el documento."
                + (f"\n\n{detalle}" if detalle else "")
            )
        with open(ruta_pdf, "rb") as archivo:
            contenido = archivo.read()
        return fitz.open("pdf", contenido)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
