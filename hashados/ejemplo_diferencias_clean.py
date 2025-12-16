"""
Ejemplo completo: Cmo detectar y analizar diferencias entre versiones.

Demuestra:
1. Deteccin automtica de cambios
2. Generacin de reporte de diferencias
3. Anlisis detallado de modificaciones
4. Casos prcticos de uso

Autor: Ciencia de Datos
Fecha: 10 de diciembre de 2025
"""

import pandas as pd
from hash_control import HashControlador

print("="*70)
print("CMO ENCONTRAR DIFERENCIAS ENTRE VERSIONES")
print("="*70)

# ============================================================================
# CASO 1: Modificacin Simple (1 registro modificado)
# ============================================================================
print("\nCASO 1: Modificacion Simple - 1 Registro")
print("-"*70)

# Versin ANTERIOR (datos originales del 5 de diciembre)
df_anterior = pd.DataFrame({
    'Fecha': ['2024-12-05', '2024-12-06', '2024-12-07'],
    'Cliente': ['CLI001', 'CLI002', 'CLI003'],
    'Producto': ['PRD123', 'PRD456', 'PRD789'],
    'Monto': [1500.50, 2300.75, 980.00],
    'Cantidad': [10, 15, 8]
})

print("\n1. Datos ANTERIORES (primera descarga):")
print(df_anterior)

# Versin NUEVA (descarga de hoy - alguien modific el Monto del 6 de diciembre)
df_nuevo = pd.DataFrame({
    'Fecha': ['2024-12-05', '2024-12-06', '2024-12-07'],
    'Cliente': ['CLI001', 'CLI002', 'CLI003'],
    'Producto': ['PRD123', 'PRD456', 'PRD789'],
    'Monto': [1500.50, 2500.00, 980.00],  # <- Monto cambi de 2300.75 a 2500.00
    'Cantidad': [10, 15, 8]
})

print("\n2. Datos NUEVOS (descarga de hoy):")
print(df_nuevo)

# Inicializar controlador
controlador = HashControlador()

# PRIMERA EJECUCIN: Guardar control inicial
print("\n3. Primera ejecucion - Guardar control inicial:")
resultado1 = controlador.procesar_tabla(
    df=df_anterior,
    pais="Chile",
    tabla="Ventas",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto', 'Cantidad']
)
print(f"Estado: {resultado1['verificacion']['resultado']}")
print(f"Hash: {resultado1['hash_nuevo'][:16]}...")

# SEGUNDA EJECUCIN: Detectar modificacin
print("\n4 Segunda ejecucin - Detectar modificacin:")
resultado2 = controlador.procesar_tabla(
    df=df_nuevo,
    pais="Chile",
    tabla="Ventas",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto', 'Cantidad'],
    df_anterior=df_anterior  #  CLAVE: Proporcionar df_anterior para comparar
)

print(f"Estado: {resultado2['verificacion']['resultado']}")
print(f"Hash nuevo: {resultado2['hash_nuevo'][:16]}...")

# ANALIZAR DIFERENCIAS
if resultado2['verificacion']['resultado'] == 'MODIFICADO':
    print(f"\n {resultado2['verificacion']['mensaje']}")
    
    if resultado2['diferencias_path']:
        print(f"\n5 Reporte de diferencias guardado en:")
        print(f"   {resultado2['diferencias_path']}")
        
        # LEER REPORTE CSV
        diferencias = pd.read_csv(resultado2['diferencias_path'])
        
        print(f"\n6 DIFERENCIAS ENCONTRADAS:")
        print("-"*70)
        print(diferencias.to_string(index=False))
        
        # ANLISIS DETALLADO
        print(f"\n7 ANLISIS DETALLADO:")
        print("-"*70)
        
        for idx, row in diferencias.iterrows():
            print(f"\nRegistro #{idx + 1}:")
            print(f"  Tipo de cambio: {row['tipo_cambio']}")
            print(f"  Clave: {row['clave']}")
            print(f"  Campos modificados: {row['campos_modificados']}")
            print(f"  Valor anterior: {row['valor_anterior']}")
            print(f"  Valor nuevo: {row['valor_nuevo']}")
            
            # Interpretar cambio
            if row['tipo_cambio'] == 'MODIFICADO':
                print(f"\n   Interpretacin:")
                print(f"     El registro con {row['clave']} fue modificado retroactivamente.")
                print(f"     Campos afectados: {row['campos_modificados']}")

