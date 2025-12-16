"""
Módulo de extracción de datos desde SQL Server y Snowflake.
VERSION: 2.0.0 - Logging completo agregado
"""

import os
import pandas as pd
from sqlalchemy import create_engine, text
import snowflake.connector
from dotenv import load_dotenv
from config import get_sql_connection_string, SNOWFLAKE_CONFIG
import logging
from datetime import datetime
import traceback

__version__ = "2.0.0"
load_dotenv()

# Logger global
logger = None

def configurar_logging(log_file=None, verbose=True):
    """
    Configura el sistema de logging.
    
    Args:
        log_file: Ruta del archivo de log (opcional)
        verbose: Si True, muestra logs en consola
    """
    global logger
    logger = logging.getLogger('data_extractor')
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    
    # Formato de log
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', 
                                  datefmt='%Y-%m-%d %H:%M:%S')
    
    # Handler para archivo
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    # Handler para consola
    if verbose:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    return logger

def log_msg(msg, level='INFO'):
    """Registra un mensaje de log."""
    if logger:
        if level == 'ERROR':
            logger.error(msg)
        elif level == 'WARNING':
            logger.warning(msg)
        else:
            logger.info(msg)
    else:
        print(msg)


def get_snowflake_connection():
    """Crear conexión a Snowflake"""
    return snowflake.connector.connect(
        account=os.getenv('SNOWFLAKE_ACCOUNT'),
        user=os.getenv('SNOWFLAKE_USER'),
        password=os.getenv('SNOWFLAKE_PASSWORD'),
        warehouse=os.getenv('SNOWFLAKE_WAREHOUSE'),
        database=os.getenv('SNOWFLAKE_DATABASE_CHI'),
        role=os.getenv('SNOWFLAKE_ROLE')
    )


