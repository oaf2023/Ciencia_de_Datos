import yfinance as yf
import pandas as pd
from datetime import datetime

def conversion_simple():
    """Versión simple y probada"""
    print("🚀 Conversor CLP a MXN y USD")
    
    # Usar fechas recientes (NO futuras)
    fecha_inicio = "2024-10-01"
    fecha_fin = "2024-10-31"
    
    print(f"📅 Período: {fecha_inicio} a {fecha_fin}")
    
    try:
        # Descargar datos
        usd_clp = yf.download("USDCLP=X", start=fecha_inicio, end=fecha_fin, progress=False)
        usd_mxn = yf.download("USDMXN=X", start=fecha_inicio, end=fecha_fin, progress=False)
        
        # Encontrar fechas comunes
        common_dates = usd_clp.index.intersection(usd_mxn.index)
        
        if len(common_dates) == 0:
            print("❌ No hay fechas comunes")
            return
        
        # Crear DataFrame correctamente
        resultados = []
        
        for fecha in common_dates:
            clp_usd = 1 / usd_clp.loc[fecha, 'Close']
            clp_mxn = clp_usd * usd_mxn.loc[fecha, 'Close']
            
            resultados.append({
                'fecha': fecha.strftime('%Y-%m-%d'),
                'CLP_a_USD': clp_usd,
                'CLP_a_MXN': clp_mxn,
                '1000_CLP_a_USD': clp_usd * 1000,
                '1000_CLP_a_MXN': clp_mxn * 1000
            })
        
        # Crear DataFrame
        df = pd.DataFrame(resultados)
        
        # Guardar CSV
        df.to_csv('conversion_clp_simple.csv', index=False, float_format='%.6f')
        
        print("✅ CSV generado: conversion_clp_simple.csv")
        print(f"📊 Total de registros: {len(df)}")
        print(f"📅 Período: {df['fecha'].min()} a {df['fecha'].max()}")
        print(f"💵 Última conversión - 1000 CLP = {df['1000_CLP_a_USD'].iloc[-1]:.2f} USD")
        print(f"💵 Última conversión - 1000 CLP = {df['1000_CLP_a_MXN'].iloc[-1]:.2f} MXN")
        
        print("\n📋 Primeras 5 filas:")
        print(df.head().to_string(index=False))
        
    except Exception as e:
        print(f"❌ Error: {e}")

# Ejecutar la versión simple
conversion_simple()