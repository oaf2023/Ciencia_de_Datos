from sklearn.ensemble import IsolationForest
import pandas as pd
import numpy as np

def procesar_datos_ventas():
    # Leer CSV con manejo de errores
    try:
        # Intentar leer con diferentes configuraciones
        df = pd.read_csv('semana_20251016_112238.csv', 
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


# Ejemplo de detección de anomalías
def detectar_anomalias_ventas(df):
    # Seleccionar columnas numéricas para análisis
    columnas_numericas = ['PRECIO_TOTAL_FUNC', 'PRECIO_TOTAL_FUNC_USD','PRECIO_TOTAL_FUNC_MXN']
    columnas_numericas = [col for col in columnas_numericas if col in df.columns]
    
    if not columnas_numericas:
        print("No hay columnas numéricas para análisis")
        return df
    
    # Preparar datos
    X = df[columnas_numericas].fillna(0)
    
    # Entrenar Isolation Forest
    iso_forest = IsolationForest(
        contamination=0.1,  # Porcentaje esperado de anomalías
        random_state=42,
        n_estimators=100
    )
    
    # Predecir anomalías
    predicciones = iso_forest.fit_predict(X)
    
    # Agregar columna de anomalías al DataFrame
    df['ES_ANOMALIA'] = predicciones
    df['ES_ANOMALIA'] = df['ES_ANOMALIA'].map({1: 'Normal', -1: 'Anomalía'})
    
    # Estadísticas
    n_anomalias = (predicciones == -1).sum()
    print(f"Anomalías detectadas: {n_anomalias} ({n_anomalias/len(df)*100:.2f}%)")
    
    return df

# Uso en tu código
if __name__ == "__main__":
    # Tu procesamiento actual...
    df, resumenes = procesar_datos_ventas()
    
    # Agregar detección de anomalías
    if not df.empty:
        df_con_anomalias = detectar_anomalias_ventas(df)
        
        # Filtrar solo anomalías para revisión
        anomalias = df_con_anomalias[df_con_anomalias['ES_ANOMALIA'] == 'Anomalía']
        print("\nRegistros anómalos detectados:")
        print(anomalias[['FECHA_DOCUMENTO', 'PRECIO_TOTAL_FUNC', 'CANTIDAD', 'ES_ANOMALIA']].head())