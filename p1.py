from sqlalchemy import create_engine, inspect

import pandas as pd
from dotenv import load_dotenv
import os

#import polars as pl
#import connectorx as cx
from urllib.parse import quote_plus

def connect_sql_server(server: str, database: str, username: str, password: str):
    """
    Crea una conexión a SQL Server usando SQLAlchemy y pyodbc.

    Parámetros:
        server (str): Nombre del servidor.
        database (str): Nombre de la base de datos.
        username (str): Usuario de SQL Server.
        password (str): Contraseña del usuario.

    Retorna:
        engine: Objeto de conexión SQLAlchemy.
    """

    username = "rdgp"
    password = "P3muGP@386x"  # ¡sin codificar aquí!
    server = r"IBMSQLN1\DynamicsChile"
    database = "GPCPR"

    # Codificamos la contraseña para que sea segura en una URI
    encoded_password = quote_plus(password)

    conn_str = (
        f"mssql+pyodbc://{username}:{encoded_password}@{server}/{database}"
        "?driver=ODBC+Driver+11+for+SQL+Server"
    )
    try:
        engine = create_engine(conn_str)
        print("✅ Conexión a SQL Server exitosa.")
        return engine
    except Exception as e:
        print(f"❌ Error al conectar a SQL Server: {e}")
        return None

def close_connection(engine):
    """
    Cierra la conexión SQLAlchemy.

    Parámetros:
        engine: Objeto de conexión SQLAlchemy.
    """
    try:
        engine.dispose()
        print("✅ Conexión cerrada correctamente.")
    except Exception as e:
        print(f"❌ Error al cerrar la conexión: {e}")

AMBIENTE = 'DEV_'
"""
conf_con_paises = {
    'CHILE': {
        'server': 'SfeLASqlChi\DynamicsChile',
        'database': 'GPCPR',
        'snowflake_data': {
            'database': f'{AMBIENTE}LND',
            'schema': '_ERP_CHI',
            'table_name': 'FACTURACION',
        } 
    },
    'COLOMBIA': {
        'server': 'SfeLASqlCol\DynamicsColombia',
        'database': 'GPCOP',
        'snowflake_data': {
            'database': f'{AMBIENTE}LND',
            'schema': '_ERP_COL',
            'table_name': 'FACTURACION',
        }
    },
    'PERU': {
        'server': 'SfeLASqlPer\DynamicsPeru',
        'database': 'GPPER',
        'snowflake_data': {
            'database': f'{AMBIENTE}LND',
            'schema': '_ERP_PER',
            'table_name': 'FACTURACION',
        }
    },
    'ECUADOR': {
        'server': 'SfeLASqlEcu\DynamicsEcuador',
        'database': 'GPECP',
        'snowflake_data': {
            'database': f'{AMBIENTE}LND',
            'schema': '_ERP_ECU',
            'table_name': 'FACTURACION',
        }
    },

}
"""

query = """WITH 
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
), CTE_VTDOCUMENTOVTACAB AS (
    SELECT 
        A.*
    FROM 
        MOVGC_VTDOCUMENTOVTACAB (NOLOCK) A
    WHERE 
        A.CTIPODOCUMENTO IN ('FT', 'DV')
        AND NOT A.EDOCUMENTOVTACAB = 'NVO'
        AND A.FEMISION >= CAST(DATEADD(MONTH, DATEDIFF(MONTH, 0, GETDATE()) - 31, 0) AS DATE)--BETWEEN '2025-01-01' AND '2025-04-30'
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
-- AHORA PUEDES UTILIZAR LA CTE EN UNA CONSULTA POSTERIOR:
SELECT
	CASE
		WHEN A.EREBATE = 1 THEN 'SI'
		ELSE 'NO'
	END AS REBATE, 
	--CASE
	--	WHEN ISNULL(A.EREBATEFACTURADO, 0)=1 THEN 'SI'
	--	ELSE 'NO'
	--END AS [REBATE FACT.], 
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
AND NOT A.EDOCUMENTOVTACAB = 'NVO' 
AND A.FEMISION >=  CAST(DATEADD(MONTH, DATEDIFF(MONTH, 0, GETDATE()) - 31, 0) AS DATE)"""



