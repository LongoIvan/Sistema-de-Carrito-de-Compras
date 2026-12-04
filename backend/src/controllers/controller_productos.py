from flask import Blueprint, jsonify, request
from backend.src.security.validaciones import (
    MAX_ENTERO,
    MAX_NOMBRE_PRODUCTO,
    MAX_DESCRIPCION,
    entero_valido,
    precio_valido,
    texto_valido
)
from backend.src.database.database import fetch_all, execute_query
from backend.src.models.model_productos import Categoria
from psycopg2.errors import ForeignKeyViolation, RestrictViolation

productos_bp = Blueprint("productos", __name__)


@productos_bp.route("/api/productos", methods=["GET"])
def listar_productos():
    consulta = """
        SELECT idproducto, nombre, precio, stock,
               categoria, fecha, activo, descripcion
        FROM producto
    """

    productos = fetch_all(consulta)

    for producto in productos:
        if producto["fecha"] is not None:
            producto["fecha"] = producto["fecha"].isoformat()

        producto["precio"] = float(producto["precio"])

    return jsonify(productos), 200



@productos_bp.route("/api/productos/<int:id>/nombre", methods=["GET"])
def mostrar_nombre(id):
    consulta = "SELECT nombre FROM producto WHERE idproducto = %s"
    productos = fetch_all(consulta, (id,))

    if not productos:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({"nombre": productos[0]["nombre"]}), 200

@productos_bp.route("/api/productos/<int:id>/precio", methods=["GET"])
def mostrar_precio(id):
    consulta = "SELECT precio FROM producto WHERE idproducto = %s"
    productos = fetch_all(consulta, (id,))

    if not productos:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({"precio": float(productos[0]["precio"])}), 200

@productos_bp.route("/api/productos/<int:id>/stock", methods=["GET"])
def mostrar_stock(id):
    consulta = "SELECT stock FROM producto WHERE idproducto = %s"
    productos = fetch_all(consulta, (id,))

    if not productos:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({"stock": productos[0]["stock"]}), 200

@productos_bp.route("/api/productos/<int:id>/categoria", methods=["GET"])
def mostrar_categoria(id):
    consulta = "SELECT categoria FROM producto WHERE idproducto = %s"
    productos = fetch_all(consulta, (id,))

    if not productos:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({"categoria": productos[0]["categoria"]}), 200

@productos_bp.route("/api/productos/<int:id>/fecha", methods=["GET"])
def mostrar_fecha(id):
    consulta = "SELECT fecha FROM producto WHERE idproducto = %s"
    productos = fetch_all(consulta, (id,))

    if not productos:
        return jsonify({"error": "Producto no encontrado"}), 404

    fecha = productos[0]["fecha"]

    if fecha is not None:
        return jsonify({"fecha": fecha.isoformat()}), 200

    return jsonify({"fecha": None}), 200

@productos_bp.route("/api/productos/<int:id>/descripcion", methods=["GET"])
def mostrar_descripcion(id):
    consulta = "SELECT descripcion FROM producto WHERE idproducto = %s"
    productos = fetch_all(consulta, (id,))

    if not productos:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({"descripcion": productos[0]["descripcion"]}), 200


@productos_bp.route("/api/productos", methods=["POST"])
def agregar_productos():
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({"error": "JSON invalido"}), 400

    campos = ["nombre", "precio", "stock", "categoria", "descripcion"]

    for campo in campos:
        if campo not in datos:
            return jsonify({"error": f"Falta el campo {campo}"}), 400

    nombre = datos["nombre"]
    precio = datos["precio"]
    stock = datos["stock"]
    categoria = datos["categoria"]
    descripcion = datos["descripcion"]

    # Validar nombre
    if not texto_valido(nombre, MAX_NOMBRE_PRODUCTO):
        return jsonify({"error": "Nombre invalido"}), 400

    nombre = nombre.strip()

    # Validar precio
    if not precio_valido(precio):
        return jsonify({"error": "Precio invalido"}), 400

    # Validar stock
    if not entero_valido(stock):
        return jsonify({"error": "Stock invalido"}), 400

    
    # Validar categoria
    if not isinstance(categoria, str) or not categoria.strip():
        return jsonify({"error": "Categoria invalida"}), 400

    categoria = categoria.strip()

    categorias_validas = [categoria.value for categoria in Categoria]

    if categoria not in categorias_validas:
        return jsonify({
            "error": "Categoria no valida",
            "categorias_permitidas": categorias_validas
        }), 400

    # Validar descripcion
    if not texto_valido(descripcion, MAX_DESCRIPCION):
        return jsonify({"error": "Descripcion invalida"}), 400

    descripcion = descripcion.strip()

    # Determinar si el producto esta activo
    activo = stock > 0

    consulta = """
        INSERT INTO producto
        (nombre, precio, stock, categoria, fecha, activo, descripcion)
        VALUES (%s, %s, %s, %s, CURRENT_DATE, %s, %s)
    """

    execute_query(
        consulta,
        (nombre, precio, stock, categoria, activo, descripcion)
    )

    return jsonify({
        "mensaje": "Producto agregado correctamente",
        "nombre": nombre,
        "precio": precio,
        "stock": stock,
        "categoria": categoria,
        "activo": activo
    }), 201

