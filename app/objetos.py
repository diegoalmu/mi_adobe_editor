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
        "tipo": "imagen" | "forma" | "texto",   # texto: DISENO_MOVER_TEXTO.md
        "bbox": fitz.Rect,          # en coordenadas de PDF
        "movible": bool,            # False: forma no simple o imagen girada
        "xref": int,                # solo imagen
        "color": (r, g, b),         # solo forma
    }

Funciones:

- `listar_imagenes(pagina)`: las imagenes de la pagina, sin las que no
  se pueden identificar (`xref == 0`) y sin los fantasmas de 1x1.
- `listar_formas(pagina, tamano_minimo=15)`: las formas de color (los
  mismos criterios que `obtener_formas_de_color` de `main.py`). Con
  `tamano_minimo=0` no filtra por tamano: ahi entran las figuras
  chicas del Ctrl + arrastrar (Tarea 4b).
- `listar_objetos(pagina)`: imagenes primero y despues formas.
- `objeto_en_punto(objetos, punto)`: el ultimo de la lista cuyo
  `bbox` contiene el punto (el de mas arriba en el dibujo), o `None`.
- `objetos_dentro(objetos, rect)`: los que quedan completamente dentro
  de `rect` (para Ctrl + arrastrar).
- `casi_igual(a, b, tolerancia=1.0)`: dos rectangulos son "el mismo"
  si cada coordenada difiere a lo mas `tolerancia` puntos.
- `dibujos_afectados(pagina, forma)`: cuantos OTROS dibujos de la
  pagina quedan completamente dentro del recuadro de la forma.
- `imagenes_encimadas(pagina, imagen)`: cuantas OTRAS imagenes se
  enciman con la imagen dada (la propia se reconoce con `casi_igual`).
- `bbox_real(pagina, objeto)`: la colocacion REAL del objeto en la
  pagina (Tarea 4c): para imagen, la de su mismo `xref` que sea
  `casi_igual` a su bbox; para forma, la de `listar_formas(pagina,
  tamano_minimo=0)` que sea `casi_igual`. Si no la encuentra, el bbox
  del objeto tal cual.
- `borrar_objeto(pagina, objeto)`, `mover_objeto(pagina, objeto,
  rect_nuevo)` y `mover_objetos(documento, numero_pagina, planes)`: con
  las tecnicas comprobadas de PyMuPDF 1.28.2. `borrar_objeto` redacta
  con `bbox_real` mas medio punto de margen por cada lado (trampa 4).
  `mover_objetos` mueve VARIOS objetos juntos en dos fases (borrar
  todos y despues colocar todos); `mover_objeto` es el caso de un solo
  objeto.
- `rect_por_asa(rect, asa, dx, dy)`: el rectangulo que resulta de
  jalar un asa del contorno.

CUATRO TRAMPAS COMPROBADAS DE PyMuPDF 1.28.2 (estan escritas en el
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
   nuevo) ANTES de redactar. Asi lo hacen `borrar_objeto`,
   `mover_objeto` y `mover_objetos`.
3. **Varias redacciones juntas (Tarea 4b).** Si se ponen varias
   `add_redact_annot` y se aplican con UN solo `apply_redactions`, la
   forma grande (el banner) NO se borra. Regla: una redaccion y SU
   `apply_redactions` POR objeto, pidiendo la pagina de nuevo cada vez
   (asi trabaja la fase 1 de `mover_objetos`).
4. **El rectangulo pedido no es el real (Tarea 4c).** Despues de
   `insert_image(rect, ...)` la imagen queda en un rectangulo que
   difiere del pedido en fracciones minimas (medido: 0.00007 pt). Si se
   redacta el rectangulo PEDIDO, `PDF_REDACT_IMAGE_PIXELS` no la
   quita: la re-guarda con los pixeles tapados en blanco (un xref
   nuevo) y deja un fantasma opaco. Regla: `borrar_objeto` redacta
   `bbox_real(pagina, objeto)` mas medio punto de margen por cada lado,
   y quien guarda el bbox de la seleccion guarda el REAL (asi lo hace
   `terminar_arrastre` de main.py).

