# 🖱️ Diseño — Seleccionar, mover, redimensionar y borrar objetos

> **✅ COMPLETADO (Tareas 1–5, 2026-12-25).** Clic, Ctrl + clic,
> Ctrl + arrastrar, Supr, Esc y doble clic sobre imágenes y formas;
> mover y redimensionar con el ratón en un solo paso de `Ctrl+Z`;
> corrección de "Eliminar imagen" y "Reemplazar imagen"; ajustes 4b y
> 4c validados con la ficha CTNW-500W; y documentación. Lo que sigue es
> `DISENO_MOVER_TEXTO.md` (lo mismo para los párrafos de texto).

> Documento de diseño para trabajar con **imágenes y formas de color**
> (los recuadros VERDES y NARANJAS de "Editar contenido") con el ratón,
> como en Word o Acrobat. Mismo método de siempre: diseño primero,
> tareas pequeñas con pruebas y validación visual de Diego al final.

## 🎯 Objetivo

Con la herramienta **"Editar contenido (texto e imagenes)"**:

1. **Clic** sobre una imagen o forma la **selecciona**: se dibuja su
   contorno punteado y, si se puede mover, **8 cuadritos** (4 esquinas y
   4 lados).
2. **Ctrl + clic** agrega o quita un objeto de la selección.
3. **Ctrl + arrastrar** dibuja un recuadro y selecciona todas las
   imágenes y formas que queden **completamente** adentro.
4. **Supr** borra lo seleccionado (un solo paso de `Ctrl+Z`).
5. **Arrastrar** desde dentro de un objeto seleccionado **mueve** toda la
   selección (un solo paso de `Ctrl+Z`).
6. **Jalar un cuadrito** cambia el tamaño (solo con un objeto
   seleccionado): las **esquinas** conservan la proporción, los
   **lados** estiran a lo ancho o a lo alto.
7. **Doble clic** abre lo que hoy abre el clic sencillo: en una imagen,
   el menú Reemplazar/Eliminar; en una forma, el cambio de color.
8. **Esc** o un clic en una zona vacía quita la selección.
9. Los **párrafos de texto** (recuadros AZULES) funcionan igual que hoy:
   un clic abre el editor en línea. Este diseño no los selecciona.

Mientras se arrastra solo se dibuja el contorno nuevo; la página se
vuelve a dibujar al soltar (así no se pone lento con PDFs pesados).

## ✅ Comprobado antes de escribir este diseño (PyMuPDF 1.28.2)

- 🐛 **Error en lo que ya existe:** `pagina.delete_image(xref)` (lo que
  hoy usan "Eliminar imagen" y "Reemplazar imagen") **no borra una
  imagen, reemplaza el objeto interno** por uno transparente de 1×1.
  Consecuencias comprobadas:
  - si la misma imagen aparece en varias páginas (el logo de una ficha
    técnica de 2 páginas), **desaparece de todas**;
  - deja un **recuadro fantasma** de 1×1 en el mismo lugar, que
    `get_image_info` sigue listando como imagen.
- ✅ **Borrar UNA colocación de imagen**, solo en esa página:
  `pagina.add_redact_annot(bbox)` + `pagina.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS, graphics=fitz.PDF_REDACT_LINE_ART_NONE, text=fitz.PDF_REDACT_TEXT_NONE)`.
  La imagen elegida se va por completo (sin fantasma), las otras
  colocaciones de la misma imagen (en esa u otras páginas) quedan
  intactas y el texto no se toca. Límite: otra imagen que se **encime**
  con el recuadro pierde la franja encimada.
- ✅ **Mover o redimensionar una imagen:** borrarla como arriba y volver
  a colocarla con `pagina.insert_image(rect_nuevo, xref=xref, keep_proportion=False)`.
  Reusa el mismo objeto interno (no duplica el archivo) y conserva la
  transparencia.
- ✅ **Borrar una forma de color:** `add_redact_annot(bbox)` +
  `apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED, text=fitz.PDF_REDACT_TEXT_NONE)`.
  Se va la forma; líneas, texto e imágenes quedan. Límite: también se
  borra cualquier OTRO dibujo que quede completamente dentro del
  recuadro.
- ✅ **Mover o redimensionar una forma SIMPLE** (un solo rectángulo):
  primero borrarla como arriba y **después** dibujar
  `pagina.draw_rect(rect_nuevo, color=None, fill=color_relleno)`. El
  orden importa: si se dibuja antes, la redacción podría borrar la
  nueva.
