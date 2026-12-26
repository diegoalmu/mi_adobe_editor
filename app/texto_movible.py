"""
texto_movible.py - Mover, redimensionar y borrar parrafos de texto del PDF
==========================================================================

Funciones para tratar un PARRAFO de texto (un recuadro azul de "Editar
contenido") como un objeto que se mueve, se redimensiona y se borra,
siguiendo `DISENO_MOVER_TEXTO.md` (Tarea 1). Este modulo NO crea
ventanas: se prueba sin Qt con `tests/test_texto_movible.py`.

Funciones:

- `normalizar_fuente(nombre)`: el nombre de una fuente sin prefijo de
  subconjunto, sin espacios, guiones ni guiones bajos y en minusculas
  (trampa 7).
- `spans_de_parrafo(pagina, bbox)`: las lineas que caben completas en
  el `bbox` del parrafo, de arriba a abajo, cada una con sus spans.
- `objetos_de_texto(pagina, parrafos)`: los parrafos que detecta
  `main.py` convertidos a objetos de seleccion
  `{"tipo": "texto", "bbox", "movible", "texto"}`.
- `html_de_parrafo(documento, pagina, bbox, conservar_renglones)`: el
  HTML, el CSS y el `fitz.Archive` para reescribir el parrafo con SU
  MISMA fuente (la incrustada en el PDF), y si se pudo conservar.
- `rect_que_cabe(rect, html, css, archivo, renglones=None)`: el
  rectangulo minimo, a partir de `rect`, donde el HTML si cabe
  (trampa 5).
- `desfase(rect, html, css, archivo)`: cuanto hay que correr el
  rectangulo para que el texto quede donde se pidio (trampa 6).
- `borrar_texto(pagina, bbox)`: quita SOLO el texto (sin tocar
  imagenes, dibujos ni poner parche blanco).
- `mover_texto(documento, numero_pagina, bbox, rect_nuevo,
  redimensionar=False)`: todo junto. Si algo falla, `ValueError` en
  espanol ANTES de tocar la pagina.

Todo lo comprobado con PyMuPDF 1.28.2 esta escrito en el diseno (trampas
5, 6 y 7).
"""

import re

import fitz  # PyMuPDF

# Las constantes de redaccion se importan del modulo "mupdf" de PyMuPDF
# (mismo patron que en objetos.py y formularios.py): PyMuPDF las
# re-exporta de forma dinamica y pyright no las ve por ese camino.
from pymupdf.mupdf import (
    PDF_REDACT_IMAGE_NONE,
    PDF_REDACT_LINE_ART_NONE,
    PDF_REDACT_TEXT_REMOVE,
)

from formato_html import cabe_texto_con_formato, fragmentos_a_html


# Tolerancia (en puntos) para decidir que una linea esta completamente
# dentro del recuadro del parrafo (los bbox vienen con decimales).
TOLERANCIA_DENTRO = 0.5

# Trampa 5: lo que se agrega al ANCHO del cuadro, en orden, hasta que el
# texto quepa. El alto crece de 2 en 2 puntos hasta 3 veces el original.
ANCHOS_EXTRA = (0, 2, 6, 12, 24)
PASO_ALTO = 2
MULTIPLICADOR_ALTO_MAXIMO = 3

# Familia de respaldo cuando no se puede extraer la fuente del PDF.
FAMILIA_RESPALDO = "sans-serif"

# Prefijo de subconjunto de las fuentes incrustadas: 6 mayusculas y "+".
_PREFIJO_SUBCONJUNTO = re.compile(r"^[A-Z]{6}\+")


# =========================================================================
# FUENTES
# =========================================================================

def bloques_de_texto(pagina):
    """Los bloques de `pagina.get_text("dict")` (lista vacia si no hay).

    El `isinstance` es para pyright: `get_text` declara que puede
    devolver texto o diccionario segun la opcion pedida.
    """
    info = pagina.get_text("dict")
    if not isinstance(info, dict):
        return []
    return info.get("blocks", [])


def normalizar_fuente(nombre):
    """Nombre de fuente comparable (trampa 7).

    `"JFZLXQ+OpenSans-Bold"` y `"OpenSans-Bold"` quedan como
    `"opensansbold"`; `"Nimbus Sans Regular"` y `"NimbusSans-Regular"`
    quedan como `"nimbussansregular"`.
    """
    sin_prefijo = _PREFIJO_SUBCONJUNTO.sub("", nombre or "")
    return re.sub(r"[\s\-_]", "", sin_prefijo).lower()


