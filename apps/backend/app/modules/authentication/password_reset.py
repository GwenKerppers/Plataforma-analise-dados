import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import InvalidResetTokenError
from app.infrastructure.mailer import EmailSender
from app.modules.authentication.models import PasswordResetToken
from app.modules.authentication.repositories import PasswordResetRepository, SessionRepository
from app.modules.authentication.security import generate_reset_token, hash_password, hash_token
from app.modules.authentication.services import normalize_email
from app.modules.users.repositories import UserRepository

logger = logging.getLogger("app.auth")


class PasswordResetService:
    def __init__(self, db: Session, settings: Settings, sender: EmailSender) -> None:
        self.db = db
        self.settings = settings
        self.sender = sender
        self.users = UserRepository(db)
        self.resets = PasswordResetRepository(db)
        self.sessions = SessionRepository(db)

    def request_reset(self, email: str) -> None:
        """Gera o token e envia o link. Não informa a quem chamou se o e-mail existe."""
        user = self.users.get_by_email(normalize_email(email))
        if user is None or not user.is_active:
            return

        now = datetime.now(UTC)
        raw_token = generate_reset_token()
        self.resets.invalidate_unused_for_user(user.id, now)  # só o link mais novo vale
        self.resets.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=now + timedelta(minutes=self.settings.password_reset_ttl_minutes),
            )
        )
        self.db.commit()

        # O token vai no fragmento (#), que o navegador não envia ao servidor nem em Referer.
        link = f"{self.settings.frontend_base_url.rstrip('/')}/reset-password#token={raw_token}"
        try:
            self.sender.send_password_reset(to=user.email, link=link)
        except Exception:
            # Falha de envio não pode revelar (pela resposta) que o e-mail existe.
            logger.exception("falha ao enviar e-mail de redefinição de senha")

    def confirm_reset(self, *, token: str, new_password: str) -> None:
        now = datetime.now(UTC)
        record = self.resets.get_by_hash(hash_token(token), lock=True)
        if record is None or record.used_at is not None or record.expires_at <= now:
            raise InvalidResetTokenError()

        user = self.users.get_by_id(record.user_id)
        if user is None or not user.is_active:
            raise InvalidResetTokenError()

        user.password_hash = hash_password(new_password)
        self.resets.invalidate_unused_for_user(user.id, now)  # inclui o token usado agora
        # Quem tinha a senha antiga (ou um token roubado) perde todas as sessões.
        self.sessions.revoke_all_for_user(user.id, "logout", now)
        self.db.commit()
        logger.info("senha redefinida", extra={"context": {"user_id": str(user.id)}})
