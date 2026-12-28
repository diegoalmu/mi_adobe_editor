# Mi-Adobe-PDF 📄

🇲🇽 [Versión en español](README.es.md)

A free, open-source desktop PDF editor for Windows and Linux. It started as a
personal alternative to Adobe Acrobat Pro DC, PDNob, Wondershare PDF and
PDF-XChange, and was built step by step with every stage documented (as a
portfolio and academic project).

> The source code, comments and the program's interface are in **Spanish** on
> purpose. The user manual and the design documents are in Spanish too.

<!-- screenshot: main window with a PDF open -->

## ✨ Features

| Area | What it does |
|---|---|
| Viewing | Zoom, Adobe-style continuous scrolling, page indicator |
| Text editing | Double-click a paragraph → in-place editor with formatting (font, size, bold, italic, underline, colour) |
| Content editing | Select, move, resize and delete paragraphs (keeping their original font), images and shapes |
| Annotations | Highlight, underline, strike out, free text, rectangles, lines, circles, sticky notes |
| Stamps & signatures | Text stamps (APROBADO, PAGADO…) and image stamps; image signature; **digital signature with a certificate** (Mexican SAT e.firma or `.p12`) |
| Pages | Merge, split, reorder (drag and drop), rotate, insert and delete |
| Forms | Fill in existing form fields and create new ones (text, checkbox, signature) |
| Conversion | PDF → Word, tables → Excel, PDF → images, images → PDF, Word → PDF, OCR for scanned documents |
| Security | AES-256 password (add and remove), **permanent redaction** of sensitive data |
| Other | PDF compression, Undo and Redo (up to 20 steps) |

How to use each feature, step by step and with its known limitations, is in the
**[user manual](MANUAL_DE_USUARIO.md)** (Spanish).

## 📍 Status (December 2026)

- Phases 1 to 7 of the [roadmap](ROADMAP.md) are complete: viewer, annotations,
  pages, content editing, forms, conversion and security.
- Packaged and tested as a desktop application on Linux and Windows (see
  [EMPAQUETADO.md](EMPAQUETADO.md)).
- 283 automated tests (`pytest`) and type checking with `pyright`.
- Still to do: the final icon (a placeholder is in use), screenshots and a demo
  video.

## 🛠️ Tech stack

| Need | Tool | Why |
|---|---|---|
| Language | Python 3.11+ | Easy to learn, huge PDF ecosystem |
| GUI | PySide6 (Qt) | Free, professional, works the same on Windows and Linux |
| PDF engine | PyMuPDF (fitz) | The most complete and fastest free engine |
| OCR | ocrmypdf + Tesseract | Adds an invisible text layer to scanned PDFs |
| PDF → Word | pdf2docx | Converts to `.docx` keeping the layout |
| Tables → Excel | openpyxl | Writes `.xlsx` files with numbers stored as numbers |
| Word → PDF | LibreOffice (optional) | Conversion without Microsoft Office |
| Certificate signing | pyHanko | Standard PDF signatures (PAdES) that Acrobat recognises |
| Testing | pytest + pyright | Window-less tests (Qt *offscreen*) and type checking |

## 📂 Project structure

```
mi_adobe_editor/
├── app/                      # Code: main.py (window) and one module per feature
├── tests/                    # Automated tests (pytest)
├── empaquetado/              # Script that builds the Windows .exe
├── README.md / README.es.md  # This page (English / Spanish)
├── MANUAL_DE_USUARIO.md      # User manual
├── ROADMAP.md                # Development plan by phase
├── BITACORA.md               # Session-by-session log
├── DISENO_*.md               # Design of each feature, with its tasks
├── INSTALACION_WINDOWS.md    # Step-by-step installation on Windows
├── INSTALACION_LINUX.md      # Step-by-step installation on Linux
├── EMPAQUETADO.md            # How to build the standalone executable
├── GITHUB_DESKTOP.md         # Publishing the project with GitHub Desktop
├── requirements.txt          # Runtime libraries
├── requirements-dev.txt      # Development libraries (tests)
└── LICENSE                   # AGPL-3.0 licence
```

## 🚀 Quick start

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/python app/main.py
```

On Linux you can also run `./iniciar.sh`; on Windows use `venv\Scripts\python`
instead, or run `iniciar.bat`. The full
step-by-step guides (in Spanish) are [INSTALACION_WINDOWS.md](INSTALACION_WINDOWS.md)
and [INSTALACION_LINUX.md](INSTALACION_LINUX.md); OCR needs Tesseract and
Word → PDF needs LibreOffice.

## 🧭 How it was built

Every feature started with a design document (`DISENO_*.md`): the goal, the
findings that were verified first, what is out of scope, and small tasks, each
with its own tests. Then it was documented in the manual and in
[BITACORA.md](BITACORA.md), the date-by-date development log.

## 📄 Licence

Copyright (C) 2026 Diego Alvarez

This program is distributed under the **GNU Affero General Public License v3.0**
(AGPL-3.0). See the [LICENSE](LICENSE) file.

AGPL-3.0 was chosen because the project uses [PyMuPDF](https://pymupdf.readthedocs.io/),
which is also distributed under AGPL-3.0.