##### este es un agregado nuevo
query10 = """
-- RECOMENDACIÓN DE ÍNDICE PARA RENDIMIENTO:
-- CREATE NONCLUSTERED INDEX IX_MOVGC_DOCUMENTOXDISTRIBUCION_JoinKeys 
-- ON MOVGC_DOCUMENTOXDISTRIBUCION (CDOCUMENTO, CTIPODOCUMENTO, CTIPODISTRIBUCION, CCATEGORIA)
-- INCLUDE (CCUENTAHOMOLOGADA);

WITH 
-- Consolidación de las 6 CTEs anteriores en una sola con lógica clara
CTE_DISTRIBUCION_CONTABLE AS (
    SELECT 
        CDOCUMENTO, 
        CTIPODOCUMENTO, 
        CCUENTAHOMOLOGADA, 
        CCATEGORIA, 
        CTIPODISTRIBUCION,
        -- Determina si es gravado según reglas de negocio
        CASE 
            -- Costo de ventas (tipo 8)
            WHEN CTIPODISTRIBUCION = 8 AND CCATEGORIA IN ('CVTAG', 'CVTA') THEN 1
            -- Ventas (tipos 9,18,19)
            WHEN CTIPODISTRIBUCION IN (9, 18, 19) AND CCATEGORIA IN ('VTASG', 'DVLSG', 'VTAS') THEN 1
            -- Descuentos (tipo 10)
            WHEN CTIPODISTRIBUCION = 10 AND CCATEGORIA IN ('DSCG', 'DSC') THEN 1
            ELSE 0
        END AS EGRAVADOVENTAS
    FROM MOVGC_DOCUMENTOXDISTRIBUCION (NOLOCK)
    WHERE 
        -- Solo los tipos y categorías relevantes para ventas/ventas gravadas/no gravadas
        (CTIPODISTRIBUCION = 8 AND CCATEGORIA IN ('CVTAG', 'CVTANG', 'CVTA'))
        OR 
        (CTIPODISTRIBUCION IN (9, 18, 19) AND CCATEGORIA IN ('VTASG', 'VTASNG', 'DVLSG', 'DVLSNG', 'VTAS'))
        OR 
        (CTIPODISTRIBUCION = 10 AND CCATEGORIA IN ('DSCG', 'DSCNG', 'DSC'))
),

-- Cabecera de documentos (sin duplicar filtro de fecha)
CTE_VTDOCUMENTOVTACAB AS (
    SELECT 
        A.*
    FROM 
        MOVGC_VTDOCUMENTOVTACAB A (NOLOCK)
    WHERE 
        A.CTIPODOCUMENTO IN ('FT', 'DV')
        AND A.EDOCUMENTOVTACAB <> 'NVO'
        AND A.FEMISION >= CAST(DATEADD(MONTH, DATEDIFF(MONTH, 0, GETDATE()) - 31, 0) AS DATE)
),

-- Detalle de documentos
CTE_VTDOCUMENTOVTADET AS (
    SELECT 
        A.*
    FROM 
        MOVGC_VTDOCUMENTOVTADET A (NOLOCK)
    INNER JOIN 
        CTE_VTDOCUMENTOVTACAB B
        ON A.CDOCUMENTOVTACAB = B.CDOCUMENTOVTACAB
        AND A.CTIPODOCUMENTO = B.CTIPODOCUMENTO
)

-- Consulta final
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

    -- CUENTAS CONTABLES: Preferir gravado (EGRAVADOVENTAS = 1), si no existe, usar no gravado (0)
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

    -- Cantidades y montos (con ajuste de signo para devoluciones)
    CASE 
        WHEN A.EREBATE = 1 THEN 0 
        ELSE CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.NUNIDADES * -1 ELSE D.NUNIDADES END 
    END AS CANTIDAD,

         CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ISUBTOTAJUORG * -1 ELSE D.ISUBTOTAJUORG END AS PRECIO_TOTAL_ORIG,
         CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ISUBTOTAJUFUN * -1 ELSE D.ISUBTOTAJUFUN END AS PRECIO_TOTAL_FUNC,
         CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ITOTCOSTOFUN * -1 ELSE D.ITOTCOSTOFUN END AS COSTO_TOTAL,
         CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.IPVPAJUORG * -1 ELSE D.IPVPAJUORG END AS PVP_UNIT_ORIG,
         CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.IPVPAJUFUN * -1 ELSE D.IPVPAJUFUN END AS PVP_UNIT_FUNC,
         CASE WHEN A.CTIPODOCUMENTO='DV' THEN D.ITOTPVPAJUORG*-1 ELSE D.ITOTPVPAJUORG END AS PVP_UNIT_TOTAL_ORIG,
         CASE WHEN A.CTIPODOCUMENTO='DV' THEN D.ITOTPVPAJUFUN*-1 ELSE D.ITOTPVPAJUFUN END AS PVP_UNIT_TOTAL_FUNC,
         CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ICANALAJUORG * -1 ELSE D.ICANALAJUORG END AS CANAL_UNIT_ORIG,
         CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.ICANALAJUFUN * -1 ELSE D.ICANALAJUFUN END AS CANAL_UNIT_FUNC,
         CASE WHEN A.CTIPODOCUMENTO='DV' THEN D.ITOTCANALAJUORG*-1 ELSE D.ITOTCANALAJUORG END AS CANAL_TOTAL_ORIG,
         CASE WHEN A.CTIPODOCUMENTO='DV' THEN D.ITOTCANALAJUFUN*-1 ELSE D.ITOTCANALAJUFUN END AS CANAL_TOTAL_FUNC,
         CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.IDESCAJUORG * -1 ELSE D.IDESCAJUORG END AS OTROS_UNIT_ORIG,
         CASE WHEN A.CTIPODOCUMENTO = 'DV' THEN D.IDESCAJUFUN * -1 ELSE D.IDESCAJUFUN END AS OTROS_UNIT_FUNC,
         CASE WHEN A.CTIPODOCUMENTO='DV' THEN D.ITOTDESCAJUORG * -1 ELSE D.ITOTDESCAJUORG END AS OTROS_TOTAL_ORIG,
        CASE WHEN A.CTIPODOCUMENTO= 'DV' THEN D.ITOTDESCAJUFUN * -1 ELSE D.ITOTDESCAJUFUN END AS OTROS_TOTAL_FUNC,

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
    -- Ahora solo un JOIN a la CTE unificada, agrupando por documento/detalle
    LEFT JOIN CTE_DISTRIBUCION_CONTABLE H 
        ON H.CDOCUMENTO = D.CDOCUMENTOVTACAB
        AND H.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    INNER JOIN MAEGC_PRODUCTO N (NOLOCK) 
        ON N.CPRODUCTO = D.CPRODUCTO
    LEFT JOIN MAEGC_MARCA O (NOLOCK) 
        ON N.CMARCA = O.CMARCA 

WHERE 
    -- Este WHERE ya no es necesario (el filtro está en la CTE), pero se mantiene por claridad
    -- y en caso de que se use la consulta fuera del contexto de las CTEs
    A.CTIPODOCUMENTO IN ('FT','DV')
    AND A.EDOCUMENTOVTACAB <> 'NVO'

-- Agrupamos para permitir el uso de MAX() en las cuentas contables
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
    A.CTIPODOCUMENTO;"""


