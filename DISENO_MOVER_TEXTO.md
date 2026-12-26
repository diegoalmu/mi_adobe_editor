# 🔤 Diseño — Mover, redimensionar y borrar texto

> **✅ COMPLETADO (Tareas 1–4, 2026-12-26).** Párrafos como objetos:
> clic selecciona, doble clic edita, Ctrl + clic / Ctrl + arrastrar los
> incluyen, arrastrar mueve (solos o con su banner, en un solo
> `Ctrl+Z`), los cuadritos cambian el ancho, Supr borra, con la fuente
> original del PDF. Falta la 👁️ validación visual de Diego con la ficha
> CTNW-500W (lista en `BITACORA.md`, sesión 45).

> Continúa `DISENO_SELECCIONAR_OBJETOS.md`: los párrafos de texto (los
> recuadros AZULES de "Editar contenido") se vuelven objetos como las
> imágenes y las formas. Mismo método: diseño primero, tareas pequeñas
> con pruebas y validación visual de Diego al final.

## 🎯 Objetivo (opción A, elegida por Diego el 2026-12-07)

Con la herramienta **"Editar contenido (texto e imagenes)"**:

1. **Clic** sobre un párrafo lo **selecciona** (contorno punteado y 8
   cuadritos), igual que una imagen o una forma.
2. **Doble clic** sobre un párrafo abre el **editor en línea** (lo que
   hoy hace el clic sencillo).
3. **Ctrl + clic** y **Ctrl + arrastrar** también toman párrafos (los
   que queden completamente dentro del recuadro).
4. **Arrastrar** mueve el párrafo; **jalar un lado o una esquina**
   cambia el ancho y el alto de su cuadro (el texto se reacomoda; el
   tamaño de letra NO cambia).
5. **Supr** borra el párrafo.
6. Se puede mover **junto con otros objetos**: Ctrl + arrastrar sobre el
   banner de "CTNW-500W" toma el banner y su título, y se mueven juntos
   en un solo paso de `Ctrl+Z`.
7. El texto movido **conserva su fuente original** (la que viene dentro
   del PDF), su tamaño, color, negrita y cursiva.

## ✅ Comprobado antes de escribir este diseño (PyMuPDF 1.28.2, ficha CTNW-500W)

- ✅ **Borrar solo el texto:** `pagina.add_redact_annot(bbox, fill=False)`
  + `pagina.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE, text=fitz.PDF_REDACT_TEXT_REMOVE)`.
  Quita el texto sin tocar el banner azul que tiene debajo, sin parche
  blanco y sin tocar imágenes. Al mover "Material" en la tabla de
  características, **ningún texto vecino se perdió** ("Al",
  "Terminado"...).
- ✅ **Reusar la fuente del PDF:** cada span trae su nombre de fuente
  (`span["font"]`, por ejemplo `OpenSans-Bold`); en `pagina.get_fonts()`
  se busca la que termina en ese nombre (las fuentes incrustadas llevan
  un prefijo como `JFZLXQ+OpenSans-Bold`) y `documento.extract_font(xref)`
  devuelve `(nombre, extension, tipo, bytes)`. Se escriben los bytes en
  una carpeta temporal, se declaran con
  `@font-face {font-family: fpdf0; src: url(fpdf0.ttf);}` y se pasa
  `fitz.Archive(carpeta)` a `insert_htmlbox`. Resultado: "CTNW-500W" y
  "Material" se reescribieron con **la misma fuente** (comprobado con
  `get_text("dict")`: `OpenSans-Bold` y `OpenSans-Regular`).
  - Límite: las fuentes incrustadas suelen traer **solo las letras que
    usa el documento**. Para MOVER el mismo texto alcanza siempre.
  - Si `extract_font` no devuelve bytes (fuente no incrustada o de tipo
    3), ese span usa `sans-serif` y el movimiento se hace igual; la
    barra de estado avisa "No se pudo conservar la fuente original de
    este texto".
- ⚠️ **Trampa 7 — el nombre de la fuente no se escribe igual en todos
  lados:** en un PDF de prueba, `get_fonts()` dice
  `"Nimbus Sans Regular"` y el span dice `"NimbusSans-Regular"`; en la
  ficha, `"JFZLXQ+OpenSans-Bold"` contra `"OpenSans-Bold"`. Regla: se
  comparan **normalizados**: sin el prefijo de subconjunto (6 letras
  mayúsculas y `+`), sin espacios, guiones ni guiones bajos, y en
  minúsculas (`"nimbussansregular"`, `"opensansbold"`). La fuente
  extraída sirve en `@font-face` aunque su extensión sea `cid`
  (comprobado).
- 🧪 **Receta para las pruebas** (fuente incrustada sin usar la ficha):
  `pagina.insert_font(fontname="MiFuente", fontbuffer=fitz.Font("helv").buffer)`
  y `pagina.insert_text(punto, texto, fontname="MiFuente", fontsize=14)`;
  después `fitz.open("pdf", documento.tobytes())`. El span sale con
  fuente `NimbusSans-Regular` y `extract_font` devuelve sus bytes.
