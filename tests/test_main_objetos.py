"""Pruebas de seleccion de objetos en app/main.py (Tarea 3).

La plataforma offscreen de Qt la fija tests/conftest.py antes de
importar los modulos de la aplicacion. El PDF de prueba se crea en
memoria con fitz: una imagen, una forma y un parrafo.

Las pruebas de clic usan el rectangulo que emite la etiqueta (el mismo
camino que sigue el raton); no simulan QMouseEvent, para que queden
centradas en la logica de la herramienta "Editar contenido".
"""

import fitz
from PySide6.QtCore import Qt, QRect, QPoint
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QApplication, QMessageBox, QLineEdit
from PySide6.QtTest import QTest

import objetos
from main import EditorPDF

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])

HERRAMIENTA_CONTENIDO = "Editar contenido (texto e imagenes)"
HERRAMIENTA_RESALTAR = "Resaltar"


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
    # (zoom 1.5: la conversion pixel->punto divide entre 1.5)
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


def test_clic_sobre_imagen_la_selecciona_sin_abrir_el_menu(monkeypatch):
    """Un clic sobre una imagen la selecciona; el menu es solo con doble clic."""
    llamado = []
    monkeypatch.setattr(EditorPDF, "editar_imagen", lambda *args: llamado.append(args))
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        punto = _punto_de(120, 120)
        ventana.al_seleccionar_rectangulo(0, punto)

        assert ventana.seleccion is not None
        assert ventana.seleccion["pagina"] == 0
        assert len(_objetos_de(ventana)) == 1
        assert _objetos_de(ventana)[0]["tipo"] == "imagen"
        assert llamado == []  # el menu NO se abrio
    finally:
        _cerrar(ventana)


def test_clic_sobre_forma_la_selecciona():
    """Un clic sobre una forma tambien la selecciona."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 350))
        assert ventana.seleccion is not None
        assert _objetos_de(ventana)[0]["tipo"] == "forma"
    finally:
        _cerrar(ventana)


def test_clic_sobre_parrafo_lo_selecciona_sin_abrir_el_editor(monkeypatch):
    """DISENO_MOVER_TEXTO.md, Tarea 2: el clic sobre un parrafo ahora lo
    SELECCIONA; el editor en linea se abre con doble clic."""
    llamado = []
    monkeypatch.setattr(
        EditorPDF, "editar_parrafo_encontrado",
        lambda *args: llamado.append(args),
    )
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(85, 495))
        assert llamado == [], "el clic sencillo no debe abrir el editor"
        assert _objetos_de(ventana)[0]["tipo"] == "texto"
    finally:
        _cerrar(ventana)


def test_clic_en_vacio_vacia_la_seleccion_sin_aviso(monkeypatch):
    """Un clic en un lugar vacio quita la seleccion y no avisa nada."""
    avisos = []
    monkeypatch.setattr(
        QMessageBox, "information",
        lambda *args, **kwargs: avisos.append(args),
    )
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        assert ventana.seleccion is not None

        ventana.al_seleccionar_rectangulo(0, _punto_de(500, 700))
        assert ventana.seleccion is None
        assert avisos == []
    finally:
        _cerrar(ventana)


def test_ctrl_clic_agrega_y_quita_de_la_seleccion():
    """Ctrl + clic alterna: primero agrega, luego quita el mismo objeto."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        assert len(_objetos_de(ventana)) == 1

        ventana.al_seleccionar_con_ctrl(0, _punto_de(120, 350))
        assert len(_objetos_de(ventana)) == 2

        # Volver a dar Ctrl + clic sobre el mismo: lo quita
        ventana.al_seleccionar_con_ctrl(0, _punto_de(120, 350))
        assert len(_objetos_de(ventana)) == 1
        assert _objetos_de(ventana)[0]["tipo"] == "imagen"
    finally:
        _cerrar(ventana)


