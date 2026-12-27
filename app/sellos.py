"""
sellos.py - Sellos de texto y de imagen del PDF
===============================================

Funciones para poner, encontrar y borrar SELLOS (anotaciones `/Stamp`
del estandar PDF) siguiendo `DISENO_SELLOS.md` (Tarea 1). Este modulo
NO crea ventanas: se prueba sin Qt con `tests/test_sellos.py`.

Cada sello es un diccionario:

    {
        "xref": int,        # identifica la anotacion dentro del PDF
        "bbox": fitz.Rect,  # donde quedo, en coordenadas de PDF
        "texto": str,       # el texto del sello (o el nombre de la imagen)
    }

Los sellos de texto que trae PyMuPDF estan en ingles, asi que el sello
de texto se dibuja como IMAGEN (marco redondeado y letra negrita del
color del sello, fondo transparente) y se pone con
`add_stamp_annot(rect, stamp=pixmap)`, igual que un sello de imagen.
Lo comprobado esta escrito en el diseno.
"""

import os

import fitz  # PyMuPDF

# La constante del tipo de anotacion se importa del modulo "mupdf" de
# PyMuPDF (mismo patron que en objetos.py): pyright no la ve por fitz.
from pymupdf.mupdf import PDF_ANNOT_STAMP


# Sellos de texto de la ventana, en orden, con su color (r, g, b de 0 a 1).
VERDE = (0.0, 0.5, 0.1)
AZUL = (0.0, 0.25, 0.7)
ROJO = (0.8, 0.0, 0.0)
SELLOS_DE_TEXTO = [
    ("APROBADO", VERDE),
    ("PAGADO", VERDE),
    ("RECIBIDO", VERDE),
    ("REVISADO", AZUL),
    ("BORRADOR", AZUL),
    ("CONFIDENCIAL", ROJO),
    ("URGENTE", ROJO),
    ("CANCELADO", ROJO),
]
# Color de un sello con texto escrito por el usuario.
COLOR_SELLO_PROPIO = ROJO

# Tamano estandar cuando se da solo un clic (en puntos de PDF).
ALTO_CLIC_TEXTO = 36
ANCHO_CLIC_IMAGEN = 120

# Un cuadro de menos de esto por lado cuenta como clic.
LADO_MINIMO_ARRASTRE = 8

# Dibujo del sello de texto (en puntos de la pagina temporal).
_FUENTE = "hebo"  # Helvetica negrita, incluida en PyMuPDF
_TAMANO_LETRA = 28
_MARGEN = 12
_GROSOR_MARCO = 3
_DPI = 300


def color_de_sello(texto):
    """El color de un sello de la lista, o `COLOR_SELLO_PROPIO` si es texto propio."""
    for nombre, color in SELLOS_DE_TEXTO:
        if nombre == texto:
            return color
    return COLOR_SELLO_PROPIO


def imagen_de_sello_de_texto(texto, color):
    """Dibuja el sello de texto y lo devuelve como Pixmap con transparencia.

    Marco redondeado y texto en negrita del `color` dado, fondo
    transparente, a 300 dpi. El ancho se mide con
    `fitz.Font(...).text_length` (con `fitz.get_text_length` las letras
    acentuadas se salian del marco). `ValueError` si el texto esta vacio.
    """
    texto = (texto or "").strip()
    if not texto:
        raise ValueError("El sello esta vacio.")
    ancho_texto = fitz.Font(_FUENTE).text_length(texto, fontsize=_TAMANO_LETRA)
    temporal = fitz.open()
    try:
        pagina = temporal.new_page(
            width=ancho_texto + 2 * _MARGEN, height=_TAMANO_LETRA + 2 * 10
        )
        mitad_grosor = _GROSOR_MARCO / 2 + 0.5
        pagina.draw_rect(
            pagina.rect + (mitad_grosor, mitad_grosor, -mitad_grosor, -mitad_grosor),
            color=color, width=_GROSOR_MARCO, radius=0.15,
        )
        pagina.insert_text(
            (_MARGEN, _TAMANO_LETRA + 6), texto,
            fontname=_FUENTE, fontsize=_TAMANO_LETRA, color=color,
        )
        return pagina.get_pixmap(dpi=_DPI, alpha=True)
    finally:
        temporal.close()


