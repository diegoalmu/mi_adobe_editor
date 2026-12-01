"""
objetos.py - Detectar, borrar y mover imagenes y formas del PDF
===============================================================

Funciones para trabajar con los OBJETOS de una pagina (imagenes y
formas de color) siguiendo `DISENO_SELECCIONAR_OBJETOS.md` (Tarea 1).
Este modulo NO crea ventanas: toda la logica de PDF y de geometria
esta aqui, igual que en `formularios.py`, y se prueba sin Qt con
`tests/test_objetos.py`.

Cada objeto es un diccionario:

    {
        "tipo": "imagen" | "forma",
        "bbox": fitz.Rect,          # en coordenadas de PDF
        "movible": bool,            # False: forma no simple o imagen girada
        "xref": int,                # solo imagen
        "color": (r, g, b),         # solo forma
    }

Funciones:

- `listar_imagenes(pagina)`: las imagenes de la pagina, sin las que no
  se pueden identificar (`xref == 0`) y sin los fantasmas de 1x1.
- `listar_formas(pagina)`: las formas de color grandes (los mismos
  criterios que `obtener_formas_de_color` de `main.py`).
- `listar_objetos(pagina)`: imagenes primero y despues formas.
- `objeto_en_punto(objetos, punto)`: el ultimo de la lista cuyo
  `bbox` contiene el punto (el de mas arriba en el dibujo), o `None`.
- `objetos_dentro(objetos, rect)`: los que quedan completamente dentro
  de `rect` (para Ctrl + arrastrar).
- `dibujos_afectados(pagina, forma)`: cuantos OTROS dibujos de la
  pagina quedan completamente dentro del recuadro de la forma.
- `imagenes_encimadas(pagina, imagen)`: cuantas OTRAS imagenes se
  enciman con la imagen dada.
- `borrar_objeto(pagina, objeto)` y `mover_objeto(pagina, objeto,
  rect_nuevo)`: con las tecnicas comprobadas de PyMuPDF 1.28.2.
- `rect_por_asa(rect, asa, dx, dy)`: el rectangulo que resulta de
  jalar un asa del contorno.

DOS TRAMPAS COMPROBADAS DE PyMuPDF 1.28.2 (estan escritas en el
diseno y este modulo las respeta):

1. **Cache de `get_image_info`.** El resultado se guarda dentro del
   objeto `pagina`, asi que despues de borrar o mover ese mismo objeto
   sigue contestando lo de antes. Regla: despues de cualquier cambio,
   volver a pedir la pagina con `documento[numero_pagina]` ANTES de
   listar imagenes. Las pruebas de `tests/test_objetos.py` lo hacen.
2. **El xref y el bbox cambian solos.** `apply_redactions` modifica el
   diccionario que devolvio `get_image_info`: despues de redactar,
   `info["xref"]` vale 0 y `insert_image(xref=0)` falla. Regla: copiar
   `xref` y `bbox` a variables propias (el bbox como un `fitz.Rect`
   nuevo) ANTES de redactar. Asi lo hacen `borrar_objeto` y
   `mover_objeto`.

Nota de esta version: el texto que esta encima de una forma NO se mueve
con ella; es una limitacion aceptada del diseno.
"""

import fitz  # PyMuPDF

# Las constantes de redaccion viven en el modulo "mupdf" de PyMuPDF; se
# importan de ahi porque PyMuPDF las re-exporta en su paquete principal
# de forma dinamica, y pyright no las ve por ese camino (mismos valores,
# mismo objeto en ejecucion). Mismo motivo y mismo patron que en
# formularios.py.
from pymupdf.mupdf import (
    PDF_REDACT_IMAGE_NONE,
    PDF_REDACT_IMAGE_PIXELS,
    PDF_REDACT_LINE_ART_NONE,
    PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
    PDF_REDACT_TEXT_NONE,
)

# Mismos limites que `EditorPDF.ANCHO_MINIMO_FORMA` y
# `EditorPDF.ALTO_MINIMO_FORMA` en main.py: una forma solo se lista si
# mide al menos 15 pt de ancho y de alto (los rellenos mas chiquitos
# son lineas sueltas, no banners ni fondos).
ANCHO_MINIMO_FORMA = 15
ALTO_MINIMO_FORMA = 15

