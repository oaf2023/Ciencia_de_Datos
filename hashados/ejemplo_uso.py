"""
Ejemplos de uso del sistema de hashing.

Demuestra diferentes formas de integrar el sistema de control
de integridad en scripts existentes.
"""

import pandas as pd
from pathlib import Path
import sys

# Agregar directorio padre al path para importar módulos
sys.path.insert(0, str(Path(__file__).parent.parent))

from hashados.hash_control import HashControlador
from hashados.utils import (
    generar_query_sql,
    leer_historial_completo,
    obtener_estadisticas_control,
    formatear_fecha_rango,
    validar_columnas_clave
)


def ejemplo_1_basico():
    """
    Ejemplo 1: Uso básico con datos de prueba.
    """
    print("\n" + "="*60)
    print("EJEMPLO 1: Uso Básico")
    print("="*60)
    
    # Crear datos de prueba
    df = pd.DataFrame({
        'Fecha': ['2024-12-01', '2024-12-02', '2024-12-03'],
        'Cliente': ['CLI001', 'CLI002', 'CLI003'],
        'Producto': ['PRD123', 'PRD456', 'PRD789'],
        'Monto': [1500.50, 2300.75, 980.00],
        'Cantidad': [10.0, 15.5, 8.0]
    })
    
    print(f"\nDataFrame de prueba:")
    print(df)
    
    # Inicializar controlador
    controlador = HashControlador()
    
    # Procesar tabla
    resultado = controlador.procesar_tabla(
        df=df,
        pais="Chile",
        tabla="VentasEjemplo",
        columnas_clave=['Fecha', 'Cliente', 'Producto'],
        columnas_float=['Monto', 'Cantidad']
    )
    
    # Mostrar resultado
    print(f"\n📊 Resultado:")
    print(f"  Hash: {resultado['hash_nuevo'][:32]}...")
    print(f"  Versión: {resultado['version']}")
    print(f"  Registros: {resultado['total_registros']}")
    print(f"  Estado: {resultado['verificacion']['resultado']}")
    print(f"  Mensaje: {resultado['verificacion']['mensaje']}")


def ejemplo_2_deteccion_modificacion():
    """
    Ejemplo 2: Detectar modificación entre dos versiones.
    """
    print("\n" + "="*60)
    print("EJEMPLO 2: Detección de Modificación")
    print("="*60)
    
    # Versión 1 (datos originales)
    df_v1 = pd.DataFrame({
        'ID': [1, 2, 3],
        'Nombre': ['Producto A', 'Producto B', 'Producto C'],
        'Precio': [100.0, 200.0, 300.0]
    })
    
    # Versión 2 (con modificación)
    df_v2 = pd.DataFrame({
        'ID': [1, 2, 3],
        'Nombre': ['Producto A', 'Producto B', 'Producto C'],
        'Precio': [100.0, 205.0, 300.0]  # ← Precio ID=2 modificado
    })
    
    controlador = HashControlador()
    
    # Primera carga
    print("\n1️⃣ Primera carga (v1):")
    resultado_v1 = controlador.procesar_tabla(
        df=df_v1,
        pais="Test",
        tabla="ProductosEjemplo",
        columnas_clave=['ID'],
        columnas_float=['Precio']
    )
    print(f"  {resultado_v1['verificacion']['mensaje']}")
    
    # Segunda carga (con modificación)
    print("\n2️⃣ Segunda carga (v2 - con modificación):")
    resultado_v2 = controlador.procesar_tabla(
        df=df_v2,
        pais="Test",
        tabla="ProductosEjemplo",
        columnas_clave=['ID'],
        columnas_float=['Precio'],
        df_anterior=df_v1  # ← Permite comparar diferencias
    )
    print(f"  {resultado_v2['verificacion']['mensaje']}")
    
    if resultado_v2['verificacion']['resultado'] == 'MODIFICADO':
        print(f"\n⚠️ Modificación detectada!")
        if resultado_v2['diferencias_path']:
            print(f"  Ver reporte: {resultado_v2['diferencias_path']}")
            
            # Leer y mostrar diferencias
            diferencias = pd.read_csv(resultado_v2['diferencias_path'])
            print(f"\n📋 Diferencias encontradas:")
            print(diferencias.to_string(index=False))


