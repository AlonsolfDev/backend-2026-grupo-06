"""Aserciones críticas de recuperación de contraseña (pauta 5.6 y 5.7).

Cubre token alterado, expirado, de otro propósito y cambio de usuario.
"""

from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import jwt

from app.domain.entities import PropositoToken
from app.infrastructure.config import ALGORITHM, SECRET_KEY
from app.infrastructure.security.tokens import generar_jti
from app.infrastructure.seeders.seed import PASSWORD_DEMO

DOCENTE = {"correo": "ana@uct.cl", "password": PASSWORD_DEMO}
ADMIN = {"correo": "admin@uct.cl", "password": PASSWORD_DEMO}
NUEVA = "Nueva.Clave.2026!"


def _solicitar_token(client, correo="ana@uct.cl") -> str:
    respuesta = client.post("/auth/recuperacion/solicitar", json={"correo": correo})
    assert respuesta.status_code == 202, respuesta.text
    enlace = respuesta.json()["enlace_recuperacion"]
    return parse_qs(urlparse(enlace).query)["token"][0]


def _restablecer(client, token: str, password: str = NUEVA, **extra):
    body = {"token": token, "password_nueva": password}
    body.update(extra)
    return client.post("/auth/recuperacion/restablecer", json=body)


def test_jwt_recuperacion_alterado_se_rechaza(client):
    token = _solicitar_token(client)
    alterado = token[:-1] + ("A" if token[-1] != "A" else "B")

    respuesta = _restablecer(client, alterado)

    assert respuesta.status_code == 401
    assert "inválido" in respuesta.json()["error"]["message"]
    # La contraseña original sigue vigente.
    assert client.post("/auth/login", json=DOCENTE).status_code == 200


def test_jwt_recuperacion_expirado_se_rechaza(client):
    ahora = datetime.now(UTC)
    payload = {
        "sub": "2",
        "tipo": PropositoToken.RECUPERACION.value,
        "jti": generar_jti(),
        "iat": ahora - timedelta(minutes=30),
        "exp": ahora - timedelta(minutes=15),
    }
    expirado = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

    respuesta = _restablecer(client, expirado)

    assert respuesta.status_code == 401
    assert "expir" in respuesta.json()["error"]["message"]
    assert client.post("/auth/login", json=DOCENTE).status_code == 200


def test_jwt_de_acceso_no_sirve_para_recuperacion(client):
    login = client.post("/auth/login", json=DOCENTE)
    assert login.status_code == 200
    access = login.json()["access_token"]

    respuesta = _restablecer(client, access)

    assert respuesta.status_code == 401
    assert "propósito" in respuesta.json()["error"]["message"]
    assert client.post("/auth/login", json=DOCENTE).status_code == 200


def test_cambio_de_usuario_en_la_solicitud_no_altera_otra_cuenta(client):
    token = _solicitar_token(client)  # pertenece a ana (sub=2)
    respuesta = _restablecer(client, token, usuario_id=1)

    assert respuesta.status_code == 200
    # El administrador no se vio afectado por el campo extra.
    assert client.post("/auth/login", json=ADMIN).status_code == 200
    # La contraseña anterior de ana deja de servir y la nueva funciona.
    assert client.post("/auth/login", json=DOCENTE).status_code == 401
    assert (
        client.post(
            "/auth/login",
            json={"correo": DOCENTE["correo"], "password": NUEVA},
        ).status_code
        == 200
    )
