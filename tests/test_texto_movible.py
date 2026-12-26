"""Pruebas de app/texto_movible.py (Tarea 1 del diseno de Mover texto).

Este modulo solo usa PyMuPDF (sin Qt). Cada prueba crea su propio PDF en
memoria con una fuente INCRUSTADA (la receta del diseno:
`pagina.insert_font` con la fuente "helv" que trae PyMuPDF, y despues
`fitz.open("pdf", documento.tobytes())`), nunca la ficha de Tecnoled.

El import va sin prefijo de paquete (from texto_movible import ...)
porque asi corre el programa.
"""

import fitz
import pytest

from texto_movible import (
    bloques_de_texto,
    borrar_texto,
    contar_renglones,
    desfase,
    html_de_parrafo,
    mover_texto,
    normalizar_fuente,
    rect_que_cabe,
    spans_de_parrafo,
)
from formato_html import cabe_texto_con_formato


TAMANO = 14
RENGLON_1 = "Primer renglon del parrafo"
RENGLON_2 = "Segundo renglon aqui"
VECINO = "Vecino pegado"
COLOR_BANNER = (0, 0, 1)


def _documento(con_banner=False, con_vecino=False):
    """PDF de una pagina con un parrafo de dos renglones en fuente incrustada.

    Devuelve `(documento, bbox_del_parrafo)`. Con `con_vecino`, debajo
    queda otro renglon a 2 pt del parrafo. Con `con_banner`, el parrafo
    va en blanco sobre un rectangulo azul.
    """
    documento = fitz.open()
    pagina = documento.new_page()
    if con_banner:
        pagina.draw_rect(
            fitz.Rect(40, 90, 400, 140), color=COLOR_BANNER, fill=COLOR_BANNER
        )
    pagina.insert_font(fontname="MiFuente", fontbuffer=fitz.Font("helv").buffer)
    color = (1, 1, 1) if con_banner else (0, 0, 0)
    pagina.insert_text((50, 110), RENGLON_1, fontname="MiFuente", fontsize=TAMANO, color=color)
    pagina.insert_text((50, 128), RENGLON_2, fontname="MiFuente", fontsize=TAMANO, color=color)
    documento = fitz.open("pdf", documento.tobytes())

    pagina = documento[0]
    lineas = [
        fitz.Rect(linea["bbox"])
        for bloque in bloques_de_texto(pagina)
        for linea in bloque.get("lines", [])
    ]
    bbox = fitz.Rect(lineas[0])
    for rect in lineas[1:]:
        bbox |= rect

    if con_vecino:
        # El vecino se agrega DESPUES de medir el parrafo: su bbox empieza
        # 2 pt debajo del bbox del parrafo (su ascendente mide ~15.05 pt).
        documento_con_vecino = fitz.open("pdf", documento.tobytes())
        pagina = documento_con_vecino[0]
        pagina.insert_font(fontname="MiFuente", fontbuffer=fitz.Font("helv").buffer)
        pagina.insert_text(
            (50, bbox.y1 + 2 + 15.05), VECINO, fontname="MiFuente", fontsize=TAMANO
        )
        documento = fitz.open("pdf", documento_con_vecino.tobytes())
    return documento, bbox


def _lineas(pagina):
    """[(texto, bbox, fuente)] de cada linea con texto de la pagina."""
    resultado = []
    for bloque in bloques_de_texto(pagina):
        for linea in bloque.get("lines", []):
            texto = "".join(span["text"] for span in linea["spans"]).strip()
            if texto:
                resultado.append(
                    (texto, fitz.Rect(linea["bbox"]), linea["spans"][0]["font"])
                )
    return resultado


def _cerca(a, b, tolerancia=1.0):
    return abs(a - b) <= tolerancia


# -------------------------------------------------------------------------
# Fuentes y lectura
# -------------------------------------------------------------------------

def test_normalizar_fuente_quita_prefijo_espacios_y_guiones():
    assert normalizar_fuente("JFZLXQ+OpenSans-Bold") == "opensansbold"
    assert normalizar_fuente("OpenSans-Bold") == "opensansbold"
    assert normalizar_fuente("Nimbus Sans Regular") == normalizar_fuente("NimbusSans-Regular")
    assert normalizar_fuente("Mi_Fuente") == "mifuente"


def test_spans_de_parrafo_solo_lineas_completas_en_orden():
    documento, bbox = _documento(con_vecino=True)
    lineas = spans_de_parrafo(documento[0], bbox)
    textos = ["".join(s["text"] for s in linea["spans"]) for linea in lineas]
    assert textos == [RENGLON_1, RENGLON_2]


def test_html_de_parrafo_usa_la_fuente_incrustada():
    documento, bbox = _documento()
    html, css, _, fuente_original = html_de_parrafo(documento, documento[0], bbox, True)
    assert fuente_original is True
    assert "@font-face" in css
    assert "fpdf0" in html
    assert "<br>" in html


def test_html_de_parrafo_sin_conservar_renglones_usa_espacio():
    documento, bbox = _documento()
    html, _, _, _ = html_de_parrafo(documento, documento[0], bbox, False)
    assert "<br>" not in html


def test_html_de_parrafo_sin_texto_es_error():
    documento, _ = _documento()
    with pytest.raises(ValueError):
        html_de_parrafo(documento, documento[0], fitz.Rect(300, 500, 400, 600), True)


# -------------------------------------------------------------------------
# Trampas 5 y 6
# -------------------------------------------------------------------------

