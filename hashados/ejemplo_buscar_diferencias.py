"""
Ejemplo: Configurar búsqueda de diferencias (buscar_diferencias=0/1)

Demuestra cómo usar el parámetro buscar_diferencias para controlar
si el sistema debe comparar diferencias detalladas o solo detectar cambios con hash.

Casos de uso:
- Tablas grandes (5M filas): buscar_diferencias=0 → Solo hash (30 seg vs 90 seg)
- Tablas críticas (100K filas): buscar_diferencias=1 → Análisis completo (2 seg)
"""

import pandas as pd
from pathlib import Path
from hash_control import HashControlador
from utils import cargar_config_tablas, obtener_buscar_diferencias

# Inicializar controlador
controlador = HashControlador()

# ====================================================================
# EJEMPLO 1: Configurar buscar_diferencias manualmente (override)
# ====================================================================

print("\n" + "="*70)
print("EJEMPLO 1: Override manual - Tabla grande (solo hash)")
print("="*70)

# Datos de prueba (simula tabla con 5M filas)
df_grande = pd.DataFrame({
    'Fecha': pd.date_range('2024-01-01', periods=100000, freq='H'),
    'Cliente': ['CLI001'] * 100000,
    'Producto': ['PROD001'] * 100000,
    'Cantidad': [10] * 100000,
    'Monto': [150.5] * 100000
})

print(f"DataFrame: {len(df_grande):,} filas")

# Procesar con buscar_diferencias=0 (solo hash, no compara)
resultado = controlador.procesar_tabla(
    df=df_grande,
    pais="Chile",
    tabla="VentasHistorico",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto'],
    buscar_diferencias=0  # ← Solo detecta cambio, NO compara diferencias
)

print(f"\n✅ Resultado: {resultado['verificacion']['resultado']}")
print(f"   Mensaje: {resultado['verificacion']['mensaje']}")
print(f"   Diferencias CSV: {resultado.get('diferencias_path', 'NO generado')}")

# ====================================================================
# EJEMPLO 2: Usar configuración desde config_tablas.json
# ====================================================================

print("\n" + "="*70)
print("EJEMPLO 2: Leer buscar_diferencias desde config_tablas.json")
print("="*70)

# Cargar configuración
config = cargar_config_tablas("config_tablas.json")

# Datos de prueba para tabla crítica
df_critica = pd.DataFrame({
    'Fecha': pd.date_range('2024-01-01', periods=1000, freq='D'),
    'Cliente': [f'CLI{i:03d}' for i in range(1000)],
    'Producto': ['PROD001'] * 1000,
    'Cantidad': [5] * 1000,
    'Monto': [75.25] * 1000
})

print(f"DataFrame: {len(df_critica):,} filas")

# Buscar configuración para tabla específica
tabla_nombre = "facGC_VtClienteProducto"
buscar_dif = obtener_buscar_diferencias(tabla_nombre, config)

print(f"\n⚙️ Config para '{tabla_nombre}': buscar_diferencias={buscar_dif}")

# Procesar usando valor de config
resultado = controlador.procesar_tabla(
    df=df_critica,
    pais="Chile",
    tabla=tabla_nombre,
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto'],
    buscar_diferencias=buscar_dif  # ← Desde config (1 = buscar diferencias)
)

print(f"\n✅ Resultado: {resultado['verificacion']['resultado']}")
print(f"   Mensaje: {resultado['verificacion']['mensaje']}")
print(f"   Diferencias CSV: {resultado.get('diferencias_path', 'NO generado')}")

# ====================================================================
# EJEMPLO 3: Procesamiento paralelo con config
# ====================================================================

print("\n" + "="*70)
print("EJEMPLO 3: Paralelo con buscar_diferencias por tabla")
print("="*70)

# Preparar config para paralelo
tablas_config = []

