import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

def obtener_conversion_yahoo(fecha_inicio, fecha_fin):
    """
    Obtiene tipos de cambio CLP a MXN y CLP a USD usando Yahoo Finance
    """
    try:
        print("🔍 Descargando datos de Yahoo Finance...")
        
        # Descargar datos
        print("📊 Descargando USD/CLP...")
        usd_clp = yf.download("USDCLP=X", start=fecha_inicio, end=fecha_fin, progress=False)
        
        print("📊 Descargando USD/MXN...")
        usd_mxn = yf.download("USDMXN=X", start=fecha_inicio, end=fecha_fin, progress=False)
        
        if usd_clp.empty or usd_mxn.empty:
            print("❌ No se pudieron descargar los datos.")
            return None
        
        print("✅ Datos descargados exitosamente")
        
        # Encontrar fechas comunes
        fechas_comunes = usd_clp.index.intersection(usd_mxn.index)
        
        if len(fechas_comunes) == 0:
            print("❌ No hay fechas comunes entre los datos")
            return None
        
        # Filtrar solo fechas comunes
        usd_clp_common = usd_clp.loc[fechas_comunes]
        usd_mxn_common = usd_mxn.loc[fechas_comunes]
        
        # Crear DataFrame con las conversiones
        datos_combinados = pd.DataFrame(index=fechas_comunes)
        
        # Calcular conversiones
        datos_combinados['CLP_a_USD'] = 1 / usd_clp_common['Close']
        datos_combinados['CLP_a_MXN'] = (1 / usd_clp_common['Close']) * usd_mxn_common['Close']
        
        # Calcular conversiones para montos específicos
        monto_ejemplo = 1000
        datos_combinados['1000_CLP_a_USD'] = datos_combinados['CLP_a_USD'] * monto_ejemplo
        datos_combinados['1000_CLP_a_MXN'] = datos_combinados['CLP_a_MXN'] * monto_ejemplo
        
        # Limpiar datos
        datos_limpios = datos_combinados.dropna()
        
        print(f"📈 Datos procesados: {len(datos_limpios)} registros")
        return datos_limpios
        
    except Exception as e:
        print(f"❌ Error descargando datos: {e}")
        return None

def guardar_csv(datos, fecha_inicio, fecha_fin):
    """
    Guarda los datos en archivo CSV
    """
    if datos is None or datos.empty:
        print("❌ No hay datos para guardar")
        return None
    
    # Resetear índice para tener fecha como columna
    datos_csv = datos.reset_index()
    datos_csv.rename(columns={'Date': 'fecha'}, inplace=True)
    
    # Formatear fechas
    datos_csv['fecha'] = datos_csv['fecha'].dt.strftime('%Y-%m-%d')
    
    # Guardar CSV
    nombre_archivo = f"conversion_clp_{fecha_inicio}_{fecha_fin}.csv".replace("-", "")
    datos_csv.to_csv(nombre_archivo, index=False, encoding='utf-8')
    
    print(f"✅ Archivo guardado: {nombre_archivo}")
    print(f"📊 Registros guardados: {len(datos_csv)}")
    
    return datos_csv

def mostrar_estadisticas(datos):
    """
    Muestra estadísticas básicas de los datos
    """
    if datos is None or datos.empty:
        return
    
    print("\n" + "="*50)
    print("📈 ESTADÍSTICAS DE CONVERSIÓN")
    print("="*50)
    
    print(f"\n💵 CLP a USD:")
    print(f"   Mínimo:  {datos['CLP_a_USD'].min():.6f}")
    print(f"   Máximo:  {datos['CLP_a_USD'].max():.6f}")
    print(f"   Promedio: {datos['CLP_a_USD'].mean():.6f}")
    print(f"   Último:   {datos['CLP_a_USD'].iloc[-1]:.6f}")
    
    print(f"\n💵 CLP a MXN:")
    print(f"   Mínimo:  {datos['CLP_a_MXN'].min():.6f}")
    print(f"   Máximo:  {datos['CLP_a_MXN'].max():.6f}")
    print(f"   Promedio: {datos['CLP_a_MXN'].mean():.6f}")
    print(f"   Último:   {datos['CLP_a_MXN'].iloc[-1]:.6f}")
    
    print(f"\n💸 Ejemplo práctico (1000 CLP):")
    print(f"   A USD: ${datos['1000_CLP_a_USD'].iloc[-1]:.2f} USD")
    print(f"   A MXN: ${datos['1000_CLP_a_MXN'].iloc[-1]:.2f} MXN")

def main():
    """
    Función principal
    """
    print("🔄 CONVERSOR CLP A MXN Y USD - YAHOO FINANCE")
    print("="*50)
    
    # Solicitar fechas (usar fechas PASADAS, no futuras)
    fecha_inicio = input("📅 Fecha de inicio (YYYY-MM-DD) [2024-10-01]: ").strip()
    fecha_fin = input("📅 Fecha de fin (YYYY-MM-DD) [2024-10-31]: ").strip()
    
    # Valores por defecto si se presiona Enter
    if not fecha_inicio:
        fecha_inicio = "2024-10-01"
    if not fecha_fin:
        fecha_fin = "2024-10-31"
    
    try:
        # Validar fechas
        datetime.strptime(fecha_inicio, '%Y-%m-%d')
        datetime.strptime(fecha_fin, '%Y-%m-%d')
    except ValueError:
        print("❌ Formato de fecha incorrecto. Usa YYYY-MM-DD")
        return
    
    # Obtener datos
    datos = obtener_conversion_yahoo(fecha_inicio, fecha_fin)
    
    if datos is not None and not datos.empty:
        # Guardar CSV
        datos_csv = guardar_csv(datos, fecha_inicio, fecha_fin)
        
        # Mostrar estadísticas
        mostrar_estadisticas(datos)
        
        # Mostrar primeras filas
        print(f"\n📋 Primeras 5 filas del archivo:")
        print(datos_csv.head().round(6).to_string(index=False))
        
    else:
        print("❌ No se pudieron obtener datos.")
        print("💡 Probable causa: Las fechas son futuras o no hay datos para ese período")

if __name__ == "__main__":
    main()