def test_rect_que_cabe_crece_lo_minimo():
    documento, bbox = _documento()
    html, css, archivo, _ = html_de_parrafo(documento, documento[0], bbox, True)
    rect = rect_que_cabe(bbox, html, css, archivo, renglones=2)
    assert cabe_texto_con_formato(rect, html, css, archivo)
    assert contar_renglones(rect, html, css, archivo) == 2
    # La esquina no se mueve y crece a lo mas lo que permite el diseno.
    assert rect.x0 == bbox.x0 and rect.y0 == bbox.y0
    assert bbox.width <= rect.width <= bbox.width + 24
    assert bbox.height <= rect.height <= bbox.height * 3
    # Un paso menos de alto ya no sirve (es el minimo para ese ancho).
    if rect.height - 2 >= bbox.height:
        menor = fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y1 - 2)
        assert not (
            cabe_texto_con_formato(menor, html, css, archivo)
            and contar_renglones(menor, html, css, archivo) == 2
        )


def test_rect_que_cabe_sin_lugar_es_error():
    documento, bbox = _documento()
    html, css, archivo, _ = html_de_parrafo(documento, documento[0], bbox, True)
    with pytest.raises(ValueError):
        rect_que_cabe(fitz.Rect(0, 0, 10, 5), html, css, archivo)


def test_desfase_corrige_la_posicion():
    documento, bbox = _documento()
    html, css, archivo, _ = html_de_parrafo(documento, documento[0], bbox, True)
    rect = rect_que_cabe(fitz.Rect(100, 300, 100 + bbox.width, 300 + bbox.height),
                         html, css, archivo, renglones=2)
    dx, dy = desfase(rect, html, css, archivo)
    corregido = fitz.Rect(rect.x0 + dx, rect.y0 + dy, rect.x1 + dx, rect.y1 + dy)

    prueba = fitz.open()
    pagina = prueba.new_page()
    pagina.insert_htmlbox(corregido, html, css=css, archive=archivo, scale_low=1)
    primera = _lineas(pagina)[0][1]
    assert abs(primera.x0 - rect.x0) < 0.5
    assert abs(primera.y0 - rect.y0) < 0.5


# -------------------------------------------------------------------------
# Borrar y mover
# -------------------------------------------------------------------------

def test_mover_parrafo_deja_el_texto_en_el_lugar_nuevo():
    documento, bbox = _documento()
    destino = fitz.Rect(80, 400, 80 + bbox.width, 400 + bbox.height)
    assert mover_texto(documento, 0, bbox, destino) is True

    lineas = _lineas(documento[0])
    assert [texto for texto, _, _ in lineas] == [RENGLON_1, RENGLON_2]
    primera = lineas[0][1]
    assert _cerca(primera.x0, destino.x0) and _cerca(primera.y0, destino.y0)
    # Ya no queda nada en el lugar viejo.
    assert all(not fitz.Rect(caja).intersects(bbox) for _, caja, _ in lineas)


def test_mover_conserva_la_fuente_incrustada():
    documento, bbox = _documento()
    fuente_antes = _lineas(documento[0])[0][2]
    mover_texto(documento, 0, bbox, fitz.Rect(80, 400, 80 + bbox.width, 400 + bbox.height))
    assert all(fuente == fuente_antes for _, _, fuente in _lineas(documento[0]))


def test_vecino_pegado_no_pierde_letras():
    documento, bbox = _documento(con_vecino=True)
    mover_texto(documento, 0, bbox, fitz.Rect(80, 400, 80 + bbox.width, 400 + bbox.height))
    textos = [texto for texto, _, _ in _lineas(documento[0])]
    assert VECINO in textos


def test_banner_debajo_sigue_y_no_hay_pixeles_blancos():
    documento, bbox = _documento(con_banner=True)
    banner = fitz.Rect(40, 90, 400, 140)
    mover_texto(documento, 0, bbox, fitz.Rect(80, 400, 80 + bbox.width, 400 + bbox.height))

    pagina = documento[0]
    rellenos = [d for d in pagina.get_drawings() if d.get("fill") is not None]
    assert any(fitz.Rect(d["rect"]) == banner for d in rellenos)

    # Dentro del banner (donde estaba el texto blanco) ya no hay ningun
    # pixel blanco: no quedo texto ni parche.
    pixmap = pagina.get_pixmap(clip=banner + (2, 2, -2, -2))
    muestras = pixmap.samples
    for indice in range(0, len(muestras), pixmap.n):
        r, g, b = muestras[indice], muestras[indice + 1], muestras[indice + 2]
        assert not (r > 200 and g > 200 and b > 200)


def test_no_cabe_no_cambia_la_pagina():
    # Se compara el contenido de la pagina y su texto (no documento.tobytes():
    # cada llamada genera un /ID distinto aunque nada cambie).
    documento, bbox = _documento()
    contenido_antes = documento[0].read_contents()
    texto_antes = documento[0].get_text("text")
    with pytest.raises(ValueError):
        mover_texto(documento, 0, bbox, fitz.Rect(80, 400, 90, 405), redimensionar=True)
    assert documento[0].read_contents() == contenido_antes
    assert documento[0].get_text("text") == texto_antes


def test_redimensionar_a_la_mitad_deja_mas_renglones():
    documento, bbox = _documento()
    destino = fitz.Rect(80, 400, 80 + bbox.width / 2, 400 + bbox.height)
    mover_texto(documento, 0, bbox, destino, redimensionar=True)
    lineas = _lineas(documento[0])
    assert len(lineas) > 2
    assert " ".join(texto for texto, _, _ in lineas) == f"{RENGLON_1} {RENGLON_2}"


def test_borrar_texto_quita_solo_ese_parrafo():
    documento, bbox = _documento(con_vecino=True)
    borrar_texto(documento[0], bbox)
    textos = [texto for texto, _, _ in _lineas(documento[0])]
    assert textos == [VECINO]
