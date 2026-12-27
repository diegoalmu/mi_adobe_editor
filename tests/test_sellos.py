"""Pruebas de app/sellos.py (Tarea 1 del diseno de Sellos).

Solo PyMuPDF, sin Qt. Cada prueba crea su propio PDF en memoria; la
imagen de prueba se crea en la carpeta temporal de pytest.
"""

import fitz
import pytest

from sellos import (
    ALTO_CLIC_TEXTO,
    ANCHO_CLIC_IMAGEN,
    COLOR_SELLO_PROPIO,
    ROJO,
    VERDE,
    borrar_sello,
    color_de_sello,
    imagen_de_sello_de_texto,
    listar_sellos,
    poner_sello_de_imagen,
    poner_sello_de_texto,
    rect_para_sello,
    sello_en_punto,
)

AMARILLO = (1.0, 1.0, 0.0)


def _pagina():
    documento = fitz.open()
    return documento, documento.new_page(width=595, height=842)


def _colores(pagina, rect):
    pixmap = pagina.get_pixmap(clip=rect)
    muestras = pixmap.samples
    return [tuple(muestras[i:i + 3]) for i in range(0, len(muestras), pixmap.n)]


def _png(tmp_path, ancho=40, alto=20):
    ruta = tmp_path / "logo.png"
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, ancho, alto))
    pixmap.set_rect(pixmap.irect, (0, 0, 255))
    pixmap.save(str(ruta))
    return str(ruta)


def test_colores_de_la_lista_y_del_texto_propio():
    assert color_de_sello("APROBADO") == VERDE
    assert color_de_sello("CANCELADO") == ROJO
    assert color_de_sello("Entregado a Juan") == COLOR_SELLO_PROPIO


def test_imagen_de_sello_tiene_transparencia_y_el_texto_cabe():
    imagen = imagen_de_sello_de_texto("APROBADO ÑÁ", VERDE)
    assert imagen.alpha
    # La esquina de afuera del marco redondeado es transparente
    assert imagen.pixel(1, 1)[3] == 0
    with pytest.raises(ValueError):
        imagen_de_sello_de_texto("   ", VERDE)


def test_sello_de_texto_se_ve_con_su_color_y_deja_ver_el_fondo():
    documento, pagina = _pagina()
    pagina.draw_rect(fitz.Rect(50, 50, 500, 200), color=None, fill=AMARILLO)
    sello = poner_sello_de_texto(pagina, fitz.Rect(100, 100, 400, 160), "PAGADO")
    colores = _colores(pagina, sello["bbox"])
    verdes = [c for c in colores if c[1] > 100 and c[0] < 80 and c[2] < 80]
    amarillos = [c for c in colores if c[0] > 230 and c[1] > 230 and c[2] < 40]
    assert len(verdes) > 100
    assert len(amarillos) > len(colores) // 3  # el fondo se sigue viendo

    copia = fitz.open("pdf", documento.tobytes())
    assert [s["texto"] for s in listar_sellos(copia[0])] == ["PAGADO"]


def test_sello_de_texto_vacio_es_error_sin_cambiar_la_pagina():
    _, pagina = _pagina()
    with pytest.raises(ValueError):
        poner_sello_de_texto(pagina, fitz.Rect(100, 100, 101, 101), "")
    assert listar_sellos(pagina) == []


def test_un_clic_da_el_tamano_estandar_centrado():
    _, pagina = _pagina()
    sello = poner_sello_de_texto(pagina, fitz.Rect(300, 400, 301, 401), "URGENTE")
    caja = sello["bbox"]
    assert abs(caja.height - ALTO_CLIC_TEXTO) < 1
    assert abs((caja.x0 + caja.x1) / 2 - 300.5) < 1
    assert abs((caja.y0 + caja.y1) / 2 - 400.5) < 1


def test_un_clic_en_la_orilla_deja_el_sello_dentro():
    _, pagina = _pagina()
    sello = poner_sello_de_texto(pagina, fitz.Rect(593, 840, 594, 841), "CONFIDENCIAL")
    assert (pagina.rect + (-0.5, -0.5, 0.5, 0.5)).contains(sello["bbox"])


def test_un_cuadro_arrastrado_conserva_la_proporcion():
    _, pagina = _pagina()
    rect = rect_para_sello(pagina, fitz.Rect(100, 100, 300, 300), 4.0)
    assert abs(rect.width - 200) < 0.01
    assert abs(rect.width / rect.height - 4.0) < 0.01
    assert abs((rect.y0 + rect.y1) / 2 - 200) < 0.01


def test_sello_de_imagen_respeta_la_proporcion(tmp_path):
    _, pagina = _pagina()
    sello = poner_sello_de_imagen(pagina, fitz.Rect(200, 200, 201, 201), _png(tmp_path))
    caja = sello["bbox"]
    assert abs(caja.width - ANCHO_CLIC_IMAGEN) < 1
    assert abs(caja.width / caja.height - 2.0) < 0.05
    azules = [c for c in _colores(pagina, caja) if c[2] > 200 and c[0] < 50]
    assert len(azules) > 100
    assert sello["texto"] == "logo.png"


def test_imagen_que_no_existe_es_error_sin_cambiar_la_pagina(tmp_path):
    _, pagina = _pagina()
    with pytest.raises(ValueError):
        poner_sello_de_imagen(pagina, fitz.Rect(200, 200, 201, 201), str(tmp_path / "no.png"))
    assert listar_sellos(pagina) == []


def test_sello_en_punto_y_borrar_sello():
    _, pagina = _pagina()
    primero = poner_sello_de_texto(pagina, fitz.Rect(100, 100, 101, 101), "APROBADO")
    poner_sello_de_texto(pagina, fitz.Rect(100, 500, 101, 501), "PAGADO")
    encontrado = sello_en_punto(pagina, (100, 100))
    assert encontrado is not None and encontrado["texto"] == "APROBADO"
    assert sello_en_punto(pagina, (500, 300)) is None

    borrar_sello(pagina, primero["xref"])
    assert [s["texto"] for s in listar_sellos(pagina)] == ["PAGADO"]
    with pytest.raises(ValueError):
        borrar_sello(pagina, primero["xref"])
