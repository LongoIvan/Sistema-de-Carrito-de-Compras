import streamlit as st
from services import api


def _extraer_lista(data, claves_posibles: tuple[str, ...]) -> list[dict]:
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for clave in claves_posibles:
            if isinstance(data.get(clave), list):
                return [x for x in data[clave] if isinstance(x, dict)]
    return []


def _to_float(val, default: float = 0.0) -> float:
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def _obtener_cantidad_item(item: dict) -> float:
    for clave in ("cantidad", "cant", "unidades", "quantity"):
        if clave in item and item[clave] is not None:
            return _to_float(item[clave], 0.0)
    return 1.0


def _obtener_precio_item(item: dict) -> float:
    for clave in ("precio_unitario", "precio", "valor_unitario", "unit_price"):
        if clave in item and item[clave] is not None:
            return _to_float(item[clave], 0.0)
    return 0.0


def _consultar_estado_carrito(id_carrito: int) -> tuple[str, dict | None]:
    res = api.obtener_carrito(id_carrito)
    if not res["ok"]:
        return "Desconocido", res
    data = res["data"] if isinstance(res["data"], dict) else {}
    estado = str(data.get("estado") or st.session_state.get("estado_carrito") or "Desconocido")
    return estado, None


def _consultar_items_y_total(id_carrito: int) -> tuple[list[dict], float, dict | None]:
    res_items = api.obtener_items_carrito(id_carrito)
    if not res_items["ok"]:
        return [], 0.0, res_items

    data_items = res_items["data"] if isinstance(res_items["data"], dict) else {}
    items = data_items.get("items") if isinstance(data_items.get("items"), list) else []

    total = 0.0
    res_total = api.obtener_total_carrito(id_carrito)
    if res_total["ok"] and isinstance(res_total["data"], dict):
        total = _to_float(res_total["data"].get("total"), 0.0)
    else:
        for it in items:
            if "subtotal" in it and it["subtotal"] is not None:
                total += _to_float(it["subtotal"], 0.0)
            else:
                total += _obtener_cantidad_item(it) * _obtener_precio_item(it)

    return items, total, None


def _render_grafico_stock(productos: list[dict]) -> None:
    if not productos:
        st.info("Sin datos de productos para graficar.")
        return

    filas = []
    for p in productos:
        nombre = str(p.get("nombre") or p.get("titulo") or f"Prod #{p.get('idproducto') or p.get('id') or '?'}")
        stock = _to_float(p.get("stock", p.get("existencias", 0)), 0.0)
        categoria = str(p.get("categoria") or "General")
        filas.append({"Producto": nombre, "Stock": stock, "Categoría": categoria})

    filas_ordenadas = sorted(filas, key=lambda x: x["Stock"])[:12]

    try:
        import plotly.express as px

        fig = px.bar(
            filas_ordenadas,
            x="Stock",
            y="Producto",
            color="Categoría",
            orientation="h",
            text="Stock",
            title="Productos con menor stock disponible",
        )
        fig.update_traces(
            textposition="outside",
            textfont=dict(size=14),
            cliponaxis=False
        )

        fig.update_traces(
            textposition="outside",
            textfont=dict(size=17),
            cliponaxis=False
        )

        fig.update_layout(
            height=420,
            margin=dict(l=10, r=30, t=55, b=20),
            font=dict(size=16),
            title_font=dict(size=20),
            legend=dict(
                font=dict(size=16),
                title_font=dict(size=17)
            ),
            hoverlabel=dict(font_size=16),
            xaxis=dict(
                tickfont=dict(size=16),
                title_font=dict(size=17)
            ),
            yaxis=dict(
                categoryorder="total descending",
                tickfont=dict(size=17),
                title_font=dict(size=17),
                automargin=True
            )
        )
        st.plotly_chart(fig, use_container_width=True)
    except ImportError:
        st.caption("Mostrando gráfico nativo de Streamlit (instala `plotly` para gráficos interactivos).")
        mapa_barras = {f["Producto"]: f["Stock"] for f in filas_ordenadas}
        st.bar_chart(mapa_barras, horizontal=True, height=320)


