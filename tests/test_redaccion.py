"""Pruebas de app/redaccion.py (Tarea 1 del diseno de Redaccion permanente).

Sin Qt. Cada prueba crea su PDF en memoria.
"""

import fitz
import pytest

from redaccion import (
    aplicar_redacciones,
    contar_marcas,
    listar_marcas,
    marca_en_punto,
    marcar_area,
    marcar_texto,
    quitar_marca,
)

SECRETO = "RFC ABCD800101XYZ"
VECINO = "Total a pagar"


def _documento(paginas=1):
    documento = fitz.open()
    for _ in range(paginas):
        pagina = documento.new_page()
        pagina.insert_text((50, 100), SECRETO, fontsize=12)
        pagina.insert_text((50, 120), VECINO, fontsize=12)
        pagina.draw_rect(fitz.Rect(300, 300, 400, 350), color=None, fill=(0, 0, 1))
    return documento


def _texto(documento, indice=0):
    return str(documento[indice].get_text())


def test_marcar_no_borra_nada_y_aplicar_si():
    documento = _documento()
    rect = documento[0].search_for(SECRETO)[0]
    marcar_area(documento[0], rect)
    assert SECRETO in _texto(documento)
    assert contar_marcas(documento) == 1

    assert aplicar_redacciones(documento) == 1
    assert "ABCD800101XYZ" not in _texto(documento)
    assert VECINO in _texto(documento)
    assert b"ABCD800101XYZ" not in documento.tobytes(garbage=3, deflate=True)
    assert contar_marcas(documento) == 0


def test_queda_un_cuadro_negro_y_el_dibujo_de_fuera_sigue():
    documento = _documento()
    rect = documento[0].search_for(SECRETO)[0]
    marcar_area(documento[0], rect)
    aplicar_redacciones(documento)
    pagina = documento[0]
    pixmap = pagina.get_pixmap(clip=rect + (1, 1, -1, -1))
    assert set(pixmap.samples) == {0}  # todo negro
    rellenos = [d for d in pagina.get_drawings() if d.get("fill") == (0.0, 0.0, 1.0)]
    assert len(rellenos) == 1


def test_la_imagen_debajo_queda_negra():
    documento = fitz.open()
    pagina = documento.new_page()
    imagen = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 40))
    imagen.set_rect(imagen.irect, (255, 255, 0))
    pagina.insert_image(fitz.Rect(100, 100, 300, 300), pixmap=imagen)
    marcar_area(pagina, fitz.Rect(150, 150, 250, 250))
    aplicar_redacciones(documento)
    pagina = documento[0]
    centro = pagina.get_pixmap(clip=fitz.Rect(180, 180, 220, 220))
    assert set(centro.samples) == {0}
    orilla = pagina.get_pixmap(clip=fitz.Rect(105, 105, 120, 120))
    assert max(orilla.samples) == 255  # fuera de la marca sigue amarilla


def test_marcar_texto_en_dos_paginas_sin_distinguir_mayusculas():
    documento = _documento(paginas=2)
    assert marcar_texto(documento, "abcd800101xyz") == 2
    aplicar_redacciones(documento)
    for indice in range(2):
        assert "ABCD800101XYZ" not in _texto(documento, indice)
        assert VECINO in _texto(documento, indice)
        assert "RFC" in _texto(documento, indice)


def test_marcar_texto_sin_apariciones_y_vacio():
    documento = _documento()
    assert marcar_texto(documento, "no aparece") == 0
    with pytest.raises(ValueError):
        marcar_texto(documento, "   ")


def test_marca_en_punto_y_quitar_marca():
    documento = _documento()
    pagina = documento[0]
    marca = marcar_area(pagina, fitz.Rect(40, 85, 200, 105))
    assert marca_en_punto(pagina, (100, 95)) is not None
    assert marca_en_punto(pagina, (500, 500)) is None
    quitar_marca(pagina, marca["xref"])
    assert listar_marcas(pagina) == []
    assert aplicar_redacciones(documento) == 0
    assert SECRETO in _texto(documento)
    with pytest.raises(ValueError):
        quitar_marca(pagina, marca["xref"])


def test_cuadro_demasiado_chico_es_error():
    documento = _documento()
    with pytest.raises(ValueError):
        marcar_area(documento[0], fitz.Rect(100, 100, 101, 101))
    assert listar_marcas(documento[0]) == []