def ejemplo_3_integracion_sql_server():
    """
    Ejemplo 3: Integración con SQL Server (pseudocódigo).
    
    NOTA: Requiere conexión a SQL Server real.
    """
    print("\n" + "="*60)
    print("EJEMPLO 3: Integración SQL Server (pseudocódigo)")
    print("="*60)
    
    # Generar query
    query = generar_query_sql(
        tabla="facGC_VtClienteProducto",
        pais="Chile",
        dias=90,
        campo_fecha='Fecha',
        campo_pais='Pais'
    )
    
    print(f"\nQuery generado:")
    print(query)
    
    print("\n# Pseudocódigo de integración:")
    print("""
import pyodbc
from hashados.hash_control import HashControlador

# 1. Conectar
conn = pyodbc.connect('DRIVER={SQL Server};SERVER=...;DATABASE=...;Trusted_Connection=yes;')

# 2. Descargar datos
df = pd.read_sql(query, conn)

# 3. Verificar integridad
controlador = HashControlador()
resultado = controlador.procesar_tabla(
    df=df,
    pais="Chile",
    tabla="facGC_VtClienteProducto",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto', 'Cantidad', 'Precio']
)

# 4. Actuar según resultado
if resultado['verificacion']['resultado'] == 'OK':
    # Sin modificaciones - Continuar con actualización incremental
    df.to_csv("datos_actualizados.csv", index=False)
    print("✅ Datos actualizados correctamente")
    
elif resultado['verificacion']['resultado'] == 'MODIFICADO':
    # Modificación detectada - Alertar
    print(f"❌ {resultado['verificacion']['mensaje']}")
    print(f"Ver diferencias: {resultado['diferencias_path']}")
    # Decidir manualmente: aceptar, rechazar o investigar
    
else:
    # Primer control
    print("✅ Control inicial guardado")
    df.to_csv("datos_iniciales.csv", index=False)
""")


def ejemplo_4_estadisticas():
    """
    Ejemplo 4: Consultar estadísticas del sistema.
    """
    print("\n" + "="*60)
    print("EJEMPLO 4: Estadísticas del Sistema")
    print("="*60)
    
    # Obtener estadísticas
    stats = obtener_estadisticas_control()
    
    print(f"\n📊 Estadísticas del Sistema de Control:")
    print(f"  Total controles guardados: {stats['total_registros']}")
    print(f"  Tablas únicas: {stats['tablas_unicas']}")
    print(f"  Países únicos: {stats['paises_unicos']}")
    print(f"  Última actualización: {stats['ultima_actualizacion']}")
    print(f"  Modificaciones detectadas: {stats['modificaciones_detectadas']}")
    
    # Leer historial
    historial = leer_historial_completo()
    
    if not historial.empty:
        print(f"\n📜 Historial Completo ({len(historial)} registros):")
        print(historial[['pais', 'tabla', 'version', 'estado', 'timestamp']].tail(10).to_string(index=False))


def ejemplo_5_validaciones():
    """
    Ejemplo 5: Validaciones y manejo de errores.
    """
    print("\n" + "="*60)
    print("EJEMPLO 5: Validaciones y Errores")
    print("="*60)
    
    # DataFrame de prueba
    df = pd.DataFrame({
        'Fecha': ['2024-12-01', '2024-12-02'],
        'Cliente': ['CLI001', 'CLI002'],
        'Monto': [100.0, 200.0]
    })
    
    # Test 1: Validar columnas clave existen
    print("\n1️⃣ Validar columnas clave:")
    try:
        validar_columnas_clave(df, ['Fecha', 'Cliente'])
        print("  ✅ Columnas válidas")
    except ValueError as e:
        print(f"  ❌ Error: {e}")
    
    # Test 2: Validar columnas inexistentes
    print("\n2️⃣ Validar columna inexistente:")
    try:
        validar_columnas_clave(df, ['Fecha', 'ID_Inexistente'])
        print("  ✅ Columnas válidas")
    except ValueError as e:
        print(f"  ❌ Error esperado: {e}")
    
    # Test 3: Hashes consistentes
    print("\n3️⃣ Verificar consistencia de hash:")
    controlador = HashControlador()
    
    df_norm1 = controlador.normalizar_dataframe(df, columnas_clave=['Fecha'])
    df_norm2 = controlador.normalizar_dataframe(df, columnas_clave=['Fecha'])
    
    hash1 = controlador.calcular_hash(df_norm1)
    hash2 = controlador.calcular_hash(df_norm2)
    
    if hash1 == hash2:
        print(f"  ✅ Hashes consistentes: {hash1[:32]}...")
    else:
        print(f"  ❌ Hashes diferentes (error)")


