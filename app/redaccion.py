"""
redaccion.py - Redaccion permanente: borrar datos del PDF de verdad
==================================================================

Funciones para MARCAR zonas o textos (anotaciones `/Redact`, que todavia
no borran nada) y despues APLICAR las marcas, lo que quita para siempre
el texto, los pixeles de imagen y los dibujos cubiertos, dejando un
cuadro negro. Sigue `DISENO_REDACCION.md` (Tarea 1). Este modulo NO
crea ventanas: se prueba sin Qt con `tests/test_redaccion.py`.

Cada marca es un diccionario `{"xref": int, "bbox": fitz.Rect}`.
"""

import fitz  # PyMuPDF

# Constantes importadas del modulo "mupdf" de PyMuPDF (mismo patron que
# en objetos.py): pyright no las ve por el camino de fitz.
from pymupdf.mupdf import (
    PDF_ANNOT_REDACT,
    PDF_REDACT_IMAGE_PIXELS,
    PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
)


# Color del cuadro que queda en lugar de lo borrado.
NEGRO = (0, 0, 0)

# Lado minimo (en puntos) de un cuadro marcado a mano.
LADO_MINIMO = 2


def _a_diccionario(anotacion):
    return {"xref": anotacion.xref, "bbox": fitz.Rect(anotacion.rect)}


def marcar_area(pagina, rect):
    """Marca un cuadro para redactar (todavia no borra nada) y devuelve la marca.

    El cuadro se recorta a la pagina. `ValueError` si queda mas chico
    que `LADO_MINIMO` por algun lado.
    """
    caja = fitz.Rect(rect) & pagina.rect
    if caja.is_empty or caja.width < LADO_MINIMO or caja.height < LADO_MINIMO:
        raise ValueError("El cuadro para redactar es demasiado chico.")
    return _a_diccionario(pagina.add_redact_annot(caja, fill=NEGRO))


def marcar_texto(documento, texto):
    """Marca TODAS las apariciones de `texto` en todas las paginas.

    La busqueda no distingue mayusculas (`pagina.search_for`) y cada
    marca usa el rectangulo exacto de la aparicion, para no alcanzar
    letras vecinas. Devuelve cuantas marco. `ValueError` si el texto esta
    vacio.
    """
    texto = (texto or "").strip()
    if not texto:
        raise ValueError("Escribe el texto que quieres redactar.")
    total = 0
    for indice in range(len(documento)):
        pagina = documento[indice]
        for rect in pagina.search_for(texto):
            pagina.add_redact_annot(rect, fill=NEGRO)
            total += 1
    return total


def listar_marcas(pagina):
    """Las marcas sin aplicar de la pagina."""
    return [_a_diccionario(a) for a in pagina.annots(types=[PDF_ANNOT_REDACT])]


def contar_marcas(documento):
    """Cuantas marcas sin aplicar hay en todo el documento."""
    return sum(len(listar_marcas(documento[i])) for i in range(len(documento)))


def marca_en_punto(pagina, punto):
    """La marca de mas arriba que contiene el punto, o None."""
    encontrada = None
    for marca in listar_marcas(pagina):
        if marca["bbox"].contains(fitz.Point(punto)):
            encontrada = marca
    return encontrada


def quitar_marca(pagina, xref):
    """Quita una marca sin aplicarla. `ValueError` si no existe."""
    for anotacion in pagina.annots(types=[PDF_ANNOT_REDACT]):
        if anotacion.xref == xref:
            pagina.delete_annot(anotacion)
            return
    raise ValueError("Esa marca ya no existe.")


def aplicar_redacciones(documento):
    """Aplica todas las marcas: borra de verdad lo que tienen debajo.

    Se va el texto, los pixeles de imagen debajo quedan negros y los
    dibujos completamente cubiertos se quitan. Devuelve cuantas marcas
    se aplicaron (0 si no habia ninguna).
    """
    total = 0
    for indice in range(len(documento)):
        pagina = documento[indice]
        cuantas = len(listar_marcas(pagina))
        if cuantas == 0:
            continue
        pagina.apply_redactions(
            images=PDF_REDACT_IMAGE_PIXELS,
            graphics=PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
        )
        total += cuantas
    return total
