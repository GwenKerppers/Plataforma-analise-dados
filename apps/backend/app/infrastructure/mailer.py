"""Envio de e-mails por trás de uma interface. Hoje só existe o adaptador de desenvolvimento."""

import logging
from typing import Protocol

from app.core.config import get_settings

logger = logging.getLogger("app.mailer")


class EmailSender(Protocol):
    def send_password_reset(self, *, to: str, link: str) -> None: ...


class LogEmailSender:
    """SOMENTE DESENVOLVIMENTO. Não envia e-mail: grava o link no log para ser copiado.

    Registrar um link com token contraria a regra geral de logs; por isso este adaptador é
    recusado fora do ambiente de desenvolvimento (ver Settings). Um adaptador real (SMTP ou
    serviço de e-mail) deve substituí-lo antes de qualquer uso além do estudo.
    """

    def send_password_reset(self, *, to: str, link: str) -> None:
        logger.warning(
            "[DEV] e-mail NÃO enviado; link de redefinição de senha",
            extra={"context": {"to": to, "link": link}},
        )


def get_email_sender() -> EmailSender:
    backend = get_settings().email_backend
    if backend == "log":
        return LogEmailSender()
    raise RuntimeError(f"EMAIL_BACKEND desconhecido: {backend!r}")