def extraer_datos_sql_server(pais, fecha_inicio, fecha_fin, df_erp_referencia=None):
    """
    Extrae datos de facturación desde SQL Server.
    
    Args:
        pais: País (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial (YYYY-MM-DD)
        fecha_fin: Fecha final (YYYY-MM-DD)
        df_erp_referencia: DataFrame de Snowflake ERP para comparación por descripción (opcional)
        
    Returns:
        DataFrame con datos de SQL Server (vacío si falla conexión)
    """
    log_msg(f"\n[SQL SERVER - {pais}] Iniciando extracción...")
    log_msg(f"  Período: {fecha_inicio} a {fecha_fin}")
    
    try:
        log_msg(f"  Conectando a SQL Server...")
        conn_str = get_sql_connection_string(pais)
        engine = create_engine(conn_str)
        log_msg(f"  ✓ Conexión establecida")
        
        # Query para obtener catálogo de productos (COD_ATLAS -> EAN)
        log_msg(f"  Obteniendo catálogo de productos desde Snowflake...")
        schema_snow = SNOWFLAKE_CONFIG[pais]['erp_schema']
        
        # Primero obtenemos el mapeo desde Snowflake
        conn_snow = get_snowflake_connection()
        cur = conn_snow.cursor()
        
        # Estrategia 1: Intentar catálogo del país
        cur.execute(f'SHOW TABLES IN "DEV_LND"."{schema_snow}"')
        tablas = [row[1] for row in cur.fetchall()]
        print(f"  📋 Tablas en {schema_snow}: {', '.join(tablas[:5])}...")
        
        catalogo_nombres = ['CATALOGO_PRODUCTO', 'CATALOGO_PRODUCTOS', 'PRODUCTO', 'PRODUCTOS']
        tabla_catalogo = None
        for nombre in catalogo_nombres:
            if nombre in tablas:
                tabla_catalogo = nombre
                break
        
        catalogo_pais = pd.DataFrame(columns=['DESCRIPCION', 'EAN'])
        if tabla_catalogo:
            print(f"  ✓ Intentando catálogo del país: {tabla_catalogo}")
            try:
                query_catalogo_pais = f"""
                SELECT 
                    DESC_LATAM_DESCRIPCION AS DESCRIPCION,
                    EAN
                FROM "DEV_LND"."{schema_snow}"."{tabla_catalogo}"
                WHERE DESC_LATAM_DESCRIPCION IS NOT NULL AND EAN IS NOT NULL
                """
                cur.execute(query_catalogo_pais)
                catalogo_pais = pd.DataFrame(cur.fetchall(), columns=['DESCRIPCION', 'EAN'])
                print(f"    ✓ Catálogo país: {len(catalogo_pais)} productos")
            except Exception as e:
                print(f"    ⚠️ Error leyendo catálogo país: {str(e)}")
        
        cur.close()
        conn_snow.close()
        
        # Query SQL Server - usar cProductoVta como código y dProductoVta como descripción
        query_sql = text("""
        SELECT 
            cProductoVta AS CODIGO_PRODUCTO,
            dProductoVta AS DESCRIPCION,
            SUM(nUnidades) AS CANTIDAD,
            YEAR(fUsuarioReg) AS ANIO,
            MONTH(fUsuarioReg) AS NUM_MES
        FROM dbo.movGC_vtDocumentoVtaDet
        WHERE cTipoDocumento = 'FT'
            AND fUsuarioReg >= :fecha_inicio
            AND fUsuarioReg <= :fecha_fin
            AND cProductoVta IS NOT NULL
        GROUP BY cProductoVta, dProductoVta, YEAR(fUsuarioReg), MONTH(fUsuarioReg)
        ORDER BY ANIO, NUM_MES, cProductoVta
        """)
        
        log_msg(f"  Ejecutando query de facturación...")
        with engine.connect() as conn:
            df = pd.read_sql(query_sql, conn, params={
                'fecha_inicio': fecha_inicio,
                'fecha_fin': fecha_fin
            })
        
        log_msg(f"  ✓ Extraídos {len(df):,} registros antes de mapeo EAN")
        if len(df) > 0:
            log_msg(f"  Productos únicos: {df['CODIGO_PRODUCTO'].nunique():,}")
            log_msg(f"  Total cantidad: {df['CANTIDAD'].sum():,.0f}")
        
        # Join con catálogo para obtener EAN
        # Estrategia de mapeo con prioridades:
        # 1. Por DESCRIPCION usando catálogo del país (si existe)
        # 2. Por DESCRIPCION vs Snowflake ERP del mismo período
        # 3. Generar pseudo-EAN basado en DESCRIPCION para permitir comparación
        
        df['EAN'] = None  # Inicializar columna EAN
        total_registros = len(df)  # Definir total_registros al inicio
        
        # Paso 1: Intentar mapeo por DESCRIPCION con catálogo país
        if len(catalogo_pais) > 0:
            log_msg(f"  Mapeando por DESCRIPCION (catálogo país: {len(catalogo_pais):,} productos)")
            df = df.merge(catalogo_pais, on='DESCRIPCION', how='left', suffixes=('', '_pais'))
            if 'EAN_pais' in df.columns:
                df['EAN'] = df['EAN_pais']
                df.drop('EAN_pais', axis=1, inplace=True)
            mapeados_pais = len(df[df['EAN'].notna()])
            log_msg(f"    ✓ Mapeados con catálogo país: {mapeados_pais:,} ({mapeados_pais/total_registros*100:.1f}%)")
        
        # Paso 2: Si aún hay sin mapear y tenemos datos ERP, comparar por DESCRIPCION con ERP del mismo período
        sin_mapear = df[df['EAN'].isna()].copy()
        if len(sin_mapear) > 0 and df_erp_referencia is not None and len(df_erp_referencia) > 0:
            log_msg(f"  Mapeando por DESCRIPCION vs Snowflake ERP ({len(df_erp_referencia):,} productos)")
            # Crear diccionario DESCRIPCION -> EAN del ERP
            erp_desc_map = df_erp_referencia.groupby('DESCRIPCION')['EAN'].first().to_dict()
            
            # Mapear usando descripción exacta
            antes_mapeo = len(df[df['EAN'].notna()])
            df.loc[df['EAN'].isna(), 'EAN'] = df.loc[df['EAN'].isna(), 'DESCRIPCION'].map(erp_desc_map)
            
            mapeados_erp = len(df[df['EAN'].notna()]) - antes_mapeo
            if mapeados_erp > 0:
                log_msg(f"    ✓ Mapeados por DESCRIPCION (ERP): {mapeados_erp:,} ({mapeados_erp/len(sin_mapear)*100:.1f}%)")
        
        # Paso 3: Si todavía hay sin mapear, usar descripción como identificador único
        sin_mapear = df[df['EAN'].isna()].copy()
        if len(sin_mapear) > 0:
            log_msg(f"  ⚠️ {len(sin_mapear):,} productos sin EAN - generando pseudo-EANs", 'WARNING')
            # Generar un "pseudo-EAN" basado en hash de descripción para poder comparar
            # Usamos un rango alto para evitar colisiones con EANs reales
            df.loc[df['EAN'].isna(), 'EAN'] = df.loc[df['EAN'].isna(), 'DESCRIPCION'].apply(
                lambda x: 9000000000000 + (hash(str(x)) % 1000000000000) if pd.notna(x) else None
            )
            # Convertir EAN a numérico para la comparación
            df['EAN'] = pd.to_numeric(df['EAN'], errors='coerce')
            df['ES_PSEUDO_EAN'] = df['EAN'] >= 9000000000000
            print(f"    → Generados {len(sin_mapear)} pseudo-EANs basados en DESCRIPCION")
        else:
            df['ES_PSEUDO_EAN'] = False
        
        # Filtrar solo registros con EAN (incluyendo pseudo-EANs)
        if 'EAN' in df.columns:
            registros_sin_ean = len(df[df['EAN'].isna()])
            total_registros = len(df)
            registros_con_ean = total_registros - registros_sin_ean
            registros_pseudo = len(df[df.get('ES_PSEUDO_EAN', False) == True])
            
            print(f"  📊 Resumen mapeo:")
            print(f"    Total registros SQL: {total_registros}")
            print(f"    Con EAN real: {registros_con_ean - registros_pseudo} ({(registros_con_ean - registros_pseudo)/total_registros*100:.1f}%)")
            if registros_pseudo > 0:
                print(f"    Con pseudo-EAN (por descripción): {registros_pseudo} ({registros_pseudo/total_registros*100:.1f}%)")
            print(f"    Sin EAN: {registros_sin_ean} ({registros_sin_ean/total_registros*100:.1f}%)")
            
            if registros_sin_ean > 0:
                # Mostrar algunas descripciones sin match
                sin_match = df[df['EAN'].isna()][['CODIGO_PRODUCTO', 'DESCRIPCION']].head(5)
                print(f"  🔍 Productos sin match (primeros 5):")
                for _, row in sin_match.iterrows():
                    codigo = row['CODIGO_PRODUCTO'].strip() if pd.notna(row['CODIGO_PRODUCTO']) else 'N/A'
                    desc = row['DESCRIPCION'][:60] if pd.notna(row['DESCRIPCION']) else 'N/A'
                    print(f"      [{codigo}] {desc}")
            
            df = df[df['EAN'].notna()].copy()
        else:
            print(f"  ⚠️ No se pudo crear columna EAN")
            return pd.DataFrame(columns=['PAIS', 'EAN', 'DESCRIPCION', 'NUM_MES', 'ANIO', 'CANTIDAD', 'ORIGEN'])
        
        # Convertir EAN a int si hay registros
        if len(df) > 0:
            df['EAN'] = df['EAN'].astype('Int64')
        
        # Agregar columna de país
        df['PAIS'] = pais
        df['ORIGEN'] = 'SQL_SERVER'
        
        final_df = df[['PAIS', 'EAN', 'DESCRIPCION', 'NUM_MES', 'ANIO', 'CANTIDAD', 'ORIGEN']]
        log_msg(f"  ✓ Finalizado SQL Server: {len(final_df):,} registros")
        log_msg(f"  Total cantidad: {final_df['CANTIDAD'].sum():,.0f}")
        log_msg(f"  Productos únicos (EAN): {final_df['EAN'].nunique():,}")
        
        return final_df
    
    except Exception as e:
        log_msg(f"  ❌ Error procesando SQL Server ({pais}):", 'ERROR')
        log_msg(f"     {str(e)}", 'ERROR')
        log_msg(traceback.format_exc(), 'ERROR')
        # Retornar DataFrame vacío con estructura correcta
        return pd.DataFrame(columns=['PAIS', 'EAN', 'DESCRIPCION', 'NUM_MES', 'ANIO', 'CANTIDAD', 'ORIGEN'])


