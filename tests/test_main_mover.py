"""Pruebas de mover y redimensionar con el raton en app/main.py (Tarea 4).

La plataforma offscreen de Qt la fija tests/conftest.py antes de
importar los modulos de la aplicacion. El PDF de prueba se crea en
memoria con fitz: una imagen, una forma y un parrafo.

Las pruebas llaman directamente a los metodos de arrastre de
EditorPDF (iniciar/actualizar/terminar/cancelar), sin simular
QMouseEvent pixel a pixel: se concentran en la logica, igual que las
de la Tarea 3. El zoom de pruebas es 1.0, asi que pixeles del visor
== puntos del PDF.
"""

import fitz
from PySide6.QtCore import QRect, QPoint
from PySide6.QtWidgets import QApplication, QMessageBox

import objetos
from main import EditorPDF

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])

HERRAMIENTA_CONTENIDO = "Editar contenido (texto e imagenes)"


def _documento_con_imagen_y_forma():
    """PDF en memoria con una imagen y una forma en posiciones fijas."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)

    buffer = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 16, 16))
    buffer.set_rect(buffer.irect, (255, 0, 0))
    pagina.insert_image(fitz.Rect(72, 72, 172, 172), pixmap=buffer)

    pagina.draw_rect(
        fitz.Rect(72, 300, 200, 400), color=None, fill=(0.0, 0.5, 1.0)
    )
    pagina.insert_text((80, 500), "Parrafo de prueba", fontsize=12, fontname="helv")
    return documento


def _ventana_con_documento(documento):
    """Ventana con el documento cargado y visible (para pruebas)."""
    ventana = EditorPDF()
    ventana.show()
    QApplication.setActiveWindow(ventana)
    ventana.cargar_documento(documento, None)
    ventana.combo_herramienta.setCurrentText(HERRAMIENTA_CONTENIDO)
    # Coordenadas de pruebas en PUNTOS del PDF, no en pixeles del visor
    ventana.zoom = 1.0
    return ventana


def _pagina_de(ventana):
    assert ventana.documento is not None
    return ventana.documento[ventana.pagina_actual]


def _punto_de(x, y):
    """Rect de un solo pixel en pixeles del visor (equivale a un clic)."""
    return QRect(x, y, 1, 1)


def _objetos_de(ventana):
    assert ventana.seleccion is not None
    return ventana.seleccion["objetos"]


def _cerrar(ventana):
    if ventana.documento is not None:
        ventana.documento.close()
    ventana.close()


def _bbox_de_tipo(ventana, tipo):
    """Primer bbox de un objeto de ese tipo que este en la pagina."""
    for objeto in objetos.listar_objetos(_pagina_de(ventana)):
        if objeto["tipo"] == tipo:
            return fitz.Rect(objeto["bbox"])
    raise AssertionError(f"no hay objeto de tipo {tipo} en la pagina")


def test_arrastrar_desde_dentro_de_la_imagen_la_mueve():
    """Arrastrar desde dentro de la imagen seleccionada la desplaza."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        assert len(_objetos_de(ventana)) == 1

        assert ventana.iniciar_arrastre(0, QPoint(120, 120)) is True
        ventana.actualizar_arrastre(0, QPoint(160, 160))
        ventana.terminar_arrastre(0, QPoint(160, 160))

        # Se movio 40 px a la derecha y 40 px abajo (zoom = 1.0)
        assert _bbox_de_tipo(ventana, "imagen") == fitz.Rect(112, 112, 212, 212)
        assert ventana.historial.descripcion_deshacer() == "Mover imagen"
        # El texto de la pagina no se toco
        assert "Parrafo de prueba" in _pagina_de(ventana).get_text()

        ventana.deshacer_cambio()
        assert _bbox_de_tipo(ventana, "imagen") == fitz.Rect(72, 72, 172, 172)
    finally:
        _cerrar(ventana)


