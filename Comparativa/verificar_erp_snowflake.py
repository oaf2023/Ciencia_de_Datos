"""
Script de verificación de datos ERP en SQL Server y Snowflake.
Compara la estructura y cantidad de registros entre ambas fuentes.
VERSION: 2.1.0 - Corregida query Sellin para usar ANIO/NUM_MES
"""

import pandas as pd
from sqlalchemy import create_engine, text
import snowflake.connector
import os
import sys
import logging
from datetime import datetime
from dotenv import load_dotenv
from config import SQL_SERVERS, SNOWFLAKE_CONFIG, get_sql_connection_string

__version__ = "2.1.0"
load_dotenv()


# Configurar logging
def configurar_logging(log_file=None, verbose=True):
    """
    Configura el sistema de logging para escribir a archivo y consola.
    
    Args:
        log_file: Ruta del archivo de log (si es None, se genera automáticamente)
        verbose: Si True, también muestra en consola
    """
    if log_file is None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = f'verificacion_erp_{timestamp}.log'
    
    # Crear logger
    logger = logging.getLogger('verificacion_erp')
    logger.setLevel(logging.INFO)
    logger.handlers.clear()  # Limpiar handlers existentes
    
    # Formato de log
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Handler para archivo
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Handler para consola (solo si verbose)
    if verbose:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    return logger, log_file


def log_print(logger, mensaje, nivel='info'):
    """
    Imprime mensaje en log y opcionalmente en consola.
    
    Args:
        logger: Logger configurado
        mensaje: Mensaje a imprimir
        nivel: Nivel de log (info, warning, error)
    """
    if nivel == 'info':
        logger.info(mensaje)
    elif nivel == 'warning':
        logger.warning(mensaje)
    elif nivel == 'error':
        logger.error(mensaje)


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


