import pandas as pd
import pyodbc

USER = "rdgp"
PWD = "P3muGP@386x"
SERVER = r"IBMSQLN1\DynamicsChile"
DB = "GPCPR"

def enrich_query_mapping_with_original_types():
    # Configuración de conexión a SQL Server
    server = SERVER
    database = DB
    username = USER
    password = PWD
    
    connection_string = f'DRIVER={{SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}'
    
    try:
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        print("🔍 Enriqueciendo mapeo de columnas con tipos originales...")
        
        # Primero, obtener el esquema completo directamente desde SQL Server
        # para tener el DATA_TYPE original
        tablas_encontradas = [
            'movGC_vtDocumentoVtaCab',
            'movGC_vtDocumentoVtaDet', 
            'movGC_DocumentoxDistribucion',
            'maeGC_cfEstado',
            'maeGC_cfTipoDocumento',
            'maeGC_cfConcepto',
            'maeGC_Producto',
            'maeGC_ProductoEquiv',
            'maeGC_Marca',
            'RM00101',
            'RM00201'
        ]
        
        # Obtener metadatos completos con DATA_TYPE original
        metadatos_completos = {}
        
        for tabla in tablas_encontradas:
            print(f"📊 Obteniendo metadatos de: {tabla}")
            
            cursor.execute("""
            SELECT 
                TABLE_NAME as tabla,
                COLUMN_NAME as columna,
                DATA_TYPE as tipo_dato_base,
                ISNULL(CAST(CHARACTER_MAXIMUM_LENGTH AS VARCHAR(20)), '') as longitud,
                ISNULL(CAST(NUMERIC_PRECISION AS VARCHAR(20)), '') as precision,
                ISNULL(CAST(NUMERIC_SCALE AS VARCHAR(20)), '') as escala,
                IS_NULLABLE as nullable,
                ORDINAL_POSITION as posicion
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = ?
            ORDER BY ORDINAL_POSITION
            """, tabla)
            
            columnas = cursor.fetchall()
            
            for col in columnas:
                clave = f"{col.tabla}.{col.columna}"
                metadatos_completos[clave] = {
                    'tipo_dato_base': col.tipo_dato_base,
                    'longitud': col.longitud,
                    'precision': col.precision,
                    'escala': col.escala,
                    'nullable': col.nullable,
                    'posicion': col.posicion
                }
        
        print(f"✅ Metadatos obtenidos: {len(metadatos_completos)} columnas")
        
        # Mapeo de columnas de la query a las tablas origen
        mapeo_query = [
            # Columnas de movGC_vtDocumentoVtaCab
            {'columna_query': 'Rebate', 'columna_origen': 'eRebate', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Rebate Fact.', 'columna_origen': 'eRebateFacturado', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Estado Anulado', 'columna_origen': 'eDocumentoVtaCab', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Codigo', 'columna_origen': 'cDireccion', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Direccion', 'columna_origen': 'dDireccion', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Serie', 'columna_origen': 'cSerie', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Correlativo', 'columna_origen': 'cCorrelativo', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Numero Cliente', 'columna_origen': 'cCliente', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Nombre Cliente', 'columna_origen': 'dRazonSocial', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Fecha Documento', 'columna_origen': 'fEmision', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Fecha Entrega', 'columna_origen': 'fEntregaOrden', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Doc Anulado', 'columna_origen': 'cDocumentoVtaAnulacion', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Doc Origen', 'columna_origen': 'cDocumentoVtaCabOrg', 'tabla': 'movGC_vtDocumentoVtaCab'},
            {'columna_query': 'Numero Orden', 'columna_origen': 'cOrdenCompraCliente', 'tabla': 'movGC_vtDocumentoVtaCab'},
            
            # Columnas de maeGC_cfEstado
            {'columna_query': 'Estado Documento', 'columna_origen': 'dEstado', 'tabla': 'maeGC_cfEstado'},
            
            # Columnas de maeGC_cfTipoDocumento
            {'columna_query': 'Tipo', 'columna_origen': 'dTipoDocumento', 'tabla': 'maeGC_cfTipoDocumento'},
            
            # Columnas de maeGC_cfConcepto
            {'columna_query': 'Concepto', 'columna_origen': 'dConcepto', 'tabla': 'maeGC_cfConcepto'},
            
            # Columnas de movGC_vtDocumentoVtaDet
            {'columna_query': 'Codigo Producto', 'columna_origen': 'cProducto', 'tabla': 'movGC_vtDocumentoVtaDet'},
            {'columna_query': 'Nombre Producto', 'columna_origen': 'dProducto', 'tabla': 'movGC_vtDocumentoVtaDet'},
            {'columna_query': 'Cantidad', 'columna_origen': 'nUnidades', 'tabla': 'movGC_vtDocumentoVtaDet'},
            {'columna_query': 'Precio Total Func', 'columna_origen': 'iSubTotAjuFun', 'tabla': 'movGC_vtDocumentoVtaDet'},
            {'columna_query': 'Costo Total', 'columna_origen': 'iTotCostoFun', 'tabla': 'movGC_vtDocumentoVtaDet'},
            {'columna_query': 'Canal Total Func', 'columna_origen': 'iTotCanalAjuFun', 'tabla': 'movGC_vtDocumentoVtaDet'},
            {'columna_query': 'Descuento Total Func', 'columna_origen': 'iTotDescAjuFun', 'tabla': 'movGC_vtDocumentoVtaDet'},
            {'columna_query': 'Costo Unitario Func', 'columna_origen': 'iCostoPrmFun', 'tabla': 'movGC_vtDocumentoVtaDet'},
            
            # Columnas de maeGC_Producto
            {'columna_query': 'Categoria', 'columna_origen': 'cCategoria', 'tabla': 'maeGC_Producto'},
            
            # Columnas de maeGC_ProductoEquiv
            {'columna_query': 'EAN', 'columna_origen': 'cProductoEquiv', 'tabla': 'maeGC_ProductoEquiv'},
            
            # Columnas de maeGC_Marca
            {'columna_query': 'Marca', 'columna_origen': 'dMarca', 'tabla': 'maeGC_Marca'},
            
            # Columnas de RM00201
            {'columna_query': 'Clase Cliente', 'columna_origen': 'CLASDSCR', 'tabla': 'RM00201'},
            
            # Columnas de movGC_DocumentoxDistribucion
            {'columna_query': 'Cuenta Costo Ventas', 'columna_origen': 'cCuentaHomologada', 'tabla': 'movGC_DocumentoxDistribucion'},
            {'columna_query': 'Cuenta Ventas', 'columna_origen': 'cCuentaHomologada', 'tabla': 'movGC_DocumentoxDistribucion'},
            {'columna_query': 'Cuenta Descuento', 'columna_origen': 'cCuentaHomologada', 'tabla': 'movGC_DocumentoxDistribucion'},
        ]
        
        # Crear el mapeo enriquecido con tipos originales
        datos_enriquecidos = []
        columnas_no_encontradas = []
        
        for item in mapeo_query:
            clave = f"{item['tabla']}.{item['columna_origen']}"
            
            if clave in metadatos_completos:
                meta = metadatos_completos[clave]
                
                # Construir tipo completo para SQL Server
                tipo_completo_sql = meta['tipo_dato_base']
                if meta['tipo_dato_base'] in ['varchar', 'char', 'nvarchar', 'nchar']:
                    if meta['longitud'] == '-1':
                        tipo_completo_sql = f"{meta['tipo_dato_base']}(MAX)"
                    else:
                        tipo_completo_sql = f"{meta['tipo_dato_base']}({meta['longitud']})"
                elif meta['tipo_dato_base'] in ['decimal', 'numeric']:
                    tipo_completo_sql = f"{meta['tipo_dato_base']}({meta['precision']},{meta['escala']})"
                
                # Mapear a tipo Snowflake
                tipo_snowflake = map_to_snowflake_type(meta['tipo_dato_base'], meta['precision'], meta['escala'])
                
                # Agregar expresión de la query
                expresion = get_expression_from_query(item['columna_query'])
                
                datos_enriquecidos.append({
                    # Información de la query
                    'columna_query': item['columna_query'],
                    'expresion_en_query': expresion,
                    
                    # Información del origen
                    'tabla_origen': item['tabla'],
                    'columna_origen': item['columna_origen'],
                    'posicion_en_tabla': meta['posicion'],
                    
                    # Tipos de datos SQL Server ORIGINALES
                    'tipo_dato_base_sql_server': meta['tipo_dato_base'],  # <- NUEVO: tipo base
                    'tipo_completo_sql_server': tipo_completo_sql,        # <- tipo con longitud/precision
                    'nullable_sql_server': meta['nullable'],
                    'longitud_sql_server': meta['longitud'],
                    'precision_sql_server': meta['precision'],
                    'escala_sql_server': meta['escala'],
                    
                    # Tipo Snowflake
                    'tipo_snowflake': tipo_snowflake,
                    
                    # Flags adicionales
                    'encontrado_en_esquema': 'SI'
                })
            else:
                columnas_no_encontradas.append(clave)
                
                # Incluir igualmente con datos inferidos
                expresion = get_expression_from_query(item['columna_query'])
                tipo_inferido = infer_type_from_expression(expresion)
                
                datos_enriquecidos.append({
                    # Información de la query
                    'columna_query': item['columna_query'],
                    'expresion_en_query': expresion,
                    
                    # Información del origen
                    'tabla_origen': item['tabla'],
                    'columna_origen': item['columna_origen'],
                    'posicion_en_tabla': 'N/A',
                    
                    # Tipos de datos SQL Server
                    'tipo_dato_base_sql_server': 'NO_ENCONTRADO',
                    'tipo_completo_sql_server': 'NO_ENCONTRADO',
                    'nullable_sql_server': 'YES',
                    'longitud_sql_server': '',
                    'precision_sql_server': '',
                    'escala_sql_server': '',
                    
                    # Tipo Snowflake
                    'tipo_snowflake': tipo_inferido,
                    
                    # Flags adicionales
                    'encontrado_en_esquema': 'NO'
                })
        
        # Crear DataFrame enriquecido
        df_enriquecido = pd.DataFrame(datos_enriquecidos)
        
        # Reordenar columnas para mejor organización
        column_order = [
            # Información de la query
            'columna_query', 'expresion_en_query',
            
            # Información del origen
            'tabla_origen', 'columna_origen', 'posicion_en_tabla', 'encontrado_en_esquema',
            
            # Tipos SQL Server ORIGINALES
            'tipo_dato_base_sql_server', 'tipo_completo_sql_server', 'nullable_sql_server', 
            'longitud_sql_server', 'precision_sql_server', 'escala_sql_server',
            
            # Tipo Snowflake
            'tipo_snowflake'
        ]
        
        df_enriquecido = df_enriquecido[column_order]
        
        # Guardar CSV enriquecido
        df_enriquecido.to_csv('mapeo_columnas_query_con_tipos_originales.csv', index=False, encoding='utf-8')
        print("✅ Archivo 'mapeo_columnas_query_con_tipos_originales.csv' generado exitosamente")
        
        # Mostrar resumen
        print(f"\n📊 RESUMEN DEL MAPEO CON TIPOS ORIGINALES:")
        print(f"🎯 Total columnas de query: {len(df_enriquecido)}")
        print(f"✅ Columnas encontradas en esquema: {len(df_enriquecido[df_enriquecido['encontrado_en_esquema'] == 'SI'])}")
        print(f"❌ Columnas NO encontradas: {len(df_enriquecido[df_enriquecido['encontrado_en_esquema'] == 'NO'])}")
        
        if columnas_no_encontradas:
            print(f"\n🔍 Columnas no encontradas en el esquema:")
            for col in columnas_no_encontradas:
                print(f"   - {col}")
        
        # Mostrar distribución de tipos BASE
        print(f"\n🗂️ Distribución de tipos BASE SQL Server:")
        print(df_enriquecido['tipo_dato_base_sql_server'].value_counts())
        
        print(f"\n❄️ Distribución de tipos Snowflake:")
        print(df_enriquecido['tipo_snowflake'].value_counts())
        
        # Mostrar ejemplo de datos con tipos originales
        print(f"\n📋 EJEMPLO CON TIPOS ORIGINALES:")
        ejemplo = df_enriquecido.head(8)[['columna_query', 'columna_origen', 'tipo_dato_base_sql_server', 'tipo_completo_sql_server', 'tipo_snowflake']]
        print(ejemplo.to_string(index=False))
        
        cursor.close()
        conn.close()
        
        return df_enriquecido
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None

