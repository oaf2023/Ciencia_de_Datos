import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime
from urllib.parse import quote_plus
import polars as pl
import streamlit as st

def ejecutar_reporte_ventas_macros_sqlalchemy(fecha_desde, fecha_hasta):
    """
    Versión usando SQLAlchemy (más robusta)
    """
    
    # Configuración de conexión
    server = r"IBMSQLN1\DynamicsChile"
    database = 'GPCPR'
    username = "rdgp"
    #password = 'tu_password'
    password = "P3muGP@386x"  
    #server = r"IBMSQLN1\DynamicsChile"
    #database = "GPCPR"
    encoded_password = quote_plus(password)
    
    try:
        # Crear engine de SQLAlchemy
        connection_string = f'mssql+pyodbc://{username}:{encoded_password}@{server}/{database}?driver=SQL+Server'
        engine = create_engine(connection_string)
        
        # Ejecutar stored procedure
        sql = text("EXEC [dbo].[uspGC_RptReporteUnicoDeVentasMACROS] @fDesde = :fdesde, @fHasta = :fhasta")
        
        with engine.connect() as conn:
            df = pd.read_sql_query(sql, conn, params={'fdesde': fecha_desde, 'fhasta': fecha_hasta})
            
        
        return df
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return None
    


def ejecutar_reporte_ventas_macros_sqlalchemy_1(fecha_desde, fecha_hasta):
    """
    Versión usando SQLAlchemy (más robusta)
    """
    
    # Configuración de conexión
    server = r"IBMSQLN1\DynamicsChile"
    database = 'GPCPR'
    username = "rdgp"
    #password = 'tu_password'
    password = "P3muGP@386x"  
    #server = r"IBMSQLN1\DynamicsChile"
    #database = "GPCPR"
    encoded_password = quote_plus(password)
    
    try:
        # Crear engine de SQLAlchemy
        connection_string = f'mssql+pyodbc://{username}:{encoded_password}@{server}/{database}?driver=SQL+Server'
        engine = create_engine(connection_string)
        
        # Ejecutar stored procedure
        sql = text("EXEC [dbo].[uspGC_RptReporteUnicoDeVentasMACROS] @fDesde = :fdesde, @fHasta = :fhasta")
        
        with engine.connect() as conn:
            df1 = pl.read_database(query=sql, connection=conn, engine="adbc", execute_options={"parameters": [fecha_desde, fecha_hasta]})
        
        return df1
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return None


# Función para análisis adicional de los datos
def analizar_reporte_ventas(df):
    """
    Realiza análisis básico sobre el DataFrame resultante
    """
    if df is None or df.empty:
        print("No hay datos para analizar")
        return
    
    print("=== ANÁLISIS DEL REPORTE DE VENTAS ===")
    print(f"Total de registros: {len(df)}")
    print(f"Total ventas (Precio Total Func.): {df['Precio Total Func'].sum():,.2f}")
    print(f"Total costo: {df['Costo Total'].sum():,.2f}")
    print(f"Margen: {df['Precio Total Func'].sum() - df['Costo Total'].sum():,.2f}")
    
    # Top 10 productos por ventas
    top_productos = df.groupby('Código de producto').agg({
        'Precio Total Func': 'sum',
        'Cantidad': 'sum'
    }).nlargest(10, 'Precio Total Func')
    
    print("\nTop 10 productos por ventas:")
    print(top_productos)

# Uso completo
if __name__ == "__main__":
    # Parámetros
    ##fecha_desde = '2024-01-01'
    ##fecha_hasta = '2024-01-31'
    
    # Ejecutar reporte
    ##df_ventas = ejecutar_reporte_ventas_macros_sqlalchemy(fecha_desde, fecha_hasta)
    fecha_desde = '2014-01-01'
    fecha_hasta = '2025-10-31'
    df_polars = ejecutar_reporte_ventas_macros_sqlalchemy_1(fecha_desde, fecha_hasta)
    if df_polars is not None:
        print("Reporte obtenido exitosamente")
        print(f"Columnas: {list(df_polars.columns)}")
        print(f"Registros: {len(df_polars)}")
    
        # Análisis adicional
        analizar_reporte_ventas(df_polars)
        
        # Exportar a Excel
        #nombre_archivo = f"reporte_ventas_{fecha_desde}_a_{fecha_hasta}.xlsx"
        #df_ventas.to_excel(nombre_archivo, index=False)
        #print(f"\nReporte exportado a: {nombre_archivo}")

        print(df_polars)