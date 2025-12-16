"""
Análisis de comparación detallado por producto para un mes y año específico.

Compara cantidades facturadas por producto (EAN) entre Base_Sellin_Fcst_xxx y FACTURACION_xxx
para un periodo específico (mes/año).

Uso:
    python analisis_mes_especifico.py --mes 1 --anio 2024
    python analisis_mes_especifico.py --mes 6 --anio 2023
"""

import os
import sys
import argparse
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

MESES_NOMBRES = {
    1: 'ENERO', 2: 'FEBRERO', 3: 'MARZO', 4: 'ABRIL',
    5: 'MAYO', 6: 'JUNIO', 7: 'JULIO', 8: 'AGOSTO',
    9: 'SEPTIEMBRE', 10: 'OCTUBRE', 11: 'NOVIEMBRE', 12: 'DICIEMBRE'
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


def extraer_datos_forecast(conn, pais_config, num_mes, anio):
    """
    Extrae datos de la tabla Base_Sellin_Fcst_xxx para mes/año específico
    """
    query = f"""
    SELECT 
        EAN,
        DESCRIPCION,
        NUM_MES,
        ANIO,
        SUM(CANTIDAD) AS CANTIDAD_FORECAST
    FROM "DEV_LND"."{pais_config['forecast_schema']}"."{pais_config['forecast_table']}"
    WHERE NUM_MES = {num_mes}
        AND ANIO = {anio}
    GROUP BY EAN, DESCRIPCION, NUM_MES, ANIO
    ORDER BY EAN
    """
    
    cur = conn.cursor()
    cur.execute(query)
    
    columns = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    cur.close()
    
    df = pl.DataFrame(rows, schema=columns, orient='row')
    return df


def extraer_datos_erp(conn, pais_config, num_mes, anio):
    """
    Extrae datos de la tabla FACTURACION_xxx para mes/año específico
    """
    query = f"""
    SELECT 
        CAST(EAN AS INTEGER) AS EAN,
        DESC_NOMBRE_PRODUCTO AS DESCRIPCION,
        MONTH(TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) AS NUM_MES,
        YEAR(TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) AS ANIO,
        SUM(ID_CANTIDAD) AS CANTIDAD_ERP
    FROM "DEV_LND"."{pais_config['erp_schema']}"."{pais_config['erp_table']}"
    WHERE MONTH(TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) = {num_mes}
        AND YEAR(TO_DATE(FEC_FECHA_DOCUMENTO, 'YYYY-MM-DD')) = {anio}
        AND EAN IS NOT NULL
        AND TRY_CAST(EAN AS INTEGER) IS NOT NULL
    GROUP BY EAN, DESC_NOMBRE_PRODUCTO, NUM_MES, ANIO
    ORDER BY EAN
    """
    
    cur = conn.cursor()
    cur.execute(query)
    
    columns = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    cur.close()
    
    df = pl.DataFrame(rows, schema=columns, orient='row')
    return df


def comparar_pais(df_forecast, df_erp, pais, num_mes, anio):
    """
    Compara los dos datasets y genera reporte de diferencias
    """
    # Full outer join por EAN
    df_comparacion = df_forecast.join(
        df_erp,
        on=['EAN'],
        how='full',
        suffix='_ERP'
    )
    
    # Rellenar nulos con 0 para cantidades
    df_comparacion = df_comparacion.with_columns([
        pl.col('CANTIDAD_FORECAST').fill_null(0).cast(pl.Float64),
        pl.col('CANTIDAD_ERP').fill_null(0).cast(pl.Float64)
    ])
    
    # Consolidar DESCRIPCION (tomar la que no sea nula)
    df_comparacion = df_comparacion.with_columns([
        pl.when(pl.col('DESCRIPCION').is_not_null())
        .then(pl.col('DESCRIPCION'))
        .otherwise(pl.col('DESCRIPCION_ERP'))
        .alias('DESCRIPCION_CONSOLIDADA')
    ])
    
    # Eliminar columnas de descripción duplicadas
    df_comparacion = df_comparacion.drop(['DESCRIPCION', 'DESCRIPCION_ERP'])
    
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
    
    # Añadir columnas de contexto
    df_comparacion = df_comparacion.with_columns([
        pl.lit(pais).alias('PAIS'),
        pl.lit(num_mes).cast(pl.Int64).alias('NUM_MES'),
        pl.lit(anio).cast(pl.Int64).alias('ANIO'),
        pl.lit(MESES_NOMBRES[num_mes]).alias('MES')
    ])
    
    # Renombrar columnas para claridad
    df_comparacion = df_comparacion.rename({
        'CANTIDAD_FORECAST': 'CANTIDAD_PROYECTADA',
        'CANTIDAD_ERP': 'CANTIDAD_REAL_VENDIDA',
        'DESCRIPCION_CONSOLIDADA': 'DESCRIPCION'
    })
    
    # Seleccionar columnas finales
    df_comparacion = df_comparacion.select([
        'PAIS',
        'MES',
        'NUM_MES',
        'ANIO',
        'EAN',
        'DESCRIPCION',
        'CANTIDAD_PROYECTADA',
        'CANTIDAD_REAL_VENDIDA',
        'DIFERENCIA',
        'DIFERENCIA_PCT'
    ])
    
    # Ordenar por diferencia absoluta (mayor a menor)
    df_comparacion = df_comparacion.with_columns([
        pl.col('DIFERENCIA').abs().alias('DIFERENCIA_ABS')
    ]).sort('DIFERENCIA_ABS', descending=True).drop('DIFERENCIA_ABS')
    
    return df_comparacion


def generar_resumen_pais(df_comparacion, pais):
    """
    Genera métricas de resumen para un país
    """
    total_productos = len(df_comparacion)
    
    # Productos solo proyectados
    solo_proyectados = df_comparacion.filter(
        (pl.col('CANTIDAD_PROYECTADA') > 0) & (pl.col('CANTIDAD_REAL_VENDIDA') == 0)
    ).height
    
    # Productos solo vendidos (sin proyección)
    solo_vendidos = df_comparacion.filter(
        (pl.col('CANTIDAD_PROYECTADA') == 0) & (pl.col('CANTIDAD_REAL_VENDIDA') > 0)
    ).height
    
    # Productos en ambos
    en_ambos = df_comparacion.filter(
        (pl.col('CANTIDAD_PROYECTADA') > 0) & (pl.col('CANTIDAD_REAL_VENDIDA') > 0)
    ).height
    
    # Productos con diferencia
    con_diferencia = df_comparacion.filter(
        pl.col('DIFERENCIA') != 0
    ).height
    
    # Totales
    total_proyectado = df_comparacion.select(pl.sum('CANTIDAD_PROYECTADA')).item()
    total_real_vendido = df_comparacion.select(pl.sum('CANTIDAD_REAL_VENDIDA')).item()
    diferencia_total = total_real_vendido - total_proyectado
    diferencia_pct = (diferencia_total / total_proyectado * 100) if total_proyectado != 0 else None
    
    resumen = {
        'PAIS': pais,
        'TOTAL_PRODUCTOS': total_productos,
        'SOLO_PROYECTADOS': solo_proyectados,
        'SOLO_VENDIDOS_SIN_PROYECCION': solo_vendidos,
        'EN_AMBOS': en_ambos,
        'CON_DIFERENCIA': con_diferencia,
        'TOTAL_PROYECTADO': total_proyectado,
        'TOTAL_REAL_VENDIDO': total_real_vendido,
        'DIFERENCIA': diferencia_total,
        'DIFERENCIA_PCT': diferencia_pct
    }
    
    return resumen


def analizar_pais_mes(conn, pais, pais_config, num_mes, anio):
    """
    Ejecuta análisis para un país en un mes/año específico
    """
    print(f"  Procesando {pais}...", end=' ')
    
    # Extraer datos
    df_forecast = extraer_datos_forecast(conn, pais_config, num_mes, anio)
    df_erp = extraer_datos_erp(conn, pais_config, num_mes, anio)
    
    print(f"Forecast: {len(df_forecast):,}, ERP: {len(df_erp):,}", end=' ')
    
    # Comparar
    df_comparacion = comparar_pais(df_forecast, df_erp, pais, num_mes, anio)
    
    # Resumen
    resumen = generar_resumen_pais(df_comparacion, pais)
    
    print(f"→ {len(df_comparacion):,} productos comparados")
    
    return df_comparacion, resumen


def main():
    """
    Función principal
    """
    parser = argparse.ArgumentParser(
        description='Análisis de facturación por mes y año específico'
    )
    parser.add_argument('--mes', type=int, required=True, 
                       help='Número de mes (1-12)')
    parser.add_argument('--anio', type=int, required=True,
                       help='Año (ej: 2024)')
    
    args = parser.parse_args()
    
    # Validar mes
    if args.mes < 1 or args.mes > 12:
        print(f"❌ Error: Mes debe estar entre 1 y 12")
        sys.exit(1)
    
    mes_nombre = MESES_NOMBRES[args.mes]
    
    print(f"\n{'='*80}")
    print(f"ANÁLISIS DE FACTURACIÓN")
    print(f"Periodo: {mes_nombre} {args.anio} (Mes {args.mes})")
    print(f"{'='*80}\n")
    
    # Conectar a Snowflake
    conn = get_snowflake_connection()
    print("✓ Conectado a Snowflake\n")
    
    resultados = []
    resumenes = []
    
    # Analizar cada país
    for pais, config in PAISES.items():
        try:
            df_comp, resumen = analizar_pais_mes(conn, pais, config, args.mes, args.anio)
            resultados.append(df_comp)
            resumenes.append(resumen)
        except Exception as e:
            print(f"  ✗ Error: {e}")
            import traceback
            traceback.print_exc()
    
    conn.close()
    
    # Generar timestamp para archivos
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Guardar reportes por país
    print(f"\n{'='*80}")
    print(f"GUARDANDO REPORTES")
    print(f"{'='*80}")
    
    for df, pais in zip(resultados, PAISES.keys()):
        archivo = f"comparacion_{pais}_{mes_nombre}_{args.anio}_{timestamp}.csv"
        df.write_csv(archivo)
        print(f"  ✓ {archivo} ({len(df):,} productos)")
    
    # Generar reporte consolidado
    if resultados:
        # Homogeneizar tipos
        resultados_norm = []
        for df in resultados:
            df_norm = df.with_columns([
                pl.col('EAN').cast(pl.Int64),
                pl.col('NUM_MES').cast(pl.Int64),
                pl.col('ANIO').cast(pl.Int64),
                pl.col('CANTIDAD_PROYECTADA').cast(pl.Float64),
                pl.col('CANTIDAD_REAL_VENDIDA').cast(pl.Float64),
                pl.col('DIFERENCIA').cast(pl.Float64),
                pl.col('DIFERENCIA_PCT').cast(pl.Float64)
            ])
            resultados_norm.append(df_norm)
        
        df_consolidado = pl.concat(resultados_norm)
        archivo_consolidado = f"comparacion_consolidada_{mes_nombre}_{args.anio}_{timestamp}.csv"
        df_consolidado.write_csv(archivo_consolidado)
        print(f"\n  ✓ {archivo_consolidado} ({len(df_consolidado):,} productos)")
    
    # Generar resumen ejecutivo
    if resumenes:
        df_resumen = pl.DataFrame(resumenes)
        archivo_resumen = f"resumen_{mes_nombre}_{args.anio}_{timestamp}.csv"
        df_resumen.write_csv(archivo_resumen)
        
        print(f"\n{'='*80}")
        print(f"RESUMEN EJECUTIVO - {mes_nombre} {args.anio}")
        print(f"{'='*80}")
        print(df_resumen)
        print(f"\n  ✓ {archivo_resumen}")
    
    print(f"\n{'='*80}")
    print(f"✅ ANÁLISIS COMPLETADO")
    print(f"{'='*80}\n")


if __name__ == '__main__':
    main()
