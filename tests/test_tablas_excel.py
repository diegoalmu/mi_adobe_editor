"""Pruebas de app/tablas_excel.py (Tarea 1 del diseno de Exportar a Excel).

Sin Qt. Los PDFs se crean en memoria con tablas de bordes reales
(draw_rect + insert_text) y el Excel se guarda en la carpeta temporal
de pytest y se vuelve a leer con openpyxl.
"""

import fitz
import pytest
from openpyxl import load_workbook

from tablas_excel import (
    guardar_tablas_en_excel,
    nombre_de_hoja,
    tablas_del_documento,
    valor_de_celda,
)

FILAS = [
    ["Producto", "Cantidad", "Precio"],
    ["Lámpara LED", "12", "$1,234.50"],
    ["Panel solar", "3", "850"],
]


def _dibujar_tabla(pagina, filas, x0=50, y0=100, ancho=150, alto=25):
    for i, fila in enumerate(filas):
        for j, texto in enumerate(fila):
            rect = fitz.Rect(x0 + j * ancho, y0 + i * alto, x0 + (j + 1) * ancho, y0 + (i + 1) * alto)
            pagina.draw_rect(rect, color=(0, 0, 0), width=1)
            if texto:
                pagina.insert_text((rect.x0 + 4, rect.y1 - 8), texto, fontsize=11)


def _documento(paginas_con_tabla=(0,), total=1, filas=FILAS):
    documento = fitz.open()
    for indice in range(total):
        pagina = documento.new_page()
        pagina.insert_text((50, 60), f"Hoja {indice + 1}", fontsize=11)
        if indice in paginas_con_tabla:
            _dibujar_tabla(pagina, filas)
    return documento


def test_encuentra_la_tabla_y_su_pagina():
    tablas = tablas_del_documento(_documento(paginas_con_tabla=(1,), total=2))
    assert len(tablas) == 1
    assert tablas[0]["pagina"] == 2 and tablas[0]["numero"] == 1
    assert tablas[0]["filas"] == FILAS


def test_valor_de_celda():
    assert valor_de_celda("12") == (12, None)
    assert valor_de_celda("1,234.50") == (1234.5, None)
    assert valor_de_celda("$1,234.50") == (1234.5, "$#,##0.00")
    assert valor_de_celda("-3.5") == (-3.5, None)
    assert valor_de_celda("15%") == (0.15, "0.##%")
    assert valor_de_celda("CTNW-500W") == ("CTNW-500W", None)
    assert valor_de_celda("007") == ("007", None)
    assert valor_de_celda("26/12/2026") == ("26/12/2026", None)
    assert valor_de_celda("Panel\nsolar") == ("Panel solar", None)
    assert valor_de_celda("") == (None, None)


def test_dos_tablas_en_dos_paginas_quedan_en_dos_hojas(tmp_path):
    ruta = tmp_path / "tablas.xlsx"
    tablas = tablas_del_documento(_documento(paginas_con_tabla=(0, 1), total=2))
    guardar_tablas_en_excel(tablas, str(ruta))
    libro = load_workbook(ruta)
    assert libro.sheetnames == ["Pág 1 - Tabla 1", "Pág 2 - Tabla 1"]
    hoja = libro["Pág 2 - Tabla 1"]
    assert hoja["A2"].value == "Lámpara LED"
    assert hoja["B2"].value == 12
    assert hoja["C2"].value == 1234.5
    assert hoja["C3"].value == 850
    assert hoja["A1"].font.bold is True
    assert not hoja["A2"].font.bold
    assert (hoja.column_dimensions["A"].width or 0) >= len("Lámpara LED")


def test_celdas_vacias_quedan_vacias(tmp_path):
    ruta = tmp_path / "vacias.xlsx"
    filas = [["Clave", "Nota"], ["A-1", ""], ["A-2", "lista"]]
    tablas = tablas_del_documento(_documento(filas=filas))
    guardar_tablas_en_excel(tablas, str(ruta))
    hoja = load_workbook(ruta).active
    assert hoja is not None
    assert hoja["B2"].value is None
    assert hoja["B3"].value == "lista"


def test_sin_tablas_es_error_y_no_crea_archivo(tmp_path):
    ruta = tmp_path / "nada.xlsx"
    tablas = tablas_del_documento(_documento(paginas_con_tabla=()))
    assert tablas == []
    with pytest.raises(ValueError):
        guardar_tablas_en_excel(tablas, str(ruta))
    assert not ruta.exists()


def test_nombre_de_hoja():
    assert nombre_de_hoja({"pagina": 3, "numero": 2, "filas": []}) == "Pág 3 - Tabla 2"
