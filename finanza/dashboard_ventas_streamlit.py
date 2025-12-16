# ============================================================
# Nombre   : dashboard_ventas_streamlit.py
# Fecha    : 2025-11-11
# Utilidad : Dashboard en Streamlit contra Snowflake (Snowpark)
#            para analizar ventas SELL-IN por país/tabla, con
#            filtros unificados y normalización de textos.
# API      : Snowflake Snowpark + Streamlit
#
# Descripción de uso:
#   1) Seleccionar tabla (ej: facturacion_chile, facturacion_colombia).
#   2) Definir rango de fechas y filtros (Tipo, Estado, Concepto, etc.).
#   3) Visualizar tabla agregada por fecha y gráficos de soporte.
#
# Ejemplo de resultado:
#   - Gráfico de barras con "SUMA_PRECIO_TOTAL_FUNC" por FECHA.
#   - KPIs de cantidad total y monto total del período.
#   - Tabla con agregados diarios.
# ============================================================

import sys
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from snowflake.snowpark import Session
import snowflake.snowpark.functions as F

# ------------------------------------------------------------
# Bandera de versión / concurrencia (preparado para futuro)
# ------------------------------------------------------------
IS_CONCURRENT: bool = sys.version_info > (3, 13)

if IS_CONCURRENT:
    # Reservado para futuras ejecuciones concurrentes (multi-tabla)
    from concurrent.futures import ThreadPoolExecutor

# ------------------------------------------------------------
# Configuración de conexión a Snowflake
# ------------------------------------------------------------
# En productivo, ideal leer desde st.secrets o variables de entorno
SNOWFLAKE_CONFIG = {
    "account": "QOB68501-GENOMMALAB",
    "user": "OAFONTANA",
    "password": "Familiafontana2025##",  
    "warehouse": "GENOMMA",
    "database": "DEV_LND",
    "schema": "_SQL_CHI",
    "role": "OAFONTANA_ROLE",
}

# Mapa lógico: nombre de país/entorno -> tabla física en Snowflake
TABLAS_FACTURACION = {
    "Chile":    '_SQL_CHI."facturacion_chile"',
    "Colombia": '_SQL_CHI."facturacion_colombia"',
    "Ecuador": '_SQL_ECU."facturacion_ecuador"'
    # Agregar más si corresponde:
    # "Perú":   '_SQL_PER."facturacion_peru"',
}


# ------------------------------------------------------------
# Factories y utilitarios
# ------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def get_session() -> Session:
    """Crea una sesión Snowpark cacheada para la app."""
    return Session.builder.configs(SNOWFLAKE_CONFIG).create()


def normalizar_texto(col):
    """
    Normalización base de campos texto:
    - trim
    - upper
    Esto se usa como punto de partida para todos los filtros.
    """
    return F.upper(F.trim(col))


def normalizar_concepto(col):
    """
    Normalización específica para Concepto.
    Unifica variantes como 'VTA NORMAL' y 'VENTA NORMAL' en un label común.
    """
    c = normalizar_texto(col)  # TRIM + UPPER

    return (
        F.when(c.isin("VENTA NORMAL", "VTA NORMAL"), F.lit("VENTA NORMAL"))
         .otherwise(c)
    )



def get_distinct_normalizados(session: Session, table_name: str, column_name: str, concepto=False):
    """
    Devuelve lista de valores distintos normalizados de una columna,
    para poblar filtros (selectbox/multiselect).
    """
    df = session.table(table_name)

    if column_name == '"Concepto"' or concepto:
        expr = normalizar_concepto(F.col(column_name)).alias("VAL")
    else:
        expr = normalizar_texto(F.col(column_name)).alias("VAL")

    distinct_df = (
        df.select(expr)
          .distinct()
          .filter(F.col("VAL").is_not_null())
          .sort(F.col("VAL"))
          .limit(1000)  # límite defensivo
    )

    pdf = distinct_df.to_pandas()
    return sorted(pdf["VAL"].dropna().unique().tolist())


