"""Pruebas de los parrafos como objetos en app/main.py (DISENO_MOVER_TEXTO.md).

Tarea 2: clic selecciona un parrafo, doble clic abre el editor en
linea, Ctrl + arrastrar toma banner y titulo juntos, y Supr borra un
parrafo en un solo paso de Deshacer.

Tarea 3: arrastrar mueve un parrafo; banner y titulo se mueven juntos
(el titulo sigue encima); jalar el lado derecho hacia adentro deja mas
renglones; si el texto no cabe no queda paso de Deshacer. Igual que en
test_main_mover.py, se llaman directo los metodos de arrastre.

La plataforma offscreen de Qt la fija tests/conftest.py. El PDF se crea
en memoria con una fuente INCRUSTADA (receta del diseno), nunca la
ficha de Tecnoled. El zoom de pruebas es 1.0: pixeles del visor ==
puntos del PDF.
"""

import fitz
from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QApplication

import objetos
from main import EditorPDF

# QApplication unica para todas las pruebas (crear varias da error)
_aplicacion = QApplication.instance() or QApplication([])

HERRAMIENTA_CONTENIDO = "Editar contenido (texto e imagenes)"
BANNER = fitz.Rect(60, 80, 420, 130)
TITULO = "CTNW-500W"
PARRAFO = "Parrafo suelto de prueba"
# Dos renglones largos del mismo ancho: obtener_todos_los_parrafos los
# junta en UN parrafo (llegan al mismo margen derecho y miden >120 pt).
LARGO_1 = "Este es un parrafo largo que ocupa dos renglones"
LARGO_2 = "completos para probar que se reacomoda al angostar"


def _documento():
    """Un banner azul con un titulo blanco encima y un parrafo suelto abajo."""
    documento = fitz.open()
    pagina = documento.new_page(width=595, height=842)
    pagina.draw_rect(BANNER, color=None, fill=(0.0, 0.3, 0.8))
    pagina.insert_font(fontname="MiFuente", fontbuffer=fitz.Font("helv").buffer)
    pagina.insert_text((80, 112), TITULO, fontname="MiFuente", fontsize=18, color=(1, 1, 1))
    pagina.insert_text((80, 300), PARRAFO, fontname="MiFuente", fontsize=12)
    pagina.insert_text((80, 500), LARGO_1, fontname="MiFuente", fontsize=12)
    pagina.insert_text((80, 515), LARGO_2, fontname="MiFuente", fontsize=12)
    return fitz.open("pdf", documento.tobytes())


def _ventana():
    ventana = EditorPDF()
    ventana.show()
    ventana.cargar_documento(_documento(), None)
    ventana.combo_herramienta.setCurrentText(HERRAMIENTA_CONTENIDO)
    ventana.zoom = 1.0
    return ventana


def _cerrar(ventana):
    if ventana.documento is not None:
        ventana.documento.close()
    ventana.close()


def _clic(x, y):
    return QRect(x, y, 1, 1)


def _texto(ventana):
    assert ventana.documento is not None
    return str(ventana.documento[0].get_text()).replace("\xa0", " ")


def test_clic_sobre_titulo_encima_del_banner_selecciona_el_texto(monkeypatch):
    llamado = []
    monkeypatch.setattr(
        EditorPDF, "editar_parrafo_encontrado", lambda *args: llamado.append(args)
    )
    ventana = _ventana()
    try:
        ventana.al_seleccionar_rectangulo(0, _clic(100, 105))
        assert ventana.seleccion is not None
        seleccion = ventana.seleccion["objetos"]
        assert len(seleccion) == 1
        assert seleccion[0]["tipo"] == "texto"
        assert seleccion[0]["movible"] is True
        assert llamado == []
        assert ventana.editor_texto_inline is None
    finally:
        _cerrar(ventana)


def test_doble_clic_sobre_parrafo_abre_el_editor():
    ventana = _ventana()
    try:
        # Primer clic del doble clic: selecciona; el doble clic edita.
        ventana.al_seleccionar_rectangulo(0, _clic(100, 296))
        ventana.al_doble_clic(0, _clic(100, 296))
        assert ventana.editor_texto_inline is not None
        assert PARRAFO in ventana.editor_texto_inline.toPlainText()
        assert ventana.seleccion is None
        ventana.cancelar_edicion_texto()
    finally:
        _cerrar(ventana)


def test_ctrl_arrastrar_sobre_banner_toma_banner_y_titulo():
    ventana = _ventana()
    try:
        ventana.al_seleccionar_con_ctrl(0, QRect(50, 70, 380, 70))
        assert ventana.seleccion is not None
        tipos = sorted(objeto["tipo"] for objeto in ventana.seleccion["objetos"])
        assert tipos == ["forma", "texto"]
    finally:
        _cerrar(ventana)


def test_ctrl_clic_agrega_un_parrafo_a_la_seleccion():
    ventana = _ventana()
    try:
        ventana.al_seleccionar_rectangulo(0, _clic(100, 105))
        ventana.al_seleccionar_con_ctrl(0, _clic(100, 296))
        assert ventana.seleccion is not None
        assert len(ventana.seleccion["objetos"]) == 2
    finally:
        _cerrar(ventana)


def test_supr_borra_un_parrafo_en_un_paso_de_deshacer():
    ventana = _ventana()
    try:
        ventana.al_seleccionar_rectangulo(0, _clic(100, 296))
        ventana.borrar_seleccion()

        assert PARRAFO not in _texto(ventana)
        assert TITULO in _texto(ventana)
        assert ventana.historial.descripcion_deshacer() == "Borrar texto"
        assert ventana.documento is not None
        assert len(objetos.listar_formas(ventana.documento[0])) == 1

        ventana.deshacer_cambio()
        assert PARRAFO in _texto(ventana)
    finally:
        _cerrar(ventana)


