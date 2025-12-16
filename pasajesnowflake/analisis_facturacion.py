"""
Análisis de comparación entre datos de Base Sellin Fcst y tablas de Facturación por país.

Compara cantidades facturadas por producto (EAN), mes y año entre:
- Base_Sellin_Fcst_xxx (datos esperados/forecast)
- FACTURACION_xxx (datos reales ERP)

Para años >= 2023.
"""

import os
import snowflake.connector
import polars as pl
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# Configuración de países
PAISES = {
    'CHILE': {
        'forecast_table': 'Base_Sellin_Fcst_Chile',
        'erp_table': 'FACTURACION_CHILE',
        'erp_schema': '_ERP_CHI',
        'forecast_schema': '_SQL_CHI'
    },
    'PERU': {
        'forecast_table': 'Base_Sellin_Fcst_Peru',
        'erp_table': 'FACTURACION_PERU',
        'erp_schema': '_ERP_PER',
        'forecast_schema': '_SQL_CHI'
    },
    'ECUADOR': {
        'forecast_table': 'Base_Sellin_Fcst_Ecuador',
        'erp_table': 'FACTURACION_ECUADOR',
        'erp_schema': '_ERP_ECU',
        'forecast_schema': '_SQL_CHI'
    },
    'COLOMBIA': {
        'forecast_table': 'Base_Sellin_Fcst_Colombia',
        'erp_table': 'FACTURACION_COLOMBIA',
        'erp_schema': '_ERP_COL',
        'forecast_schema': '_SQL_CHI'
    }
}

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


def extraer_datos_forecast(conn, pais_config):
    """
    Extrae datos agregados de la tabla Base_Sellin_Fcst_xxx
    
    Agrupa por EAN, DESCRIPCION, NUM_MES, ANIO y suma CANTIDAD
    Filtra ANIO >= 2023
    """
    query = f"""
    SELECT 
        EAN,
        DESCRIPCION,
        NUM_MES,
        ANIO,
        SUM(CANTIDAD) AS CANTIDAD_FORECAST
    FROM "DEV_LND"."{pais_config['forecast_schema']}"."{pais_config['forecast_table']}"
    WHERE ANIO >= 2023
    GROUP BY EAN, DESCRIPCION, NUM_MES, ANIO
    ORDER BY ANIO, NUM_MES, EAN
    """
    
    print(f"  Ejecutando query forecast...")
    cur = conn.cursor()
    cur.execute(query)
    
    # Convertir a Polars DataFrame
    columns = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    cur.close()
    
    df = pl.DataFrame(rows, schema=columns, orient='row')
    print(f"  ✓ Forecast: {len(df):,} registros")
    return df


def extraer_datos_erp(conn, pais_config):
    """
    Extrae datos agregados de la tabla FACTURACION_xxx
    
    Extrae NUM_MES y ANIO de FEC_FECHA_DOCUMENTO (formato YYYY-MM-DD)
    Agrupa por EAN, DESCRIPCION, NUM_MES, ANIO y suma ID_CANTIDAD
    Filtra ANIO >= 2023
    """
    query = f"""
    SELECT 
        CAST(EAN AS INTEGER) AS EAN,
        DESC_NOMBRE_PRODUCTO AS DESCRIPCION,
        MONTH(TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) AS NUM_MES,
        YEAR(TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) AS ANIO,
        SUM(ID_CANTIDAD) AS CANTIDAD_ERP
    FROM "DEV_LND"."{pais_config['erp_schema']}"."{pais_config['erp_table']}"
    WHERE YEAR(TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) >= 2023
        AND EAN IS NOT NULL
        AND TRY_CAST(EAN AS INTEGER) IS NOT NULL
    GROUP BY EAN, DESC_NOMBRE_PRODUCTO, NUM_MES, ANIO
    ORDER BY ANIO, NUM_MES, EAN
    """
    
    print(f"  Ejecutando query ERP...")
    cur = conn.cursor()
    cur.execute(query)
    
    # Convertir a Polars DataFrame
    columns = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    cur.close()
    
    df = pl.DataFrame(rows, schema=columns, orient='row')
    print(f"  ✓ ERP: {len(df):,} registros")
    return df


