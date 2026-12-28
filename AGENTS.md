# AGENTS.md — Reglas para agentes de código en Mi-Adobe-PDF

Este archivo lo leen automáticamente los agentes de código (OpenCode, etc.)
al trabajar en este repositorio. Las reglas son obligatorias.

## Proyecto

Editor de PDF de escritorio en Python + PySide6 + PyMuPDF.
Licencia AGPL-3.0. Código y comentarios en español.

- Sistema: Debian 13 dentro de WSL2 en Windows 11 (desde 2026-12; las
  ventanas se ven con WSLg). Carpeta oficial y única:
  `/home/endoralex/Documentos/Proyectos/github/mi_adobe_editor`
- Entrada del programa: `app/main.py` (se lanza con `./iniciar.sh`;
  `iniciar.bat` se conserva solo para quien use Windows)
- Ventana en WSL2: si tu terminal no trae `DISPLAY` (pasa en sesiones por
  Remote Control), lanza con
  `DISPLAY=:0 WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/mnt/wslg/runtime-dir ./iniciar.sh`.
  Si se cuelga, revisa `grep -c 'signal 11' /mnt/wslg/stderr.log` y sigue
  el Paso 5.6 de `INSTALACION_LINUX.md`. **Nunca** pidas `wsl --shutdown`
  sin avisar que corta la sesión del agente.
- Entorno virtual: `venv/` (Linux). Usar SIEMPRE `venv/bin/python`,
  nunca el `python3` del sistema ni `pip` global.
- Plan vigente: ninguno abierto. `DISENO_PORTAFOLIO.md` (Fase 9) está
  completo; faltan capturas, video y la página de GitHub (Diego). Los planes
  anteriores están completos y Diego revisó la lista de la Fase 7 el
  2026-12-27. El `.exe` de la Fase 8 está hecho (`empaquetado/`, ver
  `EMPAQUETADO.md`); falta el ícono definitivo (Diego))

## Reglas de trabajo

1. **Una tarea a la vez.** Haz solo la tarea que se te pidió. Si ves otro
   problema, menciónalo en tu resumen; no lo arregles por tu cuenta.
2. **No cambies nada fuera del alcance de la tarea.** Ni nombres, ni estilo,
   ni archivos que la tarea no menciona.
3. **No dejes piezas a medias.** No llames funciones que no existen ni dejes
   parámetros "para uso futuro". Si algo no se puede terminar, dilo.
4. **No agregues dependencias** sin pedir permiso. Las permitidas están en
   `requirements.txt` y `requirements-dev.txt`.
5. **No toques** `venv/`, `LICENSE`, `pyrightconfig.json` ni `.gitignore`.
6. **Commits y push SOLO cuando Diego lo pida** en el prompt, y siempre con
   estos candados:
   - Antes, `git status` y `git diff --stat`, y muéstralos en tu resumen.
   - `git add` con **rutas explícitas** (nunca `git add -A`, `git add .` ni
     `-a`). **Nunca** agregues PDFs, imágenes ni archivos de prueba de Diego
     (por ejemplo fichas técnicas de clientes).
   - Solo en la rama `estandarizar`. **Nunca** `git push --force`, nunca
     `git merge`, `git rebase`, `git reset --hard` ni cambiar de rama: el
     merge a `main` lo decide y lo hace Diego.
   - Mensaje con el estilo del historial (`feat: ... — <diseño> tarea N`).
   - Si `git push` falla, detente y muestra el error; no intentes arreglarlo.
7. **No borres archivos del usuario** (PDFs, imágenes, documentos).
8. Sigue el estilo del código existente: nombres en español sin acentos ni
   ñ en identificadores (`tamano`, `pagina`), comentarios explicativos en
   español, mensajes al usuario en español.
9. Los imports entre módulos de `app/` van sin prefijo de paquete
   (`from formato_html import ...`), porque `main.py` se ejecuta como script.

## Verificación obligatoria antes de terminar

```bash
venv/bin/pyright
```

```bash
venv/bin/python -m pytest -v
```

- **Pyright:** no debe haber errores nuevos. Son ruido conocido y NO se
  corrigen salvo que la tarea lo pida:
  - `Cannot access attribute "..." for class "type[Qt]"` (y de `QListWidget`,
    `QAbstractItemView`, `QMessageBox`, `QDialog`, `QFont`, `QTextCursor`,
    `QTextEdit`, `QLineEdit`, `QImage`, `QRubberBand`): enums cortos de Qt.
  - `"Document" is incompatible with protocol "Iterable"`.
  - `"PDF_ENCRYPT_AES_256" is not a known attribute of module "fitz"`.
  - `Cannot assign to attribute "pixmap_limpio"`.
- **Pytest:** todas las pruebas en verde. Una prueba que falla no se borra
  ni se "ajusta" para que pase: se corrige el código o se reporta.

## Al terminar cada sesión

1. Agrega una entrada en `BITACORA.md` con la plantilla que está al final
   de ese archivo (fecha, objetivo, actividades, resultado, pendientes).
   La fecha se obtiene con `date +%F`; nunca se copia
   de la entrada anterior.
2. Entrega un resumen con: archivos creados o modificados, qué se cambió
   en cada uno (con números de línea), resultado de pyright y de pytest, y
   qué debe validar Diego visualmente (si aplica).