for tabla_conf in config['tablas']:
    tabla_nombre = tabla_conf['nombre']
    
    # Simular datos (en producción, cargarías desde SQL/CSV)
    df_tabla = pd.DataFrame({
        'Fecha': pd.date_range('2024-01-01', periods=500, freq='D'),
        'Cliente': [f'CLI{i:03d}' for i in range(500)],
        'Producto': ['PROD001'] * 500,
        'Monto': [100.0] * 500
    })
    
    # Obtener buscar_diferencias de config
    buscar_dif = obtener_buscar_diferencias(tabla_nombre, config)
    
    for pais in tabla_conf.get('paises', ['Chile']):
        tablas_config.append({
            'df': df_tabla,
            'pais': pais,
            'tabla': tabla_nombre,
            'columnas_clave': tabla_conf['columnas_clave'],
            'columnas_float': tabla_conf.get('columnas_float'),
            'buscar_diferencias': buscar_dif  # ← Pasar config
        })

print(f"\n🔧 Procesando {len(tablas_config)} tablas en paralelo...")

resultados = controlador.procesar_tablas_paralelo(
    tablas_config=tablas_config,
    max_workers=4,
    modo_rapido=False
)

print(f"\n✅ Resultados:")
for clave, resultado in resultados.items():
    estado = resultado['verificacion']['resultado']
    tiene_dif = resultado.get('diferencias_path') is not None
    print(f"   {clave}: {estado} | Diferencias CSV: {'SÍ' if tiene_dif else 'NO'}")

# ====================================================================
# EJEMPLO 4: Comparación de performance
# ====================================================================

print("\n" + "="*70)
print("EJEMPLO 4: Comparación de performance (buscar_diferencias=0 vs 1)")
print("="*70)

import time

# DataFrame mediano para comparar
df_test = pd.DataFrame({
    'Fecha': pd.date_range('2024-01-01', periods=50000, freq='H'),
    'Cliente': ['CLI001'] * 50000,
    'Producto': ['PROD001'] * 50000,
    'Monto': [100.0] * 50000
})

print(f"DataFrame test: {len(df_test):,} filas")

# Test 1: Solo hash (buscar_diferencias=0)
print("\n🕒 Test 1: buscar_diferencias=0 (solo hash)")
inicio = time.time()
resultado1 = controlador.procesar_tabla(
    df=df_test,
    pais="Chile",
    tabla="TestPerformance",
    columnas_clave=['Fecha', 'Cliente'],
    columnas_float=['Monto'],
    buscar_diferencias=0
)
duracion1 = time.time() - inicio
print(f"   ⏱️ Duración: {duracion1:.2f} segundos")

# Modificar datos para segunda ejecución
df_test_modificado = df_test.copy()
df_test_modificado.loc[0:10, 'Monto'] = 999.99  # Cambiar 11 filas

# Test 2: Con diferencias (buscar_diferencias=1)
print("\n🕒 Test 2: buscar_diferencias=1 (con diferencias)")
inicio = time.time()
resultado2 = controlador.procesar_tabla(
    df=df_test_modificado,
    pais="Chile",
    tabla="TestPerformance",
    columnas_clave=['Fecha', 'Cliente'],
    columnas_float=['Monto'],
    df_anterior=df_test,  # Pasar anterior para comparar
    buscar_diferencias=1
)
duracion2 = time.time() - inicio
print(f"   ⏱️ Duración: {duracion2:.2f} segundos")
print(f"   📄 Diferencias CSV: {resultado2.get('diferencias_path', 'N/A')}")

# Comparación
print(f"\n📊 Comparación:")
print(f"   buscar_diferencias=0: {duracion1:.2f} seg")
print(f"   buscar_diferencias=1: {duracion2:.2f} seg")
print(f"   Diferencia: {duracion2 - duracion1:.2f} seg ({((duracion2/duracion1 - 1)*100):.1f}% más lento)")

print("\n" + "="*70)
print("✅ Ejemplos completados")
print("="*70)

print("""
RESUMEN:
--------
1. buscar_diferencias=0: Solo detecta cambio (hash) - MÁS RÁPIDO
   - Ideal para tablas grandes (5M+ filas)
   - Solo alerta "MODIFICADO", sin CSV de diferencias
   
2. buscar_diferencias=1: Detecta Y compara diferencias - ANÁLISIS COMPLETO
   - Ideal para tablas críticas (100K filas)
   - Genera CSV con diferencias detalladas
   
3. Configuración flexible:
   - Por tabla en config_tablas.json: "buscar_diferencias": 0/1
   - Default global: "buscar_diferencias_default": 1
   - Override manual en código: buscar_diferencias=0
   
4. Lectura automática con utils.obtener_buscar_diferencias(tabla, config)
""")
