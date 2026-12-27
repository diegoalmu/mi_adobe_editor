"""
tablas_excel.py - Exportar las tablas del PDF a Excel (.xlsx)
=============================================================

Funciones para encontrar las tablas de un PDF con
`pagina.find_tables()` (PyMuPDF) y guardarlas en un libro de Excel con
`openpyxl`, siguiendo `DISENO_EXCEL.md` (Tarea 1). Este modulo NO crea
ventanas: se prueba sin Qt con `tests/test_tablas_excel.py`.

Cada tabla es un diccionario:

    {
        "pagina": int,   # numero de pagina, contando desde 1
        "numero": int,   # numero de tabla dentro de esa pagina, desde 1
        "filas": [[str, ...], ...],
    }
"""

import re

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter


# Ancho maximo de una columna de Excel (en caracteres).
ANCHO_MAXIMO_COLUMNA = 60

# "12", "-3.5", "1,234.50", "$1,234.50", "$ 850": numero con comas de
# miles opcionales y signo de pesos opcional.
_NUMERO = re.compile(r"^-?\$?\s?-?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?$")
# "15%" o "7.5 %"
_PORCENTAJE = re.compile(r"^-?\d+(\.\d+)?\s?%$")


def tablas_del_documento(documento):
    """Las tablas de todas las paginas, en orden (pagina y posicion)."""
    tablas = []
    for indice in range(len(documento)):
        pagina = documento[indice]
        encontradas = pagina.find_tables().tables
        for numero, tabla in enumerate(encontradas, start=1):
            filas = [
                ["" if celda is None else str(celda) for celda in fila]
                for fila in tabla.extract()
            ]
            if any(any(celda.strip() for celda in fila) for fila in filas):
                tablas.append({"pagina": indice + 1, "numero": numero, "filas": filas})
    return tablas


def valor_de_celda(texto):
    """El valor para Excel: numero si el texto es un numero, dinero o porcentaje.

    Devuelve `(valor, formato)`, donde `formato` es `"0%"`-estilo para los
    porcentajes o `None`. Las claves ("CTNW-500W"), las fechas y los
    numeros con ceros a la izquierda ("007") quedan como texto, igual que
    en el PDF. Los renglones dentro de una celda se juntan con espacio.
    """
    limpio = " ".join((texto or "").split())
    if not limpio:
        return None, None
    if _PORCENTAJE.match(limpio):
        numero = float(limpio.replace("%", "").strip()) / 100
        return numero, "0.##%"
    if _NUMERO.match(limpio):
        digitos = limpio.replace("$", "").replace(",", "").replace(" ", "")
        sin_signo = digitos.lstrip("-")
        if len(sin_signo) > 1 and sin_signo.startswith("0") and not sin_signo.startswith("0."):
            return limpio, None  # "007": es una clave, no un numero
        numero = float(digitos)
        if numero.is_integer() and "." not in digitos:
            return int(numero), ("$#,##0" if "$" in limpio else None)
        return numero, ("$#,##0.00" if "$" in limpio else None)
    return limpio, None


def nombre_de_hoja(tabla):
    """El nombre de la hoja de una tabla: "Pág 1 - Tabla 1"."""
    return f"Pág {tabla['pagina']} - Tabla {tabla['numero']}"


def guardar_tablas_en_excel(tablas, ruta):
    """Guarda cada tabla en su propia hoja del libro `ruta` (.xlsx).

    La primera fila va en negrita y cada columna toma el ancho de su
    texto mas largo (hasta `ANCHO_MAXIMO_COLUMNA`). `ValueError` sin
    crear ningun archivo si no hay tablas.
    """
    if not tablas:
        raise ValueError("No se encontraron tablas en este PDF.")
    libro = Workbook()
    primera = True
    for tabla in tablas:
        if primera:
            hoja = libro.active
            assert hoja is not None
            hoja.title = nombre_de_hoja(tabla)
            primera = False
        else:
            hoja = libro.create_sheet(nombre_de_hoja(tabla))
        anchos = {}
        for numero_fila, fila in enumerate(tabla["filas"], start=1):
            for numero_columna, texto in enumerate(fila, start=1):
                valor, formato = valor_de_celda(texto)
                celda = hoja.cell(row=numero_fila, column=numero_columna, value=valor)
                if formato:
                    celda.number_format = formato
                if numero_fila == 1:
                    celda.font = Font(bold=True)
                largo = len(" ".join((texto or "").split()))
                anchos[numero_columna] = max(anchos.get(numero_columna, 0), largo)
        for numero_columna, largo in anchos.items():
            letra = get_column_letter(numero_columna)
            hoja.column_dimensions[letra].width = min(max(largo + 2, 8), ANCHO_MAXIMO_COLUMNA)
    libro.save(ruta)