def extraer_datos_snowflake_erp(pais, fecha_inicio, fecha_fin):
    """
    Extrae datos de facturación desde Snowflake (tablas ERP).
    
    Args:
        pais: País (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial (YYYY-MM-DD)
        fecha_fin: Fecha final (YYYY-MM-DD)
        
    Returns:
        DataFrame con datos de Snowflake ERP
    """
    log_msg(f"\n[SNOWFLAKE ERP - {pais}] Iniciando extracción...")
    log_msg(f"  Período: {fecha_inicio} a {fecha_fin}")
    
    config = SNOWFLAKE_CONFIG[pais]
    log_msg(f"  Conectando a Snowflake...")
    conn = get_snowflake_connection()
    log_msg(f"  ✓ Conexión establecida")
    
    query = f"""
    SELECT 
        CAST(EAN AS INTEGER) AS EAN,
        DESC_NOMBRE_PRODUCTO AS DESCRIPCION,
        MONTH(TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) AS NUM_MES,
        YEAR(TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) AS ANIO,
        SUM(ID_CANTIDAD) AS CANTIDAD
    FROM "DEV_LND"."{config['erp_schema']}"."{config['erp_table']}"
    WHERE TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD') >= TO_DATE('{fecha_inicio}', 'YYYY-MM-DD')
        AND TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD') < TO_DATE('{fecha_fin}', 'YYYY-MM-DD')
        AND EAN IS NOT NULL
        AND TRY_CAST(EAN AS INTEGER) IS NOT NULL
    GROUP BY EAN, DESC_NOMBRE_PRODUCTO, NUM_MES, ANIO
    ORDER BY ANIO, NUM_MES, EAN
    """
    
    log_msg(f"  Ejecutando query ERP...")
    cur = conn.cursor()
    cur.execute(query)
    
    columns = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    df = pd.DataFrame(rows, columns=columns)
    df['PAIS'] = pais
    df['ORIGEN'] = 'SNOWFLAKE_ERP'
    
    final_df = df[['PAIS', 'EAN', 'DESCRIPCION', 'NUM_MES', 'ANIO', 'CANTIDAD', 'ORIGEN']]
    log_msg(f"  ✓ Finalizado Snowflake ERP: {len(final_df):,} registros")
    log_msg(f"  Total cantidad: {final_df['CANTIDAD'].sum():,.0f}")
    log_msg(f"  Productos únicos (EAN): {final_df['EAN'].nunique():,}")
    
    return final_df


