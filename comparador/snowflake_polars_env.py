# nombre: snowflake_polars_env.py
# fecha: 2025-11-12
# utilidad: leer tablas de Snowflake y procesarlas con Polars
# función/API: combina Snowflake Connector + Polars
# descripción: carga datos de Snowflake y los transforma en un DataFrame Polars
# ejemplo: filtra y agrupa resultados por campo EMPRESA_ID

import os
import sys
import polars as pl
import snowflake.connector
from dotenv import load_dotenv
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

load_dotenv()

user=os.getenv("SNOWFLAKE_USER")
password=os.getenv("SNOWFLAKE_PASSWORD")
account=os.getenv("SNOWFLAKE_ACCOUNT")
warehouse=os.getenv("SNOWFLAKE_WAREHOUSE")
databasechi=os.getenv("SNOWFLAKE_DATABASE_CHI")
schemachi=os.getenv("SNOWFLAKE_SCHEMA_CHI")
role=os.getenv("SNOWFLAKE_ROLE")

version = sys.version_info
modo_concurrente = version >= (3, 13)

# --- SOLUCIÓN: Usar pandas como intermediario ---
def leer_tabla_pandas(tabla: str) -> pl.DataFrame:
    """Usa pandas como intermediario para manejar tipos mixtos"""
    conn = snowflake.connector.connect(
        user=user,
        password=password,
        account=account,
        warehouse=warehouse,
        database=databasechi,
        schema=schemachi,
        role=role
    )
    
    try:
        # Pandas maneja mejor los tipos mixtos de Snowflake
        df_pandas = pd.read_sql_query(f"SELECT * FROM {tabla}", conn)
        print(f"✅ Tabla {tabla} cargada via pandas: {df_pandas.shape}")
        
        # Convertir a Polars
        df_polars = pl.from_pandas(df_pandas)
        return df_polars
        
    except Exception as e:
        print(f"❌ Error cargando {tabla}: {e}")
        return pl.DataFrame()
    finally:
        conn.close()

# --- SOLUCIÓN ALTERNATIVA: Especificar tipos manualmente ---
def leer_tabla_con_esquema(tabla: str) -> pl.DataFrame:
    """Especificar esquema manualmente para evitar inferencia"""
    conn = snowflake.connector.connect(
        user=user,
        password=password,
        account=account,
        warehouse=warehouse,
        database=databasechi,
        schema=schemachi,
        role=role
    )
    
    try:
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM {tabla}")
        data = cur.fetchall()
        cols = [desc[0] for desc in cur.description]
        
        # Crear lista de diccionarios
        dict_data = []
        for row in data:
            dict_row = {col: row[i] for i, col in enumerate(cols)}
            dict_data.append(dict_row)
        
        # Crear DataFrame con inferencia extendida
        df = pl.from_dicts(dict_data, infer_schema_length=10000)
        print(f"✅ Tabla {tabla} cargada con esquema extendido: {df.shape}")
        return df
        
    except Exception as e:
        print(f"❌ Error cargando {tabla}: {e}")
        # Fallback a pandas
        return leer_tabla_pandas(tabla)
    finally:
        conn.close()

# --- SOLUCIÓN MÁS SEGURA: Consulta específica con casting ---
def leer_tabla_segura(tabla: str) -> pl.DataFrame:
    """Consulta con casting explícito de tipos problemáticos"""
    conn = snowflake.connector.connect(
        user=user,
        password=password,
        account=account,
        warehouse=warehouse,
        database=databasechi,
        schema=schemachi,
        role=role
    )
    
    try:
        # Primero obtener información de columnas
        cur = conn.cursor()
        cur.execute(f"SHOW COLUMNS IN {tabla}")
        column_info = cur.fetchall()
        
        # Construir consulta con CAST para columnas problemáticas
        select_columns = []
        for col in column_info:
            col_name = col[2]  # nombre de la columna
            col_type = col[3]  # tipo de dato
            
            # Si es numérico pero tiene strings, forzar conversión
            if col_type in ('NUMBER', 'INT', 'FLOAT', 'DECIMAL'):
                select_columns.append(f"TRY_CAST({col_name} AS DOUBLE) AS {col_name}")
            else:
                select_columns.append(col_name)
        
        query = f"SELECT {', '.join(select_columns)} FROM {tabla}"
        
        # Ejecutar con pandas
        df_pandas = pd.read_sql_query(query, conn)
        df_polars = pl.from_pandas(df_pandas)
        
        print(f"✅ Tabla {tabla} cargada con casting: {df_polars.shape}")
        return df_polars
        
    except Exception as e:
        print(f"❌ Error en carga segura {tabla}: {e}")
        # Fallback a método simple
        return leer_tabla_pandas(tabla)
    finally:
        conn.close()