def get_expression_from_query(columna_query):
    """Devuelve la expresión SQL de la query original para cada columna"""
    expresiones = {
        'Rebate': "CASE WHEN A.eRebate = 1 THEN 'SI' ELSE 'NO' END",
        'Rebate Fact.': "CASE WHEN ISNULL(A.eRebateFacturado, 0) = 1 THEN 'SI' ELSE 'NO' END", 
        'Estado Documento': "B.dEstado",
        'Estado Anulado': "CASE WHEN A.eDocumentoVtaCab = 'ANL' THEN 'SI' ELSE 'NO' END",
        'Tipo': "RTRIM(C.dTipoDocumento)",
        'Concepto': "RTRIM(G.dConcepto)",
        'Codigo': "RTRIM(A.cDireccion)",
        'Direccion': "RTRIM(A.dDireccion)",
        'Serie': "RTRIM(A.cSerie)", 
        'Correlativo': "RTRIM(A.cCorrelativo)",
        'Marca': "RTRIM(O.dMarca)",
        'EAN': "RTRIM(X.EAN)",
        'Codigo Producto': "RTRIM(D.cProducto)",
        'Nombre Producto': "RTRIM(D.dProducto)",
        'Categoria': "ISNULL(NULLIF(N.cCategoria,'NIN'),'')",
        'Numero Cliente': "RTRIM(A.cCliente)",
        'Nombre Cliente': "A.dRazonSocial",
        'Clase Cliente': "ISNULL(RTRIM(F.CLASDSCR),'')",
        'Fecha Documento': "A.fEmision",
        'Fecha Entrega': "A.fEntregaOrden",
        'Cuenta Costo Ventas': "ISNULL(H.cCuentaHomologada, H2.cCuentaHomologada)",
        'Cuenta Ventas': "ISNULL(I.cCuentaHomologada, I2.cCuentaHomologada)", 
        'Cuenta Descuento': "ISNULL(J.cCuentaHomologada, J2.cCuentaHomologada)",
        'Cantidad': "CASE WHEN A.eRebate = 1 THEN 0 WHEN A.cTipoDocumento = 'DV' THEN D.nUnidades * -1 ELSE D.nUnidades END",
        'Precio Total Func': "CASE WHEN A.cTipoDocumento = 'DV' THEN D.iSubTotAjuFun * -1 ELSE D.iSubTotAjuFun END",
        'Costo Total': "CASE WHEN A.cTipoDocumento = 'DV' THEN D.iTotCostoFun * -1 ELSE D.iTotCostoFun END",
        'Canal Total Func': "CASE WHEN A.cTipoDocumento = 'DV' THEN D.iTotCanalAjuFun * -1 ELSE D.iTotCanalAjuFun END",
        'Descuento Total Func': "CASE WHEN A.cTipoDocumento = 'DV' THEN D.iTotDescAjuFun * -1 ELSE D.iTotDescAjuFun END",
        'Costo Unitario Func': "D.iCostoPrmFun",
        'Doc Anulado': "ISNULL(A.cDocumentoVtaAnulacion,'')",
        'Doc Origen': "CASE WHEN RTRIM(LTRIM(A.cTipoDocumentoOrg)) = 'OV' THEN LTRIM(RTRIM(ISNULL(A.cDocumentoVtaCabOrg,''))) WHEN A.cTipoDocumento = 'DV' THEN RTRIM(LTRIM(D.cDocumentoVtaCabOrg)) ELSE '' END",
        'Numero Orden': "RTRIM(LTRIM(A.cOrdenCompraCliente))"
    }
    return expresiones.get(columna_query, 'N/A')

