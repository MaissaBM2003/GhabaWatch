"""Format academic alerts and submit using authenticated TLS SMTP."""
import argparse
from dataclasses import dataclass, field
from email.headerregistry import Address
from email.errors import HeaderParseError
from email.message import EmailMessage
import os
import re
import smtplib
import ssl
from uuid import uuid4


@dataclass(frozen=True)
class SMTPSettings:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    recipient: str
    security: str

    @classmethod
    def from_env(cls):
        fields = [os.getenv(key) for key in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "ALERT_RECIPIENT")]
        if not all(fields):
            raise ValueError("SMTP_HOST, SMTP_USER, SMTP_PASSWORD et ALERT_RECIPIENT sont requis")
        host, user, password, recipient = fields
        host = host.strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host):
            raise ValueError("SMTP_HOST doit être un nom DNS ou une adresse IPv4")
        user, recipient = _mailbox(user), _mailbox(recipient)
        allowed = frozenset(_mailbox(value) for value in
                            os.getenv("ALERT_APPROVED_RECIPIENTS", "").split(",") if value.strip())
        if recipient not in allowed:
            raise ValueError("ALERT_RECIPIENT absent de la liste ALERT_APPROVED_RECIPIENTS")
        security = os.getenv("SMTP_SECURITY", "starttls").strip().lower()
        if security not in {"tls", "starttls"}:
            raise ValueError("SMTP_SECURITY doit être tls ou starttls")
        try:
            port = int(os.getenv("SMTP_PORT", "465" if security == "tls" else "587"))
        except ValueError:
            raise ValueError("SMTP_PORT doit être un entier entre 1 et 65535") from None
        if not 1 <= port <= 65535:
            raise ValueError("SMTP_PORT doit être un entier entre 1 et 65535")
        return cls(host, port, user, password, recipient, security)


def _mailbox(value: str) -> str:
    value = value.strip()
    try:
        address = Address(addr_spec=value)
    except (HeaderParseError, ValueError):
        raise ValueError("Configuration SMTP : adresse mail simple invalide") from None
    if not address.username or not address.domain or address.addr_spec != value:
        raise ValueError("Configuration SMTP : adresse mail simple invalide")
    return f"{address.username}@{address.domain.lower()}"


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
    server = None
    try:
        try:
            if config.security == "tls":
                server = smtplib.SMTP_SSL(config.host, config.port, timeout=25, context=context)
            else:
                server = smtplib.SMTP(config.host, config.port, timeout=25)
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
            server.login(config.user, config.password)
        except (smtplib.SMTPServerDisconnected, TimeoutError, ConnectionError, ssl.SSLError) as exc:
            raise smtplib.SMTPConnectError(421, b"SMTP transport unavailable before submission") from exc
        if server.send_message(mail):
            raise smtplib.SMTPRecipientsRefused({})
    finally:
        # QUIT failure after DATA acceptance must not turn an accepted delivery into a retry.
        if server is not None:
            try:
                server.quit()
            except (OSError, smtplib.SMTPException):
                server.close()


def main() -> None:
    from .config import load_settings

    parser = argparse.ArgumentParser(description="Valider SMTP ou envoyer un unique message technique autorisé.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--send-test", action="store_true")
    parser.add_argument("--approve-email", action="store_true")
    args = parser.parse_args()
    load_settings()
    if args.send_test and (not args.approve_email or os.getenv("DRY_RUN", "true").strip().lower() != "false"):
        parser.error("--send-test requiert DRY_RUN=false et --approve-email")
    config = SMTPSettings.from_env()
    if args.check:
        print("Configuration SMTP valide. Contrôle local uniquement.")
        return
    mail = EmailMessage()
    mail["From"], mail["To"] = config.user, config.recipient
    mail["Subject"] = "GhabaWatch — test technique SMTP autorisé"
    mail["Message-ID"] = f"<test-{uuid4()}@alerts.ghabawatch.invalid>"
    mail.set_content("Message de test du transport GhabaWatch. Aucun événement incendie associé.")
    try:
        submit(mail, config)
    except (OSError, smtplib.SMTPException) as error:
        raise SystemExit(f"Test SMTP non confirmé ({type(error).__name__}). Vérifier le prestataire "
                         f"avec le Message-ID {mail['Message-ID']} avant tout nouvel essai.") from None
    print(f"Message accepté par SMTP. Vérifier la réception avec {mail['Message-ID']}")


if __name__ == "__main__":
    main()
