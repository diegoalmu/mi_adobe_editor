# 🗺️ Roadmap — Mi-Adobe-PDF

Cada fase es una entrega funcional. No pasamos a la siguiente hasta que la actual funcione.

## Fase 1 — Visor de PDF ✅ (completado)
- Ventana con menú (Archivo, Editar, Ver)
- Abrir un PDF y mostrarlo en pantalla
- Scroll continuo (se cambió el plan original de botones siguiente/anterior)
- Zoom +/-

## Fase 2 — Anotaciones ✅ (completado, notas y sellos incluidos)
- Resaltar, subrayar, tachar texto
- Agregar texto libre sobre la página
- Dibujar formas (rectángulo, círculo, línea)
- Firma por imagen (se carga un PNG/JPG y se coloca arrastrando un cuadro)
- [x] Notas/comentarios tipo "sticky note" (plan `DISENO_NOTAS.md`, Tareas 1–3):
  herramienta "Nota (comentario)": clic crea, clic sobre una nota cambia su texto
  (vacío = borrar), globo con el texto al pasar el ratón; un paso de Deshacer por
  cambio. Limitaciones: no se mueven ni cambian de color/ícono; sin autor, fecha,
  respuestas ni lista. Falta la validación visual de Diego
- [x] Sellos de texto y de imagen (plan `DISENO_SELLOS.md`, Tareas 1–3): "Sello de
  texto" con 8 sellos en español con color o texto propio, y "Sello de imagen"
  (PNG/JPG); clic = tamaño estándar centrado, cuadro = cabe sin deformarse; clic
  sobre un sello pregunta si se borra; un paso de Deshacer por cambio.
  Limitaciones: no se mueven ni giran dentro del editor; sin fecha automática.
  Falta la validación visual de Diego

## Fase 3 — Edición de páginas ✅ (completado)
- Unir varios PDFs en uno
- Dividir un PDF en varios archivos
- Eliminar y rotar páginas
- Insertar páginas en blanco
- Reordenar páginas (cuadrícula de miniaturas + botones de mover)
- [x] Extraer páginas sueltas → se logra con "Dividir PDF" (guarda una página por archivo)

## Fase 4 — Edición de texto real (la parte difícil) ✅ (completado)
- [x] Detectar bloques de texto existentes (se agrupan en "párrafos" leyendo las líneas reales)
- [x] Editar el contenido de esos bloques (tapar lo viejo con el color de fondo y escribir lo nuevo)
- [x] Edición tipo Word en línea (plan `DISENO_EDITOR_TEXTO.md`, Tareas 0–6): clic sobre
  el párrafo → cuadro editable encima + barra de formato con 5 tipografías, tamaño,
  negrita/cursiva/subrayado y color; el formato se aplica por palabra y el texto se
  escribe con `insert_htmlbox`. La ventana "Editar cuadro de texto" fue eliminada
- [x] Cambiar tamaño y color del texto (ahora desde la barra de formato, no en un diálogo)
- [x] Bonus: también edita **imágenes** (reemplazar/eliminar) y **formas de color** (recuadros de colores: azul = texto, verde = imagen, naranja = forma)
- [x] Seleccionar, mover, redimensionar y borrar imágenes y formas con el ratón (plan
  `DISENO_SELECCIONAR_OBJETOS.md`, Tareas 1–5): clic selecciona, Ctrl + clic agrega
  o quita, Ctrl + arrastrar selecciona con recuadro, arrastrar mueve, los 8
  cuadritos cambian el tamaño, Supr borra, doble clic abre el menú de antes y Esc
  quita la selección; cada cambio es un solo paso de Deshacer. También se corrigió
  "Eliminar imagen", que borraba la imagen de todas las páginas donde se repetía
- [x] Mover, redimensionar y borrar párrafos de texto igual que las imágenes (plan
  `DISENO_MOVER_TEXTO.md`, Tareas 1–4): clic selecciona el párrafo, doble clic abre
  el editor en línea, Ctrl incluye párrafos (banner + título se mueven juntos),
  arrastrar mueve, los cuadritos cambian el ancho y el texto se reacomoda, Supr
  borra; el texto conserva la fuente incrustada del PDF, su tamaño, color, negrita
  y cursiva. Falta la validación visual de Diego con la ficha CTNW-500W