# Query del notebook erps_venta.ipynb
QUERY_ERP_COMPLETO = """WITH 
CTE_TEMPORAL1 AS (
    SELECT 
        CDOCUMENTO, 
        CTIPODOCUMENTO, 
        CCUENTAHOMOLOGADA, 
        CCATEGORIA, 
        CTIPODISTRIBUCION,
        CASE 
            WHEN CCATEGORIA IN ('CVTAG', 'CVTA') THEN 1
            ELSE 0
        END AS EGRAVADOVENTAS
    FROM MOVGC_DOCUMENTOXDISTRIBUCION (NOLOCK)
    WHERE CTIPODISTRIBUCION = 8 AND CCATEGORIA IN ('CVTAG', 'CVTANG', 'CVTA')
),
CTE_TEMPORAL2 AS (
    SELECT 
        CDOCUMENTO, 
        CTIPODOCUMENTO, 
        CCUENTAHOMOLOGADA, 
        CCATEGORIA, 
        CTIPODISTRIBUCION,
        CASE 
            WHEN CCATEGORIA IN ('VTASG', 'DVLSG', 'VTAS') THEN 1
            ELSE 0
        END AS EGRAVADOVENTAS
    FROM MOVGC_DOCUMENTOXDISTRIBUCION (NOLOCK)
    WHERE CTIPODISTRIBUCION IN (9, 18, 19) AND CCATEGORIA IN ('VTASG', 'VTASNG', 'DVLSG', 'DVLSNG', 'VTAS')
),
CTE_TEMPORAL3 AS (
    SELECT 
        CDOCUMENTO, 
        CTIPODOCUMENTO, 
        CCUENTAHOMOLOGADA, 
        CCATEGORIA, 
        CTIPODISTRIBUCION,
        CASE 
            WHEN CCATEGORIA IN ('DSCG', 'DSC') THEN 1
            ELSE 0
        END AS EGRAVADOVENTAS
    FROM MOVGC_DOCUMENTOXDISTRIBUCION (NOLOCK)
    WHERE CTIPODISTRIBUCION = 10 AND CCATEGORIA IN ('DSCG', 'DSCNG', 'DSC')
),
CTE_TEMPORAL4 AS (
    SELECT 
        CDOCUMENTO, 
        CTIPODOCUMENTO, 
        CCUENTAHOMOLOGADA, 
        CCATEGORIA, 
        CTIPODISTRIBUCION,
        0 EGRAVADOVENTAS
    FROM MOVGC_DOCUMENTOXDISTRIBUCION (NOLOCK)
    WHERE CTIPODISTRIBUCION = 8 AND CCATEGORIA = 'CVTA'
),
CTE_TEMPORAL5 AS (
    SELECT 
        CDOCUMENTO, 
        CTIPODOCUMENTO, 
        CCUENTAHOMOLOGADA, 
        CCATEGORIA, 
        CTIPODISTRIBUCION,
        0 EGRAVADOVENTAS
    FROM MOVGC_DOCUMENTOXDISTRIBUCION (NOLOCK)
    WHERE CTIPODISTRIBUCION IN (9, 18, 19) AND CCATEGORIA = 'VTAS'
),
CTE_TEMPORAL6 AS (
    SELECT 
        CDOCUMENTO, 
        CTIPODOCUMENTO, 
        CCUENTAHOMOLOGADA, 
        CCATEGORIA, 
        CTIPODISTRIBUCION,
        0 EGRAVADOVENTAS
    FROM MOVGC_DOCUMENTOXDISTRIBUCION (NOLOCK)
    WHERE CTIPODISTRIBUCION = 10 AND CCATEGORIA = 'DSC'
), 
CTE_VTDOCUMENTOVTACAB AS (
    SELECT 
        A.*
    FROM 
        MOVGC_VTDOCUMENTOVTACAB (NOLOCK) A
    WHERE 
        A.CTIPODOCUMENTO IN ('FT', 'DV')
        AND NOT A.EDOCUMENTOVTACAB = 'NVO'
        AND A.FEMISION >= :fecha_inicio
),
CTE_VTDOCUMENTOVTADET AS (
    SELECT 
        A.*
    FROM 
        MOVGC_VTDOCUMENTOVTADET (NOLOCK) A
    INNER JOIN 
        CTE_VTDOCUMENTOVTACAB B
    ON 
        A.CDOCUMENTOVTACAB = B.CDOCUMENTOVTACAB
    AND A.CTIPODOCUMENTO = B.CTIPODOCUMENTO
)
SELECT
    CASE
        WHEN A.EREBATE = 1 THEN 'SI'
        ELSE 'NO'
    END AS REBATE, 
    B.DESTADO AS ESTADO_DOCUMENTO,
    (CASE A.EDOCUMENTOVTACAB 
        WHEN 'ANL' THEN 'SI'
        ELSE 'NO'
    END) AS ESTADO_ANULADO,
    RTRIM(C.DTIPODOCUMENTO) AS TIPO,
    RTRIM(G.DCONCEPTO) AS CONCEPTO,
    RTRIM(A.CDIRECCION) AS CODIGO,
    RTRIM(A.DDIRECCION) AS DIRECCION,
    RTRIM(A.CSERIE) AS SERIE,
    RTRIM(A.CCORRELATIVO) AS CORRELATIVO,
    RTRIM(O.DMARCA) AS MARCA,
    RTRIM(D.CPRODUCTO) AS CODIGO_PRODUCTO,
    RTRIM(D.DPRODUCTO) AS NOMBRE_PRODUCTO,
    (CASE WHEN ISNULL(N.CCATEGORIA, 'NIN') = 'NIN' THEN '' ELSE N.CCATEGORIA END) AS CATEGORIA,
    RTRIM(A.CCLIENTE) AS NUMERO_CLIENTE,
    A.DRAZONSOCIAL AS NOMBRE_CLIENTE,
    ISNULL(RTRIM(F.CLASDSCR), '') AS CLASE_CLIENTE,
    A.FEMISION AS FECHA_DOCUMENTO,   
    A.FENTREGAORDEN AS FECHA_ENTREGA,
    ISNULL(H.CCUENTAHOMOLOGADA,K.CCUENTAHOMOLOGADA) AS CUENTA_COSTO_VENTAS,
    ISNULL(I.CCUENTAHOMOLOGADA,L.CCUENTAHOMOLOGADA) AS CUENTA_VENTAS,
    ISNULL(J.CCUENTAHOMOLOGADA,M.CCUENTAHOMOLOGADA) AS CUENTA_DESCUENTO,
    (CASE A.EREBATE WHEN 0 THEN (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.NUNIDADES * -1 ELSE D.NUNIDADES END) ELSE 0 END) AS CANTIDAD,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ISUBTOTAJUORG * -1 ELSE D.ISUBTOTAJUORG END) AS PRECIO_TOTAL_ORIG,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ISUBTOTAJUFUN * -1 ELSE D.ISUBTOTAJUFUN END) AS PRECIO_TOTAL_FUNC,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTCOSTOFUN * -1 ELSE D.ITOTCOSTOFUN END) AS COSTO_TOTAL,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.IPVPAJUORG * -1 ELSE D.IPVPAJUORG END) AS PVP_UNIT_ORIG,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.IPVPAJUFUN * -1 ELSE D.IPVPAJUFUN END) AS PVP_UNIT_FUNC,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTPVPAJUORG * -1 ELSE D.ITOTPVPAJUORG END) AS PVP_UNIT_TOTAL_ORIG,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTPVPAJUFUN * -1 ELSE D.ITOTPVPAJUFUN END) AS PVP_UNIT_TOTAL_FUNC,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ICANALAJUORG * -1 ELSE D.ICANALAJUORG END) AS CANAL_UNIT_ORIG,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ICANALAJUFUN * -1 ELSE D.ICANALAJUFUN END) AS CANAL_UNIT_FUNC,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTCANALAJUORG * -1 ELSE D.ITOTCANALAJUORG END) AS CANAL_TOTAL_ORIG,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTCANALAJUFUN * -1 ELSE D.ITOTCANALAJUFUN END) AS CANAL_TOTAL_FUNC,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.IDESCAJUORG * -1 ELSE D.IDESCAJUORG END) AS OTROS_UNIT_ORIG,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.IDESCAJUFUN * -1 ELSE D.IDESCAJUFUN END) AS OTROS_UNIT_FUNC,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTDESCAJUORG * -1 ELSE D.ITOTDESCAJUORG END) AS OTROS_TOTAL_ORIG,
    (CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTDESCAJUFUN * -1 ELSE D.ITOTDESCAJUFUN END) AS OTROS_TOTAL_FUNC,
    D.ICOSTOPRMFUN AS COSTO_UNITARIO_FUNC,
    ISNULL(A.CDOCUMENTOVTAANULACION,'') AS DOC_ANULADO,
    CASE WHEN RTRIM(LTRIM(A.CTIPODOCUMENTOORG)) = 'OV' THEN LTRIM(RTRIM(ISNULL(A.CDOCUMENTOVTACABORG,''))) ELSE '' END AS DOC_ORIGEN,
    RTRIM(LTRIM(A.[CORDENCOMPRACLIENTE])) AS NUMERO_ORDEN
FROM CTE_VTDOCUMENTOVTACAB A (NOLOCK)
    INNER JOIN MAEGC_CFESTADO B (NOLOCK)
    ON A.EDOCUMENTOVTACAB = B.CESTADO AND B.CTABLA = 'DV'
    INNER JOIN MAEGC_CFTIPODOCUMENTO C (NOLOCK)
    ON A.CTIPODOCUMENTO = C.CTIPODOCUMENTO
    INNER JOIN CTE_VTDOCUMENTOVTADET D (NOLOCK)
    ON A.CDOCUMENTOVTACAB = D.CDOCUMENTOVTACAB
    AND A.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    INNER JOIN RM00101 E (NOLOCK)
    ON A.CCLIENTE = E.CUSTNMBR
    LEFT JOIN RM00201 F (NOLOCK)
    ON E.CUSTCLAS = F.CLASSID
    INNER JOIN MAEGC_CFCONCEPTO G (NOLOCK)
    ON A.CCONCEPTO = G.CCONCEPTO
    LEFT JOIN CTE_TEMPORAL1 H 
    ON H.CDOCUMENTO = D.CDOCUMENTOVTACAB
    AND H.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    AND H.EGRAVADOVENTAS = D.EGRAVADOVENTAS
    LEFT JOIN CTE_TEMPORAL2 I
    ON I.CDOCUMENTO = D.CDOCUMENTOVTACAB
    AND I.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    AND I.EGRAVADOVENTAS = D.EGRAVADOVENTAS
    LEFT JOIN CTE_TEMPORAL3 J
    ON J.CDOCUMENTO = D.CDOCUMENTOVTACAB
    AND J.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    AND J.EGRAVADOVENTAS = D.EGRAVADOVENTAS
    LEFT JOIN CTE_TEMPORAL4 K
    ON K.CDOCUMENTO = D.CDOCUMENTOVTACAB
    AND K.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    AND K.EGRAVADOVENTAS = D.EGRAVADOVENTAS
    LEFT JOIN CTE_TEMPORAL5 L
    ON L.CDOCUMENTO = D.CDOCUMENTOVTACAB
    AND L.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    AND L.EGRAVADOVENTAS = D.EGRAVADOVENTAS
    LEFT JOIN CTE_TEMPORAL6 M
    ON M.CDOCUMENTO = D.CDOCUMENTOVTACAB
    AND M.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    AND M.EGRAVADOVENTAS = D.EGRAVADOVENTAS
    INNER JOIN MAEGC_PRODUCTO N (NOLOCK)
    ON N.CPRODUCTO = D.CPRODUCTO
    LEFT JOIN MAEGC_MARCA O (NOLOCK)
    ON N.CMARCA = O.CMARCA 
WHERE A.CTIPODOCUMENTO IN ('FT','DV')
AND NOT A.EDOCUMENTOVTACAB = 'NVO'"""


