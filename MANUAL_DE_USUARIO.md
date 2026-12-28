# 📖 Manual de usuario — Mi-Adobe-PDF

Cómo usar cada función del editor. Para instalarlo, ver
[INSTALACION_WINDOWS.md](INSTALACION_WINDOWS.md) o
[INSTALACION_LINUX.md](INSTALACION_LINUX.md).

> 📸 Las marcas `<!-- captura: ... -->` indican dónde irá una captura de
> pantalla (pendiente, ver `DISENO_PORTAFOLIO.md`).

## Contenido

1. [Primeros pasos](#1-primeros-pasos)
2. [La ventana](#2-la-ventana)
3. [Menús](#3-menús)
4. [Herramientas del desplegable](#4-herramientas-del-desplegable)
5. [Editar contenido: texto, imágenes y formas](#5-editar-contenido-texto-imágenes-y-formas)
6. [Notas y sellos](#6-notas-y-sellos)
7. [Formularios](#7-formularios)
8. [Redacción permanente](#8-redacción-permanente)
9. [Firma con certificado](#9-firma-con-certificado)
10. [Exportar y convertir](#10-exportar-y-convertir)
11. [Deshacer, rehacer y atajos de teclado](#11-deshacer-rehacer-y-atajos-de-teclado)

## 1. Primeros pasos

1. Abre el programa (en Windows con `mi_adobe_editor.exe` o `iniciar.bat`; en
   Linux con el lanzador del menú o `./iniciar.sh`).
2. **Archivo → Abrir PDF...** y elige el archivo. Si tiene contraseña, el
   programa la pide.
3. Elige una herramienta en el desplegable **Herramienta** de la barra de
   arriba. La barra de estado (abajo) explica qué hace cada una.
4. Trabaja sobre la página: arrastra un cuadro o da un clic, según la
   herramienta.
5. **Archivo → Guardar** sobrescribe el archivo; **Guardar como...** crea
   uno nuevo.

<!-- captura: ventana principal con un PDF abierto -->

## 2. La ventana

| Parte | Para qué sirve |
|---|---|
| Barra de menús | Archivo, Editar, Paginas, Herramientas, Seguridad y Formularios |
| "Pagina N de M" | Página que estás viendo; cambia sola al desplazarte |
| Zoom - / Zoom + | Achica o agranda la vista |
| Herramienta | Qué pasa cuando das clic o arrastras sobre la página |
| Páginas | Todas en una sola columna, con desplazamiento continuo (como Adobe) |
| Panel "Campos del formulario" | Aparece a la derecha solo si el PDF trae campos |
| Barra de estado | Ayuda de la herramienta activa y avisos ("Guardado", "Sello agregado"...) |

## 3. Menús

| Menú | Opción | Qué hace |
|---|---|---|
| Archivo | Abrir PDF... | Abre un PDF (pide la contraseña si tiene) |
| Archivo | Crear PDF desde imagenes... | Un PDF nuevo con una imagen por página (ver sección 10) |
| Archivo | Crear PDF desde Word... | Convierte un `.docx`, `.doc`, `.odt` o `.rtf` con LibreOffice |
| Archivo | Guardar / Guardar como... | Guarda los cambios |
| Archivo | Convertir a Word (.docx)... | Guarda el PDF como documento de Word |
| Archivo | Exportar tablas a Excel (.xlsx)... | Cada tabla del PDF en su propia hoja |
| Archivo | Hacer PDF buscable (OCR)... | A un PDF escaneado le agrega texto que se puede buscar y copiar |
| Archivo | Cerrar documento / Salir del programa | Cierra (pregunta antes) |
| Editar | Deshacer / Rehacer | `Ctrl+Z` / `Ctrl+Y`, hasta 20 pasos |
| Paginas | Rotar / Eliminar página actual | Gira 90° o borra la página que estás viendo |
| Paginas | Insertar pagina en blanco | Agrega una página vacía después de la actual |
| Paginas | Reordenar paginas... | Arrastra las páginas o usa los botones para cambiar el orden |
| Herramientas | Unir PDFs... | Elige 2 o más PDFs en el orden en que se unen y guarda el resultado |
| Herramientas | Dividir PDF... | Guarda cada página como un PDF aparte en una carpeta |
| Herramientas | Exportar a imagenes... | Guarda cada página como imagen en una carpeta |
| Herramientas | Comprimir PDF... | Guarda una copia más ligera |
| Herramientas | Buscar texto para redactar... / Aplicar redacciones... | Ver sección 8 |
| Herramientas | Cargar imagen de firma... | Elige el PNG/JPG para la herramienta "Firma (imagen)" |
| Seguridad | Agregar contrasena... / Quitar contrasena... | Guarda una copia protegida (AES-256) o sin contraseña |
| Formularios | Mostrar campos | Muestra u oculta el panel de campos |

## 4. Herramientas del desplegable

| Herramienta | Cómo se usa |
|---|---|
| Ninguna (solo ver) | Solo lectura; un clic sobre un campo lo marca en el panel |
| Resaltar / Subrayar / Tachar | Arrastra sobre el texto |
| Marcar para redactar | Ver sección 8 |
| Texto libre | Arrastra un cuadro y escribe el texto |
| Nota (comentario) | Ver sección 6 |
| Sello de texto / Sello de imagen | Ver sección 6 |
| Rectangulo / Linea / Circulo | Arrastra para dibujar |
| Firma (imagen) | Carga antes tu firma (Herramientas → Cargar imagen de firma...) y arrastra un cuadro |
| Firmar con certificado | Ver sección 9 |
| Crear campo de texto / Crear casilla / Crear campo de firma | Ver sección 7 |
| Editar contenido (texto e imagenes) | Ver sección 5 |

## 5. Editar contenido: texto, imágenes y formas

Con la herramienta **"Editar contenido (texto e imagenes)"** los párrafos se
marcan en AZUL, las imágenes en VERDE y las formas en NARANJA.

<!-- captura: herramienta Editar contenido con un párrafo seleccionado -->

### 🖱️ Cómo seleccionar objetos (herramienta "Editar contenido")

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

**Editar el texto de un párrafo:** doble clic sobre él abre un cuadro editable
en la misma página, con barra de formato (tipografía, tamaño, negrita, cursiva,
subrayado y color). **Aceptar** (o `Ctrl+Enter`) lo escribe en el PDF;
**Cancelar** (o `Esc`) lo deja como estaba.

### ✏️ Limitaciones conocidas de la edición de texto

1. El texto no empuja a los párrafos de abajo; si no cabe en el espacio libre, el
   programa avisa y el usuario reduce la letra o divide el texto.
2. El espacio libre para crecer solo considera texto debajo del párrafo, no imágenes
   ni dibujos.
3. Guardar, cerrar o cambiar el zoom con una edición abierta la descarta.
4. La fuente original del PDF no se conserva; se usa una de las 5 tipografías de la
   lista (Arial, Times New Roman, Calibri, Verdana, Courier New).

### 🖱️ Limitaciones conocidas de seleccionar objetos

1. **El texto no se mueve solo con la forma:** para mover un banner con su título
   hay que seleccionar los dos (Ctrl + arrastrar o Ctrl + clic).
2. **Formas que no son un rectángulo simple** (letras de un logo, curvas, figuras
   compuestas) e **imágenes giradas** solo se seleccionan y se borran; no se mueven
   ni cambian de tamaño.
3. **Borrar o mover una forma borra los dibujos que están completamente dentro de
   ella**; el programa avisa antes y pregunta si se continúa.
4. **Una imagen encimada con otra pierde la franja encimada** al borrar o mover
   la otra; también se avisa antes.

### 🔤 Limitaciones conocidas de mover texto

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

## 6. Notas y sellos

### 🗒️ Cómo usar las notas (herramienta "Nota (comentario)")

| Acción | Resultado |
|---|---|
| Clic en un lugar vacío | Abre una ventana para escribir la nota (varios renglones); al aceptar queda el ícono amarillo |
| Clic sobre una nota | Abre su texto para corregirlo; si lo dejas vacío y aceptas, la nota se borra |
| Pasar el ratón sobre una nota (cualquier herramienta) | Muestra su texto en un globo |
| `Ctrl+Z` | Deshace la nota agregada, cambiada o borrada (un paso cada una) |

Las notas son anotaciones estándar de PDF: Acrobat, Chrome y Edge las muestran
igual.

### 🗒️ Limitaciones conocidas de las notas

1. No se mueven arrastrándolas ni se cambia su color o su ícono.
2. No guardan autor ni fecha visibles, y no hay respuestas ni lista de notas.

### 🔖 Cómo usar los sellos (herramientas "Sello de texto" y "Sello de imagen")

| Acción | Resultado |
|---|---|
| Clic con "Sello de texto" | Elige APROBADO, PAGADO, RECIBIDO (verde), REVISADO, BORRADOR (azul), CONFIDENCIAL, URGENTE, CANCELADO (rojo) o escribe otro (sale en rojo); queda de 36 pt de alto, centrado en el clic |
| Clic con "Sello de imagen" | Elige un PNG o JPG; queda de 120 pt de ancho, centrado en el clic, con su proporción y su transparencia |
| Arrastrar un cuadro | El sello toma el tamaño más grande que cabe en el cuadro, sin deformarse |
| Clic sobre un sello (con cualquiera de las dos) | Pregunta "¿Borrar este sello?" |
| `Ctrl+Z` | Deshace el sello puesto o borrado (un paso cada uno) |

Los sellos tienen fondo transparente y son sellos estándar de PDF: en Acrobat se
pueden mover y seleccionar.

### 🔖 Limitaciones conocidas de los sellos

1. Dentro de este editor un sello ya puesto no se mueve, no cambia de tamaño ni
   se gira (se borra y se vuelve a poner).
2. No ponen la fecha solos: si la quieres, escríbela como texto propio.
3. El sello de imagen pide el archivo cada vez.

## 7. Formularios

**Llenar un formulario:** al abrir un PDF con campos aparece a la derecha el
panel **"Campos del formulario"**, con un control por campo (cuadro de texto,
casilla, botones de opción o lista). Cada cambio se escribe en el PDF y se
deshace con `Ctrl+Z`. Un clic sobre un campo de la página lo señala en el panel.

**Crear campos nuevos:** con "Crear campo de texto", "Crear casilla" o "Crear
campo de firma", arrastra un cuadro (o da un clic para el tamaño estándar) y
escribe el nombre en la ventana "Nuevo campo".

<!-- captura: panel Campos del formulario -->

### 📝 Limitaciones conocidas de los formularios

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

## 8. Redacción permanente

### ⬛ Cómo redactar (borrar datos de verdad)

| Acción | Resultado |
|---|---|
| Herramienta "Marcar para redactar" + arrastrar | Marca el cuadro en rojo (todavía no borra nada) |
| Clic sobre una marca (misma herramienta) | Quita la marca |
| Herramientas → "Buscar texto para redactar..." | Marca todas las apariciones de un texto en todas las páginas |
| Herramientas → "Aplicar redacciones..." | Pregunta y borra de verdad lo marcado: texto, imagen y dibujos debajo; queda un cuadro negro |
| Guardar con marcas sin aplicar | Pregunta si se aplican antes (el texto marcado todavía se puede copiar) |

A diferencia de "Tachar" (solo una raya encima), lo redactado ya no está en el
archivo guardado. `Ctrl+Z` lo regresa mientras el documento siga abierto.

### ⬛ Limitaciones conocidas de la redacción

1. Una letra que el cuadro corta a la mitad también se borra; para textos exactos
   conviene "Buscar texto para redactar".
2. No limpia los metadatos del PDF (autor, título), ni datos ocultos o adjuntos.
3. El cuadro siempre es negro y sin texto encima.

## 9. Firma con certificado

### 🔏 Cómo firmar con certificado (e.firma o .p12)

| Acción | Resultado |
|---|---|
| Herramienta "Firmar con certificado" + clic | Recuadro de firma de 200 × 60 pt centrado en el clic |
| Herramienta "Firmar con certificado" + arrastrar | Recuadro de firma del tamaño arrastrado |
| Ventana "Firmar con certificado" | Elegir e.firma (`.cer` + `.key`) o `.p12` / `.pfx`, contraseña y motivo opcional |
| Botón "Firmar" | Revisa contraseña, que el `.cer` y el `.key` sean pareja y que el certificado esté vigente; pide dónde guardar el PDF firmado (archivo nuevo) y lo abre |
| Guardar un PDF que ya está firmado | Pregunta antes, porque cualquier cambio guardado invalida la firma |

El recuadro dice "Firmado digitalmente por: NOMBRE, RFC y fecha". La contraseña y
las rutas de los archivos no se guardan en ningún lado.

<!-- captura: ventana Firmar con certificado -->

### 🔏 Limitaciones conocidas de la firma con certificado

1. Sin sello de tiempo de un servidor (TSA) ni firma de larga duración (LTV).
2. El editor no dice si el certificado es "de confianza" (emitido por el SAT u otra
   autoridad): eso lo muestra Acrobat al abrir el PDF firmado.
3. Cualquier cambio guardado después de firmar invalida la firma: hay que firmar al
   final.
4. En páginas giradas el recuadro puede no quedar donde se arrastró.

## 10. Exportar y convertir

- **Word:** Archivo → Convertir a Word (.docx)... (con los cambios que tengas).
- **Excel:** Archivo → Exportar tablas a Excel (.xlsx)...: cada tabla en su
  hoja ("Pág 1 - Tabla 1"), con los números y el dinero como números.
- **OCR:** Archivo → Hacer PDF buscable (OCR)... necesita Tesseract instalado
  (ver las guías de instalación). El `.exe` de Windows ya lo trae incluido.
- **Crear PDF desde imágenes:** cada imagen en una página tamaño carta.
- **Crear PDF desde Word:** necesita LibreOffice; el PDF nuevo se abre sin
  nombre y se guarda con "Guardar como".

### 📊 Limitaciones conocidas de exportar tablas a Excel

1. Solo se reconocen tablas con **texto real**: un PDF escaneado necesita primero
   Archivo → Hacer PDF buscable (OCR).
2. Las tablas **sin ninguna línea** (solo texto alineado) pueden no reconocerse.
3. Las **celdas combinadas** quedan como celdas vacías junto a la que tiene el texto.
4. Se convierten a número los números, el dinero ("$1,234.50") y los porcentajes
   ("15%"); las claves ("CTNW-500W"), las fechas y los números con ceros a la
   izquierda ("007") quedan como texto.

### 📄 Limitaciones conocidas de crear un PDF

1. Cada imagen va en una página **tamaño carta** con media pulgada de margen
   (vertical u horizontal según la imagen); no se elige otro tamaño.
2. Las imágenes se ordenan **por nombre de archivo**.
3. Word a PDF necesita **LibreOffice** instalado; el resultado puede variar un poco
   respecto a Microsoft Word si el documento usa fuentes que LibreOffice no tiene.
4. Siempre se crea un PDF **nuevo**: para agregar imágenes al PDF abierto, usa
   "Unir PDFs".

## 11. Deshacer, rehacer y atajos de teclado

| Tecla | Qué hace |
|---|---|
| `Ctrl+Z` | Deshacer (el menú Editar dice qué se deshace: "Deshacer: Rotar página") |
| `Ctrl+Y` | Rehacer |
| `Supr` | Borra lo seleccionado (herramienta "Editar contenido") |
| `Esc` | Quita la selección; en el editor de texto, cancela |
| `Ctrl+Enter` | En el editor de texto, acepta |
| `Ctrl` + clic / `Ctrl` + arrastrar | Agrega a la selección / selecciona con recuadro |

### ↩️ Limitaciones conocidas del Deshacer/Rehacer

1. Máximo **20 pasos** y **300 MB** en total entre las copias en memoria; si se
   pasa, se descartan los pasos más antiguos.
2. Queda **deshabilitado** en PDFs con contraseña (de usuario o de permisos):
   las copias en memoria se guardarían sin cifrar y al guardar se perdería la
   contraseña del archivo.