def _render_grafico_categorias(productos: list[dict]) -> None:
    if not productos:
        st.info("Sin categorías para mostrar.")
        return

    conteo_cat: dict[str, int] = {}
    for p in productos:
        cat = str(p.get("categoria") or "Sin categoría").strip()
        conteo_cat[cat] = conteo_cat.get(cat, 0) + 1

    try:
        import plotly.express as px

        datos_cat = [{"Categoría": k, "Cantidad": v} for k, v in conteo_cat.items()]
        fig = px.pie(
            datos_cat,
            names="Categoría",
            values="Cantidad",
            hole=0.45,
            title="Distribución del catálogo por categoría",
        )
        fig.update_traces(
            textfont=dict(size=20),
            textposition="inside"
        )

        fig.update_layout(
            height=420,
            margin=dict(l=10, r=10, t=55, b=20),
            font=dict(size=16),
            title_font=dict(size=20),
            legend=dict(font=dict(size=16)),
            hoverlabel=dict(font_size=16)
        )
        st.plotly_chart(fig, use_container_width=True)
    except ImportError:
        st.bar_chart(conteo_cat, height=320)


def _render_home_administrador() -> None:
    st.markdown("## Panel General — Carrito de Compras")
    st.caption("Resumen del usuario activo, estado e ítems del carrito actual e inventario de productos.")

    id_usuario = int(st.session_state.get("id_usuario") or 1)
    id_carrito = st.session_state.get("id_carrito")

    c_ctx1, c_ctx2, c_ctx3, c_ctx4 = st.columns([1.4, 1.4, 1.4, 1.2])
    with c_ctx1:
        st.info(f"**Usuario activo:** #{id_usuario}")
    with c_ctx2:
        st.info(f"**Carrito actual:** {f'#{int(id_carrito)}' if id_carrito else 'No asignado'}")
    with c_ctx3:
        umbral_bajo_stock = st.number_input("Alerta bajo stock ≤", min_value=0, max_value=100, value=5, step=1)
    with c_ctx4:
        st.write("")
        st.button(
            "Actualizar todo",
            type="primary",
            use_container_width=True
        )

    with st.spinner("Sincronizando datos con el backend..."):
        res_usuario = api.obtener_usuario_completo(id_usuario)
        res_productos = api.listar_productos()

        err_carrito = None
        if id_carrito is not None:
            cid = int(id_carrito)
            estado_carrito, err_estado = _consultar_estado_carrito(cid)
            items_carrito, total_carrito, err_items = _consultar_items_y_total(cid)
            err_carrito = err_estado or err_items
            if estado_carrito != "Desconocido":
                st.session_state["estado_carrito"] = estado_carrito
        else:
            items_carrito, total_carrito = [], 0.0
            estado_carrito = "Sin carrito"

    productos = (
        _extraer_lista(res_productos["data"], ("productos", "items", "data", "resultados"))
        if res_productos["ok"]
        else []
    )

    total_productos = len(productos)
    sin_stock = [
        p for p in productos
        if _to_float(p.get("stock", p.get("existencias", 0)), 0.0) <= 0
        or p.get("activo") is False
        or p.get("disponible") is False
    ]
    bajo_stock = [
        p for p in productos
        if 0 < _to_float(p.get("stock", p.get("existencias", 0)), 0.0) <= umbral_bajo_stock
    ]

    unidades_en_carrito = sum(_obtener_cantidad_item(it) for it in items_carrito)

    # ---------------------------------------------------------
    # TARJETAS PRINCIPALES
    # ---------------------------------------------------------
    k1, k2, k3, k4 = st.columns(4)

    with k1:
        st.metric(
            label="Productos en catálogo",
            value=total_productos if res_productos["ok"] else "—",
            delta=f"{len(sin_stock)} sin stock / inactivos"
            if res_productos["ok"] else None,
            delta_color="inverse",
        )

    with k2:
        st.metric(
            label=f"Alerta bajo stock (≤ {int(umbral_bajo_stock)})",
            value=len(bajo_stock) if res_productos["ok"] else "—",
        )

    with k3:
        st.metric(
            label="Unidades en carrito",
            value=int(unidades_en_carrito)
            if id_carrito is not None and err_carrito is None else "—",
            delta=f"Estado: {estado_carrito}",
            delta_color="off",
        )

    with k4:
        st.metric(
            label="Total carrito",
            value=f"${total_carrito:,.2f}"
            if id_carrito is not None and err_carrito is None else "—",
        )

 
    # ---------------------------------------------------------
    #  PERFIL ACTIVO, ALERTAS DE STOCK Y CARRITO
    # ---------------------------------------------------------
    col_izq, col_der = st.columns([1, 1.2])

    with col_izq:
        with st.container(border=True):
            st.subheader("Usuario activo")
            if res_usuario["ok"] and isinstance(res_usuario["data"], dict):
                perfil = res_usuario["data"]
                st.write(f"**ID:** {perfil.get('idusuario', id_usuario)}")
                st.write(f"**Nombre:** {perfil.get('nombre', '—')}")
                st.write(f"**Correo:** {perfil.get('mail', '—')}")
                st.write(f"**Rol:** {perfil.get('rol', '—')}")
            else:
                st.warning(f"No se pudo cargar el usuario #{id_usuario} ({res_usuario['status_code']}).")

        st.write("")

        with st.container(border=True):
            st.subheader("Alertas de inventario")
            if sin_stock:
                st.error(f"**Sin stock o inactivos ({len(sin_stock)}):**")
                for p in sin_stock[:5]:
                    st.write(f"• {p.get('nombre', 'Producto')} (stock: {p.get('stock', 0)})")
            if bajo_stock:
                st.warning(f"**Stock bajo ≤ {int(umbral_bajo_stock)} ({len(bajo_stock)}):**")
                for p in bajo_stock[:5]:
                    st.write(f"• {p.get('nombre', 'Producto')} (stock: {p.get('stock', 0)})")
            if not res_productos["ok"]:
                st.error("No se pudo consultar el inventario.")
            elif not productos:
                st.info("No hay productos registrados en el catálogo.")
            elif not sin_stock and not bajo_stock:
                st.success("Todos los productos tienen stock suficiente.")

    with col_der:
        with st.container(border=True):
            st.subheader(f"Vista rápida del carrito {f'#{int(id_carrito)}' if id_carrito is not None else ''}")
            st.caption(
                "Agregar ítems no descuenta stock; el descuento ocurre al finalizar. "
                "Si hay cambios de stock o disponibilidad al finalizar, se devuelve 409 y el carrito queda Pendiente."
            )
            if id_carrito is None:
                st.info("Aún no hay un carrito activo en sesión. Crea uno desde la sección de Carrito.")
            elif err_carrito is not None:
                st.error(f"Error al consultar el carrito ({err_carrito['status_code']}): {err_carrito['data']}")
            elif not items_carrito:
                st.info("El carrito actual no tiene ítems.")
            else:
                st.dataframe(items_carrito, use_container_width=True, height=250)

    st.divider()

    # ---------------------------------------------------------
    # GRÁFICOS DE INVENTARIO
    # ---------------------------------------------------------
    st.subheader("Estadísticas del inventario")

    if res_productos["ok"]:
        col_stock, col_categorias = st.columns(2)

        with col_stock:
            _render_grafico_stock(productos)

        with col_categorias:
            _render_grafico_categorias(productos)
    else:
        st.warning("No se pudieron cargar las estadísticas del inventario.")



