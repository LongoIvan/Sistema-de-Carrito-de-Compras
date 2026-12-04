
import streamlit as st
from services import api


CATEGORIAS = ["Electronico", "Comida"]


def _extraer_lista_productos(data) -> list[dict]:
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for clave in ("productos", "items", "data", "resultados"):
            if isinstance(data.get(clave), list):
                return data[clave]

    return []


def _obtener_id_producto(prod: dict) -> int | None:
    for clave in ("idproducto", "id_producto", "id"):
        if clave in prod and prod[clave] is not None:
            return int(prod[clave])

    return None


def _mostrar_resultado(res: dict, mensaje: str) -> None:
    if res["ok"]:
        st.toast(mensaje)
        st.rerun()
    else:
        data = res["data"]

        if isinstance(data, dict):
            error = data.get("error", data.get("mensaje", data))
        else:
            error = data

        st.error(f"Error ({res['status_code']}): {error}")


# ---------------------------------------------------------
# ELIMINAR PRODUCTO
# ---------------------------------------------------------

@st.dialog("Confirmar eliminación de producto")
def _dialog_eliminar_producto(id_producto: int, nombre: str) -> None:
    st.warning(
        f"¿Seguro que querés eliminar el producto "
        f"#{id_producto} - {nombre}?"
    )

    st.info(
        "Si el producto tiene carritos asociados, "
        "el servidor puede rechazar la eliminación."
    )

    c1, c2 = st.columns(2)

    with c1:
        if st.button(
            "Sí, eliminar",
            type="primary",
            use_container_width=True
        ):
            with st.spinner("Eliminando producto..."):
                res = api.eliminar_producto(id_producto)

            _mostrar_resultado(
                res,
                "Producto eliminado correctamente."
            )

    with c2:
        if st.button("Cancelar", use_container_width=True):
            st.rerun()


# ---------------------------------------------------------
# CREAR PRODUCTO
# ---------------------------------------------------------

def _render_crear_producto() -> None:
    st.subheader("Crear producto")

    with st.form("form_crear_producto", clear_on_submit=False):
        nombre = st.text_input("Nombre")

        precio = st.number_input(
            "Precio",
            min_value=0.01,
            value=0.01,
            max_value=99999999.99,
            step=100.0,
            format="%.2f"
        )

        categoria = st.selectbox(
            "Categoría",
            options=CATEGORIAS
        )

        descripcion = st.text_area("Descripción")

        stock_inicial = st.number_input(
            "Stock inicial",
            min_value=0,
            value=0,
            step=1
        )

        if st.form_submit_button("Guardar producto"):

            if not nombre.strip():
                st.warning("El nombre es obligatorio.")

            elif len(nombre.strip()) > 150:
                st.warning("El nombre no puede superar los 150 caracteres.")

            elif not descripcion.strip():
                st.warning("La descripción es obligatoria.")

            elif precio <= 0:
                st.warning("El precio debe ser mayor a cero.")

            else:
                payload = {
                    "nombre": nombre.strip(),
                    "precio": float(precio),
                    "categoria": categoria,
                    "descripcion": descripcion.strip(),
                    "stock": int(stock_inicial),
                }

                with st.spinner("Creando producto..."):
                    res = api.crear_producto(payload)

                _mostrar_resultado(
                    res,
                    "Producto creado correctamente."
                )


# ---------------------------------------------------------
# MOSTRAR DATOS DEL PRODUCTO
# ---------------------------------------------------------

def _render_datos_producto(producto: dict) -> None:
    with st.container(border=True):
        st.markdown("#### Datos del producto seleccionado")

        st.write(f"ID: {producto.get('idproducto')}")
        st.write(f"Nombre: {producto.get('nombre')}")
        st.write(f"Precio: ${float(producto.get('precio', 0)):.2f}")
        st.write(f"Stock: {producto.get('stock')}")
        st.write(f"Categoría: {producto.get('categoria')}")
        st.write(f"Fecha: {producto.get('fecha')}")
        st.write(f"Descripción: {producto.get('descripcion')}")

        if producto.get("activo"):
            st.success("Producto activo")
        else:
            st.warning("Producto inactivo")


# ---------------------------------------------------------
# AGREGAR AL CARRITO
# ---------------------------------------------------------

