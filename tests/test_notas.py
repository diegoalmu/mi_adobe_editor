"""Pruebas de app/notas.py (Tarea 1 del diseno de Notas).

Solo PyMuPDF, sin Qt. Cada prueba crea su propio PDF en memoria.
"""

import fitz
import pytest

from notas import (
    LADO_ICONO,
    borrar_nota,
    cambiar_texto_nota,
    crear_nota,
    listar_notas,
    nota_en_punto,
)

TEXTO = "Revisar el precio\ncon el área de ventas ñ"


def _pagina():
    documento = fitz.open()
    return documento, documento.new_page(width=595, height=842)


def test_crear_nota_con_varios_renglones_y_acentos_sobrevive_al_guardar():
    documento, pagina = _pagina()
    nota = crear_nota(pagina, (100, 120), TEXTO)
    assert nota["texto"] == TEXTO
    assert nota["bbox"].tl == fitz.Point(100, 120)
    assert nota["bbox"].width == LADO_ICONO

    copia = fitz.open("pdf", documento.tobytes())
    notas = listar_notas(copia[0])
    assert [n["texto"] for n in notas] == [TEXTO]


def test_nota_vacia_es_error_sin_cambiar_la_pagina():
    _, pagina = _pagina()
    with pytest.raises(ValueError):
        crear_nota(pagina, (100, 100), "   \n ")
    assert listar_notas(pagina) == []


def test_clic_en_la_orilla_deja_el_icono_dentro_de_la_pagina():
    _, pagina = _pagina()
    nota = crear_nota(pagina, (594, 841), "orilla")
    assert pagina.rect.contains(nota["bbox"])


def test_el_icono_se_dibuja_en_la_pagina():
    _, pagina = _pagina()
    nota = crear_nota(pagina, (100, 100), "visible")
    pixmap = pagina.get_pixmap(clip=nota["bbox"])
    muestras = pixmap.samples
    no_blancos = sum(
        1 for i in range(0, len(muestras), pixmap.n)
        if muestras[i:i + 3] != b"\xff\xff\xff"
    )
    assert no_blancos > 50


def test_nota_en_punto_encuentra_la_de_encima_y_none_lejos():
    _, pagina = _pagina()
    crear_nota(pagina, (100, 100), "abajo")
    crear_nota(pagina, (105, 105), "encima")
    encima = nota_en_punto(pagina, (110, 110))
    abajo = nota_en_punto(pagina, (101, 101))
    assert encima is not None and encima["texto"] == "encima"
    assert abajo is not None and abajo["texto"] == "abajo"
    assert nota_en_punto(pagina, (300, 300)) is None


def test_cambiar_texto_de_una_nota():
    _, pagina = _pagina()
    nota = crear_nota(pagina, (100, 100), "viejo")
    assert cambiar_texto_nota(pagina, nota["xref"], "nuevo") == "cambiada"
    assert [n["texto"] for n in listar_notas(pagina)] == ["nuevo"]


def test_texto_vacio_borra_la_nota():
    _, pagina = _pagina()
    nota = crear_nota(pagina, (100, 100), "se va")
    assert cambiar_texto_nota(pagina, nota["xref"], "") == "borrada"
    assert listar_notas(pagina) == []


def test_borrar_una_de_dos_deja_la_otra():
    _, pagina = _pagina()
    primera = crear_nota(pagina, (100, 100), "primera")
    crear_nota(pagina, (300, 300), "segunda")
    borrar_nota(pagina, primera["xref"])
    assert [n["texto"] for n in listar_notas(pagina)] == ["segunda"]
    with pytest.raises(ValueError):
        borrar_nota(pagina, primera["xref"])
