"""
Ejemplo simple: Deteccion de diferencias
"""

import pandas as pd
from hash_control import HashControlador

print("="*70)
print("COMO ENCONTRAR DIFERENCIAS ENTRE VERSIONES")
print("="*70)

# Datos ANTERIORES (primera descarga - 5 de diciembre)
df_anterior = pd.DataFrame({
    'Fecha': ['2024-12-05', '2024-12-06', '2024-12-07'],
    'Cliente': ['CLI001', 'CLI002', 'CLI003'],
    'Producto': ['PRD123', 'PRD456', 'PRD789'],
    'Monto': [1500.50, 2300.75, 980.00],
    'Cantidad': [10, 15, 8]
})

print("\n1. Datos ANTERIORES (primera descarga):")
print(df_anterior)

# Datos NUEVOS (descarga de hoy - alguien cambio el Monto del 6 dic)
df_nuevo = pd.DataFrame({
    'Fecha': ['2024-12-05', '2024-12-06', '2024-12-07'],
    'Cliente': ['CLI001', 'CLI002', 'CLI003'],
    'Producto': ['PRD123', 'PRD456', 'PRD789'],
    'Monto': [1500.50, 2500.00, 980.00],  # <- CAMBIO: 2300.75 a 2500.00
    'Cantidad': [10, 15, 8]
})

print("\n2. Datos NUEVOS (descarga de hoy):")
print(df_nuevo)
print("\n   ALERTA: Monto de CLI002-PRD456 cambio de 2300.75 a 2500.00")

# Inicializar controlador
controlador = HashControlador()

# Primera ejecucion: Guardar control inicial
print("\n" + "-"*70)
print("3. Primera ejecucion - Guardar control inicial")
print("-"*70)

resultado1 = controlador.procesar_tabla(
    df=df_anterior,
    pais="Chile",
    tabla="VentasEjemplo",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto', 'Cantidad']
)

print(f"Estado: {resultado1['verificacion']['resultado']}")
print(f"Hash: {resultado1['hash_nuevo'][:32]}...")
print(f"Mensaje: {resultado1['verificacion']['mensaje']}")

# Segunda ejecucion: Detectar modificacion
print("\n" + "-"*70)
print("4. Segunda ejecucion - Detectar modificacion")
print("-"*70)

resultado2 = controlador.procesar_tabla(
    df=df_nuevo,
    pais="Chile",
    tabla="VentasEjemplo",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto', 'Cantidad'],
    df_anterior=df_anterior  # <- CLAVE: Proporcionar df_anterior
)

print(f"Estado: {resultado2['verificacion']['resultado']}")
print(f"Hash nuevo: {resultado2['hash_nuevo'][:32]}...")

# Analizar diferencias
if resultado2['verificacion']['resultado'] == 'MODIFICADO':
    print("\n" + "="*70)
    print("MODIFICACION DETECTADA!")
    print("="*70)
    
    if resultado2['diferencias_path']:
        print(f"\n5. Reporte de diferencias guardado en:")
        print(f"   {resultado2['diferencias_path']}")
        
        # Leer reporte CSV
        diferencias = pd.read_csv(resultado2['diferencias_path'])
        
        print(f"\n6. DIFERENCIAS ENCONTRADAS:")
        print("-"*70)
        print(diferencias.to_string(index=False))
        
        print(f"\n7. ANALISIS DETALLADO:")
        print("-"*70)
        
        for idx, row in diferencias.iterrows():
            print(f"\nRegistro #{idx + 1}:")
            print(f"  Tipo de cambio: {row['tipo_cambio']}")
            print(f"  Clave: {row['clave']}")
            print(f"  Campos modificados: {row['campos_modificados']}")
            print(f"  Valor anterior: {row['valor_anterior']}")
            print(f"  Valor nuevo: {row['valor_nuevo']}")

print("\n" + "="*70)
print("RESUMEN: Como usar el sistema")
print("="*70)

print("""
PASOS PARA DETECTAR DIFERENCIAS:

1. Primera vez - Guardar referencia:
   df_anterior = descargar_tabla()
   resultado = controlador.procesar_tabla(df_anterior, ...)
   # Guardar df_anterior en archivo
   df_anterior.to_parquet("cache/tabla_anterior.parquet")

2. Siguientes veces - Comparar:
   df_nuevo = descargar_tabla()
   df_anterior = pd.read_parquet("cache/tabla_anterior.parquet")
   
   resultado = controlador.procesar_tabla(
       df=df_nuevo,
       ...,
       df_anterior=df_anterior  # <- IMPORTANTE
   )

3. Si hay modificacion:
   if resultado['verificacion']['resultado'] == 'MODIFICADO':
       diferencias = pd.read_csv(resultado['diferencias_path'])
       print(diferencias)

CAMPOS DEL REPORTE CSV:
  - tipo_cambio: ELIMINADO | NUEVO | MODIFICADO
  - clave: ID unico del registro
  - campos_modificados: Que campos cambiaron
  - valor_anterior: Valores antes
  - valor_nuevo: Valores despues

UBICACION REPORTES:
  C:/Ciencia de Datos/hashados/control/diferencias/
""")

print("="*70)
print("Ejemplo completado!")
print("="*70)