- ⚠️ **Trampa 1 — caché:** `pagina.get_image_info(xrefs=True)` guarda
  su resultado dentro del objeto `pagina`. Después de borrar o mover,
  ese mismo objeto sigue contestando lo de antes. **Regla:** después de
  cualquier cambio, volver a pedir la página con
  `documento[numero_pagina]` antes de listar imágenes (comprobado: el
  objeto nuevo sí ve el cambio).
- ⚠️ **Trampa 2 — datos que cambian solos:** la redacción modifica el
  diccionario que devolvió `get_image_info`: si se lee `info["xref"]`
  después de `apply_redactions`, sale `0` y `insert_image(xref=0)`
  falla. **Regla:** copiar `xref` y `bbox` a variables propias (y el
  `bbox` como `fitz.Rect(...)` nuevo) **antes** de redactar.
- ⚠️ **El texto encima de una forma NO se mueve con ella** (el texto
  blanco de un banner se queda en su lugar y, sobre fondo blanco, deja
  de verse). Es una limitación aceptada de esta versión.

## 🚫 Fuera de alcance (a propósito)

- Seleccionar, mover o borrar **párrafos de texto** con este sistema.
- Mover **formas que no son un rectángulo simple** (las letras del logo
  TECNOLED, curvas, figuras compuestas): se pueden **seleccionar y
  borrar**, pero no mover ni redimensionar.
- Mover o redimensionar **imágenes giradas** (se detecta por su matriz
  de transformación): se pueden borrar, no mover.
- Que el texto encima de una forma se mueva con ella, agrupar, alinear,
  copiar y pegar, girar, ordenar (traer al frente / enviar atrás).

## 🧱 Decisiones técnicas

### Módulo nuevo `app/objetos.py` (sin Qt)

Igual que `formularios.py`: toda la lógica de PDF y de geometría vive
aquí y se prueba sin ventanas. Cada objeto es un diccionario:

```python
{
    "tipo": "imagen" | "forma",
    "bbox": fitz.Rect,          # en coordenadas de PDF
    "movible": bool,            # False: forma no simple o imagen girada
    "xref": int,                # solo imagen
    "color": (r, g, b),         # solo forma
}
```

### Detección

- **Imágenes:** `pagina.get_image_info(xrefs=True)`, saltando
  `xref == 0` y los **fantasmas** (`width <= 1 and height <= 1`).
  `movible` es `False` si la imagen está girada: en `info["transform"]`
  (a, b, c, d, e, f), `b` o `c` distintos de 0.
- **Formas:** los mismos criterios que hoy `obtener_formas_de_color`
  (`type == "f"`, relleno no `None`, ancho y alto ≥ 15 pt). `movible` es
  `True` solo si `len(dibujo["items"]) == 1` y ese item es `"re"`.

### Asas (cuadritos) y geometría

- Nombres de las asas: `"ni"`, `"n"`, `"nd"`, `"d"`, `"sd"`, `"s"`,
  `"si"`, `"i"` (norte-izquierda, norte, norte-derecha, derecha,
  sur-derecha, sur, sur-izquierda, izquierda) y `"centro"` para mover.
- Tamaño del asa en pantalla: 8 × 8 pixeles, centrada en su punto.
- **Esquinas:** conservan la proporción del rectángulo original; la
  esquina opuesta queda fija.
- **Lados:** cambian solo ancho o solo alto; el lado opuesto queda fijo.
- Tamaño mínimo resultante: 5 × 5 pt (si se jala de más, se detiene en
  el mínimo, nunca se invierte).
- Conversión pixeles → PDF: la misma de `al_seleccionar_rectangulo`
  (dividir entre `self.zoom`).

### Avisos antes de borrar o mover

- Si al borrar o mover una **forma** se borrarían otros dibujos que
  están completamente dentro de su recuadro, se pregunta antes:
  "También se borrarán N dibujos que están dentro de esta forma.
  ¿Continuar?".
- Si al borrar o mover una **imagen** se encima con otra imagen, se
  pregunta antes: "Otra imagen se encima con esta y perderá la parte
  encimada. ¿Continuar?".

### Integración con Deshacer