# Tamano minimo que puede quedar un rectangulo al jalar un asa: si el
# usuario jala de mas, el rectangulo se detiene aqui y nunca se invierte.
MINIMO_REDIMENSIONAR = 5

# Nombres de las asas (cuadritos) del contorno, en el orden del diseno:
# esquinas (norte/sur + izquierda/derecha), lados y "centro" para mover.
ASAS = ("ni", "n", "nd", "d", "sd", "s", "si", "i", "centro")

# Las asas de ESQUINA conservan la proporcion del rectangulo. Por cada
# una, la direccion en la que crece el rectangulo cuando se jala la
# esquina: +1 crece hacia la derecha o hacia abajo, -1 hacia la
# izquierda o hacia arriba. La esquina OPUESTA a la arrastrada es la que
# queda fija.
_ESQUINAS = {
    "sd": (+1, +1),
    "si": (-1, +1),
    "nd": (+1, -1),
    "ni": (-1, -1),
}


# ---------------------------------------------------------------------
# LISTAR OBJETOS
# ---------------------------------------------------------------------


def listar_imagenes(pagina):
    """Lista las imagenes de la pagina como diccionarios de objeto.

    Cada diccionario es `{"tipo": "imagen", "bbox": fitz.Rect,
    "movible": bool, "xref": int}`.

    Se saltan:

    - las que no se pueden identificar (`xref == 0`);
    - los FANTASMAS de 1x1: `pagina.delete_image(xref)` no borra la
      imagen, la reemplaza por un dibujo transparente de 1x1 que
      `get_image_info` sigue listando como imagen (por eso en este
      proyecto se borra con redaccion, ver `borrar_objeto`).

    Una imagen GIRADA se lista pero con `"movible": False` (se puede
    borrar, no mover): en `info["transform"]` (a, b, c, d, e, f), las
    giradas traen `b` o `c` distintos de 0.

    OJO con la trampa 1 del encabezado: quien llame aqui despues de un
    cambio tiene que volver a pedir la pagina con
    `documento[numero_pagina]`.
    """
    imagenes = []
    for info in pagina.get_image_info(xrefs=True):
        xref = info.get("xref", 0)
        if xref == 0:
            continue  # el objeto interno no se pudo identificar
        if info["width"] <= 1 and info["height"] <= 1:
            continue  # fantasma de 1x1
        transform = info["transform"]
        movible = transform[1] == 0 and transform[2] == 0
        imagenes.append(
            {
                "tipo": "imagen",
                "bbox": fitz.Rect(info["bbox"]),
                "movible": movible,
                "xref": xref,
            }
        )
    return imagenes


def listar_formas(pagina):
    """Lista las formas de color de la pagina como diccionarios.

    Cada diccionario es `{"tipo": "forma", "bbox": fitz.Rect,
    "movible": bool, "color": (r, g, b)}`.

    Mismos criterios que `obtener_formas_de_color` de `main.py`:
    relleno solido (`type == "f"` y `fill` distinto de `None`) y al
    menos 15 pt de ancho y de alto.

    `movible` es `True` solo si la forma es SIMPLE: un unico item
    `"re"` (un rectangulo). Las formas de varios items (las letras de
    un logo, figuras compuestas) se pueden borrar, no mover.
    """
    formas = []
    for dibujo in pagina.get_drawings():
        if dibujo.get("type") != "f" or dibujo.get("fill") is None:
            continue  # lineas, bordes y trazados sin relleno
        rect = fitz.Rect(dibujo["rect"])
        if (
            rect.width < ANCHO_MINIMO_FORMA
            or rect.height < ALTO_MINIMO_FORMA
        ):
            continue  # un relleno chiquito es una linea suelta
        items = dibujo["items"]
        movible = len(items) == 1 and items[0][0] == "re"
        formas.append(
            {
                "tipo": "forma",
                "bbox": rect,
                "movible": movible,
                "color": dibujo["fill"],
            }
        )
    return formas


