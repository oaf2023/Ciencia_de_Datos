#!/usr/bin/env python
# coding: utf-8

import os
import pandas as pd
from sqlalchemy import create_engine
#import pyodbc
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
from dotenv import load_dotenv
from urllib.parse import quote_plus


# Cargar variables de entorno
load_dotenv()

# ==============================
# CONFIGURACIÓN
# ==============================
AMBIENTE = 'DEV_'  # Cambiar a '' para PROD
#\DynamicsChile
conf_con_paises = {
    'CHILE': {
        'server': r'IBMSQLN1\DynamicsChile',
        'database': 'GPCPR',
        'snowflake_data': {
            'database': f'{AMBIENTE}LND',
            'schema': '_ERP_CHI',
            'table_name': 'FACTURACION',
        }
    },
    'COLOMBIA': {
        'server': r'SfeLASqlCol\DynamicsColombia',
        'database': 'GPCOP',
        'snowflake_data': {
            'database': f'{AMBIENTE}LND',
            'schema': '_ERP_COL',
            'table_name': 'FACTURACION',
        }
    },
    'PERU': {
        'server': r'SfeLASqlPer\DynamicsPeru',
        'database': 'GPPER',
        'snowflake_data': {
            'database': f'{AMBIENTE}LND',
            'schema': '_ERP_PER',
            'table_name': 'FACTURACION',
        }
    },
    'ECUADOR': {
        'server': r'SfeLASqlEcu\DynamicsEcuador',
        'database': 'GPECP',
        'snowflake_data': {
            'database': f'{AMBIENTE}LND',
            'schema': '_ERP_ECU',
            'table_name': 'FACTURACION',
        }
    },
}

# ==============================
# FUNCIONES DE CONEXIÓN
# ==============================

def connect_sql_server(server: str, database: str, username: str, password: str):
    """Crea una conexión a SQL Server usando SQLAlchemy."""
    try:
        #safe_server = server.replace('\\', '\\\\')
        #server="192.168.12.102"
        # Ejemplo con pyodbc (no SQLAlchemy)
        #conn_str = (
        #    "Provider=MSOLEDBSQL;"
        #    "Server=SfeLASqlChi\\DynamicsChile;"
        #    "Database=GPCPR;"
        #    "UID=usuario;"
        #    "PWD=contraseña;"
        #    "Trusted_Connection=no;"
        #)
        encoded_password = quote_plus(password)
        conn_str = (
            f"mssql+pyodbc://{username}:{encoded_password}@{server}/{database}"
            "?driver=ODBC+Driver+11+for+SQL+Server"
        )
        engine = create_engine(conn_str, fast_executemany=True)
        print("✅ Conexión a SQL Server exitosa.")
        print(engine)
        print(AMBIENTE)
        return engine
    except Exception as e:
        print(f"❌ Error al conectar a SQL Server: {e}")
        return None


def close_sql_connection(engine):
    """Cierra la conexión a SQL Server."""
    if engine:
        print(AMBIENTE)
        engine.dispose()
        print("✅ Conexión a SQL Server cerrada.")


# ==============================
# NUEVO PIPELINE SQL MEJORADO
# ==============================

