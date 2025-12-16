### Este script deberia ser el principal
import pyodbc
import pandas as pd
import numpy as np
from datetime import datetime
import os

def ejecutar_query_y_exportar_csv():
    # Configuración de conexión a SQL Server
    server = 'IBMSQLN1\DynamicsChile'
    database = 'GPCPR'
    username = 'rdgp'
    password = 'P3muGP@386x'
    
    # Cadena de conexión
    connection_string = f'DRIVER={{SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}'
    
    # Query SQL
    query = """
    WITH CTE_VTDOCUMENTOVTACAB AS (
        SELECT A.*
        FROM MOVGC_VTDOCUMENTOVTACAB A WITH (NOLOCK)
        WHERE A.CTIPODOCUMENTO IN ('FT', 'DV')
          AND A.EDOCUMENTOVTACAB <> 'NVO'
          AND A.FEMISION >= CAST(DATEADD(MONTH, DATEDIFF(MONTH, 0, GETDATE()) - 31, 0) AS DATE)
    ),
    CTE_VTDOCUMENTOVTADET AS (
        SELECT A.*
        FROM MOVGC_VTDOCUMENTOVTADET A WITH (NOLOCK)
        INNER JOIN CTE_VTDOCUMENTOVTACAB B 
            ON A.CDOCUMENTOVTACAB = B.CDOCUMENTOVTACAB
           AND A.CTIPODOCUMENTO = B.CTIPODOCUMENTO
    ),
    CTE_CUENTAS AS (
        SELECT 
            CDOCUMENTO,
            CTIPODOCUMENTO,
            MAX(CASE WHEN CTIPODISTRIBUCION = 8  THEN CCUENTAHOMOLOGADA END) AS CUENTA_COSTO,
            MAX(CASE WHEN CTIPODISTRIBUCION IN (9, 18, 19) THEN CCUENTAHOMOLOGADA END) AS CUENTA_VENTAS,
            MAX(CASE WHEN CTIPODISTRIBUCION = 10 THEN CCUENTAHOMOLOGADA END) AS CUENTA_DESCUENTO
        FROM MOVGC_DOCUMENTOXDISTRIBUCION WITH (NOLOCK)
        WHERE CTIPODISTRIBUCION IN (8, 9, 10, 18, 19)
          AND CCATEGORIA IN ('CVTAG', 'CVTANG', 'CVTA', 'VTASG', 'VTASNG', 'DVLSG', 'DVLSNG', 'VTAS', 'DSCG', 'DSCNG', 'DSC')
        GROUP BY CDOCUMENTO, CTIPODOCUMENTO
    )
    SELECT
        CASE WHEN A.EREBATE = 1 THEN 'SI' ELSE 'NO' END AS REBATE,
        B.DESTADO AS ESTADO_DOCUMENTO,
        CASE A.EDOCUMENTOVTACAB WHEN 'ANL' THEN 'SI' ELSE 'NO' END AS ESTADO_ANULADO,
        RTRIM(C.DTIPODOCUMENTO) AS TIPO,
        RTRIM(G.DCONCEPTO) AS CONCEPTO,
        RTRIM(A.CDIRECCION) AS CODIGO,
        RTRIM(A.DDIRECCION) AS DIRECCION,
        RTRIM(A.CSERIE) AS SERIE,
        RTRIM(A.CCORRELATIVO) AS CORRELATIVO,
        RTRIM(O.DMARCA) AS MARCA,
        RTRIM(D.CPRODUCTO) AS CODIGO_PRODUCTO,
        RTRIM(D.DPRODUCTO) AS NOMBRE_PRODUCTO,
        ISNULL(N.CCATEGORIA, '') AS CATEGORIA,
        RTRIM(A.CCLIENTE) AS NUMERO_CLIENTE,
        A.DRAZONSOCIAL AS NOMBRE_CLIENTE,
        ISNULL(RTRIM(F.CLASDSCR), '') AS CLASE_CLIENTE,
        A.FEMISION AS FECHA_DOCUMENTO,   
        A.FENTREGAORDEN AS FECHA_ENTREGA,
        CU.CUENTA_COSTO AS CUENTA_COSTO_VENTAS,
        CU.CUENTA_VENTAS AS CUENTA_VENTAS,
        CU.CUENTA_DESCUENTO AS CUENTA_DESCUENTO,
        CASE 
            WHEN A.EREBATE = 0 THEN 
                CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.NUNIDADES * -1 ELSE D.NUNIDADES END 
            ELSE 0 
        END AS CANTIDAD,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ISUBTOTAJUORG * -1 ELSE D.ISUBTOTAJUORG END AS PRECIO_TOTAL_ORIG,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ISUBTOTAJUFUN * -1 ELSE D.ISUBTOTAJUFUN END AS PRECIO_TOTAL_FUNC,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTCOSTOFUN * -1 ELSE D.ITOTCOSTOFUN END AS COSTO_TOTAL,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.IPVPAJUORG * -1 ELSE D.IPVPAJUORG END AS PVP_UNIT_ORIG,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.IPVPAJUFUN * -1 ELSE D.IPVPAJUFUN END AS PVP_UNIT_FUNC,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTPVPAJUORG * -1 ELSE D.ITOTPVPAJUORG END AS PVP_UNIT_TOTAL_ORIG,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTPVPAJUFUN * -1 ELSE D.ITOTPVPAJUFUN END AS PVP_UNIT_TOTAL_FUNC,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ICANALAJUORG * -1 ELSE D.ICANALAJUORG END AS CANAL_UNIT_ORIG,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ICANALAJUFUN * -1 ELSE D.ICANALAJUFUN END AS CANAL_UNIT_FUNC,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTCANALAJUORG * -1 ELSE D.ITOTCANALAJUORG END AS CANAL_TOTAL_ORIG,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTCANALAJUFUN * -1 ELSE D.ITOTCANALAJUFUN END AS CANAL_TOTAL_FUNC,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.IDESCAJUORG * -1 ELSE D.IDESCAJUORG END AS OTROS_UNIT_ORIG,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.IDESCAJUFUN * -1 ELSE D.IDESCAJUFUN END AS OTROS_UNIT_FUNC,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTDESCAJUORG * -1 ELSE D.ITOTDESCAJUORG END AS OTROS_TOTAL_ORIG,
        CASE A.CTIPODOCUMENTO WHEN 'DV' THEN D.ITOTDESCAJUFUN * -1 ELSE D.ITOTDESCAJUFUN END AS OTROS_TOTAL_FUNC,
        D.ICOSTOPRMFUN AS COSTO_UNITARIO_FUNC,
        ISNULL(A.CDOCUMENTOVTAANULACION, '') AS DOC_ANULADO,
        CASE 
            WHEN RTRIM(LTRIM(A.CTIPODOCUMENTOORG)) = 'OV' 
            THEN LTRIM(RTRIM(ISNULL(A.CDOCUMENTOVTACABORG, ''))) 
            ELSE '' 
        END AS DOC_ORIGEN,
        RTRIM(LTRIM(A.CORDENCOMPRACLIENTE)) AS NUMERO_ORDEN
    FROM CTE_VTDOCUMENTOVTACAB A
    INNER JOIN MAEGC_CFESTADO B WITH (NOLOCK)
        ON A.EDOCUMENTOVTACAB = B.CESTADO AND B.CTABLA = 'DV'
    INNER JOIN MAEGC_CFTIPODOCUMENTO C WITH (NOLOCK)
        ON A.CTIPODOCUMENTO = C.CTIPODOCUMENTO
    INNER JOIN CTE_VTDOCUMENTOVTADET D
        ON A.CDOCUMENTOVTACAB = D.CDOCUMENTOVTACAB
       AND A.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    INNER JOIN RM00101 E WITH (NOLOCK)
        ON A.CCLIENTE = E.CUSTNMBR
    LEFT JOIN RM00201 F WITH (NOLOCK)
        ON E.CUSTCLAS = F.CLASSID
    INNER JOIN MAEGC_CFCONCEPTO G WITH (NOLOCK)
        ON A.CCONCEPTO = G.CCONCEPTO
    LEFT JOIN CTE_CUENTAS CU
        ON CU.CDOCUMENTO = D.CDOCUMENTOVTACAB
       AND CU.CTIPODOCUMENTO = D.CTIPODOCUMENTO
    INNER JOIN MAEGC_PRODUCTO N WITH (NOLOCK)
        ON N.CPRODUCTO = D.CPRODUCTO
    LEFT JOIN MAEGC_MARCA O WITH (NOLOCK)
        ON N.CMARCA = O.CMARCA 
    WHERE A.CTIPODOCUMENTO IN ('FT','DV')
      AND A.EDOCUMENTOVTACAB <> 'NVO'
      AND A.FEMISION >= CAST(DATEADD(MONTH, DATEDIFF(MONTH, 0, GETDATE()) - 31, 0) AS DATE)
    """
    
    try:
        # Conectar a la base de datos
        print("Conectando a la base de datos...")
        conn = pyodbc.connect(connection_string)
        
        # Ejecutar query y cargar en DataFrame
        print("Ejecutando query...")
        df = pd.read_sql_query(query, conn)
        
        # Cerrar conexión
        conn.close()
        print("Conexión cerrada.")
        
        # Identificar columnas numéricas
        print("Analizando tipos de datos...")
        columnas_numericas = []
        
        for columna in df.columns:
            # Verificar si la columna contiene datos numéricos
            if df[columna].dtype in [np.float64, np.int64]:
                columnas_numericas.append(columna)
            elif pd.api.types.is_numeric_dtype(df[columna]):
                columnas_numericas.append(columna)
        
        print(f"Columnas numéricas identificadas: {columnas_numericas}")
        
        # Función para formatear números
        def formatear_numero(valor):
            if pd.isna(valor):
                return ""
            elif isinstance(valor, (int, float)):
                # Formatear con separador de miles y decimales
                return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
            else:
                return str(valor)
        
        # Aplicar formato a las columnas numéricas
        print("Aplicando formato numérico...")
        for columna in columnas_numericas:
            df[columna] = df[columna].apply(formatear_numero)
        
        # Generar nombre del archivo con timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_archivo = f"reporte_ventas_{timestamp}.csv"
        
        # Exportar a CSV
        print(f"Exportando a {nombre_archivo}...")
        df.to_csv(nombre_archivo, index=False, encoding='utf-8-sig', sep=';')
        
        print(f"Exportación completada exitosamente!")
        print(f"Archivo: {nombre_archivo}")
        print(f"Registros exportados: {len(df)}")
        print(f"Columnas: {len(df.columns)}")
        
        # Mostrar información del DataFrame
        print("\nInformación del dataset:")
        print(df.info())
        
        return df, nombre_archivo
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return None, None

# Versión alternativa usando SQLAlchemy (opcional)
def ejecutar_con_sqlalchemy():
    from sqlalchemy import create_engine
    import urllib
    
    server = 'tu_servidor'
    database = 'tu_base_datos'
    username = 'tu_usuario'
    password = 'tu_password'
    
    # Cadena de conexión para SQLAlchemy
    connection_string = f"mssql+pyodbc://{username}:{password}@{server}/{database}?driver=SQL+Server"
    
    try:
        engine = create_engine(connection_string)
        query = """[TU QUERY AQUÍ - IGUAL AL ANTERIOR]"""
        
        df = pd.read_sql_query(query, engine)
        
        # [EL RESTO DEL CÓDIGO ES IGUAL]
        
    except Exception as e:
        print(f"Error con SQLAlchemy: {str(e)}")








if __name__ == "__main__":
    # Ejecutar la función principal
    df, archivo = ejecutar_query_y_exportar_csv()
    
    if df is not None:
        # Mostrar primeras filas
        print("\nPrimeras 5 filas del dataset:")
        print(df.head())