def listar_objetos(pagina):
    """Todos los objetos de la pagina: imagenes primero, luego formas.

    Ese es el orden que pide el diseno. `objeto_en_punto` se queda con
    el ULTIMO de la lista, asi que en un punto donde se encimen una
    imagen y una forma se elige la forma.
    """
    return listar_imagenes(pagina) + listar_formas(pagina)


# ---------------------------------------------------------------------
# BUSQUEDAS
# ---------------------------------------------------------------------


def objeto_en_punto(objetos, punto):
    """El objeto de `objetos` que esta en `punto`, o `None`.

    Si varios objetos se enciman, devuelve el ULTIMO de la lista, que es
    el de mas arriba en el dibujo.
    """
    for objeto in reversed(objetos):
        if objeto["bbox"].contains(punto):
            return objeto
    return None


def objetos_dentro(objetos, rect):
    """Los objetos de `objetos` que quedan COMPLETAMENTE dentro de `rect`.

    Se usa para el Ctrl + arrastrar: un objeto que sobresalga aunque
    sea un poco no entra.
    """
    caja = fitz.Rect(rect)
    return [
        objeto for objeto in objetos if caja.contains(objeto["bbox"])
    ]


def dibujos_afectados(pagina, forma):
    """Cuantos OTROS dibujos de la pagina quedan dentro de `forma`.

    Cuenta los dibujos de `pagina.get_drawings()` de CUALQUIER tipo
    (rellenos, lineas, bordes) cuyo rectangulo queda completamente
    dentro del `bbox` de la forma. La forma misma tambien esta dentro
    de su propio `bbox`, por eso se descuenta una sola vez: es la que
    se esta por borrar o mover.

    Se usa para el aviso "Tambien se borraran N dibujos que estan
    dentro de esta forma. ¿Continuar?".
    """
    bbox = fitz.Rect(forma["bbox"])
    total = 0
    propia_contada = False
    for dibujo in pagina.get_drawings():
        rect = fitz.Rect(dibujo["rect"])
        if not bbox.contains(rect):
            continue
        if not propia_contada and rect == bbox:
            propia_contada = True  # es la misma forma: no cuenta
            continue
        total += 1
    return total


def imagenes_encimadas(pagina, imagen):
    """Cuantas OTRAS imagenes de la pagina se enciman con `imagen`.

    Dos imagenes se enciman si sus `bbox` se cruzan y tienen area en
    comun (no basta con que se toquen en un borde). La imagen dada no
    se cuenta.

    Se usa para el aviso "Otra imagen se encima con esta y perdara la
    parte encimada. ¿Continuar?".
    """
    bbox = fitz.Rect(imagen["bbox"])
    total = 0
    propia_contada = False
    for otra in listar_imagenes(pagina):
        if (
            not propia_contada
            and otra["xref"] == imagen["xref"]
            and fitz.Rect(otra["bbox"]) == bbox
        ):
            propia_contada = True
            continue
        if _se_enciman(bbox, otra["bbox"]):
            total += 1
    return total


# ---------------------------------------------------------------------
# BORRAR Y MOVER
# ---------------------------------------------------------------------


def borrar_objeto(pagina, objeto):
    """Borra UNA colocacion de imagen o una forma de la pagina.

    - Imagen: redaccion con `PDF_REDACT_IMAGE_PIXELS` y sin tocar texto
      ni dibujos. Se va SOLO esa colocacion en ESTA pagina: las demas
      colocaciones del mismo objeto interno (en esta u otras paginas)
      quedan intactas. Limite: otra imagen que se encime pierde la
      franja encimada.
    - Forma: redaccion con `PDF_REDACT_LINE_ART_REMOVE_IF_COVERED` y
      sin tocar texto ni imagenes. Se va la forma y tambien cualquier
      OTRO dibujo que quede completamente dentro de su recuadro (avisar
      antes con `dibujos_afectados`).
    """
    # Copia propia del bbox ANTES de redactar: la redaccion modifica el
    # diccionario que devolvio get_image_info (trampa 2).
    bbox = fitz.Rect(objeto["bbox"])
    pagina.add_redact_annot(bbox)
    if objeto["tipo"] == "imagen":
        pagina.apply_redactions(
            images=PDF_REDACT_IMAGE_PIXELS,
            graphics=PDF_REDACT_LINE_ART_NONE,
            text=PDF_REDACT_TEXT_NONE,
        )
        return
    pagina.apply_redactions(
        images=PDF_REDACT_IMAGE_NONE,
        graphics=PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
        text=PDF_REDACT_TEXT_NONE,
    )


