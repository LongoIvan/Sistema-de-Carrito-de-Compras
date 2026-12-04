import secrets
import hmac
from flask import session, request, jsonify


def generar_token_csrf():
    token = secrets.token_urlsafe(32)
    session["csrf_token"] = token
    return token


def verificar_token_csrf():
    token_sesion = session.get("csrf_token")
    token_recibido = request.headers.get("X-CSRF-Token")

    if (
        not isinstance(token_sesion, str)
        or not isinstance(token_recibido, str)
        or not token_recibido.isascii()
        or not hmac.compare_digest(token_sesion, token_recibido)
    ):
        return jsonify({
            "error": "Token CSRF ausente o invalido"
        }), 403

    return None