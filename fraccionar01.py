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
    # Leer CSV con manejo de errores
    try:
        # Intentar leer con diferentes configuraciones
        df = pd.read_csv('reporte_ventas_20251016_105420.csv', 
                        sep=';',  # Especificar el separador
                        encoding='utf-8-sig',  # Encoding correcto
                        on_bad_lines='skip',  # Saltar líneas problemáticas
                        quoting=1,  # QUOTE_ALL
                        quotechar='"')  # Carácter de comillas
        
        print("CSV leído exitosamente con separador ';'")
        
    except Exception as e:
        print(f"Error leyendo CSV: {e}")
        print("Intentando con diferentes configuraciones...")
        
        # Intentar con diferentes separadores
        for sep in [',', ';', '\t']:
            try:
                df = pd.read_csv('reporte_ventas_20251016_105420.csv', 
                                sep=sep,
                                encoding='utf-8-sig',
                                on_bad_lines='skip')
                print(f"CSV leído exitosamente con separador '{sep}'")
                break
            except:
                continue
        else:
            # Si todo falla, leer con engine python que es más permisivo
            df = pd.read_csv('reporte_ventas_20251016_105420.csv', 
                            sep=None,  # Detectar automáticamente
                            engine='python',
                            encoding='utf-8-sig',
                            on_bad_lines='skip')
            print("CSV leído con engine python")
    
    # Ver estructura básica
    print("Forma del DataFrame:", df.shape)
    print("\nPrimeras 5 filas:")
    print(df.head())
    print("\nColumnas:", df.columns.tolist())
    print("\nTipos de datos:")
    print(df.dtypes)
    
    # Configuración de tasas de cambio
    TASAS_CAMBIO = {
        'MXN': 51.61,
        'USD': 958.38
    }
    
    # Preprocesamiento de datos
    def preprocesar_datos(df):
        # Verificar si existe la columna de fecha
        if 'FECHA_DOCUMENTO' not in df.columns:
            print("Columnas disponibles:", df.columns.tolist())
            # Buscar columnas que puedan ser fecha
            fecha_cols = [col for col in df.columns if 'fecha' in col.lower() or 'date' in col.lower()]
            if fecha_cols:
                df['FECHA_DOCUMENTO'] = pd.to_datetime(df[fecha_cols[0]])
                print(f"Usando columna '{fecha_cols[0]}' como fecha")
            else:
                # Si no hay columna de fecha, crear una dummy
                df['FECHA_DOCUMENTO'] = pd.to_datetime('today')
                print("Advertencia: No se encontró columna de fecha, usando fecha actual")
        else:
            # Convertir fecha
            df['FECHA_DOCUMENTO'] = pd.to_datetime(df['FECHA_DOCUMENTO'], errors='coerce')
        
        # Identificar columnas numéricas
        columnas_numericas = ['PRECIO_TOTAL_FUNC', 'CANTIDAD', 'COSTO_TOTAL']
        columnas_numericas = [col for col in columnas_numericas if col in df.columns]
        
        print(f"Procesando columnas numéricas: {columnas_numericas}")
        
        for col in columnas_numericas:
            if df[col].dtype == 'object':
                print(f"Convirtiendo columna {col} de {df[col].dtype} a numérico")
                # Limpiar y convertir
                df[col] = (df[col].astype(str)
                          .str.replace(r'[^\d,-]', '', regex=True)  # Remover caracteres no numéricos
                          .str.replace('.', '', regex=False)  # Remover separadores de miles
                          .str.replace(',', '.', regex=False)  # Convertir decimales
                          .replace('', '0')  # Reemplazar vacíos por 0
                          .astype(float))
        
        # Limpiar valores NaN en fecha
        df = df.dropna(subset=['FECHA_DOCUMENTO'])
        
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
                if pd.notnull(x) else "0,00"
            )
        return df_formateado
    
    # Función para generar resúmenes por período
    def generar_resumen_por_periodo(df, periodo, columna_suma='PRECIO_TOTAL_FUNC'):
        if columna_suma not in df.columns:
            print(f"Advertencia: Columna {columna_suma} no encontrada. Columnas disponibles: {df.columns.tolist()}")
            # Buscar columna alternativa
            alternativas = [col for col in df.columns if 'precio' in col.lower() or 'total' in col.lower()]
            if alternativas:
                columna_suma = alternativas[0]
                print(f"Usando columna alternativa: {columna_suma}")
            else:
                return pd.DataFrame()
        
        resumen = df.groupby(df['FECHA_DOCUMENTO'].dt.to_period(periodo))[[columna_suma]].sum()
        resumen = convertir_monedas(resumen, columna_suma)
        return resumen
    
    # Preprocesar datos
    df = preprocesar_datos(df)
    
    # Verificar que tenemos datos después del preprocesamiento
    if df.empty:
        print("Error: No hay datos después del preprocesamiento")
        return df, {}
    
    # Generar todos los resúmenes
    periodos = {
        'semana': 'W',
        'mes': 'M', 
        'trimestre': 'Q',
        'año': 'Y'
    }
    
    resumenes = {}
    for nombre, periodo in periodos.items():
        resumen = generar_resumen_por_periodo(df, periodo)
        if not resumen.empty:
            resumenes[nombre] = resumen
            print(f"\nTotal por {nombre}:")
            print(resumen)
        else:
            print(f"\nNo se pudo generar resumen para {nombre}")
    
    # Crear directorio de salida si no existe
    output_dir = r"C:\Ciencia de Datos"
    os.makedirs(output_dir, exist_ok=True)
    
    # Exportar todos los resúmenes
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    for nombre, resumen in resumenes.items():
        if not resumen.empty:
            # Versión con números formateados
            resumen_formateado = formatear_numeros(resumen)
            
            archivo_csv = os.path.join(output_dir, f"{nombre}_{timestamp}.csv")
            resumen_formateado.to_csv(archivo_csv, index=True, encoding='utf-8-sig', sep=';')
            
            # También guardar versión sin formatear para análisis
            archivo_sin_formato = os.path.join(output_dir, f"{nombre}_{timestamp}_sin_formato.csv")
            resumen.to_csv(archivo_sin_formato, index=True, encoding='utf-8-sig', sep=';')
            
            print(f"Archivo guardado: {archivo_csv}")
            print(f"Archivo sin formato guardado: {archivo_sin_formato}")
    
    # Generar resumen ejecutivo si hay datos
    if resumenes:
        generar_resumen_ejecutivo(df, resumenes, output_dir, timestamp)
    
    return df, resumenes

def generar_resumen_ejecutivo(df, resumenes, output_dir, timestamp):
    """Genera un resumen ejecutivo con estadísticas importantes"""
    
    try:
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
        df_resumen.to_csv(archivo_resumen, index=False, encoding='utf-8-sig', sep=';')
        
        print(f"\nResumen ejecutivo guardado: {archivo_resumen}")
        print("\nResumen Ejecutivo:")
        print(df_resumen)
        
    except Exception as e:
        print(f"Error generando resumen ejecutivo: {e}")

if __name__ == "__main__":
    print("Iniciando procesamiento de datos...")
    df, resumenes = procesar_datos_ventas()
    
    if not df.empty:
        print("\nProcesamiento completado exitosamente!")
        print(f"Total de registros procesados: {len(df)}")
    else:
        print("\nProcesamiento completado con errores. Verifique los mensajes anteriores.")