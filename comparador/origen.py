import pandas as pd
import pyodbc

USER = "rdgp"
PWD = "P3muGP@386x"
SERVER = r"IBMSQLN1\DynamicsChile"
DB = "GPCPR"

def analyze_final_query_columns():
    # Configuración de conexión a SQL Server
    server = SERVER
    database = DB
    username = USER
    password = PWD
    
    connection_string = f'DRIVER={{SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}'
    
    try:
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        print("🔍 Verificando conexión y tablas...")
        
        # Primero, listar TODAS las tablas para ver los nombres exactos
        cursor.execute("""
        SELECT TABLE_NAME 
        FROM INFORMATION_SCHEMA.TABLES 
        WHERE TABLE_TYPE = 'BASE TABLE'
        AND TABLE_NAME LIKE '%movGC%' OR TABLE_NAME LIKE '%maeGC%' OR TABLE_NAME LIKE '%RM00%'
        ORDER BY TABLE_NAME
        """)
        
        todas_tablas = cursor.fetchall()
        print("📋 Tablas encontradas que coinciden con el patrón:")
        for tabla in todas_tablas:
            print(f"   - {tabla.TABLE_NAME}")
        
        # Tablas específicas que necesitamos
        tablas_objetivo = [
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
        
        print(f"\n🔎 Buscando tablas específicas...")
        tablas_encontradas = []
        
        for tabla in tablas_objetivo:
            cursor.execute("""
            SELECT COUNT(*) as existe 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_NAME = ?
            """, tabla)
            
            resultado = cursor.fetchone()
            if resultado[0] > 0:
                tablas_encontradas.append(tabla)
                print(f"   ✅ {tabla} - ENCONTRADA")
            else:
                print(f"   ❌ {tabla} - NO ENCONTRADA")
        
        # Ahora obtener las columnas de las tablas encontradas
        print(f"\n📊 Obteniendo metadatos de columnas...")
        metadatos = {}
        
        for tabla in tablas_encontradas:
            cursor.execute("""
            SELECT 
                COLUMN_NAME, 
                DATA_TYPE,
                ISNULL(CAST(CHARACTER_MAXIMUM_LENGTH AS VARCHAR(20)), '') as longitud,
                ISNULL(CAST(NUMERIC_PRECISION AS VARCHAR(20)), '') as precision,
                ISNULL(CAST(NUMERIC_SCALE AS VARCHAR(20)), '') as escala,
                IS_NULLABLE as nullable
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = ?
            ORDER BY ORDINAL_POSITION
            """, tabla)
            
            columnas = cursor.fetchall()
            print(f"   📝 {tabla}: {len(columnas)} columnas")
            
            for col in columnas:
                clave = f"{tabla}.{col.COLUMN_NAME}"
                metadatos[clave] = {
                    'tipo_dato': col.DATA_TYPE,
                    'longitud': col.longitud,
                    'precision': col.precision,
                    'escala': col.escala,
                    'nullable': col.nullable
                }
                # Mostrar columnas específicas que nos interesan
                if col.COLUMN_NAME in ['eRebate', 'eRebateFacturado', 'dEstado']:
                    print(f"      🔍 {col.COLUMN_NAME}: {col.DATA_TYPE}({col.longitud})")
        
        # Análisis DETALLADO de cada columna del SELECT final
        print(f"\n🎯 Analizando columnas del SELECT final...")
        columnas_analisis = [
            # 1. Rebate
            {
                'columna_resultado': 'Rebate',
                'tabla_origen': 'movGC_vtDocumentoVtaCab',
                'columna_origen': 'eRebate',
                'expresion': "CASE WHEN A.eRebate = 1 THEN 'SI' ELSE 'NO' END",
                'tipo_esperado': 'bit'
            },
            # 2. Rebate Fact.
            {
                'columna_resultado': 'Rebate Fact.',
                'tabla_origen': 'movGC_vtDocumentoVtaCab', 
                'columna_origen': 'eRebateFacturado',
                'expresion': "CASE WHEN ISNULL(A.eRebateFacturado, 0) = 1 THEN 'SI' ELSE 'NO' END",
                'tipo_esperado': 'bit'
            },
            # 3. Estado Documento
            {
                'columna_resultado': 'Estado Documento',
                'tabla_origen': 'maeGC_cfEstado',
                'columna_origen': 'dEstado',
                'expresion': "B.dEstado",
                'tipo_esperado': 'varchar'
            },
            # ... (el resto de las columnas se mantienen igual)
            # 4. Estado Anulado
            {
                'columna_resultado': 'Estado Anulado',
                'tabla_origen': 'movGC_vtDocumentoVtaCab',
                'columna_origen': 'eDocumentoVtaCab', 
                'expresion': "CASE WHEN A.eDocumentoVtaCab = 'ANL' THEN 'SI' ELSE 'NO' END",
                'tipo_esperado': 'varchar'
            },
            # 5. Tipo
            {
                'columna_resultado': 'Tipo',
                'tabla_origen': 'maeGC_cfTipoDocumento',
                'columna_origen': 'dTipoDocumento',
                'expresion': "RTRIM(C.dTipoDocumento)",
                'tipo_esperado': 'varchar'
            },
        ]
        
        # Construir resultado final
        datos_finales = []
        columnas_no_encontradas = []
        
        for col_info in columnas_analisis:
            clave = f"{col_info['tabla_origen']}.{col_info['columna_origen']}"
            
            if clave in metadatos:
                meta = metadatos[clave]
                print(f"   ✅ {clave} - ENCONTRADO: {meta['tipo_dato']}")
                
                # Construir tipo completo para SQL Server
                tipo_completo_sql = meta['tipo_dato']
                if meta['tipo_dato'] in ['varchar', 'char', 'nvarchar', 'nchar']:
                    if meta['longitud'] == '-1':
                        tipo_completo_sql = f"{meta['tipo_dato']}(MAX)"
                    else:
                        tipo_completo_sql = f"{meta['tipo_dato']}({meta['longitud']})"
                elif meta['tipo_dato'] in ['decimal', 'numeric']:
                    tipo_completo_sql = f"{meta['tipo_dato']}({meta['precision']},{meta['escala']})"
                
                # Mapear a tipo Snowflake
                tipo_snowflake = map_to_snowflake_type(meta['tipo_dato'], meta['precision'], meta['escala'])
                
                datos_finales.append({
                    'columna_resultado': col_info['columna_resultado'],
                    'tabla_origen': col_info['tabla_origen'],
                    'columna_origen': col_info['columna_origen'],
                    'tipo_sql_server': tipo_completo_sql,
                    'tipo_snowflake': tipo_snowflake,
                    'nullable': meta['nullable'],
                    'longitud': meta['longitud'],
                    'precision': meta['precision'],
                    'escala': meta['escala'],
                    'expresion_en_query': col_info['expresion']
                })
            else:
                columnas_no_encontradas.append(clave)
                print(f"   ❌ {clave} - NO ENCONTRADO")
                # Incluir la columna igualmente con tipo inferido
                tipo_inferido = infer_type_from_expression(col_info['expresion'], col_info['tipo_esperado'])
                datos_finales.append({
                    'columna_resultado': col_info['columna_resultado'],
                    'tabla_origen': col_info['tabla_origen'],
                    'columna_origen': col_info['columna_origen'],
                    'tipo_sql_server': f"NO_ENCONTRADO ({col_info['tipo_esperado']})",
                    'tipo_snowflake': tipo_inferido,
                    'nullable': 'YES',
                    'longitud': '',
                    'precision': '',
                    'escala': '',
                    'expresion_en_query': col_info['expresion']
                })
        
        # Crear DataFrame y guardar CSV
        df_resultado = pd.DataFrame(datos_finales)
        
        # Reordenar columnas para mejor visualización
        column_order = ['columna_resultado', 'tipo_sql_server', 'tipo_snowflake', 'tabla_origen', 
                       'columna_origen', 'nullable', 'longitud', 'precision', 'escala', 'expresion_en_query']
        df_resultado = df_resultado[column_order]
        
        df_resultado.to_csv('tipos_datos_query_completa.csv', index=False, encoding='utf-8')
        print("✅ Archivo 'tipos_datos_query_completa.csv' generado exitosamente")
        
        # Mostrar resumen
        print(f"\n📊 RESUMEN FINAL:")
        print(f"✅ Columnas analizadas: {len(datos_finales)}")
        print(f"❌ Columnas no encontradas en BD: {len(columnas_no_encontradas)}")
        
        if columnas_no_encontradas:
            print(f"\n🔍 Columnas no encontradas:")
            for col in columnas_no_encontradas:
                print(f"   - {col}")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def map_to_snowflake_type(sql_type, precision, scale):
    """Mapea tipos de SQL Server a Snowflake"""
    if sql_type is None:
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

def infer_type_from_expression(expression, tipo_esperado):
    """Infiere el tipo de Snowflake basado en la expresión SQL"""
    expression_upper = expression.upper()
    
    if 'CASE WHEN' in expression_upper and ("'SI'" in expression_upper or "'NO'" in expression_upper):
        return 'STRING'
    elif 'RTRIM(' in expression_upper or 'ISNULL(' in expression_upper or "''" in expression:
        return 'STRING'
    elif 'A.FEMISION' in expression_upper or 'A.FENTREGAORDEN' in expression_upper:
        return 'TIMESTAMP_NTZ'
    elif any(op in expression_upper for op in [' * -1', ' * -1', 'D.NUNIDADES', 'D.ISUBTOTAJUFUN']):
        return 'NUMBER(18,4)'
    elif tipo_esperado == 'decimal':
        return 'NUMBER(18,4)'
    elif tipo_esperado == 'bit':
        return 'BOOLEAN'
    elif tipo_esperado == 'datetime':
        return 'TIMESTAMP_NTZ'
    else:
        return 'STRING'

# Ejecutar el análisis completo
if __name__ == "__main__":
    analyze_final_query_columns()