def extraer_datos_snowflake_sellin(pais, fecha_inicio, fecha_fin):
    """
    Extrae datos de facturación desde Snowflake (tablas Base Sellin Forecast).
    
    Args:
        pais: País (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial (YYYY-MM-DD) - se usa para filtrar por año/mes
        fecha_fin: Fecha final (YYYY-MM-DD)
        
    Returns:
        DataFrame con datos de Snowflake Sellin
    """
    log_msg(f"\n[SNOWFLAKE SELLIN - {pais}] Iniciando extracción...")
    log_msg(f"  Período: {fecha_inicio} a {fecha_fin}")
    
    config = SNOWFLAKE_CONFIG[pais]
    log_msg(f"  Conectando a Snowflake...")
    conn = get_snowflake_connection()
    log_msg(f"  ✓ Conexión establecida")
    
    # Extraer año/mes de las fechas
    anio_inicio = int(fecha_inicio[:4])
    mes_inicio = int(fecha_inicio[5:7])
    anio_fin = int(fecha_fin[:4])
    mes_fin = int(fecha_fin[5:7])
    log_msg(f"  Filtro: Año {anio_inicio} Mes {mes_inicio} hasta Año {anio_fin} Mes {mes_fin}")
    
    query = f"""
    SELECT 
        EAN,
        DESCRIPCION,
        NUM_MES,
        ANIO,
        SUM(CANTIDAD) AS CANTIDAD
    FROM "DEV_LND"."{config['forecast_schema']}"."{config['forecast_table']}"
    WHERE (ANIO > {anio_inicio} OR (ANIO = {anio_inicio} AND NUM_MES >= {mes_inicio}))
        AND (ANIO < {anio_fin} OR (ANIO = {anio_fin} AND NUM_MES <= {mes_fin}))
    GROUP BY EAN, DESCRIPCION, NUM_MES, ANIO
    ORDER BY ANIO, NUM_MES, EAN
    """
    
    log_msg(f"  Ejecutando query Sellin...")
    cur = conn.cursor()
    cur.execute(query)
    
    columns = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    df = pd.DataFrame(rows, columns=columns)
    df['PAIS'] = pais
    df['ORIGEN'] = 'SNOWFLAKE_SELLIN'
    
    final_df = df[['PAIS', 'EAN', 'DESCRIPCION', 'NUM_MES', 'ANIO', 'CANTIDAD', 'ORIGEN']]
    log_msg(f"  ✓ Finalizado Snowflake Sellin: {len(final_df):,} registros")
    log_msg(f"  Total cantidad: {final_df['CANTIDAD'].sum():,.0f}")
    log_msg(f"  Productos únicos (EAN): {final_df['EAN'].nunique():,}")
    
    return final_df


