# 📊 Diseño — Exportar las tablas del PDF a Excel

> **✅ COMPLETADO (Tareas 1–3, 2026-12-27).** Falta la 👁️ validación
> visual de Diego (lista en `BITACORA.md`, sesión 47).

> Pendiente de la Fase 6 del `ROADMAP.md` ("exportar a Excel (.xlsx) si
> hay tablas"). Diego la eligió el 2026-12-27 junto con "convertir
> imágenes o Word a PDF" (`DISENO_CONVERTIR_A_PDF.md`) y autorizó
> agregar `openpyxl`. Las decisiones marcadas con 🤖 las tomó Claude y
> se pueden cambiar en la revisión.

## 🎯 Objetivo

1. Menú **Archivo → "Exportar tablas a Excel (.xlsx)..."** (junto a
   "Convertir a Word").
2. Busca las tablas de **todas las páginas** del PDF abierto (con los
   cambios hechos) y las guarda en un `.xlsx`.
3. 🤖 **Una hoja por tabla**, llamada "Pág 1 - Tabla 1"; la primera fila
   en negrita; el ancho de cada columna según su texto más largo (hasta
   60 caracteres).
4. 🤖 **Números como números:** "12", "1,234.50", "$1,234.50", "-3.5" y
   "15%" se guardan como número (el porcentaje como 0.15 con formato %),
   para poder sumar en Excel. Lo demás (claves como "CTNW-500W",
   fechas, "007") queda como texto, igual que en el PDF.
5. Si no hay tablas: aviso "No se encontraron tablas en este PDF" (con
   la nota de que un PDF escaneado necesita OCR primero) y no se crea
   ningún archivo.

## ✅ Comprobado (PyMuPDF 1.28.2, openpyxl 3.1.5)

- `pagina.find_tables().tables` encuentra una tabla con bordes creada
  con `draw_rect` + `insert_text`; `tabla.extract()` da las filas con
  acentos y signos ("Lámpara LED", "$1,234.50"). Una página sin tabla
  da 0 tablas.
- `find_tables` imprime una sugerencia ("Consider using the
  pymupdf_layout package...") en la consola: no afecta.

## 🚫 Fuera de alcance

- Tablas sin ninguna línea (solo texto alineado): `find_tables` puede
  no verlas. Celdas combinadas: quedan como celdas vacías.
- Elegir qué tablas exportar; exportar a CSV.

## 📋 Tareas

### Tarea 1 ✅ — `app/tablas_excel.py` (sin ventanas)

`tablas_del_documento(documento)` → lista de `{"pagina", "numero",
"filas"}`; `valor_de_celda(texto)` → número o texto (regla 4);
`guardar_tablas_en_excel(tablas, ruta)` (`ValueError` sin tablas).
**Pruebas** (`tests/test_tablas_excel.py`): encuentra la tabla y su
página; dos tablas en dos páginas → dos hojas con su nombre; números,
dinero y porcentaje como número y claves como texto; negrita en la
primera fila; sin tablas, `ValueError` y sin archivo; celdas vacías.

### Tarea 2 ✅ — Menú "Exportar tablas a Excel"

Pide dónde guardar (agrega `.xlsx` si falta), exporta y dice cuántas
tablas guardó. **Pruebas** offscreen con la ventana de guardar
reemplazada: crea el archivo; sin tablas avisa y no lo crea; cancelar
no hace nada. 👁️ **Validación visual:** abrir el `.xlsx` en Excel o
LibreOffice con una ficha real.

### Tarea 3 ✅ — Documentación

README, ROADMAP, BITÁCORA y este diseño marcado como completado
(`requirements.txt` ya trae `openpyxl` desde la Tarea 1).
