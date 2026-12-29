"""Único lugar donde se envían correos.
Prueba rápida (desde bar_backend):  python -m app.envio tucorreo@gmail.com
"""
import os
import smtplib
import sys
import traceback
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / "correo.env")


def send_email(to_email, subject, html_content, adjuntos=None):
    """Devuelve True si el correo salió y False si falló (el motivo queda en el log).
    adjuntos: lista de (nombre_archivo, texto)."""
    usuario = os.getenv("EMAIL_USER")
    clave = os.getenv("EMAIL_PASS")
    host = os.getenv("EMAIL_HOST", "smtp.gmail.com")
    puerto = int(os.getenv("EMAIL_PORT", "587"))
    if not usuario or not clave or not to_email:
        print(f"❌ Correo no enviado: faltan EMAIL_USER / EMAIL_PASS en app/correo.env o destinatario ({to_email})")
        return False

    msg = MIMEMultipart("mixed")
    msg["From"] = usuario
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(html_content, "html", "utf-8"))
    for nombre, texto in adjuntos or []:
        parte = MIMEApplication(texto.encode("utf-8-sig"), Name=nombre)
        parte.add_header("Content-Disposition", "attachment", filename=nombre)
        msg.attach(parte)

    try:
        with smtplib.SMTP(host, puerto, timeout=30) as server:
            server.starttls()
            server.login(usuario, clave)
            server.send_message(msg)
        print(f"✅ Correo enviado a {to_email}: {subject}")
        return True
    except Exception:
        print(f"❌ Falló el correo a {to_email}: {subject}")
        traceback.print_exc()
        return False


if __name__ == "__main__":
    send_email(sys.argv[1], "Prueba ControlAS", "<h2>El correo funciona ✅</h2>")