def construir_query_ventas(
    session: Session,
    table_name: str,
    fecha_desde: date,
    fecha_hasta: date,
    filtro_tipo: str | None,
    filtro_estado_doc: str | None,
    filtro_estado_anulado: str | None,
    filtro_concepto: str | None,
    filtro_num_cliente: str | None,
    filtro_cod_producto: str | None,
):
    ventas = session.table(table_name)

    # 1) FECHA desde "Fecha Documento"
    df = ventas.with_column(
        "FECHA",
        F.coalesce(
            F.to_date(F.col('"Fecha Documento"')),
            F.to_date(F.col('"Fecha Documento"'), "YYYY-MM-DD")
        )
    )

    df = df.filter(F.col("FECHA").is_not_null())

    # 2) Campos normalizados para filtros (OJO: dict, no args sueltos)
    df = df.with_columns([
        normalizar_texto(F.col('"Tipo"')).alias("TIPO_NORM"),
        normalizar_texto(F.col('"Estado Documento"')).alias("ESTADO_DOC_NORM"),
        normalizar_texto(F.col('"Estado Anulado"')).alias("ESTADO_ANUL_NORM"),
        normalizar_concepto(F.col('"Concepto"')).alias("CONCEPTO_NORM"),
        normalizar_texto(F.col('"Numero Cliente"')).alias("NUM_CLIENTE_NORM"),
        normalizar_texto(F.col('"Codigo Producto"')).alias("COD_PRODUCTO_NORM"),
    ])


    # 3) Rango de fechas
    df = df.filter(
        (F.col("FECHA") >= F.lit(fecha_desde)) &
        (F.col("FECHA") <= F.lit(fecha_hasta))
    )

    # 4) Filtros opcionales
    if filtro_tipo and filtro_tipo != "TODOS":
        df = df.filter(F.col("TIPO_NORM") == F.lit(filtro_tipo))

    if filtro_estado_doc and filtro_estado_doc != "TODOS":
        df = df.filter(F.col("ESTADO_DOC_NORM") == F.lit(filtro_estado_doc))

    if filtro_estado_anulado and filtro_estado_anulado != "TODOS":
        df = df.filter(F.col("ESTADO_ANUL_NORM") == F.lit(filtro_estado_anulado))

    if filtro_concepto and filtro_concepto != "TODOS":
        df = df.filter(F.col("CONCEPTO_NORM") == F.lit(filtro_concepto))

    if filtro_num_cliente and filtro_num_cliente.strip():
        df = df.filter(F.col("NUM_CLIENTE_NORM") == normalizar_texto(F.lit(filtro_num_cliente)))

    if filtro_cod_producto and filtro_cod_producto.strip():
        df = df.filter(F.col("COD_PRODUCTO_NORM") == normalizar_texto(F.lit(filtro_cod_producto)))

    # 5) Agregación por fecha
    agregados = (
        df.group_by("FECHA")
          .agg(
              F.sum(F.col('"Precio Total Func"')).alias("SUMA_PRECIO_TOTAL_FUNC"),
              F.sum(F.col('"Cantidad"')).alias("SUMA_CANTIDAD"),
              F.sum(F.col('"Canal Total Func"')).alias("SUMA_CANAL_TOTAL_FUNC"),
          )
          .sort("FECHA")
    )

    return agregados, df


# ------------------------------------------------------------
# Configuración visual de Streamlit
# ------------------------------------------------------------
st.set_page_config(
    page_title="Dashboard Ventas SELL-IN",
    layout="wide",
)

st.title("Dashboard de Ventas SELL-IN por País / Tabla")

session = get_session()

# ------------------------------------------------------------
# Panel de filtros (sidebar)
# ------------------------------------------------------------
st.sidebar.header("Parámetros de consulta")

tabla_label = st.sidebar.selectbox(
    "Origen de datos (tabla Snowflake)",
    options=list(TABLAS_FACTURACION.keys()),
    index=0,
)

tabla_seleccionada = TABLAS_FACTURACION[tabla_label]

# Rango de fechas (por defecto últimos 30 días)
hoy = date.today()
por_defecto_desde = hoy - timedelta(days=30)

rango_fechas = st.sidebar.date_input(
    "Rango de fechas (Fecha Documento)",
    value=(por_defecto_desde, hoy),
)

# Manejar caso rango (2 fechas) o fecha única
if isinstance(rango_fechas, (list, tuple)) and len(rango_fechas) == 2:
    fecha_desde, fecha_hasta = rango_fechas
else:
    fecha_desde = rango_fechas
    fecha_hasta = rango_fechas


# Valores distintos para filtros categóricos (normalizados)
with st.sidebar.expander("Cargar valores de filtros", expanded=True):
    if st.button("Refrescar valores desde Snowflake"):
        st.cache_data.clear()

