
import hashlib
import hmac

from flask import g, session, jsonify, current_app
from backend.src.database.database import fetch_all
from backend.src.security.validaciones import entero_valido


def generar_firma_credenciales(contrasenia_hash):

    clave = current_app.config["SECRET_KEY"]

    if isinstance(clave, str):
        clave = clave.encode("utf-8")

    return hmac.new(
        clave,
        contrasenia_hash.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


def obtener_usuario_autenticado():

    idusuario = session.get("idusuario")
    firma_sesion = session.get("firma_credenciales")

    if (
        not entero_valido(idusuario, 1)
        or not isinstance(firma_sesion, str)
        or not firma_sesion.isascii()
    ):
        session.clear()
        return None

    usuarios = fetch_all(
        """
        SELECT idusuario, nombre, mail, rol, contrasenia
        FROM usuario
        WHERE idusuario = %s
        """,
        (idusuario,)
    )

    if not usuarios:
        session.clear()
        return None

    usuario = usuarios[0]

    firma_actual = generar_firma_credenciales(
        usuario["contrasenia"]
    )

    if not hmac.compare_digest(firma_sesion, firma_actual):
        session.clear()
        return None

    # No devolver el hash de la contraseña
    usuario.pop("contrasenia")

    return usuario


def exigir_autenticacion():

    usuario = obtener_usuario_autenticado()

    if usuario is None:
        return jsonify({
            "error": "Debes iniciar sesion"
        }), 401

    g.usuario = usuario

    return None


def es_administrador():

    usuario = g.get("usuario")

    return (
        usuario is not None
        and usuario["rol"] == "Administrador"
    )


def exigir_administrador():

    if not es_administrador():
        return jsonify({
            "error": "No tienes permisos de administrador"
        }), 403

    return None


def exigir_acceso_usuario(idusuario):

    usuario = g.get("usuario")

    if usuario is None:
        return jsonify({
            "error": "Debes iniciar sesion"
        }), 401

    if es_administrador():
        return None

    if usuario["idusuario"] != idusuario:
        return jsonify({
            "error": "No tienes permisos para acceder a este usuario"
        }), 403

    return None


def exigir_acceso_carrito(idcarrito):

    usuario = g.get("usuario")

    if usuario is None:
        return jsonify({
            "error": "Debes iniciar sesion"
        }), 401

    carritos = fetch_all(
        """
        SELECT idusuario
        FROM carrito
        WHERE idcarrito = %s
        """,
        (idcarrito,)
    )

    if not carritos:
        return jsonify({
            "error": "Carrito no encontrado"
        }), 404

    return exigir_acceso_usuario(carritos[0]["idusuario"])