- Borrar la selección, mover la selección o redimensionar es **un solo
  paso**, aunque haya varios objetos: `registrar_cambio(...)` una vez,
  todas las operaciones, y si alguna falla `_revertir_cambio_fallido()`
  + `QMessageBox.critical` (`except Exception`, como en el resto de
  `main.py`).
- Descripciones: `"Borrar 3 objetos"`, `"Mover imagen"`, `"Mover 2
  objetos"`, `"Cambiar tamaño de forma"`, etc.

## 🧪 Cómo se verifica cada tarea

1. **Pyright** sin errores nuevos (`venv/bin/pyright`).
2. **Pytest** en verde (`venv/bin/python -m pytest -v`). Hoy son 103;
   cada tarea suma las suyas sin tocar las anteriores.
3. **Validación visual de Diego** donde se indique.

## 📋 Tareas (en orden, una por sesión de OpenCode)

### Tarea 1 ✅ — `app/objetos.py`: detectar, borrar y mover (sin ventanas)

- `listar_imagenes(pagina)`, `listar_formas(pagina)` y
  `listar_objetos(pagina)` (imágenes primero, luego formas), con los
  diccionarios y criterios de arriba.
- `objeto_en_punto(objetos, punto)`: el **último** objeto de la lista
  cuyo `bbox` contiene el punto (el de más arriba en el dibujo), o
  `None`.
- `objetos_dentro(objetos, rect)`: los que quedan **completamente**
  dentro de `rect` (para Ctrl + arrastrar).
- `dibujos_afectados(pagina, forma)`: cuántos OTROS dibujos de la
  página (de `get_drawings()`, de cualquier tipo) quedan completamente
  dentro del `bbox` de la forma.
- `imagenes_encimadas(pagina, imagen)`: cuántas OTRAS imágenes de la
  página se enciman con su `bbox`.
- `borrar_objeto(pagina, objeto)` y
  `mover_objeto(pagina, objeto, rect_nuevo)` con las técnicas
  comprobadas. `mover_objeto` lanza `ValueError` en español si el objeto
  no es `movible`, **antes** de tocar la página.
- `rect_por_asa(rect, asa, dx, dy)`: el rectángulo resultante de jalar
  `asa` (`"centro"` mueve) una distancia `(dx, dy)` en puntos de PDF,
  con las reglas de proporción y tamaño mínimo de arriba.
- **Pruebas** (`tests/test_objetos.py`, nuevo, PDFs en memoria):
  - una imagen colocada en las páginas 1 y 2 (mismo `xref`): borrarla en
    la 1 la quita solo de la 1, sin fantasma, y la 2 sigue igual;
  - los fantasmas (`width` y `height` ≤ 1) no se listan;
  - mover una imagen la deja en el rectángulo nuevo con el mismo `xref`
    y el texto de la página sigue igual; probarlo con una imagen PNG
    **con transparencia** que aparezca **una sola vez** (el caso de las
    dos trampas);
  - borrar una forma deja la línea y el texto de la página;
  - mover una forma simple: queda en el rectángulo nuevo, con el mismo
    color, y la vieja ya no está;
  - una forma de varios items no es `movible` y `mover_objeto` lanza
    `ValueError` sin cambiar la página (mismo número de dibujos);
  - `dibujos_afectados` cuenta un dibujo chico dentro de un banner;
  - `rect_por_asa`: esquina conserva la proporción, lado cambia una sola
    medida, `"centro"` mueve sin cambiar el tamaño, no baja de 5 × 5 pt;
  - `objetos_dentro` y `objeto_en_punto` con casos simples.

### Tarea 2 ✅ — Corregir "Eliminar imagen" y "Reemplazar imagen"

- En `app/main.py`, `obtener_todas_las_imagenes` usa
  `objetos.listar_imagenes` (así deja de ver fantasmas) y devuelve los
  mismos campos que hoy (`bbox`, `xref`) más los nuevos.
- `editar_imagen`: en "Eliminar imagen" y en "Reemplazar imagen" se
  cambia `pagina.delete_image(...)` + `clean_contents()` por
  `objetos.borrar_objeto(pagina, imagen)`. Nada más del método cambia.
- **Pruebas** (en `tests/test_deshacer.py` o un archivo nuevo, estilo de
  los existentes): con un PDF de 2 páginas que repite la misma imagen,
  "Eliminar imagen" en la página 1 deja la imagen en la página 2.
  Simular el menú como ya lo hacen las pruebas existentes de
  `editar_imagen`, o llamar a la parte que borra si el método se separa
  (sin cambiar lo que ve el usuario).