Nota de esta version: el texto que esta encima de una forma NO se mueve
con ella; es una limitacion aceptada del diseno.
"""

import fitz  # PyMuPDF

from texto_movible import borrar_texto, escribir_texto, preparar_texto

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


def listar_formas(pagina, tamano_minimo=15):
    """Lista las formas de color de la pagina como diccionarios.

    Cada diccionario es `{"tipo": "forma", "bbox": fitz.Rect,
    "movible": bool, "color": (r, g, b)}`.

    Mismos criterios que `obtener_formas_de_color` de `main.py`:
    relleno solido (`type == "f"` y `fill` distinto de `None`) y al
    menos `tamano_minimo` puntos de ancho y de alto.

    `tamano_minimo` vale 15 por defecto (el mismo valor que
    `ANCHO_MINIMO_FORMA` y `ALTO_MINIMO_FORMA`), asi que SIN pasarlo
    lista exactamente lo mismo que siempre. Con `tamano_minimo=0` no
    filtra por tamano y entra cualquier relleno: ahi estan las figuras
    chicas que el Ctrl + arrastrar tiene que poder tomar (Tarea 4b).

    `movible` es `True` solo si la forma es SIMPLE: un unico item
    `"re"` (un rectangulo). Las formas de varios items (las letras de
    un logo, figuras compuestas) se pueden borrar, no mover.
    """
    formas = []
    for dibujo in pagina.get_drawings():
        if dibujo.get("type") != "f" or dibujo.get("fill") is None:
            continue  # lineas, bordes y trazados sin relleno
        rect = fitz.Rect(dibujo["rect"])
        if rect.width < tamano_minimo or rect.height < tamano_minimo:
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


def casi_igual(a, b, tolerancia=1.0):
    """`True` si los dos rectangulos son "el mismo" (Tarea 4c).

    Cada coordenada (x0, y0, x1, y1) puede diferir hasta `tolerancia`
    puntos. Sirve para reconocer la colocacion REAL de un objeto cuyo
    diccionario guarda el rectangulo PEDIDO: `insert_image` deja la
    imagen en un rectangulo que difiere del pedido en fracciones
    minimas (TRAMPA 4).
    """
    rect_a = fitz.Rect(a)
    rect_b = fitz.Rect(b)
    # Coordenadas en tuplas: pyright no ve `Rect` como iterable (aunque
    # en ejecucion lo es), asi que un zip sobre el rectangulo daria
    # error.
    coordenadas_a = (rect_a.x0, rect_a.y0, rect_a.x1, rect_a.y1)
    coordenadas_b = (rect_b.x0, rect_b.y0, rect_b.x1, rect_b.y1)
    return all(
        abs(coordenada_a - coordenada_b) <= tolerancia
        for coordenada_a, coordenada_b in zip(coordenadas_a, coordenadas_b)
    )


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
    se cuenta: se reconoce por su `xref` con `casi_igual` (Tarea 4c),
    porque su bbox puede ser el rectangulo PEDIDO, que difiere un pelin
    del real (TRAMPA 4) y con `==` no coincidia.

    Se usa para el aviso "Otra imagen se encima con esta y perdera la
    parte encimada. ¿Continuar?".
    """
    bbox = fitz.Rect(imagen["bbox"])
    total = 0
    propia_contada = False
    for otra in listar_imagenes(pagina):
        if (
            not propia_contada
            and otra["xref"] == imagen["xref"]
            and casi_igual(otra["bbox"], bbox)
        ):
            propia_contada = True
            continue
        if _se_enciman(bbox, otra["bbox"]):
            total += 1
    return total


