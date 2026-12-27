# 🔖 Diseño — Sellos (de texto y de imagen)

> **✅ COMPLETADO (Tareas 1–3, 2026-12-26).** "Sello de texto" y "Sello
> de imagen": poner (clic o cuadro) y borrar (clic sobre el sello), cada
> cosa en un paso de `Ctrl+Z`. Falta la 👁️ validación visual de Diego
> (lista en `BITACORA.md`, sesión 46).

> Siguiente pendiente del `ROADMAP.md` (Fase 2: "sello/timbre"). Diego
> eligió el 2026-12-26 **los dos tipos**: sellos de texto ("PAGADO",
> "APROBADO"…) y sellos de imagen (un logo, una firma escaneada). Mismo
> método: diseño primero, tareas con pruebas, validación visual al final.
>
> Diego pidió hacerlo de corrido; las decisiones marcadas con 🤖 las
> tomó Claude (con Acrobat como referencia) y se pueden cambiar en la
> revisión.

## 🎯 Objetivo

1. Dos herramientas nuevas en el desplegable: **"Sello de texto"** y
   **"Sello de imagen"**.
2. **Sello de texto:** clic (o arrastrar un cuadro) → ventana con la
   lista de sellos en español y la opción de escribir uno propio. Queda
   un sello con marco redondeado y letra negrita del color del sello,
   con fondo transparente (se ve lo que hay debajo).
   🤖 Lista y colores: APROBADO, PAGADO, RECIBIDO (verde); REVISADO,
   BORRADOR (azul); CONFIDENCIAL, URGENTE, CANCELADO (rojo). Un texto
   propio sale en rojo.
3. **Sello de imagen:** clic (o arrastrar) → elegir un PNG o JPG; la
   imagen queda como sello conservando su proporción (y su
   transparencia, si la tiene).
4. 🤖 **Tamaño:** con clic, el sello queda **centrado en el clic**
   (texto: 36 pt de alto; imagen: 120 pt de ancho). Arrastrando, cabe
   en el cuadro dibujado, centrado y sin deformarse. Siempre completo
   dentro de la página.
5. 🤖 **Borrar:** con cualquiera de las dos herramientas, clic sobre un
   sello existente pregunta "¿Borrar este sello?".
6. Poner y borrar un sello es **un paso de `Ctrl+Z`**. Cancelar no deja
   paso.
7. Son anotaciones `/Stamp` estándar: en Acrobat se pueden mover y
   seleccionar como cualquier sello.

## ✅ Comprobado antes de escribir este diseño (PyMuPDF 1.28.2)

- Los sellos de texto que trae PyMuPDF (`STAMP_Approved`…) están **en
  inglés** y no se pueden cambiar: no sirven.
- `pagina.add_stamp_annot(rect, stamp=pixmap)` acepta una imagen
  (Pixmap, ruta o bytes): la ajusta al `rect` **conservando la
  proporción y centrada**, y guarda `Name = ImageStamp`.
- Un sello de texto propio se hace como imagen: se dibuja en una página
  temporal (marco con `draw_rect(..., radius=0.15)` y el texto con
  `insert_text(..., fontname="hebo")`), se renderiza con
  `get_pixmap(dpi=300, alpha=True)` y se pasa como `stamp`. La
  transparencia se respeta (comprobado sobre un fondo amarillo) y los
  acentos y la ñ se ven bien.
- ⚠️ El ancho del texto se mide con `fitz.Font("hebo").text_length`:
  `fitz.get_text_length(..., fontname="hebo")` da de menos con letras
  acentuadas y el texto se salía del marco.
- `annot.set_info(content=texto)` deja el texto del sello para los
  otros visores (sin eso diría "Image Stamp"). Todo sobrevive a
  `documento.tobytes()`.

## 🚫 Fuera de alcance

- Fecha automática en el sello ("PAGADO 26/12/2026"): se puede escribir
  como texto propio.
- Mover o redimensionar un sello ya puesto dentro de este editor (en
  Acrobat sí se puede); girarlo; guardar una lista de sellos favoritos.
- 🤖 El sello de imagen pide el archivo cada vez (no se recuerda).

## 🧱 Decisiones técnicas

### Módulo nuevo `app/sellos.py` (sin Qt)

Cada sello es `{"xref": int, "bbox": fitz.Rect, "texto": str}`.

- `SELLOS_DE_TEXTO`: lista `(texto, color)` en el orden de la ventana;
  `COLOR_SELLO_PROPIO` = rojo.
- `imagen_de_sello_de_texto(texto, color)`: el Pixmap (300 dpi, con
  transparencia). `ValueError` si el texto está vacío.
- `rect_para_sello(pagina, rect, proporcion, alto_clic, ancho_clic)`:
  el cuadro final (trampa del clic: un `rect` casi vacío se vuelve el
  tamaño estándar centrado en él), con la proporción de la imagen y
  dentro de la página.
- `poner_sello_de_texto(pagina, rect, texto, color)` y
  `poner_sello_de_imagen(pagina, rect, ruta)` (`ValueError` en español
  si la imagen no se puede leer, sin tocar la página).
- `listar_sellos(pagina)`, `sello_en_punto(pagina, punto)`,
  `borrar_sello(pagina, xref)`.

### Integración con `main.py`

- Las dos herramientas van después de "Nota (comentario)". En
  `al_seleccionar_rectangulo` se atienden antes del bloque de
  anotaciones con `poner_o_borrar_sello(numero_pagina, rect_pdf, tipo)`.
- Texto: `QInputDialog.getItem(..., editable=True)`; imagen:
  `QFileDialog.getOpenFileName` con PNG y JPG.
- `registrar_cambio("Agregar sello" | "Borrar sello")`; si falla,
  `_revertir_cambio_fallido`.
- Ayuda de la barra de estado de cada herramienta.

## 📋 Tareas (en orden)

### Tarea 1 ✅ — `app/sellos.py` (sin ventanas)

**Pruebas** (`tests/test_sellos.py`): el sello de texto se dibuja con
su color y con fondo transparente (un fondo amarillo debajo se sigue
viendo); su texto queda en `content` y sobrevive a `tobytes()`; texto
vacío es `ValueError`; un clic da el tamaño estándar centrado; un clic
en la orilla deja el sello dentro de la página; un cuadro arrastrado
conserva la proporción; el sello de imagen respeta la proporción de la
imagen; una imagen que no existe es `ValueError` sin cambiar la página;
`sello_en_punto` y `borrar_sello`.

### Tarea 2 ✅ — Herramientas "Sello de texto" y "Sello de imagen"

**Pruebas** (offscreen, con las ventanas reemplazadas): clic con
"Sello de texto" pone el sello elegido y deja "Agregar sello"; un texto
propio sale en rojo; cancelar no deja nada; "Sello de imagen" pone la
imagen; clic sobre un sello y "Sí" lo borra ("Borrar sello"), "No" no
hace nada; `Ctrl+Z` regresa todo.
👁️ **Validación visual.**

### Tarea 3 ✅ — Documentación

README (casilla, estado actual, cómo usar los sellos y sus límites),
ROADMAP, BITÁCORA y este diseño marcado como completado.