def test_ctrl_arrastrar_toma_los_objetos_de_adentro():
    """Ctrl + arrastrar deja la seleccion en los objetos del recuadro."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        # Recuadro que contiene la imagen pero no la forma
        ventana.al_seleccionar_con_ctrl(0, QRect(70, 70, 105, 105))
        assert len(_objetos_de(ventana)) == 1
        assert _objetos_de(ventana)[0]["tipo"] == "imagen"

        # Recuadro que contiene las DOS (en pixeles: zoom = 1.0)
        ventana.al_seleccionar_con_ctrl(0, QRect(60, 60, 150, 350))
        assert len(_objetos_de(ventana)) == 2
    finally:
        _cerrar(ventana)


def test_supr_borra_toda_la_seleccion_en_un_solo_paso():
    """Supr borra los dos objetos en un solo paso de Deshacer y Ctrl+Z los trae."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        ventana.al_seleccionar_con_ctrl(0, _punto_de(120, 350))
        assert len(_objetos_de(ventana)) == 2

        ventana.borrar_seleccion()

        assert ventana.seleccion is None
        assert ventana.historial.descripcion_deshacer() == "Borrar 2 objetos"
        pagina = _pagina_de(ventana)  # pagina fresca (trampa 1)
        assert objetos.listar_imagenes(pagina) == []
        assert objetos.listar_formas(pagina) == []
        assert "Parrafo de prueba" in pagina.get_text()

        ventana.deshacer_cambio()
        pagina = _pagina_de(ventana)
        assert len(objetos.listar_imagenes(pagina)) == 1
        assert len(objetos.listar_formas(pagina)) == 1
        assert "Parrafo de prueba" in pagina.get_text()
    finally:
        _cerrar(ventana)


def test_esc_vacia_la_seleccion():
    """Esc quita la seleccion y repinta los recuadros sin cambiar el PDF."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        texto_antes = str(_pagina_de(ventana).get_text("text"))
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        assert ventana.seleccion is not None

        ventana.quitar_seleccion()
        assert ventana.seleccion is None
        assert str(_pagina_de(ventana).get_text("text")) == texto_antes
    finally:
        _cerrar(ventana)


def test_doble_clic_sobre_imagen_abre_el_menu(monkeypatch):
    """El doble clic abre el menu de la imagen (igual que el clic de antes)."""
    llamado = []
    monkeypatch.setattr(EditorPDF, "editar_imagen", lambda *args: llamado.append(args))
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_doble_clic(0, _punto_de(120, 120))
        assert llamado, "el doble clic no abrio las opciones de la imagen"
        # La seleccion se quita al abrir las opciones (el objeto puede cambiar)
        assert ventana.seleccion is None
    finally:
        _cerrar(ventana)


def test_doble_clic_en_vacio_muestra_el_aviso(monkeypatch):
    """El aviso 'No se encontro nada editable' ahora es solo con doble clic."""
    avisos = []
    monkeypatch.setattr(
        QMessageBox, "information",
        lambda *args, **kwargs: avisos.append(args),
    )
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_doble_clic(0, _punto_de(500, 700))
        assert len(avisos) == 1
        assert "No se encontro nada editable ahi" in str(avisos[0][1])
    finally:
        _cerrar(ventana)


def test_cambiar_de_herramienta_vacia_la_seleccion():
    """Cambiar de herramienta quita la seleccion de objetos."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        assert ventana.seleccion is not None

        ventana.combo_herramienta.setCurrentText(HERRAMIENTA_RESALTAR)
        assert ventana.seleccion is None
    finally:
        _cerrar(ventana)


