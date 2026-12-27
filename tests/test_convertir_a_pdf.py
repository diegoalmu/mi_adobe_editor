"""Pruebas de app/convertir_a_pdf.py (Tarea 1 del diseno de Crear PDF).

Sin Qt. Las imagenes se crean en la carpeta temporal de pytest. Las
pruebas que necesitan LibreOffice se SALTAN si no esta instalado (en
endor-pc lo instala Diego con `sudo apt install libreoffice-writer-nogui`).
"""

import fitz
import pytest

from convertir_a_pdf import (
    ALTO_CARTA,
    ANCHO_CARTA,
    MARGEN,
    buscar_libreoffice,
    imagenes_a_pdf,
    word_a_pdf,
)

HAY_LIBREOFFICE = buscar_libreoffice() is not None


def _imagen(tmp_path, nombre, ancho, alto, color=(255, 0, 0)):
    ruta = tmp_path / nombre
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, ancho, alto))
    pixmap.set_rect(pixmap.irect, color)
    pixmap.save(str(ruta))
    return str(ruta)


def _bbox_imagen(pagina):
    info = pagina.get_image_info()
    assert len(info) == 1
    return fitz.Rect(info[0]["bbox"])


def test_una_pagina_carta_por_imagen_con_su_orientacion(tmp_path):
    vertical = _imagen(tmp_path, "vertical.png", 100, 200)
    horizontal = _imagen(tmp_path, "horizontal.jpg", 300, 100, (0, 0, 255))
    documento = imagenes_a_pdf([vertical, horizontal])
    assert len(documento) == 2
    assert (documento[0].rect.width, documento[0].rect.height) == (ANCHO_CARTA, ALTO_CARTA)
    assert (documento[1].rect.width, documento[1].rect.height) == (ALTO_CARTA, ANCHO_CARTA)


def test_la_imagen_queda_dentro_del_margen_centrada_y_sin_deformarse(tmp_path):
    documento = imagenes_a_pdf([_imagen(tmp_path, "foto.png", 100, 200)])
    pagina = documento[0]
    caja = _bbox_imagen(pagina)
    area = pagina.rect + (MARGEN, MARGEN, -MARGEN, -MARGEN)
    assert (area + (-0.5, -0.5, 0.5, 0.5)).contains(caja)
    assert abs(caja.width / caja.height - 0.5) < 0.01
    assert abs((caja.x0 + caja.x1) / 2 - pagina.rect.width / 2) < 0.5


def test_imagen_invalida_es_error_con_su_nombre(tmp_path):
    buena = _imagen(tmp_path, "buena.png", 50, 50)
    mala = tmp_path / "rota.png"
    mala.write_text("esto no es una imagen")
    with pytest.raises(ValueError, match="rota.png"):
        imagenes_a_pdf([buena, str(mala)])


def test_sin_imagenes_es_error():
    with pytest.raises(ValueError):
        imagenes_a_pdf([])


def test_sin_libreoffice_dice_como_instalarlo(tmp_path, monkeypatch):
    import convertir_a_pdf
    documento = tmp_path / "cotizacion.docx"
    documento.write_bytes(b"x")
    monkeypatch.setattr(convertir_a_pdf, "buscar_libreoffice", lambda: None)
    with pytest.raises(ValueError, match="apt install libreoffice-writer-nogui"):
        word_a_pdf(str(documento))


def test_un_archivo_que_no_es_de_word_es_error(tmp_path):
    otro = tmp_path / "notas.txt"
    otro.write_text("hola")
    with pytest.raises(ValueError, match="no es un documento de Word"):
        word_a_pdf(str(otro), programa="soffice")


@pytest.mark.skipif(not HAY_LIBREOFFICE, reason="LibreOffice no esta instalado")
def test_word_a_pdf_conserva_el_texto(tmp_path):
    import docx  # viene con pdf2docx
    ruta = tmp_path / "cotizacion.docx"
    archivo = docx.Document()
    archivo.add_paragraph("Cotización número 42")
    archivo.save(str(ruta))
    documento = word_a_pdf(str(ruta))
    assert len(documento) >= 1
    assert "Cotización número 42" in str(documento[0].get_text())
    # No deja archivos junto al original
    assert sorted(p.name for p in tmp_path.iterdir()) == ["cotizacion.docx"]
