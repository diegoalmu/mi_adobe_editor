"""
firma_certificado.py - Firmar un PDF con certificado digital
============================================================

Funciones para cargar un certificado (e.firma del SAT: `.cer` + `.key`,
o un archivo `.p12` / `.pfx`), revisarlo y firmar el PDF con pyHanko,
siguiendo `DISENO_FIRMA_CERTIFICADO.md` (Tarea 1). Este modulo NO crea
ventanas: se prueba sin Qt con `tests/test_firma_certificado.py`.

La contrasena y las rutas solo se usan en memoria: no se guardan.

Trampas comprobadas (estan en el diseno):

- Con la contrasena mal, `SimpleSigner.load` no lanza error: devuelve
  None (y escribe un traceback en el log, que aqui se silencia).
- pyHanko mide el recuadro desde ABAJO de la pagina y PyMuPDF desde
  ARRIBA: ver `caja_pyhanko`.
- La firma es un guardado incremental: cualquier guardado completo
  posterior (el "Guardar" del editor) la invalida.
"""

import datetime
import io
import logging

import fitz  # PyMuPDF
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from pyhanko import stamp
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign import fields, signers
from pyhanko.sign.validation import validate_pdf_signature
from pyhanko_certvalidator import ValidationContext


# OID del "x500UniqueIdentifier", donde la e.firma del SAT guarda el RFC.
_OID_RFC = "2.5.4.45"

# Texto del recuadro visible de la firma (pyHanko llena %(signer)s y %(ts)s).
TEXTO_RECUADRO = "Firmado digitalmente por:\n%(signer)s\nFecha: %(ts)s"
FORMATO_FECHA = "%d/%m/%Y %H:%M"


def _silenciar_pyhanko():
    """pyHanko escribe un traceback en el log cuando la contrasena esta mal."""
    for nombre in ("pyhanko", "pyhanko_certvalidator"):
        logging.getLogger(nombre).setLevel(logging.CRITICAL)


def _leer(ruta):
    with open(ruta, "rb") as archivo:
        return archivo.read()


def _cargar_certificado(contenido):
    try:
        return x509.load_der_x509_certificate(contenido)
    except ValueError:
        return x509.load_pem_x509_certificate(contenido)


def _cargar_llave(contenido, contrasena):
    try:
        return serialization.load_der_private_key(contenido, password=contrasena)
    except ValueError:
        return serialization.load_pem_private_key(contenido, password=contrasena)


def _revisar_vigencia(certificado, ahora=None):
    ahora = ahora or datetime.datetime.now(datetime.timezone.utc)
    if ahora < certificado.not_valid_before_utc:
        raise ValueError(
            "Este certificado todavia no es valido (empieza el "
            f"{certificado.not_valid_before_utc:%d/%m/%Y})."
        )
    if ahora > certificado.not_valid_after_utc:
        raise ValueError(
            f"Este certificado vencio el {certificado.not_valid_after_utc:%d/%m/%Y}."
        )


def cargar_firmante_efirma(ruta_cer, ruta_key, contrasena):
    """El firmante de una e.firma (`.cer` + `.key`) ya revisado.

    `ValueError` en espanol si no se pueden leer los archivos, si la
    contrasena esta mal, si el `.cer` y el `.key` no son pareja o si el
    certificado no esta vigente.
    """
    _silenciar_pyhanko()
    clave = (contrasena or "").encode("utf-8")
    try:
        certificado = _cargar_certificado(_leer(ruta_cer))
    except (OSError, ValueError) as error:
        raise ValueError("No se pudo leer el certificado (.cer).") from error
    try:
        llave = _cargar_llave(_leer(ruta_key), clave)
    except OSError as error:
        raise ValueError("No se pudo leer la llave privada (.key).") from error
    except (ValueError, TypeError) as error:
        raise ValueError(
            "La contrasena de la llave privada (.key) es incorrecta."
        ) from error
    publica_cer = certificado.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    publica_key = llave.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    if publica_cer != publica_key:
        raise ValueError(
            "El certificado (.cer) y la llave privada (.key) no son de la misma e.firma."
        )
    _revisar_vigencia(certificado)
    firmante = signers.SimpleSigner.load(ruta_key, ruta_cer, key_passphrase=clave)
    if firmante is None:
        raise ValueError("No se pudo abrir la e.firma con esa contrasena.")
    return firmante


def cargar_firmante_p12(ruta, contrasena):
    """El firmante de un archivo `.p12` / `.pfx` ya revisado (`ValueError` en espanol)."""
    _silenciar_pyhanko()
    try:
        _leer(ruta)
    except OSError as error:
        raise ValueError("No se pudo leer el archivo .p12 / .pfx.") from error
    firmante = signers.SimpleSigner.load_pkcs12(
        ruta, passphrase=(contrasena or "").encode("utf-8")
    )
    if firmante is None:
        raise ValueError("La contrasena del archivo .p12 / .pfx es incorrecta.")
    _revisar_vigencia(_certificado_de(firmante))
    return firmante


def _certificado_de(firmante):
    """El certificado del firmante como objeto de `cryptography`."""
    certificado = firmante.signing_cert
    if certificado is None:
        raise ValueError("El archivo no trae certificado.")
    return x509.load_der_x509_certificate(certificado.dump())


