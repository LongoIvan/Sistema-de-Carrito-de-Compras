import os
import streamlit as st
from services import api

st.set_page_config(
    page_title="Sistema de Carrito de Compras",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _inicializar_estado() -> None:
    """Inicializa claves compartidas entre vistas sin pisar valores existentes."""
    defaults = {
        "api_base_url": os.getenv("API_BASE_URL", "http://127.0.0.1:5000"),
        "id_usuario": None,
        "usuario_autenticado": None,
        "id_carrito": None,
        "estado_carrito": "Sin carrito",
    }

    for clave, valor in defaults.items():
        if clave not in st.session_state:
            st.session_state[clave] = valor


def _render_login() -> None:
    izquierda, centro, derecha = st.columns([1, 2, 1])

    with centro:
        st.title("🛒 Sistema de Carrito de Compras")
        st.subheader("Iniciar sesión")

        with st.form("form_login"):
            mail = st.text_input("Correo electrónico")
            contrasenia = st.text_input("Contraseña", type="password")

            iniciar = st.form_submit_button(
                "Iniciar sesión",
                use_container_width=True
            )

        if iniciar:
            if not mail.strip() or not contrasenia:
                st.warning("Completá todos los campos.")
                return

            respuesta = api.login_usuario(mail.strip(), contrasenia)

            if respuesta["ok"]:
                st.rerun()
            else:
                st.error(respuesta["data"].get(
                    "error", "No se pudo iniciar sesión."
                ))

def _verificar_sesion() -> bool:
    respuesta = api.obtener_sesion_usuario()

    if respuesta["ok"]:
        usuario = respuesta["data"]
        st.session_state["usuario_autenticado"] = usuario

        es_admin = usuario["rol"] == "Administrador"

        if not es_admin or st.session_state["id_usuario"] is None:
            if st.session_state["id_usuario"] != usuario["idusuario"]:
                st.session_state["id_carrito"] = None
                st.session_state["estado_carrito"] = "Sin carrito"
                st.session_state.pop("sel_id_carrito", None)
                st.session_state.pop("nuevo_carrito_id", None)
                st.session_state.pop("selector_usuario_carrito", None)

            st.session_state["id_usuario"] = usuario["idusuario"]

        return True

    st.session_state["usuario_autenticado"] = None
    st.session_state["id_usuario"] = None
    st.session_state["id_carrito"] = None
    st.session_state["estado_carrito"] = "Sin carrito"

    if respuesta["status_code"] != 401:
        st.error("No se pudo verificar la sesión con el servidor.")

    return False


def _render_sidebar_contexto() -> None:
    with st.sidebar:
        usuario = st.session_state.get("usuario_autenticado")
        id_usuario = st.session_state.get("id_usuario")
        id_carrito = st.session_state.get("id_carrito")
        estado_carrito = st.session_state.get("estado_carrito", "Sin carrito")

        if usuario:
            st.write(f"**Sesión iniciada:** {usuario['nombre']}")
            st.write(f"**Rol:** {usuario['rol']}")
            st.divider()

        st.write(f"**Usuario activo:** {f'#{id_usuario}' if id_usuario else 'No fijado'}")
        st.write(f"**Carrito activo:** {f'#{id_carrito}' if id_carrito else 'No asignado'}")
        st.write(f"**Estado carrito:** `{estado_carrito}`")

        st.divider()

        if st.button("Cerrar sesión", use_container_width=True):
            respuesta = api.logout_usuario()

            if respuesta["ok"]:
                st.session_state.clear()
                st.rerun()
            else:
                st.error("No se pudo cerrar la sesión.")


def main() -> None:
    _inicializar_estado()

    if not _verificar_sesion():
        pagina_login = st.Page(
            _render_login,
            title="Iniciar sesión",
            icon="🔐",
            default=True
        )

        nav = st.navigation([pagina_login], position="hidden")
        nav.run()
        return

    usuario = st.session_state["usuario_autenticado"]
    es_admin = usuario["rol"] == "Administrador"

    pagina_home = st.Page(
        "pages/home.py", title="Inicio", icon="📊", default=True
    )
    pagina_usuario = st.Page(
        "pages/usuarios.py",
        title="Usuarios" if es_admin else "Mi perfil",
        icon="👤"
    )
    pagina_producto = st.Page(
        "pages/productos.py",
        title="Productos" if es_admin else "Catálogo",
        icon="📦"
    )
    pagina_carrito = st.Page(
        "pages/carritos.py",
        title="Carritos" if es_admin else "Mis carritos",
        icon="🛍️"
    )

    seccion = "Gestión" if es_admin else "Mi cuenta"

    nav = st.navigation(
        {
            "General": [pagina_home],
            seccion: [
                pagina_usuario,
                pagina_producto,
                pagina_carrito
            ],
        },
        position="hidden"
    )

    with st.sidebar:
        st.markdown("### 🛒 Carrito de Compras")
        st.divider()

        st.caption("General")
        st.page_link(pagina_home)

        st.caption(seccion)
        st.page_link(pagina_usuario)
        st.page_link(pagina_producto)
        st.page_link(pagina_carrito)
        st.divider()

    nav.run()
    
    _render_sidebar_contexto()



if __name__ == "__main__":
    main()