import pandas as pd
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

def obtener_cantidad_filas_tablas():
    try:
        # 🔒 Credenciales de conexión
        username = "rdgp"
        password = "P3muGP@386x"
        server = r"IBMSQLN1\DynamicsChile"
        database = "GPCPR"

        # Codificamos la contraseña para que sea segura en una URI
        encoded_password = quote_plus(password)

        # Cadena de conexión
        connection_string = (
            f"mssql+pyodbc://{username}:{encoded_password}@{server}/{database}"
            "?driver=ODBC+Driver+11+for+SQL+Server"
        )

        # Crear engine de SQLAlchemy
        engine = create_engine(connection_string)
        
        # Conectar a la base de datos
        with engine.connect() as conn:
            # Consulta para obtener todas las tablas de la base de datos
            query_tablas = """
            SELECT TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_TYPE = 'BASE TABLE'
            """
            
            # Ejecutar consulta y obtener nombres de tablas
            resultado_tablas = conn.execute(text(query_tablas))
            nombres_tablas = [row[0] for row in resultado_tablas]
            
            print(f"Se encontraron {len(nombres_tablas)} tablas en la base de datos")
            
            # Lista para almacenar resultados
            resultados = []
            
            # Para cada tabla, obtener la cantidad de filas
            for tabla in nombres_tablas:
                try:
                    # Consulta para contar filas
                    query_conteo = f"SELECT COUNT(*) FROM [{tabla}]"
                    resultado_conteo = conn.execute(text(query_conteo))
                    cantidad_filas = resultado_conteo.scalar()
                    
                    resultados.append({
                        'nombre_tabla': tabla,
                        'cantidad': cantidad_filas
                    })
                    
                    print(f"Tabla: {tabla} - Filas: {cantidad_filas:,}")
                    
                except Exception as e:
                    print(f"Error al contar filas en tabla {tabla}: {str(e)}")
                    # Si hay error, registrar con cantidad -1
                    resultados.append({
                        'nombre_tabla': tabla,
                        'cantidad': -1
                    })
            
            # Crear DataFrame con los resultados
            df_resultados = pd.DataFrame(resultados)
            
            # Guardar en archivo CSV
            nombre_archivo = f"conteo_filas_tablas_{database}.csv"
            df_resultados.to_csv(nombre_archivo, index=False, encoding='utf-8')
            
            print(f"\n✅ Resultados guardados en: {nombre_archivo}")
            print(f"📊 Total de tablas procesadas: {len(resultados)}")
            
            return df_resultados
            
    except Exception as e:
        print(f"❌ Error general: {str(e)}")
        return None

# Versión alternativa más rápida usando una sola consulta (si la base de datos es muy grande)
def obtener_cantidad_filas_rapido():
    try:
        # 🔒 Credenciales de conexión
        username = "rdgp"
        password = "P3muGP@386x"
        server = r"IBMSQLN1\DynamicsChile"
        database = "GPCPR"

        # Codificamos la contraseña
        encoded_password = quote_plus(password)

        # Cadena de conexión
        connection_string = (
            f"mssql+pyodbc://{username}:{encoded_password}@{server}/{database}"
            "?driver=ODBC+Driver+11+for+SQL+Server"
        )

        # Crear engine
        engine = create_engine(connection_string)
        
        with engine.connect() as conn:
            # Consulta única que obtiene el conteo de todas las tablas
            query_completa = """
            SELECT 
                t.name AS nombre_tabla,
                p.rows AS cantidad
            FROM 
                sys.tables t
            INNER JOIN 
                sys.partitions p ON t.object_id = p.object_id
            WHERE 
                p.index_id IN (0, 1)  -- Heap or clustered index
                AND t.type_desc = 'USER_TABLE'
            ORDER BY 
                t.name
            """
            
            # Ejecutar consulta y obtener resultados directamente en DataFrame
            df_resultados = pd.read_sql(text(query_completa), conn)
            
            # Guardar en CSV
            nombre_archivo = f"conteo_filas_tablas_rapido_{database}.csv"
            df_resultados.to_csv(nombre_archivo, index=False, encoding='utf-8')
            
            print(f"✅ Resultados rápidos guardados en: {nombre_archivo}")
            print(f"📊 Total de tablas: {len(df_resultados)}")
            print(f"📈 Total de filas en todas las tablas: {df_resultados['cantidad'].sum():,}")
            
            return df_resultados
            
    except Exception as e:
        print(f"❌ Error en método rápido: {str(e)}")
        return None

if __name__ == "__main__":
    print("🚀 Iniciando conteo de filas por tabla...")
    
    # Usar el método rápido (recomendado para bases de datos grandes)
    resultados = obtener_cantidad_filas_rapido()
    
    # Si el método rápido falla, usar el método tradicional
    if resultados is None:
        print("\n🔄 Intentando con método tradicional...")
        resultados = obtener_cantidad_filas_tablas()
    
    if resultados is not None:
        print("\n📋 Resumen:")
        print(resultados.head(10))  # Mostrar primeras 10 tablas
        print(f"\n📊 Estadísticas:")
        print(f"   - Tablas con 0 filas: {(resultados['cantidad'] == 0).sum()}")
        print(f"   - Tablas con más de 1M filas: {(resultados['cantidad'] > 1000000).sum()}")
        print(f"   - Tabla con más filas: {resultados.loc[resultados['cantidad'].idxmax(), 'nombre_tabla']} ({resultados['cantidad'].max():,} filas)")