@productos_bp.route("/api/productos/<int:id>/precio", methods=["PATCH"])
def modificar_precio(id):
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict) or "precio" not in datos:
        return jsonify({"error": "Datos incompletos"}), 400

    nuevo_precio = datos["precio"]

    if type(nuevo_precio) not in (int, float):
        return jsonify({"error": "El precio debe ser un numero"}), 400

    if not precio_valido(nuevo_precio):
        return jsonify({
            "error": "Precio fuera de rango o con mas de dos decimales"
        }), 400

    consulta = "UPDATE producto SET precio = %s WHERE idproducto = %s"

    filas = execute_query(consulta, (nuevo_precio, id))

    if filas == 0:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({
        "mensaje": "Precio actualizado correctamente",
        "precio": nuevo_precio
    }), 200

@productos_bp.route("/api/productos/<int:id>/stock", methods=["PATCH"])
def modificar_stock(id):
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict) or "stock" not in datos:
        return jsonify({"error": "Datos incompletos"}), 400

    nuevo_stock = datos["stock"]

    if type(nuevo_stock) is not int:
        return jsonify({"error": "El stock debe ser un numero entero"}), 400

    if not entero_valido(nuevo_stock):
        return jsonify({"error": "Stock fuera de rango"}), 400

    activo = nuevo_stock > 0

    consulta = """
        UPDATE producto
        SET stock = %s, activo = %s
        WHERE idproducto = %s
    """

    filas = execute_query(consulta, (nuevo_stock, activo, id))

    if filas == 0:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({
        "mensaje": "Stock actualizado correctamente",
        "stock": nuevo_stock,
        "activo": activo
    }), 200

@productos_bp.route("/api/productos/<int:id>/stock/agregar", methods=["PATCH"])
def agregar_stock(id):
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict) or "stock" not in datos:
        return jsonify({"error": "Datos incompletos"}), 400

    stock_agregar = datos["stock"]

    if type(stock_agregar) is not int:
        return jsonify({"error": "El stock debe ser un numero entero"}), 400

    if not entero_valido(stock_agregar, 1):
        return jsonify({"error": "Cantidad a agregar fuera de rango"}), 400

    consulta = """
        UPDATE producto
        SET stock = stock + %s, activo = TRUE
        WHERE idproducto = %s AND stock <= %s
    """

    filas = execute_query(
        consulta,
        (stock_agregar, id, MAX_ENTERO - stock_agregar)
    )

    if filas == 0:
        producto = fetch_all(
            "SELECT idproducto FROM producto WHERE idproducto = %s",
            (id,)
        )

        if producto:
            return jsonify({
                "error": "Se supera el stock maximo permitido"
            }), 400

        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({
        "mensaje": "Stock agregado correctamente",
        "cantidad_agregada": stock_agregar
    }), 200

