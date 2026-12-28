# Mi-Adobe-PDF 📄

🇬🇧 [English version](README.md)

Editor de PDF de escritorio, gratuito y de código abierto, para Windows y Linux.
Nació como alternativa personal a Adobe Acrobat Pro DC, PDNob, Wondershare PDF y
PDF-XChange, y se construyó paso a paso documentando todo el proceso (para
portafolio y evidencia académica).

> El código, los comentarios y los mensajes del programa están en **español** a
> propósito.

<!-- captura: ventana principal con un PDF abierto -->

## ✨ Qué puede hacer

| Área | Funciones |
|---|---|
| Ver | Zoom, desplazamiento continuo tipo Adobe, indicador de página |
| Editar texto | Doble clic sobre un párrafo → editor en línea con formato (tipografía, tamaño, negrita, cursiva, subrayado, color) |
| Editar contenido | Seleccionar, mover, cambiar de tamaño y borrar párrafos (conservando su fuente), imágenes y formas |
| Anotar | Resaltar, subrayar, tachar, texto libre, rectángulos, líneas, círculos, notas tipo "sticky note" |
| Sellos y firmas | Sellos de texto (APROBADO, PAGADO…) y de imagen; firma por imagen; **firma digital con certificado** (e.firma del SAT o `.p12`) |
| Páginas | Unir, dividir, reordenar (arrastrando), rotar, insertar y eliminar |
| Formularios | Llenar los campos que trae el PDF y crear campos nuevos (texto, casilla, firma) |
| Convertir | PDF → Word, tablas → Excel, PDF → imágenes, imágenes → PDF, Word → PDF, OCR de escaneados |
| Seguridad | Contraseña AES-256 (poner y quitar), **redacción permanente** de datos sensibles |
| Otros | Comprimir PDFs, Deshacer y Rehacer (hasta 20 pasos) |

El uso de cada función, paso a paso y con sus limitaciones, está en el
**[Manual de usuario](MANUAL_DE_USUARIO.md)**.

## 📍 Estado actual (diciembre 2026)

- Fases 1 a 7 del [ROADMAP](ROADMAP.md) completas: visor, anotaciones, páginas,
  edición de contenido, formularios, conversiones y seguridad.
- Empaquetado y probado como aplicación de escritorio en Linux y Windows (ver
  [EMPAQUETADO.md](EMPAQUETADO.md)).
- 283 pruebas automáticas (`pytest`) y revisión de tipos con `pyright`.
- Pendiente: el ícono definitivo (hay uno provisional), capturas de pantalla y
  video demo.

## 🛠️ Tecnología usada

| Necesidad | Herramienta | Por qué |
|---|---|---|
| Lenguaje | Python 3.11+ | Fácil de aprender, enorme ecosistema para PDFs |
| Interfaz gráfica | PySide6 (Qt) | Gratis, profesional, funciona igual en Windows y Linux |
| Motor de PDF | PyMuPDF (fitz) | El motor más completo y rápido, gratis |
| OCR | ocrmypdf + Tesseract | Agrega una capa de texto invisible a los PDFs escaneados |
| PDF → Word | pdf2docx | Convierte a `.docx` conservando el formato |
| Tablas → Excel | openpyxl | Escribe el `.xlsx` con números como números |
| Word → PDF | LibreOffice (opcional) | Conversión sin Microsoft Office |
| Firma con certificado | pyHanko | Firmas PDF estándar (PAdES) que Acrobat reconoce |
| Pruebas | pytest + pyright | Pruebas sin ventanas (Qt *offscreen*) y revisión de tipos |

## 📂 Estructura del proyecto

```
mi_adobe_editor/
├── app/                      # Código: main.py (ventana) y un módulo por función
├── tests/                    # Pruebas automáticas (pytest)
├── empaquetado/              # Script que genera el .exe de Windows
├── README.md / README.es.md  # Esta página (inglés / español)
├── MANUAL_DE_USUARIO.md      # Cómo usar cada función
├── ROADMAP.md                # Plan de desarrollo por fases
├── BITACORA.md               # Registro sesión por sesión
├── DISENO_*.md               # Diseño de cada función, con sus tareas
├── INSTALACION_WINDOWS.md    # Instalación paso a paso en Windows
├── INSTALACION_LINUX.md      # Instalación paso a paso en Linux
├── EMPAQUETADO.md            # Cómo generar el ejecutable (sin Python)
├── GITHUB_DESKTOP.md         # Cómo publicar el proyecto con GitHub Desktop
├── requirements.txt          # Librerías del programa
├── requirements-dev.txt      # Librerías de desarrollo (pruebas)
└── LICENSE                   # Licencia AGPL-3.0
```

Toda la documentación vive en archivos `.md` sueltos en la raíz, para navegarlos
desde Obsidian o directo en GitHub.

## 🚀 Instalación rápida

- [INSTALACION_WINDOWS.md](INSTALACION_WINDOWS.md)
- [INSTALACION_LINUX.md](INSTALACION_LINUX.md)
- [EMPAQUETADO.md](EMPAQUETADO.md) — ejecutable independiente con PyInstaller
- [GITHUB_DESKTOP.md](GITHUB_DESKTOP.md) — publicar con GitHub Desktop

## 🧭 Cómo se construyó

Cada función empezó con un documento de diseño (`DISENO_*.md`): objetivo,
hallazgos comprobados, lo que queda fuera de alcance y tareas pequeñas, cada una
con sus pruebas. Después se documentó en el manual y en la
[BITACORA.md](BITACORA.md), que registra el avance fecha por fecha.

## 📄 Licencia

Copyright (C) 2026 Diego Alvarez

Este programa se distribuye bajo la licencia **GNU Affero General Public License
v3.0** (AGPL-3.0). Ver el archivo [LICENSE](LICENSE).

Se eligió AGPL-3.0 porque el proyecto usa [PyMuPDF](https://pymupdf.readthedocs.io/),
que también se distribuye bajo AGPL-3.0.