def _bytes_de_fuente(documento, pagina, nombre_span):
    """Los bytes de la fuente incrustada cuyo nombre coincide con el del span, o None."""
    buscado = normalizar_fuente(nombre_span)
    for fuente in pagina.get_fonts():
        xref, nombre_base = fuente[0], fuente[3]
        if normalizar_fuente(nombre_base) != buscado:
            continue
        try:
            extraida = documento.extract_font(xref)
        except Exception:
            return None
        contenido = extraida[3] if len(extraida) > 3 else b""
        return contenido or None
    return None


def _es_negrita(span):
    return "bold" in span["font"].lower() or bool(span["flags"] & 16)


def _es_cursiva(span):
    nombre = span["font"].lower()
    return "italic" in nombre or "oblique" in nombre or bool(span["flags"] & 2)


def _color_rgb(color_entero):
    """El color de un span (entero sRGB) como tupla (r, g, b) de 0 a 255."""
    return ((color_entero >> 16) & 255, (color_entero >> 8) & 255, color_entero & 255)


# =========================================================================
# LEER EL PARRAFO
# =========================================================================

def _dentro(interior, exterior, tolerancia=TOLERANCIA_DENTRO):
    return (
        interior.x0 >= exterior.x0 - tolerancia
        and interior.y0 >= exterior.y0 - tolerancia
        and interior.x1 <= exterior.x1 + tolerancia
        and interior.y1 <= exterior.y1 + tolerancia
    )


def spans_de_parrafo(pagina, bbox):
    """Las lineas cuyo bbox esta completamente dentro del bbox del parrafo.

    Devuelve una lista de diccionarios `{"bbox": fitz.Rect, "dir": (x, y),
    "spans": [...]}` ordenada de arriba a abajo (y despues de izquierda a
    derecha). Los spans vacios (solo espacios) se conservan: separan
    palabras.
    """
    bbox = fitz.Rect(bbox)
    lineas = []
    for bloque in bloques_de_texto(pagina):
        for linea in bloque.get("lines", []):
            rect_linea = fitz.Rect(linea["bbox"])
            if not _dentro(rect_linea, bbox):
                continue
            lineas.append({
                "bbox": rect_linea,
                "dir": tuple(linea["dir"]),
                "spans": list(linea["spans"]),
            })
    lineas.sort(key=lambda linea: (round(linea["bbox"].y0, 1), linea["bbox"].x0))
    return lineas


def es_movible(lineas):
    """True si todas las lineas son horizontales (el texto girado no se mueve)."""
    return bool(lineas) and all(
        abs(linea["dir"][0] - 1) < 0.001 and abs(linea["dir"][1]) < 0.001
        for linea in lineas
    )


def objetos_de_texto(pagina, parrafos):
    """Convierte los parrafos de `obtener_todos_los_parrafos` en objetos de seleccion.

    Cada uno queda `{"tipo": "texto", "bbox": fitz.Rect, "movible": bool,
    "texto": str}`. `movible` es False si alguna de sus lineas no es
    horizontal (el texto girado se selecciona y se borra, pero no se
    mueve). Se lee la pagina UNA sola vez para todos los parrafos.
    """
    lineas_pagina = []
    for bloque in bloques_de_texto(pagina):
        for linea in bloque.get("lines", []):
            lineas_pagina.append((fitz.Rect(linea["bbox"]), tuple(linea["dir"])))
    resultado = []
    for parrafo in parrafos:
        bbox = fitz.Rect(parrafo["bbox"])
        direcciones = [
            direccion for rect, direccion in lineas_pagina if _dentro(rect, bbox)
        ]
        movible = bool(direcciones) and all(
            abs(dx - 1) < 0.001 and abs(dy) < 0.001 for dx, dy in direcciones
        )
        resultado.append({
            "tipo": "texto",
            "bbox": bbox,
            "movible": movible,
            "texto": parrafo.get("texto", ""),
        })
    return resultado


