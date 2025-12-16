#!/usr/bin/env python
# coding: utf-8

import pandas as pd
import os

# Leer CSV con cabecera
df = pd.read_csv('query_chile.csv')

# Ver estructura básica
print("Forma del DataFrame:", df.shape)
print("\nPrimeras 5 filas:")
print(df.head())
#pd.options.display.float_format = '{:,.2f}'.format
# Ver nombres de columnas
mxn_str = "51,61"
usd_str = "958,38"

mxn = float(mxn_str.replace(',', '.'))
usd = float(usd_str.replace(',', '.'))

print("\nColumnas:", df.columns.tolist())

df['FECHA_DOCUMENTO'] = pd.to_datetime(df['FECHA_DOCUMENTO'])

t_mes=df.groupby(df['FECHA_DOCUMENTO'].dt.to_period('M'))[['PRECIO_TOTAL_FUNC']].sum()

# agrego columnas
t_mes['PRECIO_TOTAL_a_USD'] = (t_mes['PRECIO_TOTAL_FUNC']/usd)
t_mes['PRECIO_TOTAL_a_MXN'] = (t_mes['PRECIO_TOTAL_FUNC']/mxn)
# formateo .map('{:,.2f}'.format)
#t_mes['PRECIO_TOTAL_FUNC'] = (t_mes['PRECIO_TOTAL_FUNC'])
#t_mes['PRECIO_TOTAL_a_USD'] = (t_mes['PRECIO_TOTAL_a_USD'])
#t_mes['PRECIO_TOTAL_a_MXN'] = (t_mes['PRECIO_TOTAL_a_MXN'])

t_semana=df.groupby(df['FECHA_DOCUMENTO'].dt.to_period('W'))[['PRECIO_TOTAL_FUNC']].sum()
# agrego columnas
t_semana['PRECIO_TOTAL_a_USD'] = (t_semana['PRECIO_TOTAL_FUNC']/usd)
t_semana['PRECIO_TOTAL_a_MXN'] = (t_semana['PRECIO_TOTAL_FUNC']/mxn)
# formateo
#t_semana['PRECIO_TOTAL_FUNC'] = (t_semana['PRECIO_TOTAL_FUNC'])
#t_semana['PRECIO_TOTAL_a_USD'] = (t_semana['PRECIO_TOTAL_a_USD'])
#t_semana['PRECIO_TOTAL_a_MXN'] = (t_semana['PRECIO_TOTAL_a_MXN'])

t_trimestre=df.groupby(df['FECHA_DOCUMENTO'].dt.to_period('Q'))[['PRECIO_TOTAL_FUNC']].sum()
# agrego columnas
t_trimestre['PRECIO_TOTAL_a_USD'] = (t_trimestre['PRECIO_TOTAL_FUNC']/usd)
t_trimestre['PRECIO_TOTAL_a_MXN'] = (t_trimestre['PRECIO_TOTAL_FUNC']/mxn)
# formateo
#t_trimestre['PRECIO_TOTAL_FUNC'] = (t_trimestre['PRECIO_TOTAL_FUNC'])
#t_trimestre['PRECIO_TOTAL_a_USD'] = (t_trimestre['PRECIO_TOTAL_a_USD'])
#t_trimestre['PRECIO_TOTAL_a_MXN'] = (t_trimestre['PRECIO_TOTAL_a_MXN'])

t_ano=df.groupby(df['FECHA_DOCUMENTO'].dt.to_period('Y'))[['PRECIO_TOTAL_FUNC']].sum()
# agrego columnas
t_ano['PRECIO_TOTAL_a_USD'] = (t_ano['PRECIO_TOTAL_FUNC']/usd)
t_ano['PRECIO_TOTAL_a_MXN'] = (t_ano['PRECIO_TOTAL_FUNC']/mxn)
# formateo
#t_ano['PRECIO_TOTAL_FUNC'] = (t_ano['PRECIO_TOTAL_FUNC'])
#t_ano['PRECIO_TOTAL_a_USD'] = (t_ano['PRECIO_TOTAL_a_USD'])
#t_ano['PRECIO_TOTAL_a_MXN'] = (t_ano['PRECIO_TOTAL_a_MXN'])

output_dir = r"C:\Ciencia de Datos"
archivo_csv = os.path.join(output_dir, "mes.csv")
t_mes.to_csv(archivo_csv, index=True, encoding='utf-8')
archivo_csv = os.path.join(output_dir, "semana.csv")
t_semana.to_csv(archivo_csv, index=True, encoding='utf-8')
archivo_csv = os.path.join(output_dir, "trimestre.csv")
t_trimestre.to_csv(archivo_csv, index=True, encoding='utf-8')
archivo_csv = os.path.join(output_dir, "año.csv")
t_ano.to_csv(archivo_csv, index=True, encoding='utf-8')

print("Total por mes:\n", t_mes)
print("\nTotal por semana:\n", t_semana)
print("\nTotal por trimestre:\n", t_trimestre)
print("\nTotal por año:\n", t_ano)