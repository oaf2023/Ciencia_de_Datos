"""
Aplicación Streamlit in Snowflake para comparar y verificar datos de facturación.

VERSIÓN ADAPTADA PARA SNOWFLAKE STREAMLIT
- Usa st.connection("snowflake") en lugar de conectores externos
- No requiere credenciales (.env)
- Sin acceso a SQL Server externo (datos deben estar en Snowflake)
- Logs en memoria (session_state)
- Descarga de resultados con st.download_button()

Modos:
1. Comparación: Compara cantidades entre tablas de Snowflake
2. Verificación: Verifica integridad de datos entre schemas
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import io
from typing import List, Dict, Tuple

__version__ = "3.0.0-snowflake"

# Configuración de la página
st.set_page_config(
    page_title="Sistema de Comparación y Verificación",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# CONFIGURACIÓN DE TABLAS EN SNOWFLAKE
# ============================================================================

# Mapeo de tablas por país
# IMPORTANTE: Adaptar estos nombres a tu estructura real en Snowflake
TABLAS_CONFIG = {
    'CHILE': {
        'sql_server_table': 'DEV_LND._ERP_CHI.FACTURACION_CHILE',  # Datos migrados de SQL Server
        'erp_table': 'DEV_LND._ERP_CHI.FACTURACION_CHILE',          # Tabla ERP
        'sellin_table': 'DEV_LND._SQL_CHI.BASE_SELLIN_FCST_CHILE',  # Tabla Sellin/Forecast
        'catalogo_table': 'DEV_LND._SQL_CHI.CATALOGO_PRODUCTO'      # Catálogo de productos
    },
    'PERU': {
        'sql_server_table': 'DEV_LND._ERP_PER.FACTURACION_PERU',
        'erp_table': 'DEV_LND._ERP_PER.FACTURACION_PERU',
        'sellin_table': 'DEV_LND._SQL_PER.BASE_SELLIN_FCST_PERU',
        'catalogo_table': 'DEV_LND._SQL_PER.CATALOGO_PRODUCTO'
    },
    'COLOMBIA': {
        'sql_server_table': 'DEV_LND._ERP_COL.FACTURACION_COLOMBIA',
        'erp_table': 'DEV_LND._ERP_COL.FACTURACION_COLOMBIA',
        'sellin_table': 'DEV_LND._SQL_COL.BASE_SELLIN_FCST_COLOMBIA',
        'catalogo_table': 'DEV_LND._SQL_COL.CATALOGO_PRODUCTO'
    },
    'ECUADOR': {
        'sql_server_table': 'DEV_LND._ERP_ECU.FACTURACION_ECUADOR',
        'erp_table': 'DEV_LND._ERP_ECU.FACTURACION_ECUADOR',
        'sellin_table': 'DEV_LND._SQL_ECU.BASE_SELLIN_FCST_ECUADOR',
        'catalogo_table': 'DEV_LND._SQL_ECU.CATALOGO_PRODUCTO'
    }
}

# ============================================================================
# FUNCIONES DE UTILIDAD
# ============================================================================

def log_to_session(msg: str, level: str = 'INFO'):
    """Agrega mensaje al log en session_state."""
    if 'log_messages' not in st.session_state:
        st.session_state.log_messages = []
    
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    st.session_state.log_messages.append(f"{timestamp} - {level} - {msg}")


def get_log_text() -> str:
    """Retorna el log completo como string."""
    if 'log_messages' not in st.session_state:
        return ""
    return "\n".join(st.session_state.log_messages)


def clear_log():
    """Limpia el log en session_state."""
    st.session_state.log_messages = []


@st.cache_resource
def get_snowflake_connection():
    """
    Obtiene conexión a Snowflake usando st.connection.
    En Snowflake Streamlit, esto usa la conexión automática sin credenciales.
    """
    return st.connection("snowflake")


def generar_pseudo_ean(descripcion: str) -> str:
    """
    Genera un pseudo-EAN basado en hash de la descripción.
    Formato: 9000000000000 + (hash % 1000000000000)
    """
    if pd.isna(descripcion):
        return "9000000000000"
    hash_val = abs(hash(descripcion)) % 1000000000000
    return f"9{hash_val:012d}"


# ============================================================================
# FUNCIONES DE EXTRACCIÓN DE DATOS
# ============================================================================

def extraer_datos_sql_server_snowflake(pais: str, fecha_inicio: str, fecha_fin: str) -> pd.DataFrame:
    """
    Extrae datos de la tabla que contiene los datos migrados de SQL Server.
    
    NOTA: En Snowflake Streamlit, los datos de SQL Server deben estar
    previamente migrados a tablas de Snowflake.
    
    Args:
        pais: País (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial (YYYY-MM-DD)
        fecha_fin: Fecha final (YYYY-MM-DD)
        
    Returns:
        DataFrame con columnas: PAIS, EAN, DESCRIPCION, NUM_MES, ANIO, CANTIDAD, ORIGEN
    """
    log_to_session(f"[SQL SERVER MIRROR - {pais}] Iniciando extracción...", "INFO")
    log_to_session(f"  Período: {fecha_inicio} a {fecha_fin}", "INFO")
    
    try:
        conn = get_snowflake_connection()
        tabla = TABLAS_CONFIG[pais]['sql_server_table']
        catalogo_tabla = TABLAS_CONFIG[pais]['catalogo_table']
        
        log_to_session(f"  Tabla: {tabla}", "INFO")
        
        # Query adaptada para Snowflake
        # IMPORTANTE: Ajustar nombres de columnas según tu estructura real
        query = f"""
        WITH facturacion AS (
            SELECT 
                '{pais}' AS PAIS,
                COALESCE(f.EAN, '') AS EAN,
                f.DESC_NOMBRE_PRODUCTO AS DESCRIPCION,
                MONTH(f.FEC_FECHA_DOCUMENTO) AS NUM_MES,
                YEAR(f.FEC_FECHA_DOCUMENTO) AS ANIO,
                SUM(f.ID_CANTIDAD) AS CANTIDAD
            FROM {tabla} f
            WHERE f.FEC_FECHA_DOCUMENTO BETWEEN '{fecha_inicio}' AND '{fecha_fin}'
                AND f.REBATE = 0
                AND f.ESTADO_DOCUMENTO = 'Terminado'
                AND f.ESTADO_ANULADO = 'No'
            GROUP BY f.EAN, f.DESC_NOMBRE_PRODUCTO, NUM_MES, ANIO
        ),
        con_catalogo AS (
            SELECT 
                f.PAIS,
                COALESCE(NULLIF(f.EAN, ''), c.EAN, '') AS EAN,
                f.DESCRIPCION,
                f.NUM_MES,
                f.ANIO,
                f.CANTIDAD
            FROM facturacion f
            LEFT JOIN {catalogo_tabla} c 
                ON UPPER(TRIM(f.DESCRIPCION)) = UPPER(TRIM(c.DESCRIPCION))
            WHERE f.EAN = '' OR f.EAN IS NULL
        )
        SELECT 
            PAIS,
            CASE 
                WHEN EAN = '' OR EAN IS NULL THEN NULL
                ELSE EAN
            END AS EAN,
            DESCRIPCION,
            NUM_MES,
            ANIO,
            CANTIDAD,
            'SQL_SERVER' AS ORIGEN
        FROM con_catalogo
        
        UNION ALL
        
        SELECT 
            PAIS,
            EAN,
            DESCRIPCION,
            NUM_MES,
            ANIO,
            CANTIDAD,
            'SQL_SERVER' AS ORIGEN
        FROM facturacion
        WHERE EAN IS NOT NULL AND EAN != ''
        """
        
        df = conn.query(query)
        
        log_to_session(f"  ✓ Registros extraídos: {len(df):,}", "INFO")
        log_to_session(f"  ✓ Cantidad total: {df['CANTIDAD'].sum():,.0f}", "INFO")
        log_to_session(f"  ✓ Productos únicos: {df['EAN'].nunique():,}", "INFO")
        
        return df
        
    except Exception as e:
        log_to_session(f"  ✗ Error extrayendo datos SQL Server: {str(e)}", "ERROR")
        return pd.DataFrame()


def extraer_datos_snowflake_erp(pais: str, fecha_inicio: str, fecha_fin: str) -> pd.DataFrame:
    """
    Extrae datos de la tabla ERP de Snowflake.
    
    Args:
        pais: País (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial (YYYY-MM-DD)
        fecha_fin: Fecha final (YYYY-MM-DD)
        
    Returns:
        DataFrame con columnas: PAIS, EAN, DESCRIPCION, NUM_MES, ANIO, CANTIDAD, ORIGEN
    """
    log_to_session(f"[SNOWFLAKE ERP - {pais}] Iniciando extracción...", "INFO")
    
    try:
        conn = get_snowflake_connection()
        tabla = TABLAS_CONFIG[pais]['erp_table']
        
        log_to_session(f"  Tabla: {tabla}", "INFO")
        
        query = f"""
        SELECT 
            '{pais}' AS PAIS,
            COALESCE(EAN, '') AS EAN,
            DESC_NOMBRE_PRODUCTO AS DESCRIPCION,
            MONTH(FEC_FECHA_DOCUMENTO) AS NUM_MES,
            YEAR(FEC_FECHA_DOCUMENTO) AS ANIO,
            SUM(ID_CANTIDAD) AS CANTIDAD,
            'SNOWFLAKE_ERP' AS ORIGEN
        FROM {tabla}
        WHERE FEC_FECHA_DOCUMENTO BETWEEN '{fecha_inicio}' AND '{fecha_fin}'
            AND REBATE = 0
            AND ESTADO_DOCUMENTO = 'Terminado'
            AND ESTADO_ANULADO = 'No'
        GROUP BY EAN, DESC_NOMBRE_PRODUCTO, NUM_MES, ANIO
        """
        
        df = conn.query(query)
        
        log_to_session(f"  ✓ Registros extraídos: {len(df):,}", "INFO")
        log_to_session(f"  ✓ Cantidad total: {df['CANTIDAD'].sum():,.0f}", "INFO")
        log_to_session(f"  ✓ Productos únicos: {df['EAN'].nunique():,}", "INFO")
        
        return df
        
    except Exception as e:
        log_to_session(f"  ✗ Error extrayendo datos Snowflake ERP: {str(e)}", "ERROR")
        return pd.DataFrame()


def extraer_datos_snowflake_sellin(pais: str, fecha_inicio: str, fecha_fin: str) -> pd.DataFrame:
    """
    Extrae datos de la tabla Sellin/Forecast de Snowflake.
    
    IMPORTANTE: Usa ANIO/NUM_MES, NO columna FECHA
    
    Args:
        pais: País (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial (YYYY-MM-DD)
        fecha_fin: Fecha final (YYYY-MM-DD)
        
    Returns:
        DataFrame con columnas: PAIS, EAN, DESCRIPCION, NUM_MES, ANIO, CANTIDAD, ORIGEN
    """
    log_to_session(f"[SNOWFLAKE SELLIN - {pais}] Iniciando extracción...", "INFO")
    
    try:
        conn = get_snowflake_connection()
        tabla = TABLAS_CONFIG[pais]['sellin_table']
        
        # Convertir fechas a año/mes
        fecha_ini = datetime.strptime(fecha_inicio, '%Y-%m-%d')
        fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d')
        
        anio_ini = fecha_ini.year
        mes_ini = fecha_ini.month
        anio_fin = fecha_fin_dt.year
        mes_fin = fecha_fin_dt.month
        
        log_to_session(f"  Tabla: {tabla}", "INFO")
        log_to_session(f"  Filtro: Año {anio_ini} Mes {mes_ini} hasta Año {anio_fin} Mes {mes_fin}", "INFO")
        
        query = f"""
        SELECT 
            '{pais}' AS PAIS,
            COALESCE(EAN, '') AS EAN,
            DESCRIPCION,
            NUM_MES,
            ANIO,
            SUM(CANTIDAD) AS CANTIDAD,
            'SNOWFLAKE_SELLIN' AS ORIGEN
        FROM {tabla}
        WHERE (ANIO > {anio_ini} OR (ANIO = {anio_ini} AND NUM_MES >= {mes_ini}))
            AND (ANIO < {anio_fin} OR (ANIO = {anio_fin} AND NUM_MES <= {mes_fin}))
        GROUP BY EAN, DESCRIPCION, NUM_MES, ANIO
        """
        
        df = conn.query(query)
        
        log_to_session(f"  ✓ Registros extraídos: {len(df):,}", "INFO")
        log_to_session(f"  ✓ Cantidad total: {df['CANTIDAD'].sum():,.0f}", "INFO")
        log_to_session(f"  ✓ Productos únicos: {df['EAN'].nunique():,}", "INFO")
        
        return df
        
    except Exception as e:
        log_to_session(f"  ✗ Error extrayendo datos Snowflake Sellin: {str(e)}", "ERROR")
        return pd.DataFrame()


# ============================================================================
# FUNCIÓN DE COMPARACIÓN
# ============================================================================

def comparar_fuentes(pais: str, fecha_inicio: str, fecha_fin: str) -> pd.DataFrame:
    """
    Compara datos entre las tres fuentes: SQL Server (mirror), Snowflake ERP, Snowflake Sellin.
    
    Args:
        pais: País
        fecha_inicio: Fecha inicial
        fecha_fin: Fecha final
        
    Returns:
        DataFrame consolidado con diferencias
    """
    log_to_session(f"\n{'='*80}", "INFO")
    log_to_session(f"COMPARACIÓN - {pais}", "INFO")
    log_to_session(f"{'='*80}", "INFO")
    log_to_session(f"Período: {fecha_inicio} a {fecha_fin}", "INFO")
    
    # Extraer datos de las tres fuentes
    df_sql = extraer_datos_sql_server_snowflake(pais, fecha_inicio, fecha_fin)
    df_erp = extraer_datos_snowflake_erp(pais, fecha_inicio, fecha_fin)
    df_sellin = extraer_datos_snowflake_sellin(pais, fecha_inicio, fecha_fin)
    
    # Verificar que hay datos
    if df_sql.empty and df_erp.empty and df_sellin.empty:
        log_to_session(f"  ✗ No hay datos en ninguna fuente para {pais}", "WARNING")
        return pd.DataFrame()
    
    # Normalizar EANs (generar pseudo-EANs para productos sin EAN)
    for df, nombre in [(df_sql, 'SQL'), (df_erp, 'ERP'), (df_sellin, 'Sellin')]:
        if not df.empty:
            sin_ean = df['EAN'].isna() | (df['EAN'] == '')
            if sin_ean.sum() > 0:
                log_to_session(f"  ⚠ {nombre}: {sin_ean.sum():,} productos sin EAN - generando pseudo-EANs", "WARNING")
                df.loc[sin_ean, 'EAN'] = df.loc[sin_ean, 'DESCRIPCION'].apply(generar_pseudo_ean)
    
    # Pivotar cada fuente
    def pivotar(df, sufijo):
        if df.empty:
            return pd.DataFrame()
        return df.groupby(['PAIS', 'EAN', 'NUM_MES', 'ANIO']).agg({
            'CANTIDAD': 'sum',
            'DESCRIPCION': 'first'
        }).reset_index().rename(columns={
            'CANTIDAD': f'CANTIDAD_{sufijo}',
            'DESCRIPCION': f'DESCRIPCION_{sufijo}'
        })
    
    df_sql_pivot = pivotar(df_sql, 'SQL')
    df_erp_pivot = pivotar(df_erp, 'ERP')
    df_sellin_pivot = pivotar(df_sellin, 'SELLIN')
    
    # Merge OUTER JOIN para incluir todos los registros
    df_comparacion = df_sql_pivot
    
    if not df_erp_pivot.empty:
        df_comparacion = df_comparacion.merge(
            df_erp_pivot,
            on=['PAIS', 'EAN', 'NUM_MES', 'ANIO'],
            how='outer'
        )
    else:
        df_comparacion['CANTIDAD_ERP'] = 0
        df_comparacion['DESCRIPCION_ERP'] = ''
    
    if not df_sellin_pivot.empty:
        df_comparacion = df_comparacion.merge(
            df_sellin_pivot,
            on=['PAIS', 'EAN', 'NUM_MES', 'ANIO'],
            how='outer'
        )
    else:
        df_comparacion['CANTIDAD_SELLIN'] = 0
        df_comparacion['DESCRIPCION_SELLIN'] = ''
    
    # Rellenar NULLs con 0
    for col in ['CANTIDAD_SQL', 'CANTIDAD_ERP', 'CANTIDAD_SELLIN']:
        if col in df_comparacion.columns:
            df_comparacion[col] = df_comparacion[col].fillna(0)
        else:
            df_comparacion[col] = 0
    
    # Asignar descripción (prioridad: SQL > ERP > Sellin)
    df_comparacion['DESCRIPCION'] = df_comparacion.apply(
        lambda row: (
            row.get('DESCRIPCION_SQL', '') or 
            row.get('DESCRIPCION_ERP', '') or 
            row.get('DESCRIPCION_SELLIN', '')
        ),
        axis=1
    )
    
    # Calcular diferencias
    df_comparacion['DIF_SQL_ERP'] = df_comparacion['CANTIDAD_SQL'] - df_comparacion['CANTIDAD_ERP']
    df_comparacion['DIF_SQL_SELLIN'] = df_comparacion['CANTIDAD_SQL'] - df_comparacion['CANTIDAD_SELLIN']
    df_comparacion['DIF_ERP_SELLIN'] = df_comparacion['CANTIDAD_ERP'] - df_comparacion['CANTIDAD_SELLIN']
    
    # Seleccionar columnas finales
    columnas_finales = [
        'PAIS', 'EAN', 'DESCRIPCION', 'NUM_MES', 'ANIO',
        'CANTIDAD_SQL', 'CANTIDAD_ERP', 'CANTIDAD_SELLIN',
        'DIF_SQL_ERP', 'DIF_SQL_SELLIN', 'DIF_ERP_SELLIN'
    ]
    df_comparacion = df_comparacion[columnas_finales]
    
    # Resumen consolidado
    log_to_session(f"\n{'='*80}", "INFO")
    log_to_session(f"RESUMEN COMPARACIÓN - {pais}", "INFO")
    log_to_session(f"{'='*80}", "INFO")
    log_to_session(f"Registros totales en comparación: {len(df_comparacion):,}", "INFO")
    log_to_session(f"Productos únicos (EAN): {df_comparacion['EAN'].nunique():,}", "INFO")
    log_to_session(f"\nTOTALES POR FUENTE:", "INFO")
    log_to_session(f"  SQL Server:      {df_comparacion['CANTIDAD_SQL'].sum():>15,.0f}", "INFO")
    log_to_session(f"  Snowflake ERP:   {df_comparacion['CANTIDAD_ERP'].sum():>15,.0f}", "INFO")
    log_to_session(f"  Snowflake Sellin:{df_comparacion['CANTIDAD_SELLIN'].sum():>15,.0f}", "INFO")
    log_to_session(f"\nDIFERENCIAS:", "INFO")
    log_to_session(f"  SQL vs ERP:      {df_comparacion['DIF_SQL_ERP'].sum():>15,.0f}", "INFO")
    log_to_session(f"  SQL vs Sellin:   {df_comparacion['DIF_SQL_SELLIN'].sum():>15,.0f}", "INFO")
    log_to_session(f"  ERP vs Sellin:   {df_comparacion['DIF_ERP_SELLIN'].sum():>15,.0f}", "INFO")
    
    # Coincidencias
    coincidencias_sql_erp = (df_comparacion['DIF_SQL_ERP'] == 0).sum()
    coincidencias_sql_sellin = (df_comparacion['DIF_SQL_SELLIN'] == 0).sum()
    coincidencias_erp_sellin = (df_comparacion['DIF_ERP_SELLIN'] == 0).sum()
    
    total = len(df_comparacion)
    log_to_session(f"\nCOINCIDENCIAS (registros con diferencia = 0):", "INFO")
    log_to_session(f"  SQL vs ERP:      {coincidencias_sql_erp:>6,} ({coincidencias_sql_erp/total*100:>5.1f}%)", "INFO")
    log_to_session(f"  SQL vs Sellin:   {coincidencias_sql_sellin:>6,} ({coincidencias_sql_sellin/total*100:>5.1f}%)", "INFO")
    log_to_session(f"  ERP vs Sellin:   {coincidencias_erp_sellin:>6,} ({coincidencias_erp_sellin/total*100:>5.1f}%)", "INFO")
    
    return df_comparacion


# ============================================================================
# FUNCIÓN DE VERIFICACIÓN
# ============================================================================

def verificar_pais(pais: str, fecha_inicio: str, fecha_fin: str) -> Dict:
    """
    Verifica la integridad de datos de un país.
    
    Args:
        pais: País a verificar
        fecha_inicio: Fecha inicial
        fecha_fin: Fecha final
        
    Returns:
        Dict con métricas de verificación
    """
    log_to_session(f"\n{'='*80}", "INFO")
    log_to_session(f"VERIFICACIÓN - {pais}", "INFO")
    log_to_session(f"{'='*80}", "INFO")
    
    try:
        conn = get_snowflake_connection()
        
        # Tabla SQL Server (mirror)
        tabla_sql = TABLAS_CONFIG[pais]['sql_server_table']
        tabla_erp = TABLAS_CONFIG[pais]['erp_table']
        tabla_sellin = TABLAS_CONFIG[pais]['sellin_table']
        
        # Contar registros en SQL Server (mirror)
        log_to_session(f"Contando registros en {tabla_sql}...", "INFO")
        query_sql = f"""
        SELECT COUNT(*) as total
        FROM {tabla_sql}
        WHERE FEC_FECHA_DOCUMENTO BETWEEN '{fecha_inicio}' AND '{fecha_fin}'
            AND REBATE = 0
            AND ESTADO_DOCUMENTO = 'Terminado'
            AND ESTADO_ANULADO = 'No'
        """
        sql_count = conn.query(query_sql)['TOTAL'][0]
        log_to_session(f"  ✓ SQL Server: {sql_count:,} registros", "INFO")
        
        # Contar registros en Snowflake ERP
        log_to_session(f"Contando registros en {tabla_erp}...", "INFO")
        query_erp = f"""
        SELECT COUNT(*) as total
        FROM {tabla_erp}
        WHERE FEC_FECHA_DOCUMENTO BETWEEN '{fecha_inicio}' AND '{fecha_fin}'
            AND REBATE = 0
            AND ESTADO_DOCUMENTO = 'Terminado'
            AND ESTADO_ANULADO = 'No'
        """
        erp_count = conn.query(query_erp)['TOTAL'][0]
        log_to_session(f"  ✓ Snowflake ERP: {erp_count:,} registros", "INFO")
        
        # Contar registros en Snowflake Sellin
        fecha_ini = datetime.strptime(fecha_inicio, '%Y-%m-%d')
        fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d')
        anio_ini, mes_ini = fecha_ini.year, fecha_ini.month
        anio_fin, mes_fin = fecha_fin_dt.year, fecha_fin_dt.month
        
        log_to_session(f"Contando registros en {tabla_sellin}...", "INFO")
        query_sellin = f"""
        SELECT COUNT(*) as total
        FROM {tabla_sellin}
        WHERE (ANIO > {anio_ini} OR (ANIO = {anio_ini} AND NUM_MES >= {mes_ini}))
            AND (ANIO < {anio_fin} OR (ANIO = {anio_fin} AND NUM_MES <= {mes_fin}))
        """
        sellin_count = conn.query(query_sellin)['TOTAL'][0]
        log_to_session(f"  ✓ Snowflake Sellin: {sellin_count:,} registros", "INFO")
        
        # Calcular diferencias
        dif_sql_erp = sql_count - erp_count
        dif_sql_sellin = sql_count - sellin_count
        dif_erp_sellin = erp_count - sellin_count
        
        log_to_session(f"\nDIFERENCIAS:", "INFO")
        log_to_session(f"  SQL vs ERP:      {dif_sql_erp:>10,}", "INFO")
        log_to_session(f"  SQL vs Sellin:   {dif_sql_sellin:>10,}", "INFO")
        log_to_session(f"  ERP vs Sellin:   {dif_erp_sellin:>10,}", "INFO")
        
        return {
            'pais': pais,
            'sql_registros': sql_count,
            'snow_erp_registros': erp_count,
            'snow_sellin_registros': sellin_count,
            'diferencia_sql_erp': dif_sql_erp,
            'diferencia_sql_sellin': dif_sql_sellin,
            'diferencia_erp_sellin': dif_erp_sellin,
            'match_sql_erp': '✓ SI' if dif_sql_erp == 0 else '✗ NO',
            'match_sql_sellin': '✓ SI' if dif_sql_sellin == 0 else '✗ NO',
            'match_erp_sellin': '✓ SI' if dif_erp_sellin == 0 else '✗ NO'
        }
        
    except Exception as e:
        log_to_session(f"  ✗ Error verificando {pais}: {str(e)}", "ERROR")
        return {
            'pais': pais,
            'sql_registros': 0,
            'snow_erp_registros': 0,
            'snow_sellin_registros': 0,
            'diferencia_sql_erp': 0,
            'diferencia_sql_sellin': 0,
            'diferencia_erp_sellin': 0,
            'match_sql_erp': 'ERROR',
            'match_sql_sellin': 'ERROR',
            'match_erp_sellin': 'ERROR'
        }


# ============================================================================
# INTERFAZ STREAMLIT
# ============================================================================

# Mostrar versión
st.sidebar.caption(f"🔧 Versión: {__version__}")

# Sidebar para configuración
st.sidebar.header("⚙️ Configuración")

# Selector de modo
modo = st.sidebar.radio(
    "🎯 Modo de Operación",
    ["📊 Comparación Facturación", "🔍 Verificación ERP"],
    help="Selecciona el modo de operación"
)

st.sidebar.markdown("---")

# Selector de fechas
col1, col2 = st.sidebar.columns(2)
with col1:
    fecha_inicio = st.date_input(
        "Fecha Inicio",
        value=datetime.now() - timedelta(days=30),
        max_value=datetime.now()
    )
with col2:
    fecha_fin = st.date_input(
        "Fecha Fin",
        value=datetime.now(),
        max_value=datetime.now()
    )

# Validar fechas
if fecha_inicio >= fecha_fin:
    st.sidebar.error("❌ La fecha de inicio debe ser anterior a la fecha de fin")
    st.stop()

# Convertir a string
fecha_inicio_str = fecha_inicio.strftime('%Y-%m-%d')
fecha_fin_str = fecha_fin.strftime('%Y-%m-%d')

st.sidebar.markdown(f"**Periodo:** {fecha_inicio_str} a {fecha_fin_str}")

# Selector de países
paises = st.sidebar.multiselect(
    "Seleccionar Países",
    options=['CHILE', 'PERU', 'COLOMBIA', 'ECUADOR'],
    default=['CHILE']
)

if not paises:
    st.warning("⚠️ Selecciona al menos un país")
    st.stop()

# Opción para mostrar logs
mostrar_logs = st.sidebar.checkbox("Mostrar logs detallados", value=False)

# Botón para ejecutar
st.sidebar.markdown("---")
boton_label = "🚀 Ejecutar Comparación" if modo == "📊 Comparación Facturación" else "🔍 Ejecutar Verificación"

if st.sidebar.button(boton_label, type="primary"):
    clear_log()  # Limpiar logs anteriores
    st.session_state['ejecutar'] = True
    st.session_state['modo'] = modo
    st.rerun()

# ============================================================================
# MODO: COMPARACIÓN FACTURACIÓN
# ============================================================================

if st.session_state.get('ejecutar') and st.session_state.get('modo') == "📊 Comparación Facturación":
    st.title("📊 Comparación de Facturación Multi-Fuente")
    st.markdown(f"**Periodo:** {fecha_inicio_str} a {fecha_fin_str}")
    st.markdown("---")
    
    # Crear tabs por país
    tabs = st.tabs([f"🌎 {pais}" for pais in paises])
    
    resultados_consolidado = []
    
    for idx, pais in enumerate(paises):
        with tabs[idx]:
            with st.spinner(f"Procesando {pais}..."):
                df_comparacion = comparar_fuentes(pais, fecha_inicio_str, fecha_fin_str)
                
                if not df_comparacion.empty:
                    # Métricas
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric(
                            "Total SQL Server",
                            f"{df_comparacion['CANTIDAD_SQL'].sum():,.0f}"
                        )
                    
                    with col2:
                        st.metric(
                            "Total Snowflake ERP",
                            f"{df_comparacion['CANTIDAD_ERP'].sum():,.0f}",
                            delta=f"{df_comparacion['DIF_SQL_ERP'].sum():,.0f}"
                        )
                    
                    with col3:
                        st.metric(
                            "Total Snowflake Sellin",
                            f"{df_comparacion['CANTIDAD_SELLIN'].sum():,.0f}",
                            delta=f"{df_comparacion['DIF_SQL_SELLIN'].sum():,.0f}"
                        )
                    
                    with col4:
                        st.metric(
                            "Productos Únicos",
                            f"{df_comparacion['EAN'].nunique():,}"
                        )
                    
                    st.markdown("---")
                    
                    # Tabla de datos
                    st.subheader("📋 Detalle de Comparación")
                    st.dataframe(
                        df_comparacion,
                        use_container_width=True,
                        height=400
                    )
                    
                    # Botones de descarga
                    col_desc1, col_desc2 = st.columns(2)
                    
                    with col_desc1:
                        # CSV
                        csv = df_comparacion.to_csv(index=False).encode('utf-8')
                        st.download_button(
                            label=f"📥 Descargar CSV - {pais}",
                            data=csv,
                            file_name=f"comparacion_{pais}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                            mime="text/csv"
                        )
                    
                    with col_desc2:
                        # Excel
                        buffer = io.BytesIO()
                        with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
                            df_comparacion.to_excel(writer, index=False, sheet_name=pais)
                        
                        st.download_button(
                            label=f"📥 Descargar Excel - {pais}",
                            data=buffer.getvalue(),
                            file_name=f"comparacion_{pais}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                    
                    # Agregar a consolidado
                    resultados_consolidado.append(df_comparacion)
                else:
                    st.warning(f"⚠️ No hay datos disponibles para {pais}")
    
    # Resumen consolidado
    if resultados_consolidado:
        st.markdown("---")
        st.subheader("📊 Resumen Consolidado - Todos los Países")
        
        df_consolidado = pd.concat(resultados_consolidado, ignore_index=True)
        
        # Métricas generales
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Países Procesados", len(paises))
        
        with col2:
            st.metric("Total Registros", f"{len(df_consolidado):,}")
        
        with col3:
            st.metric("Total SQL Server", f"{df_consolidado['CANTIDAD_SQL'].sum():,.0f}")
        
        with col4:
            st.metric("Total Snowflake ERP", f"{df_consolidado['CANTIDAD_ERP'].sum():,.0f}")
        
        # Descarga consolidada
        st.markdown("### 📥 Descargar Resumen Consolidado")
        
        col_cons1, col_cons2 = st.columns(2)
        
        with col_cons1:
            csv_consolidado = df_consolidado.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Descargar CSV Consolidado",
                data=csv_consolidado,
                file_name=f"comparacion_consolidado_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
        
        with col_cons2:
            buffer_cons = io.BytesIO()
            with pd.ExcelWriter(buffer_cons, engine='xlsxwriter') as writer:
                for pais, df_pais in df_consolidado.groupby('PAIS'):
                    df_pais.to_excel(writer, index=False, sheet_name=pais)
            
            st.download_button(
                label="📥 Descargar Excel Consolidado",
                data=buffer_cons.getvalue(),
                file_name=f"comparacion_consolidado_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
    
    # Mostrar logs si está activado
    if mostrar_logs:
        with st.expander("📄 Ver logs detallados"):
            st.text(get_log_text())
        
        # Botón para descargar log
        log_text = get_log_text()
        if log_text:
            st.download_button(
                label="📥 Descargar Log TXT",
                data=log_text.encode('utf-8'),
                file_name=f"comparacion_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )

# ============================================================================
# MODO: VERIFICACIÓN ERP
# ============================================================================

elif st.session_state.get('ejecutar') and st.session_state.get('modo') == "🔍 Verificación ERP":
    st.title("🔍 Verificación de Integridad de Datos ERP")
    st.markdown(f"**Periodo:** {fecha_inicio_str} a {fecha_fin_str}")
    st.markdown("---")
    
    resultados_verificacion = []
    
    # Barra de progreso
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for idx, pais in enumerate(paises):
        status_text.text(f"Verificando {pais}... ({idx+1}/{len(paises)})")
        progress_bar.progress((idx + 1) / len(paises))
        
        resultado = verificar_pais(pais, fecha_inicio_str, fecha_fin_str)
        resultados_verificacion.append(resultado)
    
    status_text.text("✓ Verificación completada")
    
    # Crear DataFrame de resultados
    df_verificacion = pd.DataFrame(resultados_verificacion)
    
    # Tabla comparativa
    st.subheader("📊 Tabla Comparativa")
    
    # Aplicar estilo
    def color_match(val):
        if val == '✓ SI':
            return 'background-color: #d4edda; color: #155724'
        elif val == '✗ NO':
            return 'background-color: #f8d7da; color: #721c24'
        else:
            return ''
    
    styled_df = df_verificacion.style.applymap(
        color_match,
        subset=['match_sql_erp', 'match_sql_sellin', 'match_erp_sellin']
    )
    
    st.dataframe(styled_df, use_container_width=True, height=300)
    
    # Métricas generales
    st.markdown("---")
    st.subheader("📈 Métricas Generales")
    
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    
    with col1:
        st.metric("Total Países", len(paises))
    
    with col2:
        total_sql = df_verificacion['sql_registros'].sum()
        st.metric("Total SQL Server", f"{total_sql:,}")
    
    with col3:
        total_erp = df_verificacion['snow_erp_registros'].sum()
        st.metric("Total Snow ERP", f"{total_erp:,}")
    
    with col4:
        total_sellin = df_verificacion['snow_sellin_registros'].sum()
        st.metric("Total Snow Sellin", f"{total_sellin:,}")
    
    with col5:
        matches_erp = (df_verificacion['match_sql_erp'] == '✓ SI').sum()
        st.metric("Match SQL-ERP", f"{matches_erp}/{len(paises)}")
    
    with col6:
        matches_sellin = (df_verificacion['match_sql_sellin'] == '✓ SI').sum()
        st.metric("Match SQL-Sellin", f"{matches_sellin}/{len(paises)}")
    
    # Detalles por país
    st.markdown("---")
    st.subheader("🔍 Detalles por País")
    
    for resultado in resultados_verificacion:
        with st.expander(f"📌 {resultado['pais']}"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("SQL Server", f"{resultado['sql_registros']:,}")
                st.metric("Diferencia SQL-ERP", f"{resultado['diferencia_sql_erp']:,}")
            
            with col2:
                st.metric("Snowflake ERP", f"{resultado['snow_erp_registros']:,}")
                st.metric("Diferencia SQL-Sellin", f"{resultado['diferencia_sql_sellin']:,}")
            
            with col3:
                st.metric("Snowflake Sellin", f"{resultado['snow_sellin_registros']:,}")
                st.metric("Diferencia ERP-Sellin", f"{resultado['diferencia_erp_sellin']:,}")
    
    # Mostrar logs si está activado
    if mostrar_logs:
        with st.expander("📄 Ver logs detallados"):
            st.text(get_log_text())
        
        # Botón para descargar log
        log_text = get_log_text()
        if log_text:
            st.download_button(
                label="📥 Descargar Log TXT",
                data=log_text.encode('utf-8'),
                file_name=f"verificacion_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )

else:
    # Pantalla inicial
    st.title("📊 Sistema de Comparación y Verificación de Datos")
    st.markdown("### Bienvenido a la aplicación de análisis de facturación")
    
    st.markdown("""
    Esta aplicación te permite:
    
    - **📊 Comparación Facturación**: Compara cantidades vendidas entre diferentes fuentes de datos
    - **🔍 Verificación ERP**: Verifica la integridad de los datos entre sistemas
    
    **Instrucciones:**
    1. Selecciona el modo de operación en el panel izquierdo
    2. Configura el rango de fechas
    3. Selecciona los países a analizar
    4. Haz clic en el botón de ejecución
    
    **Nota**: Esta versión está optimizada para Snowflake Streamlit y utiliza solo datos almacenados en Snowflake.
    """)
    
    st.info("💡 Selecciona un modo y configura los parámetros en el panel izquierdo para comenzar.")