QUERY_FACTURACION = """
WITH 
CTE_DISTRIBUCION_CONTABLE AS (
    SELECT 
        CDOCUMENTO, 
        CTIPODOCUMENTO, 
        CCUENTAHOMOLOGADA, 
        CCATEGORIA, 
        CTIPODISTRIBUCION,
        CASE 
            WHEN CTIPODISTRIBUCION = 8 AND CCATEGORIA IN ('CVTAG', 'CVTA') THEN 1
            WHEN CTIPODISTRIBUCION IN (9, 18, 19) AND CCATEGORIA IN ('VTASG', 'DVLSG', 'VTAS') THEN 1
            WHEN CTIPODISTRIBUCION = 10 AND CCATEGORIA IN ('DSCG', 'DSC') THEN 1
            ELSE 0
        END AS EGRAVADOVENTAS
    FROM MOVGC_DOCUMENTOXDISTRIBUCION (NOLOCK)
    WHERE 
        (CTIPODISTRIBUCION = 8 AND CCATEGORIA IN ('CVTAG', 'CVTANG', 'CVTA'))
        OR 
        (CTIPODISTRIBUCION IN (9, 18, 19) AND CCATEGORIA IN ('VTASG', 'VTASNG', 'DVLSG', 'DVLSNG', 'VTAS'))
        OR 
        (CTIPODISTRIBUCION = 10 AND CCATEGORIA IN ('DSCG', 'DSCNG', 'DSC'))
),
CTE_VTDOCUMENTOVTACAB AS (
    SELECT A.*
    FROM MOVGC_VTDOCUMENTOVTACAB A (NOLOCK)
    WHERE 
        A.CTIPODOCUMENTO IN ('FT', 'DV')
        AND A.EDOCUMENTOVTACAB <> 'NVO'
        AND A.FEMISION >= CAST(DATEADD(MONTH, DATEDIFF(MONTH, 0, GETDATE()) - 31, 0) AS DATE)
),
CTE_VTDOCUMENTOVTADET AS (
    SELECT A.*
    FROM MOVGC_VTDOCUMENTOVTADET A (NOLOCK)
    INNER JOIN CTE_VTDOCUMENTOVTACAB B
        ON A.CDOCUMENTOVTACAB = B.CDOCUMENTOVTACAB
        AND A.CTIPODOCUMENTO = B.CTIPODOCUMENTO
)
SELECT
    CASE WHEN A.EREBATE = 1 THEN 'SI' ELSE 'NO' END AS REBATE,
    B.DESTADO AS ESTADO_DOCUMENTO,
    CASE WHEN A.EDOCUMENTOVTACAB = 'ANL' THEN 'SI' ELSE 'NO' END AS ESTADO_ANULADO,
    RTRIM(C.DTIPODOCUMENTO) AS TIPO,
    RTRIM(G.DCONCEPTO) AS CONCEPTO,
    RTRIM(A.CDIRECCION) AS CODIGO,
    RTRIM(A.DDIRECCION) AS DIRECCION,
    RTRIM(A.CSERIE) AS SERIE,
    RTRIM(A.CCORRELATIVO) AS CORRELATIVO,
    RTRIM(O.DMARCA) AS MARCA,
    RTRIM(D.CPRODUCTO) AS CODIGO_PRODUCTO,
    RTRIM(D.DPRODUCTO) AS NOMBRE_PRODUCTO,
    CASE WHEN ISNULL(N.CCATEGORIA, 'NIN') = 'NIN' THEN '' ELSE N.CCATEGORIA END AS CATEGORIA,
    RTRIM(A.CCLIENTE) AS NUMERO_CLIENTE,
    A.DRAZONSOCIAL AS NOMBRE_CLIENTE,
    ISNULL(RTRIM(F.CLASDSCR), '') AS CLASE_CLIENTE,
    A.FEMISION AS FECHA_DOCUMENTO,   
    A.FENTREGAORDEN AS FECHA_ENTREGA,

    ISNULL(
        MAX(CASE WHEN H.EGRAVADOVENTAS = 1 AND H.CTIPODISTRIBUCION = 8 THEN H.CCUENTAHOMOLOGADA END),
        MAX(CASE WHEN H.EGRAVADOVENTAS = 0 AND H.CTIPODISTRIBUCION = 8 THEN H.CCUENTAHOMOLOGADA END)
    ) AS CUENTA_COSTO_VENTAS,

    ISNULL(
        MAX(CASE WHEN H.EGRAVADOVENTAS = 1 AND H.CTIPODISTRIBUCION IN (9,18,19) THEN H.CCUENTAHOMOLOGADA END),
        MAX(CASE WHEN H.EGRAVADOVENTAS = 0 AND H.CTIPODISTRIBUCION IN (9,18,19) THEN H.CCUENTAHOMOLOGADA END)
    ) AS CUENTA_VENTAS,

    ISNULL(
        MAX(CASE WHEN H.EGRAVADOVENTAS = 1 AND H.CTIPODISTRIBUCION = 10 THEN H.CCUENTAHOMOLOGADA END),
        MAX(CASE WHEN H.EGRAVADOVENTAS = 0 AND H.CTIPODISTRIBUCION = 10 THEN H.CCUENTAHOMOLOGADA END)
    ) AS CUENTA_DESCUENTO,

    CASE 
        WHEN A.EREBATE = 1 THEN 0 
        ELSE CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.NUNIDADES * -1 ELSE D.NUNIDADES END 
    END AS CANTIDAD,

    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ISUBTOTAJUORG * -1 ELSE D.ISUBTOTAJUORG END AS PRECIO_TOTAL_ORIG,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ISUBTOTAJUFUN * -1 ELSE D.ISUBTOTAJUFUN END AS PRECIO_TOTAL_FUNC,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ITOTCOSTOFUN * -1 ELSE D.ITOTCOSTOFUN END AS COSTO_TOTAL,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.IPVPAJUORG * -1 ELSE D.IPVPAJUORG END AS PVP_UNIT_ORIG,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.IPVPAJUFUN * -1 ELSE D.IPVPAJUFUN END AS PVP_UNIT_FUNC,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ITOTPVPAJUORG * -1 ELSE D.ITOTPVPAJUORG END AS PVP_UNIT_TOTAL_ORIG,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ITOTPVPAJUFUN * -1 ELSE D.ITOTPVPAJUFUN END AS PVP_UNIT_TOTAL_FUNC,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ICANALAJUORG * -1 ELSE D.ICANALAJUORG END AS CANAL_UNIT_ORIG,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ICANALAJUFUN * -1 ELSE D.ICANALAJUFUN END AS CANAL_UNIT_FUNC,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ITOTCANALAJUORG * -1 ELSE D.ITOTCANALAJUORG END AS CANAL_TOTAL_ORIG,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ITOTCANALAJUFUN * -1 ELSE D.ITOTCANALAJUFUN END AS CANAL_TOTAL_FUNC,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.IDESCAJUORG * -1 ELSE D.IDESCAJUORG END AS OTROS_UNIT_ORIG,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.IDESCAJUFUN * -1 ELSE D.IDESCAJUFUN END AS OTROS_UNIT_FUNC,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ITOTDESCAJUORG * -1 ELSE D.ITOTDESCAJUORG END AS OTROS_TOTAL_ORIG,
    CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ITOTDESCAJUFUN * -1 ELSE D.ITOTDESCAJUFUN END AS OTROS_TOTAL_FUNC,

    D.ICOSTOPRMFUN AS COSTO_UNITARIO_FUNC,
    ISNULL(A.CDOCUMENTOVTAANULACION, '') AS DOC_ANULADO,
    CASE 
        WHEN RTRIM(LTRIM(A.CTIPODOCUMENTOORG)) = 'OV' 
        THEN LTRIM(RTRIM(ISNULL(A.CDOCUMENTOVTACABORG, ''))) 
        ELSE '' 
    END AS DOC_ORIGEN,
    RTRIM(LTRIM(A.CORDENCOMPRACLIENTE)) AS NUMERO_ORDEN

FROM 
    CTE_VTDOCUMENTOVTACAB A (NOLOCK)
    INNER JOIN MAEGC_CFESTADO B (NOLOCK) 
        ON A.EDOCUMENTOVTACAB = B.CESTADO AND B.CTABLA = 'DV'
    INNER JOIN MAEGC_CFTIPODOCUMENTO C (NOLOCK) 
        ON A.CTIPODOCUMENTO = C.CTIPODOCUMENTO
    INNER JOIN CTE_VTDOCUMENTOVTADET D (NOLOCK) 
        ON A.CDOCUMENTOVTACAB = D.CDOCUMENTOVTACAB AND A.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    INNER JOIN RM00101 E (NOLOCK) 
        ON A.CCLIENTE = E.CUSTNMBR
    LEFT JOIN RM00201 F (NOLOCK) 
        ON E.CUSTCLAS = F.CLASSID
    INNER JOIN MAEGC_CFCONCEPTO G (NOLOCK) 
        ON A.CCONCEPTO = G.CCONCEPTO
    LEFT JOIN CTE_DISTRIBUCION_CONTABLE H 
        ON H.CDOCUMENTO = D.CDOCUMENTOVTACAB
        AND H.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    INNER JOIN MAEGC_PRODUCTO N (NOLOCK) 
        ON N.CPRODUCTO = D.CPRODUCTO
    LEFT JOIN MAEGC_MARCA O (NOLOCK) 
        ON N.CMARCA = O.CMARCA 

WHERE 
    A.CTIPODOCUMENTO IN ('FT','DV')
    AND A.EDOCUMENTOVTACAB <> 'NVO'

GROUP BY
    A.EREBATE,
    B.DESTADO,
    A.EDOCUMENTOVTACAB,
    C.DTIPODOCUMENTO,
    G.DCONCEPTO,
    A.CDIRECCION,
    A.DDIRECCION,
    A.CSERIE,
    A.CCORRELATIVO,
    O.DMARCA,
    D.CPRODUCTO,
    D.DPRODUCTO,
    N.CCATEGORIA,
    A.CCLIENTE,
    A.DRAZONSOCIAL,
    F.CLASDSCR,
    A.FEMISION,
    A.FENTREGAORDEN,
    A.CDOCUMENTOVTAANULACION,
    A.CTIPODOCUMENTOORG,
    A.CDOCUMENTOVTACABORG,
    A.CORDENCOMPRACLIENTE,
    D.NUNIDADES,
    D.ISUBTOTAJUORG,
    D.ISUBTOTAJUFUN,
    D.ITOTCOSTOFUN,
    D.IPVPAJUORG,
    D.IPVPAJUFUN,
    D.ITOTPVPAJUORG,
    D.ITOTPVPAJUFUN,
    D.ICANALAJUORG,
    D.ICANALAJUFUN,
    D.ITOTCANALAJUORG,
    D.ITOTCANALAJUFUN,
    D.IDESCAJUORG,
    D.IDESCAJUFUN,
    D.ITOTDESCAJUORG,
    D.ITOTDESCAJUFUN,
    D.ICOSTOPRMFUN,
    A.CTIPODOCUMENTO;
"""