def verificar_pais(pais, fecha_inicio='2024-10-01', fecha_fin=None, verbose=True, logger=None):
    """
    Verifica los datos de un país comparando SQL Server con Snowflake.
    
    Args:
        pais: País a verificar (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial para la consulta
        fecha_fin: Fecha final para la consulta (opcional, por defecto usa fecha actual)
        verbose: Si True, muestra logs detallados
        logger: Logger configurado (si es None, imprime directamente)
    """
    if fecha_fin is None:
        fecha_fin = pd.Timestamp.now().strftime('%Y-%m-%d')
    
    def log_msg(msg, nivel='info'):
        if logger:
            log_print(logger, msg, nivel)
        elif verbose:
            print(msg)
    
    if verbose:
        log_msg("\n" + "="*80)
        log_msg(f"VERIFICANDO {pais}")
        log_msg("="*80)
    
    try:
        # Conectar a SQL Server
        if verbose:
            log_msg(f"\n[1] Conectando a SQL Server {pais}...")
        conn_str = get_sql_connection_string(pais)
        engine = create_engine(conn_str)
        
        if verbose:
            log_msg(f"    ✓ Conexión exitosa")
            log_msg(f"    Server: {SQL_SERVERS[pais]['server']}")
            log_msg(f"    Database: {SQL_SERVERS[pais]['database']}")
        
        # Ejecutar query ERP completo
        if verbose:
            log_msg(f"\n[2] Ejecutando query ERP completo...")
        
        # Modificar query para incluir filtro de fecha fin
        query_modificado = QUERY_ERP_COMPLETO + " AND A.FEMISION <= :fecha_fin"
        query = text(query_modificado)
        df_sql = pd.read_sql(query, engine, params={
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin
        })
        
        if verbose:
            log_msg(f"    ✓ Query ejecutado exitosamente")
            log_msg(f"    Total registros: {len(df_sql):,}")
            log_msg(f"    Columnas: {len(df_sql.columns)}")
        
        # Mostrar info básica
        if verbose:
            log_msg(f"\n[3] Información básica SQL Server:")
            log_msg(f"    Fecha inicio: {fecha_inicio}")
            log_msg(f"    Fecha fin: {fecha_fin}")
            log_msg(f"    Fecha mínima datos: {df_sql['FECHA_DOCUMENTO'].min()}")
            log_msg(f"    Fecha máxima datos: {df_sql['FECHA_DOCUMENTO'].max()}")
            log_msg(f"    Total CANTIDAD: {df_sql['CANTIDAD'].sum():,.0f}")
            log_msg(f"    Productos únicos: {df_sql['CODIGO_PRODUCTO'].nunique():,}")
            log_msg(f"    Clientes únicos: {df_sql['NUMERO_CLIENTE'].nunique():,}")
        
        # Columnas del DataFrame
        if verbose:
            log_msg(f"\n[4] Columnas del DataFrame SQL Server:")
            for i, col in enumerate(df_sql.columns, 1):
                dtype = str(df_sql[col].dtype)
                nulls = df_sql[col].isna().sum()
                log_msg(f"    {i:2d}. {col:30s} | {dtype:15s} | Nulls: {nulls:,}")
        
        # Verificar Snowflake ERP
        if verbose:
            log_msg(f"\n[5] Verificando datos en Snowflake ERP...")
        config_snow = SNOWFLAKE_CONFIG[pais]
        conn_snow = get_snowflake_connection()
        cur = conn_snow.cursor()
        
        # Query count en Snowflake ERP
        query_count_erp = f"""
        SELECT COUNT(*) as total
        FROM "DEV_LND"."{config_snow['erp_schema']}"."{config_snow['erp_table']}"
        WHERE FEC_FECHA_DOCUMENTO >= '{fecha_inicio}'
        AND FEC_FECHA_DOCUMENTO <= '{fecha_fin}'
        """
        
        count_snow_erp = 0
        try:
            cur.execute(query_count_erp)
            count_snow_erp = cur.fetchone()[0]
            if verbose:
                log_msg(f"    ✓ Snowflake ERP conectado")
                log_msg(f"    Total registros en Snowflake ERP: {count_snow_erp:,}")
                log_msg(f"    Diferencia SQL-ERP: {len(df_sql) - count_snow_erp:,}")
            
            # Verificar estructura de tabla en Snowflake ERP
            if verbose:
                cur.execute(f'DESCRIBE TABLE "DEV_LND"."{config_snow["erp_schema"]}"."{config_snow["erp_table"]}"')
                columnas_snow = cur.fetchall()
                log_msg(f"\n[6] Estructura tabla Snowflake ERP ({len(columnas_snow)} columnas):")
                for i, col_info in enumerate(columnas_snow[:10], 1):  # Primeras 10 columnas
                    log_msg(f"    {i:2d}. {col_info[0]:30s} | {col_info[1]}")
                if len(columnas_snow) > 10:
                    log_msg(f"    ... y {len(columnas_snow) - 10} columnas más")
            
        except Exception as e:
            if verbose:
                log_msg(f"    ⚠️ Error consultando Snowflake ERP: {str(e)}", 'warning')
        
        # Verificar Snowflake Sellin
        if verbose:
            log_msg(f"\n[7] Verificando datos en Snowflake Sellin...")
        
        # Convertir fechas a año/mes para Sellin
        anio_inicio = int(fecha_inicio[:4])
        mes_inicio = int(fecha_inicio[5:7])
        anio_fin = int(fecha_fin[:4])
        mes_fin = int(fecha_fin[5:7])
        
        # Query count en Snowflake Sellin (usa ANIO y NUM_MES, no FECHA)
        query_count_sellin = f"""
        SELECT COUNT(*) as total
        FROM "DEV_LND"."{config_snow['forecast_schema']}"."{config_snow['forecast_table']}"
        WHERE (ANIO > {anio_inicio} OR (ANIO = {anio_inicio} AND NUM_MES >= {mes_inicio}))
            AND (ANIO < {anio_fin} OR (ANIO = {anio_fin} AND NUM_MES <= {mes_fin}))
        """
        
        count_snow_sellin = 0
        try:
            if verbose:
                log_msg(f"    Query Sellin: {query_count_sellin}")
            cur.execute(query_count_sellin)
            count_snow_sellin = cur.fetchone()[0]
            if verbose:
                log_msg(f"    ✓ Snowflake Sellin conectado")
                log_msg(f"    Filtro: Año {anio_inicio} Mes {mes_inicio} hasta Año {anio_fin} Mes {mes_fin}")
                log_msg(f"    Total registros en Snowflake Sellin: {count_snow_sellin:,}")
                log_msg(f"    Diferencia SQL-Sellin: {len(df_sql) - count_snow_sellin:,}")
            
            # Verificar estructura de tabla en Snowflake Sellin
            if verbose:
                cur.execute(f'DESCRIBE TABLE "DEV_LND"."{config_snow["forecast_schema"]}"."{config_snow["forecast_table"]}"')
                columnas_sellin = cur.fetchall()
                log_msg(f"\n[8] Estructura tabla Snowflake Sellin ({len(columnas_sellin)} columnas):")
                for i, col_info in enumerate(columnas_sellin[:10], 1):  # Primeras 10 columnas
                    log_msg(f"    {i:2d}. {col_info[0]:30s} | {col_info[1]}")
                if len(columnas_sellin) > 10:
                    log_msg(f"    ... y {len(columnas_sellin) - 10} columnas más")
            
        except Exception as e:
            if verbose:
                log_msg(f"    ⚠️ Error consultando Snowflake Sellin: {str(e)}", 'warning')
        
        cur.close()
        conn_snow.close()
        
        # Cerrar conexión SQL Server
        engine.dispose()
        
        # Resumen
        if verbose:
            log_msg(f"\n[9] RESUMEN {pais}:")
            log_msg(f"    ✓ SQL Server: {len(df_sql):,} registros")
            log_msg(f"    ✓ Snowflake ERP: {count_snow_erp:,} registros")
            log_msg(f"    ✓ Snowflake Sellin: {count_snow_sellin:,} registros")
            log_msg(f"    ✓ Diferencia SQL-ERP: {len(df_sql) - count_snow_erp:,}")
            log_msg(f"    ✓ Diferencia SQL-Sellin: {len(df_sql) - count_snow_sellin:,}")
            log_msg(f"    ✓ Diferencia ERP-Sellin: {count_snow_erp - count_snow_sellin:,}")
            log_msg(f"    ✓ Match SQL-ERP: {'SI' if len(df_sql) == count_snow_erp else 'NO'}")
            log_msg(f"    ✓ Match SQL-Sellin: {'SI' if len(df_sql) == count_snow_sellin else 'NO'}")
        
        return {
            'pais': pais,
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin,
            'sql_registros': len(df_sql),
            'sql_columnas': len(df_sql.columns),
            'snow_erp_registros': count_snow_erp,
            'snow_sellin_registros': count_snow_sellin,
            'diferencia_sql_erp': len(df_sql) - count_snow_erp,
            'diferencia_sql_sellin': len(df_sql) - count_snow_sellin,
            'diferencia_erp_sellin': count_snow_erp - count_snow_sellin,
            'dataframe': df_sql,
            'exito': True
        }
        
    except Exception as e:
        import traceback
        error_msg = f"\n❌ ERROR en {pais}: {str(e)}"
        traceback_msg = traceback.format_exc()
        
        if logger:
            log_print(logger, error_msg, 'error')
            log_print(logger, traceback_msg, 'error')
        elif verbose:
            print(error_msg)
            print(traceback_msg)
        return {
            'pais': pais,
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin,
            'sql_registros': 0,
            'sql_columnas': 0,
            'snow_erp_registros': 0,
            'snow_sellin_registros': 0,
            'diferencia_sql_erp': 0,
            'diferencia_sql_sellin': 0,
            'diferencia_erp_sellin': 0,
            'dataframe': pd.DataFrame(),
            'exito': False,
            'error': str(e)
        }