def _render_agregar_carrito(
    id_producto: int,
    producto: dict
) -> None:

    st.markdown("#### Agregar al carrito")

    id_carrito = st.session_state.get("id_carrito")
    id_usuario = st.session_state.get("id_usuario")
    stock = int(producto.get("stock", 0))

    if not id_carrito:
        st.warning("Creá o seleccioná un carrito primero.")
        return

    res_carrito = api.obtener_carrito(int(id_carrito))

    if not res_carrito["ok"]:
        st.error("No se pudo consultar el carrito activo.")
        return

    carrito = res_carrito["data"]

    if carrito.get("idusuario") != id_usuario:
        st.warning("El carrito no pertenece al usuario activo.")
        return

    if carrito.get("estado") != "Pendiente":
        st.warning("El carrito seleccionado no está pendiente.")
        return

    if not producto.get("activo") or stock <= 0:
        st.warning("El producto no está disponible.")
        return

    st.caption(f"Carrito seleccionado: #{id_carrito}")

    cantidad = st.number_input(
        "Cantidad",
        min_value=1,
        max_value=stock,
        value=1,
        step=1,
        key=f"cantidad_carrito_{id_producto}"
    )

    if st.button(
        "Agregar al carrito",
        type="primary",
        use_container_width=True
    ):
        with st.spinner("Agregando producto..."):
            res = api.agregar_item_carrito(
                id_carrito=int(id_carrito),
                id_producto=id_producto,
                cantidad=int(cantidad)
            )

        _mostrar_resultado(
            res,
            "Producto agregado al carrito correctamente."
        )


# ---------------------------------------------------------
# ADMINISTRAR STOCK
# ---------------------------------------------------------

def _render_administrar_stock(
    id_producto: int,
    producto: dict
) -> None:

    st.markdown("#### Administrar stock")

    stock_actual = int(producto.get("stock", 0))

    st.write(f"Stock actual: {stock_actual}")

    cantidad = st.number_input(
        "Unidades de stock",
        min_value=1,
        value=1,
        step=1,
        key=f"cantidad_stock_{id_producto}"
    )

    c1, c2 = st.columns(2)

    with c1:
        if st.button("Agregar stock", use_container_width=True):
            with st.spinner("Agregando stock..."):
                res = api.agregar_stock_producto(
                    id_producto,
                    int(cantidad)
                )

            _mostrar_resultado(
                res,
                "Stock agregado correctamente."
            )

    with c2:
        if st.button(
            "Quitar stock",
            use_container_width=True,
            disabled=cantidad > stock_actual
        ):
            with st.spinner("Quitando stock..."):
                res = api.quitar_stock_producto(
                    id_producto,
                    int(cantidad)
                )

            _mostrar_resultado(
                res,
                "Stock descontado correctamente."
            )

    if cantidad > stock_actual:
        st.caption("No hay suficientes unidades para quitar esa cantidad.")


# ---------------------------------------------------------
# MODIFICAR PRODUCTO
# ---------------------------------------------------------

def _render_modificar_producto(
    id_producto: int,
    producto: dict
) -> None:

    st.subheader(f"Modificar producto #{id_producto}")

    t_nom, t_precio, t_stock, t_cat, t_desc = st.tabs(
        ["Nombre", "Precio", "Stock", "Categoría", "Descripción"]
    )

    # MODIFICAR NOMBRE
    with t_nom:
        with st.form(f"form_nombre_{id_producto}"):
            nombre = st.text_input(
                "Nuevo nombre",
                value=producto.get("nombre", "")
            )

            if st.form_submit_button("Guardar nombre"):

                if not nombre.strip():
                    st.warning("El nombre es obligatorio.")

                elif len(nombre.strip()) > 150:
                    st.warning("El nombre no puede superar los 150 caracteres.")

                else:
                    res = api.actualizar_producto_nombre(
                        id_producto,
                        nombre.strip()
                    )

                    _mostrar_resultado(
                        res,
                        "Nombre actualizado correctamente."
                    )

    # MODIFICAR PRECIO
    with t_precio:
        with st.form(f"form_precio_{id_producto}"):
            precio = st.number_input(
                "Nuevo precio",
                min_value=0.01,
                max_value=99999999.99,
                value=float(producto.get("precio", 0.01)),
                step=100.0,
                format="%.2f"
            )

            if st.form_submit_button("Guardar precio"):
                res = api.actualizar_producto_precio(
                    id_producto,
                    float(precio)
                )

                _mostrar_resultado(
                    res,
                    "Precio actualizado correctamente."
                )

    # MODIFICAR STOCK
    with t_stock:
        with st.form(f"form_stock_{id_producto}"):
            stock = st.number_input(
                "Nuevo stock total",
                min_value=0,
                value=int(producto.get("stock", 0)),
                step=1
            )

            if st.form_submit_button("Guardar stock"):
                res = api.actualizar_producto_stock(
                    id_producto,
                    int(stock)
                )

                _mostrar_resultado(
                    res,
                    "Stock actualizado correctamente."
                )

    # MODIFICAR CATEGORÍA
    with t_cat:
        with st.form(f"form_categoria_{id_producto}"):
            categoria_actual = producto.get("categoria")

            indice = (
                CATEGORIAS.index(categoria_actual)
                if categoria_actual in CATEGORIAS
                else 0
            )

            categoria = st.selectbox(
                "Nueva categoría",
                options=CATEGORIAS,
                index=indice
            )

            if st.form_submit_button("Guardar categoría"):
                res = api.actualizar_producto_categoria(
                    id_producto,
                    categoria
                )

                _mostrar_resultado(
                    res,
                    "Categoría actualizada correctamente."
                )

    # MODIFICAR DESCRIPCIÓN
    with t_desc:
        with st.form(f"form_descripcion_{id_producto}"):
            descripcion = st.text_area(
                "Nueva descripción",
                value=producto.get("descripcion", "")
            )

            if st.form_submit_button("Guardar descripción"):

                if not descripcion.strip():
                    st.warning("La descripción es obligatoria.")

                else:
                    res = api.actualizar_producto_descripcion(
                        id_producto,
                        descripcion.strip()
                    )

                    _mostrar_resultado(
                        res,
                        "Descripción actualizada correctamente."
                    )


