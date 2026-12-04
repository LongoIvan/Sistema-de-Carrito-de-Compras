import os
import requests
import streamlit as st

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:5000")
TIMEOUT = 10


def _procesar_respuesta(response: requests.Response) -> dict:
    try:
        data = response.json()
    except ValueError:
        data = {"mensaje": response.text}

    return {
        "ok": response.ok,
        "status_code": response.status_code,
        "data": data,
    }

def _obtener_sesion_http() -> requests.Session:
    if "sesion_http" not in st.session_state:
        st.session_state["sesion_http"] = requests.Session()

    return st.session_state["sesion_http"]

def _request(method: str, endpoint: str, json_body: dict | None = None) -> dict:
    url = f"{BASE_URL.rstrip('/')}/{endpoint.lstrip('/')}"
    print(f"{method} {url}")
    try:
        sesion_http = _obtener_sesion_http()

        response = sesion_http.request(
            method=method,
            url=url,
            json=json_body,
            timeout=TIMEOUT,
        )
        token_csrf = response.headers.get("X-CSRF-Token")

        if token_csrf:
            sesion_http.headers["X-CSRF-Token"] = token_csrf

        if (
            endpoint.strip("/") == "api/usuario/logout"
            and response.ok
        ):
            sesion_http.headers.pop("X-CSRF-Token", None)

        resultado = _procesar_respuesta(response)

        rutas_sesion = {
            "api/usuario/login",
            "api/usuario/sesion",
            "api/usuario/logout"
        }

        if (
            resultado["status_code"] == 401
            and endpoint.strip("/") not in rutas_sesion
            and st.session_state.get("usuario_autenticado")
        ):
            _obtener_sesion_http().close()
            st.session_state.clear()
            st.rerun()

        return resultado
    except requests.RequestException as exc:
        return {
            "ok": False,
            "status_code": 0,
            "data": {"error": f"No se pudo conectar con la API: {exc}"},
        }


# =========================================================
# CONTROLADOR DE USUARIOS 
# =========================================================

def crear_usuario(nombre: str, mail: str, contrasenia: str) -> dict:
    payload = {
        "nombre": nombre,
        "mail": mail,
        "contrasenia": contrasenia,
    }
    return _request("POST", "api/usuario", json_body=payload)


def obtener_usuario(id_usuario: int) -> dict:
    return _request("GET", f"api/usuario/{id_usuario}")


def obtener_usuario_completo(id_usuario: int) -> dict:
    return _request("GET", f"api/usuario/{id_usuario}/completo")


def obtener_usuario_nombre(id_usuario: int) -> dict:
    return _request("GET", f"api/usuario/{id_usuario}/nombre")


def obtener_usuario_mail(id_usuario: int) -> dict:
    return _request("GET", f"api/usuario/{id_usuario}/mail")


def obtener_usuario_rol(id_usuario: int) -> dict:
    return _request("GET", f"api/usuario/{id_usuario}/rol")


def actualizar_usuario_nombre(id_usuario: int, nombre: str) -> dict:
    return _request("PATCH", f"api/usuario/{id_usuario}/nombre", json_body={"nombre": nombre})


def actualizar_usuario_mail(id_usuario: int, mail: str) -> dict:
    return _request("PATCH", f"api/usuario/{id_usuario}/mail", json_body={"mail": mail})


def actualizar_usuario_contrasenia(id_usuario: int, contrasenia: str) -> dict:
    return _request("PATCH", f"api/usuario/{id_usuario}/contrasenia", json_body={"contrasenia": contrasenia})


def eliminar_usuario(id_usuario: int) -> dict:
    return _request("DELETE", f"api/usuario/{id_usuario}")

def login_usuario(mail: str, contrasenia: str) -> dict:
    payload = {
        "mail": mail,
        "contrasenia": contrasenia
    }
    return _request("POST", "api/usuario/login", json_body=payload)


def obtener_sesion_usuario() -> dict:
    return _request("GET", "api/usuario/sesion")


def logout_usuario() -> dict:
    return _request("POST", "api/usuario/logout")


# =========================================================
# CONTROLADOR DE PRODUCTOS 
# =========================================================

def agregar_stock_producto(id_producto: int, stock: int) -> dict:
    return _request("PATCH", f"api/productos/{id_producto}/stock/agregar", json_body={"stock": stock})