def mover_objeto(pagina, objeto, rect_nuevo):
    """Mueve o redimensiona un objeto hasta `rect_nuevo`.

    - Imagen: se borra la colocacion vieja y se vuelve a colocar con
      `insert_image(rect_nuevo, xref=..., keep_proportion=False)`: ese
      xref reusa el MISMO objeto interno del PDF (no duplica el archivo
      y conserva la transparencia).
    - Forma simple: PRIMERO se borra con la redaccion y DESPUES se
      redibuja con `draw_rect(rect_nuevo, color=None, fill=color)`. El
      orden importa: si se dibuja antes, la redaccion podria borrar la
      forma nueva.

    Lanza `ValueError` (sin tocar la pagina) si el objeto no es
    `movible`: una forma que no es un rectangulo simple o una imagen
    girada.
    """
    if not objeto["movible"]:
        raise ValueError(
            "Este objeto no se puede mover: es una forma que no es un "
            "rectangulo simple o una imagen girada."
        )

    if objeto["tipo"] == "imagen":
        # Copias PROPIAS antes de redactar (trampa 2): despues de
        # apply_redactions el xref del diccionario original vale 0.
        xref = objeto["xref"]
        bbox = fitz.Rect(objeto["bbox"])
        rect_final = fitz.Rect(rect_nuevo)
        pagina.add_redact_annot(bbox)
        pagina.apply_redactions(
            images=PDF_REDACT_IMAGE_PIXELS,
            graphics=PDF_REDACT_LINE_ART_NONE,
            text=PDF_REDACT_TEXT_NONE,
        )
        pagina.insert_image(
            rect_final, xref=xref, keep_proportion=False
        )
        return

    # Copias PROPIAS antes de redactar, por el mismo motivo.
    color = objeto["color"]
    bbox = fitz.Rect(objeto["bbox"])
    rect_final = fitz.Rect(rect_nuevo)
    pagina.add_redact_annot(bbox)
    pagina.apply_redactions(
        images=PDF_REDACT_IMAGE_NONE,
        graphics=PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
        text=PDF_REDACT_TEXT_NONE,
    )
    pagina.draw_rect(rect_final, color=None, fill=color)


# ---------------------------------------------------------------------
# GEOMETRIA DE LAS ASAS
# ---------------------------------------------------------------------


def rect_por_asa(rect, asa, dx, dy):
    """Rectangulo que resulta de jalar el `asa` una distancia (dx, dy).

    `dx` y `dy` vienen en PUNTOS DE PDF (en la ventana se dividen entre
    el zoom, igual que en `al_seleccionar_rectangulo` de `main.py`).

    Reglas del diseno:

    - `"centro"`: mueve el rectangulo sin cambiar su tamano.
    - Esquinas (`"ni"`, `"nd"`, `"sd"`, `"si"`): conservan la
      proporcion del rectangulo original y la esquina opuesta queda
      fija. La escala la fija la PROYECCION del jalon sobre la diagonal
      original: es el punto de esa diagonal mas cercano al raton.
    - Lados (`"n"`, `"d"`, `"s"`, `"i"`): cambian SOLO el ancho o SOLO
      el alto, con el lado opuesto fijo.
    - El resultado nunca baja de `MINIMO_REDIMENSIONAR` x
      `MINIMO_REDIMENSIONAR` puntos: si se jala de mas se detiene ahi y
      el rectangulo nunca se invierte.

    Lanza `ValueError` si `asa` no es un nombre de asa valido o si el
    rectangulo de entrada no tiene tamano (ancho o alto 0).
    """
    original = fitz.Rect(rect)
    if asa not in ASAS:
        raise ValueError(
            f"Asa no valida: '{asa}'. Asas validas: "
            f"{', '.join(ASAS)}."
        )
    if original.width <= 0 or original.height <= 0:
        raise ValueError(
            "El rectangulo no tiene tamano (ancho o alto 0): no se "
            "puede redimensionar."
        )
    if asa == "centro":
        return fitz.Rect(
            original.x0 + dx,
            original.y0 + dy,
            original.x1 + dx,
            original.y1 + dy,
        )
    if asa in ("n", "s", "i", "d"):
        return _rect_por_lado(original, asa, dx, dy)
    return _rect_por_esquina(original, asa, dx, dy)