- 👁️ **Validación visual:** borrar el logo en la página 1 de una ficha
  de 2 páginas y comprobar que sigue en la 2.

### Tarea 3 ✅ — Selección: clic, Ctrl + clic, Ctrl + arrastrar, Supr, doble clic

- En `EtiquetaPDF`: señales nuevas para doble clic y para saber si el
  arrastre se hizo con Ctrl (sin romper `seleccion_lista`, que siguen
  usando las demás herramientas).
- En `EditorPDF`: `self.seleccion` (lista de objetos de UNA página y su
  número de página; al seleccionar en otra página se vacía).
- En "Editar contenido": el clic sencillo sobre imagen o forma
  **selecciona** (ya no abre el menú); sobre texto, igual que hoy; en
  vacío, quita la selección (y ya no muestra el aviso "No se encontró
  nada editable", que pasa a mostrarse solo con doble clic en vacío).
- La selección se dibuja encima de los recuadros de colores: contorno
  punteado y, con un solo objeto `movible`, los 8 cuadritos. Un objeto
  no movible se dibuja con contorno punteado sin cuadritos.
- **Supr** (atajo de la ventana, activo solo con selección y sin editor
  de texto abierto) borra la selección con los avisos de arriba y un
  solo paso de Deshacer. **Esc** quita la selección.
- **Doble clic:** imagen → `editar_imagen`; forma → `editar_forma`.
- Cambiar de herramienta, deshacer, rehacer o abrir otro documento
  vacía la selección.
- **Pruebas** (`tests/test_main_objetos.py`, offscreen, estilo de
  `tests/test_main_formularios.py`): seleccionar, agregar con Ctrl,
  seleccionar con recuadro, borrar con Supr (un paso de Deshacer que
  los regresa todos), Esc vacía.
- 👁️ **Validación visual.**

### Tarea 4 ✅ — Mover y redimensionar con el ratón

- Arrastrar desde dentro de un objeto seleccionado mueve toda la
  selección (si alguno no es `movible`, no se mueve nada y se avisa en
  la barra de estado).
- Con un solo objeto `movible`, jalar un cuadrito cambia el tamaño con
  `rect_por_asa`.
- El cursor cambia al pasar sobre los cuadritos (flechas de redimensionar)
  y sobre el objeto (flecha de mover).
- Durante el arrastre solo se dibuja el contorno nuevo; al soltar se
  aplica con un solo paso de Deshacer y se vuelve a dibujar la página.
  Un arrastre menor a 3 pixeles cuenta como clic y no mueve nada.
- **Pruebas** (offscreen): mover una imagen y una forma con los métodos
  de `EditorPDF` (sin simular el ratón pixel a pixel), redimensionar con
  un asa, un solo paso de Deshacer, y que mover una forma no simple no
  cambia el documento.
- 👁️ **Validación visual** con una ficha técnica real.

- **Agregado tras la validación visual de la Tarea 3 (2026-12-03):**
  - **Figuras chicas con Ctrl + arrastrar.** En la ficha CTNW-500W,
    "PLUS", "MR" e "Ilumina ahorrando" no tienen recuadro: son figuras
    (no texto) más chicas que el mínimo de 15 pt, que se ignora a
    propósito para no llenar la página de recuadros. Pero entonces no
    hay forma de borrarlas. Regla nueva: **Ctrl + arrastrar** también
    toma las formas de relleno (`type == "f"`) de **cualquier tamaño**
    que queden completamente dentro del recuadro. No se dibujan con
    recuadro naranja; solo aparecen con su contorno punteado mientras
    están seleccionadas, y se pueden borrar con Supr como las demás. El
    clic sencillo sigue sin tomarlas (solo las de 15 pt o más). En
    `objetos.py` se agrega a `listar_formas` el parámetro
    `tamano_minimo=15` (con `0` no filtra por tamaño); sin pasarlo
    devuelve **exactamente** lo mismo que hoy, y se prueba en
    `tests/test_objetos.py`.
  - **Errata:** en el aviso de imágenes encimadas de `borrar_seleccion`
    dice "perdara"; debe decir "perdera".

### Tarea 4b ✅ — Ajustes tras revisar la Tarea 4 (2026-12-03)

La Tarea 4 funciona con un solo objeto, pero la revisión encontró dos
problemas al mover formas, comprobados en PyMuPDF 1.28.2:

1. **Mover varios objetos uno por uno pierde formas.** Si una forma
   chica está dentro de un banner y se mueven juntas, y la chica se
   mueve primero, al borrar después el banner la redacción se lleva a
   la chica que ya estaba en su lugar nuevo (comprobado: queda solo el
   banner).
2. **La forma movida queda encima de todo.** `draw_rect` dibuja al
   final del contenido de la página, así que un banner movido tapa el
   texto que tenía encima (el texto blanco de "CTNW-500W").

⚠️ **Trampa 3 — varias redacciones juntas:** si se ponen varias
`add_redact_annot` y se aplican con UN solo `apply_redactions`, la
forma grande (el banner) **no** se borra. **Regla:** una redacción y su
`apply_redactions` por objeto, pidiendo la página de nuevo cada vez.

**Solución comprobada (los tres casos funcionan: mover solo la chica,
mover solo el banner con su texto visible, y mover los dos en el orden
que antes fallaba):**

- Función nueva en `app/objetos.py`:
  `mover_objetos(documento, numero_pagina, planes)`, donde `planes` es
  una lista de `(objeto, rect_nuevo)`. Valida que todos sean `movible`
  **antes** de tocar nada (si no, `ValueError`). Luego:
  1. **Fase 1 — borrar todos:** por cada objeto, página nueva
     (`documento[numero_pagina]`), su redacción y su
     `apply_redactions` (trampa 3), con los modos de `borrar_objeto`.
  2. **Fase 2 — colocar todos:** primero las formas **en su orden de
     pintado original** (el orden en que salen en `listar_formas`, de
     atrás hacia adelante) y después las imágenes. Cada forma se dibuja
     **por debajo del contenido** (`draw_rect(..., overlay=False)`),
     salvo que su rectángulo nuevo quede **completamente dentro** de
     otra forma que siga en la página (se revisa con `listar_formas`
     de la página nueva, sin contar un rectángulo idéntico): entonces se
     dibuja **encima** (`overlay=True`). Las imágenes se colocan como
     hoy (`insert_image(..., xref=..., keep_proportion=False)`).
  - `mover_objeto` (un solo objeto) pasa a llamar a `mover_objetos` con
    un plan de un elemento, para que haya una sola forma de mover.
- `terminar_arrastre` en `app/main.py` usa `mover_objetos` en lugar de
  mover objeto por objeto (mismo `registrar_cambio` y mismo `except`).
- **Avisos sin duplicar:** `borrar_seleccion` usa
  `_confirmar_antes_de_modificar` en lugar de su copia de los avisos (y
  ahí se corrige "perdara" → "perdera").
- **Figuras chicas con Ctrl + arrastrar:** lo descrito arriba en
  "Agregado tras la validación visual de la Tarea 3"
  (`listar_formas(pagina, tamano_minimo=15)`).
- **Pruebas** (en `tests/test_objetos.py` y `tests/test_main_mover.py`):
  banner con forma chica adentro y texto blanco encima: mover las dos
  en ambos órdenes deja las dos; mover solo la chica la deja visible
  (pixel naranja); mover solo el banner deja el texto visible (pixeles
  blancos en el área del texto); `mover_objetos` con un objeto no
  movible lanza `ValueError` sin cambiar la página;
  `listar_formas(pagina)` sin parámetro devuelve lo mismo que antes y
  con `tamano_minimo=0` incluye una forma de 8 × 8 pt; Ctrl + arrastrar
  toma una forma chica; el aviso de imágenes dice "perdera".
- 👁️ **Validación visual** con la ficha CTNW-500W.

### Tarea 4c ✅ — Ajustes tras la validación visual con la ficha real (2026-12-07)

La validación de Diego con la ficha CTNW-500W (1 imagen con
transparencia, banner de un solo rectángulo, logo y lema en figuras)
mostró recuadros verdes fantasma al mover la imagen varias veces,
"cuadros blancos" sobre el banner movido y el aviso "Otra imagen se
encima" con una sola imagen en la página. Se reprodujo corriendo
`EditorPDF` completo con esa ficha.

⚠️ **Trampa 4 — el rectángulo pedido no es el real:** después de
`insert_image(rect, ...)` la imagen queda en un rectángulo que difiere
del pedido en fracciones mínimas (medido: 0.00007 pt). La selección
guarda el rectángulo PEDIDO, así que en el siguiente movimiento la
redacción no cubre por completo la imagen real: `PDF_REDACT_IMAGE_PIXELS`
no la quita, la vuelve a guardar con los pixeles tapados en BLANCO
(un `xref` nuevo) y queda un fantasma blanco y opaco que tapa lo que
tiene detrás (por eso el banner se veía con cuadros blancos). Además
`imagenes_encimadas` no reconoce a la propia imagen (compara con `==`) y
la cuenta como "otra".

**Solución comprobada** (con la ficha real: 3 movimientos seguidos de la
imagen dejan 1 sola imagen; 3 movimientos del banner lo dejan azul y
visible; Ctrl + arrastrar sobre "Ilumina ahorrando" toma 13 figuras y
Supr las borra):

- En `app/objetos.py`:
  - `casi_igual(a, b, tolerancia=1.0)`: dos rectángulos son "el mismo"
    si cada coordenada difiere a lo más `tolerancia` puntos.
  - `bbox_real(pagina, objeto)`: busca en la página (pedida de nuevo)
    la colocación real del objeto: para imagen, la de su mismo `xref`
    que sea `casi_igual` a `objeto["bbox"]`; para forma, la de
    `listar_formas(pagina, tamano_minimo=0)` que sea `casi_igual`. Si no
    encuentra, devuelve `objeto["bbox"]`.
  - `borrar_objeto` redacta con `bbox_real(...)` **más medio punto de
    margen** por cada lado (`+ (-0.5, -0.5, 0.5, 0.5)`), para imágenes y
    formas.
  - `imagenes_encimadas` reconoce a la propia imagen con `casi_igual`
    (mismo `xref`) en lugar de `==`.
- En `app/main.py`, `terminar_arrastre`: después de mover, cada objeto
  de la selección toma su `bbox` con `objetos.bbox_real(...)` de la
  página pedida de nuevo (no el rectángulo pedido), para que el contorno
  punteado y el siguiente movimiento usen la posición real.
- **Pruebas** (`tests/test_objetos.py`), sin usar la ficha de Tecnoled
  (no se sube al repo): una imagen PNG con transparencia cuyo diccionario
  se pasa con el `bbox` encogido 0.0001 pt por cada lado (simula la
  trampa 4). Con ese diccionario: `imagenes_encimadas` da 0, y
  `mover_objeto` deja **una sola** imagen en la página (con el código
  anterior quedaban 2 y daba 1). Lo mismo para una forma: mover con el
  `bbox` encogido deja una sola forma de ese color. Y mover una imagen 3
  veces seguidas, usando cada vez el diccionario que queda en la
  selección, deja 1 imagen.
- 👁️ **Validación visual** con la ficha CTNW-500W: mover el reflector
  3 o 4 veces (sin fantasmas ni aviso), mover el banner (azul, sin
  cuadros blancos), Ctrl + arrastrar sobre "Ilumina ahorrando" y Supr.

**Limitación que se queda (ya estaba en el diseño):** al mover el
banner, el texto "CTNW-500W" no se mueve con él porque es texto, no
figura.

### Tarea 5 ✅ — Documentación

- `README.md`, `ROADMAP.md` y `BITACORA.md`; marcar este diseño como
  completado; ayuda de la barra de estado al elegir "Editar contenido"
  con los atajos (clic, Ctrl + clic, Ctrl + arrastrar, Supr, doble clic).
- Limitaciones: el texto no se mueve con la forma; formas no simples e
  imágenes giradas solo se borran; borrar una forma borra los dibujos
  completamente dentro de ella (con aviso); una imagen encimada pierde
  la franja encimada (con aviso).

## 📝 Prompt para cada tarea

Abrir OpenCode en `/home/endoralex/Documentos/Proyectos/github/mi_adobe_editor`,
empezar con `/new`, modo **Build** (`Shift+Tab`), y pegar cambiando el
número:

```
Lee AGENTS.md y DISENO_SELECCIONAR_OBJETOS.md. Haz SOLO la Tarea N, siguiendo el
diseño al pie de la letra. Usa nombres completos de enums de Qt en el
código nuevo. Al terminar corre pyright y pytest, agrega la entrada de la
sesión en BITACORA.md (fecha con date +%F), y dame un resumen de cada
archivo creado o modificado con números de línea. No preguntes si sigues.
```
