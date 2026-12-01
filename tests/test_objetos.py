"""Pruebas de app/objetos.py (Tarea 1 del diseno de Seleccionar objetos).

Este modulo solo usa PyMuPDF (sin Qt), asi que las pruebas corren sin
QApplication. Cada prueba crea su propio PDF en memoria (imagenes PNG
CON transparencia, formas, lineas y texto), sin archivos externos.

Trampa 1 del diseno: `pagina.get_image_info(xrefs=True)` guarda su
resultado dentro del objeto `pagina`, asi que despues de borrar o mover
estas pruebas vuelven a pedir la pagina con `documento[n]` antes de
listar (ahi si se ve el cambio).

El import va sin prefijo de paquete (from objetos import ...) porque
asi corre el programa.
"""

import fitz
import pytest

from objetos import (
    ASAS,
    MINIMO_REDIMENSIONAR,
    borrar_objeto,
    dibujos_afectados,
    imagenes_encimadas,
    listar_formas,
    listar_imagenes,
    listar_objetos,
    mover_objeto,
    objeto_en_punto,
    objetos_dentro,
    rect_por_asa,
)


def _png(ancho=20, alto=20):
    """PNG de `ancho` x `alto` CON canal alpha (transparencia real).

    El canal alpha queda en 0 (totalmente transparente), que es el
    caso dificil de las trampas: el PDF guarda la imagen con su
    mascara (SMask) y hay que poder borrarla y recolocarla.
    """
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, ancho, alto), 1)
    pix.clear_with(0)  # todos los bytes en 0: alpha 0 = transparente
    return pix.tobytes("png")


def _cerca(rect, esperado, tolerancia=0.01):
    """`True` si los dos rectangulos coinciden (con poquita tolerancia).

    Los bbox salen de la matriz de transformacion de la imagen, que
    puede traer unos centimos de punto de diferencia.
    """
    return all(
        abs(a - b) < tolerancia for a, b in zip(rect, esperado)
    )


def _buscar_imagen(imagenes, bbox):
    """La imagen cuyo `bbox` coincide con `bbox` (falla si no hay 1)."""
    encontradas = [
        imagen for imagen in imagenes if _cerca(imagen["bbox"], bbox)
    ]
    assert len(encontradas) == 1
    return encontradas[0]


def _pdf_imagen_en_dos_paginas():
    """PDF de 2 paginas con la MISMA imagen (mismo `xref`) en ambas."""
    documento = fitz.open()
    documento.new_page(width=595, height=842)
    documento.new_page(width=595, height=842)
    # Se recargan las paginas: al crear la segunda, PyMuPDF invalida
    # el enlace de la primera.
    pagina1 = documento[0]
    pagina2 = documento[1]
    xref = pagina1.insert_image(
        fitz.Rect(72, 72, 172, 172), stream=_png()
    )
    pagina2.insert_image(fitz.Rect(72, 72, 172, 172), xref=xref)
    return documento, xref


def test_la_imagen_png_de_prueba_tiene_transparencia():
    """El PNG de las pruebas trae canal alpha (el caso de las trampas)."""
    png = _png()
    pix = fitz.Pixmap(png)
    assert pix.alpha == 1
    assert pix.width == 20 and pix.height == 20


def test_borrar_imagen_en_una_pagina_no_la_quita_de_la_otra():
    """La misma imagen en 2 paginas: se borra SOLO de la elegida."""
    documento, xref = _pdf_imagen_en_dos_paginas()
    pagina1 = documento[0]
    imagenes = listar_imagenes(pagina1)
    assert [imagen["xref"] for imagen in imagenes] == [xref]

    borrar_objeto(pagina1, imagenes[0])

    # Trampa 1: se vuelve a pedir la pagina antes de listar.
    pagina1 = documento[0]
    pagina2 = documento[1]
    assert listar_imagenes(pagina1) == []
    # Ademas no queda ni el recuadro fantasma de 1x1.
    assert pagina1.get_image_info(xrefs=True) == []
    # La pagina 2 sigue con la misma imagen.
    assert [
        imagen["xref"] for imagen in listar_imagenes(pagina2)
    ] == [xref]


