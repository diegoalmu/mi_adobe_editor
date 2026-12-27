"""
notas.py - Notas (comentarios tipo "sticky note") del PDF
=========================================================

Funciones para crear, leer, cambiar y borrar NOTAS (anotaciones `/Text`
del estandar PDF) siguiendo `DISENO_NOTAS.md` (Tarea 1). Este modulo NO
crea ventanas: se prueba sin Qt con `tests/test_notas.py`.

Cada nota es un diccionario:

    {
        "xref": int,        # identifica la anotacion dentro del PDF
        "bbox": fitz.Rect,  # el icono, en coordenadas de PDF (16 x 16 pt)
        "texto": str,
    }

Lo comprobado con PyMuPDF 1.28.2 esta escrito en el diseno: el icono
mide 16 x 16 pt con su esquina superior izquierda en el punto pedido,
y todo sobrevive a `documento.tobytes()`.
"""

import fitz  # PyMuPDF

# La constante del tipo de anotacion se importa del modulo "mupdf" de
# PyMuPDF (mismo patron que en objetos.py): PyMuPDF la re-exporta de
# forma dinamica y pyright no la ve por ese camino.
from pymupdf.mupdf import PDF_ANNOT_TEXT


# Lado del icono de la nota (lo fija PyMuPDF al crearla).
LADO_ICONO = 16

# Icono estandar de nota de PDF (el cuadro amarillo con renglones).
ICONO = "Note"


def _a_diccionario(anotacion):
    return {
        "xref": anotacion.xref,
        "bbox": fitz.Rect(anotacion.rect),
        "texto": anotacion.info.get("content", ""),
    }


def _anotacion(pagina, xref):
    """La anotacion de nota con ese xref, o None."""
    for anotacion in pagina.annots(types=[PDF_ANNOT_TEXT]):
        if anotacion.xref == xref:
            return anotacion
    return None


def listar_notas(pagina):
    """Las notas de la pagina, en el orden en que estan guardadas (la ultima va encima)."""
    return [
        _a_diccionario(anotacion)
        for anotacion in pagina.annots(types=[PDF_ANNOT_TEXT])
    ]


def nota_en_punto(pagina, punto, margen=2):
    """La nota de mas arriba cuyo icono (mas `margen` pt) contiene el punto, o None."""
    encontrada = None
    for nota in listar_notas(pagina):
        caja = fitz.Rect(nota["bbox"]) + (-margen, -margen, margen, margen)
        if caja.contains(fitz.Point(punto)):
            encontrada = nota  # la ultima que coincide es la de encima
    return encontrada


def crear_nota(pagina, punto, texto):
    """Crea una nota con su icono en `punto` y devuelve su diccionario.

    Lanza `ValueError` (sin tocar la pagina) si el texto esta vacio o
    solo tiene espacios. El punto se acomoda para que el icono quede
    completo dentro de la pagina (por ejemplo, un clic en la orilla
    derecha).
    """
    if not texto or not texto.strip():
        raise ValueError("La nota esta vacia.")
    area = pagina.rect
    punto = fitz.Point(punto)
    x = min(max(punto.x, area.x0), area.x1 - LADO_ICONO)
    y = min(max(punto.y, area.y0), area.y1 - LADO_ICONO)
    anotacion = pagina.add_text_annot(fitz.Point(x, y), texto, icon=ICONO)
    return _a_diccionario(anotacion)


def borrar_nota(pagina, xref):
    """Borra la nota con ese xref. `ValueError` si no existe."""
    anotacion = _anotacion(pagina, xref)
    if anotacion is None:
        raise ValueError("Esa nota ya no existe.")
    pagina.delete_annot(anotacion)


def cambiar_texto_nota(pagina, xref, texto):
    """Cambia el texto de la nota; si el texto nuevo esta vacio, la borra.

    Devuelve `"cambiada"` o `"borrada"`. `ValueError` si no existe esa
    nota.
    """
    anotacion = _anotacion(pagina, xref)
    if anotacion is None:
        raise ValueError("Esa nota ya no existe.")
    if not texto or not texto.strip():
        pagina.delete_annot(anotacion)
        return "borrada"
    anotacion.set_info(content=texto)
    anotacion.update()
    return "cambiada"