def comparar_datasets(df_forecast, df_erp, pais):
    """
    Compara los dos datasets y genera reporte de diferencias
    
    Join por EAN, NUM_MES, ANIO
    Calcula diferencias y porcentaje de variación
    """
    print(f"  Realizando comparación...")
    
    # Full outer join por EAN, NUM_MES, ANIO
    df_comparacion = df_forecast.join(
        df_erp,
        on=['EAN', 'NUM_MES', 'ANIO'],
        how='full',
        suffix='_ERP'
    )
    
    # Rellenar nulos con 0 para cantidades
    df_comparacion = df_comparacion.with_columns([
        pl.col('CANTIDAD_FORECAST').fill_null(0),
        pl.col('CANTIDAD_ERP').fill_null(0)
    ])
    
    # Calcular diferencias
    df_comparacion = df_comparacion.with_columns([
        (pl.col('CANTIDAD_ERP') - pl.col('CANTIDAD_FORECAST')).alias('DIFERENCIA'),
        (
            pl.when(pl.col('CANTIDAD_FORECAST') != 0)
            .then(
                ((pl.col('CANTIDAD_ERP') - pl.col('CANTIDAD_FORECAST')) / pl.col('CANTIDAD_FORECAST') * 100)
            )
            .otherwise(None)
        ).alias('DIFERENCIA_PCT')
    ])
    
    # Consolidar DESCRIPCION (tomar la que no sea nula)
    df_comparacion = df_comparacion.with_columns([
        pl.when(pl.col('DESCRIPCION').is_not_null())
        .then(pl.col('DESCRIPCION'))
        .otherwise(pl.col('DESCRIPCION_ERP'))
        .alias('DESCRIPCION_FINAL')
    ])
    
    # Seleccionar columnas finales
    df_comparacion = df_comparacion.select([
        'PAIS' if 'PAIS' in df_comparacion.columns else pl.lit(pais).alias('PAIS'),
        'EAN',
        'DESCRIPCION_FINAL',
        'NUM_MES',
        'ANIO',
        'CANTIDAD_FORECAST',
        'CANTIDAD_ERP',
        'DIFERENCIA',
        'DIFERENCIA_PCT'
    ])
    
    # Añadir columna PAIS si no existe
    if 'PAIS' not in df_comparacion.columns:
        df_comparacion = df_comparacion.with_columns([
            pl.lit(pais).alias('PAIS')
        ])
    
    # Ordenar por diferencia absoluta (mayor a menor)
    df_comparacion = df_comparacion.sort('DIFERENCIA', descending=True)
    
    print(f"  ✓ Comparación completada: {len(df_comparacion):,} registros")
    return df_comparacion


def generar_resumen(df_comparacion, pais):
    """
    Genera métricas de resumen de la comparación
    """
    total_registros = len(df_comparacion)
    
    # Registros solo en forecast
    solo_forecast = df_comparacion.filter(
        (pl.col('CANTIDAD_FORECAST') > 0) & (pl.col('CANTIDAD_ERP') == 0)
    ).height
    
    # Registros solo en ERP
    solo_erp = df_comparacion.filter(
        (pl.col('CANTIDAD_FORECAST') == 0) & (pl.col('CANTIDAD_ERP') > 0)
    ).height
    
    # Registros en ambos
    en_ambos = df_comparacion.filter(
        (pl.col('CANTIDAD_FORECAST') > 0) & (pl.col('CANTIDAD_ERP') > 0)
    ).height
    
    # Registros con diferencia
    con_diferencia = df_comparacion.filter(
        pl.col('DIFERENCIA') != 0
    ).height
    
    # Totales
    total_forecast = df_comparacion.select(pl.sum('CANTIDAD_FORECAST')).item()
    total_erp = df_comparacion.select(pl.sum('CANTIDAD_ERP')).item()
    diferencia_total = total_erp - total_forecast
    
    resumen = {
        'PAIS': pais,
        'TOTAL_REGISTROS': total_registros,
        'SOLO_FORECAST': solo_forecast,
        'SOLO_ERP': solo_erp,
        'EN_AMBOS': en_ambos,
        'CON_DIFERENCIA': con_diferencia,
        'TOTAL_CANTIDAD_FORECAST': total_forecast,
        'TOTAL_CANTIDAD_ERP': total_erp,
        'DIFERENCIA_TOTAL': diferencia_total,
        'DIFERENCIA_PCT': (diferencia_total / total_forecast * 100) if total_forecast != 0 else None
    }
    
    return resumen