# ---------------------------------------------------------------------
# INTERNOS
# ---------------------------------------------------------------------


def _rect_por_lado(original, asa, dx, dy):
    """Rectangulo al jalar un LADO: cambia UNA sola medida.

    El lado opuesto queda fijo y la otra medida (la perpendicular al
    lado que se jala) no se toca. Nunca baja de `MINIMO_REDIMENSIONAR`.
    """
    x0, y0, x1, y1 = (
        original.x0,
        original.y0,
        original.x1,
        original.y1,
    )
    if asa == "d":  # derecha: crece con dx > 0, fija la izquierda
        x1 = x0 + max(original.width + dx, MINIMO_REDIMENSIONAR)
    elif asa == "i":  # izquierda: crece con dx < 0, fija la derecha
        x0 = x1 - max(original.width - dx, MINIMO_REDIMENSIONAR)
    elif asa == "s":  # sur: crece con dy > 0, fijo el norte
        y1 = y0 + max(original.height + dy, MINIMO_REDIMENSIONAR)
    else:  # "n": norte, crece con dy < 0, fijo el sur
        y0 = y1 - max(original.height - dy, MINIMO_REDIMENSIONAR)
    return fitz.Rect(x0, y0, x1, y1)


def _rect_por_esquina(original, asa, dx, dy):
    """Rectangulo al jalar una ESQUINA: conserva la proporcion.

    La esquina opuesta (la que no se jala) queda fija. La escala `s`
    es la proyeccion del punto al que llegaria la esquina arrastrada
    sobre la diagonal original, o sea el punto de esa diagonal mas
    cercano al raton:

        s = 1 + (dx' * ancho + dy' * alto) / (ancho^2 + alto^2)

    donde `dx'` y `dy'` son el jalon con el signo de crecimiento de esa
    esquina (`_ESQUINAS`). Despues `s` se limita para que el resultado
    no baje de `MINIMO_REDIMENSIONAR` ni se invierta.
    """
    ancho = original.width
    alto = original.height
    signo_x, signo_y = _ESQUINAS[asa]
    # Jalon en el espacio donde esta esquina siempre crece hacia la
    # derecha y hacia abajo.
    crece_x = signo_x * dx
    crece_y = signo_y * dy
    diagonal = ancho * ancho + alto * alto
    escala = 1 + (crece_x * ancho + crece_y * alto) / diagonal
    escala = max(escala, MINIMO_REDIMENSIONAR / min(ancho, alto))

    nuevo_ancho = ancho * escala
    nuevo_alto = alto * escala
    x0, y0, x1, y1 = (
        original.x0,
        original.y0,
        original.x1,
        original.y1,
    )
    if signo_x > 0:  # la que se jala es la derecha: fija la izquierda
        x1 = x0 + nuevo_ancho
    else:  # la que se jala es la izquierda: fija la derecha
        x0 = x1 - nuevo_ancho
    if signo_y > 0:  # la que se jala es la de abajo: fijo el de arriba
        y1 = y0 + nuevo_alto
    else:  # la que se jala es la de arriba: fijo el de abajo
        y0 = y1 - nuevo_alto
    return fitz.Rect(x0, y0, x1, y1)


def _se_enciman(rect_a, rect_b):
    """`True` si los dos rectangulos se cruzan con area en comun."""
    interseccion = fitz.Rect(rect_a) & fitz.Rect(rect_b)
    return interseccion.width > 0 and interseccion.height > 0
