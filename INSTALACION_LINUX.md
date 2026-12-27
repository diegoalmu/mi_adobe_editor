# 🐧 Instalación en Linux — paso a paso

Comandos probados para distribuciones basadas en Debian/Ubuntu (las más comunes).
Si usas otra (Fedora, Arch, etc.) dime cuál y te doy los comandos exactos.

## Paso 1 — Verificar/instalar Python

La mayoría de distribuciones Linux ya traen Python. Verifica la versión:

```bash
python3 --version
```

Explicación: pregunta qué versión de Python 3 está instalada. Necesitamos 3.10 o superior.

Si no está instalado o es muy viejo:

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv -y
```

Explicación:
- `sudo apt update`: actualiza la lista de programas disponibles para instalar.
- `sudo apt install ... -y`: instala Python 3, su instalador de paquetes (`pip`) y
  el módulo para crear entornos virtuales (`venv`). El `-y` responde "sí" automáticamente
  a la confirmación.

## Paso 2 — Instalar Visual Studio Code

```bash
sudo apt update
sudo apt install snapd -y
sudo snap install code --classic
```

Explicación: instala VS Code usando Snap (el gestor de paquetes universal de Ubuntu).
Alternativa: puedes descargar el `.deb` directamente desde https://code.visualstudio.com/
y hacer doble clic para instalarlo.

## Paso 3 — Abrir la carpeta del proyecto

```bash
cd ruta/donde/guardaste/mi-adobe-pdf
code .
```

Explicación: `cd` (change directory) te mueve a la carpeta del proyecto,
y `code .` abre VS Code justo ahí. Luego abre la terminal integrada con
`Terminal` → `Nueva terminal`.

## Paso 4 — Crear el entorno virtual

```bash
python3 -m venv venv
```

Explicación: crea una carpeta `venv` con una copia aislada de Python solo para este proyecto.

**Activarlo:**

```bash
source venv/bin/activate
```

Explicación: activa el entorno aislado. Verás `(venv)` al inicio de la línea de comandos.
Debes hacer esto cada vez que abras una terminal nueva para trabajar en el proyecto.

## Paso 5 — Instalar las librerías

```bash
pip install -r requirements.txt
```

Explicación: instala automáticamente `PySide6` (interfaz gráfica) y `PyMuPDF` (motor de PDF),
que están listadas en el archivo `requirements.txt`.

> Si al ejecutar el programa más adelante da error relacionado con "libxcb" o pantalla,
> instala estas dependencias del sistema (comunes en Linux para apps gráficas Qt):
> ```bash
> sudo apt install libxcb-cursor0 libxkbcommon-x11-0 -y
> ```

## Paso 5.5 — Dependencias del sistema para OCR

La función de OCR (hacer buscable un PDF escaneado) necesita dos programas del
sistema (no son librerías de Python, por eso no basta con `pip install`):

```bash
sudo apt install tesseract-ocr tesseract-ocr-spa ghostscript -y
```

**Qué hace:**
- `tesseract-ocr`: el motor que "lee" el texto dentro de las imágenes.
- `tesseract-ocr-spa`: el paquete de idioma español para ese motor (sin esto,
  solo reconocería bien texto en inglés).
- `ghostscript`: herramienta que usa `ocrmypdf` por dentro para procesar las
  páginas del PDF.

## Paso 5.5b — LibreOffice para "Crear PDF desde Word" (opcional)

Archivo → "Crear PDF desde Word..." usa LibreOffice por dentro, sin abrir su
ventana. Solo hace falta si vas a convertir documentos de Word:

```bash
sudo apt install libreoffice-writer-nogui -y
```

`libreoffice-writer-nogui` es la versión sin ventanas del procesador de textos
de LibreOffice (la más ligera). Si no está instalado, el programa avisa con este
mismo comando; todo lo demás funciona igual. "Crear PDF desde imagenes" no lo
necesita.

## Paso 5.6 — Si usas Windows con WSL2 (Debian 13 dentro de Windows 11)

Desde diciembre de 2026 el proyecto vive en WSL2: Debian 13 corriendo dentro de
Windows 11. Las ventanas de Linux se ven en Windows gracias a **WSLg**, que ya
viene incluido. Un Debian recién instalado en WSL no trae las librerías gráficas
de Qt, y sin ellas ni la ventana ni las pruebas con Qt arrancan (el error es
`libEGL.so.1: cannot open shared object file`). Hay que instalarlas una vez:

```bash
sudo apt install -y libegl1 libgl1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-xkb1 libxkbfile1
```

Para la revisión de tipos (`venv/bin/pyright`) también hace falta Node.js:

```bash
sudo apt install -y nodejs
```

Y para el OCR, los mismos programas del Paso 5.5 (`tesseract-ocr`,
`tesseract-ocr-spa` y `ghostscript`).

**Si la ventana no abre o se queda colgada** (sale `could not connect to
display :0`, `no Qt platform plugin could be initialized`, o el programa no
responde al arrancar), revisa primero si WSLg está tronando en ciclo:

```bash
grep -c 'signal 11' /mnt/wslg/stderr.log
```

Qué hace: cuenta cuántas veces se ha caído Weston, el servidor de ventanas de
WSLg. Si sale más de 0 y el número sube cada dos minutos, WSLg está roto
desde el arranque.

**Causa (comprobada el 2026-12-25):** WSL se encendió *antes* de que Diego
iniciara sesión en Windows. La tarea programada de Windows
`WSL al arrancar` (tipo "Cuando se inicia el sistema", corre
`wsl.exe -d Debian --exec /bin/sleep infinity`) mantiene WSL vivo para Claude
Remote Control, pero si arranca con la PC (por ejemplo tras un apagón), WSL
queda en la sesión de servicios de Windows (sesión 0). Ahí `msrdc.exe`, el
programa de Windows que dibuja las ventanas de Linux, no tiene pantalla: el
monitor sale de 0×0 y Weston truena cada ~1 min 45 s. No tiene que ver con
cuántos días lleve WSL encendido.

Para confirmarlo, desde **PowerShell de Windows**:

```powershell
tasklist /FI "IMAGENAME eq msrdc.exe"
```

Qué hace: muestra en qué sesión corre `msrdc.exe`. Si dice `Services` (sesión
0), es este problema; si dice `Console` (sesión 1), está bien.

**Solución:** con Diego ya dentro de Windows, reiniciar WSL desde
**PowerShell de Windows** y volver a abrir la terminal de Debian desde el menú
Inicio (así WSL arranca en su sesión y WSLg sí tiene pantalla):

```powershell
wsl --shutdown
```

Después se lanza `./iniciar.sh`. Ojo: `wsl --shutdown` cierra todo lo que esté
corriendo en WSL, incluida cualquier sesión de Claude Code por Remote Control
(el servicio `claude-remote` vuelve a arrancar solo al abrir Debian).

Para que no vuelva a pasar tras cada apagón, en el Programador de tareas de
Windows se puede cambiar el desencadenador de `WSL al arrancar` de "Al
iniciar el sistema" a "Al iniciar sesión" (de Diego). La contra: Remote Control
solo estará disponible después de que Diego inicie sesión en Windows.

**Si lanzas el programa desde una terminal sin pantalla** (por ejemplo una
sesión de Claude Code por Remote Control, que no hereda las variables de
WSLg), hay que indicarle dónde está la pantalla:

```bash
DISPLAY=:0 WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/mnt/wslg/runtime-dir ./iniciar.sh
```

Desde la terminal normal de Debian no hace falta: esas variables ya vienen
puestas.

## Paso 6 — Ejecutar el programa

```bash
python app/main.py
```

## Paso 7 — Subir el proyecto a GitHub

```bash
sudo apt install git -y
git init
git add .
git commit -m "Inicio del proyecto: visor de PDF basico (Fase 1)"
```

Explicación:
- `git init`: convierte la carpeta en repositorio Git.
- `git add .`: prepara todos los archivos para guardarse.
- `git commit -m "..."`: guarda el estado actual del proyecto con una descripción.

Crea el repositorio vacío en https://github.com/new (nómbralo `mi-adobe-pdf`), luego:

```bash
git remote add origin https://github.com/TU-USUARIO/mi-adobe-pdf.git
git branch -M main
git push -u origin main
```

Explicación:
- `git remote add origin ...`: conecta tu carpeta local con el repositorio en GitHub.
- `git branch -M main`: nombra la rama principal "main".
- `git push -u origin main`: sube el proyecto completo a GitHub.

## Nota sobre trabajar en ambos sistemas (Windows y Linux)

Como quieres usarlo en los dos sistemas, la recomendación es:
1. Trabaja el código en uno de los dos (el que uses más) y súbelo a GitHub.
2. En el otro sistema, en vez de crear el proyecto de nuevo, usa:
   ```bash
   git clone https://github.com/TU-USUARIO/mi-adobe-pdf.git
   ```
   Esto descarga una copia idéntica del proyecto. Luego solo repites desde el
   Paso 4 (crear y activar entorno virtual) de la guía correspondiente a ese sistema.