# -------------------------------------------------------------------------
# Tarea 3: mover y redimensionar texto con el raton
# -------------------------------------------------------------------------

def _lineas(ventana):
    """[(texto, bbox)] de cada renglon con texto de la pagina."""
    assert ventana.documento is not None
    resultado = []
    info = ventana.documento[0].get_text("dict")
    assert isinstance(info, dict)
    for bloque in info["blocks"]:
        for linea in bloque.get("lines", []):
            texto = "".join(span["text"] for span in linea["spans"])
            texto = texto.replace("\xa0", " ").strip()
            if texto:
                resultado.append((texto, fitz.Rect(linea["bbox"])))
    return resultado


def _renglon(ventana, texto):
    for actual, bbox in _lineas(ventana):
        if actual == texto:
            return bbox
    raise AssertionError(f"no se encontro el renglon {texto!r}")


def test_arrastrar_mueve_un_parrafo():
    ventana = _ventana()
    try:
        antes = _renglon(ventana, PARRAFO)
        ventana.al_seleccionar_rectangulo(0, _clic(100, 296))
        assert ventana.iniciar_arrastre(0, QPoint(100, 296)) is True
        ventana.terminar_arrastre(0, QPoint(140, 396))

        despues = _renglon(ventana, PARRAFO)
        assert abs(despues.x0 - (antes.x0 + 40)) <= 1
        assert abs(despues.y0 - (antes.y0 + 100)) <= 1
        assert ventana.historial.descripcion_deshacer() == "Mover texto"
        # El contorno de la seleccion quedo en el lugar real del texto
        assert ventana.seleccion is not None
        bbox = ventana.seleccion["objetos"][0]["bbox"]
        assert abs(bbox.x0 - despues.x0) <= 1 and abs(bbox.y0 - despues.y0) <= 1

        ventana.deshacer_cambio()
        assert _renglon(ventana, PARRAFO) == antes
    finally:
        _cerrar(ventana)


def test_banner_y_titulo_se_mueven_juntos_y_el_titulo_sigue_encima():
    ventana = _ventana()
    try:
        titulo_antes = _renglon(ventana, TITULO)
        ventana.al_seleccionar_con_ctrl(0, QRect(50, 70, 380, 70))
        assert ventana.seleccion is not None
        assert len(ventana.seleccion["objetos"]) == 2

        assert ventana.iniciar_arrastre(0, QPoint(300, 100)) is True
        ventana.terminar_arrastre(0, QPoint(300, 300))

        assert ventana.documento is not None
        pagina = ventana.documento[0]
        formas = objetos.listar_formas(pagina)
        assert len(formas) == 1
        assert abs(formas[0]["bbox"].y0 - (BANNER.y0 + 200)) <= 1
        titulo = _renglon(ventana, TITULO)
        assert abs(titulo.y0 - (titulo_antes.y0 + 200)) <= 1
        assert ventana.historial.descripcion_deshacer() == "Mover 2 objetos"

        # El titulo blanco se ve ENCIMA del banner: dentro de su renglon
        # hay pixeles blancos (si quedara debajo, todo seria azul).
        pixmap = pagina.get_pixmap(clip=titulo)
        muestras = pixmap.samples
        blancos = sum(
            1
            for indice in range(0, len(muestras), pixmap.n)
            if min(muestras[indice], muestras[indice + 1], muestras[indice + 2]) > 220
        )
        assert blancos > 20
    finally:
        _cerrar(ventana)


def _seleccionar_largo(ventana):
    ventana.al_seleccionar_rectangulo(0, _clic(150, 500))
    assert ventana.seleccion is not None
    objeto = ventana.seleccion["objetos"][0]
    assert objeto["tipo"] == "texto"
    return fitz.Rect(objeto["bbox"])


def test_jalar_el_lado_derecho_hacia_adentro_deja_mas_renglones():
    ventana = _ventana()
    try:
        bbox = _seleccionar_largo(ventana)
        renglones_antes = len(_lineas(ventana))
        asa = QPoint(int(bbox.x1), int(bbox.y0 + bbox.height / 2))
        assert ventana.iniciar_arrastre(0, asa) is True
        assert ventana.arrastre is not None
        assert ventana.arrastre["modo"] == "redimensionar"
        ventana.terminar_arrastre(0, QPoint(int(bbox.x1 - bbox.width / 2), asa.y()))

        lineas = _lineas(ventana)
        assert len(lineas) > renglones_antes
        largos = [bbox_linea for texto, bbox_linea in lineas if bbox_linea.y0 > 480]
        assert all(caja.x1 <= bbox.x0 + bbox.width / 2 + 30 for caja in largos)
        assert ventana.historial.descripcion_deshacer() == "Cambiar tamano de texto"
    finally:
        _cerrar(ventana)


def test_si_el_texto_no_cabe_no_queda_paso_de_deshacer():
    ventana = _ventana()
    try:
        bbox = _seleccionar_largo(ventana)
        texto_antes = _texto(ventana)
        asa = QPoint(int(bbox.x1), int(bbox.y0 + bbox.height / 2))
        assert ventana.iniciar_arrastre(0, asa) is True
        # Casi hasta el borde izquierdo: el cuadro queda de pocos puntos
        ventana.terminar_arrastre(0, QPoint(int(bbox.x0 + 6), asa.y()))

        assert ventana.historial.descripcion_deshacer() is None
        assert _texto(ventana) == texto_antes
        assert ventana.statusBar().currentMessage() == "El texto no cabe en ese tamaño"
    finally:
        _cerrar(ventana)
