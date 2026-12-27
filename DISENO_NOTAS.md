# 🗒️ Diseño — Notas (comentarios tipo "sticky note")

> **✅ COMPLETADO (Tareas 1–3, 2026-12-26).** Herramienta "Nota
> (comentario)": crear, leer (globo), cambiar y borrar notas, cada cosa
> en un paso de `Ctrl+Z`. Falta la 👁️ validación visual de Diego (lista
> en `BITACORA.md`, sesión 46).

> Siguiente pendiente del `ROADMAP.md` (Fase 2: "notas/comentarios tipo
> sticky note") y primera casilla sin marcar del README ("Comentar").
> Mismo método que los demás planes: diseño primero, tareas pequeñas
> con pruebas y validación visual de Diego al final.
>
> Diego pidió (2026-12-26) seguir con el ROADMAP sin pararse; las
> decisiones marcadas con 🤖 las tomó Claude con el comportamiento de
> Acrobat como referencia, y Diego las puede cambiar en la revisión.

## 🎯 Objetivo

1. Herramienta nueva **"Nota (comentario)"** en el desplegable.
2. Con esa herramienta, **clic en un lugar vacío** abre una ventana
   para escribir la nota (varios renglones); al aceptar, queda un ícono
   amarillo de nota en ese punto. Es una anotación estándar de PDF
   (`/Text`), así que Acrobat, Chrome y Edge la muestran igual.
3. **Clic sobre una nota existente** abre la misma ventana con su texto
   para corregirlo. 🤖 Si se borra todo el texto y se acepta, la nota
   se elimina (no hace falta otro botón).
4. **Pasar el ratón** sobre una nota (con cualquier herramienta) muestra
   su texto en un globo (tooltip): así se leen sin abrirlas.
5. Crear, cambiar y borrar una nota es **un paso de `Ctrl+Z`** cada uno.
   Cancelar la ventana no cambia nada ni deja paso de Deshacer.

## ✅ Comprobado antes de escribir este diseño (PyMuPDF 1.28.2)

- `pagina.add_text_annot(punto, texto, icon="Note")` crea la nota con
  un rectángulo de 16 × 16 pt cuya esquina superior izquierda es
  `punto`; el texto admite saltos de línea y acentos. Ya trae su
  ventana emergente (`has_popup`), que usan los otros visores.
- El ícono se dibuja al renderizar la página (`get_pixmap`): cuadro
  amarillo con renglones, 256 pixeles no blancos en 16 × 16.
- `pagina.annots(types=[fitz.PDF_ANNOT_TEXT])` las lista;
  `annot.info["content"]` es su texto; `annot.set_info(content=...)` +
  `annot.update()` lo cambia; `pagina.delete_annot(annot)` la borra.
  Todo sobrevive a `documento.tobytes()`.

## 🚫 Fuera de alcance

- Sello/timbre (el otro pendiente de esa línea del ROADMAP): diseño
  aparte.
- Mover una nota arrastrándola, cambiar su color o su ícono.
- Respuestas, autor y fecha visibles, panel con la lista de notas.
- 🤖 El autor (`title`) se deja vacío: no se guarda ningún nombre.

## 🧱 Decisiones técnicas

### Módulo nuevo `app/notas.py` (sin Qt)

Cada nota es `{"xref": int, "bbox": fitz.Rect, "texto": str}`.

- `listar_notas(pagina)`: las notas (`/Text`) de la página.
- `nota_en_punto(pagina, punto, margen=2)`: la de más arriba cuyo
  `bbox` (más `margen`) contiene el punto, o `None`.
- `crear_nota(pagina, punto, texto)`: `ValueError` si el texto está
  vacío (solo espacios); el punto se acomoda para que el ícono quede
  completo dentro de la página. Devuelve la nota.
- `cambiar_texto_nota(pagina, xref, texto)`: texto nuevo; si viene
  vacío, borra la nota. Devuelve `"cambiada"` o `"borrada"`.
  `ValueError` si no existe esa nota.
- `borrar_nota(pagina, xref)`.

### Integración con `main.py`

- `"Nota (comentario)"` va en `HERRAMIENTAS` después de "Texto libre".
- En `al_seleccionar_rectangulo` se atiende antes del bloque de
  anotaciones, con `poner_o_editar_nota(numero_pagina, punto)`: busca
  la nota con `nota_en_punto`; abre `QInputDialog.getMultiLineText`;
  cancelar o no cambiar nada → sin paso de Deshacer; si no,
  `registrar_cambio("Agregar nota" | "Cambiar nota" | "Borrar nota")`
  y el cambio (si falla, `_revertir_cambio_fallido`).
- Globo: `EtiquetaPDF` pregunta al editor `texto_de_nota_en(pagina,
  punto)` en sus movimientos sin botón y lo muestra con `QToolTip`.
- Ayuda de la barra de estado de la herramienta.

## 📋 Tareas (en orden)

### Tarea 1 ✅ — `app/notas.py` (sin ventanas)

**Pruebas** (`tests/test_notas.py`): crear deja una nota con su texto
(con salto de línea y acentos) y sobrevive a `tobytes()`; texto vacío
es `ValueError` sin cambiar la página; un punto en la orilla deja el
ícono dentro; `nota_en_punto` encuentra la de encima y `None` lejos;
cambiar el texto; texto vacío la borra; borrar una de dos deja la otra.

> ✅ Hecha en la sesión 45 (2026-12-26): 8 pruebas, además una que
> comprueba que el ícono se dibuja.

### Tarea 2 ✅ — Herramienta "Nota (comentario)" en la ventana

**Pruebas** (offscreen, con `getMultiLineText` reemplazado): clic en
vacío crea la nota y deja "Agregar nota" en Deshacer; cancelar no deja
nada; clic sobre la nota abre su texto y lo cambia; vaciar el texto la
borra; `Ctrl+Z` la regresa; `texto_de_nota_en` da el texto sobre el
ícono y `None` lejos.
👁️ **Validación visual.**

> ✅ Hecha en la sesión 46 (2026-12-26): `poner_o_editar_nota` y
> `texto_de_nota_en` en `EditorPDF`, `_actualizar_globo_de_nota` en
> `EtiquetaPDF`; 7 pruebas en `tests/test_main_notas.py`. Aceptar sin
> cambiar el texto tampoco deja paso de Deshacer.

### Tarea 3 ✅ — Documentación

README (casilla, estado actual, cómo usar las notas y sus límites),
ROADMAP, BITÁCORA y este diseño marcado como completado.