#####






#for pais, conf in conf_con_paises.items():
#from sqlalchemy import inspect
#import pandas as pd
print("Conectando a chile...")
engine = connect_sql_server(
server=r"IBMSQLN1\DynamicsChile",
database="GPCPR",
username=os.getenv("SQL_GEST","rdgp"),
password=os.getenv("SQL_GEST_PWD","P3muGP@386x"))
    
database="GPCPR"
query0 = """
SELECT 
    TABLE_SCHEMA,
    TABLE_NAME,
    TABLE_TYPE
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_SCHEMA, TABLE_NAME;
"""

# Definir ruta de salida
output_dir = r"C:\Ciencia de Datos"
os.makedirs(output_dir, exist_ok=True)  # Crea la carpeta si no existe

df_tablas1 = pd.read_sql(query0, engine)
output_path = os.path.join(output_dir, "tablas.csv")
# Guardar como CSV
df_tablas1.to_csv(output_path, index=False, encoding='utf-8')

print(df_tablas1)
# Suponiendo que 'engine' es tu objeto de conexión
inspector = inspect(engine)

# Obtener nombres de tablas (solo las visibles para el usuario)
table_names = inspector.get_table_names()

# Convertir a DataFrame
df_tablas = pd.DataFrame(table_names, columns=["NombreTabla"])

output_path = os.path.join(output_dir, "lista_tablas.csv")
# Guardar como CSV
df_tablas.to_csv(output_path, index=False, encoding='utf-8')

print("Las tablas")
print(df_tablas)

############## Estructura