def verificar_todos_paises(fecha_inicio='2024-10-01', fecha_fin=None, paises=None, verbose=True, log_file=None):
    """
    Verifica todos los países y genera un resumen consolidado.
    
    Args:
        fecha_inicio: Fecha inicial para la consulta
        fecha_fin: Fecha final para la consulta (opcional)
        paises: Lista de países a verificar (por defecto todos)
        verbose: Si True, muestra logs detallados
        log_file: Ruta del archivo de log (si es None, se genera automáticamente)
    
    Returns:
        tuple: (resultados, archivo_log) donde resultados es la lista de resultados por país
    """
    if paises is None:
        paises = ['CHILE', 'PERU', 'COLOMBIA', 'ECUADOR']
    
    if fecha_fin is None:
        fecha_fin = pd.Timestamp.now().strftime('%Y-%m-%d')
    
    # Configurar logging
    logger, log_path = configurar_logging(log_file, verbose)
    
    logger.info("="*80)
    logger.info("VERIFICACIÓN DE DATOS ERP - TODOS LOS PAÍSES")
    logger.info("="*80)
    logger.info(f"Fecha inicio: {fecha_inicio}")
    logger.info(f"Fecha fin: {fecha_fin}")
    logger.info(f"Países: {', '.join(paises)}")
    logger.info(f"Archivo log: {log_path}")
    
    resultados = []
    
    for pais in paises:
        resultado = verificar_pais(pais, fecha_inicio, fecha_fin, verbose, logger)
        resultados.append(resultado)
    
    # Resumen consolidado
    logger.info("\n\n" + "="*80)
    logger.info("RESUMEN CONSOLIDADO")
    logger.info("="*80)
    logger.info(f"{'PAÍS':<12} {'SQL Server':>15} {'Snow ERP':>15} {'Snow Sellin':>15} {'Dif SQL-ERP':>15} {'Match ERP':>10} {'Match Sellin':>12}")
    logger.info("-" * 120)
    
    for r in resultados:
        if r['exito']:
            match_erp = '✓ SI' if r.get('diferencia_sql_erp', 0) == 0 else '✗ NO'
            match_sellin = '✓ SI' if r.get('diferencia_sql_sellin', 0) == 0 else '✗ NO'
            logger.info(
                f"{r['pais']:<12} "
                f"{r['sql_registros']:>15,} "
                f"{r.get('snow_erp_registros', 0):>15,} "
                f"{r.get('snow_sellin_registros', 0):>15,} "
                f"{r.get('diferencia_sql_erp', 0):>15,} "
                f"{match_erp:>10} "
                f"{match_sellin:>12}"
            )
        else:
            logger.warning(f"{r['pais']:<12} {'ERROR':>15} {'ERROR':>15} {'ERROR':>15} {'ERROR':>15} {'✗ NO':>10} {'✗ NO':>12}")
    
    logger.info("-" * 120)
    total_sql = sum(r['sql_registros'] for r in resultados if r['exito'])
    total_erp = sum(r.get('snow_erp_registros', 0) for r in resultados if r['exito'])
    total_sellin = sum(r.get('snow_sellin_registros', 0) for r in resultados if r['exito'])
    total_dif_erp = total_sql - total_erp
    total_dif_sellin = total_sql - total_sellin
    logger.info(
        f"{'TOTAL':<12} "
        f"{total_sql:>15,} "
        f"{total_erp:>15,} "
        f"{total_sellin:>15,} "
        f"{total_dif_erp:>15,}"
    )
    logger.info("="*120)
    logger.info(f"\nLog guardado en: {log_path}")
    
    # Cerrar handlers
    for handler in logger.handlers:
        handler.close()
    
    return resultados, log_path


