# 🔏 Diseño — Firmar con certificado digital (e.firma o .p12) ✅ COMPLETADO

> Último pendiente de la Fase 7 del `ROADMAP.md`. Diego autorizó
> `pyHanko` el 2026-12-27. Las decisiones marcadas con 🤖 las tomó
> Claude y se pueden cambiar en la revisión.

## 🎯 Objetivo

1. Herramienta **"Firmar con certificado"**: se arrastra el recuadro
   donde se verá la firma (🤖 un clic da 200 × 60 pt centrados).
2. Ventana **"Firmar con certificado"**: elegir **e.firma del SAT**
   (`.cer` + `.key`) o **archivo .p12 / .pfx**, la **contraseña** y un
   **motivo** opcional ("Acepto los términos"). 🤖 La contraseña y las
   rutas no se guardan en ningún lado.
3. Antes de firmar se revisa el certificado: contraseña correcta, que
   el `.cer` y el `.key` sean pareja, y que esté vigente. Si algo falla,
   aviso en español y no se firma nada.
4. 🤖 El PDF firmado se guarda en un **archivo nuevo** ("Guardar PDF
   firmado como") y se abre en el editor; el recuadro dice "Firmado
   digitalmente por: NOMBRE / RFC / Fecha".
5. 🤖 **Guardar un PDF que ya tiene firmas** pregunta antes, porque
   cualquier cambio guardado invalida la firma.

## ✅ Comprobado (pyHanko 0.38.2, cryptography 50.0.2)

- `SimpleSigner.load(key, cer, key_passphrase=...)` lee un `.cer` DER y
  un `.key` PKCS#8 DER cifrado (como los de la e.firma) y
  `SimpleSigner.load_pkcs12(p12, passphrase=...)` un `.p12`.
- ⚠️ Con la contraseña mal **no lanza error: devuelve `None`** (y deja
  un traceback en el log). Hay que revisarlo y avisar.
- ⚠️ **Coordenadas al revés:** pyHanko mide la `box` desde ABAJO de la
  página y PyMuPDF desde ARRIBA: `(x0, alto - y1, x1, alto - y0)`.
- `stamp.TextStampStyle(stamp_text="Firmado digitalmente por:\n%(signer)s\nFecha: %(ts)s")`
  pone el recuadro en español.
- `validate_pdf_signature` da la firma **íntegra y válida**; con un
  certificado de prueba hecho a mano sale "no confiable" (normal: no lo
  emitió una autoridad como el SAT).
- ⚠️ **El RFC de la e.firma** va en el OID 2.5.4.45. Si viene como
  texto, el lector de certificados de pyHanko (asn1crypto) truena al
  *validar*, aunque firmar sí funciona. 🤖 `verificar_firmas` no truena:
  deja la firma "sin revisar" con el motivo, y el nombre se lee con
  `cryptography`. Se confirmará con la e.firma real de Diego.
- 🤖 Se valida **sin autoridades de confianza y sin internet**: el
  editor dice si la firma está íntegra; si el certificado es de
  confianza lo decide Acrobat.
- La firma es un **guardado incremental**: el `save(garbage=3)` de
  "Guardar" reescribe todo el archivo y **rompe** la firma.

## 🚫 Fuera de alcance

- Sello de tiempo de un servidor (TSA), firma LTV, verificar la cadena
  hasta el SAT, panel para ver las firmas de un PDF.
- Firmar varias veces el mismo documento en una sola operación.
- Páginas giradas (el recuadro se calcula sin giro).

## 📋 Tareas

### Tarea 1 — `app/firma_certificado.py` (sin ventanas) ✅

`cargar_firmante_efirma(cer, key, contrasena)`,
`cargar_firmante_p12(ruta, contrasena)` (`ValueError` en español:
contraseña, pareja, vigencia), `datos_del_certificado(firmante)`
(nombre, RFC, vence), `caja_pyhanko(rect, alto_pagina)`,
`firmar_pdf(pdf_bytes, firmante, numero_pagina, rect, motivo)` → bytes,
`tiene_firmas(documento)` y `verificar_firmas(pdf_bytes)`.
**Pruebas** con certificados generados en la prueba (nunca uno real).
✅ Hecho: 12 pruebas en `tests/test_firma_certificado.py`. 🤖 Si ya hay
firmas, el campo nuevo se llama `Firma2`, `Firma3`…

### Tarea 2 — Herramienta y ventana ✅

`DialogoFirmaCertificado` (nuevo `app/dialogo_firma_certificado.py`),
herramienta en el desplegable, guardar como archivo nuevo y abrirlo,
aviso al guardar con firmas. **Pruebas** offscreen. 👁️ **Validación
visual** con la e.firma real de Diego: firmar, abrir en Acrobat y ver
que la firma aparece como válida (y el certificado del SAT).
✅ Hecho: 14 pruebas (`tests/test_dialogo_firma_certificado.py` y
`tests/test_main_firma_certificado.py`). 🤖 El nombre sugerido es
`<original>_firmado.pdf`; no deja guardar el firmado encima del PDF
abierto; se firma el documento tal como se ve (con cambios sin
guardar) y antes se ofrece aplicar las marcas de redacción.

### Tarea 3 — Documentación ✅

README, ROADMAP, BITÁCORA y este diseño marcado como completado.
