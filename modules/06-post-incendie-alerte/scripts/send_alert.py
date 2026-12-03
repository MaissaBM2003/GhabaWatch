"""Format academic alerts and submit using authenticated TLS SMTP."""
from dataclasses import dataclass
from email.message import EmailMessage
import os
import smtplib
import ssl


@dataclass(frozen=True)
class SMTPSettings:
    host: str
    port: int
    user: str
    password: str
    recipient: str
    security: str

    @classmethod
    def from_env(cls):
        fields = [os.getenv(key) for key in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "ALERT_RECIPIENT")]
        if not all(fields):
            raise ValueError("SMTP_HOST, SMTP_USER, SMTP_PASSWORD et ALERT_RECIPIENT sont requis")
        host, user, password, recipient = fields
        security = os.getenv("SMTP_SECURITY", "starttls").strip().lower()
        if security not in {"tls", "starttls"}:
            raise ValueError("SMTP_SECURITY doit être tls ou starttls")
        return cls(host, int(os.getenv("SMTP_PORT", "465" if security == "tls" else "587")),
                   user, password, recipient, security)


def message(alert: dict, config: SMTPSettings | None = None) -> EmailMessage:
    mail = EmailMessage()
    mail["From"] = config.user if config else "simulation@example.invalid"
    mail["To"] = config.recipient if config else "simulation@example.invalid"
    mail["Subject"] = f"GhabaWatch • Point chaud près de {alert['village_name']}"
    mail["Message-ID"] = f"<{alert['alert_id']}@alerts.ghabawatch.invalid>"
    lat, lon = alert["fire_latitude"], alert["fire_longitude"]
    confidence = {"low": "faible", "nominal": "nominale", "high": "élevée"}.get(alert["confidence"], "inconnue")
    mail.set_content(
        f"GhabaWatch — {alert['processing_mode']}\n\n"
        f"Localité : {alert['village_name']}\nDistance : {alert['distance_m']:.2f} m\n"
        f"Coordonnées : {lat:.6f}, {lon:.6f}\nDate UTC : {alert['detected_at_utc']}\n"
        f"Satellite : {alert['satellite']}\nConfiance : {confidence}\nSource : {alert['source']}\n"
        f"Carte : https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lon:.6f}#map=14/{lat:.6f}/{lon:.6f}\n\n"
        "Prototype académique. Un point chaud satellitaire ne constitue pas une confirmation officielle d’incendie."
    )
    return mail


def submit(mail: EmailMessage, config: SMTPSettings) -> None:
    context = ssl.create_default_context()
    if config.security == "tls":
        server = smtplib.SMTP_SSL(config.host, config.port, timeout=25, context=context)
    else:
        server = smtplib.SMTP(config.host, config.port, timeout=25)
    try:
        if config.security == "starttls":
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
        server.login(config.user, config.password)
        if server.send_message(mail):
            raise smtplib.SMTPRecipientsRefused({})
    finally:
        # QUIT failure after DATA acceptance must not turn an accepted delivery into a retry.
        try:
            server.quit()
        except (OSError, smtplib.SMTPException):
            server.close()
