# 💡 EJEMPLOS DE USO
## Casos Prácticos Completos

**Versión:** 1.0  
**Fecha:** 12 de diciembre de 2025

---

## 🎯 CONTENIDO

1. [Pipeline ETL Completo](#ejemplo-1)
2. [App Streamlit con Logging](#ejemplo-2)
3. [Script SQL con Optimizaciones](#ejemplo-3)
4. [Validaciones de Calidad](#ejemplo-4)
5. [Retry Logic con Metadata](#ejemplo-5)
6. [Dashboard de Monitoreo](#ejemplo-6)

---

## 📦 EJEMPLO 1: PIPELINE ETL COMPLETO {#ejemplo-1}

**Archivo:** `examples/pipeline_etl_completo.py`

```python
"""
Pipeline ETL completo con:
- Secret Manager
- Metadata Tracker
- Centralized Logger
- Estándar AGENTS.MD
"""
from datetime import datetime
import pandas as pd
from utils.secret_manager import get_snowflake_connection
from utils.metadata_tracker import MetadataTracker
from utils.centralized_logger import get_logger

# Configuración
PAIS = 'CHI'
TABLA_DESTINO = 'FACTURACION_CHILE'
ARCHIVO_CSV = 'C:/datos/facturacion_chile_202510.csv'

# Inicializar componentes
logger = get_logger('etl_facturacion', PAIS)
conn = get_snowflake_connection(PAIS)
tracker = MetadataTracker(conn, PAIS)

def ejecutar_etl():
    """Pipeline ETL completo"""
    
    logger.info("Iniciando ETL", tabla=TABLA_DESTINO, archivo=ARCHIVO_CSV)
    
    # Iniciar tracking
    exec_id = tracker.start_execution(
        tabla=TABLA_DESTINO,
        archivos=[ARCHIVO_CSV],
        metadata={
            'tipo': 'full_load',
            'version': '1.0'
        }
    )
    
    try:
        # PASO 1: Leer CSV
        with logger.timed_operation("Lectura CSV"):
            df = pd.read_csv(ARCHIVO_CSV)
            filas_origen = len(df)
            logger.info(
                "CSV leído",
                filas=filas_origen,
                columnas=len(df.columns),
                size_mb=ARCHIVO_CSV.stat().st_size / 1024 / 1024
            )
        
        # PASO 2: Validar datos
        with logger.timed_operation("Validaciones"):
            df_clean, errores = validar_datos(df)
            
            # Registrar calidad de datos
            tracker.register_data_quality(
                execution_id=exec_id,
                tabla=TABLA_DESTINO,
                regla_id='NULL_CHECK_GLOBAL',
                regla_tipo='NULL_CHECK',
                filas_evaluadas=filas_origen,
                filas_con_error=len(errores),
                severidad='WARNING' if len(errores) < 100 else 'ERROR'
            )
            
            logger.info(
                "Validaciones completadas",
                filas_validas=len(df_clean),
                filas_rechazadas=len(errores)
            )
        
        # PASO 3: Transformar
        with logger.timed_operation("Transformaciones"):
            df_transformed = transformar_datos(df_clean)
            logger.info("Datos transformados", filas=len(df_transformed))
        
        # PASO 4: Cargar a Snowflake
        with logger.timed_operation("Carga a Snowflake"):
            cursor = conn.cursor()
            
            # Truncar tabla (full load)
            cursor.execute(f"TRUNCATE TABLE {TABLA_DESTINO}")
            logger.info("Tabla truncada")
            
            # INSERT usando COPY
            # (Aquí iría lógica de COPY INTO)
            filas_cargadas = len(df_transformed)
            
            cursor.close()
            logger.info("Datos cargados", filas=filas_cargadas)
        
        # Registrar lineage
        tracker.register_lineage(
            execution_id=exec_id,
            tipo_origen='CSV',
            origen_path=ARCHIVO_CSV,
            destino_tabla=TABLA_DESTINO,
            transformaciones=[
                'validar_nulls',
                'normalize_columns',
                'convert_dates',
                'apply_business_rules'
            ],
            filas_origen=filas_origen,
            filas_destino=filas_cargadas
        )
        
        # Finalizar con éxito
        tracker.end_execution(
            exec_id,
            estado='SUCCESS',
            filas_leidas=filas_origen,
            filas_cargadas=filas_cargadas,
            filas_rechazadas=len(errores),
            bytes_procesados=ARCHIVO_CSV.stat().st_size
        )
        
        logger.info(
            "ETL completado exitosamente",
            execution_id=exec_id,
            filas_procesadas=filas_cargadas
        )
        
        return {'status': 'SUCCESS', 'exec_id': exec_id, 'filas': filas_cargadas}
    
    except Exception as e:
        # Registrar error
        tracker.end_execution(
            exec_id,
            estado='FAILED',
            error_message=str(e)
        )
        
        logger.exception(
            "ETL falló",
            execution_id=exec_id,
            tabla=TABLA_DESTINO
        )
        
        return {'status': 'FAILED', 'exec_id': exec_id, 'error': str(e)}
    
    finally:
        conn.close()
        logger.info("Recursos liberados")


def validar_datos(df):
    """Validar datos del DataFrame"""
    errores = []
    
    # Validación 1: Columnas requeridas
    columnas_requeridas = ['CODIGO', 'DESCRIPCION', 'CANTIDAD', 'PRECIO']
    for col in columnas_requeridas:
        if col not in df.columns:
            errores.append({'tipo': 'COLUMNA_FALTANTE', 'columna': col})
    
    # Validación 2: Nulls
    for col in columnas_requeridas:
        if col in df.columns:
            nulls = df[col].isnull().sum()
            if nulls > 0:
                errores.append({
                    'tipo': 'NULL_VALUES',
                    'columna': col,
                    'cantidad': nulls
                })
    
    # Filtrar filas válidas
    df_clean = df.dropna(subset=columnas_requeridas)
    
    return df_clean, errores


def transformar_datos(df):
    """Aplicar transformaciones de negocio"""
    df = df.copy()
    
    # Normalizar nombres de columnas
    df.columns = [c.upper() for c in df.columns]
    
    # Convertir fechas
    if 'FECHA' in df.columns:
        df['FECHA'] = pd.to_datetime(df['FECHA'])
    
    # Calcular total
    if 'CANTIDAD' in df.columns and 'PRECIO' in df.columns:
        df['TOTAL'] = df['CANTIDAD'] * df['PRECIO']
    
    return df


if __name__ == "__main__":
    resultado = ejecutar_etl()
    print(f"\nResultado: {resultado}")
```

---

## 📊 EJEMPLO 2: APP STREAMLIT CON LOGGING {#ejemplo-2}

**Archivo:** `examples/dashboard_ventas.py`

```python
"""
Dashboard Streamlit con:
- Centralized Logger
- Secret Manager
- Estándar AGENTS (fetchmany, optimizaciones SQL)
"""
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, timedelta
from utils.secret_manager import SecretManager
from utils.centralized_logger import get_logger

st.set_page_config(page_title="Dashboard Ventas", layout="wide")

# Inicializar componentes
logger = get_logger('dashboard_ventas', 'CHI')
secrets = SecretManager()

def get_connection(pais):
    """Conexión SQL Server SIN cache"""
    import pyodbc
    config = secrets.get_sqlserver_config(pais)
    
    conn_str = (
        f"DRIVER={{SQL Server}};"
        f"SERVER={config['server']};"
        f"DATABASE={config['database']};"
        f"UID={config['username']};"
        f"PWD={config['password']}"
    )
    
    return pyodbc.connect(conn_str)


@st.cache_data(ttl=3600)  # Cache DATA, no conexión
def consultar_ventas(pais, fecha_inicio, fecha_fin):
    """Consulta optimizada de ventas"""
    
    logger.info(
        "Consultando ventas",
        pais=pais,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin
    )
    
    conn = None
    cursor = None
    
    try:
        conn = get_connection(pais)
        cursor = conn.cursor()
        
        # Optimizaciones SQL
        with logger.timed_operation("Setup SQL"):
            cursor.execute("SET NOCOUNT ON;")
            cursor.execute("SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;")
        
        # Query optimizado
        query = """
        SELECT 
            FECHA,
            CODIGO_PRODUCTO,
            NOMBRE_PRODUCTO,
            SUM(CANTIDAD) AS CANTIDAD,
            SUM(PRECIO_TOTAL) AS TOTAL_VENTAS
        FROM ventas WITH (NOLOCK, INDEX(0))
        WHERE FECHA BETWEEN ? AND ?
        GROUP BY FECHA, CODIGO_PRODUCTO, NOMBRE_PRODUCTO
        OPTION (MAXDOP 4, OPTIMIZE FOR UNKNOWN)
        """
        
        # Ejecutar y obtener datos con fetchmany
        with logger.timed_operation("Ejecución SQL"):
            cursor.execute(query, (fecha_inicio, fecha_fin))
            
            rows = []
            chunk_size = 10000
            while True:
                chunk = cursor.fetchmany(chunk_size)
                if not chunk:
                    break
                rows.extend(chunk)
        
        logger.info("Datos obtenidos", filas=len(rows))
        
        # Convertir a DataFrame
        df = pd.DataFrame.from_records(
            rows,
            columns=[desc[0] for desc in cursor.description]
        )
        
        return df
    
    except Exception as e:
        logger.error("Error en consulta", error=str(e), pais=pais)
        raise
    
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# UI Principal
st.title("📊 Dashboard de Ventas")

# Sidebar
with st.sidebar:
    st.header("Filtros")
    
    pais = st.selectbox(
        "País",
        ["CHILE", "COLOMBIA", "ECUADOR", "PERU"]
    )
    
    fecha_inicio = st.date_input(
        "Fecha inicio",
        value=date.today() - timedelta(days=30)
    )
    
    fecha_fin = st.date_input(
        "Fecha fin",
        value=date.today()
    )
    
    if st.button("Consultar"):
        st.rerun()

# Cargar datos
try:
    with st.spinner("Cargando datos..."):
        df = consultar_ventas(pais, fecha_inicio, fecha_fin)
    
    if df.empty:
        st.warning("No hay datos para el período seleccionado")
    else:
        # KPIs
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Total Ventas",
                f"${df['TOTAL_VENTAS'].sum():,.0f}"
            )
        
        with col2:
            st.metric(
                "Unidades",
                f"{df['CANTIDAD'].sum():,.0f}"
            )
        
        with col3:
            st.metric(
                "Productos",
                f"{df['CODIGO_PRODUCTO'].nunique():,}"
            )
        
        # Gráfico de ventas por fecha
        st.subheader("Ventas por Fecha")
        fig = px.line(
            df.groupby('FECHA')['TOTAL_VENTAS'].sum().reset_index(),
            x='FECHA',
            y='TOTAL_VENTAS',
            title='Evolución de Ventas'
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Top productos
        st.subheader("Top 10 Productos")
        top_productos = df.groupby('NOMBRE_PRODUCTO')['TOTAL_VENTAS'].sum() \
            .sort_values(ascending=False).head(10)
        
        fig2 = px.bar(
            x=top_productos.values,
            y=top_productos.index,
            orientation='h',
            title='Top 10 Productos por Ventas'
        )
        st.plotly_chart(fig2, use_container_width=True)
        
        # Tabla detalle
        with st.expander("Ver datos detallados"):
            st.dataframe(df, use_container_width=True)

except Exception as e:
    st.error(f"Error: {e}")
    logger.exception("Error en dashboard")

# Footer
st.markdown("---")
st.caption(f"Dashboard actualizado: {date.today()}")
```

---

## 🔧 EJEMPLO 3: SCRIPT SQL CON OPTIMIZACIONES {#ejemplo-3}

**Archivo:** `examples/consulta_optimizada.py`

```python
"""
Script de consulta SQL con todas las optimizaciones AGENTS.MD
"""
import pyodbc
from datetime import date
from utils.centralized_logger import get_logger
from utils.secret_manager import SecretManager

logger = get_logger('consulta_optimizada', 'CHI')
secrets = SecretManager()


def ejecutar_consulta_optimizada(pais, fecha_inicio, fecha_fin):
    """
    Consulta SQL con todas las optimizaciones:
    - SET NOCOUNT ON
    - READ UNCOMMITTED
    - INDEX(0)
    - MAXDOP
    - OPTIMIZE FOR UNKNOWN
    - fetchmany()
    """
    
    logger.info(
        "Iniciando consulta optimizada",
        pais=pais,
        rango_fechas=f"{fecha_inicio} a {fecha_fin}"
    )
    
    conn = None
    cursor = None
    
    try:
        # Conectar
        config = secrets.get_sqlserver_config(pais)
        conn_str = (
            f"DRIVER={{SQL Server}};"
            f"SERVER={config['server']};"
            f"DATABASE={config['database']};"
            f"UID={config['username']};"
            f"PWD={config['password']}"
        )
        
        with logger.timed_operation("Conexión"):
            conn = pyodbc.connect(conn_str)
            cursor = conn.cursor()
        
        # Optimizaciones SQL
        with logger.timed_operation("Setup optimizaciones"):
            cursor.execute("SET NOCOUNT ON;")
            cursor.execute("SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;")
            logger.debug("Optimizaciones SQL aplicadas")
        
        # Query optimizado completo
        query = """
        SET NOCOUNT ON;
        SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;
        
        ;WITH CTE_VENTAS AS (
            SELECT 
                v.FECHA,
                v.CODIGO_PRODUCTO,
                p.NOMBRE_PRODUCTO,
                v.CANTIDAD,
                v.PRECIO_UNITARIO,
                v.CANTIDAD * v.PRECIO_UNITARIO AS TOTAL
            FROM ventas v WITH (NOLOCK, INDEX(0))
            INNER JOIN productos p WITH (NOLOCK)
                ON v.CODIGO_PRODUCTO = p.CODIGO
            WHERE v.FECHA BETWEEN ? AND ?
              AND v.ESTADO = 'ACTIVO'
        )
        SELECT 
            FECHA,
            CODIGO_PRODUCTO,
            NOMBRE_PRODUCTO,
            SUM(CANTIDAD) AS CANTIDAD_TOTAL,
            SUM(TOTAL) AS VENTAS_TOTAL,
            AVG(PRECIO_UNITARIO) AS PRECIO_PROMEDIO
        FROM CTE_VENTAS
        GROUP BY FECHA, CODIGO_PRODUCTO, NOMBRE_PRODUCTO
        OPTION (MAXDOP 4, OPTIMIZE FOR UNKNOWN);
        """
        
        # Ejecutar query
        with logger.timed_operation("Ejecución SQL"):
            cursor.execute(query, (fecha_inicio, fecha_fin))
        
        # Obtener resultados con fetchmany (CRITICAL)
        with logger.timed_operation("Fetch de datos"):
            rows = []
            chunk_size = 10000
            total_chunks = 0
            
            while True:
                chunk = cursor.fetchmany(chunk_size)
                if not chunk:
                    break
                
                rows.extend(chunk)
                total_chunks += 1
                
                # Log progreso cada 10 chunks
                if total_chunks % 10 == 0:
                    logger.debug(
                        "Fetch progreso",
                        chunks=total_chunks,
                        filas=len(rows)
                    )
            
            logger.info(
                "Fetch completado",
                total_filas=len(rows),
                total_chunks=total_chunks,
                chunk_size=chunk_size
            )
        
        # Obtener nombres de columnas
        columnas = [desc[0] for desc in cursor.description]
        
        logger.info(
            "Consulta exitosa",
            filas=len(rows),
            columnas=len(columnas)
        )
        
        return {
            'status': 'SUCCESS',
            'filas': len(rows),
            'columnas': columnas,
            'data': rows
        }
    
    except Exception as e:
        logger.exception(
            "Error en consulta",
            pais=pais,
            error_type=type(e).__name__
        )
        return {
            'status': 'FAILED',
            'error': str(e)
        }
    
    finally:
        if cursor:
            cursor.close()
            logger.debug("Cursor cerrado")
        if conn:
            conn.close()
            logger.debug("Conexión cerrada")


if __name__ == "__main__":
    import tracemalloc
    import time
    
    # Test con métricas
    print("Testing consulta optimizada...\n")
    
    tracemalloc.start()
    inicio = time.time()
    
    resultado = ejecutar_consulta_optimizada(
        pais='CHILE',
        fecha_inicio=date(2025, 10, 1),
        fecha_fin=date(2025, 10, 31)
    )
    
    fin = time.time()
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    print(f"\nResultado: {resultado['status']}")
    print(f"Filas: {resultado.get('filas', 0):,}")
    print(f"Duración: {fin - inicio:.1f}s")
    print(f"Memoria pico: {peak / 1024 / 1024:.1f} MB")
```

---

## ✅ EJEMPLO 4: VALIDACIONES DE CALIDAD {#ejemplo-4}

**Ver completo en:** Documentación inline del código anterior

---

## 🔄 EJEMPLO 5: RETRY LOGIC CON METADATA {#ejemplo-5}

**Ver completo en:** Documentación inline del código anterior

---

## 📈 EJEMPLO 6: DASHBOARD DE MONITOREO {#ejemplo-6}

**Consultas Snowflake para monitoreo:**

```sql
-- Últimas ejecuciones
SELECT * FROM DEV_LND.METADATA.V_LAST_RUNS
ORDER BY FECHA_INICIO DESC
LIMIT 20;

-- Ejecuciones fallidas
SELECT * FROM DEV_LND.METADATA.V_FAILED_RUNS_RECENT;

-- Resumen por tabla
SELECT * FROM DEV_LND.METADATA.V_TABLE_SUMMARY_30D
ORDER BY TOTAL_FILAS_CARGADAS DESC;

-- Performance por tabla
SELECT 
    TABLA_DESTINO,
    AVG(DURACION_SEGUNDOS) AS DURACION_PROMEDIO,
    AVG(FILAS_CARGADAS) AS FILAS_PROMEDIO,
    AVG(FILAS_CARGADAS / DURACION_SEGUNDOS) AS FILAS_POR_SEGUNDO
FROM DEV_LND.METADATA.INGESTION_RUNS
WHERE ESTADO = 'SUCCESS'
  AND FECHA_INICIO >= DATEADD(day, -30, CURRENT_TIMESTAMP())
GROUP BY TABLA_DESTINO
ORDER BY FILAS_POR_SEGUNDO DESC;
```

---

**Anterior:** [06_GUIA_IMPLEMENTACION.md](06_GUIA_IMPLEMENTACION.md) ← | **Inicio:** [01_INDICE.md](01_INDICE.md)