def html_de_parrafo(documento, pagina, bbox, conservar_renglones):
    """Arma lo necesario para reescribir el parrafo con su fuente original.

    Devuelve `(html, css, archivo, fuente_original)`:

    - `html`: un fragmento por span (via `fragmentos_a_html`), con su
      tamano, color, negrita y cursiva. Entre renglones va `"\\n"` (se
      vuelve `<br>`) si `conservar_renglones` es True, o un espacio si es
      False (el texto se reacomoda al ancho nuevo).
    - `css`: un `@font-face` por cada fuente extraida (familias `fpdf0`,
      `fpdf1`...), con su peso y estilo para que no se simule negrita
      encima de una fuente que ya es negrita.
    - `archivo`: un `fitz.Archive` EN MEMORIA con los bytes de las fuentes.
    - `fuente_original`: False si algun span tuvo que usar `sans-serif`.

    Lanza `ValueError` si el recuadro no tiene texto.
    """
    lineas = spans_de_parrafo(pagina, bbox)
    if not lineas:
        raise ValueError("No se encontro texto dentro de ese recuadro.")

    archivo = fitz.Archive()
    declaraciones = []
    # (nombre normalizado, negrita, cursiva) -> familia css
    familias = {}
    # nombre normalizado -> archivo dentro del Archive (o None si no hay bytes)
    archivos_fuente = {}
    fuente_original = True
    fragmentos = []

    for indice_linea, linea in enumerate(lineas):
        if indice_linea > 0:
            separador = "\n" if conservar_renglones else " "
            # El separador hereda el formato del ultimo fragmento.
            if fragmentos:
                anterior = dict(fragmentos[-1])
                anterior["texto"] = separador
                fragmentos.append(anterior)
        for span in linea["spans"]:
            if span["text"] == "":
                continue
            negrita = _es_negrita(span)
            cursiva = _es_cursiva(span)
            normalizado = normalizar_fuente(span["font"])

            if normalizado not in archivos_fuente:
                contenido = _bytes_de_fuente(documento, pagina, span["font"])
                if contenido is None:
                    archivos_fuente[normalizado] = None
                else:
                    nombre_archivo = f"fpdf{len(archivos_fuente)}.ttf"
                    archivo.add((contenido, nombre_archivo))
                    archivos_fuente[normalizado] = nombre_archivo

            nombre_archivo = archivos_fuente[normalizado]
            if nombre_archivo is None:
                familia = FAMILIA_RESPALDO
                fuente_original = False
            else:
                clave = (normalizado, negrita, cursiva)
                if clave not in familias:
                    familia_nueva = f"fpdf{len(familias)}"
                    familias[clave] = familia_nueva
                    declaraciones.append(
                        f"@font-face {{ font-family: {familia_nueva}; "
                        f"font-weight: {'bold' if negrita else 'normal'}; "
                        f"font-style: {'italic' if cursiva else 'normal'}; "
                        f"src: url({nombre_archivo}); }}"
                    )
                familia = familias[clave]

            fragmentos.append({
                "texto": span["text"],
                "familia": familia,
                "tamano": round(span["size"], 2),
                "negrita": negrita,
                "cursiva": cursiva,
                "color": _color_rgb(span["color"]),
            })

    if not any(fragmento["texto"].strip() for fragmento in fragmentos):
        raise ValueError("No se encontro texto dentro de ese recuadro.")

    # Sin margenes del cuerpo: el texto empieza en la esquina del cuadro.
    declaraciones.append("body { margin: 0; padding: 0; }")
    return fragmentos_a_html(fragmentos), "\n".join(declaraciones), archivo, fuente_original


# =========================================================================
# MEDIR EN UN DOCUMENTO TEMPORAL
# =========================================================================

def _escribir_en_temporal(rect, html, css, archivo):
    """Escribe el HTML en una pagina temporal con el cuadro en (10, 10).

    Devuelve `(documento_temporal, pagina_temporal, rect_temporal,
    holgura)`. Quien llama cierra el documento.
    """
    documento_prueba = fitz.open()
    pagina_prueba = documento_prueba.new_page(
        width=max(rect.width, 10) + 40, height=max(rect.height, 10) + 40
    )
    rect_prueba = fitz.Rect(10, 10, 10 + rect.width, 10 + rect.height)
    resultado = pagina_prueba.insert_htmlbox(
        rect_prueba, html, css=css, archive=archivo, scale_low=1,
    )
    return documento_prueba, pagina_prueba, rect_prueba, resultado[0]


def _renglones_escritos(pagina):
    """Cuantos renglones distintos (por la altura de su linea base) tiene la pagina."""
    alturas = set()
    for bloque in bloques_de_texto(pagina):
        for linea in bloque.get("lines", []):
            for span in linea["spans"]:
                if span["text"].strip():
                    alturas.add(round(span["origin"][1]))
    return len(alturas)


