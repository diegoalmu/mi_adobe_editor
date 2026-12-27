# 📄 Diseño — Crear un PDF desde imágenes o desde Word

> **✅ COMPLETADO (Tareas 1–3, 2026-12-27).** Falta la 👁️ validación
> visual de Diego (lista en `BITACORA.md`, sesión 47) y que Diego
> instale LibreOffice para probar la parte de Word.

> Pendiente de la Fase 6 del `ROADMAP.md` ("importar imágenes/Word y
> convertir a PDF"). Diego la eligió el 2026-12-27 y autorizó instalar
> LibreOffice para la parte de Word. Las decisiones marcadas con 🤖 las
> tomó Claude y se pueden cambiar en la revisión.

## 🎯 Objetivo

1. Menú **Archivo → "Crear PDF desde imágenes..."**: se eligen una o
   varias imágenes (PNG, JPG); 🤖 cada una va en **su propia página
   tamaño carta**, vertical u horizontal según la imagen, con 0.5" de
   margen, ajustada sin deformarse y centrada; en el orden en que se
   eligieron (ordenadas por nombre).
2. Menú **Archivo → "Crear PDF desde Word..."**: se elige un `.docx`
   (o `.doc`, `.odt`, `.rtf`) y LibreOffice lo convierte en segundo
   plano (`soffice --headless --convert-to pdf`).
3. En los dos casos el PDF nuevo **se abre en el editor** sin nombre
   (se guarda con "Guardar como"), y el historial de Deshacer empieza
   de cero, igual que al abrir un PDF.
4. Si LibreOffice no está instalado: aviso con el comando para
   instalarlo (`sudo apt install libreoffice-writer-nogui` en Linux;
   en Windows, instalar LibreOffice). Una imagen que no se puede leer:
   aviso con su nombre y no se crea nada.

## ✅ Comprobado

- PyMuPDF 1.28.2 inserta PNG y JPG con `pagina.insert_image(rect,
  filename=...)`, y `keep_proportion=True` (el valor normal) los centra
  sin deformarse dentro del rectángulo.
- `fitz.Pixmap(ruta)` lanza error con un archivo que no es imagen.
- LibreOffice no está instalado en endor-pc (2026-12-27), y `sudo` pide
  contraseña: lo instala Diego. Las pruebas de Word se **saltan** si no
  hay `soffice`.

## 🚫 Fuera de alcance

- Excel o PowerPoint a PDF (LibreOffice podría, pero no se pidió).
- Agregar las imágenes al PDF ya abierto (aquí siempre es un PDF nuevo).
- Elegir el tamaño de página o los márgenes.

## 📋 Tareas

### Tarea 1 ✅ — `app/convertir_a_pdf.py` (sin ventanas)

`imagenes_a_pdf(rutas)` → documento nuevo; `buscar_libreoffice()` →
ruta de `soffice` o `None`; `word_a_pdf(ruta, carpeta_temporal)` →
documento (en memoria, sin dejar archivos), `ValueError` en español si
falla. **Pruebas** (`tests/test_convertir_a_pdf.py`): una página por
imagen, carta, orientación según la imagen y la imagen dentro del
margen sin deformarse; imagen inválida → `ValueError`; lista vacía →
`ValueError`; sin LibreOffice → `ValueError` con el comando; con
LibreOffice, un `.docx` hecho en la prueba sale como PDF con su texto
(se salta si no está).

### Tarea 2 ✅ — Los dos menús

Abren el PDF nuevo en el editor. **Pruebas** offscreen con las
ventanas reemplazadas. 👁️ **Validación visual:** fotos verticales y
horizontales; una cotización en Word.

### Tarea 3 ✅ — Documentación

README, ROADMAP, BITÁCORA, `INSTALACION_LINUX.md` / `INSTALACION_WINDOWS.md`
(LibreOffice opcional) y este diseño marcado como completado.
