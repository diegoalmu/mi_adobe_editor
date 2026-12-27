# ⬛ Diseño — Redacción permanente (borrar datos de verdad)

> **✅ COMPLETADO (Tareas 1–3, 2026-12-27).** Falta la 👁️ validación
> visual de Diego (lista en `BITACORA.md`, sesión 48).

> Pendiente de la Fase 7 del `ROADMAP.md`. Diego pidió el 2026-12-27
> seguir con el ROADMAP en orden y de corrido; las decisiones marcadas
> con 🤖 las tomó Claude (con Acrobat como referencia) y se pueden
> cambiar en la revisión.

**Diferencia con "Tachar":** "Tachar" solo dibuja una raya encima; el
texto sigue en el archivo y se puede copiar. Redactar **quita** el texto
(y lo que haya de imagen o dibujo debajo) y pone un cuadro negro: no se
puede recuperar desde el PDF guardado.

## 🎯 Objetivo (como en Acrobat: primero marcar, después aplicar)

1. Herramienta **"Marcar para redactar"**: arrastrar un cuadro lo
   **marca** (contorno rojo, todavía no se borra nada). Clic sobre una
   marca la quita.
2. Menú Herramientas → **"Buscar texto para redactar..."**: se escribe un
   texto (un RFC, un teléfono, un nombre) y se marcan **todas** sus
   apariciones en todas las páginas (sin distinguir mayúsculas). Dice
   cuántas marcó.
3. Menú Herramientas → **"Aplicar redacciones..."**: pregunta
   "Se borrará de verdad lo que hay en N marcas. ¿Continuar?" y aplica
   todas: el texto debajo desaparece, 🤖 los pixeles de imágenes debajo
   se vuelven negros y los dibujos que queden completamente cubiertos se
   quitan; queda un cuadro negro.
4. Cada paso (marcar, quitar marca, marcar por búsqueda, aplicar) es
   **un paso de `Ctrl+Z`**, mientras no se cierre el documento.
5. 🤖 **Al guardar con marcas sin aplicar**, se pregunta "Hay N marcas
   sin aplicar: el texto debajo todavía se puede leer. ¿Aplicarlas antes
   de guardar?" (Sí / No / Cancelar).

## ✅ Comprobado (PyMuPDF 1.28.2)

- `pagina.add_redact_annot(rect, fill=(0, 0, 0))` crea la marca
  (`/Redact`) sin borrar nada; `pagina.annots(types=[PDF_ANNOT_REDACT])`
  las lista.
- `pagina.apply_redactions(images=PDF_REDACT_IMAGE_PIXELS,
  graphics=PDF_REDACT_LINE_ART_REMOVE_IF_COVERED)` quita el texto y la
  marca; un rectángulo de color que no estaba cubierto sigue ahí.
- ⚠️ Una letra cortada a la mitad por el cuadro también se borra
  ("RFC SECRETO123" con un cuadro corto dejó "RF" y "3"): por eso la
  búsqueda marca con el rectángulo exacto de cada aparición
  (`pagina.search_for`, que no distingue mayúsculas).
- El texto borrado **no queda en el archivo**: `tobytes()` (y el
  `save(..., garbage=3)` que usa "Guardar") ya no contiene "SECRETO".

## 🚫 Fuera de alcance

- Limpiar metadatos (autor, título), datos ocultos o adjuntos del PDF.
- Redactar con otro color o con un texto encima ("CONFIDENCIAL").
- Patrones automáticos (todos los correos o teléfonos).

## 📋 Tareas

### Tarea 1 ✅ — `app/redaccion.py` (sin ventanas)

`marcar_area`, `marcar_texto` (todas las páginas), `listar_marcas`,
`contar_marcas`, `marca_en_punto`, `quitar_marca`, `aplicar_redacciones`.
**Pruebas** (`tests/test_redaccion.py`): marcar no borra nada; aplicar
quita el texto y ya no está en `tobytes()`; un dibujo fuera de la marca
sigue; la imagen debajo queda negra; `marcar_texto` encuentra mayúsculas
y minúsculas en dos páginas y no toca el texto vecino; sin apariciones
→ 0; texto vacío → `ValueError`; quitar una marca; cuadro vacío →
`ValueError`.

### Tarea 2 ✅ — Herramienta y menús

Herramienta "Marcar para redactar", los dos menús y el aviso al guardar.
**Pruebas** offscreen con las ventanas reemplazadas. 👁️ **Validación
visual** con un PDF real: marcar, buscar, aplicar, guardar y comprobar
en otro visor que el texto ya no se puede copiar.

### Tarea 3 ✅ — Documentación

README, ROADMAP, BITÁCORA y este diseño marcado como completado.