@st.cache_data(show_spinner=False)
def cargar_valores_filtros(tabla: str):
    """
    Carga valores normalizados para combos de Tipo, Estado, Concepto, etc.
    Cacheado para no golpear Snowflake en cada interacción.
    """
    sess = get_session()
    tipos = get_distinct_normalizados(sess, tabla, '"Tipo"')
    estados_doc = get_distinct_normalizados(sess, tabla, '"Estado Documento"')
    estados_anul = get_distinct_normalizados(sess, tabla, '"Estado Anulado"')
    conceptos = get_distinct_normalizados(sess, tabla, '"Concepto"', concepto=True)

    return {
        "tipo": ["TODOS"] + tipos,
        "estado_doc": ["TODOS"] + estados_doc,
        "estado_anul": ["TODOS"] + estados_anul,
        "concepto": ["TODOS"] + conceptos,
    }


valores = cargar_valores_filtros(tabla_seleccionada)

filtro_tipo = st.sidebar.selectbox("Tipo", options=valores["tipo"])
filtro_estado_doc = st.sidebar.selectbox("Estado Documento", options=valores["estado_doc"])
filtro_estado_anulado = st.sidebar.selectbox("Estado Anulado", options=valores["estado_anul"])
filtro_concepto = st.sidebar.selectbox("Concepto (normalizado)", options=valores["concepto"])

filtro_num_cliente = st.sidebar.text_input("Número Cliente (exacto)")
filtro_cod_producto = st.sidebar.text_input("Código Producto (exacto)")

ejecutar = st.sidebar.button("Ejecutar consulta")


# ------------------------------------------------------------
# Ejecución de la query y despliegue
# ------------------------------------------------------------
if ejecutar:
    with st.spinner("Ejecutando consulta en Snowflake..."):
        df_agregado, df_filtrado = construir_query_ventas(
            session=session,
            table_name=tabla_seleccionada,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            filtro_tipo=filtro_tipo,
            filtro_estado_doc=filtro_estado_doc,
            filtro_estado_anulado=filtro_estado_anulado,
            filtro_concepto=filtro_concepto,
            filtro_num_cliente=filtro_num_cliente,
            filtro_cod_producto=filtro_cod_producto,
        )

        # Diagnósticos: cuántas filas hay antes y después de agregar
        total_filtrado = df_filtrado.count()
        total_agregado = df_agregado.count()

    st.write(f"Filas luego de aplicar filtros (sin agrupar): **{total_filtrado}**")
    st.write(f"Filas en resultado agregado por fecha: **{total_agregado}**")

    pdf = df_agregado.to_pandas()

    if pdf.empty:
        st.warning("No se encontraron registros con los filtros aplicados.")

        # Mostrar una pequeña muestra cruda para ayudarte a ver qué hay en la tabla
        st.subheader("Muestra de datos crudos (sin filtros) para diagnóstico")
        muestra = (
            session.table(tabla_seleccionada)
            .select(
                F.col('"Fecha Documento"'),
                F.col('"Tipo"'),
                F.col('"Estado Documento"'),
                F.col('"Estado Anulado"'),
                F.col('"Concepto"'),
                F.col('"Numero Cliente"'),
                F.col('"Codigo Producto"'),
            )
            .limit(50)
        )
        st.dataframe(muestra.to_pandas())
    else:
        # KPIs + tablas + gráficos igual que antes
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                "Monto total (Precio Total Func)",
                f"{pdf['SUMA_PRECIO_TOTAL_FUNC'].sum():,.0f}",
            )
        with col2:
            st.metric(
                "Cantidad total",
                f"{pdf['SUMA_CANTIDAD'].sum():,.0f}",
            )
        with col3:
            st.metric(
                "Canal total Func",
                f"{pdf['SUMA_CANAL_TOTAL_FUNC'].sum():,.0f}",
            )

        st.subheader("Detalle agregado por fecha")
        st.dataframe(pdf, use_container_width=True)

        st.subheader("Evolución diaria del monto (Precio Total Func)")
        chart_data = pdf.set_index("FECHA")[["SUMA_PRECIO_TOTAL_FUNC"]]
        st.line_chart(chart_data)

        st.subheader("Comparativa de cantidades")
        chart_qty = pdf.set_index("FECHA")[["SUMA_CANTIDAD", "SUMA_CANAL_TOTAL_FUNC"]]
        st.bar_chart(chart_qty)