def _datos_de(certificado):
    sujeto = certificado.subject
    nombres = sujeto.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
    nombre = str(nombres[0].value) if nombres else sujeto.rfc4514_string()
    rfc = ""
    for atributo in sujeto:
        if atributo.oid.dotted_string == _OID_RFC:
            # La e.firma guarda "RFC / RFC del representante": va el primero.
            rfc = str(atributo.value).split("/")[0].strip()
            break
    return {"nombre": nombre, "rfc": rfc, "vence": certificado.not_valid_after_utc}


def datos_del_certificado(firmante):
    """`{"nombre", "rfc", "vence"}` del certificado del firmante (rfc puede ser "")."""
    return _datos_de(_certificado_de(firmante))


def caja_pyhanko(rect, alto_pagina):
    """El recuadro de PyMuPDF (desde arriba) en coordenadas de pyHanko (desde abajo)."""
    rect = fitz.Rect(rect)
    return (
        round(rect.x0), round(alto_pagina - rect.y1),
        round(rect.x1), round(alto_pagina - rect.y0),
    )


def _nombre_de_campo_libre(documento):
    usados = set()
    for pagina in documento:
        for widget in pagina.widgets() or []:
            usados.add(widget.field_name)
    numero = 1
    while f"Firma{numero}" in usados:
        numero += 1
    return f"Firma{numero}"


def firmar_pdf(pdf_bytes, firmante, numero_pagina, rect, motivo=""):
    """Firma el PDF (bytes) con un recuadro visible en `rect` y devuelve los bytes firmados.

    `numero_pagina` cuenta desde 0 y `rect` esta en coordenadas de
    PyMuPDF. El recuadro dice "Firmado digitalmente por: ..." con el
    nombre del certificado y la fecha.
    """
    documento = fitz.open("pdf", pdf_bytes)
    try:
        alto = documento[numero_pagina].rect.height
        nombre_campo = _nombre_de_campo_libre(documento)
    finally:
        documento.close()
    escritor = IncrementalPdfFileWriter(io.BytesIO(pdf_bytes))
    fields.append_signature_field(
        escritor,
        fields.SigFieldSpec(nombre_campo, on_page=numero_pagina, box=caja_pyhanko(rect, alto)),
    )
    datos = datos_del_certificado(firmante)
    firmante_texto = datos["nombre"] + (f"\nRFC: {datos['rfc']}" if datos["rfc"] else "")
    metadatos = signers.PdfSignatureMetadata(
        field_name=nombre_campo, reason=motivo or None, name=datos["nombre"],
    )
    estilo = stamp.TextStampStyle(
        stamp_text=TEXTO_RECUADRO, timestamp_format=FORMATO_FECHA, border_width=1,
    )
    salida = io.BytesIO()
    signers.PdfSigner(metadatos, signer=firmante, stamp_style=estilo).sign_pdf(
        escritor, output=salida, appearance_text_params={"signer": firmante_texto},
    )
    return salida.getvalue()


def tiene_firmas(documento):
    """True si el documento (fitz) ya tiene alguna firma digital hecha."""
    try:
        return documento.get_sigflags() > 0
    except Exception:
        return False


def _nombre_del_firmante(firma):
    """El nombre del certificado de una firma ya hecha ("" si no se puede leer).

    Primero se intenta el certificado del firmante; si asn1crypto no lo
    entiende (RFC en texto), se lee crudo el primer certificado incluido
    con `cryptography`, que si lo entiende.
    """
    candidatos = []
    try:
        candidatos.append(firma.signer_cert.dump())
    except Exception:
        pass
    try:
        candidatos.extend(c.dump() for c in firma.signed_data["certificates"])
    except Exception:
        pass
    for crudo in candidatos:
        try:
            return _datos_de(x509.load_der_x509_certificate(crudo))["nombre"]
        except Exception:
            continue
    return ""


def verificar_firmas(pdf_bytes):
    """`[{"campo", "integra", "valida", "confiable", "firmante", "error"}]` por firma.

    Si pyHanko no puede revisar una firma (pasa con algunos certificados
    que guardan el RFC en un formato que su lector no entiende),
    "integra", "valida" y "confiable" quedan en None y "error" lo explica.
    """
    _silenciar_pyhanko()
    lector = PdfFileReader(io.BytesIO(pdf_bytes))
    resultado = []
    for firma in lector.embedded_signatures:
        firmante = _nombre_del_firmante(firma)
        datos = {"campo": firma.field_name, "firmante": firmante, "error": ""}
        try:
            # Sin autoridades de confianza y sin internet: se revisa que la
            # firma este integra y bien hecha; si el certificado es de
            # confianza (SAT, AATL) lo decide Acrobat, no este editor.
            contexto = ValidationContext(trust_roots=[], allow_fetching=False)
            estado = validate_pdf_signature(firma, signer_validation_context=contexto)
        except Exception as error:
            datos.update(integra=None, valida=None, confiable=None,
                         error=f"No se pudo revisar esta firma: {error}")
        else:
            datos.update(integra=bool(estado.intact), valida=bool(estado.valid),
                         confiable=bool(estado.trusted))
        resultado.append(datos)
    return resultado
