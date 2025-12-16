import pandas as pd
import os
from datetime import datetime
import locale

# Configurar locale para formato español (opcional)
try:
    locale.setlocale(locale.LC_ALL, 'es_ES.UTF-8')
except:
    pass

def procesar_datos_ventas():
    # Leer CSV
    df = pd.read_csv('reporte_ventas_20251016_105420.csv')
    
    # Ver estructura básica
    print("Forma del DataFrame:", df.shape)
    print("\nPrimeras 5 filas:")
    print(df.head())
    print("\nColumnas:", df.columns.tolist())
    
    # Configuración de tasas de cambio
    TASAS_CAMBIO = {
        'MXN': 51.61,
        'USD': 958.38
    }
    
    # Preprocesamiento de datos
    def preprocesar_datos(df):
        # Convertir fecha
        df['FECHA_DOCUMENTO'] = pd.to_datetime(df['FECHA_DOCUMENTO'])
        
        # Convertir columnas numéricas (si están como strings con formato europeo)
        columnas_numericas = ['PRECIO_TOTAL_FUNC', 'CANTIDAD', 'COSTO_TOTAL']
        
        for col in columnas_numericas:
            if col in df.columns and df[col].dtype == 'object':
                df[col] = df[col].str.replace('.', '', regex=False).str.replace(',', '.').astype(float)
        
        return df
    
    # Función para aplicar conversiones de moneda
    def convertir_monedas(df, columna_base):
        df_converted = df.copy()
        df_converted[f'{columna_base}_USD'] = df_converted[columna_base] / TASAS_CAMBIO['USD']
        df_converted[f'{columna_base}_MXN'] = df_converted[columna_base] / TASAS_CAMBIO['MXN']
        return df_converted
    
    # Función para formatear números
    def formatear_numeros(df, decimales=2):
        df_formateado = df.copy()
        for col in df_formateado.select_dtypes(include=['float64', 'int64']).columns:
            df_formateado[col] = df_formateado[col].apply(
                lambda x: f"{x:,.{decimales}f}".replace(",", "X").replace(".", ",").replace("X", ".")
                if pd.notnull(x) else ""
            )
        return df_formateado
    
    # Función para generar resúmenes por período
    def generar_resumen_por_periodo(df, periodo, columna_suma='PRECIO_TOTAL_FUNC'):
        resumen = df.groupby(df['FECHA_DOCUMENTO'].dt.to_period(periodo))[[columna_suma]].sum()
        resumen = convertir_monedas(resumen, columna_suma)
        return resumen
    
    # Preprocesar datos
    df = preprocesar_datos(df)
    
    # Generar todos los resúmenes
    periodos = {
        'semana': 'W',
        'mes': 'M', 
        'trimestre': 'Q',
        'año': 'Y'
    }
    
    resumenes = {}
    for nombre, periodo in periodos.items():
        resumenes[nombre] = generar_resumen_por_periodo(df, periodo)
        print(f"\nTotal por {nombre}:")
        print(resumenes[nombre])
    
    # Crear directorio de salida si no existe
    output_dir = r"C:\Ciencia de Datos"
    os.makedirs(output_dir, exist_ok=True)
    
    # Exportar todos los resúmenes
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    for nombre, resumen in resumenes.items():
        # Versión con números formateados
        resumen_formateado = formatear_numeros(resumen)
        
        archivo_csv = os.path.join(output_dir, f"{nombre}_{timestamp}.csv")
        resumen_formateado.to_csv(archivo_csv, index=True, encoding='utf-8-sig')
        
        # También guardar versión sin formatear para análisis
        archivo_sin_formato = os.path.join(output_dir, f"{nombre}_{timestamp}_sin_formato.csv")
        resumen.to_csv(archivo_sin_formato, index=True, encoding='utf-8-sig')
        
        print(f"Archivo guardado: {archivo_csv}")
        print(f"Archivo sin formato guardado: {archivo_sin_formato}")
    
    # Generar resumen ejecutivo
    generar_resumen_ejecutivo(df, resumenes, output_dir, timestamp)
    
    return df, resumenes

def generar_resumen_ejecutivo(df, resumenes, output_dir, timestamp):
    """Genera un resumen ejecutivo con estadísticas importantes"""
    
    resumen_ejecutivo = {
        'Periodo': ['Total General', 'Promedio Mensual', 'Máximo Mensual', 'Mínimo Mensual'],
        'CLP (Millones)': [
            df['PRECIO_TOTAL_FUNC'].sum() / 1e6,
            resumenes['mes']['PRECIO_TOTAL_FUNC'].mean() / 1e6,
            resumenes['mes']['PRECIO_TOTAL_FUNC'].max() / 1e6,
            resumenes['mes']['PRECIO_TOTAL_FUNC'].min() / 1e6
        ],
        'USD': [
            df['PRECIO_TOTAL_FUNC'].sum() / 958.38,
            resumenes['mes']['PRECIO_TOTAL_FUNC'].mean() / 958.38,
            resumenes['mes']['PRECIO_TOTAL_FUNC'].max() / 958.38,
            resumenes['mes']['PRECIO_TOTAL_FUNC'].min() / 958.38
        ],
        'MXN': [
            df['PRECIO_TOTAL_FUNC'].sum() / 51.61,
            resumenes['mes']['PRECIO_TOTAL_FUNC'].mean() / 51.61,
            resumenes['mes']['PRECIO_TOTAL_FUNC'].max() / 51.61,
            resumenes['mes']['PRECIO_TOTAL_FUNC'].min() / 51.61
        ]
    }
    
    df_resumen = pd.DataFrame(resumen_ejecutivo)
    archivo_resumen = os.path.join(output_dir, f"resumen_ejecutivo_{timestamp}.csv")
    df_resumen.to_csv(archivo_resumen, index=False, encoding='utf-8-sig')
    
    print(f"\nResumen ejecutivo guardado: {archivo_resumen}")
    print("\nResumen Ejecutivo:")
    print(df_resumen)

# Versión mejorada con más métricas
def generar_analisis_completo():
    df, resumenes = procesar_datos_ventas()
    
    # Análisis adicional por categorías
    if 'CATEGORIA' in df.columns:
        ventas_por_categoria = df.groupby('CATEGORIA')['PRECIO_TOTAL_FUNC'].agg(['sum', 'mean', 'count'])
        print("\nVentas por categoría:")
        print(ventas_por_categoria)
    
    if 'MARCA' in df.columns:
        ventas_por_marca = df.groupby('MARCA')['PRECIO_TOTAL_FUNC'].sum().nlargest(10)
        print("\nTop 10 marcas:")
        print(ventas_por_marca)
    
    # Tendencia mensual
    tendencia_mensual = resumenes['mes'].pct_change() * 100
    print("\nTendencia mensual (% cambio):")
    print(tendencia_mensual)

if __name__ == "__main__":
    #df, resumenes = procesar_datos_ventas()
    df, resumenes = generar_analisis_completo()
    # Opcional: ejecutar análisis completo
    # generar_analisis_completo()