# ---------------------------------------------------------
# PANTALLA PRINCIPAL DE PRODUCTOS
# ---------------------------------------------------------

def render_productos() -> None:
    usuario = st.session_state["usuario_autenticado"]
    es_admin = usuario["rol"] == "Administrador"

    st.title(
        "Catálogo y Gestión de Productos"
        if es_admin else "Catálogo de productos"
    )

    col_top_1, col_top_2 = st.columns([3, 1])

    with col_top_1:
        busqueda = st.text_input(
            "Buscar producto por nombre, categoría o descripción",
            placeholder="Ej. teclado, comida..."
        )

    with col_top_2:
        st.write("")
        st.write("")

        if st.button(
            "Actualizar catálogo",
            use_container_width=True
        ):
            st.rerun()

    # Consultar productos directamente desde la API
    with st.spinner("Cargando productos..."):
        res_lista = api.listar_productos()

    if not res_lista["ok"]:
        st.error(
            f"No se pudieron obtener los productos "
            f"({res_lista['status_code']}): {res_lista['data']}"
        )
        productos = []

    else:
        productos = _extraer_lista_productos(res_lista["data"])

    # Filtrar productos
    q = busqueda.strip().lower()

    productos_filtrados = [
        p for p in productos
        if q in str(p.get("nombre", "")).lower()
        or q in str(p.get("categoria", "")).lower()
        or q in str(p.get("descripcion", "")).lower()
    ]

    st.subheader("Catálogo de productos")

    if not productos_filtrados:
        st.info("No hay productos para mostrar.")

    else:
        productos_filtrados = sorted(
            productos_filtrados,
            key=lambda producto: producto["idproducto"]
        )

        st.dataframe(
            productos_filtrados,
            use_container_width=True,
            hide_index=True
        )

        productos_por_id = {}

        for producto in productos_filtrados:
            pid = _obtener_id_producto(producto)

            if pid is not None:
                productos_por_id[pid] = producto

        if productos_por_id:

            ids = sorted(productos_por_id.keys())

            id_guardado = st.session_state.get(
                "id_producto_activo"
            )

            indice = (
                ids.index(id_guardado)
                if id_guardado in ids
                else None
            )

            def _guardar_seleccion():
                st.session_state["id_producto_activo"] = (
                    st.session_state["producto_seleccionado"]
                )

            st.session_state["producto_seleccionado"] = (
                id_guardado if id_guardado in ids else None
            )

            id_sel = st.selectbox(
                "Seleccionar producto",
                options=ids,
                index=indice,
                placeholder="Seleccioná un producto",
                format_func=lambda pid: (
                    f"#{pid} - {productos_por_id[pid]['nombre']}"
                ),
                key="producto_seleccionado",
                on_change=_guardar_seleccion
            )

            if id_sel is None:
                if es_admin:
                    _render_crear_producto()
                return

            producto = productos_por_id[id_sel]

            _render_datos_producto(producto)

            st.divider()

            if es_admin:
                col_acc_1, col_acc_2, col_acc_3 = st.columns(3)

                with col_acc_1:
                    _render_agregar_carrito(id_sel, producto)

                with col_acc_2:
                    _render_administrar_stock(id_sel, producto)

                with col_acc_3:
                    st.markdown("#### Eliminar producto")

                    if st.button(
                        "Eliminar producto",
                        use_container_width=True
                    ):
                        _dialog_eliminar_producto(
                            id_sel,
                            producto.get("nombre", "")
                        )

                st.divider()

                _render_modificar_producto(id_sel, producto)
            else:
                _render_agregar_carrito(id_sel, producto)

    st.divider()

    if es_admin:
        _render_crear_producto()


render_productos()