- ⚠️ **Trampa 5 — el cuadro exacto no alcanza:** con el rectángulo del
  párrafo tal cual, `insert_htmlbox(..., scale_low=1)` responde que no
  cabe y **no escribe nada** (el texto desaparece). Hay que buscar el
  cuadro mínimo que sí cabe: probar en el documento temporal de
  `cabe_texto_con_formato` agregando ancho (2, 6, 12, 24 pt) y alto (de
  2 en 2 pt, hasta 3 veces el alto original). Con "Material" bastaron
  6 pt de ancho. Si nada cabe: `ValueError` en español **antes** de
  tocar la página.
- ⚠️ **Trampa 6 — desfase de ~1 pt:** `insert_htmlbox` deja el texto
  aproximadamente 1 pt a la derecha y 1 pt más arriba de donde se pide
  (medido: se pidió y0 = 153.3 y quedó 152.5; x0 37.1 → 38.1). Regla:
  en el documento temporal se mide dónde quedó el texto
  (`get_text("dict")`, primer span) contra la esquina pedida, y el
  rectángulo real se corre esa diferencia antes de escribir.

## 🚫 Fuera de alcance

- Texto girado o en vertical (`line["dir"]` distinto de `(1, 0)`): se
  selecciona y se borra, pero no se mueve (`movible: False`).
- Cambiar el tamaño de letra al jalar las esquinas (eso sigue en el
  editor en línea).
- Arreglar cómo se agrupan las líneas en párrafos: se usan los párrafos
  que ya detecta `obtener_todos_los_parrafos`.
- Las figuras que parecen letras ("Ilumina ahorrando", el logo): no son
  texto y siguen como formas.

## 🧱 Decisiones técnicas

### Módulo nuevo `app/texto_movible.py` (sin Qt)

- `spans_de_parrafo(pagina, bbox)`: las líneas cuyo `bbox` está
  **completamente** dentro del `bbox` del párrafo, ordenadas de arriba
  a abajo, cada una con sus spans.
- `html_de_parrafo(documento, pagina, bbox, conservar_renglones)`:
  devuelve `(html, css, archivo, fuente_original)`. Cada span es un
  fragmento para `fragmentos_a_html` (familia = la fuente extraída,
  `tamano` = `span["size"]`, color de `span["color"]`, negrita si la
  fuente lleva "Bold" o `flags & 16`, cursiva si lleva "Italic" u
  "Oblique" o `flags & 2`). Entre renglones: `"\n"` (se vuelve `<br>`)
  si `conservar_renglones` es `True` (al MOVER, quedan los mismos
  renglones), o un espacio si es `False` (al REDIMENSIONAR, el texto se
  reacomoda al ancho nuevo). `fuente_original` es `False` si algún span
  usó `sans-serif`.
- `rect_que_cabe(rect, html, css, archivo)`: la trampa 5; devuelve el
  rectángulo mínimo que cabe o lanza `ValueError`.
- `desfase(rect, html, css, archivo)`: la trampa 6; devuelve el
  `(dx, dy)` a corregir.
- `borrar_texto(pagina, bbox)`: la redacción de solo texto de arriba.
- `mover_texto(documento, numero_pagina, bbox, rect_nuevo, redimensionar=False)`:
  arma el HTML **antes** de borrar (después ya no existe), calcula
  `rect_que_cabe` y `desfase` (si falla, `ValueError` sin tocar nada),
  borra y escribe.

### Integración con `objetos.py` y la selección

- El objeto de texto es un diccionario como los demás:
  `{"tipo": "texto", "bbox": fitz.Rect, "movible": bool}` (más
  `"texto"` para mensajes). `movible` es `False` si alguna de sus líneas
  no es horizontal.
- `listar_objetos` NO cambia. En `main.py`, la lista de objetos de la
  página para seleccionar es: imágenes, formas y **al final** los
  párrafos de `obtener_todos_los_parrafos` convertidos a objetos de
  texto (así `objeto_en_punto`, que toma el último, prefiere el texto
  cuando está encima de un banner).
- `mover_objetos` (en `objetos.py`) acepta objetos de texto: en la
  **fase 1** se arman sus HTML (antes de borrar nada) y se borran con
  `borrar_texto`; en la **fase 2** se escriben **después** de formas e
  imágenes, para que queden encima. `borrar_objeto` acepta texto
  (`borrar_texto`).
- Avisos: si al mover un texto no se pudo conservar su fuente, se dice
  en la barra de estado (no es un diálogo, no detiene nada).

## 🧪 Cómo se verifica cada tarea

1. **Pyright** sin errores nuevos; 2. **Pytest** en verde (hoy 166 o
más); 3. **Validación visual de Diego** donde se indique. Las pruebas
usan PDFs creados en memoria con fuentes incrustadas (por ejemplo
`pagina.insert_font` con una fuente que trae PyMuPDF), nunca la ficha de
Tecnoled.