def contar_renglones(rect, html, css, archivo):
    """Cuantos renglones ocupa el HTML escrito en `rect` (0 si no cabe)."""
    documento_prueba, pagina_prueba, _, holgura = _escribir_en_temporal(
        rect, html, css, archivo
    )
    try:
        if holgura < 0:
            return 0
        return _renglones_escritos(pagina_prueba)
    finally:
        documento_prueba.close()


def rect_que_cabe(rect, html, css, archivo, renglones=None):
    """El rectangulo minimo, creciendo desde `rect`, donde el HTML si cabe (trampa 5).

    Con el cuadro exacto del parrafo, `insert_htmlbox(..., scale_low=1)`
    suele responder que no cabe y no escribe nada. Aqui se prueba
    agregando ancho (0, 2, 6, 12, 24 pt) y, para cada ancho, alto de 2 en
    2 pt hasta 3 veces el alto original. La esquina superior izquierda no
    se mueve. Si se da `renglones`, solo sirve un cuadro donde el texto
    ocupe exactamente esa cantidad de renglones (al MOVER no debe partirse
    un renglon en dos). Si nada sirve, `ValueError`.
    """
    rect = fitz.Rect(rect)
    alto_maximo = max(rect.height, 1) * MULTIPLICADOR_ALTO_MAXIMO
    for ancho_extra in ANCHOS_EXTRA:
        alto_extra = 0.0
        while rect.height + alto_extra <= alto_maximo + 0.001:
            candidato = fitz.Rect(
                rect.x0, rect.y0, rect.x1 + ancho_extra, rect.y1 + alto_extra
            )
            if cabe_texto_con_formato(candidato, html, css, archivo):
                if renglones is None or contar_renglones(
                    candidato, html, css, archivo
                ) == renglones:
                    return candidato
                # Cabe pero partio renglones: con mas alto seguira igual;
                # hace falta mas ancho.
                break
            alto_extra += PASO_ALTO
    raise ValueError("El texto no cabe en ese tamano.")


def desfase(rect, html, css, archivo):
    """El `(dx, dy)` que hay que sumarle al rectangulo (trampa 6).

    `insert_htmlbox` deja el texto aproximadamente 1 pt a la derecha y
    1 pt mas arriba de donde se pide. Se escribe en un documento temporal,
    se mide la esquina del primer span con texto contra la esquina pedida
    y se devuelve la diferencia con signo contrario.
    """
    rect = fitz.Rect(rect)
    documento_prueba, pagina_prueba, rect_prueba, holgura = _escribir_en_temporal(
        rect, html, css, archivo
    )
    try:
        if holgura < 0:
            raise ValueError("El texto no cabe en ese tamano.")
        primero = None
        for bloque in bloques_de_texto(pagina_prueba):
            for linea in bloque.get("lines", []):
                for span in linea["spans"]:
                    if not span["text"].strip():
                        continue
                    caja = fitz.Rect(span["bbox"])
                    if primero is None or (caja.y0, caja.x0) < (primero.y0, primero.x0):
                        primero = caja
        if primero is None:
            return (0.0, 0.0)
        return (rect_prueba.x0 - primero.x0, rect_prueba.y0 - primero.y0)
    finally:
        documento_prueba.close()


def caja_escrita(rect, html, css, archivo):
    """El recuadro que ocupan los renglones al escribir el HTML en `rect`.

    Se mide en un documento temporal (la union de los spans con texto) y
    se traslada a las coordenadas de `rect`. Sirve para que, despues de
    mover, el contorno de la seleccion y el siguiente movimiento usen el
    lugar REAL del texto y no el cuadro pedido (que suele ser mas grande
    por la trampa 5). Si no se escribio nada, devuelve `rect`.
    """
    rect = fitz.Rect(rect)
    documento_prueba, pagina_prueba, rect_prueba, holgura = _escribir_en_temporal(
        rect, html, css, archivo
    )
    try:
        if holgura < 0:
            return rect
        union = None
        for bloque in bloques_de_texto(pagina_prueba):
            for linea in bloque.get("lines", []):
                for span in linea["spans"]:
                    if not span["text"].strip():
                        continue
                    caja = fitz.Rect(span["bbox"])
                    union = caja if union is None else union | caja
        if union is None:
            return rect
        dx, dy = rect.x0 - rect_prueba.x0, rect.y0 - rect_prueba.y0
        return fitz.Rect(union.x0 + dx, union.y0 + dy, union.x1 + dx, union.y1 + dy)
    finally:
        documento_prueba.close()


