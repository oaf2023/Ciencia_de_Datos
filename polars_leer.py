import polars as pl
import streamlit as st
import re
import math
from typing import Any

# Inyectar CSS para reducir TODAS las métricas
st.markdown("""
<style>
    /* Reducir tamaño de todas las métricas de Streamlit */
    [data-testid="metric-container"] {
        padding: 8px !important;
        border: 1px solid #e6e6e6 !important;
        border-radius: 6px !important;
    }
    
    [data-testid="metric-container"] label {
        font-size: 12px !important;
        font-weight: 500 !important;
    }
    
    [data-testid="metric-container"] div[data-testid="stMetricValue"] {
        font-size: 14px !important;
        font-weight: bold !important;
    }
    
    [data-testid="metric-container"] div[data-testid="stMetricDelta"] {
        font-size: 10px !important;
    }
</style>
""", unsafe_allow_html=True)


def formato_moneda_latino(valor):
    """Formato: $1.200.300.111,00"""
    try:
        if valor is None or (isinstance(valor, float) and math.isnan(valor)):
            return "$0,00"
        
        numero = float(valor)
        signo = "-" if numero < 0 else ""
        numero_abs = abs(numero)
        
        parte_entera = int(numero_abs)
        parte_decimal = int(round((numero_abs - parte_entera) * 100))
        
        parte_entera_str = f"{parte_entera:,}".replace(",", ".")
        parte_decimal_str = f"{parte_decimal:02d}"
        
        return f"{signo}${parte_entera_str},{parte_decimal_str}"
        
    except (ValueError, TypeError):
        return f"${valor}"


def formatear_automatico(valor: Any, tipo_formato: str = "auto", decimales: int = 2, 
                        moneda: str = "$", separador_miles: str = ".") -> str:
    """
    Función universal para formatear cualquier tipo de dato
    """
    
    if valor is None:
        return ""
    
    # Para manejar NaN en floats - CORREGIDO
    if isinstance(valor, float) and math.isnan(valor):
        return ""
    
    # Detección automática del tipo
    if tipo_formato == "auto":
        if isinstance(valor, (int, float)):
            if 0 <= valor <= 1:  # Probable porcentaje
                tipo_formato = "porcentaje"
            else:
                tipo_formato = "moneda" if abs(valor) > 10 else "numero"
        elif isinstance(valor, str) and re.match(r'\d{4}-\d{2}-\d{2}', str(valor)):
            tipo_formato = "fecha"
        else:
            tipo_formato = "texto"
    
    # Aplicar formato según tipo
    try:
        if tipo_formato == "moneda":
            return _formatear_moneda(valor, decimales, moneda, separador_miles)
        elif tipo_formato == "porcentaje":
            return _formatear_porcentaje(valor, decimales)
        elif tipo_formato == "numero":
            return _formatear_numero(valor, decimales, separador_miles)
        elif tipo_formato == "fecha":
            return _formatear_fecha(valor)
        elif tipo_formato == "texto":
            return _formatear_texto(valor)
        else:
            return str(valor)
    except Exception:
        return str(valor)

def _formatear_moneda(valor, decimales, moneda, separador_miles):
    """Formatear valores monetarios"""
    try:
        if isinstance(valor, (int, float)):
            # Manejar NaN - CORREGIDO
            if isinstance(valor, float) and math.isnan(valor):
                return ""
            if decimales == 0:
                numero_formateado = f"{int(valor):,}".replace(",", separador_miles)
            else:
                numero_formateado = f"{valor:,.{decimales}f}".replace(",", "X").replace(".", separador_miles).replace("X", ".")
            return f"{moneda}{numero_formateado}"
        return str(valor)
    except:
        return str(valor)

def _formatear_porcentaje(valor, decimales):
    """Formatear porcentajes"""
    try:
        if isinstance(valor, (int, float)):
            # Manejar NaN - CORREGIDO
            if isinstance(valor, float) and math.isnan(valor):
                return ""
            porcentaje = valor * 100
            return f"{porcentaje:.{decimales}f}%"
        return str(valor)
    except:
        return str(valor)

def formato_ventas_grandes(valor):
    """Formato para números muy grandes"""
    if valor >= 1_000_000:
        return f"${valor/1_000_000:.1f}M"
    elif valor >= 1_000:
        return f"${valor/1_000:.0f}K"
    else:
        return f"${valor:,.0f}"