def _render_home_cliente() -> None:
    usuario = st.session_state["usuario_autenticado"]
    id_usuario = usuario["idusuario"]

    st.title(f"Bienvenido, {usuario['nombre']}")
    st.caption("Consultá tus carritos y el catálogo de productos.")

    with st.spinner("Cargando información de tu cuenta..."):
        res_carritos = api.listar_carritos_usuario(id_usuario)
        res_productos = api.listar_productos()

    carritos = (
        _extraer_lista(res_carritos["data"], ("carritos",))
        if res_carritos["ok"] else []
    )

    productos = (
        _extraer_lista(res_productos["data"], ("productos",))
        if res_productos["ok"] else []
    )

    pendientes = [
        c for c in carritos
        if c.get("estado") == "Pendiente"
    ]

    finalizados = [
        c for c in carritos
        if c.get("estado") == "Finalizado"
    ]

    cancelados = [
        c for c in carritos
        if c.get("estado") == "Cancelado"
    ]

    disponibles = [
        p for p in productos
        if p.get("activo") and p.get("stock", 0) > 0
    ]

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Productos disponibles",
            len(disponibles) if res_productos["ok"] else "—"
        )

    with c2:
        st.metric(
            "Carritos pendientes",
            len(pendientes) if res_carritos["ok"] else "—"
        )

    with c3:
        st.metric(
            "Compras finalizadas",
            len(finalizados) if res_carritos["ok"] else "—"
        )

    with c4:
        st.metric(
            "Carritos cancelados",
            len(cancelados) if res_carritos["ok"] else "—"
        )

    st.divider()

    izquierda, derecha = st.columns([1, 1.5])

    with izquierda:
        with st.container(border=True):
            st.subheader("Mi perfil")
            st.write(f"**Nombre:** {usuario['nombre']}")
            st.write(f"**Correo:** {usuario['mail']}")
            st.write(f"**Rol:** {usuario['rol']}")

            st.page_link(
                "pages/usuarios.py",
                label="Modificar mis datos",
                icon="👤"
            )

        with st.container(border=True):
            st.subheader("Realizar una compra")

            st.page_link(
                "pages/carritos.py",
                label="Mis carritos",
                icon="🛒"
            )

            st.page_link(
                "pages/productos.py",
                label="Explorar catálogo",
                icon="📦"
            )

    with derecha:
        with st.container(border=True):
            st.subheader("Mi carrito activo")

            id_carrito = st.session_state.get("id_carrito")

            if id_carrito is None:
                st.info("Seleccioná o creá un carrito para comenzar.")
            else:
                estado, error = _consultar_estado_carrito(
                    int(id_carrito)
                )

                if error is not None:
                    st.warning("No se pudo consultar el carrito.")
                else:
                    st.session_state["estado_carrito"] = estado

                    items, total, error_items = (
                        _consultar_items_y_total(int(id_carrito))
                    )

                    st.write(f"**Carrito:** #{id_carrito}")
                    st.write(f"**Estado:** {estado}")

                    if error_items is not None:
                        st.warning("No se pudieron consultar los productos.")
                    else:
                        st.metric("Total", f"${total:,.2f}")

                        if items:
                            st.dataframe(
                                items,
                                hide_index=True,
                                use_container_width=True
                            )
                        else:
                            st.info("El carrito está vacío.")

    st.divider()
    st.subheader("Historial de mis carritos")

    if not res_carritos["ok"]:
        st.error("No se pudo consultar tu historial.")
    elif carritos:
        st.dataframe(
            carritos,
            hide_index=True,
            use_container_width=True
        )
    else:
        st.info("Todavía no tenés carritos registrados.")

    if not res_productos["ok"]:
        st.warning("No se pudo consultar el catálogo.")


def render_home() -> None:
    usuario = st.session_state["usuario_autenticado"]

    if usuario["rol"] == "Administrador":
        _render_home_administrador()
    else:
        _render_home_cliente()


render_home()
