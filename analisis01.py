#!/usr/bin/env python
# coding: utf-8

import pandas as pd
import os

# ==============================
# 1. LEER EL ARCHIVO CSV
# ==============================
# Asumimos que en el CSV:
# - Los decimales usan coma: ","
# - Los miles usan punto: "."
# Ejemplo: "35.557.462.201,98"

df = pd.read_csv(
    'query_chile.csv',
    decimal=',',        # coma como separador decimal
    thousands='.',      # punto como separador de miles
    encoding='utf-8'
)

# ==============================
# 2. LIMPIEZA Y CONVERSIÓN
# ==============================
# Asegurar que la columna numérica sea float
df['PRECIO_TOTAL_FUNC'] = pd.to_numeric(df['PRECIO_TOTAL_FUNC'], errors='coerce')

# Convertir fecha
df['FECHA_DOCUMENTO'] = pd.to_datetime(df['FECHA_DOCUMENTO'], errors='coerce')

# Verificar
print("Forma del DataFrame:", df.shape)
print("\nPrimeras 5 filas:")
print(df.head())
print("\nTipos de datos:")
print(df.dtypes)

# ==============================
# 3. TASAS DE CAMBIO
# ==============================
usd = 958.38
mxn = 51.61

# ==============================
# 4. FUNCIONES AUXILIARES
# ==============================
def format_number(x):
    """
    Formatea un número como string con:
    - Separador de miles: punto (.)
    - Separador decimal: coma (,)
    - Siempre 2 decimales
    Ej: 1234567.89 → "1.234.567,89"
    """
    if pd.isna(x):
        return ""
    x = float(x)
    # Redondear a 2 decimales
    x = round(x, 2)
    # Formatear: primero con , como miles y . como decimal, luego invertir
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

# ==============================
# 5. AGRUPACIONES
# ==============================
# Por mes
t_mes = df.groupby(df['FECHA_DOCUMENTO'].dt.to_period('M'))[['PRECIO_TOTAL_FUNC']].sum()
t_mes['PRECIO_TOTAL_a_USD'] = t_mes['PRECIO_TOTAL_FUNC'] / usd
t_mes['PRECIO_TOTAL_a_MXN'] = t_mes['PRECIO_TOTAL_FUNC'] / mxn

# Por semana
t_semana = df.groupby(df['FECHA_DOCUMENTO'].dt.to_period('W'))[['PRECIO_TOTAL_FUNC']].sum()
t_semana['PRECIO_TOTAL_a_USD'] = t_semana['PRECIO_TOTAL_FUNC'] / usd
t_semana['PRECIO_TOTAL_a_MXN'] = t_semana['PRECIO_TOTAL_FUNC'] / mxn

# Por trimestre
t_trimestre = df.groupby(df['FECHA_DOCUMENTO'].dt.to_period('Q'))[['PRECIO_TOTAL_FUNC']].sum()
t_trimestre['PRECIO_TOTAL_a_USD'] = t_trimestre['PRECIO_TOTAL_FUNC'] / usd
t_trimestre['PRECIO_TOTAL_a_MXN'] = t_trimestre['PRECIO_TOTAL_FUNC'] / mxn

# Por año
t_ano = df.groupby(df['FECHA_DOCUMENTO'].dt.to_period('Y'))[['PRECIO_TOTAL_FUNC']].sum()
t_ano['PRECIO_TOTAL_a_USD'] = t_ano['PRECIO_TOTAL_FUNC'] / usd
t_ano['PRECIO_TOTAL_a_MXN'] = t_ano['PRECIO_TOTAL_FUNC'] / mxn

# ==============================
# 6. FORMATEAR Y GUARDAR
# ==============================
output_dir = r"C:\Ciencia de Datos"
os.makedirs(output_dir, exist_ok=True)

dataframes = {
    "mes.csv": t_mes,
    "semana.csv": t_semana,
    "trimestre.csv": t_trimestre,
    "año.csv": t_ano
}

for filename, df_out in dataframes.items():
    # Crear copia para no modificar el original
    df_formatted = df_out.copy()
    # Aplicar formato a todas las columnas numéricas
    for col in df_formatted.select_dtypes(include=['number']).columns:
        df_formatted[col] = df_formatted[col].apply(format_number)
    
    # Guardar con BOM para que Excel reconozca UTF-8 en Windows
    filepath = os.path.join(output_dir, filename)
    df_formatted.to_csv(filepath, index=True, encoding='utf-8-sig')
    print(f"\nArchivo guardado: {filepath}")

# ==============================
# 7. MOSTRAR RESULTADOS EN CONSOLA
# ==============================
pd.set_option('display.float_format', lambda x: f'{x:,.2f}')
print("\n" + "="*50)
print("RESULTADOS (formato numérico legible):")
print("="*50)
print("\nTotal por mes:")
print(t_mes)
print("\nTotal por año:")
print(t_ano)