def infer_type_from_expression(expression):
    """Infiere el tipo de Snowflake basado en la expresión SQL"""
    expression_upper = expression.upper()
    
    if 'CASE WHEN' in expression_upper and ("'SI'" in expression_upper or "'NO'" in expression_upper):
        return 'STRING'
    elif 'RTRIM(' in expression_upper or 'ISNULL(' in expression_upper or "''" in expression:
        return 'STRING'
    elif 'A.FEMISION' in expression_upper or 'A.FENTREGAORDEN' in expression_upper:
        return 'TIMESTAMP_NTZ'
    elif any(op in expression_upper for op in [' * -1', 'D.NUNIDADES', 'D.ISUBTOTAJUFUN', 'D.ITOTCOSTOFUN']):
        return 'NUMBER(18,4)'
    else:
        return 'STRING'

def map_to_snowflake_type(sql_type, precision, scale):
    """Mapea tipos de SQL Server a Snowflake"""
    if sql_type is None or sql_type == 'NO_ENCONTRADO':
        return 'STRING'
        
    sql_type = sql_type.lower()
    
    if sql_type in ['varchar', 'char', 'nvarchar', 'nchar', 'text']:
        return 'STRING'
    elif sql_type in ['int', 'smallint', 'tinyint', 'bigint']:
        return 'NUMBER(38,0)'
    elif sql_type in ['decimal', 'numeric']:
        if precision and scale:
            return f'NUMBER({precision},{scale})'
        else:
            return 'NUMBER(18,4)'
    elif sql_type in ['float', 'real']:
        return 'FLOAT'
    elif sql_type in ['datetime', 'datetime2', 'smalldatetime']:
        return 'TIMESTAMP_NTZ'
    elif sql_type == 'date':
        return 'DATE'
    elif sql_type == 'time':
        return 'TIME'
    elif sql_type == 'bit':
        return 'BOOLEAN'
    elif sql_type in ['binary', 'varbinary', 'image']:
        return 'BINARY'
    else:
        return 'STRING'

# Ejecutar el enriquecimiento con tipos originales
if __name__ == "__main__":
    df_enriquecido = enrich_query_mapping_with_original_types()
    
    if df_enriquecido is not None:
        print(f"\n🎯 MAPEO CON TIPOS ORIGINALES COMPLETADO!")
        print(f"📁 Archivo generado: 'mapeo_columnas_query_con_tipos_originales.csv'")