def _formatear_numero(valor, decimales, separador_miles):
    """Formatear números generales"""
    try:
        if isinstance(valor, (int, float)):
            # Manejar NaN - CORREGIDO
            if isinstance(valor, float) and math.isnan(valor):
                return ""
            if decimales == 0:
                numero_formateado = f"{int(valor):,}".replace(",", separador_miles)
            else:
                numero_formateado = f"{valor:,.{decimales}f}".replace(",", "X").replace(".", separador_miles).replace("X", ".")
            return numero_formateado
        return str(valor)
    except:
        return str(valor)

def _formatear_fecha(valor):
    """Formatear fechas"""
    try:
        if isinstance(valor, str):
            # Detectar formato automáticamente
            if re.match(r'\d{4}-\d{2}-\d{2}', valor):
                # YYYY-MM-DD → DD/MM/YYYY
                partes = valor.split('-')
                return f"{partes[2]}/{partes[1]}/{partes[0]}"
            elif re.match(r'\d{2}/\d{2}/\d{4}', valor):
                # Ya está en formato DD/MM/YYYY
                return valor
        return str(valor)
    except:
        return str(valor)

def metric_compacta(label, valor, delta=None):
    """Métrica compacta personalizada"""
    delta_html = ""
    if delta:
        delta_color = "#00cc00" if delta > 0 else "#ff4b4b"
        delta_html = f'<div style="font-size: 10px; color: {delta_color};">{delta}</div>'
    
    st.markdown(f"""
    <div style="text-align: center; padding: 8px; border-radius: 8px; background: #f0f2f6; margin: 5px;">
        <div style="font-size: 12px; color: #666; margin-bottom: 3px;">{label}</div>
        <div style="font-size: 14px; font-weight: bold; color: #262730;">{valor}</div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)

def metric_extra_compacta(label, valor):
    """Métrica ultra compacta para fechas"""
    st.markdown(f"""
    <div style="text-align: center; padding: 6px; border: 1px solid #e6e6e6; border-radius: 6px; background: white;">
        <div style="font-size: 10px; color: #666; margin-bottom: 2px;">{label}</div>
        <div style="font-size: 11px; font-weight: bold; color: #262730;">{valor}</div>
    </div>
    """, unsafe_allow_html=True)

def metric_pequena(label, valor, delta=None):
    """Crea una métrica con fuente más pequeña"""
    st.markdown(f"""
    <div style="text-align: center; padding: 10px; border-radius: 10px; background: #f0f2f6;">
        <div style="font-size: 10px; color: #666; margin-bottom: 5px;">{label}</div>
        <div style="font-size: 16px; font-weight: bold; color: #262730;">{valor}</div>
        {f'<div style="font-size: 8px; color: {"#00cc00" if delta and delta > 0 else "#ff4b4b"};">{delta}</div>' if delta else ''}
    </div>
    """, unsafe_allow_html=True)

# Función de formato optimizada para métricas
def formato_metricas(valor, es_moneda=False):
    """
    Formato optimizado para métricas de Streamlit
    """
    if es_moneda:
        if valor >= 1_000_000_000:
            return f"${valor/1_000_000_000:.1f}B"
        elif valor >= 1_000_000:
            return f"${valor/1_000_000:.1f}M"
        elif valor >= 1_000:
            return f"${valor/1_000:.0f}K"
        else:
            return f"${valor:,.0f}"
    else:
        if valor >= 1_000_000:
            return f"{valor/1_000_000:.1f}M"
        elif valor >= 1_000:
            return f"{valor/1_000:.0f}K"
        else:
            return f"{valor:,}"



def _formatear_texto(valor):
    """Formatear texto (capitalizar, etc.)"""
    try:
        texto = str(valor).strip()
        if texto and texto.isupper():
            return texto.title()  # CONVERTIR A Title Case
        return texto
    except:
        return str(valor)

def formatear_dataframe_completo(df, config_formato=None):
    """
    Aplica formato automático a todas las columnas del DataFrame
    """
    
    # Configuración por defecto
    config_default = {
        "decimales": 2,
        "moneda": "$",
        "separador_miles": ".",
        "formato_fecha": "DD/MM/YYYY"
    }
    
    if config_formato:
        config_default.update(config_formato)
    
    # Crear expresiones para cada columna CON TIPO DE RETORNO ESPECÍFICO
    expresiones = []
    
    for columna in df.columns:
        tipo_dato = df.schema[columna]
        
        # Determinar tipo de formato basado en nombre de columna y tipo de dato
        if any(palabra in columna.lower() for palabra in ['isubtotajufun', 'isubtotajuaux', 'itotcostofun', 'itotcostoaux', 'itotmargenajufun', 'itotmargenajuaux']):
            formato = "moneda"
        elif any(palabra in columna.lower() for palabra in ['porcentaje', 'tasa', 'descuento', 'comision']):
            formato = "porcentaje"
        elif any(palabra in columna.lower() for palabra in ['femision', 'freporte']):
            formato = "fecha"
        elif tipo_dato in [pl.Int64, pl.Float64]:
            formato = "numero"
        else:
            formato = "auto"
        
        # Crear expresión para la columna CON return_dtype
        expresion = pl.col(columna).map_elements(
            lambda x, fmt=formato, dec=config_default["decimales"], 
                   mon=config_default["moneda"], sep=config_default["separador_miles"]: 
                formatear_automatico(x, tipo_formato=fmt, decimales=dec, moneda=mon, separador_miles=sep),
            return_dtype=pl.Utf8  # ✅ ESPECIFICAR TIPO DE RETORNO
        ).alias(f"{columna}_FORMATEADO")
        
        expresiones.append(expresion)
    
    return df.with_columns(expresiones)

def main():
    st.title("🔍 Filtro Interactivo de Ventas por Producto y Cliente")
    st.markdown("Seleccione los filtros deseados y exporte los resultados agrupados por mes.")
    
    try:
        # ==============================
        # 1. PROCESAMIENTO CON LAZYFRAME (OPTIMIZADO)
        # ==============================
        st.subheader("📊 Procesamiento Optimizado (LazyFrame)")
        
        # Leer en modo LAZY para mejor rendimiento
        df_lazy = pl.scan_csv("facGC_VtClienteProducto.csv")
        
        # Construir consulta lazy
        df_processed_lazy = df_lazy.filter(
            pl.col("nUnidades") != 0  
        ).with_columns([
            # Convertir fechas
            pl.col("fEmision").str.strptime(pl.Date, format="%Y-%m-%d").alias("fEmision"),
            pl.col("fReporte").str.strptime(pl.Date, format="%Y-%m-%d").alias("fReporte"),
        ]).with_columns([    
            # Extraer componentes de fecha
            pl.col("fEmision").dt.year().alias("AÑO"),
            pl.col("fEmision").dt.month().alias("MES_NUM"),
            pl.col("fEmision").dt.month().map_elements(
                lambda x: [
                    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
                    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
                ][x-1] if x else "Desconocido",
                return_dtype=pl.Utf8
            ).alias("MES")
        ]).sort("AÑO", descending=True).group_by("cProducto").agg([
            pl.col("iSubTotAjuFun").sum().alias("TOTAL_VENTAS"),
            pl.col("nUnidades").sum().alias("TOTAL_UNIDADES"),
            pl.col("fEmision").min().alias("PRIMERA_VENTA"),
            pl.col("fEmision").max().alias("ULTIMA_VENTA")
        ])
        
        # Ejecutar la consulta
        st.write("⏳ Ejecutando consulta optimizada...")
        resultado = df_processed_lazy.collect()
        
        st.success(f"✅ Procesamiento completado! Registros encontrados: {len(resultado):,}")
        
        # ==============================
        # 2. MOSTRAR RESULTADOS
        # ==============================
        st.subheader("📋 Resultados Agrupados por Producto")
        
        # Mostrar estadísticas
        col1, col2, col3, col4, col5, col6, col7 = st.columns(7)
        with col1:
            #metric_pequena("Total Productos ", len(resultado))
            st.metric("📦 Productos", len(resultado))
        with col2:
            #metric_pequena("Total Ventas", f"${resultado['TOTAL_VENTAS'].sum():,.0f}")
            metric_compacta("💰 Ventas", formato_metricas(resultado['TOTAL_VENTAS'].sum(), es_moneda=True))
            #st.metric("Total Ventas", f"${resultado['TOTAL_VENTAS'].sum():,.0f}")
        with col3:
            metric_compacta("📊 Unidades", formato_metricas(resultado['TOTAL_UNIDADES'].sum()))
            #st.metric("Total Unidades", f"{resultado['TOTAL_UNIDADES'].sum():,}")
        with col4:
            #st.metric("Rango Fechas", 
            #         f"{resultado['PRIMERA_VENTA'].min().strftime('%d/%m/%Y')} - {resultado['ULTIMA_VENTA'].max().strftime('%d/%m/%Y')}")
            metric_compacta("📅 Rango Fechas", 
                f"{resultado['PRIMERA_VENTA'].min().strftime('%d/%m/%y')} - {resultado['ULTIMA_VENTA'].max().strftime('%d/%m/%y')}")
        with col5:
                metric_compacta("💰 Ventas medias", formato_metricas(resultado['TOTAL_VENTAS'].mean(), es_moneda=True))
        with col6:
                metric_compacta("💰 Venta minima", formato_metricas(resultado['TOTAL_VENTAS'].min(), es_moneda=True))
        with col7:
                metric_compacta("💰 Venta maxima", formato_metricas(resultado['TOTAL_VENTAS'].max(), es_moneda=True))                
        # Aplicar formato a las columnas numéricas para mostrar
        resultado_formateado = resultado.with_columns([
            pl.col("TOTAL_VENTAS").map_elements(
                lambda x: formatear_automatico(x, "moneda", 0),
                return_dtype=pl.Utf8
            ).alias("VENTAS_FORMATEADO"),
            pl.col("TOTAL_UNIDADES").map_elements(
                lambda x: formatear_automatico(x, "numero", 0),
                return_dtype=pl.Utf8
            ).alias("UNIDADES_FORMATEADO"),
            pl.col("PRIMERA_VENTA").dt.strftime("%d/%m/%Y").alias("PRIMERA_VENTA_FMT"),
            pl.col("ULTIMA_VENTA").dt.strftime("%d/%m/%Y").alias("ULTIMA_VENTA_FMT")
        ])
        
        # Mostrar dataframe con columnas formateadas
        columnas_mostrar = [
            "cProducto", "VENTAS_FORMATEADO", "UNIDADES_FORMATEADO", 
            "PRIMERA_VENTA_FMT", "ULTIMA_VENTA_FMT"
        ]
        
        st.dataframe(
            resultado_formateado.select(columnas_mostrar), 
            use_container_width=False, width='content',
            height=400
        )
        
        # ==============================
        # 3. FILTROS INTERACTIVOS
        # ==============================
        st.subheader("🎛️ Filtros Interactivos")
        
        # Filtro por rango de ventas
        min_ventas = float(resultado["TOTAL_VENTAS"].min())
        max_ventas = float(resultado["TOTAL_VENTAS"].max())
        
        ventas_range = st.slider(
            "Rango de Ventas ($)",
            min_value=min_ventas,
            max_value=max_ventas,
            value=(min_ventas, max_ventas),
            step=1000.0,
            format="$%s"
        )
        
        # Mostrar rango seleccionado formateado
        #min_fmt = formato_moneda_latino(ventas_range[0])
        #max_fmt = formato_moneda_latino(ventas_range[1])
        
        #st.info(f"**Rango seleccionado: {min_fmt} - {max_fmt}**")

        # Aplicar filtro
        resultado_filtrado = resultado.filter(
            (pl.col("TOTAL_VENTAS") >= ventas_range[0]) & 
            (pl.col("TOTAL_VENTAS") <= ventas_range[1])
        )
        
        metric_compacta("Productos después de filtrar", len(resultado_filtrado))
        
        # Mostrar resultados filtrados
        if len(resultado_filtrado) > 0:
            st.dataframe(
                resultado_filtrado.with_columns([
                    pl.col("TOTAL_VENTAS").map_elements(
                        lambda x: formatear_automatico(x, "moneda", 0),
                        return_dtype=pl.Utf8
                    ).alias("VENTAS_FORMATEADO"),
                    pl.col("PRIMERA_VENTA").dt.strftime("%d/%m/%Y"),
                    pl.col("ULTIMA_VENTA").dt.strftime("%d/%m/%Y")
                ]).select(["cProducto", "VENTAS_FORMATEADO", "TOTAL_UNIDADES", "PRIMERA_VENTA", "ULTIMA_VENTA"]),
                use_container_width=False, width='content'
            )
        
        # ==============================
        # 4. EXPORTACIÓN
        # ==============================
        st.subheader("📤 Exportar Resultados")
        
        if st.button("💾 Exportar a CSV"):
            # Preparar datos para exportación
            resultado_export = resultado_filtrado.with_columns([
                pl.col("PRIMERA_VENTA").dt.strftime("%d/%m/%Y"),
                pl.col("ULTIMA_VENTA").dt.strftime("%d/%m/%Y")
            ])
            
            # Convertir a CSV
            csv_data = resultado_export.write_csv()
            
            st.download_button(
                label="⬇️ Descargar CSV",
                data=csv_data,
                file_name="ventas_por_producto.csv",
                mime="text/csv"
            )
        
    except FileNotFoundError:
        st.error("❌ No se encontró el archivo 'facGC_VtClienteProducto.csv'")
    except Exception as e:
        st.error(f"❌ Error en el procesamiento: {str(e)}")
        st.info("💡 Asegúrate de que el archivo CSV tenga las columnas correctas")

if __name__ == "__main__":
    main()