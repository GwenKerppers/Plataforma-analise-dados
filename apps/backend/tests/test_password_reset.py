from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.authentication.models import PasswordResetToken
from app.modules.users.models import User

EMAIL = "ana@exemplo.com"
PASSWORD = "senha-bem-longa-123"
NEW_PASSWORD = "nova-senha-bem-longa-456"
GENERIC = "Se o e-mail informado estiver cadastrado, enviaremos um link para redefinir a senha."


def register(client: TestClient) -> None:
    created = client.post(
        "/api/v1/auth/register",
        json={"email": EMAIL, "password": PASSWORD, "full_name": "Ana"},
    )
    assert created.status_code == 201


def login(client: TestClient, password: str):
    return client.post("/api/v1/auth/login", json={"email": EMAIL, "password": password})


def request_reset(client: TestClient, email: str = EMAIL):
    return client.post("/api/v1/auth/password-reset/request", json={"email": email})


def confirm(client: TestClient, token: str, password: str = NEW_PASSWORD):
    return client.post(
        "/api/v1/auth/password-reset/confirm", json={"token": token, "new_password": password}
    )


def token_from(link: str) -> str:
    assert "#token=" in link
    return link.split("#token=", 1)[1]


def requested_token(client: TestClient, outbox) -> str:
    assert request_reset(client).status_code == 202
    return token_from(outbox.sent[-1][1])


# ---------- pedido ----------


def test_request_sends_link_with_token_in_fragment(
    client: TestClient, outbox, db: Session
):
    register(client)
    response = request_reset(client)

    assert response.status_code == 202
    assert response.json() == {"message": GENERIC}
    assert len(outbox.sent) == 1
    to, link = outbox.sent[0]
    assert to == EMAIL
    assert link.startswith("http://localhost:5173/reset-password#token=")

    stored = db.scalars(select(PasswordResetToken)).all()
    assert len(stored) == 1
    assert len(stored[0].token_hash) == 64
    assert token_from(link) not in stored[0].token_hash  # só o hash é guardado


def test_request_for_unknown_email_is_indistinguishable(
    client: TestClient, outbox
):
    register(client)
    known = request_reset(client)
    unknown = request_reset(client, "ninguem@exemplo.com")

    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert [to for to, _ in outbox.sent] == [EMAIL]  # nada enviado ao e-mail inexistente


def test_inactive_user_receives_no_email(
    client: TestClient, outbox, db: Session
):
    register(client)
    db.execute(update(User).values(is_active=False))
    db.expire_all()

    assert request_reset(client).status_code == 202
    assert outbox.sent == []


def test_new_request_invalidates_previous_link(
    client: TestClient, outbox
):
    register(client)
    first = requested_token(client, outbox)
    second = requested_token(client, outbox)

    assert confirm(client, first).status_code == 400
    assert confirm(client, second).status_code == 204


# ---------- confirmação ----------


def test_confirm_changes_password(client: TestClient, outbox):
    register(client)
    token = requested_token(client, outbox)

    assert confirm(client, token).status_code == 204

    assert login(client, NEW_PASSWORD).status_code == 200
    assert login(client, PASSWORD).status_code == 401


def test_confirm_revokes_existing_sessions(client: TestClient, outbox):
    register(client)
    assert login(client, PASSWORD).status_code == 200  # guarda o cookie de renovação
    token = requested_token(client, outbox)

    assert confirm(client, token).status_code == 204

    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_token_is_single_use(client: TestClient, outbox):
    register(client)
    token = requested_token(client, outbox)

    assert confirm(client, token).status_code == 204
    again = confirm(client, token, "outra-senha-bem-longa-789")
    assert again.status_code == 400
    assert again.json()["code"] == "invalid_reset_token"
    assert login(client, NEW_PASSWORD).status_code == 200  # a segunda tentativa não mudou nada


def test_expired_token_is_rejected(
    client: TestClient, outbox, db: Session
):
    register(client)
    token = requested_token(client, outbox)
    db.execute(
        update(PasswordResetToken).values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
    )
    db.expire_all()

    response = confirm(client, token)
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_reset_token"


def test_unknown_token_is_rejected_like_an_expired_one(client: TestClient):
    response = confirm(client, "token-que-nunca-existiu-abcdefghij")
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_reset_token"


def test_weak_password_does_not_consume_the_token(
    client: TestClient, outbox
):
    register(client)
    token = requested_token(client, outbox)

    assert confirm(client, token, "curta").status_code == 422
    assert confirm(client, token).status_code == 204