def test_arrastrar_forma_simple_la_mueve():
    """Arrastrar desde dentro de una forma simple tambien la desplaza."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 350))
        assert _objetos_de(ventana)[0]["tipo"] == "forma"

        assert ventana.iniciar_arrastre(0, QPoint(120, 350)) is True
        ventana.terminar_arrastre(0, QPoint(150, 380))

        assert _bbox_de_tipo(ventana, "forma") == fitz.Rect(102, 330, 230, 430)
        assert ventana.historial.descripcion_deshacer() == "Mover forma"

        ventana.deshacer_cambio()
        assert _bbox_de_tipo(ventana, "forma") == fitz.Rect(72, 300, 200, 400)
    finally:
        _cerrar(ventana)


def test_mover_dos_objetos_es_un_solo_paso_de_deshacer():
    """Arrastrar con dos objetos seleccionados los mueve juntos y
    Deshacer los regresa a los dos en UNA sola operacion."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        ventana.al_seleccionar_con_ctrl(0, _punto_de(120, 350))
        assert len(_objetos_de(ventana)) == 2

        assert ventana.iniciar_arrastre(0, QPoint(120, 120)) is True
        ventana.terminar_arrastre(0, QPoint(140, 160))

        # Ambos se movieron 20 px a la derecha y 40 px abajo
        assert _bbox_de_tipo(ventana, "imagen") == fitz.Rect(92, 112, 192, 212)
        assert _bbox_de_tipo(ventana, "forma") == fitz.Rect(92, 340, 220, 440)
        assert ventana.historial.descripcion_deshacer() == "Mover 2 objetos"

        # UN solo Deshacer regresa los dos
        ventana.deshacer_cambio()
        assert _bbox_de_tipo(ventana, "imagen") == fitz.Rect(72, 72, 172, 172)
        assert _bbox_de_tipo(ventana, "forma") == fitz.Rect(72, 300, 200, 400)
    finally:
        _cerrar(ventana)


def test_jalar_el_asa_sd_redimensiona_la_imagen():
    """Jalar la asa de la esquina inferior derecha cambia el tamano."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))

        # La asa "sd" esta centrada en la esquina (172, 172)
        assert ventana.iniciar_arrastre(0, QPoint(172, 172)) is True
        assert ventana.arrastre is not None
        assert ventana.arrastre["modo"] == "redimensionar"
        assert ventana.arrastre["asa"] == "sd"
        ventana.terminar_arrastre(0, QPoint(222, 222))

        # Esquina opuesta fija en (72, 72) y escala 1.5 (jalon 50,50
        # sobre la diagonal de 100x100): 100 * 1.5 = 150
        assert _bbox_de_tipo(ventana, "imagen") == fitz.Rect(72, 72, 222, 222)
        assert ventana.historial.descripcion_deshacer() == "Cambiar tamano de imagen"

        ventana.deshacer_cambio()
        assert _bbox_de_tipo(ventana, "imagen") == fitz.Rect(72, 72, 172, 172)
    finally:
        _cerrar(ventana)


def test_forma_no_simple_no_cambia_el_documento():
    """Arrastrar una forma que no es movible no toca el PDF y avisa."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    trazado = pagina.new_shape()
    trazado.draw_rect(fitz.Rect(72, 72, 200, 200))
    trazado.draw_rect(fitz.Rect(210, 72, 340, 200))
    trazado.finish(color=None, fill=(1, 0, 0))
    trazado.commit()

    ventana = _ventana_con_documento(documento)
    try:
        dibujos_antes = len(_pagina_de(ventana).get_drawings())
        ventana.al_seleccionar_rectangulo(0, _punto_de(100, 100))
        assert len(_objetos_de(ventana)) == 1
        assert _objetos_de(ventana)[0]["movible"] is False

        assert ventana.iniciar_arrastre(0, QPoint(100, 100)) is True
        ventana.actualizar_arrastre(0, QPoint(150, 150))
        ventana.terminar_arrastre(0, QPoint(150, 150))

        # Ni el documento ni el Deshacer cambiaron; el aviso quedo en
        # la barra de estado.
        assert len(_pagina_de(ventana).get_drawings()) == dibujos_antes
        assert ventana.historial.puede_deshacer() is False
        assert "no se pueden mover" in ventana.statusBar().currentMessage()
    finally:
        _cerrar(ventana)


def test_zona_de_arrastre_distingue_asa_mover_y_fuera():
    """zona_de_arrastre devuelve el asa, la zona de mover o None."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        # Sin seleccion: nada de arrastre
        assert ventana.zona_de_arrastre(0, QPoint(120, 120)) is None

        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        # Asa de la esquina inferior derecha (centrada en 172,172)
        assert ventana.zona_de_arrastre(0, QPoint(172, 172)) == ("asa", "sd")
        # Asa del lado derecho (centrada en 172,122)
        assert ventana.zona_de_arrastre(0, QPoint(172, 122)) == ("asa", "d")
        # Centro del rectangulo: flecha de mover
        assert ventana.zona_de_arrastre(0, QPoint(122, 122)) == ("mover", None)
        # Lejos de todo: nada
        assert ventana.zona_de_arrastre(0, QPoint(500, 700)) is None
        # Otra pagina: nada
        assert ventana.zona_de_arrastre(1, QPoint(122, 122)) is None

        # Con otra herramienta no se arrastra nada
        ventana.combo_herramienta.setCurrentText("Resaltar")
        assert ventana.zona_de_arrastre(0, QPoint(122, 122)) is None
    finally:
        _cerrar(ventana)


def test_iniciar_arrastre_sin_seleccion_devuelve_falso():
    """Sin seleccion (o con el editor en linea abierto) no arranca."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        assert ventana.iniciar_arrastre(0, QPoint(120, 120)) is False
        assert ventana.arrastre is None

        # Con seleccion pero en un lugar que no es la seleccion
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        assert ventana.iniciar_arrastre(0, QPoint(500, 700)) is False
        assert ventana.arrastre is None
    finally:
        _cerrar(ventana)