# --- EJECUCIÓN PRINCIPAL ---
tablas = ['"facturacion_chile"', '"facturacion_ecuador"','"facturacion_peru"','"facturacion_colombia"']

print("🔍 Cargando tablas desde Snowflake...")

if modo_concurrente:
    with ThreadPoolExecutor(max_workers=2) as executor:
        resultados = list(executor.map(leer_tabla_segura, tablas))
    print("⚙️ Carga concurrente activada (3.13+).")
else:
    resultados = [leer_tabla_segura(t) for t in tablas]
    print("⚙️ Carga secuencial (Python <3.13).")

# --- PROCESAR RESULTADOS ---
print("\n" + "="*60)
print("RESULTADOS DE LA CARGA")
print("="*60)

for i, df in enumerate(resultados):
    if df.is_empty():
        print(f"❌ DataFrame {tablas[i]} está vacío")
        continue
        
    print(f"\n📊 Tabla: {tablas[i]}")
    print(f"   Forma: {df.shape}")
    print(f"   Columnas: {len(df.columns)}")
    print(f"   Muestra de esquema:")
    
    # Mostrar primeros tipos de columna
    for col, dtype in list(df.schema.items())[:5]:
        print(f"     - {col}: {dtype}")
    if len(df.columns) > 5:
        print(f"     ... y {len(df.columns) - 5} columnas más")

# --- ANÁLISIS ESPECÍFICO ---
if resultados and not resultados[0].is_empty():
    ventas = resultados[0]
    
    print(f"\n🎯 ANÁLISIS PARA: {tablas[0]}")
    print("-" * 50)
    
    # Verificar columnas disponibles
    print("Columnas disponibles:", ventas.columns)
    
    # Análisis por fecha si existe la columna
    if "Fecha Documento" in ventas.columns:
        try:
            # Limpiar y convertir fecha
            ventas_clean = ventas.filter(
                pl.col("Fecha Documento").is_not_null()
            )
            
            # Si es string, convertir a fecha
            if ventas_clean["Fecha Documento"].dtype == pl.Utf8:
                ventas_clean = ventas_clean.with_columns(
                    pl.col("Fecha Documento")
                    .str.strptime(pl.Date, "%Y-%m-%d", strict=False)
                    .alias("Fecha_Documento_clean")
                )
                fecha_col = "Fecha_Documento_clean"
            else:
                fecha_col = "Fecha Documento"
            
            # Resumen
            resumen = ventas_clean.group_by(fecha_col).agg(
                pl.len().alias("TOTAL_REGISTROS"),
                pl.col("Cantidad").sum().alias("TOTAL_CANTIDAD") if "Cantidad" in ventas_clean.columns else pl.lit(None).alias("TOTAL_CANTIDAD")
            ).sort(fecha_col)
            
            print("📈 Resumen por fecha:")
            print(resumen)
            
        except Exception as e:
            print(f"⚠️ Error en análisis: {e}")
    
    # Estadísticas básicas
    print(f"\n📋 Estadísticas básicas:")
    print(f"   Total de registros: {ventas.shape[0]:,}")
    print(f"   Total de columnas: {ventas.shape[1]}")
    
    # Información de memoria
    print(f"   Uso de memoria: {ventas.estimated_size() / 1024 / 1024:.2f} MB")

print(f"\n✅ Proceso completado. {len([r for r in resultados if not r.is_empty()])}/{len(resultados)} tablas cargadas exitosamente.")