- **Limitaciones conocidas de la edición de texto:**
  1. El texto no empuja a los párrafos de abajo; si no cabe en el espacio libre, el
     programa avisa y el usuario reduce la letra o divide el texto. Funciona mejor
     para cambios cortos: precios, fechas, nombres.
  2. El espacio libre para crecer solo considera texto debajo del párrafo, no
     imágenes ni dibujos.
  3. Guardar, cerrar o cambiar el zoom con una edición abierta la descarta.
  4. La fuente original del PDF no se conserva; se usa una de las 5 tipografías de
     la lista (Arial, Times New Roman, Calibri, Verdana, Courier New).
- **Limitaciones conocidas de seleccionar objetos:**
  1. El texto encima de una forma no se mueve con ella, salvo que se seleccionen
     los dos.
  2. Las formas que no son un rectángulo simple y las imágenes giradas solo se
     seleccionan y se borran (no se mueven ni cambian de tamaño).
  3. Borrar o mover una forma borra los dibujos que están completamente dentro
     de ella (con aviso antes).
  4. Una imagen encimada con otra pierde la franja encimada (con aviso antes).
- **Limitaciones conocidas de mover texto:**
  1. La fuente incrustada suele traer solo las letras que usa el documento (para
     mover el mismo texto alcanza); si no se puede sacar, se usa `sans-serif` y se
     avisa en la barra de estado.
  2. El texto girado o vertical se selecciona y se borra, pero no se mueve.
  3. Las figuras con forma de letra (logo, "Ilumina ahorrando") no son texto.
  4. El espacio entre renglones al mover puede quedar un poco más junto.

## Fase 5 — Formularios ✅ (completada, partes 1 y 2)
- [x] Detectar campos de formulario existentes y rellenarlos (plan `DISENO_FORMULARIOS.md`,
  Tareas 1–5): panel lateral "Campos del formulario" con un control por tipo
  (texto, casilla, opción, lista y firma como texto no editable), escritura en
  el PDF con su paso de Deshacer/Rehacer, selección del campo al hacer clic
  sobre él en la página y aviso si el formulario es solo XFA
- [x] Crear campos de formulario nuevos — texto, casilla y firma (plan
  `DISENO_CREAR_CAMPOS.md`, Tareas 1–4): tres herramientas nuevas en el
  desplegable "Herramienta" ("Crear campo de texto", "Crear casilla" y "Crear
  campo de firma"); se arrastra un cuadro sobre la página (o se da un clic para
  el tamaño estándar), se pone el nombre en la ventana "Nuevo campo" con
  validación, el campo queda con borde gris y sin relleno, seleccionado en el
  panel y con su paso de Deshacer/Rehacer; al guardar funciona en Chrome, Edge
  y Acrobat
- **Limitaciones conocidas de los formularios:**
  1. Solo se crean campos de texto, casilla y firma (no botones de opción ni
     listas desplegables); los campos creados no se mueven, no se cambian de
     tamaño ni se renombran: si quedó mal, se deshace con `Ctrl+Z` y se vuelve
     a crear.
  2. Los campos creados quedan con borde gris y sin relleno: el fondo es
     transparente y se ve lo que hay debajo.
  3. El campo de firma creado queda vacío; para firmar con certificado se usa
     la herramienta "Firmar con certificado" (Fase 7), que crea su propio
     recuadro.
  4. Sin formato, validación ni cálculos: no se ejecuta el JavaScript del
     formulario, así que si en Acrobat un campo calcula un total
     automáticamente, aquí no.
  5. Formularios XFA (formato viejo de Adobe LiveCycle): si el PDF solo tiene
     XFA, el programa avisa que no se puede llenar con él.
  6. No se aplana el formulario: al guardar, los campos siguen siendo campos y
     se pueden seguir llenando en cualquier otro visor.

## Fase 6 — OCR y conversión ✅ (completado)
- [x] OCR de PDFs escaneados (ocrmypdf + Tesseract, español e inglés)
- [x] Exportar PDF a Word (.docx) con `pdf2docx`
- [x] Exportar páginas a imágenes (PNG)
- [x] Exportar las tablas a Excel (.xlsx) (plan `DISENO_EXCEL.md`, Tareas 1–3): Archivo →
  "Exportar tablas a Excel (.xlsx)...", una hoja por tabla ("Pág 1 - Tabla 1"),
  primera fila en negrita, números/dinero/porcentajes como número. Limitaciones:
  solo tablas con texto real (OCR antes si es escaneado); tablas sin líneas pueden
  no verse; celdas combinadas quedan vacías. Falta la validación visual de Diego