# =========================================================================
# BORRAR Y MOVER
# =========================================================================

def borrar_texto(pagina, bbox):
    """Quita SOLO el texto de las lineas del parrafo.

    Se redacta linea por linea (no el recuadro completo) para no tocar
    letras de un renglon vecino cuyo bbox se encime con el del parrafo.
    No pone parche blanco y no toca imagenes ni dibujos: un banner que
    este debajo sigue igual.
    """
    lineas = spans_de_parrafo(pagina, bbox)
    if not lineas:
        return
    for linea in lineas:
        caja = linea["bbox"]
        # Solo la franja central del renglon: las letras se reconocen por
        # su centro y asi no se alcanzan las del renglon de arriba o abajo.
        margen = caja.height * 0.25
        pagina.add_redact_annot(
            fitz.Rect(caja.x0, caja.y0 + margen, caja.x1, caja.y1 - margen),
            fill=False,
        )
    pagina.apply_redactions(
        images=PDF_REDACT_IMAGE_NONE,
        graphics=PDF_REDACT_LINE_ART_NONE,
        text=PDF_REDACT_TEXT_REMOVE,
    )


def preparar_texto(documento, pagina, bbox, rect_nuevo, redimensionar=False):
    """Calcula TODO lo necesario para escribir el parrafo en `rect_nuevo`, sin tocar la pagina.

    Devuelve un diccionario `{"html", "css", "archivo", "rect", "bbox",
    "fuente_original"}`, donde `rect` es el rectangulo que se le pasa a
    `insert_htmlbox` (con la trampa 5 y la 6 corregidas) y `bbox` el
    recuadro que ocuparan los renglones (`caja_escrita`). Con `redimensionar=False` el texto
    conserva sus renglones; con True se reacomoda al ancho de
    `rect_nuevo`. Lanza `ValueError` si el texto no se puede mover.
    """
    lineas = spans_de_parrafo(pagina, bbox)
    if not lineas:
        raise ValueError("No se encontro texto dentro de ese recuadro.")
    if not es_movible(lineas):
        raise ValueError("El texto girado no se puede mover.")

    conservar = not redimensionar
    html, css, archivo, fuente_original = html_de_parrafo(
        documento, pagina, bbox, conservar
    )
    rect_nuevo = fitz.Rect(rect_nuevo)
    if redimensionar:
        rect = rect_que_cabe(rect_nuevo, html, css, archivo)
    else:
        rect = rect_que_cabe(
            rect_nuevo, html, css, archivo, renglones=len(_alturas_de(lineas))
        )
    dx, dy = desfase(rect, html, css, archivo)
    rect_final = fitz.Rect(rect.x0 + dx, rect.y0 + dy, rect.x1 + dx, rect.y1 + dy)
    return {
        "html": html,
        "css": css,
        "archivo": archivo,
        "rect": rect_final,
        "bbox": caja_escrita(rect_final, html, css, archivo),
        "fuente_original": fuente_original,
    }


def escribir_texto(pagina, preparado):
    """Escribe en la pagina el texto que dejo listo `preparar_texto`."""
    pagina.insert_htmlbox(
        preparado["rect"], preparado["html"], css=preparado["css"],
        archive=preparado["archivo"], scale_low=1,
    )


def mover_texto(documento, numero_pagina, bbox, rect_nuevo, redimensionar=False):
    """Mueve (o redimensiona) un parrafo de texto a `rect_nuevo`.

    Primero se arma el HTML y se calcula el cuadro (despues de borrar el
    texto ya no existe); si algo falla, `ValueError` sin tocar la pagina.
    Luego se borra y se escribe. Devuelve `fuente_original` (False si
    algun span no conservo su fuente y se escribio con `sans-serif`).
    """
    pagina = documento[numero_pagina]
    preparado = preparar_texto(documento, pagina, bbox, rect_nuevo, redimensionar)
    borrar_texto(pagina, bbox)
    # Se vuelve a pedir la pagina: tras apply_redactions el objeto
    # anterior puede guardar datos viejos (trampa 1 de objetos.py).
    pagina = documento[numero_pagina]
    escribir_texto(pagina, preparado)
    return preparado["fuente_original"]


def _alturas_de(lineas):
    """Los renglones distintos de las lineas (por la altura de su linea base)."""
    alturas = set()
    for linea in lineas:
        for span in linea["spans"]:
            if span["text"].strip():
                alturas.add(round(span["origin"][1]))
    return alturas
