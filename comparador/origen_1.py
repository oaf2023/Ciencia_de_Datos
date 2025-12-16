import pandas as pd
import pyodbc
import csv

# =========================
# 2) Conexión robusta (ODBC)
# =========================
USER = "rdgp"
PWD  = "P3ruGP@386x"
SERVER = r"IBMSQLN1\DynamicsPeru"
DB = "GPPER"

def get_sql_server_column_types():
    # Configuración de conexión a SQL Server
    server = SERVER
    database = DB
    username = USER
    password = PWD
    
    connection_string = f'DRIVER={{SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}'
    
    try:
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Consulta para obtener metadatos de todas las columnas relevantes
        query = """
        SELECT 
            TABLE_NAME as tabla_origen,
            COLUMN_NAME as columna_origen, 
            DATA_TYPE as tipo_dato,
            ISNULL(CAST(CHARACTER_MAXIMUM_LENGTH AS VARCHAR(20)), '') as longitud,
            ISNULL(CAST(NUMERIC_PRECISION AS VARCHAR(20)), '') as precision,
            ISNULL(CAST(NUMERIC_SCALE AS VARCHAR(20)), '') as escala,
            IS_NULLABLE as nullable
        FROM INFORMATION_SCHEMA.COLUMNS 
        WHERE TABLE_NAME IN (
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
        )
        ORDER BY TABLE_NAME, ORDINAL_POSITION
        """
        
        cursor.execute(query)
        resultados = cursor.fetchall()
        
        # Mapear columnas del resultado final a sus tablas/origenes
        mapeo_columnas = {
            'Rebate': ('movGC_vtDocumentoVtaCab', 'eRebate'),
            'Rebate Fact.': ('movGC_vtDocumentoVtaCab', 'eRebateFacturado'),
            'Estado Documento': ('maeGC_cfEstado', 'dEstado'),
            'Estado Anulado': ('movGC_vtDocumentoVtaCab', 'eDocumentoVtaCab'),
            'Tipo': ('maeGC_cfTipoDocumento', 'dTipoDocumento'),
            'Concepto': ('maeGC_cfConcepto', 'dConcepto'),
            'Codigo': ('movGC_vtDocumentoVtaCab', 'cDireccion'),
            'Direccion': ('movGC_vtDocumentoVtaCab', 'dDireccion'),
            'Serie': ('movGC_vtDocumentoVtaCab', 'cSerie'),
            'Correlativo': ('movGC_vtDocumentoVtaCab', 'cCorrelativo'),
            'Marca': ('maeGC_Marca', 'dMarca'),
            'EAN': ('maeGC_ProductoEquiv', 'cProductoEquiv'),
            'Codigo Producto': ('movGC_vtDocumentoVtaDet', 'cProducto'),
            'Nombre Producto': ('movGC_vtDocumentoVtaDet', 'dProducto'),
            'Categoria': ('maeGC_Producto', 'cCategoria'),
            'Numero Cliente': ('movGC_vtDocumentoVtaCab', 'cCliente'),
            'Nombre Cliente': ('movGC_vtDocumentoVtaCab', 'dRazonSocial'),
            'Clase Cliente': ('RM00201', 'CLASDSCR'),
            'Fecha Documento': ('movGC_vtDocumentoVtaCab', 'fEmision'),
            'Fecha Entrega': ('movGC_vtDocumentoVtaCab', 'fEntregaOrden'),
            'Cuenta Costo Ventas': ('movGC_DocumentoxDistribucion', 'cCuentaHomologada'),
            'Cuenta Ventas': ('movGC_DocumentoxDistribucion', 'cCuentaHomologada'),
            'Cuenta Descuento': ('movGC_DocumentoxDistribucion', 'cCuentaHomologada'),
            'Cantidad': ('movGC_vtDocumentoVtaDet', 'nUnidades'),
            'Precio Total Func': ('movGC_vtDocumentoVtaDet', 'iSubTotAjuFun'),
            'Costo Total': ('movGC_vtDocumentoVtaDet', 'iTotCostoFun'),
            'Canal Total Func': ('movGC_vtDocumentoVtaDet', 'iTotCanalAjuFun'),
            'Descuento Total Func': ('movGC_vtDocumentoVtaDet', 'iTotDescAjuFun'),
            'Costo Unitario Func': ('movGC_vtDocumentoVtaDet', 'iCostoPrmFun'),
            'Doc Anulado': ('movGC_vtDocumentoVtaCab', 'cDocumentoVtaAnulacion'),
            'Doc Origen': ('movGC_vtDocumentoVtaCab', 'cDocumentoVtaCabOrg'),
            'Numero Orden': ('movGC_vtDocumentoVtaCab', 'cOrdenCompraCliente')
        }
        
        # Crear diccionario con los metadatos
        metadatos = {}
        for row in resultados:
            tabla = row.tabla_origen
            columna = row.columna_origen
            clave = f"{tabla}.{columna}"
            metadatos[clave] = {
                'tipo_dato': row.tipo_dato,
                'longitud': row.longitud,
                'precision': row.precision,
                'escala': row.escala,
                'nullable': row.nullable
            }
        
        # Construir resultado final
        datos_finales = []
        for columna_final, (tabla, columna_origen) in mapeo_columnas.items():
            clave = f"{tabla}.{columna_origen}"
            if clave in metadatos:
                meta = metadatos[clave]
                tipo_completo = meta['tipo_dato']
                
                # Construir tipo completo
                if meta['tipo_dato'] in ['varchar', 'char', 'nvarchar', 'nchar']:
                    if meta['longitud'] == '-1':
                        tipo_completo = f"{meta['tipo_dato']}(MAX)"
                    else:
                        tipo_completo = f"{meta['tipo_dato']}({meta['longitud']})"
                elif meta['tipo_dato'] in ['decimal', 'numeric']:
                    tipo_completo = f"{meta['tipo_dato']}({meta['precision']},{meta['escala']})"
                
                datos_finales.append({
                    'columna_resultado': columna_final,
                    'tabla_origen': tabla,
                    'columna_origen': columna_origen,
                    'tipo_dato_sql_server': tipo_completo,
                    'nullable': meta['nullable'],
                    'precision': meta['precision'],
                    'escala': meta['escala'],
                    'longitud': meta['longitud']
                })
        
        # Crear DataFrame y guardar CSV
        df_resultado = pd.DataFrame(datos_finales)
        df_resultado.to_csv('tipos_datos_sql_server.csv', index=False, encoding='utf-8')
        print("Archivo 'tipos_datos_sql_server.csv' generado exitosamente")
        
        # Mostrar resumen
        print(f"\nSe analizaron {len(datos_finales)} columnas")
        print("\nTipos de datos encontrados:")
        print(df_resultado['tipo_dato_sql_server'].value_counts())
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")

# Ejecutar la función
get_sql_server_column_types()