# Consulta para obtener la estructura de todas las tablas (solo tablas base, no vistas)
query_metadata = """
SELECT 
    TABLE_SCHEMA,
    TABLE_NAME,
    COLUMN_NAME,
    ORDINAL_POSITION,
    DATA_TYPE,
    IS_NULLABLE,
    CHARACTER_MAXIMUM_LENGTH,
    NUMERIC_PRECISION,
    NUMERIC_SCALE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME IN (
    SELECT TABLE_NAME 
    FROM INFORMATION_SCHEMA.TABLES 
    WHERE TABLE_TYPE = 'BASE TABLE'
)
ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION;
"""




# Ejecutar y guardar
df_estructura = pd.read_sql(query_metadata, engine)

# Crear carpeta si no existe
output_dir = r"C:\Ciencia de Datos"
os.makedirs(output_dir, exist_ok=True)

# Guardar estructura
estructura_path = os.path.join(output_dir, "estructura_tablas.csv")
df_estructura.to_csv(estructura_path, index=False, encoding='utf-8')

print(f"✅ Estructura de tablas guardada en: {estructura_path}")

##############

query_11 = """
SELECT * FROM equivalencia"""

################




if engine:
        # Aquí puedes realizar las consultas y operaciones necesarias
        df = pd.read_sql(query_11, engine)
        
        # Procesar el DataFrame df según sea necesario

        #df['FECHA_DOCUMENTO'] = pd.to_datetime(df['FECHA_DOCUMENTO'], format='%Y-%m-%d').astype(str)
        #df['FECHA_ENTREGA'] = pd.to_datetime(df['FECHA_DOCUMENTO'], format='%Y-%m-%d').astype(str)
        print("Datos de Chile:")
        print(df.head())

    #database = conf['snowflake_data']['database']
    #schema = conf['snowflake_data']['schema']
    #table = conf['snowflake_data']['table_name']

    #print(database)
    #print(schema)
    #print(table)

    ##query_truncate = f'''TRUNCATE TABLE {database}.{schema}.{table}'''
    ##cursor = conn_SF.cursor()
    #try:
    #    cursor.execute(query_truncate)
    ##    #print(f"Tabla {database}.{schema}.{table} truncada correctamente.")
    #except Exception as e:
    #    print(f"Error al truncar la tabla: {e}")
    #finally:
    #    cursor.close()
   
    ##success, nchunks, nrows, _ = write_pandas(
    #    conn=conn_SF,
    #    df=df,
    #    table_name=table,
    #    schema=schema,
    ##    database=database,
    #    auto_create_table=True  # 👉 Esto crea la tabla si no existe
    #)
    #print(f"Datos escritos en Snowflake: {success}, Filas: {nrows}, Chunks: {nchunks}")
    #close_connection(engine)
    #print("/////"*30)
print(df.info())

print(df)


# === Carpeta de salida ===
output_dir = r"C:\Ciencia de Datos\tablas"
os.makedirs(output_dir, exist_ok=True)  # Crea la carpeta si no existe

# === Obtener lista de tablas (solo del esquema predeterminado, ej. dbo) ===
inspector = inspect(engine)
tablas = inspector.get_table_names()

print(f"Encontradas {len(tablas)} tablas. Exportando...")
#username = "rdgp"
#password = "P3muGP@386x"  # ¡sin codificar aquí!
#server = r"IBMSQLN1\DynamicsChile"
#database = "GPCPR"

    # Codificamos la contraseña para que sea segura en una URI
#encoded_password = quote_plus(password)

#conn_str = (
#        f"mssql+pyodbc://{username}:{encoded_password}@{server}/{database}"
#        "?driver=ODBC+Driver+11+for+SQL+Server"
#    )
#conn_str_cx = f"mssql://{username}:{encoded_password}@{server}/{database}"
        
# === Exportar cada tabla a un CSV ===
for tabla in tablas:
    try:
        # Leer toda la tabla
        df = pd.read_sql(f"SELECT * FROM [{tabla}]", engine)
        #df = cx.read_sql(conn=conn_str_cx, query=f"SELECT * FROM {tabla}")

        # Exportar a CSV
        #dire = r"C:\Ciencia de Datos\tablas"
        #df.write_csv(f"{dire}\{tabla}.csv")
        # Definir ruta del archivo CSV
        archivo_csv = os.path.join(output_dir, f"{tabla}.csv")
        
        # Guardar como CSV (sin índice, codificación UTF-8)
        df.to_csv(archivo_csv, index=False, encoding='utf-8')
                
        print(f"✅ {tabla}.csv guardado ({len(df)} filas)")
        
    except Exception as e:
        print(f"❌ Error al exportar '{tabla}': {str(e)}")

print(f"\n✨ ¡Listo! Todos los archivos están en: {output_dir}")