def quitar_stock_producto(id_producto: int, stock: int) -> dict:
    return _request("PATCH", f"api/productos/{id_producto}/stock/quitar", json_body={"stock": stock})




def listar_productos() -> dict:
    return _request("GET", "/api/productos")

def obtener_producto_nombre(id_producto: int) -> dict:
    return _request("GET", f"api/productos/{id_producto}/nombre")


def obtener_producto_precio(id_producto: int) -> dict:
    return _request("GET", f"api/productos/{id_producto}/precio")


def obtener_producto_stock(id_producto: int) -> dict:
    return _request("GET", f"api/productos/{id_producto}/stock")


def obtener_producto_categoria(id_producto: int) -> dict:
    return _request("GET", f"api/productos/{id_producto}/categoria")


def obtener_producto_fecha(id_producto: int) -> dict:
    return _request("GET", f"api/productos/{id_producto}/fecha")


def obtener_producto_descripcion(id_producto: int) -> dict:
    return _request("GET", f"api/productos/{id_producto}/descripcion")


def crear_producto(payload: dict) -> dict:
    return _request("POST", "api/productos", json_body=payload)

def actualizar_producto_nombre(id_producto: int, nombre: str) -> dict:
    return _request("PATCH", f"api/productos/{id_producto}/nombre", json_body={"nombre": nombre})


def actualizar_producto_precio(id_producto: int, precio: float) -> dict:
    return _request("PATCH", f"api/productos/{id_producto}/precio", json_body={"precio": precio})


def actualizar_producto_stock(id_producto: int, stock: int) -> dict:
    return _request("PATCH", f"api/productos/{id_producto}/stock", json_body={"stock": stock})


def actualizar_producto_categoria(id_producto: int, categoria: str) -> dict:
    return _request("PATCH", f"api/productos/{id_producto}/categoria", json_body={"categoria": categoria})


def actualizar_producto_descripcion(id_producto: int, descripcion: str) -> dict:
    return _request("PATCH", f"api/productos/{id_producto}/descripcion", json_body={"descripcion": descripcion})


def eliminar_producto(id_producto: int) -> dict:
    return _request("DELETE", f"api/productos/{id_producto}")


# =========================================================
# CONTROLADOR DE CARRITOS 
# =========================================================

def crear_carrito(id_usuario: int) -> dict:
    return _request("POST", "api/carritos", json_body={"idusuario": id_usuario})


#Generado por ChatGPT
def listar_carritos_usuario(id_usuario: int) -> dict:
    return _request("GET", f"/api/carritos/usuario/{id_usuario}")

def obtener_carrito(id_carrito: int) -> dict:
    return _request("GET", f"api/carritos/{id_carrito}")


def obtener_total_carrito(id_carrito: int) -> dict:
    return _request("GET", f"api/carritos/{id_carrito}/total")


def obtener_items_carrito(id_carrito: int) -> dict:
    return _request("GET", f"api/carritos/{id_carrito}/items")


def finalizar_carrito(id_carrito: int) -> dict:
    return _request("PATCH", f"api/carritos/{id_carrito}/finalizar")


def cancelar_carrito(id_carrito: int) -> dict:
    return _request("PATCH", f"api/carritos/{id_carrito}/cancelar")




# =========================================================
# CONTROLADOR DE ÍTEMS DEL CARRITO 
# =========================================================

def agregar_item_carrito(id_carrito: int, id_producto: int, cantidad: int) -> dict:
    payload = {
        "idproducto": id_producto,
        "cantidad": cantidad,
    }
    return _request("POST", f"api/carritos/{id_carrito}/items", json_body=payload)


# --- Confirmar rutas exactas y claves JSON de aumentar/disminuir con `flask routes` ---

def aumentar_cantidad_item(id_carrito: int, id_item: int, cantidad: int = 1) -> dict:
    return _request(
        "PATCH",
        f"api/carritos/{id_carrito}/items/{id_item}/aumentar",
        json_body={"cantidad": cantidad},
    )


def disminuir_cantidad_item(id_carrito: int, id_item: int, cantidad: int = 1) -> dict:
    return _request(
        "PATCH",
        f"api/carritos/{id_carrito}/items/{id_item}/disminuir",
        json_body={"cantidad": cantidad},
    )

def eliminar_item_carrito(id_carrito: int, id_item: int) -> dict:
    return _request("DELETE", f"api/carritos/{id_carrito}/items/{id_item}")