def ejemplo_6_comparacion_detallada():
    """
    Ejemplo 6: Comparación detallada de diferencias.
    """
    print("\n" + "="*60)
    print("EJEMPLO 6: Comparación Detallada")
    print("="*60)
    
    # Versión anterior
    df_anterior = pd.DataFrame({
        'ID': [1, 2, 3, 4],
        'Nombre': ['A', 'B', 'C', 'D'],
        'Valor': [100, 200, 300, 400]
    })
    
    # Versión nueva con varios tipos de cambios
    df_nuevo = pd.DataFrame({
        'ID': [1, 2, 3, 5],  # 4 eliminado, 5 agregado
        'Nombre': ['A', 'B Modified', 'C', 'E'],  # B modificado
        'Valor': [100, 200, 350, 500]  # C modificado
    })
    
    controlador = HashControlador()
    
    # Comparar
    diferencias = controlador.comparar_dataframes(
        df_anterior=df_anterior,
        df_nuevo=df_nuevo,
        columnas_clave=['ID']
    )
    
    print(f"\n📋 Diferencias Detectadas ({len(diferencias)} cambios):")
    print(diferencias.to_string(index=False))
    
    # Resumen por tipo
    print(f"\n📊 Resumen:")
    for tipo in diferencias['tipo_cambio'].unique():
        count = len(diferencias[diferencias['tipo_cambio'] == tipo])
        print(f"  {tipo}: {count}")


def ejemplo_7_decorador():
    """
    Ejemplo 7: Patrón decorador para integración automática.
    """
    print("\n" + "="*60)
    print("EJEMPLO 7: Patrón Decorador")
    print("="*60)
    
    def con_verificacion_hash(pais, tabla, columnas_clave):
        """Decorador para agregar verificación automática."""
        def decorador(func):
            def wrapper(*args, **kwargs):
                # Ejecutar función original
                df = func(*args, **kwargs)
                
                # Verificar integridad
                controlador = HashControlador()
                resultado = controlador.procesar_tabla(
                    df=df,
                    pais=pais,
                    tabla=tabla,
                    columnas_clave=columnas_clave
                )
                
                # Mostrar resultado
                print(f"\n🔍 Verificación automática:")
                print(f"  {resultado['verificacion']['mensaje']}")
                
                # Retornar df + resultado
                return df, resultado
            return wrapper
        return decorador
    
    # Uso del decorador
    @con_verificacion_hash(
        pais="Chile",
        tabla="VentasDecorador",
        columnas_clave=['ID']
    )
    def descargar_ventas():
        """Función de ejemplo que retorna DataFrame."""
        return pd.DataFrame({
            'ID': [1, 2, 3],
            'Monto': [100, 200, 300]
        })
    
    # Ejecutar función decorada
    print("\nEjecutando función con decorador...")
    df, resultado = descargar_ventas()
    
    print(f"\n✅ Función ejecutada correctamente")
    print(f"  DataFrame shape: {df.shape}")
    print(f"  Versión: {resultado['version']}")


def main():
    """
    Ejecuta todos los ejemplos.
    """
    print("\n")
    print("╔" + "="*58 + "╗")
    print("║" + " "*15 + "EJEMPLOS DE USO - HASHING" + " "*16 + "║")
    print("╚" + "="*58 + "╝")
    
    ejemplos = [
        ("Básico", ejemplo_1_basico),
        ("Detección Modificación", ejemplo_2_deteccion_modificacion),
        ("SQL Server", ejemplo_3_integracion_sql_server),
        ("Estadísticas", ejemplo_4_estadisticas),
        ("Validaciones", ejemplo_5_validaciones),
        ("Comparación Detallada", ejemplo_6_comparacion_detallada),
        ("Decorador", ejemplo_7_decorador)
    ]
    
    for i, (nombre, funcion) in enumerate(ejemplos, 1):
        try:
            funcion()
        except Exception as e:
            print(f"\n❌ Error en ejemplo {i} ({nombre}): {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*60)
    print("✅ Todos los ejemplos ejecutados")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