def rect_para_sello(pagina, rect, proporcion, alto_clic=None, ancho_clic=None):
    """El cuadro final del sello, dentro de la pagina y con la proporcion dada.

    `proporcion` es ancho / alto de la imagen. Si `rect` es casi vacio (un
    clic), el sello toma el tamano estandar (`alto_clic` o `ancho_clic`)
    centrado en el. Si es un cuadro arrastrado, el sello es el mas grande
    que cabe en el, centrado y sin deformarse. Al final se recorre (y si
    hace falta se achica) para quedar completo dentro de la pagina.
    """
    rect = fitz.Rect(rect)
    centro = fitz.Point((rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2)
    if rect.width < LADO_MINIMO_ARRASTRE and rect.height < LADO_MINIMO_ARRASTRE:
        if ancho_clic is not None:
            ancho, alto = ancho_clic, ancho_clic / proporcion
        else:
            alto = alto_clic if alto_clic is not None else ALTO_CLIC_TEXTO
            ancho = alto * proporcion
    else:
        ancho = min(rect.width, rect.height * proporcion)
        alto = ancho / proporcion

    area = pagina.rect
    escala = min(1.0, area.width / ancho, area.height / alto)
    ancho, alto = ancho * escala, alto * escala
    x0 = min(max(centro.x - ancho / 2, area.x0), area.x1 - ancho)
    y0 = min(max(centro.y - alto / 2, area.y0), area.y1 - alto)
    return fitz.Rect(x0, y0, x0 + ancho, y0 + alto)


def _a_diccionario(anotacion):
    return {
        "xref": anotacion.xref,
        "bbox": fitz.Rect(anotacion.rect),
        "texto": anotacion.info.get("content", ""),
    }


def poner_sello_de_texto(pagina, rect, texto, color=None):
    """Pone un sello de texto en `rect` (clic o cuadro) y devuelve su diccionario."""
    texto = (texto or "").strip()
    if color is None:
        color = color_de_sello(texto)
    imagen = imagen_de_sello_de_texto(texto, color)
    final = rect_para_sello(
        pagina, rect, imagen.width / imagen.height, alto_clic=ALTO_CLIC_TEXTO
    )
    anotacion = pagina.add_stamp_annot(final, stamp=imagen)
    anotacion.set_info(content=texto)
    anotacion.update()
    return _a_diccionario(anotacion)


def poner_sello_de_imagen(pagina, rect, ruta):
    """Pone la imagen de `ruta` (PNG o JPG) como sello y devuelve su diccionario.

    La imagen conserva su proporcion y su transparencia. `ValueError` en
    espanol, sin tocar la pagina, si no se puede leer.
    """
    try:
        imagen = fitz.Pixmap(ruta)
    except Exception as error:
        raise ValueError(f"No se pudo leer la imagen del sello: {error}") from error
    if imagen.width == 0 or imagen.height == 0:
        raise ValueError("La imagen del sello esta vacia.")
    final = rect_para_sello(
        pagina, rect, imagen.width / imagen.height, ancho_clic=ANCHO_CLIC_IMAGEN
    )
    with open(ruta, "rb") as archivo:
        contenido = archivo.read()
    anotacion = pagina.add_stamp_annot(final, stamp=contenido)
    anotacion.set_info(content=os.path.basename(ruta))
    anotacion.update()
    return _a_diccionario(anotacion)


def listar_sellos(pagina):
    """Los sellos de la pagina, en el orden en que estan guardados (el ultimo va encima)."""
    return [
        _a_diccionario(anotacion)
        for anotacion in pagina.annots(types=[PDF_ANNOT_STAMP])
    ]


def sello_en_punto(pagina, punto):
    """El sello de mas arriba que contiene el punto, o None."""
    encontrado = None
    for sello in listar_sellos(pagina):
        if fitz.Rect(sello["bbox"]).contains(fitz.Point(punto)):
            encontrado = sello
    return encontrado


def borrar_sello(pagina, xref):
    """Borra el sello con ese xref. `ValueError` si no existe."""
    for anotacion in pagina.annots(types=[PDF_ANNOT_STAMP]):
        if anotacion.xref == xref:
            pagina.delete_annot(anotacion)
            return
    raise ValueError("Ese sello ya no existe.")
