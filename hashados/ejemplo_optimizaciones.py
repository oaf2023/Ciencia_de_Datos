"""
Ejemplos de uso de optimizaciones del sistema de hashing.

Demuestra:
1. Procesamiento paralelo de tablas (ThreadPoolExecutor)
2. Caché de hashes (evita recálculos)
3. Sampling (detección rápida con muestra del 10%)
4. Lazy comparison (solo compara si hash difiere)

Autor: Ciencia de Datos
Fecha: 10 de diciembre de 2025
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from hash_control import HashControlador
import time

def generar_datos_ejemplo(nombre_tabla, pais, n_filas=100000):
    """Genera DataFrame de ejemplo con datos sintéticos."""
    fechas = pd.date_range(
        end=datetime.now(),
        periods=n_filas,
        freq='1H'
    )
    
    df = pd.DataFrame({
        'Fecha': fechas,
        'Pais': pais,
        'Cliente': [f'CLI{i%1000:04d}' for i in range(n_filas)],
        'Producto': [f'PRD{i%500:03d}' for i in range(n_filas)],
        'Cantidad': np.random.randint(1, 100, n_filas),
        'Precio': np.round(np.random.uniform(10, 1000, n_filas), 2),
        'Monto': np.round(np.random.uniform(100, 50000, n_filas), 2)
    })
    
    return df

print("="*70)
print("DEMOSTRACIÓN DE OPTIMIZACIONES - Sistema de Hashing")
print("="*70)
print()

# Inicializar controlador
controlador = HashControlador()

# ============================================================================
# 1. CACHÉ DE HASHES - Evita recálculos
# ============================================================================
print("\n1️⃣ CACHÉ DE HASHES - Evita recálculos")
print("-"*70)

df_test = generar_datos_ejemplo("test", "Chile", n_filas=50000)

# Primera vez (sin caché)
inicio = time.time()
hash1 = controlador.calcular_hash(df_test, usar_cache=True)
duracion1 = time.time() - inicio
print(f"Primera vez (sin caché): {duracion1:.3f} seg")

# Segunda vez (con caché)
inicio = time.time()
hash2 = controlador.calcular_hash(df_test, usar_cache=True)
duracion2 = time.time() - inicio
print(f"Segunda vez (CON caché): {duracion2:.3f} seg")
print(f"✅ Aceleración: {duracion1/duracion2:.1f}x más rápido")
print(f"Hashes idénticos: {hash1 == hash2}")

# Limpiar caché
controlador.limpiar_cache()
print("Caché limpiado")

# ============================================================================
# 2. SAMPLING - Detección rápida con muestra del 10%
# ============================================================================
print("\n2️⃣ SAMPLING - Detección rápida con muestra del 10%")
print("-"*70)

df_ventas = generar_datos_ejemplo("Ventas", "Chile", n_filas=200000)

# Modo normal (hash completo)
inicio = time.time()
resultado_completo = controlador.procesar_tabla(
    df=df_ventas,
    pais="Chile",
    tabla="Ventas_Completo",
    columnas_clave=['Fecha', 'Cliente'],
    columnas_float=['Monto', 'Precio']
)
duracion_completo = time.time() - inicio
print(f"Modo COMPLETO: {duracion_completo:.3f} seg")

# Modo rápido (sampling 10%)
inicio = time.time()
resultado_rapido = controlador.procesar_tabla_rapido(
    df=df_ventas,
    pais="Chile",
    tabla="Ventas_Rapido",
    columnas_clave=['Fecha', 'Cliente'],
    columnas_float=['Monto', 'Precio'],
    sample_size=0.1
)
duracion_rapido = time.time() - inicio
print(f"Modo RÁPIDO:    {duracion_rapido:.3f} seg")
print(f"✅ Aceleración: {duracion_completo/duracion_rapido:.1f}x más rápido")
print(f"Resultado rápido: {resultado_rapido.get('modo', 'completo')}")

# ============================================================================
# 3. LAZY COMPARISON - Solo compara si hash difiere
# ============================================================================
print("\n3️⃣ LAZY COMPARISON - Solo compara si hash difiere")
print("-"*70)

df_facturacion = generar_datos_ejemplo("Facturacion", "Peru", n_filas=150000)

# Primera ejecución (INICIAL - no hay comparación)
inicio = time.time()
resultado1 = controlador.procesar_tabla(
    df=df_facturacion,
    pais="Peru",
    tabla="Facturacion",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto', 'Precio']
)
duracion1 = time.time() - inicio
print(f"Primera ejecución (INICIAL): {duracion1:.3f} seg")
print(f"Estado: {resultado1['verificacion']['resultado']}")

# Segunda ejecución (OK - hash idéntico, NO compara diferencias)
inicio = time.time()
resultado2 = controlador.procesar_tabla(
    df=df_facturacion,  # Mismo DataFrame
    pais="Peru",
    tabla="Facturacion",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto', 'Precio']
)
duracion2 = time.time() - inicio
print(f"Segunda ejecución (OK - sin cambios): {duracion2:.3f} seg")
print(f"Estado: {resultado2['verificacion']['resultado']}")
print(f"✅ Lazy comparison: NO ejecutó comparación de diferencias")

# Tercera ejecución (MODIFICADO - hash difiere, SÍ compara diferencias)
df_modificado = df_facturacion.copy()
df_modificado.loc[0:100, 'Monto'] *= 1.05  # Modificar 100 registros
print("\nModificando 100 registros...")

inicio = time.time()
resultado3 = controlador.procesar_tabla(
    df=df_modificado,
    pais="Peru",
    tabla="Facturacion",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto', 'Precio'],
    df_anterior=df_facturacion  # Proporcionar df_anterior para comparar
)
duracion3 = time.time() - inicio
print(f"Tercera ejecución (MODIFICADO): {duracion3:.3f} seg")
print(f"Estado: {resultado3['verificacion']['resultado']}")
print(f"✅ Lazy comparison: SÍ ejecutó comparación (hash difiere)")
if resultado3['diferencias_path']:
    print(f"Reporte diferencias: {resultado3['diferencias_path']}")

# ============================================================================
# 4. PROCESAMIENTO PARALELO - 4 tablas simultáneas
# ============================================================================
print("\n4️⃣ PROCESAMIENTO PARALELO - 4 tablas simultáneas")
print("-"*70)

# Generar 4 tablas de diferentes países
tablas_config = []

for pais in ['Chile', 'Peru', 'Uruguay', 'Argentina']:
    df = generar_datos_ejemplo("VentasGlobales", pais, n_filas=80000)
    tablas_config.append({
        'df': df,
        'pais': pais,
        'tabla': 'VentasGlobales',
        'columnas_clave': ['Fecha', 'Cliente'],
        'columnas_float': ['Monto', 'Precio', 'Cantidad']
    })

# Procesamiento SECUENCIAL (uno por uno)
print("\nModo SECUENCIAL (uno por uno):")
inicio = time.time()
for config in tablas_config:
    controlador.procesar_tabla(
        df=config['df'],
        pais=config['pais'],
        tabla=config['tabla'],
        columnas_clave=config['columnas_clave'],
        columnas_float=config['columnas_float']
    )
duracion_secuencial = time.time() - inicio
print(f"Duración secuencial: {duracion_secuencial:.2f} seg")

# Limpiar para re-procesar
import os
if os.path.exists("C:/Ciencia de Datos/hashados/control/control.jsonl"):
    # Backup del control actual
    import shutil
    shutil.copy(
        "C:/Ciencia de Datos/hashados/control/control.jsonl",
        "C:/Ciencia de Datos/hashados/control/control_backup.jsonl"
    )
    os.remove("C:/Ciencia de Datos/hashados/control/control.jsonl")

# Procesamiento PARALELO (4 threads simultáneos)
print("\nModo PARALELO (4 workers):")
inicio = time.time()
resultados_paralelo = controlador.procesar_tablas_paralelo(
    tablas_config=tablas_config,
    max_workers=4,
    modo_rapido=False
)
duracion_paralelo = time.time() - inicio

print(f"\n✅ Aceleración paralelo: {duracion_secuencial/duracion_paralelo:.1f}x más rápido")
print(f"Tiempo promedio por tabla (paralelo): {duracion_paralelo/4:.2f} seg")

# Mostrar resultados
print("\nResultados por tabla:")
for clave, resultado in resultados_paralelo.items():
    estado = resultado['verificacion']['resultado']
    emoji = '✅' if estado == 'INICIAL' or estado == 'OK' else '⚠️'
    print(f"  {emoji} {clave}: {estado} - {resultado['total_registros']} registros")

# ============================================================================
# 5. COMBINACIÓN: Paralelo + Modo Rápido
# ============================================================================
print("\n5️⃣ COMBINACIÓN: Procesamiento Paralelo + Modo Rápido")
print("-"*70)

# Re-procesar con modo rápido
print("\nModo PARALELO + RÁPIDO (4 workers + sampling 10%):")
inicio = time.time()
resultados_paralelo_rapido = controlador.procesar_tablas_paralelo(
    tablas_config=tablas_config,
    max_workers=4,
    modo_rapido=True  # ← Activar modo rápido
)
duracion_paralelo_rapido = time.time() - inicio

print(f"\n✅ Aceleración total: {duracion_secuencial/duracion_paralelo_rapido:.1f}x más rápido que secuencial")
print(f"✅ Aceleración vs paralelo normal: {duracion_paralelo/duracion_paralelo_rapido:.1f}x")

# ============================================================================
# RESUMEN FINAL
# ============================================================================
print("\n" + "="*70)
print("RESUMEN DE OPTIMIZACIONES")
print("="*70)

print(f"""
1. Caché de Hashes:
   - Ahorro: {duracion1/duracion2:.1f}x en recálculos
   - Uso: Ideal para testing y descargas repetidas

2. Sampling (10%):
   - Ahorro: ~{duracion_completo/duracion_rapido:.1f}x en detección rápida
   - Uso: Primera pasada rápida, luego hash completo si difiere

3. Lazy Comparison:
   - Solo compara diferencias si hash difiere
   - Uso: Automático - ahorra tiempo cuando datos no cambian

4. Procesamiento Paralelo:
   - Ahorro: {duracion_secuencial/duracion_paralelo:.1f}x con 4 workers
   - Uso: Procesar múltiples tablas/países simultáneamente

5. Combinación (Paralelo + Rápido):
   - Ahorro total: {duracion_secuencial/duracion_paralelo_rapido:.1f}x
   - Uso: Modo óptimo para verificaciones diarias de 11 tablas
""")

print("="*70)
print("✅ Demostración completada")
print("="*70)
