from pydantic import SecretStr

from app.core.config import Settings
from app.services.email_service import DevelopmentEmailService, SMTPEmailService


def test_smtp_email_service_is_configured_when_all_fields_set():
    settings = Settings(
        _env_file=None,
        app_env="production",
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_user="user",
        smtp_password=SecretStr("pass"),
        email_from="noreply@example.com",
        frontend_base_url="https://example.com",
        smtp_starttls=True,
        smtp_use_ssl=False,
        jwt_secret_key=SecretStr("production-jwt-secret-key-with-at-least-32-bytes"),
        rate_limit_key_secret=SecretStr("unit-test-rate-limit-secret-with-32-bytes"),
        redis_url=SecretStr("redis://localhost:6379/0"),
    )
    sender = SMTPEmailService(settings)
    assert sender.is_configured is True


def test_smtp_email_service_not_configured_without_smtp_host():
    settings = Settings(
        _env_file=None,
        app_env="development",
        smtp_host="",
        email_from="noreply@example.com",
        frontend_base_url="https://example.com",
        jwt_secret_key=SecretStr("production-jwt-secret-key-with-at-least-32-bytes"),
        rate_limit_key_secret=SecretStr("unit-test-rate-limit-secret-with-32-bytes"),
    )
    sender = SMTPEmailService(settings)
    assert sender.is_configured is False


def test_smtp_email_service_not_configured_without_email_from():
    settings = Settings(
        _env_file=None,
        app_env="development",
        smtp_host="smtp.example.com",
        email_from="",
        frontend_base_url="https://example.com",
        jwt_secret_key=SecretStr("production-jwt-secret-key-with-at-least-32-bytes"),
        rate_limit_key_secret=SecretStr("unit-test-rate-limit-secret-with-32-bytes"),
    )
    sender = SMTPEmailService(settings)
    assert sender.is_configured is False


def test_smtp_email_service_not_configured_without_frontend_base_url():
    settings = Settings(
        _env_file=None,
        app_env="development",
        smtp_host="smtp.example.com",
        email_from="noreply@example.com",
        frontend_base_url="",
        jwt_secret_key=SecretStr("production-jwt-secret-key-with-at-least-32-bytes"),
        rate_limit_key_secret=SecretStr("unit-test-rate-limit-secret-with-32-bytes"),
    )
    sender = SMTPEmailService(settings)
    assert sender.is_configured is False


def test_development_email_service_not_configured_in_production():
    settings = Settings(
        _env_file=None,
        app_env="production",
        frontend_base_url="https://example.com",
        jwt_secret_key=SecretStr("production-jwt-secret-key-with-at-least-32-bytes"),
        rate_limit_key_secret=SecretStr("unit-test-rate-limit-secret-with-32-bytes"),
        redis_url=SecretStr("redis://localhost:6379/0"),
        smtp_host="smtp.example.com",
        email_from="noreply@example.com",
    )
    sender = DevelopmentEmailService(settings)
    assert sender.is_configured is False


def test_development_email_service_configured_in_development():
    settings = Settings(
        _env_file=None,
        app_env="development",
    )
    sender = DevelopmentEmailService(settings)
    assert sender.is_configured is True


def test_development_email_service_defaults_frontend_url_to_localhost():
    settings = Settings(_env_file=None, app_env="development")
    assert settings.frontend_base_url == "http://localhost:3000"
