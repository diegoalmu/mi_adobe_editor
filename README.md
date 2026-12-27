# Mi-Adobe-PDF 📄

Editor de PDF propio, gratuito y de código abierto, creado como alternativa personal a:
- Adobe Acrobat Pro DC
- PDNob
- Wondershare PDF
- PDF-XChange

## 🎯 Objetivo del proyecto

Construir, paso a paso y documentando todo el proceso (para portafolio y evidencia académica),
un programa de escritorio (Windows y Linux) capaz de:

- [x] Abrir y visualizar PDFs (zoom, scroll continuo tipo Adobe)
- [x] Editar texto que YA EXISTE en el PDF (edición tipo Word en línea: doble clic sobre el
  párrafo → cuadro editable con barra de formato; ver [DISENO_EDITOR_TEXTO.md](DISENO_EDITOR_TEXTO.md))
- [x] Agregar texto nuevo, formas, y firma por imagen
- [x] Resaltar, subrayar, tachar
- [x] Deshacer y Rehacer (Ctrl+Z / Ctrl+Y, menú Editar, hasta 20 pasos)
- [x] Seleccionar, mover, redimensionar y borrar imágenes y formas con el ratón (ver
  [DISENO_SELECCIONAR_OBJETOS.md](DISENO_SELECCIONAR_OBJETOS.md))
- [x] Seleccionar, mover, redimensionar y borrar párrafos de texto conservando su
  fuente original (ver [DISENO_MOVER_TEXTO.md](DISENO_MOVER_TEXTO.md))
- [x] Comentar (notas tipo "sticky note"; ver [DISENO_NOTAS.md](DISENO_NOTAS.md))
- [x] Sellos de texto ("APROBADO", "PAGADO"…) y de imagen (ver [DISENO_SELLOS.md](DISENO_SELLOS.md))
- [x] Unir, dividir, reordenar (arrastrar o botones), rotar y eliminar páginas
- [x] Rellenar los campos de formulario que ya trae el PDF (ver
  [DISENO_FORMULARIOS.md](DISENO_FORMULARIOS.md))
- [x] Crear campos de formulario nuevos (texto, casilla, firma) (ver
  [DISENO_CREAR_CAMPOS.md](DISENO_CREAR_CAMPOS.md))
- [x] Exportar PDF a imágenes
- [x] Convertir PDF → Word (.docx)
- [x] Exportar las tablas del PDF a Excel (.xlsx) (ver [DISENO_EXCEL.md](DISENO_EXCEL.md))
- [x] Crear un PDF desde imágenes o desde Word (ver [DISENO_CONVERTIR_A_PDF.md](DISENO_CONVERTIR_A_PDF.md))
- [x] OCR (convertir PDFs escaneados en texto editable/buscable)
- [x] Redactar información sensible de forma permanente (ver [DISENO_REDACCION.md](DISENO_REDACCION.md))
- [x] Firmar digitalmente con certificado: e.firma del SAT (`.cer` + `.key`) o `.p12` / `.pfx` (ver [DISENO_FIRMA_CERTIFICADO.md](DISENO_FIRMA_CERTIFICADO.md))
- [x] Comprimir y optimizar el tamaño del archivo
- [x] Proteger con contraseña / quitar contraseña

### 📍 Estado actual (diciembre 2026)

