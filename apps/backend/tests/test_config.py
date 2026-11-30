import logging

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.infrastructure.mailer import LogEmailSender

GOOD_SECRET = "x" * 40


def make(**overrides) -> Settings:
    values = {"jwt_secret": GOOD_SECRET, **overrides}
    return Settings(_env_file=None, **values)


def test_development_defaults_are_accepted():
    settings = make()
    assert settings.environment == "development"
    assert settings.cookie_secure is False


def test_secret_must_be_long_enough():
    with pytest.raises(ValidationError):
        make(jwt_secret="curto")


def test_placeholder_secret_is_rejected_outside_development():
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        make(environment="production", jwt_secret="change-me-" + "y" * 30)


def test_dev_mailer_is_rejected_outside_development():
    with pytest.raises(ValidationError, match="EMAIL_BACKEND"):
        make(environment="production")


def test_cookies_are_secure_outside_development():
    # Em "staging" o mailer de desenvolvimento seria recusado; por isso trocamos o valor
    # depois da validação, só para observar a propriedade.
    settings = make().model_copy(update={"environment": "staging"})
    assert settings.cookie_secure is True


def test_dev_mailer_logs_the_link(caplog: pytest.LogCaptureFixture):
    with caplog.at_level(logging.WARNING, logger="app.mailer"):
        LogEmailSender().send_password_reset(to="ana@exemplo.com", link="http://x/y#token=abc")

    record = caplog.records[0]
    assert "[DEV]" in record.getMessage()
    assert getattr(record, "context") == {"to": "ana@exemplo.com", "link": "http://x/y#token=abc"}
