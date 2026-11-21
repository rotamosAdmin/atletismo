"""Envío de correo con smtplib. Las credenciales viven en correo.json, nunca versionado."""

import json
import smtplib
from email.message import EmailMessage
from pathlib import Path

CAMPOS = ("servidor", "puerto", "usuario", "contrasena", "remitente")


class CorreoNoConfigurado(Exception):
    pass


def cargar_config(ruta):
    ruta = Path(ruta)
    if not ruta.exists():
        raise CorreoNoConfigurado(
            f"falta {ruta.name}; copia correo.ejemplo.json a {ruta.name} y rellénalo (ver README).")
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise CorreoNoConfigurado(f"{ruta.name} no es un JSON válido: {e}") from e
    faltan = [c for c in CAMPOS if not isinstance(datos, dict) or datos.get(c) in (None, "")]
    if faltan:
        raise CorreoNoConfigurado(f"{ruta.name} no tiene los campos: {', '.join(faltan)}.")
    return datos


def construir_mensaje(config, destinos, asunto, cuerpo, pdf, nombre_pdf, cuerpo_html=None):
    """Un único mensaje con todas las direcciones del club en "Para" y el PDF adjunto.

    El cuerpo va en texto plano y, si se da ``cuerpo_html``, también en HTML (multipart/alternative).
    """
    msg = EmailMessage()
    msg["From"] = config["remitente"]
    msg["To"] = ", ".join(destinos)
    msg["Subject"] = asunto
    msg.set_content(cuerpo)
    if cuerpo_html:
        msg.add_alternative(cuerpo_html, subtype="html")
    msg.add_attachment(pdf, maintype="application", subtype="pdf", filename=nombre_pdf)
    return msg


def enviar(config, mensaje, fabrica_smtp=smtplib.SMTP, fabrica_ssl=smtplib.SMTP_SSL):
    """Envía el mensaje por TLS (SMTPS en el puerto 465; STARTTLS en los demás)."""
    puerto = int(config["puerto"])
    if puerto == 465:
        servidor = fabrica_ssl(config["servidor"], puerto, timeout=30)
    else:
        servidor = fabrica_smtp(config["servidor"], puerto, timeout=30)
    with servidor:
        if puerto != 465:
            servidor.starttls()
        servidor.login(config["usuario"], config["contrasena"])
        servidor.send_message(mensaje)