Fases 1 a 4 del [ROADMAP](ROADMAP.md) completadas y funcionando (visor, anotaciones,
gestión de páginas y edición de contenido real), más la **Fase 5 completa (formularios)**:
la **parte 1: llenar los campos de formulario que ya trae el PDF** (plan
[DISENO_FORMULARIOS.md](DISENO_FORMULARIOS.md), Tareas 1–5): al abrir un PDF con
campos se muestra el panel lateral **"Campos del formulario"** con un control por
tipo de campo (cuadro de texto, casilla, botones de opción y lista desplegable),
cada cambio se escribe en el PDF con su paso de Deshacer/Rehacer y un clic sobre
un campo de la página lo identifica en el panel; y la **parte 2: crear campos de
formulario nuevos** (plan [DISENO_CREAR_CAMPOS.md](DISENO_CREAR_CAMPOS.md),
Tareas 1–4): tres herramientas nuevas en el desplegable **Herramienta** ("Crear
campo de texto", "Crear casilla" y "Crear campo de firma") con las que se arrastra
un cuadro sobre la página de un PDF plano (o se da un clic para el tamaño
estándar), se pone el nombre en la ventana "Nuevo campo" y el campo queda en la
página con borde gris y sin relleno, seleccionado en el panel, con su paso de
Deshacer/Rehacer y funcionando en cualquier visor al guardar. La **edición de texto tipo Word**
está terminada y validada (plan [DISENO_EDITOR_TEXTO.md](DISENO_EDITOR_TEXTO.md),
Tareas 0–6): doble clic sobre un párrafo → cuadro editable en línea con barra de formato
(tipografía, tamaño, negrita/cursiva/subrayado, color), sin abrir ventanas. También
está terminado el **Deshacer y Rehacer** (plan [DISENO_DESHACER.md](DISENO_DESHACER.md),
Tareas 1–4): menú Editar con Ctrl+Z / Ctrl+Y, que muestra qué se va a deshacer
("Deshacer: Rotar página") y registra cada cambio real del documento. Y está
terminado **seleccionar objetos** (plan
[DISENO_SELECCIONAR_OBJETOS.md](DISENO_SELECCIONAR_OBJETOS.md), Tareas 1–5): con
"Editar contenido", las imágenes y las formas de color se seleccionan con clic,
Ctrl + clic o Ctrl + arrastrar, se mueven arrastrando, cambian de tamaño con sus
8 cuadritos y se borran con Supr, cada cosa en un solo paso de `Ctrl+Z`. Y está
terminado **mover texto** (plan [DISENO_MOVER_TEXTO.md](DISENO_MOVER_TEXTO.md),
Tareas 1–4): los párrafos de texto se seleccionan, se mueven (solos o junto con su
banner), cambian de ancho y se borran igual que las imágenes, conservando la fuente
que trae el PDF; el editor de texto ahora se abre con doble clic. También están
las **notas** (plan [DISENO_NOTAS.md](DISENO_NOTAS.md), Tareas 1–3): con la
herramienta "Nota (comentario)" un clic pone una nota amarilla, un clic sobre
ella cambia su texto y al pasar el ratón se lee. Y los **sellos** (plan
[DISENO_SELLOS.md](DISENO_SELLOS.md), Tareas 1–3): "Sello de texto" (APROBADO,
PAGADO… o un texto propio) y "Sello de imagen" (un PNG o JPG), que otros visores
reconocen como sellos. También se pueden **exportar las tablas a Excel** (plan
[DISENO_EXCEL.md](DISENO_EXCEL.md), Tareas 1–3): Archivo → "Exportar tablas a Excel
(.xlsx)..." guarda cada tabla del PDF en su propia hoja, con los números y el dinero
como números para poder sumarlos. Y se puede **crear un PDF desde imágenes o desde
Word** (plan [DISENO_CONVERTIR_A_PDF.md](DISENO_CONVERTIR_A_PDF.md), Tareas 1–3):
Archivo → "Crear PDF desde imagenes..." pone cada imagen en su página tamaño carta y
"Crear PDF desde Word..." convierte con LibreOffice (opcional, ver
[INSTALACION_LINUX.md](INSTALACION_LINUX.md)); el PDF nuevo se abre en el editor. Y está la **redacción permanente** (plan
[DISENO_REDACCION.md](DISENO_REDACCION.md), Tareas 1–3): se marca lo que hay que
borrar (con la herramienta "Marcar para redactar" o buscando un texto en todo el
documento) y "Aplicar redacciones" lo quita de verdad, dejando un cuadro negro. Y
la **firma digital con certificado** (plan
[DISENO_FIRMA_CERTIFICADO.md](DISENO_FIRMA_CERTIFICADO.md), Tareas 1–3): con la
e.firma del SAT o un `.p12` se firma el PDF con un recuadro visible y se guarda en
un archivo nuevo. El
programa ya está **empaquetado
y probado como aplicación de escritorio en Linux** (ver [EMPAQUETADO.md](EMPAQUETADO.md)).

#### ↩️ Limitaciones conocidas del Deshacer/Rehacer

1. Máximo **20 pasos** y **300 MB** en total entre las copias en memoria; si se
   pasa, se descartan los pasos más antiguos.
2. Queda **deshabilitado** en PDFs con contraseña (de usuario o de permisos):
   las copias en memoria se guardarían sin cifrar y al guardar se perdería la
   contraseña del archivo.

#### 🖱️ Cómo seleccionar objetos (herramienta "Editar contenido")

| Acción | Resultado |
|---|---|
| Clic sobre un párrafo (AZUL), una imagen (VERDE) o una forma (NARANJA) | Lo selecciona: contorno punteado y, si se puede mover, 8 cuadritos (sobre un banner con título se elige el título) |
| Ctrl + clic | Agrega o quita un objeto de la selección |
| Ctrl + arrastrar | Selecciona lo que quede completamente dentro del recuadro (también párrafos y figuras chicas sin recuadro naranja): así se toma un banner con su título |
| Arrastrar un objeto seleccionado | Mueve toda la selección |
| Jalar un cuadrito | Cambia el tamaño: las esquinas conservan la proporción, los lados estiran. En un párrafo cambia el cuadro y el texto se reacomoda; el tamaño de letra no cambia |
| Supr | Borra la selección |
| Doble clic | En un párrafo, el editor de texto en línea; en una imagen, menú Reemplazar/Eliminar; en una forma, cambio de color |
| Esc o clic en vacío | Quita la selección |

#### 🖱️ Limitaciones conocidas de seleccionar objetos

1. **El texto no se mueve solo con la forma:** para mover un banner con su título
   hay que seleccionar los dos (Ctrl + arrastrar o Ctrl + clic).
2. **Formas que no son un rectángulo simple** (letras de un logo, curvas, figuras
   compuestas) e **imágenes giradas** solo se seleccionan y se borran; no se mueven
   ni cambian de tamaño.
3. **Borrar o mover una forma borra los dibujos que están completamente dentro de
   ella**; el programa avisa antes y pregunta si se continúa.
4. **Una imagen encimada con otra pierde la franja encimada** al borrar o mover
   la otra; también se avisa antes.

#### 🔤 Limitaciones conocidas de mover texto

1. **La fuente incrustada suele traer solo las letras que usa el documento:**
   para mover el mismo texto alcanza siempre. Si una fuente no se puede sacar del
   PDF, el texto se escribe con una letra sin remates y la barra de estado avisa
   "No se pudo conservar la fuente original de este texto".
2. **El texto girado o vertical** se selecciona y se borra, pero no se mueve.
3. **Las figuras con forma de letra** (por ejemplo "Ilumina ahorrando" o un logo)
   no son texto: siguen siendo formas.
4. Al mover, el **espacio entre renglones** lo pone el programa y puede quedar un
   poco más junto que en el original.
5. Si el texto no cabe en el cuadro nuevo, la barra de estado dice "El texto no
   cabe en ese tamaño" y no se cambia nada.

#### 🗒️ Cómo usar las notas (herramienta "Nota (comentario)")

| Acción | Resultado |
|---|---|
| Clic en un lugar vacío | Abre una ventana para escribir la nota (varios renglones); al aceptar queda el ícono amarillo |
| Clic sobre una nota | Abre su texto para corregirlo; si lo dejas vacío y aceptas, la nota se borra |
| Pasar el ratón sobre una nota (cualquier herramienta) | Muestra su texto en un globo |
| `Ctrl+Z` | Deshace la nota agregada, cambiada o borrada (un paso cada una) |

Las notas son anotaciones estándar de PDF: Acrobat, Chrome y Edge las muestran
igual.

#### 🗒️ Limitaciones conocidas de las notas

1. No se mueven arrastrándolas ni se cambia su color o su ícono.
2. No guardan autor ni fecha visibles, y no hay respuestas ni lista de notas.

#### 🔖 Cómo usar los sellos (herramientas "Sello de texto" y "Sello de imagen")

| Acción | Resultado |
|---|---|
| Clic con "Sello de texto" | Elige APROBADO, PAGADO, RECIBIDO (verde), REVISADO, BORRADOR (azul), CONFIDENCIAL, URGENTE, CANCELADO (rojo) o escribe otro (sale en rojo); queda de 36 pt de alto, centrado en el clic |
| Clic con "Sello de imagen" | Elige un PNG o JPG; queda de 120 pt de ancho, centrado en el clic, con su proporción y su transparencia |
| Arrastrar un cuadro | El sello toma el tamaño más grande que cabe en el cuadro, sin deformarse |
| Clic sobre un sello (con cualquiera de las dos) | Pregunta "¿Borrar este sello?" |
| `Ctrl+Z` | Deshace el sello puesto o borrado (un paso cada uno) |

Los sellos tienen fondo transparente y son sellos estándar de PDF: en Acrobat se
pueden mover y seleccionar.

#### 🔖 Limitaciones conocidas de los sellos

1. Dentro de este editor un sello ya puesto no se mueve, no cambia de tamaño ni
   se gira (se borra y se vuelve a poner).
2. No ponen la fecha solos: si la quieres, escríbela como texto propio.
3. El sello de imagen pide el archivo cada vez.

#### 📊 Limitaciones conocidas de exportar tablas a Excel

1. Solo se reconocen tablas con **texto real**: un PDF escaneado necesita primero
   Archivo → Hacer PDF buscable (OCR).
2. Las tablas **sin ninguna línea** (solo texto alineado) pueden no reconocerse.
3. Las **celdas combinadas** quedan como celdas vacías junto a la que tiene el texto.
4. Se convierten a número los números, el dinero ("$1,234.50") y los porcentajes
   ("15%"); las claves ("CTNW-500W"), las fechas y los números con ceros a la
   izquierda ("007") quedan como texto.

#### 📄 Limitaciones conocidas de crear un PDF

1. Cada imagen va en una página **tamaño carta** con media pulgada de margen
   (vertical u horizontal según la imagen); no se elige otro tamaño.
2. Las imágenes se ordenan **por nombre de archivo**.
3. Word a PDF necesita **LibreOffice** instalado; el resultado puede variar un poco
   respecto a Microsoft Word si el documento usa fuentes que LibreOffice no tiene.
4. Siempre se crea un PDF **nuevo**: para agregar imágenes al PDF abierto, usa
   "Unir PDFs".

#### ⬛ Cómo redactar (borrar datos de verdad)

| Acción | Resultado |
|---|---|
| Herramienta "Marcar para redactar" + arrastrar | Marca el cuadro en rojo (todavía no borra nada) |
| Clic sobre una marca (misma herramienta) | Quita la marca |
| Herramientas → "Buscar texto para redactar..." | Marca todas las apariciones de un texto en todas las páginas |
| Herramientas → "Aplicar redacciones..." | Pregunta y borra de verdad lo marcado: texto, imagen y dibujos debajo; queda un cuadro negro |
| Guardar con marcas sin aplicar | Pregunta si se aplican antes (el texto marcado todavía se puede copiar) |

A diferencia de "Tachar" (solo una raya encima), lo redactado ya no está en el
archivo guardado. `Ctrl+Z` lo regresa mientras el documento siga abierto.

#### ⬛ Limitaciones conocidas de la redacción

1. Una letra que el cuadro corta a la mitad también se borra; para textos exactos
   conviene "Buscar texto para redactar".
2. No limpia los metadatos del PDF (autor, título), ni datos ocultos o adjuntos.
3. El cuadro siempre es negro y sin texto encima.

#### 🔏 Cómo firmar con certificado (e.firma o .p12)

| Acción | Resultado |
|---|---|
| Herramienta "Firmar con certificado" + clic | Recuadro de firma de 200 × 60 pt centrado en el clic |
| Herramienta "Firmar con certificado" + arrastrar | Recuadro de firma del tamaño arrastrado |
| Ventana "Firmar con certificado" | Elegir e.firma (`.cer` + `.key`) o `.p12` / `.pfx`, contraseña y motivo opcional |
| Botón "Firmar" | Revisa contraseña, que el `.cer` y el `.key` sean pareja y que el certificado esté vigente; pide dónde guardar el PDF firmado (archivo nuevo) y lo abre |
| Guardar un PDF que ya está firmado | Pregunta antes, porque cualquier cambio guardado invalida la firma |

El recuadro dice "Firmado digitalmente por: NOMBRE, RFC y fecha". La contraseña y
las rutas de los archivos no se guardan en ningún lado.

#### 🔏 Limitaciones conocidas de la firma con certificado

1. Sin sello de tiempo de un servidor (TSA) ni firma de larga duración (LTV).
2. El editor no dice si el certificado es "de confianza" (emitido por el SAT u otra
   autoridad): eso lo muestra Acrobat al abrir el PDF firmado.
3. Cualquier cambio guardado después de firmar invalida la firma: hay que firmar al
   final.
4. En páginas giradas el recuadro puede no quedar donde se arrastró.

#### ✏️ Limitaciones conocidas de la edición de texto

1. El texto no empuja a los párrafos de abajo; si no cabe en el espacio libre, el
   programa avisa y el usuario reduce la letra o divide el texto.
2. El espacio libre para crecer solo considera texto debajo del párrafo, no imágenes
   ni dibujos.
3. Guardar, cerrar o cambiar el zoom con una edición abierta la descarta.
4. La fuente original del PDF no se conserva; se usa una de las 5 tipografías de la
   lista (Arial, Times New Roman, Calibri, Verdana, Courier New).

#### 📝 Limitaciones conocidas de los formularios

1. **Campos que se pueden crear:** solo texto, casilla y firma (no botones de opción
   ni listas desplegables).
2. **Los campos creados se ven con borde gris y sin relleno:** el fondo del campo es
   transparente y se ve lo que hay debajo (líneas, cuadros o textos del documento).
3. **No se mueven ni se renombran** una vez creados: si quedó mal, se deshace con
   `Ctrl+Z` y se vuelve a crear.
4. **Firmas:** el "campo de firma" creado queda vacío para firmarlo en otro
   programa; para firmar con certificado en este programa se usa la herramienta
   "Firmar con certificado", que crea su propio recuadro.
5. **Sin formato, validación ni cálculos:** no hay "solo números", fechas ni totales
   automáticos (eso requeriría JavaScript del PDF, que no se ejecuta).
6. **Formularios XFA** (formato viejo de Adobe LiveCycle): si el PDF solo tiene
   campos XFA, el programa avisa que no se puede llenar con él.
7. **No se aplana el formulario**: al guardar, los campos siguen siendo campos y
   se pueden seguir llenando en otro visor (Edge, Chrome, Acrobat).

Pendientes: generar el `.exe` de
Windows, ícono propio y la documentación final de portafolio (Fase 9).

## 🛠️ Tecnología usada

| Necesidad | Herramienta | Por qué |
|---|---|---|
| Lenguaje | Python 3.11+ | Fácil de aprender, enorme ecosistema para PDFs |
| Interfaz gráfica | PySide6 (Qt) | Gratis, profesional, funciona igual en Windows y Linux |
| Motor de PDF | PyMuPDF (fitz) | El motor más completo y rápido, gratis, usado en editores comerciales |
| OCR | ocrmypdf + Tesseract | Motor de OCR gratuito; le agrega capa de texto invisible a PDFs escaneados |
| Conversión a Word | pdf2docx | Convierte PDF a .docx conservando formato |

## 📂 Estructura del proyecto

```
mi_adobe_editor/
├── app/                      # Código fuente del programa (hoy todo en main.py)
├── README.md                 # Esta página
├── ROADMAP.md                # Plan de desarrollo por fases
├── BITACORA.md               # Registro sesión por sesión de todo lo que hacemos
├── INSTALACION_WINDOWS.md    # Instalación paso a paso en Windows
├── INSTALACION_LINUX.md      # Instalación paso a paso en Linux
├── GITHUB_DESKTOP.md         # Cómo publicar el proyecto con GitHub Desktop
├── EMPAQUETADO.md            # Cómo generar el ejecutable independiente (sin Python)
├── LICENSE                   # Licencia AGPL-3.0
└── requirements.txt          # Librerías necesarias
```

> Nota 1: toda la documentación vive en archivos `.md` sueltos en la raíz del
> proyecto (no en subcarpetas), para poder navegarlos y editarlos fácilmente
> desde Obsidian o directo en GitHub.
>
> Nota 2: todavía **no existen** las carpetas `assets/` (íconos) ni `tests/`
> (pruebas). Son parte del plan (ícono propio en la Fase 8, pruebas y pulido
> en la Fase 9 del [ROADMAP](ROADMAP.md)).

## 🚀 Instalación rápida

Ver instrucciones completas paso a paso en:
- [INSTALACION_WINDOWS.md](INSTALACION_WINDOWS.md)
- [INSTALACION_LINUX.md](INSTALACION_LINUX.md)
- [GITHUB_DESKTOP.md](GITHUB_DESKTOP.md) — cómo publicar el proyecto en GitHub usando GitHub Desktop
- [EMPAQUETADO.md](EMPAQUETADO.md) — cómo generar el ejecutable independiente (Linux y Windows) con PyInstaller

## 📅 Bitácora de avance

Todo el progreso, fecha por fecha, se documenta en [BITACORA.md](BITACORA.md)
(útil para portafolio de trabajo y evidencia de proyecto escolar).

## 🗺️ Plan de desarrollo por fases

Ver [ROADMAP.md](ROADMAP.md)

## 📄Licencia

Copyright (C) 2026 Diego Alvarez

Este programa se distribuye bajo la licencia **GNU Affero General Public License v3.0** (AGPL-3.0). Ver el archivo [LICENSE](LICENSE).

Se eligió AGPL-3.0 porque el proyecto usa [PyMuPDF](https://pymupdf.readthedocs.io/), que también se distribuye bajo AGPL-3.0.
