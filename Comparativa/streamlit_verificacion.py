"""
Aplicación Streamlit para verificación de datos ERP.
Permite comparar SQL Server vs Snowflake con interfaz gráfica.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import os
import sys

# Importar funciones del script de verificación
from verificar_erp_snowflake import (
    verificar_pais,
    verificar_todos_paises,
    configurar_logging
)

# Configuración de la página
st.set_page_config(
    page_title="Verificación ERP - SQL Server vs Snowflake",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Verificación de Datos ERP")
st.markdown("Compara datos entre SQL Server y Snowflake con logging detallado")

# Sidebar para configuración
st.sidebar.header("⚙️ Configuración")

# Selección de países
todos_paises = ['CHILE', 'PERU', 'COLOMBIA', 'ECUADOR']
paises_seleccionados = st.sidebar.multiselect(
    "Países a verificar:",
    options=todos_paises,
    default=todos_paises
)

# Rango de fechas
col1, col2 = st.sidebar.columns(2)
with col1:
    fecha_inicio = st.date_input(
        "Fecha inicio:",
        value=datetime.now() - timedelta(days=30),
        max_value=datetime.now()
    )
with col2:
    fecha_fin = st.date_input(
        "Fecha fin:",
        value=datetime.now(),
        max_value=datetime.now()
    )

# Opciones avanzadas
st.sidebar.markdown("---")
st.sidebar.subheader("Opciones avanzadas")
verbose = st.sidebar.checkbox("Mostrar logs detallados", value=True)
guardar_log = st.sidebar.checkbox("Guardar log en archivo", value=True)

# Botón de verificación
if st.sidebar.button("🚀 Ejecutar Verificación", type="primary"):
    if not paises_seleccionados:
        st.error("⚠️ Selecciona al menos un país")
    else:
        # Crear contenedor para logs en tiempo real
        log_container = st.empty()
        status_container = st.empty()
        
        # Progress bar
        progress_bar = st.progress(0)
        progress_text = st.empty()
        
        try:
            # Configurar logging
            if guardar_log:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                log_file = f'verificacion_streamlit_{timestamp}.log'
            else:
                log_file = None
            
            # Convertir fechas a string
            fecha_ini_str = fecha_inicio.strftime('%Y-%m-%d')
            fecha_fin_str = fecha_fin.strftime('%Y-%m-%d')
            
            status_container.info(f"🔄 Procesando {len(paises_seleccionados)} países...")
            
            # Ejecutar verificación
            resultados, log_path = verificar_todos_paises(
                fecha_inicio=fecha_ini_str,
                fecha_fin=fecha_fin_str,
                paises=paises_seleccionados,
                verbose=False,  # No mostrar en consola, usar streamlit
                log_file=log_file
            )
            
            # Actualizar progress bar
            progress_bar.progress(100)
            progress_text.text("✅ Verificación completada")
            
            # Leer y mostrar log si existe
            if guardar_log and os.path.exists(log_path):
                with open(log_path, 'r', encoding='utf-8') as f:
                    log_content = f.read()
                
                with st.expander("📄 Ver Log Completo", expanded=False):
                    st.code(log_content, language='log')
                
                # Botón de descarga
                st.download_button(
                    label="⬇️ Descargar Log",
                    data=log_content,
                    file_name=f'verificacion_{timestamp}.log',
                    mime='text/plain'
                )
            
            # Mostrar resultados en tablas
            st.success(f"✅ Verificación completada - Log: {log_path if guardar_log else 'No guardado'}")
            
            # Crear DataFrame de resultados
            datos_tabla = []
            for r in resultados:
                datos_tabla.append({
                    'País': r['pais'],
                    'SQL Server': f"{r['sql_registros']:,}" if r['exito'] else 'ERROR',
                    'Snowflake': f"{r['snow_registros']:,}" if r['exito'] else 'ERROR',
                    'Diferencia': f"{r['diferencia']:,}" if r['exito'] else 'ERROR',
                    'Match': '✓ SI' if (r['exito'] and r['diferencia'] == 0) else '✗ NO',
                    'Estado': '✅ OK' if r['exito'] else '❌ ERROR'
                })
            
            df_resultados = pd.DataFrame(datos_tabla)
            
            # Mostrar tabla con estilo
            st.markdown("### 📊 Resultados por País")
            st.dataframe(
                df_resultados,
                use_container_width=True,
                hide_index=True
            )
            
            # Métricas generales
            st.markdown("### 📈 Métricas Generales")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                total_sql = sum(r['sql_registros'] for r in resultados if r['exito'])
                st.metric("Total SQL Server", f"{total_sql:,}")
            
            with col2:
                total_snow = sum(r['snow_registros'] for r in resultados if r['exito'])
                st.metric("Total Snowflake", f"{total_snow:,}")
            
            with col3:
                total_dif = total_sql - total_snow
                st.metric("Diferencia Total", f"{total_dif:,}")
            
            with col4:
                paises_ok = sum(1 for r in resultados if r['exito'] and r['diferencia'] == 0)
                st.metric("Países con Match", f"{paises_ok}/{len(resultados)}")
            
            # Detalles por país
            st.markdown("### 🔍 Detalles por País")
            
            tabs = st.tabs([r['pais'] for r in resultados])
            
            for i, (tab, resultado) in enumerate(zip(tabs, resultados)):
                with tab:
                    if resultado['exito']:
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.metric("Registros SQL", f"{resultado['sql_registros']:,}")
                            st.metric("Columnas", resultado['sql_columnas'])
                        
                        with col2:
                            st.metric("Registros Snowflake", f"{resultado['snow_registros']:,}")
                            delta = resultado['diferencia']
                            st.metric("Diferencia", f"{delta:,}", delta=delta)
                        
                        with col3:
                            st.metric("Período", f"{resultado['fecha_inicio']} → {resultado['fecha_fin']}")
                            match_status = "✅ Match perfecto" if delta == 0 else "⚠️ Diferencias detectadas"
                            st.info(match_status)
                        
                        # Mostrar muestra de datos si está disponible
                        if not resultado['dataframe'].empty:
                            with st.expander("Ver muestra de datos (primeras 100 filas)", expanded=False):
                                st.dataframe(resultado['dataframe'].head(100), use_container_width=True)
                    
                    else:
                        st.error(f"❌ Error procesando {resultado['pais']}")
                        if 'error' in resultado:
                            st.code(resultado['error'], language='text')
            
        except Exception as e:
            st.error(f"❌ Error durante la verificación: {str(e)}")
            import traceback
            with st.expander("Ver detalles del error"):
                st.code(traceback.format_exc())
        
        finally:
            progress_bar.empty()
            progress_text.empty()

# Información adicional
with st.sidebar.expander("ℹ️ Información", expanded=False):
    st.markdown("""
    **Script de Verificación ERP**
    
    Esta aplicación compara los datos entre:
    - **SQL Server**: Servidores Dynamics (IBMSQLN1)
    - **Snowflake**: Warehouse DEV_LND
    
    **Funcionalidades:**
    - ✅ Comparación de conteos de registros
    - ✅ Verificación de estructura de tablas
    - ✅ Logging detallado en archivo
    - ✅ Exportación de resultados
    - ✅ Visualización de diferencias
    
    **Uso:**
    1. Selecciona países
    2. Define rango de fechas
    3. Haz clic en "Ejecutar Verificación"
    4. Descarga el log si es necesario
    """)

# Pie de página
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: gray;'>"
    "Verificación ERP - SQL Server vs Snowflake | "
    f"Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    "</div>",
    unsafe_allow_html=True
)
