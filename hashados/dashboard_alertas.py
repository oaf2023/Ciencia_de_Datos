"""
Dashboard Streamlit - Sistema de Control de Integridad
Versión 2.1.0

Dashboard interactivo para visualizar alertas, historial y estadísticas
del sistema de detección de modificaciones.

Ejecutar:
    streamlit run c:/Ciencia de Datos/hashados/dashboard_alertas.py

Autor: Ciencia de Datos
Fecha: 16 de diciembre de 2025
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
from datetime import datetime, timedelta
import sys

# Agregar path del módulo
sys.path.insert(0, str(Path(__file__).parent))

from hash_control import HashControlador
from utils import leer_historial_completo, obtener_estadisticas_control

# Configuración de página
st.set_page_config(
    page_title="Sistema de Control de Integridad",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
    }
    .alerta-modificacion {
        background-color: #fff3cd;
        padding: 15px;
        border-radius: 5px;
        border-left: 5px solid #ffc107;
        margin: 10px 0;
    }
    .alerta-ok {
        background-color: #d4edda;
        padding: 15px;
        border-radius: 5px;
        border-left: 5px solid #28a745;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)


def cargar_datos():
    """Carga historial y estadísticas."""
    historial = leer_historial_completo()
    stats = obtener_estadisticas_control()
    return historial, stats


def mostrar_metricas(stats: dict):
    """Muestra métricas principales en cards."""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="📊 Total Controles",
            value=f"{stats['total_registros']:,}",
            delta=None
        )
    
    with col2:
        st.metric(
            label="📋 Tablas Monitoreadas",
            value=stats['tablas_unicas'],
            delta=None
        )
    
    with col3:
        st.metric(
            label="🌍 Países",
            value=stats['paises_unicos'],
            delta=None
        )
    
    with col4:
        st.metric(
            label="⚠️ Modificaciones",
            value=stats['modificaciones_detectadas'],
            delta=None,
            delta_color="inverse"
        )


def mostrar_alertas_recientes(historial: pd.DataFrame, dias: int = 7):
    """Muestra alertas recientes de modificaciones."""
    st.subheader("🚨 Alertas Recientes")
    
    if historial.empty:
        st.info("No hay registros en el historial")
        return
    
    # Filtrar modificaciones recientes
    if 'timestamp' in historial.columns:
        historial['timestamp'] = pd.to_datetime(historial['timestamp'])
        fecha_limite = datetime.now() - timedelta(days=dias)
        recientes = historial[historial['timestamp'] >= fecha_limite]
    else:
        recientes = historial
    
    modificaciones = recientes[recientes['estado'] == 'modificacion_detectada']
    
    if modificaciones.empty:
        st.success(f"✅ No hay modificaciones en los últimos {dias} días")
    else:
        st.warning(f"⚠️ {len(modificaciones)} modificación(es) detectada(s)")
        
        for idx, row in modificaciones.iterrows():
            with st.expander(
                f"🔴 {row['pais']} - {row['tabla']} | {row['timestamp'].strftime('%Y-%m-%d %H:%M')}"
            ):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Versión:** {row.get('version', 'N/A')}")
                    st.write(f"**Registros:** {row.get('total_registros', 'N/A'):,}")
                with col2:
                    st.write(f"**Hash:** `{row.get('hash_sha256', 'N/A')[:16]}...`")
                    st.write(f"**Período:** {row.get('fecha_desde', 'N/A')} a {row.get('fecha_hasta', 'N/A')}")


def grafico_timeline(historial: pd.DataFrame):
    """Gráfico de línea temporal de controles."""
    st.subheader("📈 Timeline de Controles")
    
    if historial.empty or 'timestamp' not in historial.columns:
        st.info("No hay datos para mostrar timeline")
        return
    
    # Preparar datos
    historial['timestamp'] = pd.to_datetime(historial['timestamp'])
    historial['fecha'] = historial['timestamp'].dt.date
    
    # Agrupar por fecha y estado
    timeline = historial.groupby(['fecha', 'estado']).size().reset_index(name='cantidad')
    
    # Crear gráfico
    fig = px.line(
        timeline,
        x='fecha',
        y='cantidad',
        color='estado',
        title='Controles por Día y Estado',
        labels={'cantidad': 'Número de Controles', 'fecha': 'Fecha'},
        markers=True
    )
    
    fig.update_layout(hovermode='x unified', height=400)
    st.plotly_chart(fig, use_container_width=True)


def grafico_modificaciones_por_tabla(historial: pd.DataFrame):
    """Gráfico de barras de modificaciones por tabla."""
    st.subheader("📊 Modificaciones por Tabla")
    
    if historial.empty:
        st.info("No hay datos para mostrar")
        return
    
    modificaciones = historial[historial['estado'] == 'modificacion_detectada']
    
    if modificaciones.empty:
        st.success("✅ No se han detectado modificaciones")
        return
    
    # Contar modificaciones por tabla
    conteo = modificaciones.groupby('tabla').size().reset_index(name='modificaciones')
    conteo = conteo.sort_values('modificaciones', ascending=False)
    
    # Crear gráfico
    fig = px.bar(
        conteo,
        x='tabla',
        y='modificaciones',
        title='Número de Modificaciones Detectadas por Tabla',
        labels={'modificaciones': 'Cantidad', 'tabla': 'Tabla'},
        color='modificaciones',
        color_continuous_scale='Reds'
    )
    
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)


def vista_detalle_tabla(historial: pd.DataFrame):
    """Vista detallada de una tabla específica."""
    st.subheader("🔍 Detalle por Tabla")
    
    if historial.empty or 'tabla' not in historial.columns:
        st.info("No hay datos disponibles")
        return
    
    # Selector de tabla
    tablas = sorted(historial['tabla'].unique())
    tabla_seleccionada = st.selectbox("Seleccionar tabla:", tablas)
    
    # Filtrar por tabla
    datos_tabla = historial[historial['tabla'] == tabla_seleccionada].sort_values(
        'timestamp', ascending=False
    )
    
    # Mostrar estadísticas
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Controles", len(datos_tabla))
    with col2:
        modificaciones = len(datos_tabla[datos_tabla['estado'] == 'modificacion_detectada'])
        st.metric("Modificaciones", modificaciones)
    with col3:
        if 'version' in datos_tabla.columns:
            st.metric("Versión Actual", datos_tabla['version'].max())
    
    # Tabla de historial
    st.write("**Historial de Controles:**")
    columnas_mostrar = ['timestamp', 'pais', 'version', 'total_registros', 'estado']
    columnas_disponibles = [col for col in columnas_mostrar if col in datos_tabla.columns]
    
    st.dataframe(
        datos_tabla[columnas_disponibles].head(20),
        use_container_width=True,
        hide_index=True
    )


def vista_logs():
    """Muestra logs de alertas."""
    st.subheader("📄 Logs de Alertas")
    
    log_path = Path("C:/Ciencia de Datos/hashados/control/alertas.log")
    
    if not log_path.exists():
        st.info("No hay logs de alertas disponibles")
        return
    
    # Leer últimas líneas del log
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            lineas = f.readlines()
        
        # Mostrar últimas 50 líneas
        st.text_area(
            "Últimas 50 líneas:",
            value=''.join(lineas[-50:]),
            height=400
        )
    except Exception as e:
        st.error(f"Error al leer logs: {e}")


def main():
    """Función principal del dashboard."""
    
    # Título
    st.title("🔒 Sistema de Control de Integridad - Dashboard")
    st.markdown("**Versión 2.1.0** | Monitoreo de modificaciones en datos históricos")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuración")
        
        # Recargar datos
        if st.button("🔄 Recargar Datos"):
            st.rerun()
        
        # Filtros
        st.subheader("Filtros")
        dias_alertas = st.slider(
            "Días para alertas recientes:",
            min_value=1,
            max_value=30,
            value=7
        )
        
        st.markdown("---")
        st.info("""
        **Sistema de Hashing v2.1.0**
        
        - Detección automática
        - Logs estructurados
        - Reportes de diferencias
        - Notificaciones opcionales
        """)
    
    # Cargar datos
    with st.spinner("Cargando datos..."):
        historial, stats = cargar_datos()
    
    # Métricas principales
    mostrar_metricas(stats)
    
    st.markdown("---")
    
    # Alertas recientes
    mostrar_alertas_recientes(historial, dias=dias_alertas)
    
    st.markdown("---")
    
    # Tabs para diferentes vistas
    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Timeline",
        "📊 Análisis",
        "🔍 Detalle por Tabla",
        "📄 Logs"
    ])
    
    with tab1:
        grafico_timeline(historial)
    
    with tab2:
        grafico_modificaciones_por_tabla(historial)
    
    with tab3:
        vista_detalle_tabla(historial)
    
    with tab4:
        vista_logs()
    
    # Footer
    st.markdown("---")
    st.caption(f"Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