def test_los_fantasmas_de_un_pixel_no_se_listan():
    """El recuadro de 1x1 que deja delete_image no es un objeto."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    xref = pagina.insert_image(
        fitz.Rect(72, 72, 172, 172), stream=_png()
    )
    # delete_image NO borra la imagen: la reemplaza por un dibujo
    # transparente de 1x1 en el mismo lugar (por eso aqui se usa
    # redaccion, ver borrar_objeto).
    pagina.delete_image(xref)

    pagina = documento[0]
    crudas = pagina.get_image_info(xrefs=True)
    assert len(crudas) == 1
    assert crudas[0]["width"] <= 1 and crudas[0]["height"] <= 1
    # El fantasma si trae xref: por eso no lo tira el filtro del xref,
    # lo tira el del tamano.
    assert crudas[0]["xref"] != 0
    assert listar_imagenes(pagina) == []


def test_mover_imagen_deja_el_rect_nuevo_el_mismo_xref_y_el_texto_igual():
    """Mover imagen: las DOS trampas (cache del get_image_info y xref)."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    pagina.insert_text((72, 300), "Texto de la pagina", fontsize=12)
    xref = pagina.insert_image(
        fitz.Rect(72, 72, 172, 172), stream=_png()
    )

    pagina = documento[0]
    texto_antes = pagina.get_text()
    imagen = listar_imagenes(pagina)[0]
    assert imagen["movible"] is True

    rect_nuevo = fitz.Rect(300, 72, 400, 172)
    mover_objeto(pagina, imagen, rect_nuevo)

    # Trampa 1: se vuelve a pedir la pagina antes de listar.
    pagina = documento[0]
    despues = listar_imagenes(pagina)
    assert len(despues) == 1
    # Trampa 2: el xref copiado ANTES de redactar sigue valiendo.
    assert despues[0]["xref"] == xref
    assert _cerca(despues[0]["bbox"], rect_nuevo)
    assert despues[0]["movible"] is True
    # El texto de la pagina no se toco.
    assert pagina.get_text() == texto_antes


def test_borrar_forma_deja_la_linea_y_el_texto():
    """Al borrar la forma quedan la linea y el texto de la pagina."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    pagina.draw_rect(
        fitz.Rect(72, 72, 400, 150), color=None, fill=(1.0, 0.5, 0.0)
    )
    pagina.insert_text((80, 110), "Texto sobre la forma", fontsize=12)
    pagina.draw_line((72, 300), (500, 300), color=(0, 0, 0), width=1)

    pagina = documento[0]
    formas = listar_formas(pagina)
    assert len(formas) == 1
    borrar_objeto(pagina, formas[0])

    pagina = documento[0]
    assert listar_formas(pagina) == []
    dibujos = pagina.get_drawings()
    assert len(dibujos) == 1  # solo la linea sigue dibujada
    assert dibujos[0]["type"] == "s"
    assert "Texto sobre la forma" in pagina.get_text()


def test_mover_forma_simple_cambia_el_rect_y_conserva_el_color():
    """La forma simple queda en el rect nuevo, con el mismo color."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    pagina.draw_rect(
        fitz.Rect(72, 72, 300, 120), color=None, fill=(1.0, 0.5, 0.0)
    )

    pagina = documento[0]
    formas = listar_formas(pagina)
    assert len(formas) == 1
    forma = formas[0]
    assert forma["movible"] is True

    rect_nuevo = fitz.Rect(300, 200, 500, 260)
    mover_objeto(pagina, forma, rect_nuevo)

    pagina = documento[0]
    despues = listar_formas(pagina)
    assert len(despues) == 1
    assert _cerca(despues[0]["bbox"], rect_nuevo)
    assert despues[0]["color"] == (1.0, 0.5, 0.0)
    # La vieja ya no esta.
    assert not any(
        _cerca(forma["bbox"], otra["bbox"]) for otra in despues
    )


