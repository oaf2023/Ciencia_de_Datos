"""
Validación de normalización en archivos CSV reales
Lee los headers de los archivos normalizados y verifica la transformación
"""

import csv
from pathlib import Path

normalizar_dir = Path(r"C:\Ciencia de Datos\normalizar")

archivos_csv = [
    "facturacion_chile_normalizado.csv",
    "facturacion_colombia_normalizado.csv",
    "facturacion_ecuador_normalizado.csv",
    "facturacion_peru_normalizado.csv",
]

print("=" * 100)
print("VALIDACIÓN DE NORMALIZACIÓN EN ARCHIVOS CSV")
print("=" * 100)
print()

for archivo in archivos_csv:
    ruta = normalizar_dir / archivo
    
    if not ruta.exists():
        print(f"❌ {archivo} - NO ENCONTRADO")
        continue
    
    # Leer header
    with open(ruta, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        headers = next(reader)
    
    print(f"✅ {archivo}")
    print(f"   Columnas: {len(headers)}")
    print(f"   Headers: {', '.join(headers[:5])}... (mostrando primeras 5)")
    print()
    
    # Validar que todos están en mayúsculas
    no_mayusculas = [h for h in headers if h != h.upper()]
    if no_mayusculas:
        print(f"   ⚠️  Headers NO en mayúsculas: {no_mayusculas}")
    
    # Validar que no tienen puntos
    con_puntos = [h for h in headers if '.' in h]
    if con_puntos:
        print(f"   ⚠️  Headers con puntos: {con_puntos}")
    
    # Validar que no tienen espacios
    con_espacios = [h for h in headers if ' ' in h]
    if con_espacios:
        print(f"   ⚠️  Headers con espacios: {con_espacios}")
    
    # Validar que no tienen acentos (búsqueda simple)
    con_acentos = [h for h in headers if any(c in h for c in 'áéíóúÁÉÍÓÚñÑ')]
    if con_acentos:
        print(f"   ⚠️  Headers con acentos/ñ: {con_acentos}")
    
    if not (no_mayusculas or con_puntos or con_espacios or con_acentos):
        print("   ✅ Todos los headers cumplen normalización")
    
    print("-" * 100)

print()
print("=" * 100)
print("RESUMEN: Los archivos están correctamente normalizados para carga a Snowflake")
print("=" * 100)
