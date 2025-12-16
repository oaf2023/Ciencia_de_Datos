import pandas as pd
import pyodbc

USER = "rdgp"
PWD = "P3muGP@386x"
SERVER = r"IBMSQLN1\DynamicsChile"
DB = "GPCPR"

def generate_detailed_table_schema():
    # Configuración de conexión a SQL Server
    server = SERVER
    database = DB
    username = USER
    password = PWD
    
    connection_string = f'DRIVER={{SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}'
    
    try:
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        print("🔍 Generando esquema detallado de todas las tablas...")
        
        # Lista de tablas encontradas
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
        
        # Lista para almacenar todos los datos
        todos_los_datos = []
        
        for tabla in tablas_encontradas:
            print(f"📊 Procesando tabla: {tabla}")
            
            # Obtener información detallada de las columnas
            cursor.execute("""
            SELECT 
                TABLE_NAME as tabla,
                COLUMN_NAME as columna,
                DATA_TYPE as tipo_dato,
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
                # Construir tipo completo
                tipo_completo = col.tipo_dato
                if col.tipo_dato in ['varchar', 'char', 'nvarchar', 'nchar']:
                    if col.longitud == '-1':
                        tipo_completo = f"{col.tipo_dato}(MAX)"
                    else:
                        tipo_completo = f"{col.tipo_dato}({col.longitud})"
                elif col.tipo_dato in ['decimal', 'numeric']:
                    tipo_completo = f"{col.tipo_dato}({col.precision},{col.escala})"
                
                # Mapear a tipo Snowflake
                tipo_snowflake = map_to_snowflake_type(col.tipo_dato, col.precision, col.escala)
                
                todos_los_datos.append({
                    'tabla': col.tabla,
                    'columna': col.columna,
                    'tipo_sql_server': tipo_completo,
                    'tipo_snowflake': tipo_snowflake,
                    'nullable': col.nullable,
                    'longitud': col.longitud,
                    'precision': col.precision,
                    'escala': col.escala,
                    'posicion': col.posicion
                })
        
        # Crear DataFrame
        df_esquema = pd.DataFrame(todos_los_datos)
        
        # Reordenar columnas
        column_order = ['tabla', 'columna', 'tipo_sql_server', 'tipo_snowflake', 'nullable', 
                       'longitud', 'precision', 'escala', 'posicion']
        df_esquema = df_esquema[column_order]
        
        # Guardar CSV principal
        df_esquema.to_csv('esquema_completo_tablas.csv', index=False, encoding='utf-8')
        print("✅ Archivo 'esquema_completo_tablas.csv' generado exitosamente")
        
        # También crear un archivo resumen por tabla
        resumen_tablas = []
        for tabla in tablas_encontradas:
            df_tabla = df_esquema[df_esquema['tabla'] == tabla]
            resumen_tablas.append({
                'tabla': tabla,
                'total_columnas': len(df_tabla),
                'columnas_string': len(df_tabla[df_tabla['tipo_sql_server'].str.contains('varchar|char', na=False)]),
                'columnas_numericas': len(df_tabla[df_tabla['tipo_sql_server'].str.contains('decimal|numeric|int|float', na=False)]),
                'columnas_fecha': len(df_tabla[df_tabla['tipo_sql_server'].str.contains('datetime|date|time', na=False)]),
                'columnas_bit': len(df_tabla[df_tabla['tipo_sql_server'].str.contains('bit', na=False)])
            })
        
        df_resumen = pd.DataFrame(resumen_tablas)
        df_resumen.to_csv('resumen_tablas.csv', index=False, encoding='utf-8')
        print("✅ Archivo 'resumen_tablas.csv' generado exitosamente")
        
        # Mostrar estadísticas
        print(f"\n📊 ESTADÍSTICAS GENERALES:")
        print(f"📋 Total de tablas procesadas: {len(tablas_encontradas)}")
        print(f"🔢 Total de columnas analizadas: {len(df_esquema)}")
        print(f"📝 Columnas STRING: {len(df_esquema[df_esquema['tipo_snowflake'] == 'STRING'])}")
        print(f"🔢 Columnas NUMBER: {len(df_esquema[df_esquema['tipo_snowflake'].str.startswith('NUMBER', na=False)])}")
        print(f"📅 Columnas FECHA: {len(df_esquema[df_esquema['tipo_snowflake'].str.contains('TIMESTAMP|DATE|TIME', na=False)])}")
        print(f"⚫ Columnas BOOLEAN: {len(df_esquema[df_esquema['tipo_snowflake'] == 'BOOLEAN'])}")
        
        # Mostrar las primeras filas de cada tabla
        print(f"\n🔍 PRIMERAS COLUMNAS DE CADA TABLA:")
        for tabla in tablas_encontradas:
            df_tabla = df_esquema[df_esquema['tabla'] == tabla].head(5)
            print(f"\n📖 {tabla} (primeras {len(df_tabla)} columnas):")
            for _, row in df_tabla.iterrows():
                print(f"   - {row['columna']}: {row['tipo_sql_server']} -> {row['tipo_snowflake']}")
        
        cursor.close()
        conn.close()
        
        return df_esquema
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None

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

# Función adicional para generar un CSV específico para las columnas de la query
def generate_query_columns_mapping(df_esquema):
    """Genera un mapeo específico para las columnas de la query"""
    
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
    
    # Unir con el esquema completo
    datos_mapeo = []
    for item in mapeo_query:
        clave = f"{item['tabla']}.{item['columna_origen']}"
        fila_esquema = df_esquema[
            (df_esquema['tabla'] == item['tabla']) & 
            (df_esquema['columna'] == item['columna_origen'])
        ]
        
        if not fila_esquema.empty:
            esquema = fila_esquema.iloc[0]
            datos_mapeo.append({
                'columna_query': item['columna_query'],
                'tabla_origen': item['tabla'],
                'columna_origen': item['columna_origen'],
                'tipo_sql_server': esquema['tipo_sql_server'],
                'tipo_snowflake': esquema['tipo_snowflake'],
                'nullable': esquema['nullable']
            })
        else:
            datos_mapeo.append({
                'columna_query': item['columna_query'],
                'tabla_origen': item['tabla'],
                'columna_origen': item['columna_origen'],
                'tipo_sql_server': 'NO_ENCONTRADO',
                'tipo_snowflake': 'STRING',
                'nullable': 'YES'
            })
    
    df_mapeo = pd.DataFrame(datos_mapeo)
    df_mapeo.to_csv('mapeo_columnas_query.csv', index=False, encoding='utf-8')
    print("✅ Archivo 'mapeo_columnas_query.csv' generado exitosamente")
    
    return df_mapeo

# Ejecutar el análisis completo
if __name__ == "__main__":
    df_esquema = generate_detailed_table_schema()
    
    if df_esquema is not None:
        # Generar también el mapeo específico para la query
        df_mapeo = generate_query_columns_mapping(df_esquema)
        
        print(f"\n🎯 MAPEO QUERY COMPLETADO:")
        print(f"📋 Columnas mapeadas: {len(df_mapeo)}")
        print(f"✅ Columnas encontradas: {len(df_mapeo[df_mapeo['tipo_sql_server'] != 'NO_ENCONTRADO'])}")
        print(f"❌ Columnas no encontradas: {len(df_mapeo[df_mapeo['tipo_sql_server'] == 'NO_ENCONTRADO'])}")