def comparar_fuentes(pais, fecha_inicio, fecha_fin):
    """
    Compara las tres fuentes de datos para un país.
    
    Args:
        pais: País (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial (YYYY-MM-DD)
        fecha_fin: Fecha final (YYYY-MM-DD)
        
    Returns:
        DataFrame con comparación de las tres fuentes
    """
    log_msg(f"\n{'='*80}")
    log_msg(f"COMPARACIÓN FACTURACIÓN - {pais}")
    log_msg(f"{'='*80}")
    log_msg(f"Fecha inicio: {fecha_inicio}")
    log_msg(f"Fecha fin: {fecha_fin}")
    log_msg(f"")
    
    # Primero extraer ERP para usarlo como referencia
    df_erp = extraer_datos_snowflake_erp(pais, fecha_inicio, fecha_fin)
    
    # Generar pseudo-EANs para productos ERP sin EAN
    if len(df_erp) > 0 and 'EAN' in df_erp.columns:
        sin_ean_erp = df_erp[df_erp['EAN'].isna() | (df_erp['EAN'] == 0)]
        if len(sin_ean_erp) > 0:
            log_msg(f"\n[NORMALIZACION] ERP tiene {len(sin_ean_erp):,} productos sin EAN", 'WARNING')
            log_msg(f"  Generando pseudo-EANs basados en hash de descripción...")
            df_erp.loc[df_erp['EAN'].isna() | (df_erp['EAN'] == 0), 'EAN'] = df_erp.loc[
                df_erp['EAN'].isna() | (df_erp['EAN'] == 0), 'DESCRIPCION'
            ].apply(lambda x: 9000000000000 + (hash(str(x)) % 1000000000000) if pd.notna(x) else None)
            log_msg(f"  ✓ Pseudo-EANs generados")
    
    # Extraer SQL Server pasando ERP como referencia
    df_sql = extraer_datos_sql_server(pais, fecha_inicio, fecha_fin, df_erp_referencia=df_erp)
    
    df_sellin = extraer_datos_snowflake_sellin(pais, fecha_inicio, fecha_fin)
    
    # Generar pseudo-EANs para Sellin también si es necesario
    if len(df_sellin) > 0 and 'EAN' in df_sellin.columns:
        sin_ean_sellin = df_sellin[df_sellin['EAN'].isna() | (df_sellin['EAN'] == 0)]
        if len(sin_ean_sellin) > 0:
            log_msg(f"\n[NORMALIZACION] Sellin tiene {len(sin_ean_sellin):,} productos sin EAN", 'WARNING')
            log_msg(f"  Generando pseudo-EANs basados en hash de descripción...")
            df_sellin.loc[df_sellin['EAN'].isna() | (df_sellin['EAN'] == 0), 'EAN'] = df_sellin.loc[
                df_sellin['EAN'].isna() | (df_sellin['EAN'] == 0), 'DESCRIPCION'
            ].apply(lambda x: 9000000000000 + (hash(str(x)) % 1000000000000) if pd.notna(x) else None)
    
    # Consolidar con pivote - manejar casos vacíos
    if len(df_sql) > 0:
        df_sql_pivot = df_sql.groupby(['PAIS', 'EAN', 'NUM_MES', 'ANIO'])['CANTIDAD'].sum().reset_index()
        df_sql_pivot = df_sql_pivot.rename(columns={'CANTIDAD': 'CANTIDAD_SQL'})
    else:
        df_sql_pivot = pd.DataFrame(columns=['PAIS', 'EAN', 'NUM_MES', 'ANIO', 'CANTIDAD_SQL'])
    
    if len(df_erp) > 0:
        df_erp_pivot = df_erp.groupby(['PAIS', 'EAN', 'NUM_MES', 'ANIO'])['CANTIDAD'].sum().reset_index()
        df_erp_pivot = df_erp_pivot.rename(columns={'CANTIDAD': 'CANTIDAD_ERP'})
    else:
        df_erp_pivot = pd.DataFrame(columns=['PAIS', 'EAN', 'NUM_MES', 'ANIO', 'CANTIDAD_ERP'])
    
    if len(df_sellin) > 0:
        df_sellin_pivot = df_sellin.groupby(['PAIS', 'EAN', 'NUM_MES', 'ANIO'])['CANTIDAD'].sum().reset_index()
        df_sellin_pivot = df_sellin_pivot.rename(columns={'CANTIDAD': 'CANTIDAD_SELLIN'})
    else:
        df_sellin_pivot = pd.DataFrame(columns=['PAIS', 'EAN', 'NUM_MES', 'ANIO', 'CANTIDAD_SELLIN'])
    
    # Merge de las tres fuentes
    df_comparacion = df_sql_pivot.merge(
        df_erp_pivot, on=['PAIS', 'EAN', 'NUM_MES', 'ANIO'], how='outer'
    ).merge(
        df_sellin_pivot, on=['PAIS', 'EAN', 'NUM_MES', 'ANIO'], how='outer'
    )
    
    # Asegurar que todas las columnas existen y rellenar nulos con 0
    for col in ['CANTIDAD_SQL', 'CANTIDAD_ERP', 'CANTIDAD_SELLIN']:
        if col not in df_comparacion.columns:
            df_comparacion[col] = 0
        else:
            df_comparacion[col] = df_comparacion[col].fillna(0)
    
    # Obtener descripción (prioridad: SQL > ERP > Sellin)
    desc_map = {}
    
    # Prioridad 1: SQL Server
    if len(df_sql) > 0 and 'DESCRIPCION' in df_sql.columns:
        for _, row in df_sql[['EAN', 'DESCRIPCION']].drop_duplicates('EAN').iterrows():
            if pd.notna(row['DESCRIPCION']):
                desc_map[row['EAN']] = row['DESCRIPCION']
    
    # Prioridad 2: ERP (solo si no existe en SQL)
    if len(df_erp) > 0 and 'DESCRIPCION' in df_erp.columns:
        for _, row in df_erp[['EAN', 'DESCRIPCION']].drop_duplicates('EAN').iterrows():
            if row['EAN'] not in desc_map and pd.notna(row['DESCRIPCION']):
                desc_map[row['EAN']] = row['DESCRIPCION']
    
    # Prioridad 3: Sellin (solo si no existe en SQL ni ERP)
    if len(df_sellin) > 0 and 'DESCRIPCION' in df_sellin.columns:
        for _, row in df_sellin[['EAN', 'DESCRIPCION']].drop_duplicates('EAN').iterrows():
            if row['EAN'] not in desc_map and pd.notna(row['DESCRIPCION']):
                desc_map[row['EAN']] = row['DESCRIPCION']
    
    # Aplicar descripción al DataFrame
    if len(df_comparacion) > 0:
        df_comparacion['DESCRIPCION'] = df_comparacion['EAN'].map(desc_map)
    else:
        df_comparacion['DESCRIPCION'] = ''
    
    # Calcular diferencias
    df_comparacion['DIF_SQL_ERP'] = df_comparacion['CANTIDAD_SQL'] - df_comparacion['CANTIDAD_ERP']
    df_comparacion['DIF_SQL_SELLIN'] = df_comparacion['CANTIDAD_SQL'] - df_comparacion['CANTIDAD_SELLIN']
    df_comparacion['DIF_ERP_SELLIN'] = df_comparacion['CANTIDAD_ERP'] - df_comparacion['CANTIDAD_SELLIN']
    
    # Ordenar
    df_comparacion = df_comparacion.sort_values(['ANIO', 'NUM_MES', 'EAN'])
    
    # Resumen consolidado
    log_msg(f"\n{'='*80}")
    log_msg(f"RESUMEN COMPARACIÓN - {pais}")
    log_msg(f"{'='*80}")
    log_msg(f"Registros totales en comparación: {len(df_comparacion):,}")
    log_msg(f"Productos únicos (EAN): {df_comparacion['EAN'].nunique():,}")
    log_msg(f"")
    log_msg(f"TOTALES POR FUENTE:")
    log_msg(f"  SQL Server:      {df_comparacion['CANTIDAD_SQL'].sum():>15,.0f}")
    log_msg(f"  Snowflake ERP:   {df_comparacion['CANTIDAD_ERP'].sum():>15,.0f}")
    log_msg(f"  Snowflake Sellin:{df_comparacion['CANTIDAD_SELLIN'].sum():>15,.0f}")
    log_msg(f"")
    log_msg(f"DIFERENCIAS:")
    log_msg(f"  SQL vs ERP:      {df_comparacion['DIF_SQL_ERP'].sum():>15,.0f}")
    log_msg(f"  SQL vs Sellin:   {df_comparacion['DIF_SQL_SELLIN'].sum():>15,.0f}")
    log_msg(f"  ERP vs Sellin:   {df_comparacion['DIF_ERP_SELLIN'].sum():>15,.0f}")
    
    # Estadísticas de coincidencias
    coincidencias_sql_erp = len(df_comparacion[df_comparacion['DIF_SQL_ERP'] == 0])
    coincidencias_sql_sellin = len(df_comparacion[df_comparacion['DIF_SQL_SELLIN'] == 0])
    coincidencias_erp_sellin = len(df_comparacion[df_comparacion['DIF_ERP_SELLIN'] == 0])
    
    log_msg(f"")
    log_msg(f"COINCIDENCIAS (registros con diferencia = 0):")
    log_msg(f"  SQL vs ERP:      {coincidencias_sql_erp:>6,} ({coincidencias_sql_erp/len(df_comparacion)*100:>5.1f}%)")
    log_msg(f"  SQL vs Sellin:   {coincidencias_sql_sellin:>6,} ({coincidencias_sql_sellin/len(df_comparacion)*100:>5.1f}%)")
    log_msg(f"  ERP vs Sellin:   {coincidencias_erp_sellin:>6,} ({coincidencias_erp_sellin/len(df_comparacion)*100:>5.1f}%)")
    log_msg(f"{'='*80}")
    log_msg(f"")
    
    return df_comparacion