- [x] Crear un PDF desde imágenes o desde Word (plan `DISENO_CONVERTIR_A_PDF.md`,
  Tareas 1–3): Archivo → "Crear PDF desde imagenes..." (una página carta por imagen,
  orientación según la imagen, ordenadas por nombre) y "Crear PDF desde Word..."
  (LibreOffice en segundo plano; si falta, avisa cómo instalarlo). El PDF nuevo se
  abre sin nombre. Falta la validación visual de Diego

## Fase 7 — Seguridad ✅
- [x] Poner y quitar contraseña (AES-256)
- [x] Firma por imagen (no criptográfica)
- [x] Redacción permanente (plan `DISENO_REDACCION.md`, Tareas 1–3): herramienta
  "Marcar para redactar", Herramientas → "Buscar texto para redactar..." y
  "Aplicar redacciones..."; aviso al guardar con marcas sin aplicar. Limitaciones:
  una letra cortada por el cuadro también se borra; no limpia metadatos. Falta la
  validación visual de Diego
- [x] Firma digital con certificado (plan `DISENO_FIRMA_CERTIFICADO.md`, Tareas 1–3):
  herramienta "Firmar con certificado" con e.firma del SAT (`.cer` + `.key`) o
  `.p12` / `.pfx` (librería `pyHanko`); revisa contraseña, pareja y vigencia;
  recuadro visible en español; el firmado se guarda como archivo nuevo y guardar
  un PDF firmado pregunta antes. Sin sello de tiempo (TSA) ni LTV. Falta la
  validación visual de Diego con su e.firma real en Acrobat

## Fase 8 — Optimización y pulido ✅ (empaquetado hecho, probado en Linux y Windows)
- [x] Empaquetado con PyInstaller (`--windowed --onedir`), probado y funcionando en Linux sin necesitar Python/venv
- [x] Documentado en `EMPAQUETADO.md`: pasos para Linux Y Windows, ícono/lanzador de escritorio
- [x] Documentado el manejo de Windows Defender/SmartScreen (por qué pasa, cómo desbloquear, por qué usamos `--onedir` en vez de `--onefile`)
- [x] Comprimir PDFs pesados desde el menú Herramientas → "Comprimir PDF..."
- [x] Deshacer y Rehacer (menú Editar, Ctrl+Z / Ctrl+Y, plan `DISENO_DESHACER.md` Tareas 1–4):
  historial de hasta 20 pasos / 300 MB en memoria, con la descripción de lo que se
  deshace en el menú; deshabilitado en PDFs con contraseña
- [x] `.exe` de Windows generado con el Python de Windows (`empaquetado/generar_exe.py`)
  y probado en Windows 11: abrir un PDF, OCR, tablas a Excel, PDF desde imágenes y
  firma con certificado. Lleva Tesseract adentro. Falta la validación visual de Diego
- [ ] Pendiente (Diego): ícono definitivo. El `.exe` usa uno provisional; el definitivo
  se pone con `generar_exe.py --icono`

## Fase 9 — Documentación final para portafolio (parcialmente completado)
- [x] Manual de usuario (`MANUAL_DE_USUARIO.md`, plan `DISENO_PORTAFOLIO.md`):
  menús, herramientas, cada función con sus tablas de uso y limitaciones, atajos
- [x] README bilingüe: `README.md` en inglés y `README.es.md` en español, con
  enlace entre los dos; aclara que el código y los comentarios están en español
- [x] README reordenado: "Estado actual" en 4 puntos, tabla de funciones, las
  tablas de uso y limitaciones pasaron al manual; quitada la nota vieja de `tests/`
- [ ] Pendiente (Diego): capturas de pantalla de cada función (el manual marca
  dónde va cada una con `<!-- captura: ... -->`)
- [ ] Pendiente (Diego): video demo corto
- [ ] Pendiente (Diego): descripción y temas del repo en GitHub, en inglés

## Futuro — Interfaz en dos idiomas (diseño aparte, sin fecha)
- Que la ventana salga en inglés o español según el idioma del sistema, con el
  sistema de traducciones de Qt (`tr()` y archivos `.ts`/`.qm`). Es lo que de
  verdad permite que alguien que no habla español use el programa