# ============================================================================
# CASO 2: Mltiples Cambios (eliminado, nuevo, modificado)
# ============================================================================
print("\n\n" + "="*70)
print(" CASO 2: Mltiples Cambios - Eliminado + Nuevo + Modificado")
print("-"*70)

# Versin ANTERIOR
df_anterior2 = pd.DataFrame({
    'ID': [1, 2, 3, 4],
    'Nombre': ['Producto A', 'Producto B', 'Producto C', 'Producto D'],
    'Precio': [100.0, 200.0, 300.0, 400.0],
    'Stock': [50, 30, 20, 10]
})

print("\n1 Datos ANTERIORES:")
print(df_anterior2)

# Versin NUEVA (con cambios mltiples)
df_nuevo2 = pd.DataFrame({
    'ID': [1, 2, 4, 5],  #  ID=3 eliminado, ID=5 nuevo
    'Nombre': ['Producto A', 'Producto B', 'Producto D', 'Producto E'],
    'Precio': [100.0, 250.0, 400.0, 500.0],  #  ID=2 precio cambi
    'Stock': [50, 30, 15, 25]  #  ID=4 stock cambi
})

print("\n2 Datos NUEVOS:")
print(df_nuevo2)
print("\nCambios realizados:")
print("  - ID=3 (Producto C) ELIMINADO")
print("  - ID=5 (Producto E) NUEVO")
print("  - ID=2 precio modificado: 200  250")
print("  - ID=4 stock modificado: 10  15")

# Primera ejecucin
print("\n3 Primera ejecucin:")
resultado3 = controlador.procesar_tabla(
    df=df_anterior2,
    pais="Chile",
    tabla="Inventario",
    columnas_clave=['ID'],
    columnas_float=['Precio']
)
print(f"Estado: {resultado3['verificacion']['resultado']}")

# Segunda ejecucin con cambios
print("\n4 Segunda ejecucin - Detectar mltiples cambios:")
resultado4 = controlador.procesar_tabla(
    df=df_nuevo2,
    pais="Chile",
    tabla="Inventario",
    columnas_clave=['ID'],
    columnas_float=['Precio'],
    df_anterior=df_anterior2
)

print(f"Estado: {resultado4['verificacion']['resultado']}")

if resultado4['verificacion']['resultado'] == 'MODIFICADO':
    print(f"\n {resultado4['verificacion']['mensaje']}")
    
    if resultado4['diferencias_path']:
        print(f"\n5 Reporte de diferencias:")
        print(f"   {resultado4['diferencias_path']}")
        
        diferencias2 = pd.read_csv(resultado4['diferencias_path'])
        
        print(f"\n6 TODAS LAS DIFERENCIAS:")
        print("-"*70)
        print(diferencias2.to_string(index=False))
        
        # RESUMEN POR TIPO
        print(f"\n7 RESUMEN POR TIPO DE CAMBIO:")
        print("-"*70)
        
        eliminados = diferencias2[diferencias2['tipo_cambio'] == 'ELIMINADO']
        nuevos = diferencias2[diferencias2['tipo_cambio'] == 'NUEVO']
        modificados = diferencias2[diferencias2['tipo_cambio'] == 'MODIFICADO']
        
        print(f"\n REGISTROS ELIMINADOS ({len(eliminados)}):")
        if len(eliminados) > 0:
            for idx, row in eliminados.iterrows():
                print(f"   - {row['clave']}: {row['valor_anterior']}")
        
        print(f"\n REGISTROS NUEVOS ({len(nuevos)}):")
        if len(nuevos) > 0:
            for idx, row in nuevos.iterrows():
                print(f"   + {row['clave']}: {row['valor_nuevo']}")
        
        print(f"\n REGISTROS MODIFICADOS ({len(modificados)}):")
        if len(modificados) > 0:
            for idx, row in modificados.iterrows():
                print(f"   ~ {row['clave']}")
                print(f"     Campos: {row['campos_modificados']}")
                print(f"     Antes: {row['valor_anterior']}")
                print(f"     Ahora: {row['valor_nuevo']}")

# ============================================================================
# CASO 3: Integracin en Flujo Real
# ============================================================================
print("\n\n" + "="*70)
print(" CASO 3: Flujo Completo en Aplicacin Real")
print("-"*70)