def bbox_real(pagina, objeto):
    """El rectangulo REAL donde esta el objeto en `pagina` (Tarea 4c).

    TRAMPA 4: despues de `insert_image(rect, ...)` la imagen queda en un
    rectangulo que difiere del pedido en fracciones minimas (medido:
    0.00007 pt), y una forma redibujada puede correrse igual. El
    diccionario del objeto guarda el rectangulo PEDIDO, asi que para
    borrar o para volver a mover hay que buscar en la pagina (pedida de
    nuevo) la colocacion real:

    - imagen: la de su mismo `xref` que sea `casi_igual` a su `bbox`;
    - forma: la de `listar_formas(pagina, tamano_minimo=0)` que sea
      `casi_igual` (con 0 tambien entran las figuras chicas).

    Si no la encuentra, devuelve el `bbox` del objeto tal cual. Un
    objeto de texto (`DISENO_MOVER_TEXTO.md`) devuelve su `bbox` tal
    cual: ya es el recuadro de sus renglones.
    """
    bbox = fitz.Rect(objeto["bbox"])
    if objeto["tipo"] == "texto":
        return bbox
    if objeto["tipo"] == "imagen":
        for otra in listar_imagenes(pagina):
            if (
                otra["xref"] == objeto["xref"]
                and casi_igual(otra["bbox"], bbox)
            ):
                return fitz.Rect(otra["bbox"])
        return bbox
    for forma in listar_formas(pagina, tamano_minimo=0):
        if casi_igual(forma["bbox"], bbox):
            return fitz.Rect(forma["bbox"])
    return bbox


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

    La redaccion se pone sobre `bbox_real(pagina, objeto)` mas MEDIO
    PUNTO de margen por cada lado (Tarea 4c): si el bbox guardado es el
    rectangulo PEDIDO, la redaccion no cubre la colocacion real y la
    imagen se re-guardaria con pixeles en blanco (TRAMPA 4).

    - Texto (`DISENO_MOVER_TEXTO.md`, Tarea 2): `borrar_texto` quita
      solo las letras de sus renglones, sin tocar imagenes ni dibujos.
    """
    if objeto["tipo"] == "texto":
        borrar_texto(pagina, fitz.Rect(objeto["bbox"]))
        return
    # Trampa 4: primero el rectangulo REAL de la pagina, despues el
    # margen de medio punto por lado (`+ (-0.5, -0.5, 0.5, 0.5)`). La
    # copia es propia y se hace ANTES de redactar: la redaccion modifica
    # el diccionario que devolvio get_image_info (trampa 2).
    bbox = fitz.Rect(bbox_real(pagina, objeto))
    bbox += (-0.5, -0.5, 0.5, 0.5)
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


def mover_objetos(documento, numero_pagina, planes, redimensionar=False):
    """Mueve o redimensiona VARIOS objetos de una vez (Tarea 4b).

    `planes` es una lista de `(objeto, rect_nuevo)`, con los rectangulos
    en coordenadas de PDF. Primero valida que TODOS los objetos sean
    `movible`: si alguno no lo es, lanza `ValueError` ANTES de tocar la
    pagina (queda todo exactamente como estaba).

    Despues trabaja en DOS fases:

    1. **Borrar todos:** por cada objeto se vuelve a pedir la pagina
       (`documento[numero_pagina]`) y se aplica SU redaccion con
       `borrar_objeto` (una `add_redact_annot` y SU
       `apply_redactions` POR objeto: TRAMPA 3, nunca varias
       redacciones juntas, porque ahi la forma grande no se borria).
    2. **Colocar todos:** primero las formas EN SU ORDEN DE PINTADO
       original (el orden de `listar_formas`, de atras hacia adelante)
       y despues las imagenes. Cada forma se dibuja POR DEBAJO del
       contenido (`draw_rect(..., overlay=False)`), salvo que su
       rectangulo nuevo quede COMPLETAMENTE dentro de otra forma que
       siga en la pagina: entonces se dibuja ENCIMA (`overlay=True`),
       para que una figura chica no quede tapada por el banner. Las
       imagenes se colocan como siempre:
       `insert_image(rect, xref=..., keep_proportion=False)`.

    Con eso se evitan los dos problemas de mover objeto por objeto:
    la redaccion del banner se llevaba la figura chica ya recolocada,
    y la forma movida quedaba pintada ENCIMA de todo (tapaba el texto
    blanco que tenia sobre ella).

    TEXTO (`DISENO_MOVER_TEXTO.md`, Tarea 3): ANTES de la fase 1 se
    prepara cada texto con `texto_movible.preparar_texto` (su HTML con la
    fuente original y el cuadro donde cabe); si alguno no cabe, se lanza
    `ValueError` sin haber tocado la pagina. En la fase 1 se borra con
    `borrar_objeto` y en la fase 2 se escribe DESPUES de formas e
    imagenes, para que quede encima (el titulo sigue sobre su banner).
    Con `redimensionar=True` el texto se reacomoda al ancho nuevo.

    Devuelve `{"bboxes": [...], "fuente_perdida": bool}`: el recuadro
    final de cada plan, en el mismo orden (para texto, el que ocupan
    sus renglones; para lo demas, el rectangulo pedido), y si algun texto
    no pudo conservar su fuente original.
    """
    for objeto, _ in planes:
        if not objeto["movible"]:
            raise ValueError(
                "Este objeto no se puede mover: es una forma que no es un "
                "rectangulo simple, una imagen girada o un texto girado."
            )
    if not planes:
        return {"bboxes": [], "fuente_perdida": False}

    # Los textos se preparan ANTES de borrar nada: despues ya no existen,
    # y si alguno no cabe la pagina debe quedar intacta.
    preparados = {}
    for indice, (objeto, rect_nuevo) in enumerate(planes):
        if objeto["tipo"] == "texto":
            preparados[indice] = preparar_texto(
                documento, documento[numero_pagina], fitz.Rect(objeto["bbox"]),
                fitz.Rect(rect_nuevo), redimensionar,
            )

    # El orden de pintado de las formas se anota ANTES de la fase 1,
    # porque ahi se borran de la pagina.
    originales = listar_formas(documento[numero_pagina])

    # Fase 1: una redaccion y su apply_redactions POR objeto (trampa 3).
    for objeto, _ in planes:
        borrar_objeto(documento[numero_pagina], objeto)

    # Fase 2: primero las formas en orden de pintado...
    for objeto, rect_nuevo in _formas_en_orden(originales, planes):
        # Trampa 1: la pagina se vuelve a pedir en cada vuelta.
        pagina = documento[numero_pagina]
        rect_final = fitz.Rect(rect_nuevo)
        encima = _dentro_de_otra_forma(pagina, rect_final)
        pagina.draw_rect(
            rect_final, color=None, fill=objeto["color"], overlay=encima
        )
    # ...y despues las imagenes.
    for objeto, rect_nuevo in planes:
        if objeto["tipo"] != "imagen":
            continue
        pagina = documento[numero_pagina]
        pagina.insert_image(
            fitz.Rect(rect_nuevo),
            xref=objeto["xref"],
            keep_proportion=False,
        )
    # ...y al final los textos, encima de todo.
    for indice in sorted(preparados):
        escribir_texto(documento[numero_pagina], preparados[indice])

    bboxes = []
    for indice, (_, rect_nuevo) in enumerate(planes):
        if indice in preparados:
            bboxes.append(fitz.Rect(preparados[indice]["bbox"]))
        else:
            bboxes.append(fitz.Rect(rect_nuevo))
    return {
        "bboxes": bboxes,
        "fuente_perdida": any(
            not preparado["fuente_original"] for preparado in preparados.values()
        ),
    }


def mover_objeto(pagina, objeto, rect_nuevo):
    """Mueve o redimensiona UN objeto hasta `rect_nuevo`.

    Es solo un caso particular de `mover_objetos`: un plan de un unico
    elemento (`pagina.parent` es el documento y `pagina.number` su
    numero). Asi queda UNA sola forma de mover, con las dos fases, la
    misma validacion y las mismas tecnicas comprobadas:

    - Imagen: se borra la colocacion vieja y se vuelve a colocar con
      `insert_image(rect_nuevo, xref=..., keep_proportion=False)`: ese
      xref reusa el MISMO objeto interno del PDF (no duplica el archivo
      y conserva la transparencia).
    - Forma simple: PRIMERO se borra con la redaccion y DESPUES se
      redibuja. El orden importa: si se dibujara antes, la redaccion
      podria borrar la forma nueva.

    Lanza `ValueError` (sin tocar la pagina) si el objeto no es
    `movible`: una forma que no es un rectangulo simple o una imagen
    girada.
    """
    return mover_objetos(pagina.parent, pagina.number, [(objeto, rect_nuevo)])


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


def _formas_en_orden(originales, planes):
    """Los planes de FORMA en su orden de pintado original.

    `originales` es `listar_formas(pagina)` tomada ANTES de borrar (de
    atras hacia adelante): en esa lista se busca el indice de cada
    forma para que en la fase 2 de `mover_objetos` se dibujen en el
    mismo orden. Las formas que no aparecen ahi (o las repetidas) van
    al final, en el orden en que venian en `planes`.
    """
    ordenadas = []
    for objeto, rect_nuevo in planes:
        if objeto["tipo"] != "forma":
            continue
        bbox = fitz.Rect(objeto["bbox"])
        indice = len(originales)
        for posicion, forma in enumerate(originales):
            if fitz.Rect(forma["bbox"]) == bbox:
                indice = posicion
                break
        ordenadas.append((indice, objeto, rect_nuevo))
    ordenadas.sort(key=lambda entrada: entrada[0])
    return [(objeto, rect_nuevo) for _, objeto, rect_nuevo in ordenadas]


def _dentro_de_otra_forma(pagina, rect):
    """`True` si `rect` queda COMPLETAMENTE dentro de otra forma.

    Las formas se miran con `listar_formas(pagina)`, o sea como esta la
    pagina en ese momento de la fase 2 (la propia ya se borro en la
    fase 1). Un rectangulo IDENTICO al dado no cuenta, para que una
    forma no se compare consigo misma ni con su rectangulo repetido.
    """
    caja = fitz.Rect(rect)
    for forma in listar_formas(pagina):
        otra = fitz.Rect(forma["bbox"])
        if otra == caja:
            continue  # el mismo rectangulo no cuenta
        if otra.contains(caja):
            return True
    return False


def _se_enciman(rect_a, rect_b):
    """`True` si los dos rectangulos se cruzan con area en comun."""
    interseccion = fitz.Rect(rect_a) & fitz.Rect(rect_b)
    return interseccion.width > 0 and interseccion.height > 0