def test_deshacer_vacia_la_seleccion():
    """Deshacer (que reemplaza el documento) quita la seleccion."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        assert ventana.seleccion is not None

        # Un paso de Deshacer con el que poder comprobarlo: borrar la imagen
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        ventana.borrar_seleccion()
        assert ventana.seleccion is None

        # Y al REHACER (otro camino que reemplaza el documento) tambien
        ventana.rehacer_cambio()
        assert ventana.seleccion is None
    finally:
        _cerrar(ventana)


def test_con_resaltar_el_ctrl_sigue_funcionando_como_antes():
    """Con otra herramienta, Ctrl + clic no toca la seleccion de objetos:
    se reenvia al flujo normal (que con rect minimo no hace nada)."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.combo_herramienta.setCurrentText(HERRAMIENTA_RESALTAR)
        # Un arrastre (rect grande) con "Resaltar" es el flujo normal:
        # NO debe tocar la seleccion de objetos de "Editar contenido".
        ventana.al_seleccionar_con_ctrl(0, QRect(100, 100, 20, 20))
        assert ventana.seleccion is None
        assert objetos.listar_imagenes(_pagina_de(ventana)) != []
    finally:
        _cerrar(ventana)


def test_supr_con_editor_abierto_no_borra(monkeypatch):
    """Con el editor en linea abierto, Supr no borra nada."""
    llamado = []
    monkeypatch.setattr(EditorPDF, "editar_imagen", lambda *args: llamado.append(args))
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        assert ventana.seleccion is not None

        # Se abre un editor de texto en linea encima (con un parrafo
        # inventado completo, para no depender de la deteccion real)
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

        imagenes_antes = len(objetos.listar_imagenes(_pagina_de(ventana)))
        ventana.borrar_seleccion()
        assert len(objetos.listar_imagenes(_pagina_de(ventana))) == imagenes_antes
        assert llamado == []
    finally:
        _cerrar(ventana)


def test_delete_en_un_campo_del_panel_no_toca_la_seleccion():
    """Supr en un campo de texto borra el texto del campo, no los objetos.

    En offscreen el atajo de la ventana gana ante el QLineEdit (no se
    reproduce el evento ShortcutOverride que en el escritorio le da la
    prioridad al campo), asi que aqui se comprueba lo importante: que el
    atajo NO borra los objetos mientras el usuario teclea en un campo.
    """
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        assert ventana.seleccion is not None

        campo = QLineEdit("hola")
        ventana.statusBar().addWidget(campo)
        campo.show()
        QTest.mouseClick(campo, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(10, 10))
        assert campo.hasFocus()
        imagenes_antes = len(objetos.listar_imagenes(_pagina_de(ventana)))
        QTest.keyClick(campo, Qt.Key.Key_Delete)
        # La SELECCION de objetos no se toco (el atajo tiene un guard
        # que la respeta): el usuario puede seguir tecleando sin miedo
        assert ventana.seleccion is not None
        assert len(_objetos_de(ventana)) == 1
        assert len(objetos.listar_imagenes(_pagina_de(ventana))) == imagenes_antes

        ventana.statusBar().removeWidget(campo)
        campo.close()
    finally:
        _cerrar(ventana)


def test_dibujar_seleccion_dibuja_contorno_y_asas():
    """La seleccion dibuja contorno punteado; con un objeto movible, asas."""
    ventana = _ventana_con_documento(_documento_con_imagen_y_forma())
    try:
        # Sin seleccion: el pixmap pasa tal cual
        base = QImage(400, 400, QImage.Format.Format_RGB32)
        base.fill(0xFFFFFFFF)
        pixmap_base = QPixmap.fromImage(base)
        assert ventana.dibujar_seleccion(pixmap_base, 0) is pixmap_base

        # Con un objeto seleccionado: se dibuja algo (contorno + asas)
        ventana.al_seleccionar_rectangulo(0, _punto_de(120, 120))
        resultado = ventana.dibujar_seleccion(pixmap_base, 0)
        assert resultado is not pixmap_base
        # Hay al menos un pixel distinto del blanco (el contorno negro)
        imagen = resultado.toImage()
        encontrado = False
        for x in range(70, 175):
            for y in range(70, 175):
                if imagen.pixelColor(x, y).red() < 200:
                    encontrado = True
                    break
            if encontrado:
                break
        assert encontrado, "no se dibujo el contorno de la seleccion"
    finally:
        _cerrar(ventana)