@productos_bp.route("/api/productos/<int:id>/stock/quitar", methods=["PATCH"])
def quitar_stock(id):
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict) or "stock" not in datos:
        return jsonify({"error": "Datos incompletos"}), 400

    stock_quitar = datos["stock"]

    if type(stock_quitar) is not int:
        return jsonify({"error": "El stock debe ser un numero entero"}), 400

    if not entero_valido(stock_quitar, 1):
        return jsonify({"error": "Cantidad a quitar fuera de rango"}), 400

    consulta = """
        UPDATE producto
        SET stock = stock - %s,
            activo = (stock - %s > 0)
        WHERE idproducto = %s AND stock >= %s
    """

    filas = execute_query(
        consulta,
        (stock_quitar, stock_quitar, id, stock_quitar)
    )

    if filas == 0:
        producto = fetch_all(
            "SELECT idproducto FROM producto WHERE idproducto = %s",
            (id,)
        )

        if producto:
            return jsonify({"error": "Stock insuficiente"}), 400

        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({
        "mensaje": "Stock descontado correctamente",
        "cantidad_descontada": stock_quitar
    }), 200

@productos_bp.route("/api/productos/<int:id>/nombre", methods=["PATCH"])
def modificar_nombre(id):
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict) or "nombre" not in datos:
        return jsonify({"error": "Datos incompletos"}), 400

    nuevo_nombre = datos["nombre"]

    if type(nuevo_nombre) is not str:
        return jsonify({"error": "El nombre debe ser un texto"}), 400

    nuevo_nombre = nuevo_nombre.strip()

    if not texto_valido(nuevo_nombre, MAX_NOMBRE_PRODUCTO):
        return jsonify({"error": "Nombre invalido o demasiado largo"}), 400

    consulta = "UPDATE producto SET nombre = %s WHERE idproducto = %s"

    filas = execute_query(consulta, (nuevo_nombre, id))

    if filas == 0:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({
        "mensaje": "Nombre actualizado correctamente",
        "nombre": nuevo_nombre
    }), 200

@productos_bp.route("/api/productos/<int:id>/descripcion", methods=["PATCH"])
def modificar_descripcion(id):
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict) or "descripcion" not in datos:
        return jsonify({"error": "Datos incompletos"}), 400

    nueva_descripcion = datos["descripcion"]

    if type(nueva_descripcion) is not str:
        return jsonify({"error": "La descripcion debe ser un texto"}), 400

    nueva_descripcion = nueva_descripcion.strip()

    if not texto_valido(nueva_descripcion, MAX_DESCRIPCION):
        return jsonify({"error": "Descripcion invalida o demasiado larga"}), 400

    consulta = "UPDATE producto SET descripcion = %s WHERE idproducto = %s"

    filas = execute_query(consulta, (nueva_descripcion, id))

    if filas == 0:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({
        "mensaje": "Descripcion actualizada correctamente",
        "descripcion": nueva_descripcion
    }), 200

@productos_bp.route("/api/productos/<int:id>/categoria", methods=["PATCH"])
def modificar_categoria(id):
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict) or "categoria" not in datos:
        return jsonify({"error": "Datos incompletos"}), 400

    nueva_categoria = datos["categoria"]

    if type(nueva_categoria) is not str:
        return jsonify({"error": "La categoria debe ser un texto"}), 400

    nueva_categoria = nueva_categoria.strip()

    if not nueva_categoria:
        return jsonify({"error": "La categoria no puede estar vacia"}), 400

    categorias_validas = [categoria.value for categoria in Categoria]

    if nueva_categoria not in categorias_validas:
        return jsonify({
            "error": "Categoria no valida",
            "categorias_permitidas": categorias_validas
        }), 400

    consulta = "UPDATE producto SET categoria = %s WHERE idproducto = %s"

    filas = execute_query(consulta, (nueva_categoria, id))

    if filas == 0:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({
        "mensaje": "Categoria actualizada correctamente",
        "categoria": nueva_categoria
    }), 200

@productos_bp.route("/api/productos/<int:id>", methods=["DELETE"])
def eliminar_producto(id):

    consulta = "DELETE FROM producto WHERE idproducto = %s"

    try:
        filas = execute_query(consulta, (id,))
    except (ForeignKeyViolation, RestrictViolation):
        return jsonify({
            "error": "No se puede eliminar un producto asociado a carritos"
        }), 409

    if filas == 0:
        return jsonify({"error": "Producto no encontrado"}), 404

    return jsonify({
        "mensaje": "Producto eliminado correctamente",
        "idproducto": id
    }), 200