def extraer_datos_erp_completo(pais, fecha_inicio, fecha_fin):
    """
    Extrae datos del ERP SQL Server usando el query completo del notebook.
    Esta función es compatible con el flujo de data_extractor.py
    
    Args:
        pais: País a extraer (CHILE, PERU, COLOMBIA, ECUADOR)
        fecha_inicio: Fecha inicial formato YYYY-MM-DD
        fecha_fin: Fecha final formato YYYY-MM-DD
        
    Returns:
        DataFrame con los datos del ERP o DataFrame vacío si hay error
    """
    try:
        resultado = verificar_pais(pais, fecha_inicio, fecha_fin, verbose=False)
        
        if resultado and resultado['exito']:
            df = resultado['dataframe']
            
            # Renombrar columnas para compatibilidad con el sistema existente
            # CODIGO_PRODUCTO es el campo clave para mapeo
            df_limpio = df.copy()
            
            # Asegurar que EAN esté presente (si no existe, usamos CODIGO_PRODUCTO)
            if 'EAN' not in df_limpio.columns:
                df_limpio['EAN'] = None
            
            # Renombrar para compatibilidad
            df_limpio = df_limpio.rename(columns={
                'CODIGO_PRODUCTO': 'CODIGO',
                'NOMBRE_PRODUCTO': 'DESCRIPCION'
            })
            
            return df_limpio
        else:
            return pd.DataFrame()
            
    except Exception as e:
        print(f"❌ Error extrayendo datos ERP {pais}: {str(e)}")
        return pd.DataFrame()


if __name__ == '__main__':
    import sys
    
    # Permitir especificar fechas por argumento
    # Uso: python verificar_erp_snowflake.py [fecha_inicio] [fecha_fin] [pais]
    fecha_inicio = sys.argv[1] if len(sys.argv) > 1 else '2024-10-01'
    fecha_fin = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Si se especifica un país, verificar solo ese
    if len(sys.argv) > 3:
        pais = sys.argv[3].upper()
        logger, log_path = configurar_logging()
        verificar_pais(pais, fecha_inicio, fecha_fin, verbose=True, logger=logger)
        print(f"\n✓ Log guardado en: {log_path}")
    else:
        # Verificar todos
        resultados, log_path = verificar_todos_paises(fecha_inicio, fecha_fin)
        print(f"\n✓ Log guardado en: {log_path}")
