from email.message import EmailMessage
import logging
from typing import Protocol
from urllib.parse import urlencode
import smtplib

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)


class EmailSender(Protocol):
    @property
    def is_configured(self) -> bool: ...

    def send_verification(self, email: str, token: str) -> None: ...

    def send_password_reset(self, email: str, token: str) -> None: ...


class SMTPEmailService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def is_configured(self) -> bool:
        return all(
            (
                self.settings.smtp_host,
                self.settings.email_from,
                self.settings.frontend_base_url,
            )
        )

    def send_verification(self, email: str, token: str) -> None:
        link = self._frontend_link("/auth/verify-email", token)
        self._send(email, "Verify your T2S account", f"Verify your email address: {link}")

    def send_password_reset(self, email: str, token: str) -> None:
        link = self._frontend_link("/auth/reset-password", token)
        self._send(email, "Reset your T2S password", f"Reset your password: {link}")

    def _frontend_link(self, path: str, token: str) -> str:
        if not self.is_configured:
            raise ServiceUnavailableError("Email delivery is not configured.")
        return (
            f"{self.settings.frontend_base_url.rstrip('/')}{path}?"
            f"{urlencode({'token': token})}"
        )

    def _send(self, recipient: str, subject: str, body: str) -> None:
        if not self.is_configured:
            raise ServiceUnavailableError("Email delivery is not configured.")
        if self.settings.is_production and not (
            self.settings.smtp_starttls or self.settings.smtp_use_ssl
        ):
            raise ServiceUnavailableError("Secure SMTP transport is required in production.")
        message = EmailMessage()
        message["From"] = self.settings.email_from
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)
        try:
            smtp_client = smtplib.SMTP_SSL if self.settings.smtp_use_ssl else smtplib.SMTP
            with smtp_client(self.settings.smtp_host, self.settings.smtp_port, timeout=10) as smtp:
                if self.settings.smtp_starttls and not self.settings.smtp_use_ssl:
                    smtp.starttls()
                if self.settings.smtp_user:
                    password = self.settings.smtp_password
                    smtp.login(
                        self.settings.smtp_user,
                        password.get_secret_value() if password else "",
                    )
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException) as exc:
            logger.exception(
                "SMTP email delivery failed",
                extra={"recipient": recipient, "subject": subject},
            )
            raise ServiceUnavailableError("Email delivery is unavailable.") from exc


class DevelopmentEmailService:
    """Local-only mail outbox: deliver real verification links to the backend console."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.verification_tokens: dict[str, str] = {}
        self.password_reset_tokens: dict[str, str] = {}

    @property
    def is_configured(self) -> bool:
        return not self.settings.is_production and bool(self.settings.frontend_base_url)

    def send_verification(self, email: str, token: str) -> None:
        self.verification_tokens[email] = token
        self._deliver(email, "Verify your T2S account", "/auth/verify-email", token)

    def send_password_reset(self, email: str, token: str) -> None:
        self.password_reset_tokens[email] = token
        self._deliver(email, "Reset your T2S password", "/auth/reset-password", token)

    def _deliver(self, email: str, subject: str, path: str, token: str) -> None:
        if not self.is_configured:
            raise ServiceUnavailableError("Local email delivery is not configured.")
        link = f"{self.settings.frontend_base_url.rstrip('/')}{path}?{urlencode({'token': token})}"
        logger.info("Development email outbox: to=%s subject=%s link=%s", email, subject, link)