def test_forma_de_varios_items_no_es_movible_y_no_toca_la_pagina():
    """Una forma compuesta no es movible y mover_objeto ni la raspa."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    trazado = pagina.new_shape()
    trazado.draw_rect(fitz.Rect(72, 72, 200, 200))
    trazado.draw_rect(fitz.Rect(210, 72, 340, 200))
    trazado.finish(color=None, fill=(1, 0, 0))
    trazado.commit()

    pagina = documento[0]
    formas = listar_formas(pagina)
    assert len(formas) == 1
    assert formas[0]["movible"] is False
    dibujos_antes = len(pagina.get_drawings())
    bbox_antes = fitz.Rect(formas[0]["bbox"])

    with pytest.raises(ValueError, match="no se puede mover"):
        mover_objeto(pagina, formas[0], fitz.Rect(400, 400, 500, 480))

    # La pagina queda exactamente como estaba.
    assert len(pagina.get_drawings()) == dibujos_antes
    assert formas[0]["bbox"] == bbox_antes


def test_dibujos_afectados_cuenta_un_dibujo_chico_dentro_del_banner():
    """Cuenta los dibujos COMPLETAMENTE dentro de la forma, no la forma."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    pagina.draw_rect(
        fitz.Rect(72, 72, 400, 200), color=None, fill=(0.0, 0.4, 1.0)
    )
    # Un relleno chico completamente DENTRO del banner.
    pagina.draw_rect(
        fitz.Rect(100, 80, 140, 110), color=None, fill=(0.0, 1.0, 0.0)
    )
    # Una linea que queda POR FUERA del banner.
    pagina.draw_line((72, 300), (500, 300), color=(0, 0, 0), width=1)

    pagina = documento[0]
    formas = listar_formas(pagina)
    banner = next(
        forma
        for forma in formas
        if _cerca(forma["bbox"], fitz.Rect(72, 72, 400, 200))
    )
    chico = next(
        forma
        for forma in formas
        if _cerca(forma["bbox"], fitz.Rect(100, 80, 140, 110))
    )
    assert dibujos_afectados(pagina, banner) == 1
    assert dibujos_afectados(pagina, chico) == 0


def test_imagenes_encimadas_cuenta_las_otras_que_se_cruzan():
    """Se cruzan las que comparten area; la propia no se cuenta."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    pagina.insert_image(
        fitz.Rect(72, 72, 172, 172), stream=_png(20, 20)
    )
    # Se cruza con la primera (x de 150 a 172).
    pagina.insert_image(
        fitz.Rect(150, 72, 180, 102), stream=_png(30, 30)
    )
    # Esta esta sola, alla abajo.
    pagina.insert_image(
        fitz.Rect(300, 300, 400, 400), stream=_png(40, 40)
    )

    pagina = documento[0]
    imagenes = listar_imagenes(pagina)
    assert len(imagenes) == 3
    primera = _buscar_imagen(imagenes, fitz.Rect(72, 72, 172, 172))
    segunda = _buscar_imagen(imagenes, fitz.Rect(150, 72, 180, 102))
    solitaria = _buscar_imagen(
        imagenes, fitz.Rect(300, 300, 400, 400)
    )
    assert imagenes_encimadas(pagina, primera) == 1
    assert imagenes_encimadas(pagina, segunda) == 1
    assert imagenes_encimadas(pagina, solitaria) == 0


def test_listar_objetos_pone_las_imagenes_primero():
    """El orden del diseno: imagenes primero, formas despues."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    pagina.insert_image(
        fitz.Rect(72, 72, 172, 172), stream=_png()
    )
    pagina.draw_rect(
        fitz.Rect(72, 300, 400, 380), color=None, fill=(1.0, 0.5, 0.0)
    )

    pagina = documento[0]
    objetos = listar_objetos(pagina)
    assert [objeto["tipo"] for objeto in objetos] == [
        "imagen",
        "forma",
    ]


def test_objeto_en_punto_devuelve_el_ultimo_que_lo_contiene():
    """En un punto cubierto por dos objetos gana el ultimo de la lista."""
    imagen = {
        "tipo": "imagen",
        "bbox": fitz.Rect(0, 0, 100, 100),
        "movible": True,
        "xref": 7,
    }
    forma = {
        "tipo": "forma",
        "bbox": fitz.Rect(50, 50, 150, 150),
        "movible": True,
        "color": (1.0, 0.0, 0.0),
    }
    objetos = [imagen, forma]
    # Los dos cubren ese punto: gana la forma (la ultima).
    assert objeto_en_punto(objetos, fitz.Point(60, 60)) is forma
    # Solo la imagen lo cubre.
    assert objeto_en_punto(objetos, fitz.Point(20, 20)) is imagen
    # Ninguno: no hay nada ahi.
    assert objeto_en_punto(objetos, fitz.Point(400, 400)) is None