def test_cancelar_arrastre_no_toca_el_documento():
    """Cancelar (arrastre menor a 3 px) deja el PDF y el Deshacer como estaban."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))

        assert ventana.iniciar_arrastre(0, QPoint(120, 120)) is True
        ventana.actualizar_arrastre(0, QPoint(121, 121))
        assert ventana.arrastre is not None
        ventana.cancelar_arrastre()

        assert ventana.arrastre is None
        assert ventana.historial.puede_deshacer() is False
        assert _bbox_de_tipo(ventana, "imagen") == fitz.Rect(72, 72, 172, 172)
        # La seleccion sigue intacta (el clic de siempre la repondria)
        assert ventana.seleccion is not None
    finally:
        _cerrar(ventana)


def test_arrastre_con_editor_en_linea_abierto_no_arranca():
    """Con el editor de texto en linea abierto el arrastre no empieza."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        parrafo_prueba = {
            "bbox": fitz.Rect(80, 490, 200, 510),
            "texto": "Parrafo de prueba",
            "bloques": [],
            "lineas": [],
            "color": 0x000000,
            "font": "helv",
            "size": 12,
        }
        ventana.editar_parrafo_encontrado(0, _pagina_de(ventana), parrafo_prueba)
        assert ventana.editor_texto_inline is not None

        assert ventana.iniciar_arrastre(0, QPoint(120, 120)) is False
        assert ventana.arrastre is None
    finally:
        if ventana.editor_texto_inline is not None:
            ventana.cancelar_edicion_texto()
        _cerrar(ventana)


def test_ctrl_arrastrar_toma_las_figuras_chicas():
    """Ctrl + arrastrar toma formas de CUALquier tamano (Tarea 4b).

    La figura chica no tiene recuadro naranja, pero si se selecciona con
    el recuadro del Ctrl + arrastrar y se puede borrar con Supr. El clic
    suelto sigue sin tomarla (pide 15 pt o mas).
    """
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    # Figura chica de 8 x 8 pt, sola en la pagina.
    pagina.draw_rect(
        fitz.Rect(400, 400, 408, 408), color=None, fill=(1.0, 0.5, 0.0)
    )

    ventana = _ventana_con_documento(documento)
    try:
        # El clic suelto NO la toma (sigue pidiendo 15 pt o mas).
        ventana.al_seleccionar_rectangulo(0, _punto_de(404, 404))
        assert ventana.seleccion is None

        # Ctrl + arrastrar si la toma (recuadro que la contiene entera).
        ventana.al_seleccionar_con_ctrl(0, QRect(395, 395, 25, 25))
        assert ventana.seleccion is not None
        assert len(_objetos_de(ventana)) == 1
        assert _objetos_de(ventana)[0]["tipo"] == "forma"
        assert _objetos_de(ventana)[0]["movible"] is True
        assert _objetos_de(ventana)[0]["bbox"] == fitz.Rect(400, 400, 408, 408)

        # Y se borra con Supr como las demas.
        ventana.borrar_seleccion()
        assert ventana.seleccion is None
        assert (
            objetos.listar_formas(_pagina_de(ventana), tamano_minimo=0) == []
        )
    finally:
        _cerrar(ventana)


def test_el_aviso_de_imagenes_encimadas_dice_perdera(monkeypatch):
    """Errata de la Tarea 4b: el aviso dice 'perdera', no 'perdara'."""
    avisos = []
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: avisos.append(args)
        or QMessageBox.StandardButton.Yes,
    )
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    buffer = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 16, 16))
    buffer.set_rect(buffer.irect, (255, 0, 0))
    pagina.insert_image(fitz.Rect(72, 72, 172, 172), pixmap=buffer)
    # Se encima con la primera (de x = 150 a 172).
    pagina.insert_image(fitz.Rect(150, 72, 180, 102), pixmap=buffer)

    ventana = _ventana_con_documento(documento)
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(100, 80))
        assert ventana.seleccion is not None

        ventana.borrar_seleccion()

        assert avisos, "no aparecio el aviso de imagen encimada"
        texto_aviso = str(avisos[0][2])  # tercer argumento: el texto
        assert "perdera" in texto_aviso
        assert "perdara" not in texto_aviso
    finally:
        _cerrar(ventana)