## 📋 Tareas (en orden, una por sesión de OpenCode)

### Tarea 1 ✅ — `app/texto_movible.py` (sin ventanas)

Las funciones de arriba. **Pruebas** (`tests/test_texto_movible.py`):
mover un párrafo de dos renglones deja el mismo texto en el lugar
nuevo (con 1 pt de tolerancia) y ya no en el viejo; un párrafo vecino
pegado (a 2 pt) no pierde ninguna letra; un banner debajo del texto
sigue existiendo y ningún pixel se vuelve blanco; la fuente incrustada
se conserva (`span["font"]` igual); con un cuadro donde nada cabe,
`ValueError` sin cambiar la página; `rect_que_cabe` crece lo mínimo;
`desfase` corrige la posición (diferencia menor a 0.5 pt);
redimensionar a la mitad del ancho deja más renglones.

> ✅ Hecha en la sesión 45 (2026-12-26). Ajustes al implementarla:
> - `rect_que_cabe` recibe `renglones` (opcional): al MOVER solo sirve
>   un cuadro donde el texto quede en los mismos renglones (si no,
>   `insert_htmlbox` partiría un renglón en dos al crecer el alto).
> - Las fuentes van en un `fitz.Archive()` **en memoria**
>   (`archivo.add((bytes, "fpdf0.ttf"))`), sin carpeta temporal.
> - `borrar_texto` redacta **renglón por renglón**, solo la franja
>   central de cada uno, para no alcanzar letras de un renglón vecino
>   cuyo `bbox` se encima con el del párrafo.
> - `preparar_texto` / `escribir_texto` separan el cálculo (que puede
>   fallar) de la escritura, para que `mover_objetos` (Tarea 3) prepare
>   todos los textos en la fase 1 antes de borrar nada.
> - El interlineado al mover lo pone `insert_htmlbox` (en la prueba,
>   16.8 pt contra 18 pt del original): los renglones quedan un poco
>   más juntos. Se revisa en la validación visual de la Tarea 3.

### Tarea 2 ✅ — Párrafos en la selección (clic, doble clic, Ctrl, Supr)

- `clic_en_contenido`: sobre un párrafo lo **selecciona** (ya no abre
  el editor). `al_doble_clic`: sobre un párrafo abre el editor en línea
  (`editar_parrafo_encontrado`).
- Ctrl + clic y Ctrl + arrastrar incluyen párrafos.
- `borrar_seleccion` acepta texto.
- Texto de ayuda de la barra de estado de "Editar contenido" al día
  (clic selecciona, doble clic edita el texto).
- **Pruebas** (offscreen): clic selecciona y no abre el editor; doble
  clic abre el editor; Ctrl + arrastrar sobre banner + título toma los
  dos; Supr borra un párrafo en un paso de Deshacer.
- 👁️ **Validación visual.**

> ✅ Hecha en la sesión 45 (2026-12-26). Los párrafos se convierten en
> objetos con `texto_movible.objetos_de_texto` (lee la página una sola
> vez) y `EditorPDF.objetos_seleccionables` los pone al final de la
> lista. La prueba vieja "el clic sobre un párrafo abre el editor" se
> reescribió con el comportamiento nuevo (lo pide este diseño). Hasta
> la Tarea 3, `mover_objetos` rechazaba el texto con `ValueError`.

### Tarea 3 ✅ — Mover y redimensionar texto con el ratón

- `mover_objetos` con texto (fases de arriba); con un solo párrafo, los
  cuadritos cambian el cuadro con `redimensionar=True`.
- Si el texto no cabe en el cuadro nuevo: mensaje "El texto no cabe en
  ese tamaño" y no se cambia nada (sin paso de Deshacer).
- **Pruebas** (offscreen): mover un párrafo; mover banner + título
  juntos (el título sigue encima del banner); redimensionar más angosto
  deja más renglones; un no-cabe no deja paso de Deshacer.
- 👁️ **Validación visual** con la ficha CTNW-500W: mover "CTNW-500W"
  con su banner; mover "Material"; angostar un párrafo largo.

> ✅ Hecha en la sesión 45 (2026-12-26). `mover_objetos` recibe
> `redimensionar` y devuelve `{"bboxes", "fuente_perdida"}`: para el
> texto, el recuadro que ocupan sus renglones (medido con
> `texto_movible.caja_escrita`), para que el contorno y el siguiente
> movimiento usen el lugar real. El "no cabe" se avisa en la barra de
> estado. Pendiente la 👁️ validación visual con la ficha.

### Tarea 4 ✅ — Documentación

README, ROADMAP, BITÁCORA, este diseño marcado como completado, y las
limitaciones: fuente incrustada con solo las letras del documento,
texto girado no se mueve, las figuras con forma de letra no son texto.

## 📝 Prompt para cada tarea

`/new`, modo **Build**, y pegar el prompt completo que Claude escribe
para cada tarea (cambiar solo el número no basta: cada tarea tiene sus
avisos).
