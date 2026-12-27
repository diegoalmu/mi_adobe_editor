"""Pruebas de app/firma_certificado.py (Tarea 1 del diseno de Firma con certificado).

Sin Qt. Los certificados se GENERAN en cada prueba con `cryptography`
(nunca se usa uno real): un `.cer` DER + `.key` PKCS#8 DER cifrado como
los de la e.firma del SAT, y un `.p12`.
"""

import datetime

import fitz
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

from firma_certificado import (
    caja_pyhanko,
    cargar_firmante_efirma,
    cargar_firmante_p12,
    datos_del_certificado,
    firmar_pdf,
    tiene_firmas,
    verificar_firmas,
)

CONTRASENA = "clave123"
NOMBRE = "PERSONA DE PRUEBA"
RFC = "XAXX010101000"


def _certificado(dias_antes=1, dias_despues=365, con_rfc=False):
    """Certificado de prueba. Con `con_rfc` lleva el RFC en el OID 2.5.4.45
    como texto (asi lo leen `cryptography` y este modulo; el validador de
    pyHanko no lo entiende, ver `test_verificar_no_truena_con_rfc_en_texto`)."""
    llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    atributos = [x509.NameAttribute(NameOID.COMMON_NAME, NOMBRE)]
    if con_rfc:
        atributos.append(x509.NameAttribute(x509.ObjectIdentifier("2.5.4.45"), f"{RFC} / "))
    nombre = x509.Name(atributos)
    ahora = datetime.datetime.now(datetime.timezone.utc)
    certificado = (
        x509.CertificateBuilder().subject_name(nombre).issuer_name(nombre)
        .public_key(llave.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(ahora - datetime.timedelta(days=dias_antes))
        .not_valid_after(ahora + datetime.timedelta(days=dias_despues))
        .add_extension(
            x509.KeyUsage(True, True, False, False, False, False, False, False, False),
            critical=True,
        )
        .sign(llave, hashes.SHA256())
    )
    return llave, certificado


def _efirma(tmp_path, nombre="prueba", **kwargs):
    llave, certificado = _certificado(**kwargs)
    cer = tmp_path / f"{nombre}.cer"
    key = tmp_path / f"{nombre}.key"
    cer.write_bytes(certificado.public_bytes(serialization.Encoding.DER))
    key.write_bytes(llave.private_bytes(
        serialization.Encoding.DER, serialization.PrivateFormat.PKCS8,
        serialization.BestAvailableEncryption(CONTRASENA.encode()),
    ))
    return str(cer), str(key)


def _p12(tmp_path):
    llave, certificado = _certificado()
    ruta = tmp_path / "prueba.p12"
    ruta.write_bytes(pkcs12.serialize_key_and_certificates(
        b"prueba", llave, certificado, None,
        serialization.BestAvailableEncryption(CONTRASENA.encode()),
    ))
    return str(ruta)


def _pdf():
    documento = fitz.open()
    documento.new_page().insert_text((50, 100), "Contrato de prueba", fontsize=14)
    return documento.tobytes()


def test_efirma_firma_un_pdf_integro_y_valido(tmp_path):
    cer, key = _efirma(tmp_path)
    firmante = cargar_firmante_efirma(cer, key, CONTRASENA)
    firmado = firmar_pdf(_pdf(), firmante, 0, fitz.Rect(300, 600, 550, 680), "Acepto")
    firmas = verificar_firmas(firmado)
    assert len(firmas) == 1
    assert firmas[0]["integra"] and firmas[0]["valida"]
    assert not firmas[0]["confiable"]  # hecho a mano, no por el SAT
    assert NOMBRE in firmas[0]["firmante"]


def test_el_recuadro_queda_donde_se_pidio_y_dice_quien_firmo(tmp_path):
    cer, key = _efirma(tmp_path)
    firmado = firmar_pdf(
        _pdf(), cargar_firmante_efirma(cer, key, CONTRASENA), 0, fitz.Rect(300, 600, 550, 680)
    )
    documento = fitz.open("pdf", firmado)
    widgets = list(documento[0].widgets())
    assert len(widgets) == 1
    caja = fitz.Rect(widgets[0].rect)
    esperado = fitz.Rect(300, 600, 550, 680)
    assert abs(caja.x0 - esperado.x0) < 0.5 and abs(caja.y0 - esperado.y0) < 0.5
    assert abs(caja.x1 - esperado.x1) < 0.5 and abs(caja.y1 - esperado.y1) < 0.5
    assert tiene_firmas(documento)
    texto = str(documento[0].get_text(clip=caja + (-1, -1, 1, 1)))
    assert "Firmado digitalmente por" in texto
    assert NOMBRE in texto


def test_el_recuadro_lleva_el_rfc_y_verificar_no_truena(tmp_path):
    cer, key = _efirma(tmp_path, con_rfc=True)
    firmado = firmar_pdf(
        _pdf(), cargar_firmante_efirma(cer, key, CONTRASENA), 0, fitz.Rect(300, 600, 550, 680)
    )
    assert RFC in str(fitz.open("pdf", firmado)[0].get_text())
    firmas = verificar_firmas(firmado)
    assert len(firmas) == 1 and firmas[0]["firmante"] == NOMBRE
    # pyHanko puede o no revisarla; lo importante es que no truene.
    assert firmas[0]["integra"] in (True, None)


def test_p12_tambien_firma(tmp_path):
    firmante = cargar_firmante_p12(_p12(tmp_path), CONTRASENA)
    firmado = firmar_pdf(_pdf(), firmante, 0, fitz.Rect(50, 700, 250, 760))
    assert verificar_firmas(firmado)[0]["integra"]


def test_contrasena_incorrecta(tmp_path):
    cer, key = _efirma(tmp_path)
    with pytest.raises(ValueError, match="contrasena"):
        cargar_firmante_efirma(cer, key, "mal")
    with pytest.raises(ValueError, match="contrasena"):
        cargar_firmante_p12(_p12(tmp_path), "mal")


def test_cer_y_key_que_no_son_pareja(tmp_path):
    cer, _ = _efirma(tmp_path, "una")
    _, key = _efirma(tmp_path, "otra")
    with pytest.raises(ValueError, match="no son de la misma"):
        cargar_firmante_efirma(cer, key, CONTRASENA)


def test_certificado_vencido(tmp_path):
    cer, key = _efirma(tmp_path, dias_antes=400, dias_despues=-5)
    with pytest.raises(ValueError, match="vencio"):
        cargar_firmante_efirma(cer, key, CONTRASENA)


def test_archivo_que_no_existe(tmp_path):
    with pytest.raises(ValueError, match=r"\.cer"):
        cargar_firmante_efirma(str(tmp_path / "no.cer"), str(tmp_path / "no.key"), CONTRASENA)


def test_datos_del_certificado(tmp_path):
    cer, key = _efirma(tmp_path, con_rfc=True)
    datos = datos_del_certificado(cargar_firmante_efirma(cer, key, CONTRASENA))
    assert datos["nombre"] == NOMBRE
    assert datos["rfc"] == RFC


def test_caja_pyhanko_voltea_la_altura():
    assert caja_pyhanko(fitz.Rect(300, 600, 550, 680), 842) == (300, 162, 550, 242)


def test_un_pdf_sin_firmas():
    documento = fitz.open("pdf", _pdf())
    assert not tiene_firmas(documento)
    assert verificar_firmas(_pdf()) == []


def test_dos_firmas_seguidas_usan_campos_distintos(tmp_path):
    cer, key = _efirma(tmp_path)
    firmante = cargar_firmante_efirma(cer, key, CONTRASENA)
    una = firmar_pdf(_pdf(), firmante, 0, fitz.Rect(50, 600, 250, 660))
    dos = firmar_pdf(una, firmante, 0, fitz.Rect(300, 600, 500, 660))
    firmas = verificar_firmas(dos)
    assert [f["campo"] for f in firmas] == ["Firma1", "Firma2"]
    assert all(f["integra"] for f in firmas)