def analizar_pais(conn, pais, pais_config):
    """
    Ejecuta análisis completo para un país
    """
    print(f"\n{'='*80}")
    print(f"Analizando: {pais}")
    print(f"{'='*80}")
    
    # Extraer datos
    df_forecast = extraer_datos_forecast(conn, pais_config)
    df_erp = extraer_datos_erp(conn, pais_config)
    
    # Comparar
    df_comparacion = comparar_datasets(df_forecast, df_erp, pais)
    
    # Resumen
    resumen = generar_resumen(df_comparacion, pais)
    
    # Guardar CSV con detalles
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archivo_detalle = f"comparacion_{pais}_{timestamp}.csv"
    df_comparacion.write_csv(archivo_detalle)
    print(f"  ✓ Detalle guardado: {archivo_detalle}")
    
    return df_comparacion, resumen


def main():
    """
    Función principal - analiza todos los países
    """
    print(f"\n{'='*80}")
    print(f"ANÁLISIS DE FACTURACIÓN: Base Sellin Fcst vs ERP")
    print(f"Años >= 2023")
    print(f"{'='*80}")
    
    conn = get_snowflake_connection()
    print("✓ Conectado a Snowflake")
    
    resultados = []
    resumenes = []
    
    for pais, config in PAISES.items():
        try:
            df_comp, resumen = analizar_pais(conn, pais, config)
            resultados.append(df_comp)
            resumenes.append(resumen)
        except Exception as e:
            print(f"✗ Error analizando {pais}: {e}")
            import traceback
            traceback.print_exc()
    
    conn.close()
    
    # Generar reporte consolidado
    if resumenes:
        df_resumen = pl.DataFrame(resumenes)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archivo_resumen = f"resumen_comparacion_{timestamp}.csv"
        df_resumen.write_csv(archivo_resumen)
        
        print(f"\n{'='*80}")
        print(f"RESUMEN CONSOLIDADO")
        print(f"{'='*80}")
        print(df_resumen)
        print(f"\n✓ Resumen guardado: {archivo_resumen}")
    
    # Consolidar todas las comparaciones
    if resultados:
        # Homogeneizar tipos antes de concatenar
        resultados_normalizados = []
        for df in resultados:
            df_norm = df.with_columns([
                pl.col('EAN').cast(pl.Int64),
                pl.col('NUM_MES').cast(pl.Int64),
                pl.col('ANIO').cast(pl.Int64),
                pl.col('CANTIDAD_FORECAST').cast(pl.Float64),
                pl.col('CANTIDAD_ERP').cast(pl.Float64),
                pl.col('DIFERENCIA').cast(pl.Float64),
                pl.col('DIFERENCIA_PCT').cast(pl.Float64)
            ])
            resultados_normalizados.append(df_norm)
        
        df_consolidado = pl.concat(resultados_normalizados)
        archivo_consolidado = f"comparacion_consolidada_{timestamp}.csv"
        df_consolidado.write_csv(archivo_consolidado)
        print(f"✓ Comparación consolidada guardada: {archivo_consolidado}")
    
    print(f"\n{'='*80}")
    print(f"✅ ANÁLISIS COMPLETADO")
    print(f"{'='*80}\n")


if __name__ == '__main__':
    main()