def extraer_datos_geograficos_snowflake(pais, fecha_inicio, fecha_fin):
    """
    Extrae datos de facturación enriquecidos con información geográfica de clientes desde Snowflake.
    
    Args:
        pais: País (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial (YYYY-MM-DD)
        fecha_fin: Fecha final (YYYY-MM-DD)
        
    Returns:
        DataFrame con datos enriquecidos: EAN, DESCRIPCION, CANTIDAD, CLIENTE, CIUDAD, ESTADO, PAIS, DIRECCION
    """
    log_msg(f"\n[EXTRACCIÓN GEOGRÁFICA - {pais}] Iniciando...")
    log_msg(f"  Período: {fecha_inicio} a {fecha_fin}")
    
    config = SNOWFLAKE_CONFIG[pais]
    log_msg(f"  Conectando a Snowflake...")
    
    try:
        conn = get_snowflake_connection()
        log_msg(f"  ✓ Conexión establecida")
        
        # Determinar el schema del catálogo de clientes según el país
        # Mapeo: CHILE->CHI, COLOMBIA->COL, ECUADOR->ECU, PERU->PER
        schema_map = {
            'CHILE': '_ERP_CHI',
            'COLOMBIA': '_ERP_COL',
            'ECUADOR': '_ERP_ECU',
            'PERU': '_ERP_PER'
        }
        
        schema_clientes = schema_map.get(pais, config['erp_schema'])
        log_msg(f"  Schema para CATALOGO_CLIENTES: {schema_clientes}")
        
        # Verificar estructura de tablas disponibles
        cur = conn.cursor()
        log_msg(f"  Verificando tabla CATALOGO_CLIENTES en esquema {schema_clientes}...")
        
        check_query = f"""
        SHOW TABLES LIKE 'CATALOGO_CLIENTES' IN SCHEMA "DEV_LND"."{schema_clientes}"
        """
        cur.execute(check_query)
        tablas = cur.fetchall()
        
        if len(tablas) == 0:
            log_msg(f"  ⚠️ Tabla CATALOGO_CLIENTES no encontrada en {schema_clientes}", 'WARNING')
            log_msg(f"  Listando todas las tablas en {schema_clientes}...", 'INFO')
            
            cur.execute(f'SHOW TABLES IN SCHEMA "DEV_LND"."{schema_clientes}"')
            todas_tablas = cur.fetchall()
            tabla_nombres = [tabla[1] for tabla in todas_tablas]
            log_msg(f"  📋 Tablas encontradas: {', '.join(tabla_nombres[:10])}{'...' if len(tabla_nombres) > 10 else ''}", 'INFO')
            log_msg(f"  Tablas con 'CATALOGO': {[t for t in tabla_nombres if 'CATALOGO' in t]}", 'INFO')
            cur.close()
            conn.close()
            return pd.DataFrame()
        
        log_msg(f"  ✓ Tabla CATALOGO_CLIENTES encontrada en {schema_clientes}")
        cur.close()
        
        # Query con JOIN entre FACTURACION y CATALOGO_CLIENTES
        # FACTURACION está en config['erp_schema'], CATALOGO_CLIENTES en schema_clientes
        query = f"""
        SELECT 
            CAST(f.EAN AS INTEGER) AS EAN,
            f.DESC_NOMBRE_PRODUCTO AS DESCRIPCION,
            f.NUM_NUMERO_CLIENTE,
            c.COD_CLIENTE,
            c.DESC_RAZON AS CLIENTE,
            c.DIRECION AS DIRECCION,
            c.CIUDAD,
            c.ESTADO,
            c.PAIS AS PAIS_CLIENTE,
            MONTH(TO_DATE(f.FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) AS NUM_MES,
            YEAR(TO_DATE(f.FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) AS ANIO,
            SUM(f.ID_CANTIDAD) AS CANTIDAD
        FROM "DEV_LND"."{config['erp_schema']}"."{config['erp_table']}" f
        LEFT JOIN "DEV_LND"."{schema_clientes}"."CATALOGO_CLIENTES" c
            ON f.NUM_NUMERO_CLIENTE = c.COD_CLIENTE
        WHERE TO_DATE(f.FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD') >= TO_DATE('{fecha_inicio}', 'YYYY-MM-DD')
            AND TO_DATE(f.FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD') < TO_DATE('{fecha_fin}', 'YYYY-MM-DD')
            AND f.EAN IS NOT NULL
            AND TRY_CAST(f.EAN AS INTEGER) IS NOT NULL
        GROUP BY f.EAN, f.DESC_NOMBRE_PRODUCTO, f.NUM_NUMERO_CLIENTE, c.COD_CLIENTE, 
                 c.DESC_RAZON, c.DIRECION, c.CIUDAD, c.ESTADO, c.PAIS, NUM_MES, ANIO
        ORDER BY ANIO, NUM_MES, f.EAN
        """
        
        log_msg(f"  Ejecutando query JOIN:")
        log_msg(f"    - FACTURACION: DEV_LND.{config['erp_schema']}.{config['erp_table']}")
        log_msg(f"    - CLIENTES: DEV_LND.{schema_clientes}.CATALOGO_CLIENTES")
        cur = conn.cursor()
        cur.execute(query)
        
        columns = [desc[0] for desc in cur.description]
        rows = cur.fetchall()
        cur.close()
        conn.close()
        
        df = pd.DataFrame(rows, columns=columns)
        df['PAIS_ORIGEN'] = pais
        
        log_msg(f"  ✓ Extracción completada: {len(df):,} registros")
        log_msg(f"  Total cantidad: {df['CANTIDAD'].sum():,.0f}")
        log_msg(f"  Productos únicos (EAN): {df['EAN'].nunique():,}")
        log_msg(f"  Clientes únicos: {df['COD_CLIENTE'].nunique():,}")
        log_msg(f"  Ciudades únicas: {df['CIUDAD'].nunique():,}")
        log_msg(f"  Estados únicos: {df['ESTADO'].nunique():,}")
        
        # Mostrar top 5 ciudades
        if not df.empty and 'CIUDAD' in df.columns:
            top_ciudades = df.groupby('CIUDAD')['CANTIDAD'].sum().nlargest(5)
            log_msg(f"  Top 5 ciudades por cantidad:")
            for ciudad, cantidad in top_ciudades.items():
                log_msg(f"    - {ciudad}: {cantidad:,.0f}")
        
        return df
        
    except Exception as e:
        log_msg(f"  ❌ Error en extracción geográfica: {str(e)}", 'ERROR')
        log_msg(traceback.format_exc(), 'ERROR')
        try:
            conn.close()
        except:
            pass
        return pd.DataFrame()


