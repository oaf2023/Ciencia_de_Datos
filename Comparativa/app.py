"""
Aplicación Streamlit para comparar y verificar datos de facturación.

Incluye dos modos:
1. Comparación: Compara cantidades vendidas entre SQL Server, Snowflake ERP y Snowflake Sellin
2. Verificación ERP: Verifica integridad de datos ERP entre SQL Server y Snowflake
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import os
import traceback
from data_extractor import (
    comparar_fuentes, 
    configurar_logging as config_log_comparacion, 
    consolidar_datos_geograficos,
    __version__ as comp_version
)
from verificar_erp_snowflake import verificar_pais, verificar_todos_paises, configurar_logging, __version__ as verif_version
import time
import io
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud
import matplotlib.pyplot as plt

# Configuración de la página
st.set_page_config(
    page_title="Sistema de Comparación y Verificación",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Mostrar versión de los módulos
st.sidebar.caption(f"🔧 Verificador v{verif_version} | Comparador v{comp_version}")

# Sidebar para configuración
st.sidebar.header("⚙️ Configuración")

# Selector de modo
modo = st.sidebar.radio(
    "🎯 Modo de Operación",
    ["📊 Comparación Facturación", "🔍 Verificación ERP"],
    help="Selecciona el modo de operación"
)

st.sidebar.markdown("---")

# Selector de fechas
col1, col2 = st.sidebar.columns(2)
with col1:
    fecha_inicio = st.date_input(
        "Fecha Inicio",
        value=datetime.now() - timedelta(days=30),
        max_value=datetime.now()
    )
with col2:
    fecha_fin = st.date_input(
        "Fecha Fin",
        value=datetime.now(),
        max_value=datetime.now()
    )

# Validar fechas
if fecha_inicio >= fecha_fin:
    st.sidebar.error("❌ La fecha de inicio debe ser anterior a la fecha de fin")
    st.stop()

# Convertir a string
fecha_inicio_str = fecha_inicio.strftime('%Y-%m-%d')
fecha_fin_str = fecha_fin.strftime('%Y-%m-%d')

st.sidebar.markdown(f"**Periodo:** {fecha_inicio_str} a {fecha_fin_str}")

# Selector de países
paises = st.sidebar.multiselect(
    "Seleccionar Países",
    options=['CHILE', 'PERU', 'COLOMBIA', 'ECUADOR'],
    default=['CHILE', 'PERU', 'COLOMBIA', 'ECUADOR']
)

if not paises:
    st.warning("⚠️ Selecciona al menos un país")
    st.stop()

# Configuración adicional según modo
if modo == "🔍 Verificación ERP":
    st.sidebar.markdown("---")
    st.sidebar.subheader("🛠️ Opciones de Verificación")
    verbose_mode = st.sidebar.checkbox("Modo verbose (detallado)", value=True)
    guardar_log = st.sidebar.checkbox("Guardar log en archivo", value=True)

# Botón para ejecutar según modo
boton_label = "🚀 Ejecutar Comparación" if modo == "📊 Comparación Facturación" else "🔍 Ejecutar Verificación"
if st.sidebar.button(boton_label, type="primary"):
    st.session_state['ejecutar'] = True
    st.session_state['fecha_inicio'] = fecha_inicio_str
    st.session_state['fecha_fin'] = fecha_fin_str
    st.session_state['paises'] = paises
    st.session_state['modo'] = modo
    if modo == "🔍 Verificación ERP":
        st.session_state['verbose_mode'] = verbose_mode
        st.session_state['guardar_log'] = guardar_log

# ============================================================================
# MODO: COMPARACIÓN FACTURACIÓN
# ============================================================================
if 'ejecutar' in st.session_state and st.session_state['ejecutar'] and st.session_state.get('modo') == "📊 Comparación Facturación":
    
    st.title("📊 Comparativa de Facturación por País")
    st.markdown("---")
    
    # Configurar logging si se solicitó guardar
    log_file = None
    if st.session_state.get('guardar_log', False):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = f"logs/comparacion_facturacion_{timestamp}.log"
        config_log_comparacion(log_file=log_file, verbose=False)
        st.info(f"📄 Guardando log en: `{log_file}`")
    else:
        # Configurar solo para consola
        config_log_comparacion(log_file=None, verbose=True)
    
    # Crear tabs por país
    tabs = st.tabs([f"🌎 {pais}" for pais in paises])
    
    for idx, pais in enumerate(paises):
        with tabs[idx]:
            st.header(f"Comparativa {pais}")
            
            with st.spinner(f"Extrayendo datos de {pais}..."):
                try:
                    # Extraer y comparar datos
                    df_comp = comparar_fuentes(
                        pais,
                        st.session_state['fecha_inicio'],
                        st.session_state['fecha_fin']
                    )
                    
                    # Métricas generales
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        total_sql = df_comp['CANTIDAD_SQL'].sum()
                        st.metric(
                            "Total SQL Server",
                            f"{total_sql:,.0f}",
                            help="Cantidad total en SQL Server"
                        )
                    
                    with col2:
                        total_erp = df_comp['CANTIDAD_ERP'].sum()
                        dif_erp = total_erp - total_sql
                        pct_erp = (dif_erp / total_sql * 100) if total_sql > 0 else 0
                        st.metric(
                            "Total Snowflake ERP",
                            f"{total_erp:,.0f}",
                            f"{dif_erp:+,.0f} ({pct_erp:+.2f}%)",
                            help="Cantidad total en Snowflake ERP"
                        )
                    
                    with col3:
                        total_sellin = df_comp['CANTIDAD_SELLIN'].sum()
                        dif_sellin = total_sellin - total_sql
                        pct_sellin = (dif_sellin / total_sql * 100) if total_sql > 0 else 0
                        st.metric(
                            "Total Snowflake Sellin",
                            f"{total_sellin:,.0f}",
                            f"{dif_sellin:+,.0f} ({pct_sellin:+.2f}%)",
                            help="Cantidad total en Snowflake Sellin (datos sucursales)"
                        )
                    
                    with col4:
                        productos_unicos = df_comp['EAN'].nunique()
                        st.metric(
                            "Productos Únicos",
                            f"{productos_unicos:,}",
                            help="Cantidad de productos únicos en el periodo"
                        )
                    
                    st.markdown("---")
                    
                    # Tabla de comparación
                    st.subheader("📋 Detalle por Producto")
                    
                    # Filtros
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        buscar = st.text_input(
                            "🔍 Buscar producto (EAN o Descripción)",
                            key=f"buscar_{pais}"
                        )
                    with col2:
                        mostrar_solo_diferencias = st.checkbox(
                            "Solo con diferencias",
                            value=False,
                            key=f"filtro_{pais}"
                        )
                    
                    # Aplicar filtros
                    df_filtrado = df_comp.copy()
                    
                    if buscar:
                        df_filtrado = df_filtrado[
                            df_filtrado['EAN'].astype(str).str.contains(buscar, case=False, na=False) |
                            df_filtrado['DESCRIPCION'].astype(str).str.contains(buscar, case=False, na=False)
                        ]
                    
                    if mostrar_solo_diferencias:
                        df_filtrado = df_filtrado[
                            (df_filtrado['DIF_SQL_ERP'] != 0) |
                            (df_filtrado['DIF_SQL_SELLIN'] != 0) |
                            (df_filtrado['DIF_ERP_SELLIN'] != 0)
                        ]
                    
                    # Formatear DataFrame para mostrar
                    df_display = df_filtrado[[
                        'EAN', 'DESCRIPCION', 'NUM_MES', 'ANIO',
                        'CANTIDAD_SQL', 'CANTIDAD_ERP', 'CANTIDAD_SELLIN',
                        'DIF_SQL_ERP', 'DIF_SQL_SELLIN', 'DIF_ERP_SELLIN'
                    ]].copy()
                    
                    # Renombrar columnas para mejor visualización
                    df_display.columns = [
                        'EAN', 'Descripción', 'Mes', 'Año',
                        'Cant. SQL', 'Cant. ERP', 'Cant. Sellin',
                        'Dif SQL-ERP', 'Dif SQL-Sellin', 'Dif ERP-Sellin'
                    ]
                    
                    # Mostrar tabla
                    st.dataframe(
                        df_display,
                        use_container_width=True,
                        height=400,
                        hide_index=True
                    )
                    
                    st.caption(f"Total de registros: {len(df_filtrado):,}")
                    
                    # Botón para exportar
                    st.markdown("---")
                    col1, col2 = st.columns([1, 4])
                    
                    with col1:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        filename = f"comparacion_{pais}_{timestamp}.csv"
                        filepath = os.path.join("resultados", filename)
                        
                        # Guardar CSV
                        df_comp.to_csv(filepath, index=False, encoding='utf-8-sig')
                        
                        # Botón de descarga
                        with open(filepath, 'rb') as f:
                            st.download_button(
                                label="⬇️ Descargar CSV",
                                data=f,
                                file_name=filename,
                                mime="text/csv",
                                key=f"download_{pais}"
                            )
                    
                    with col2:
                        st.success(f"✅ Datos guardados en: {filepath}")
                    
                except Exception as e:
                    st.error(f"❌ Error procesando {pais}: {str(e)}")
                    import traceback
                    with st.expander("Ver detalles del error"):
                        st.code(traceback.format_exc())
    
    # Resumen consolidado
    st.markdown("---")
    st.header("📊 Resumen Consolidado")
    
    try:
        resumen_data = []
        productos_data = []  # Para gráficos de productos
        
        for pais in paises:
            df_comp = comparar_fuentes(
                pais,
                st.session_state['fecha_inicio'],
                st.session_state['fecha_fin']
            )
            
            resumen_data.append({
                'País': pais,
                'Total SQL Server': df_comp['CANTIDAD_SQL'].sum(),
                'Total Snowflake ERP': df_comp['CANTIDAD_ERP'].sum(),
                'Total Snowflake Sellin': df_comp['CANTIDAD_SELLIN'].sum(),
                'Dif SQL-ERP': df_comp['DIF_SQL_ERP'].sum(),
                'Dif SQL-Sellin': df_comp['DIF_SQL_SELLIN'].sum(),
                'Productos': df_comp['EAN'].nunique()
            })
            
            # Agregar datos de productos con país
            df_comp['País'] = pais
            productos_data.append(df_comp[['País', 'EAN', 'DESCRIPCION', 'CANTIDAD_SQL', 'CANTIDAD_ERP', 'CANTIDAD_SELLIN', 'DIF_SQL_ERP', 'DIF_SQL_SELLIN']])
        
        df_resumen = pd.DataFrame(resumen_data)
        df_productos_todos = pd.concat(productos_data, ignore_index=True) if productos_data else pd.DataFrame()
        
        # ===== TABLA RESUMEN =====
        st.subheader("📋 Tabla Resumen por País")
        st.dataframe(df_resumen, use_container_width=True, hide_index=True)
        
        # ===== VISUALIZACIONES =====
        if not df_productos_todos.empty:
            st.markdown("---")
            st.subheader("📈 Visualizaciones")
            
            # Crear tabs para organizar gráficos
            tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
                "📊 Top Productos Comprados", 
                "☁️ Nube de Productos", 
                "🌍 Comparativa por País",
                "🔍 Análisis de Diferencias",
                "🗺️ Análisis Geográfico",
                "🏙️ Análisis por Ciudades"
            ])
            
            # ===== TAB 1: TOP PRODUCTOS COMPRADOS =====
            with tab1:
                st.markdown("### 🏆 Top Productos Más Comprados (SQL Server)")
                
                # Control de filtros
                col1, col2 = st.columns([2, 1])
                with col1:
                    pais_filtro = st.selectbox(
                        "Filtrar por país:",
                        ["Todos"] + paises,
                        key="filtro_pais_top"
                    )
                with col2:
                    top_n = st.slider("Mostrar top:", 5, 50, 15, key="top_n_productos")
                
                # Filtrar datos
                df_filtrado = df_productos_todos if pais_filtro == "Todos" else df_productos_todos[df_productos_todos['País'] == pais_filtro]
                
                # Agrupar y obtener top productos
                top_productos = df_filtrado.groupby('DESCRIPCION')['CANTIDAD_SQL'].sum().nlargest(top_n).reset_index()
                
                # Gráfico de barras
                fig_barras = px.bar(
                    top_productos,
                    x='CANTIDAD_SQL',
                    y='DESCRIPCION',
                    orientation='h',
                    title=f"Top {top_n} Productos Más Comprados {f'({pais_filtro})' if pais_filtro != 'Todos' else '(Todos los Países)'}",
                    labels={'CANTIDAD_SQL': 'Cantidad Total', 'DESCRIPCION': 'Producto'},
                    color='CANTIDAD_SQL',
                    color_continuous_scale='Blues'
                )
                fig_barras.update_layout(height=max(400, top_n * 25), showlegend=False)
                st.plotly_chart(fig_barras, use_container_width=True)
                
                # Mostrar tabla de datos
                with st.expander("📊 Ver datos en tabla"):
                    st.dataframe(top_productos, use_container_width=True, hide_index=True)
            
            # ===== TAB 2: NUBE DE PALABRAS =====
            with tab2:
                st.markdown("### ☁️ Nube de Productos Más Vendidos")
                
                pais_filtro_wc = st.selectbox(
                    "Filtrar por país:",
                    ["Todos"] + paises,
                    key="filtro_pais_wordcloud"
                )
                
                # Filtrar datos
                df_wc = df_productos_todos if pais_filtro_wc == "Todos" else df_productos_todos[df_productos_todos['País'] == pais_filtro_wc]
                
                try:
                    # Crear diccionario de frecuencias (filtrar valores > 0)
                    productos_freq = df_wc.groupby('DESCRIPCION')['CANTIDAD_SQL'].sum()
                    productos_freq = productos_freq[productos_freq > 0].to_dict()
                    
                    if productos_freq and sum(productos_freq.values()) > 0:
                        # Generar wordcloud
                        wordcloud = WordCloud(
                            width=1200,
                            height=600,
                            background_color='white',
                            colormap='viridis',
                            relative_scaling=0.5,
                            min_font_size=10
                        ).generate_from_frequencies(productos_freq)
                        
                        # Mostrar wordcloud
                        fig_wc, ax = plt.subplots(figsize=(15, 8))
                        ax.imshow(wordcloud, interpolation='bilinear')
                        ax.axis('off')
                        ax.set_title(f'Productos Más Vendidos {f"({pais_filtro_wc})" if pais_filtro_wc != "Todos" else "(Todos los Países)"}', 
                                    fontsize=16, pad=20)
                        st.pyplot(fig_wc)
                        
                        st.info("💡 El tamaño de cada producto representa la cantidad total vendida")
                    else:
                        st.warning(f"⚠️ No hay datos con cantidades > 0 para generar la nube de palabras{' en ' + pais_filtro_wc if pais_filtro_wc != 'Todos' else ''}. Intenta seleccionar otro país o fuente de datos.")
                except Exception as e:
                    st.error(f"Error generando nube de palabras: {str(e)}")
                    st.warning(f"No se pudo generar la nube de palabras para {pais_filtro_wc}. Verifica que haya datos disponibles.")
            
            # ===== TAB 3: COMPARATIVA POR PAÍS =====
            with tab3:
                st.markdown("### 🌍 Comparativa de Fuentes por País")
                
                # Gráfico de barras agrupadas
                df_comparativa = df_resumen.melt(
                    id_vars=['País'],
                    value_vars=['Total SQL Server', 'Total Snowflake ERP', 'Total Snowflake Sellin'],
                    var_name='Fuente',
                    value_name='Cantidad'
                )
                
                fig_comparativa = px.bar(
                    df_comparativa,
                    x='País',
                    y='Cantidad',
                    color='Fuente',
                    barmode='group',
                    title='Comparativa de Cantidades por País y Fuente',
                    labels={'Cantidad': 'Cantidad Total'},
                    color_discrete_map={
                        'Total SQL Server': '#1f77b4',
                        'Total Snowflake ERP': '#ff7f0e',
                        'Total Snowflake Sellin': '#2ca02c'
                    }
                )
                fig_comparativa.update_layout(height=500)
                st.plotly_chart(fig_comparativa, use_container_width=True)
                
                # Treemap por país y producto
                st.markdown("#### 🗺️ Distribución de Productos por País (Treemap)")
                
                top_para_treemap = st.slider("Productos por país:", 5, 20, 10, key="top_treemap")
                
                # Obtener top productos por país
                df_treemap_list = []
                for pais in paises:
                    df_pais = df_productos_todos[df_productos_todos['País'] == pais]
                    top_pais = df_pais.nlargest(top_para_treemap, 'CANTIDAD_SQL')[['País', 'DESCRIPCION', 'CANTIDAD_SQL']]
                    df_treemap_list.append(top_pais)
                
                df_treemap = pd.concat(df_treemap_list, ignore_index=True)
                
                fig_treemap = px.treemap(
                    df_treemap,
                    path=['País', 'DESCRIPCION'],
                    values='CANTIDAD_SQL',
                    title=f'Distribución de Top {top_para_treemap} Productos por País',
                    color='CANTIDAD_SQL',
                    color_continuous_scale='RdYlGn'
                )
                fig_treemap.update_layout(height=600)
                st.plotly_chart(fig_treemap, use_container_width=True)
            
            # ===== TAB 4: ANÁLISIS DE DIFERENCIAS =====
            with tab4:
                st.markdown("### 🔍 Análisis de Diferencias entre Fuentes")
                
                # Scatter plot: SQL vs ERP
                st.markdown("#### SQL Server vs Snowflake ERP")
                
                fig_scatter_erp = px.scatter(
                    df_productos_todos,
                    x='CANTIDAD_SQL',
                    y='CANTIDAD_ERP',
                    color='País',
                    hover_data=['DESCRIPCION', 'DIF_SQL_ERP'],
                    title='Comparación SQL Server vs Snowflake ERP',
                    labels={'CANTIDAD_SQL': 'Cantidad SQL Server', 'CANTIDAD_ERP': 'Cantidad Snowflake ERP'},
                    opacity=0.6
                )
                
                # Agregar línea diagonal (perfecta concordancia)
                max_val = max(df_productos_todos['CANTIDAD_SQL'].max(), df_productos_todos['CANTIDAD_ERP'].max())
                fig_scatter_erp.add_trace(
                    go.Scatter(
                        x=[0, max_val],
                        y=[0, max_val],
                        mode='lines',
                        name='Concordancia Perfecta',
                        line=dict(color='red', dash='dash')
                    )
                )
                
                fig_scatter_erp.update_layout(height=500)
                st.plotly_chart(fig_scatter_erp, use_container_width=True)
                
                st.info("💡 Los puntos cerca de la línea roja indican concordancia entre fuentes. Puntos alejados muestran diferencias.")
                
                # Scatter plot: SQL vs Sellin
                st.markdown("#### SQL Server vs Snowflake Sellin")
                
                fig_scatter_sellin = px.scatter(
                    df_productos_todos,
                    x='CANTIDAD_SQL',
                    y='CANTIDAD_SELLIN',
                    color='País',
                    hover_data=['DESCRIPCION', 'DIF_SQL_SELLIN'],
                    title='Comparación SQL Server vs Snowflake Sellin',
                    labels={'CANTIDAD_SQL': 'Cantidad SQL Server', 'CANTIDAD_SELLIN': 'Cantidad Snowflake Sellin'},
                    opacity=0.6
                )
                
                max_val_sellin = max(df_productos_todos['CANTIDAD_SQL'].max(), df_productos_todos['CANTIDAD_SELLIN'].max())
                fig_scatter_sellin.add_trace(
                    go.Scatter(
                        x=[0, max_val_sellin],
                        y=[0, max_val_sellin],
                        mode='lines',
                        name='Concordancia Perfecta',
                        line=dict(color='red', dash='dash')
                    )
                )
                
                fig_scatter_sellin.update_layout(height=500)
                st.plotly_chart(fig_scatter_sellin, use_container_width=True)
                
                # Histograma de diferencias
                st.markdown("#### 📊 Distribución de Diferencias")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    fig_hist_erp = px.histogram(
                        df_productos_todos,
                        x='DIF_SQL_ERP',
                        title='Diferencias SQL - ERP',
                        labels={'DIF_SQL_ERP': 'Diferencia', 'count': 'Frecuencia'},
                        color_discrete_sequence=['#ff7f0e']
                    )
                    fig_hist_erp.update_layout(height=400)
                    st.plotly_chart(fig_hist_erp, use_container_width=True)
                
                with col2:
                    fig_hist_sellin = px.histogram(
                        df_productos_todos,
                        x='DIF_SQL_SELLIN',
                        title='Diferencias SQL - Sellin',
                        labels={'DIF_SQL_SELLIN': 'Diferencia', 'count': 'Frecuencia'},
                        color_discrete_sequence=['#2ca02c']
                    )
                    fig_hist_sellin.update_layout(height=400)
                    st.plotly_chart(fig_hist_sellin, use_container_width=True)
            
            # ===== TAB 5: ANÁLISIS GEOGRÁFICO =====
            with tab5:
                st.markdown("### 🗺️ Análisis Geográfico de Ventas")
                
                # Selector de país para mapas individuales
                col1, col2 = st.columns(2)
                with col1:
                    vista_mapa = st.radio(
                        "Vista de mapas:",
                        ["📊 Vista Consolidada (Todos los Países)", "🌍 Vista Individual (Por País)"],
                        key="vista_mapa"
                    )
                
                with col2:
                    # Selector de fuente de datos para mapas
                    fuente_mapa = st.radio(
                        "Fuente de datos:",
                        ["Total SQL Server", "Total Snowflake ERP", "Total Snowflake Sellin"],
                        horizontal=True,
                        key="fuente_mapa"
                    )
                
                # Preparar datos geográficos
                # Coordenadas aproximadas de capitales/centros de países
                coordenadas_paises = {
                    'CHILE': {'lat': -33.4489, 'lon': -70.6693, 'iso': 'CHL'},
                    'PERU': {'lat': -12.0464, 'lon': -77.0428, 'iso': 'PER'},
                    'COLOMBIA': {'lat': 4.7110, 'lon': -74.0721, 'iso': 'COL'},
                    'ECUADOR': {'lat': -0.1807, 'lon': -78.4678, 'iso': 'ECU'}
                }
                
                # Agregar coordenadas al resumen
                df_geo = df_resumen.copy()
                df_geo['lat'] = df_geo['País'].map(lambda x: coordenadas_paises.get(x, {}).get('lat'))
                df_geo['lon'] = df_geo['País'].map(lambda x: coordenadas_paises.get(x, {}).get('lon'))
                df_geo['iso_alpha'] = df_geo['País'].map(lambda x: coordenadas_paises.get(x, {}).get('iso'))
                
                # Validar que hay datos para mapear
                if df_geo[fuente_mapa].sum() == 0:
                    st.warning(f"⚠️ No hay datos disponibles para {fuente_mapa}. Los mapas pueden no mostrar información.")
                
                st.markdown("---")
                
                # ===== VISTA CONSOLIDADA =====
                if vista_mapa == "📊 Vista Consolidada (Todos los Países)":
                    
                    # ===== MAPA 1: CHOROPLETH (COROPLETAS) =====
                    st.markdown("#### 🌎 Mapa de Coropletas - Intensidad por País")
                    
                    fig_choropleth = px.choropleth(
                        df_geo,
                        locations='iso_alpha',
                        color=fuente_mapa,
                        hover_name='País',
                        hover_data={
                            'Total SQL Server': ':,',
                            'Total Snowflake ERP': ':,',
                            'Total Snowflake Sellin': ':,',
                            'Productos': True,
                            'iso_alpha': False
                        },
                        color_continuous_scale='Viridis',
                        scope='south america',
                        title=f'Distribución de Ventas por País ({fuente_mapa})',
                        labels={fuente_mapa: 'Cantidad Total'}
                    )
                    
                    fig_choropleth.update_geos(
                        showcountries=True,
                        countrycolor="lightgray",
                        showcoastlines=True,
                        coastlinecolor="gray",
                        projection_type="mercator",
                        lataxis_range=[-60, 15],
                        lonaxis_range=[-85, -30]
                    )
                    
                    fig_choropleth.update_layout(
                        height=600,
                        margin=dict(l=0, r=0, t=50, b=0)
                    )
                    
                    st.plotly_chart(fig_choropleth, use_container_width=True)
                    
                    st.info("💡 Los países más oscuros tienen mayor cantidad de ventas. Pasa el cursor sobre cada país para ver detalles.")
                    
                    # ===== MAPA 2: BURBUJAS PROPORCIONALES =====
                    st.markdown("#### 📍 Mapa de Burbujas - Comparativa Visual")
                    
                    fig_bubble = px.scatter_geo(
                        df_geo,
                        lat='lat',
                        lon='lon',
                        size=fuente_mapa,
                        color='País',
                        hover_name='País',
                        hover_data={
                            'Total SQL Server': ':,',
                            'Total Snowflake ERP': ':,',
                            'Total Snowflake Sellin': ':,',
                            'Productos': True,
                            'lat': False,
                            'lon': False
                        },
                        size_max=50,
                        title=f'Mapa de Burbujas - Ventas por País ({fuente_mapa})',
                        projection='natural earth',
                        scope='south america'
                    )
                    
                    fig_bubble.update_geos(
                        showcountries=True,
                        countrycolor="lightgray",
                        showcoastlines=True,
                        coastlinecolor="gray",
                        lataxis_range=[-60, 15],
                        lonaxis_range=[-85, -30],
                        bgcolor='rgba(240,240,240,0.5)'
                    )
                    
                    fig_bubble.update_layout(
                        height=600,
                        margin=dict(l=0, r=0, t=50, b=0)
                    )
                    
                    st.plotly_chart(fig_bubble, use_container_width=True)
                    
                    st.info("💡 El tamaño de cada burbuja es proporcional a la cantidad vendida. Países más grandes = más ventas.")
                
                # ===== VISTA INDIVIDUAL POR PAÍS =====
                else:
                    # Selector de país específico
                    pais_individual = st.selectbox(
                        "Seleccionar país para vista detallada:",
                        paises,
                        key="pais_individual_mapa"
                    )
                    
                    # Filtrar datos del país seleccionado
                    df_pais_individual = df_geo[df_geo['País'] == pais_individual]
                    
                    if df_pais_individual.empty:
                        st.warning(f"⚠️ No hay datos disponibles para {pais_individual}")
                    else:
                        # Obtener valor y coordenadas del país
                        valor_pais = df_pais_individual[fuente_mapa].values[0]
                        lat_pais = df_pais_individual['lat'].values[0]
                        lon_pais = df_pais_individual['lon'].values[0]
                        iso_pais = df_pais_individual['iso_alpha'].values[0]
                        productos_pais = df_pais_individual['Productos'].values[0]
                        
                        # Métricas del país
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("🌍 País", pais_individual)
                        with col2:
                            st.metric("📦 Cantidad Total", f"{valor_pais:,.0f}")
                        with col3:
                            st.metric("🏷️ Productos Únicos", f"{productos_pais:,}")
                        with col4:
                            sql_val = df_pais_individual['Total SQL Server'].values[0]
                            erp_val = df_pais_individual['Total Snowflake ERP'].values[0]
                            sellin_val = df_pais_individual['Total Snowflake Sellin'].values[0]
                            st.metric("📊 Fuentes Activas", f"{sum([sql_val > 0, erp_val > 0, sellin_val > 0])}/3")
                        
                        st.markdown("---")
                        
                        # ===== MAPA INDIVIDUAL: CHOROPLETH DEL PAÍS =====
                        st.markdown(f"#### 🗺️ Mapa de {pais_individual}")
                        
                        fig_pais_choropleth = px.choropleth(
                            df_pais_individual,
                            locations='iso_alpha',
                            color=fuente_mapa,
                            hover_name='País',
                            hover_data={
                                'Total SQL Server': ':,',
                                'Total Snowflake ERP': ':,',
                                'Total Snowflake Sellin': ':,',
                                'Productos': True,
                                'iso_alpha': False
                            },
                            color_continuous_scale='Teal',
                            scope='south america',
                            title=f'{pais_individual} - {fuente_mapa}: {valor_pais:,.0f}',
                            labels={fuente_mapa: 'Cantidad Total'}
                        )
                        
                        # Configurar zoom en el país seleccionado
                        zoom_config = {
                            'CHILE': {'lat_range': [-56, -17], 'lon_range': [-76, -66]},
                            'PERU': {'lat_range': [-18.5, 0], 'lon_range': [-81.5, -68]},
                            'COLOMBIA': {'lat_range': [-4.5, 13], 'lon_range': [-79, -66]},
                            'ECUADOR': {'lat_range': [-5, 2], 'lon_range': [-81, -75]}
                        }
                        
                        zoom = zoom_config.get(pais_individual, {'lat_range': [-60, 15], 'lon_range': [-85, -30]})
                        
                        fig_pais_choropleth.update_geos(
                            showcountries=True,
                            countrycolor="lightgray",
                            showcoastlines=True,
                            coastlinecolor="gray",
                            projection_type="mercator",
                            lataxis_range=zoom['lat_range'],
                            lonaxis_range=zoom['lon_range']
                        )
                        
                        fig_pais_choropleth.update_layout(
                            height=600,
                            margin=dict(l=0, r=0, t=50, b=0)
                        )
                        
                        st.plotly_chart(fig_pais_choropleth, use_container_width=True)
                        
                        # ===== GRÁFICO DE COMPARACIÓN DE FUENTES =====
                        st.markdown(f"#### 📊 Comparación de Fuentes - {pais_individual}")
                        
                        fuentes_data = pd.DataFrame({
                            'Fuente': ['SQL Server', 'Snowflake ERP', 'Snowflake Sellin'],
                            'Cantidad': [
                                df_pais_individual['Total SQL Server'].values[0],
                                df_pais_individual['Total Snowflake ERP'].values[0],
                                df_pais_individual['Total Snowflake Sellin'].values[0]
                            ]
                        })
                        
                        fig_fuentes = px.bar(
                            fuentes_data,
                            x='Fuente',
                            y='Cantidad',
                            title=f'Comparación de Fuentes de Datos - {pais_individual}',
                            labels={'Cantidad': 'Cantidad Total', 'Fuente': 'Fuente de Datos'},
                            color='Fuente',
                            color_discrete_map={
                                'SQL Server': '#1f77b4',
                                'Snowflake ERP': '#ff7f0e',
                                'Snowflake Sellin': '#2ca02c'
                            },
                            text='Cantidad'
                        )
                        
                        fig_fuentes.update_traces(texttemplate='%{text:,.0f}', textposition='outside')
                        fig_fuentes.update_layout(height=400, showlegend=False)
                        
                        st.plotly_chart(fig_fuentes, use_container_width=True)
                        
                        # ===== TOP PRODUCTOS DEL PAÍS =====
                        st.markdown(f"#### 🏆 Top 10 Productos en {pais_individual}")
                        
                        df_productos_pais = df_productos_todos[df_productos_todos['País'] == pais_individual]
                        
                        if not df_productos_pais.empty:
                            top_10_pais = df_productos_pais.nlargest(10, 'CANTIDAD_SQL')[['DESCRIPCION', 'CANTIDAD_SQL', 'CANTIDAD_ERP', 'CANTIDAD_SELLIN']]
                            
                            fig_top_productos = px.bar(
                                top_10_pais,
                                x='CANTIDAD_SQL',
                                y='DESCRIPCION',
                                orientation='h',
                                title=f'Top 10 Productos Más Vendidos - {pais_individual}',
                                labels={'CANTIDAD_SQL': 'Cantidad (SQL Server)', 'DESCRIPCION': 'Producto'},
                                color='CANTIDAD_SQL',
                                color_continuous_scale='Blues'
                            )
                            
                            fig_top_productos.update_layout(height=500)
                            st.plotly_chart(fig_top_productos, use_container_width=True)
                            
                            with st.expander("📋 Ver tabla de productos"):
                                st.dataframe(top_10_pais, use_container_width=True, hide_index=True)
                        else:
                            st.info(f"No hay datos de productos disponibles para {pais_individual}")
                
                # ===== MAPA 3: MAPA DE CALOR CON DENSIDAD (Solo Vista Consolidada) =====
                if vista_mapa == "📊 Vista Consolidada (Todos los Países)":
                    st.markdown("---")
                    st.markdown("#### 🔥 Mapa de Densidad - Comparativa Multi-Fuente")
                
                # Crear un mapa de densidad con las 3 fuentes
                fig_density = go.Figure()
                
                # Agregar trazas para cada fuente
                fuentes = ['Total SQL Server', 'Total Snowflake ERP', 'Total Snowflake Sellin']
                colores = ['#1f77b4', '#ff7f0e', '#2ca02c']
                
                for idx, fuente in enumerate(fuentes):
                    # Calcular tamaños con manejo de NaN y valores inválidos
                    max_val = df_geo[fuente].max()
                    if pd.isna(max_val) or max_val == 0:
                        sizes = [10] * len(df_geo)  # Tamaño por defecto
                    else:
                        sizes = (df_geo[fuente].fillna(0) / max_val * 50).tolist()
                        # Asegurar que no hay valores menores a 5 (para visibilidad)
                        sizes = [max(5, s) for s in sizes]
                    
                    fig_density.add_trace(go.Scattergeo(
                        lon=df_geo['lon'],
                        lat=df_geo['lat'],
                        mode='markers',
                        marker=dict(
                            size=sizes,
                            color=colores[idx],
                            opacity=0.6,
                            line=dict(width=1, color='white')
                        ),
                        text=df_geo['País'],
                        hovertemplate=(
                            '<b>%{text}</b><br>' +
                            f'{fuente}: ' + '%{marker.size:.0f}<br>' +
                            '<extra></extra>'
                        ),
                        name=fuente.replace('Total ', ''),
                        visible=(fuente == fuente_mapa)
                    ))
                
                # Crear botones para alternar entre fuentes
                buttons = []
                for idx, fuente in enumerate(fuentes):
                    visibility = [i == idx for i in range(len(fuentes))]
                    buttons.append(
                        dict(
                            label=fuente.replace('Total ', ''),
                            method='update',
                            args=[
                                {'visible': visibility},
                                {'title': f'Mapa de Densidad - {fuente}'}
                            ]
                        )
                    )
                
                fig_density.update_layout(
                    title=f'Mapa de Densidad - {fuente_mapa}',
                    geo=dict(
                        scope='south america',
                        projection_type='natural earth',
                        showcountries=True,
                        countrycolor='lightgray',
                        showcoastlines=True,
                        coastlinecolor='gray',
                        bgcolor='rgba(240,240,240,0.5)',
                        lataxis_range=[-60, 15],
                        lonaxis_range=[-85, -30]
                    ),
                    height=600,
                    margin=dict(l=0, r=0, t=50, b=0),
                    updatemenus=[
                        dict(
                            type='buttons',
                            direction='left',
                            buttons=buttons,
                            x=0.1,
                            y=1.15,
                            xanchor='left',
                            yanchor='top'
                        )
                    ]
                )
                
                st.plotly_chart(fig_density, use_container_width=True)
                
                st.info("💡 Usa los botones superiores para alternar entre fuentes de datos. Tamaño = intensidad de ventas.")
                
                # ===== PRODUCTO MÁS VENDIDO POR PAÍS (GEOGRÁFICO) =====
                if vista_mapa == "📊 Vista Consolidada (Todos los Países)":
                    st.markdown("---")
                    st.markdown("#### 🏆 Producto Top por País - Vista Geográfica")
                    
                    # Obtener producto top por país
                    top_por_pais = []
                    for pais in paises:
                        df_pais = df_productos_todos[df_productos_todos['País'] == pais]
                        # Filtrar solo productos con cantidad > 0
                        df_pais_con_datos = df_pais[df_pais['CANTIDAD_SQL'] > 0]
                        if not df_pais_con_datos.empty:
                            top_producto = df_pais_con_datos.nlargest(1, 'CANTIDAD_SQL').iloc[0]
                            top_por_pais.append({
                                'País': pais,
                                'Producto': top_producto['DESCRIPCION'][:40] + '...' if len(top_producto['DESCRIPCION']) > 40 else top_producto['DESCRIPCION'],
                                'Cantidad': top_producto['CANTIDAD_SQL'],
                                'lat': coordenadas_paises.get(pais, {}).get('lat'),
                                'lon': coordenadas_paises.get(pais, {}).get('lon')
                            })
                    
                    df_top_geo = pd.DataFrame(top_por_pais)
                    
                    if df_top_geo.empty:
                        st.warning("⚠️ No hay datos de productos con cantidades > 0 para mostrar en el mapa.")
                    else:
                        fig_top = px.scatter_geo(
                            df_top_geo,
                            lat='lat',
                            lon='lon',
                            size='Cantidad',
                            color='País',
                            hover_name='País',
                            hover_data={
                                'Producto': True,
                                'Cantidad': ':,',
                                'lat': False,
                                'lon': False
                            },
                            text='País',
                            size_max=40,
                            title='Producto Más Vendido por País',
                            projection='natural earth',
                            scope='south america'
                        )
                        
                        fig_top.update_traces(
                            textposition='top center',
                            marker=dict(line=dict(width=2, color='white'))
                        )
                        
                        fig_top.update_geos(
                            showcountries=True,
                            countrycolor="lightgray",
                            showcoastlines=True,
                            coastlinecolor="gray",
                            lataxis_range=[-60, 15],
                            lonaxis_range=[-85, -30],
                            bgcolor='rgba(240,240,240,0.5)'
                        )
                        
                        fig_top.update_layout(
                            height=600,
                            margin=dict(l=0, r=0, t=50, b=0)
                        )
                        
                        st.plotly_chart(fig_top, use_container_width=True)
                        
                        # Tabla resumen de productos top
                        with st.expander("📊 Ver tabla de productos top por país"):
                            st.dataframe(
                                df_top_geo[['País', 'Producto', 'Cantidad']],
                                use_container_width=True,
                                hide_index=True
                            )
            
            # ===== TAB 6: ANÁLISIS POR CIUDADES =====
            with tab6:
                st.markdown("### 🏙️ Análisis Detallado por Ciudades")
                
                st.info("🔄 Cargando datos geográficos enriquecidos desde Snowflake...")
                
                # Extraer datos geográficos
                with st.spinner("Extrayendo datos de clientes y ubicaciones..."):
                    df_geo_detalle = consolidar_datos_geograficos(
                        paises,
                        st.session_state['fecha_inicio'],
                        st.session_state['fecha_fin']
                    )
                
                if df_geo_detalle.empty:
                    st.warning("⚠️ No se pudieron obtener datos geográficos detallados.")
                    st.info("""
                    **Posibles causas:**
                    - La tabla `CATALOGO_CLIENTES` o `CATALOGO_CLIENTE` no existe en el esquema
                    - No hay datos en el período seleccionado
                    - Error de conexión a Snowflake
                    
                    **Solución:**
                    - Revisa los logs en la consola para más detalles
                    - Verifica que la tabla de clientes exista en el esquema ERP de cada país
                    - Asegúrate de que el período tenga datos disponibles
                    """)
                    
                    # Botón para ver logs
                    if log_file and os.path.exists(log_file):
                        with st.expander("📄 Ver logs de extracción"):
                            with open(log_file, 'r', encoding='utf-8') as f:
                                st.code(f.read(), language='log')
                else:
                    st.success(f"✅ Cargados {len(df_geo_detalle):,} registros con información geográfica")
                    
                    # Métricas principales
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("🏙️ Ciudades", f"{df_geo_detalle['CIUDAD'].nunique():,}")
                    with col2:
                        st.metric("🗺️ Estados/Regiones", f"{df_geo_detalle['ESTADO'].nunique():,}")
                    with col3:
                        st.metric("👥 Clientes", f"{df_geo_detalle['COD_CLIENTE'].nunique():,}")
                    with col4:
                        st.metric("📦 Productos", f"{df_geo_detalle['EAN'].nunique():,}")
                    
                    st.markdown("---")
                    
                    # Filtros
                    col1, col2 = st.columns(2)
                    with col1:
                        pais_seleccionado = st.selectbox(
                            "Seleccionar país:",
                            ["Todos"] + sorted(df_geo_detalle['PAIS_ORIGEN'].unique().tolist()),
                            key="pais_ciudad"
                        )
                    
                    # Filtrar por país
                    df_filtrado_ciudad = df_geo_detalle if pais_seleccionado == "Todos" else df_geo_detalle[df_geo_detalle['PAIS_ORIGEN'] == pais_seleccionado]
                    
                    with col2:
                        # Obtener ciudades del país seleccionado
                        ciudades_disponibles = sorted([c for c in df_filtrado_ciudad['CIUDAD'].dropna().unique() if c])
                        ciudad_seleccionada = st.selectbox(
                            "Seleccionar ciudad (opcional):",
                            ["Todas"] + ciudades_disponibles,
                            key="ciudad_filtro"
                        )
                    
                    # Filtrar por ciudad si se seleccionó
                    if ciudad_seleccionada != "Todas":
                        df_filtrado_ciudad = df_filtrado_ciudad[df_filtrado_ciudad['CIUDAD'] == ciudad_seleccionada]
                    
                    # ===== MAPA GEOGRÁFICO POR PAÍS =====
                    st.markdown("#### 🗺️ Mapa Geográfico de Ventas")
                    
                    # Coordenadas de países
                    coordenadas_paises = {
                        'CHILE': {'lat': -33.4489, 'lon': -70.6693, 'iso': 'CHL'},
                        'PERU': {'lat': -12.0464, 'lon': -77.0428, 'iso': 'PER'},
                        'COLOMBIA': {'lat': 4.7110, 'lon': -74.0721, 'iso': 'COL'},
                        'ECUADOR': {'lat': -0.1807, 'lon': -78.4678, 'iso': 'ECU'}
                    }
                    
                    # Agregar datos por país para el mapa
                    ventas_por_pais_mapa = df_filtrado_ciudad.groupby('PAIS_ORIGEN').agg({
                        'CANTIDAD': 'sum',
                        'EAN': 'nunique',
                        'COD_CLIENTE': 'nunique',
                        'CIUDAD': 'nunique'
                    }).reset_index()
                    
                    # Agregar coordenadas
                    ventas_por_pais_mapa['LAT'] = ventas_por_pais_mapa['PAIS_ORIGEN'].map(lambda x: coordenadas_paises.get(x, {}).get('lat', 0))
                    ventas_por_pais_mapa['LON'] = ventas_por_pais_mapa['PAIS_ORIGEN'].map(lambda x: coordenadas_paises.get(x, {}).get('lon', 0))
                    ventas_por_pais_mapa['ISO'] = ventas_por_pais_mapa['PAIS_ORIGEN'].map(lambda x: coordenadas_paises.get(x, {}).get('iso', ''))
                    
                    # Crear dos columnas para mapas
                    col_map1, col_map2 = st.columns(2)
                    
                    with col_map1:
                        # Mapa Choropleth por país
                        st.markdown("##### 🌎 Mapa de Calor por País")
                        fig_choropleth = px.choropleth(
                            ventas_por_pais_mapa,
                            locations='ISO',
                            color='CANTIDAD',
                            hover_name='PAIS_ORIGEN',
                            hover_data={
                                'CANTIDAD': ':,',
                                'EAN': ':,',
                                'COD_CLIENTE': ':,',
                                'CIUDAD': ':,',
                                'ISO': False
                            },
                            labels={
                                'CANTIDAD': 'Cantidad Total',
                                'EAN': 'Productos',
                                'COD_CLIENTE': 'Clientes',
                                'CIUDAD': 'Ciudades'
                            },
                            color_continuous_scale='Viridis',
                            scope='south america'
                        )
                        fig_choropleth.update_geos(
                            showcountries=True,
                            showcoastlines=True,
                            showland=True,
                            fitbounds="locations"
                        )
                        fig_choropleth.update_layout(height=400, margin={"r":0,"t":0,"l":0,"b":0})
                        st.plotly_chart(fig_choropleth, use_container_width=True)
                    
                    with col_map2:
                        # Mapa de burbujas por país
                        st.markdown("##### 🎯 Mapa de Burbujas por Volumen")
                        fig_bubble = px.scatter_geo(
                            ventas_por_pais_mapa,
                            lat='LAT',
                            lon='LON',
                            size='CANTIDAD',
                            color='PAIS_ORIGEN',
                            hover_name='PAIS_ORIGEN',
                            hover_data={
                                'CANTIDAD': ':,',
                                'EAN': ':,',
                                'COD_CLIENTE': ':,',
                                'CIUDAD': ':,',
                                'LAT': False,
                                'LON': False
                            },
                            labels={
                                'CANTIDAD': 'Cantidad Total',
                                'EAN': 'Productos',
                                'COD_CLIENTE': 'Clientes',
                                'CIUDAD': 'Ciudades'
                            },
                            scope='south america',
                            size_max=50
                        )
                        fig_bubble.update_geos(
                            showcountries=True,
                            showcoastlines=True,
                            showland=True,
                            fitbounds="locations"
                        )
                        fig_bubble.update_layout(height=400, margin={"r":0,"t":0,"l":0,"b":0})
                        st.plotly_chart(fig_bubble, use_container_width=True)
                    
                    st.markdown("---")
                    
                    # ===== GRÁFICO 1: TOP CIUDADES POR VENTAS =====
                    st.markdown("#### 🏆 Top Ciudades por Volumen de Ventas")
                    
                    top_n_ciudades = st.slider("Mostrar top ciudades:", 5, 30, 15, key="top_ciudades")
                    
                    # Agrupar por ciudad
                    ventas_por_ciudad = df_filtrado_ciudad.groupby('CIUDAD').agg({
                        'CANTIDAD': 'sum',
                        'EAN': 'nunique',
                        'COD_CLIENTE': 'nunique'
                    }).reset_index()
                    ventas_por_ciudad.columns = ['CIUDAD', 'CANTIDAD_TOTAL', 'PRODUCTOS_UNICOS', 'CLIENTES_UNICOS']
                    ventas_por_ciudad = ventas_por_ciudad.nlargest(top_n_ciudades, 'CANTIDAD_TOTAL')
                    
                    fig_ciudades = px.bar(
                        ventas_por_ciudad,
                        x='CANTIDAD_TOTAL',
                        y='CIUDAD',
                        orientation='h',
                        title=f"Top {top_n_ciudades} Ciudades {f'({pais_seleccionado})' if pais_seleccionado != 'Todos' else '(Todos los Países)'}",
                        labels={'CANTIDAD_TOTAL': 'Cantidad Total', 'CIUDAD': 'Ciudad'},
                        color='CANTIDAD_TOTAL',
                        color_continuous_scale='Teal',
                        hover_data={
                            'CANTIDAD_TOTAL': ':,',
                            'PRODUCTOS_UNICOS': True,
                            'CLIENTES_UNICOS': True
                        }
                    )
                    fig_ciudades.update_layout(height=max(400, top_n_ciudades * 30))
                    st.plotly_chart(fig_ciudades, use_container_width=True)
                    
                    # Tabla detallada
                    with st.expander("📊 Ver datos detallados por ciudad"):
                        st.dataframe(
                            ventas_por_ciudad.sort_values('CANTIDAD_TOTAL', ascending=False),
                            use_container_width=True,
                            hide_index=True
                        )
                    
                    # ===== GRÁFICO 2: PRODUCTO MÁS VENDIDO POR CIUDAD =====
                    st.markdown("#### 🥇 Producto Más Vendido por Ciudad")
                    
                    # Obtener producto top por ciudad
                    productos_top_ciudad = []
                    ciudades_top = ventas_por_ciudad['CIUDAD'].head(top_n_ciudades).tolist()
                    
                    for ciudad in ciudades_top:
                        df_ciudad = df_filtrado_ciudad[df_filtrado_ciudad['CIUDAD'] == ciudad]
                        if not df_ciudad.empty:
                            producto_top = df_ciudad.groupby(['EAN', 'DESCRIPCION'])['CANTIDAD'].sum().reset_index()
                            producto_top = producto_top.nlargest(1, 'CANTIDAD')
                            if not producto_top.empty:
                                productos_top_ciudad.append({
                                    'Ciudad': ciudad,
                                    'Producto': producto_top.iloc[0]['DESCRIPCION'][:50] + '...' if len(producto_top.iloc[0]['DESCRIPCION']) > 50 else producto_top.iloc[0]['DESCRIPCION'],
                                    'EAN': producto_top.iloc[0]['EAN'],
                                    'Cantidad': producto_top.iloc[0]['CANTIDAD']
                                })
                    
                    df_productos_ciudad = pd.DataFrame(productos_top_ciudad)
                    
                    if not df_productos_ciudad.empty:
                        fig_productos_ciudad = px.bar(
                            df_productos_ciudad,
                            x='Cantidad',
                            y='Ciudad',
                            orientation='h',
                            title='Producto Más Vendido en Cada Ciudad (Top)',
                            labels={'Cantidad': 'Cantidad', 'Ciudad': 'Ciudad'},
                            color='Cantidad',
                            color_continuous_scale='Viridis',
                            hover_data=['Producto', 'EAN']
                        )
                        fig_productos_ciudad.update_layout(height=max(400, len(productos_top_ciudad) * 30))
                        st.plotly_chart(fig_productos_ciudad, use_container_width=True)
                        
                        with st.expander("📋 Ver productos top por ciudad"):
                            st.dataframe(df_productos_ciudad, use_container_width=True, hide_index=True)
                    
                    # ===== GRÁFICO 3: DISTRIBUCIÓN POR ESTADO/REGIÓN =====
                    st.markdown("#### 🗺️ Distribución por Estado/Región")
                    
                    ventas_por_estado = df_filtrado_ciudad.groupby(['ESTADO', 'PAIS_ORIGEN']).agg({
                        'CANTIDAD': 'sum',
                        'CIUDAD': 'nunique'
                    }).reset_index()
                    ventas_por_estado.columns = ['ESTADO', 'PAIS', 'CANTIDAD_TOTAL', 'CIUDADES']
                    
                    # Filtrar estados con cantidad > 0
                    ventas_por_estado = ventas_por_estado[ventas_por_estado['CANTIDAD_TOTAL'] > 0]
                    ventas_por_estado = ventas_por_estado.sort_values('CANTIDAD_TOTAL', ascending=False).head(20)
                    
                    if not ventas_por_estado.empty and ventas_por_estado['CANTIDAD_TOTAL'].sum() > 0:
                        try:
                            fig_estados = px.treemap(
                                ventas_por_estado,
                                path=['PAIS', 'ESTADO'],
                                values='CANTIDAD_TOTAL',
                                title='Distribución de Ventas por Estado/Región',
                                color='CANTIDAD_TOTAL',
                                color_continuous_scale='RdYlGn',
                                hover_data={'CIUDADES': True}
                            )
                            fig_estados.update_layout(height=600)
                            st.plotly_chart(fig_estados, use_container_width=True)
                        except Exception as e:
                            st.warning(f"⚠️ No se pudo generar el treemap de estados: {str(e)}")
                            # Mostrar gráfico alternativo de barras
                            fig_estados_alt = px.bar(
                                ventas_por_estado,
                                x='CANTIDAD_TOTAL',
                                y='ESTADO',
                                orientation='h',
                                title='Distribución de Ventas por Estado/Región',
                                color='PAIS',
                                labels={'CANTIDAD_TOTAL': 'Cantidad Total', 'ESTADO': 'Estado/Región'},
                                hover_data={'CIUDADES': True}
                            )
                            fig_estados_alt.update_layout(height=max(400, len(ventas_por_estado) * 30))
                            st.plotly_chart(fig_estados_alt, use_container_width=True)
                    else:
                        st.info("No hay datos de estados/regiones para mostrar en el treemap.")
                    
                    # ===== GRÁFICO 4: TOP CLIENTES =====
                    st.markdown("#### 👥 Top Clientes por Volumen")
                    
                    top_n_clientes = st.slider("Mostrar top clientes:", 5, 20, 10, key="top_clientes")
                    
                    ventas_por_cliente = df_filtrado_ciudad.groupby(['COD_CLIENTE', 'CLIENTE', 'CIUDAD']).agg({
                        'CANTIDAD': 'sum',
                        'EAN': 'nunique'
                    }).reset_index()
                    ventas_por_cliente.columns = ['COD_CLIENTE', 'CLIENTE', 'CIUDAD', 'CANTIDAD_TOTAL', 'PRODUCTOS_DISTINTOS']
                    ventas_por_cliente = ventas_por_cliente.nlargest(top_n_clientes, 'CANTIDAD_TOTAL')
                    
                    fig_clientes = px.bar(
                        ventas_por_cliente,
                        x='CANTIDAD_TOTAL',
                        y='CLIENTE',
                        orientation='h',
                        title=f'Top {top_n_clientes} Clientes por Volumen de Compra',
                        labels={'CANTIDAD_TOTAL': 'Cantidad Total', 'CLIENTE': 'Cliente'},
                        color='CIUDAD',
                        hover_data={
                            'CANTIDAD_TOTAL': ':,',
                            'PRODUCTOS_DISTINTOS': True,
                            'COD_CLIENTE': True
                        }
                    )
                    fig_clientes.update_layout(height=max(400, top_n_clientes * 40))
                    st.plotly_chart(fig_clientes, use_container_width=True)
                    
                    with st.expander("👥 Ver datos detallados de clientes"):
                        st.dataframe(
                            ventas_por_cliente.sort_values('CANTIDAD_TOTAL', ascending=False),
                            use_container_width=True,
                            hide_index=True
                        )
                    
                    # ===== EXPORTAR DATOS GEOGRÁFICOS =====
                    st.markdown("---")
                    st.markdown("#### 💾 Exportar Datos Geográficos")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        # Botón para descargar datos completos
                        csv_geo = df_filtrado_ciudad.to_csv(index=False, encoding='utf-8-sig')
                        st.download_button(
                            label="📥 Descargar datos geográficos (CSV)",
                            data=csv_geo,
                            file_name=f"datos_geograficos_{pais_seleccionado}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                            mime="text/csv"
                        )
                    
                    with col2:
                        # Botón para descargar resumen por ciudad
                        csv_ciudades = ventas_por_ciudad.to_csv(index=False, encoding='utf-8-sig')
                        st.download_button(
                            label="📥 Descargar resumen por ciudades (CSV)",
                            data=csv_ciudades,
                            file_name=f"resumen_ciudades_{pais_seleccionado}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                            mime="text/csv"
                        )
        
        # Guardar resumen
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        resumen_file = os.path.join("resultados", f"resumen_consolidado_{timestamp}.csv")
        df_resumen.to_csv(resumen_file, index=False, encoding='utf-8-sig')
        st.info(f"📁 Resumen guardado en: {resumen_file}")
        
        # Mostrar información del log si se guardó
        if log_file and os.path.exists(log_file):
            st.success(f"✅ Log detallado guardado en: `{log_file}`")
            with st.expander("📄 Ver contenido del log"):
                with open(log_file, 'r', encoding='utf-8') as f:
                    st.text(f.read())
        
    except Exception as e:
        st.error(f"Error generando resumen consolidado: {str(e)}")
        st.code(traceback.format_exc())

# ============================================================================
# MODO: VERIFICACIÓN ERP
# ============================================================================
elif 'ejecutar' in st.session_state and st.session_state['ejecutar'] and st.session_state.get('modo') == "🔍 Verificación ERP":
    
    st.title("🔍 Verificación de Datos ERP")
    st.markdown("Compara datos entre SQL Server y Snowflake con logging detallado")
    st.markdown("---")
    
    # Crear contenedor para logs
    status_container = st.empty()
    
    # Progress bar
    progress_bar = st.progress(0)
    progress_text = st.empty()
    
    try:
        # Configurar logging
        if st.session_state.get('guardar_log', True):
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            log_file = os.path.join("logs", f'verificacion_streamlit_{timestamp}.log')
            # Crear directorio de logs si no existe
            os.makedirs("logs", exist_ok=True)
        else:
            log_file = None
        
        status_container.info(f"🔄 Procesando {len(paises)} países...")
        
        # Ejecutar verificación
        resultados, log_path = verificar_todos_paises(
            fecha_inicio=st.session_state['fecha_inicio'],
            fecha_fin=st.session_state['fecha_fin'],
            paises=st.session_state['paises'],
            verbose=st.session_state.get('verbose_mode', True),
            log_file=log_file
        )
        
        # Actualizar progress bar
        progress_bar.progress(100)
        progress_text.text("✅ Verificación completada")
        
        # Leer y mostrar log si existe
        if st.session_state.get('guardar_log', True) and log_path and os.path.exists(log_path):
            with open(log_path, 'r', encoding='utf-8') as f:
                log_content = f.read()
            
            with st.expander("📄 Ver Log Completo", expanded=False):
                st.code(log_content, language='log')
            
            # Botón de descarga
            col1, col2 = st.columns([1, 4])
            with col1:
                st.download_button(
                    label="⬇️ Descargar Log",
                    data=log_content,
                    file_name=f'verificacion_{timestamp}.log',
                    mime='text/plain'
                )
            with col2:
                st.success(f"✅ Log guardado en: {log_path}")
        else:
            status_container.success("✅ Verificación completada (log no guardado)")
        
        # Crear DataFrame de resultados
        datos_tabla = []
        for r in resultados:
            datos_tabla.append({
                'País': r['pais'],
                'SQL Server': f"{r['sql_registros']:,}" if r['exito'] else 'ERROR',
                'Snowflake ERP': f"{r.get('snow_erp_registros', 0):,}" if r['exito'] else 'ERROR',
                'Snowflake Sellin': f"{r.get('snow_sellin_registros', 0):,}" if r['exito'] else 'ERROR',
                'Dif SQL-ERP': f"{r.get('diferencia_sql_erp', 0):,}" if r['exito'] else 'ERROR',
                'Dif SQL-Sellin': f"{r.get('diferencia_sql_sellin', 0):,}" if r['exito'] else 'ERROR',
                'Match SQL-ERP': '✓ SI' if (r['exito'] and r.get('diferencia_sql_erp', 0) == 0) else '✗ NO',
                'Match SQL-Sellin': '✓ SI' if (r['exito'] and r.get('diferencia_sql_sellin', 0) == 0) else '✗ NO',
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
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        
        with col1:
            total_sql = sum(r['sql_registros'] for r in resultados if r['exito'])
            st.metric("Total SQL Server", f"{total_sql:,}")
        
        with col2:
            total_snow_erp = sum(r.get('snow_erp_registros', 0) for r in resultados if r['exito'])
            st.metric("Total Snowflake ERP", f"{total_snow_erp:,}")
        
        with col3:
            total_snow_sellin = sum(r.get('snow_sellin_registros', 0) for r in resultados if r['exito'])
            st.metric("Total Snowflake Sellin", f"{total_snow_sellin:,}")
        
        with col4:
            total_dif_erp = total_sql - total_snow_erp
            st.metric("Dif SQL-ERP", f"{total_dif_erp:,}")
        
        with col5:
            total_dif_sellin = total_sql - total_snow_sellin
            st.metric("Dif SQL-Sellin", f"{total_dif_sellin:,}")
        
        with col6:
            paises_ok = sum(1 for r in resultados if r['exito'] and r.get('diferencia_sql_erp', 0) == 0 and r.get('diferencia_sql_sellin', 0) == 0)
            st.metric("Países Match 100%", f"{paises_ok}/{len(resultados)}")
        
        # Detalles por país
        st.markdown("### 🔍 Detalles por País")
        
        tabs = st.tabs([r['pais'] for r in resultados])
        
        for i, (tab, resultado) in enumerate(zip(tabs, resultados)):
            with tab:
                if resultado['exito']:
                    # Primera fila: SQL Server y Snowflake ERP
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("📊 SQL Server", f"{resultado['sql_registros']:,}")
                        st.caption("Registros en servidor SQL")
                    
                    with col2:
                        delta_erp = resultado.get('diferencia_sql_erp', 0)
                        st.metric(
                            "📦 Snowflake ERP", 
                            f"{resultado.get('snow_erp_registros', 0):,}",
                            delta=f"{delta_erp:,}" if delta_erp != 0 else None
                        )
                        st.caption("Registros en Snowflake ERP")
                    
                    with col3:
                        delta_sellin = resultado.get('diferencia_sql_sellin', 0)
                        st.metric(
                            "📈 Snowflake Sellin", 
                            f"{resultado.get('snow_sellin_registros', 0):,}",
                            delta=f"{delta_sellin:,}" if delta_sellin != 0 else None
                        )
                        st.caption("Registros en Snowflake Sellin")
                    
                    st.markdown("---")
                    
                    # Segunda fila: Diferencias y estado
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Dif SQL-ERP", f"{resultado.get('diferencia_sql_erp', 0):,}")
                    
                    with col2:
                        st.metric("Dif SQL-Sellin", f"{resultado.get('diferencia_sql_sellin', 0):,}")
                    
                    with col3:
                        st.metric("Dif ERP-Sellin", f"{resultado.get('diferencia_erp_sellin', 0):,}")
                    
                    with col4:
                        st.metric("Columnas SQL", resultado['sql_columnas'])
                    
                    # Período y estado de match
                    st.info(f"📅 Período: {resultado['fecha_inicio']} → {resultado['fecha_fin']}")
                    
                    # Estados de match
                    col1, col2 = st.columns(2)
                    with col1:
                        match_erp = "✅ Match perfecto SQL-ERP" if resultado.get('diferencia_sql_erp', 0) == 0 else "⚠️ Diferencias SQL-ERP detectadas"
                        if resultado.get('diferencia_sql_erp', 0) == 0:
                            st.success(match_erp)
                        else:
                            st.warning(match_erp)
                    
                    with col2:
                        match_sellin = "✅ Match perfecto SQL-Sellin" if resultado.get('diferencia_sql_sellin', 0) == 0 else "⚠️ Diferencias SQL-Sellin detectadas"
                        if resultado.get('diferencia_sql_sellin', 0) == 0:
                            st.success(match_sellin)
                        else:
                            st.warning(match_sellin)
                    
                    # Mostrar muestra de datos si está disponible
                    if not resultado['dataframe'].empty:
                        with st.expander("Ver muestra de datos SQL Server (primeras 100 filas)", expanded=False):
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

# ============================================================================
# INSTRUCCIONES INICIALES (cuando no se ha ejecutado ningún modo)
# ============================================================================
else:
    # Mostrar título según modo seleccionado
    if modo == "📊 Comparación Facturación":
        st.title("📊 Comparativa de Facturación por País")
    else:
        st.title("🔍 Verificación de Datos ERP")
    
    st.info(f"👈 Configura las fechas y países en el panel izquierdo y presiona **{boton_label}**")
    
    st.markdown("""
    ## 🎯 Modos de Operación
    
    ### 📊 Comparación Facturación
    Compara datos de facturación entre **tres fuentes**:
    
    1. **SQL Server**: Datos directos de servidores (tablas `movGC_vtDocumentoVtaDet`)
    2. **Snowflake ERP**: Datos procesados en Snowflake (tablas `FACTURACION_xxx`)
    3. **Snowflake Sellin**: Datos de sucursales (tablas `Base_Sellin_Fcst_xxx`)
    
    **Funcionalidades:**
    - ✅ Métricas comparativas por país
    - ✅ Tablas de diferencias (SQL-ERP, SQL-Sellin, ERP-Sellin)
    - ✅ Filtros por producto y diferencias
    - ✅ Exportación a CSV
    - ✅ Resumen consolidado
    
    ---
    
    ### 🔍 Verificación ERP
    Verifica la **integridad de datos ERP** usando query completo de producción:
    
    - **SQL Server**: Extracción con query completo (6 CTEs, 37 columnas, rebates, devoluciones)
    - **Snowflake**: Comparación contra tablas ERP procesadas
    
    **Funcionalidades:**
    - ✅ Comparación de conteo de registros
    - ✅ Verificación de estructura (columnas)
    - ✅ Logging detallado con timestamps
    - ✅ Descarga de logs en archivo
    - ✅ Visualización de diferencias
    - ✅ Muestra de datos por país
    
    ---
    
    ## 📖 Pasos Generales
    
    1. **Selecciona el modo** de operación en el panel izquierdo
    2. **Configura fechas** (inicio y fin)
    3. **Elige países** a procesar
    4. **(Solo Verificación)** Configura opciones de logging
    5. **Ejecuta** la operación con el botón correspondiente
    6. **Revisa resultados** en las pestañas por país
    7. **Descarga** reportes o logs según necesites
    
    ---
    
    ## 📁 Archivos Generados
    
    - **Comparación**: `resultados/comparacion_{PAIS}_{TIMESTAMP}.csv`
    - **Verificación**: `logs/verificacion_streamlit_{TIMESTAMP}.log`
    """)

# Footer
st.markdown("---")
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.caption(
        f"Sistema de Comparación y Verificación v2.0 - GenommaLab | "
        f"Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

