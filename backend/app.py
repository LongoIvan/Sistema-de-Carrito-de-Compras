
from flask import Flask, request, jsonify, session

from backend.config import Config
from backend.src.security.validaciones import entero_valido
from backend.src.security.limiter import limiter
from backend.src.security.csrf import verificar_token_csrf

from backend.src.controllers.controller_carrito import carritos_bp
from backend.src.controllers.controller_item_carrito import items_carrito_bp
from backend.src.controllers.controller_productos import productos_bp
from backend.src.controllers.controller_usuarios import usuarios_bp

from backend.src.security.auth import (
    exigir_autenticacion,
    exigir_administrador,
    exigir_acceso_usuario,
    exigir_acceso_carrito
)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    if not app.config["DATABASE_URL"]:
        raise RuntimeError(
            "Define DATABASE_URL en el archivo .env antes de iniciar Flask."
        )

    if not app.config["SECRET_KEY"]:
        raise RuntimeError(
            "Define SECRET_KEY en el archivo .env antes de iniciar Flask."
        )

    limiter.init_app(app)

    @app.errorhandler(429)
    def limite_de_solicitudes(error):
        return jsonify({
            "error": "Demasiados intentos. Espera un momento antes de volver a intentar."
        }), 429

    @app.errorhandler(413)
    def solicitud_demasiado_grande(error):
        return jsonify({
            "error": "La solicitud supera el tamaño maximo permitido"
        }), 413

    app.register_blueprint(usuarios_bp)
    app.register_blueprint(productos_bp)
    app.register_blueprint(carritos_bp)
    app.register_blueprint(items_carrito_bp)

    @app.before_request
    def controlar_acceso():

        endpoint = request.endpoint

        if endpoint is None or endpoint == "static":
            return None

        endpoints_publicos = {
            "usuarios.login_usuario",
            "usuarios.consultar_sesion"
        }

        if endpoint == "usuarios.logout_usuario":

            error = exigir_autenticacion()

            if error is not None:
                return error

            return verificar_token_csrf()

        if endpoint in endpoints_publicos:
            return None

        error = exigir_autenticacion()

        if error is not None:
            return error

        # Proteger solicitudes que modifican informacion
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            error = verificar_token_csrf()

            if error is not None:
                return error

        parametros = request.view_args or {}

        # Validar identificadores de la URL
        for clave in ("id", "idusuario", "idcarrito", "iditem"):
            if clave in parametros:
                if not entero_valido(parametros[clave], 1):
                    return jsonify({
                        "error": "Identificador fuera de rango"
                    }), 400

        # Permisos de productos
        if request.blueprint == "productos":

            if request.method in ("GET", "HEAD"):
                return None

            return exigir_administrador()

        # Permisos de usuarios
        elif request.blueprint == "usuarios":

            if endpoint in {
                "usuarios.agregar_usuario",
                "usuarios.eliminar_usuario"
            }:
                return exigir_administrador()

            if "id" in parametros:
                return exigir_acceso_usuario(parametros["id"])

        # Permisos de carritos
        elif request.blueprint == "carritos":

            if endpoint == "carritos.crear_carrito":

                datos = request.get_json(silent=True)

                if not isinstance(datos, dict):
                    return jsonify({
                        "error": "Datos incompletos"
                    }), 400

                idusuario = datos.get("idusuario")

                if not entero_valido(idusuario, 1):
                    return jsonify({
                        "error": "ID de usuario invalido"
                    }), 400

                return exigir_acceso_usuario(idusuario)

            if "idusuario" in parametros:
                return exigir_acceso_usuario(
                    parametros["idusuario"]
                )

            if "id" in parametros:
                return exigir_acceso_carrito(
                    parametros["id"]
                )

        # Permisos de items
        elif request.blueprint == "items_carrito":

            if "idcarrito" in parametros:
                return exigir_acceso_carrito(
                    parametros["idcarrito"]
                )

        # Denegar accesos sin una regla de autorizacion
        return jsonify({
            "error": "Acceso no autorizado"
        }), 403

    @app.after_request
    def agregar_encabezados_seguridad(response):

        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"

        if (
            request.endpoint in {
                "usuarios.login_usuario",
                "usuarios.consultar_sesion"
            }
            and response.status_code == 200
        ):
            token = session.get("csrf_token")

            if token:
                response.headers["X-CSRF-Token"] = token

        return response

    return app


app = create_app()