print("""
# PSEUDOCDIGO - Integracin en tu aplicacin Streamlit

import streamlit as st
from hash_control import HashControlador
import pandas as pd

# 1. Usuario descarga tabla desde SQL Server
df_actual = descargar_tabla_sql(tabla, pais, dias=90)

# 2. Verificar integridad
controlador = HashControlador()

# Obtener versin anterior (si existe en cach/archivo)
df_anterior = None
archivo_cache = f"cache/{tabla}_{pais}_anterior.parquet"
if os.path.exists(archivo_cache):
    df_anterior = pd.read_parquet(archivo_cache)

# 3. Procesar con verificacin
resultado = controlador.procesar_tabla(
    df=df_actual,
    pais=pais,
    tabla=tabla,
    columnas_clave=obtener_columnas_clave(tabla),
    columnas_float=obtener_columnas_float(tabla),
    df_anterior=df_anterior  #  Permite detectar diferencias
)

# 4. Actuar segn resultado
if resultado['verificacion']['resultado'] == 'MODIFICADO':
    #  ALERTA: Datos histricos modificados
    st.warning(f" {resultado['verificacion']['mensaje']}")
    
    if resultado['diferencias_path']:
        # Mostrar diferencias en Streamlit
        st.subheader(" Diferencias Detectadas")
        
        diferencias = pd.read_csv(resultado['diferencias_path'])
        
        # Filtros interactivos
        tipo_filtro = st.selectbox(
            "Filtrar por tipo:",
            ["Todos", "ELIMINADO", "NUEVO", "MODIFICADO"]
        )
        
        if tipo_filtro != "Todos":
            diferencias = diferencias[diferencias['tipo_cambio'] == tipo_filtro]
        
        # Mostrar tabla
        st.dataframe(diferencias)
        
        # Opciones de accin
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button(" Aceptar Cambios"):
                # Guardar nueva versin como referencia
                df_actual.to_parquet(archivo_cache)
                st.success("Cambios aceptados")
        
        with col2:
            if st.button(" Rechazar y Alertar"):
                enviar_alerta_email(tabla, pais, diferencias)
                st.error("Alerta enviada a responsables")
        
        with col3:
            if st.button(" Descargar Reporte"):
                st.download_button(
                    "Descargar CSV",
                    data=diferencias.to_csv(index=False),
                    file_name=f"diferencias_{tabla}_{pais}.csv"
                )

elif resultado['verificacion']['resultado'] == 'OK':
    #  Sin modificaciones - Continuar normal
    st.success(f" {resultado['verificacion']['mensaje']}")
    
    # Guardar versin actual para prxima comparacin
    df_actual.to_parquet(archivo_cache)
    
    # Continuar con procesamiento normal
    procesar_dashboard(df_actual)

else:
    #  Primer control (INICIAL)
    st.info(f" {resultado['verificacion']['mensaje']}")
    
    # Guardar primera versin
    df_actual.to_parquet(archivo_cache)
    procesar_dashboard(df_actual)
""")

# ============================================================================
# RESUMEN FINAL
# ============================================================================
print("\n" + "="*70)
print(" RESUMEN: Cmo Encontrar Diferencias")
print("="*70)

print("""
 PASOS CLAVE:

1. Guardar df_anterior (primera descarga):
   - En archivo: df.to_parquet("cache/tabla_anterior.parquet")
   - En variable: df_anterior = df.copy()

2. Procesar con df_anterior para comparar:
   resultado = controlador.procesar_tabla(
       df=df_nuevo,
       ...,
       df_anterior=df_anterior  #  CLAVE: Proporcionar anterior
   )

3. Verificar si hay modificaciones:
   if resultado['verificacion']['resultado'] == 'MODIFICADO':
       # Hay cambios

4. Leer reporte CSV de diferencias:
   if resultado['diferencias_path']:
       diferencias = pd.read_csv(resultado['diferencias_path'])

5. Analizar diferencias:
   - tipo_cambio: 'ELIMINADO', 'NUEVO', 'MODIFICADO'
   - clave: Valores de columnas_clave del registro
   - campos_modificados: Qu campos cambiaron
   - valor_anterior: Valores antes
   - valor_nuevo: Valores despus

 UBICACIN REPORTES:
   C:/Ciencia de Datos/hashados/control/diferencias/
   Formato: diferencias_PAIS_TABLA_TIMESTAMP.csv

 CAMPOS DEL REPORTE CSV:
   - tipo_cambio: ELIMINADO | NUEVO | MODIFICADO
   - clave: Identificador nico del registro (join de columnas_clave)
   - campos_modificados: Lista de campos que cambiaron
   - valor_anterior: Dict con valores anteriores
   - valor_nuevo: Dict con valores nuevos
""")

print("="*70)
print(" Ejemplos completados. Revisa los reportes generados en:")
print("   C:/Ciencia de Datos/hashados/control/diferencias/")
print("="*70)