def consolidar_datos_geograficos(paises, fecha_inicio, fecha_fin):
    """
    Consolida datos geográficos de múltiples países.
    
    Args:
        paises: Lista de países (ej: ['CHILE', 'PERU', 'COLOMBIA', 'ECUADOR'])
        fecha_inicio: Fecha inicial (YYYY-MM-DD)
        fecha_fin: Fecha final (YYYY-MM-DD)
        
    Returns:
        DataFrame consolidado con datos de todos los países
    """
    log_msg(f"\n{'='*80}")
    log_msg(f"CONSOLIDACIÓN GEOGRÁFICA - {len(paises)} PAÍSES")
    log_msg(f"{'='*80}")
    
    datos_todos_paises = []
    
    for pais in paises:
        df_pais = extraer_datos_geograficos_snowflake(pais, fecha_inicio, fecha_fin)
        if not df_pais.empty:
            datos_todos_paises.append(df_pais)
    
    if not datos_todos_paises:
        log_msg(f"\n⚠️ No se obtuvieron datos geográficos de ningún país", 'WARNING')
        return pd.DataFrame()
    
    df_consolidado = pd.concat(datos_todos_paises, ignore_index=True)
    
    log_msg(f"\n{'='*80}")
    log_msg(f"RESUMEN CONSOLIDADO GEOGRÁFICO")
    log_msg(f"{'='*80}")
    log_msg(f"Total registros: {len(df_consolidado):,}")
    log_msg(f"Total cantidad: {df_consolidado['CANTIDAD'].sum():,.0f}")
    log_msg(f"Países: {df_consolidado['PAIS_ORIGEN'].nunique():,}")
    log_msg(f"Productos únicos: {df_consolidado['EAN'].nunique():,}")
    log_msg(f"Clientes únicos: {df_consolidado['COD_CLIENTE'].nunique():,}")
    log_msg(f"Ciudades únicas: {df_consolidado['CIUDAD'].nunique():,}")
    log_msg(f"Estados únicos: {df_consolidado['ESTADO'].nunique():,}")
    log_msg(f"{'='*80}")
    
    return df_consolidado