# ==============================
# FUNCIÓN PRINCIPAL
# ==============================

def main():
    # 🔧 BANDERA PARA CONTROLAR CARGA EN SNOWFLAKE
    USE_SNOWFLAKE = 0  # ← Cambia a 0 para desactivar Snowflake (solo extracción)

    conn_sf = None
    if USE_SNOWFLAKE:
        try:
            conn_sf = snowflake.connector.connect(
                user=os.getenv("DB_USERNAME_GNM"),
                password=os.getenv("DB_PASSWORD_GNM"),
                account=os.getenv("DB_ACCOUNT_GNM"),
                warehouse="COMPUTE_WH",
                role="ACCOUNTADMIN"
            )
            print("✅ Conexión a Snowflake exitosa.")
        except Exception as e:
            print(f"❌ Error al conectar a Snowflake: {e}")
            return

    try:
        for pais, conf in conf_con_paises.items():
            print(f"\n{'='*60}")
            print(f"🔄 Procesando datos de {pais}...")
            print(f"{'='*60}")

            engine = connect_sql_server(
                server=conf['server'],
                database=conf['database'],
                username=os.getenv("SQL_GEST","rdgp"),
                password=os.getenv("SQL_GEST_PWD", "P3muGP@386x")
            )

            if not engine:
                print(f"⚠️  Saltando {pais} por error de conexión.")
                continue

            try:
                df = pd.read_sql(QUERY_FACTURACION, engine)
                print(f"📥 Registros obtenidos: {len(df)}")

                if df.empty:
                    print("⚠️  No hay datos para este país.")
                    close_sql_connection(engine)
                    continue

                # Normalizar fechas
                df['FECHA_DOCUMENTO'] = pd.to_datetime(df['FECHA_DOCUMENTO'], errors='coerce').dt.strftime('%Y-%m-%d')
                df['FECHA_ENTREGA'] = pd.to_datetime(df['FECHA_ENTREGA'], errors='coerce').dt.strftime('%Y-%m-%d')
                print(df)
                if USE_SNOWFLAKE and conn_sf:
                    # Cargar en Snowflake
                    db = conf['snowflake_data']['database']
                    schema = conf['snowflake_data']['schema']
                    table = conf['snowflake_data']['table_name']

                    cursor = conn_sf.cursor()
                    cursor.execute(f"TRUNCATE TABLE {db}.{schema}.{table}")
                    cursor.close()
                    print(f"🧹 Tabla {db}.{schema}.{table} truncada.")

                    _, _, nrows, _ = write_pandas(
                        conn=conn_sf,
                        df=df,
                        table_name=table,
                        schema=schema,
                        database=db,
                        auto_create_table=True
                    )
                    print(f"✅ Carga en Snowflake: {nrows} filas.")
                else:
                    # Modo sin Snowflake: solo muestra info o guarda localmente
                    print("ℹ️  Modo sin Snowflake: datos extraídos pero no cargados.")
                    # Opcional: guardar en CSV para depuración
                    # df.to_csv(f"facturacion_{pais.lower()}.csv", index=False)

            except Exception as e:
                print(f"❌ Error procesando {pais}: {e}")
            finally:
                close_sql_connection(engine)

    finally:
        if conn_sf:
            conn_sf.close()
            print("\n🔒 Conexión a Snowflake cerrada.")


# ==============================
# EJECUCIÓN
# ==============================

if __name__ == "__main__":
    main()