def test_objetos_dentro_solo_los_completamente_adentro():
    """El que sobresalga aunque sea un poco no entra en el recuadro."""
    imagen = {
        "tipo": "imagen",
        "bbox": fitz.Rect(0, 0, 100, 100),
        "movible": True,
        "xref": 7,
    }
    forma = {
        "tipo": "forma",
        "bbox": fitz.Rect(50, 50, 150, 150),
        "movible": True,
        "color": (1.0, 0.0, 0.0),
    }
    recuadro = fitz.Rect(40, 40, 160, 160)
    assert objetos_dentro([imagen, forma], recuadro) == [forma]


def test_rect_por_asa_en_esquina_conserva_la_proporcion():
    """La esquina conserva la proporcion y la opuesta queda fija."""
    original = fitz.Rect(100, 100, 300, 150)  # 200 x 50
    proporcion = original.width / original.height

    # Esquina sur-derecha: crece y la fija es la superior izquierda.
    sur_derecha = rect_por_asa(original, "sd", 100, 50)
    assert sur_derecha.x0 == original.x0
    assert sur_derecha.y0 == original.y0
    assert sur_derecha.width > original.width
    assert sur_derecha.height > original.height
    assert abs(
        sur_derecha.width / sur_derecha.height - proporcion
    ) < 1e-6

    # Esquina norte-izquierda: crece y la fija es la inferior derecha.
    norte_izquierda = rect_por_asa(original, "ni", -100, -50)
    assert norte_izquierda.x1 == original.x1
    assert norte_izquierda.y1 == original.y1
    assert norte_izquierda.width > original.width
    assert abs(
        norte_izquierda.width / norte_izquierda.height - proporcion
    ) < 1e-6


def test_rect_por_asa_en_lado_cambia_solo_una_medida():
    """Un lado cambia SOLO el ancho o SOLO el alto, sin tocar lo otro."""
    original = fitz.Rect(100, 100, 300, 150)  # 200 x 50

    derecha = rect_por_asa(original, "d", 50, 999)
    assert derecha.width == original.width + 50
    assert derecha.height == original.height  # una sola medida
    assert derecha.x0 == original.x0
    assert derecha.y0 == original.y0
    assert derecha.y1 == original.y1

    norte = rect_por_asa(original, "n", 999, -20)
    assert norte.height == original.height + 20
    assert norte.width == original.width
    assert norte.x0 == original.x0
    assert norte.x1 == original.x1
    assert norte.y1 == original.y1  # el sur queda fijo


def test_rect_por_asa_centro_mueve_sin_cambiar_el_tamano():
    """"centro" solo traslada el rectangulo."""
    original = fitz.Rect(100, 100, 300, 150)
    movido = rect_por_asa(original, "centro", 40, -25)
    assert movido.width == original.width
    assert movido.height == original.height
    assert movido.x0 == original.x0 + 40
    assert movido.y0 == original.y0 - 25
    assert movido.x1 == original.x1 + 40
    assert movido.y1 == original.y1 - 25


def test_rect_por_asa_no_baja_del_tamano_minimo():
    """Si se jala de mas, el rectangulo se detiene y nunca se invierte."""
    original = fitz.Rect(100, 100, 300, 150)  # 200 x 50

    # Lado: jalar la derecha muchisimo hacia la izquierda.
    lado = rect_por_asa(original, "d", -1000, 0)
    assert lado.width >= MINIMO_REDIMENSIONAR
    assert lado.height >= MINIMO_REDIMENSIONAR
    assert lado.x0 == original.x0  # el lado izquierdo sigue fijo
    assert lado.x1 > lado.x0 and lado.y1 > lado.y0

    # Esquina: jalar la sur-derecha hacia arriba y a la izquierda.
    esquina = rect_por_asa(original, "sd", -1000, -1000)
    assert esquina.width >= MINIMO_REDIMENSIONAR
    assert esquina.height >= MINIMO_REDIMENSIONAR
    assert esquina.x0 == original.x0  # la esquina fija no se mueve
    assert esquina.y0 == original.y0
    assert esquina.x1 > esquina.x0 and esquina.y1 > esquina.y0


def test_rect_por_asa_con_asa_desconocida_lanza_error():
    """Un nombre de asa que no existe no hace nada (lanza ValueError)."""
    original = fitz.Rect(100, 100, 300, 150)
    with pytest.raises(ValueError, match="Asa no valida"):
        rect_por_asa(original, "centro-arriba", 10, 10)
    # Todas las asas del diseno estan en la tupla ASAS.
    assert ASAS == ("ni", "n", "nd", "d", "sd", "s", "si", "i", "centro")
