"""
Aplicación Reflex para comparación y verificación de datos de facturación.

VERSIÓN REFLEX - Deployment externo
- UI moderna basada en React (generado)
- Backend FastAPI (generado)
- Estado reactivo con clases
- Conexión a Snowflake y SQL Server
- Multi-página con routing

Versión: 4.0.0-reflex
"""

import reflex as rx
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import traceback

# Imports de módulos existentes (ahora están en la misma carpeta)
from .data_extractor import (
    comparar_fuentes,
    configurar_logging,
    extraer_datos_sql_server,
    extraer_datos_snowflake_erp,
    extraer_datos_snowflake_sellin
)
from .verificar_erp_snowflake import verificar_pais, verificar_todos_paises

__version__ = "4.0.0-reflex"

# ============================================================================
# ESTADO GLOBAL DE LA APLICACIÓN
# ============================================================================

class AppState(rx.State):
    """Estado global de la aplicación"""
    
    # Configuración
    fecha_inicio: str = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    fecha_fin: str = datetime.now().strftime('%Y-%m-%d')
    paises_seleccionados: List[str] = ["CHILE"]
    modo: str = "comparacion"  # "comparacion" o "verificacion"
    guardar_log: bool = True
    
    # Estado de carga
    loading: bool = False
    progress_text: str = ""
    progress_value: int = 0
    
    # Resultados - Comparación
    df_comparacion: pd.DataFrame = pd.DataFrame()
    df_consolidado: pd.DataFrame = pd.DataFrame()
    
    # Métricas - Comparación
    total_sql: float = 0
    total_erp: float = 0
    total_sellin: float = 0
    productos_unicos: int = 0
    registros_totales: int = 0
    
    # Resultados - Verificación
    df_verificacion: pd.DataFrame = pd.DataFrame()
    total_paises_verificados: int = 0
    matches_erp: int = 0
    matches_sellin: int = 0
    
    # Logs
    log_messages: List[str] = []
    error_message: str = ""
    success_message: str = ""
    
    # Filtros de tabla
    search_query: str = ""
    pais_filter: str = "Todos"
    
    def set_fecha_inicio(self, valor: str):
        """Actualizar fecha de inicio"""
        self.fecha_inicio = valor
        self.clear_messages()
    
    def set_fecha_fin(self, valor: str):
        """Actualizar fecha de fin"""
        self.fecha_fin = valor
        self.clear_messages()
    
    def toggle_pais(self, pais: str):
        """Toggle selección de país"""
        if pais in self.paises_seleccionados:
            if len(self.paises_seleccionados) > 1:  # Al menos un país debe estar seleccionado
                self.paises_seleccionados.remove(pais)
        else:
            self.paises_seleccionados.append(pais)
        self.clear_messages()
    
    def set_modo(self, nuevo_modo: str):
        """Cambiar modo de operación"""
        self.modo = nuevo_modo
        self.clear_results()
        self.clear_messages()
    
    def toggle_guardar_log(self):
        """Toggle guardar log"""
        self.guardar_log = not self.guardar_log
    
    def set_search_query(self, query: str):
        """Actualizar búsqueda en tabla"""
        self.search_query = query
    
    def set_pais_filter(self, pais: str):
        """Filtrar tabla por país"""
        self.pais_filter = pais
    
    def clear_results(self):
        """Limpiar resultados"""
        self.df_comparacion = pd.DataFrame()
        self.df_consolidado = pd.DataFrame()
        self.df_verificacion = pd.DataFrame()
        self.total_sql = 0
        self.total_erp = 0
        self.total_sellin = 0
        self.productos_unicos = 0
        self.registros_totales = 0
        self.total_paises_verificados = 0
        self.matches_erp = 0
        self.matches_sellin = 0
    
    def clear_messages(self):
        """Limpiar mensajes"""
        self.error_message = ""
        self.success_message = ""
    
    def add_log(self, message: str):
        """Agregar mensaje al log"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.log_messages.append(f"{timestamp} - {message}")
    
    def clear_logs(self):
        """Limpiar logs"""
        self.log_messages = []
    
    async def ejecutar_comparacion(self):
        """Ejecutar comparación de facturación"""
        self.loading = True
        self.clear_results()
        self.clear_messages()
        self.clear_logs()
        self.progress_value = 0
        yield
        
        try:
            # Validar fechas
            if self.fecha_inicio >= self.fecha_fin:
                self.error_message = "La fecha de inicio debe ser anterior a la fecha de fin"
                self.loading = False
                yield
                return
            
            if not self.paises_seleccionados:
                self.error_message = "Selecciona al menos un país"
                self.loading = False
                yield
                return
            
            # Configurar logging
            log_file = None
            if self.guardar_log:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                log_file = f"logs/comparacion_reflex_{timestamp}.log"
            
            configurar_logging(log_file=log_file, verbose=True)
            self.add_log(f"Iniciando comparación - Modo: {self.modo}")
            self.add_log(f"Países: {', '.join(self.paises_seleccionados)}")
            self.add_log(f"Período: {self.fecha_inicio} a {self.fecha_fin}")
            
            # Procesar cada país
            resultados = []
            total_paises = len(self.paises_seleccionados)
            
            for idx, pais in enumerate(self.paises_seleccionados):
                self.progress_text = f"Procesando {pais}... ({idx+1}/{total_paises})"
                self.progress_value = int((idx / total_paises) * 100)
                yield
                
                self.add_log(f"\n{'='*60}")
                self.add_log(f"Procesando {pais}")
                
                try:
                    self.add_log(f"DEBUG: Llamando comparar_fuentes para {pais}")
                    self.add_log(f"DEBUG: Parámetros - inicio: {self.fecha_inicio}, fin: {self.fecha_fin}")
                    
                    df_pais = comparar_fuentes(
                        pais=pais,
                        fecha_inicio=self.fecha_inicio,
                        fecha_fin=self.fecha_fin
                    )
                    
                    self.add_log(f"DEBUG: comparar_fuentes retornó. Tipo: {type(df_pais)}, Empty: {df_pais.empty if hasattr(df_pais, 'empty') else 'N/A'}")
                    
                    if df_pais is not None and not df_pais.empty:
                        resultados.append(df_pais)
                        self.add_log(f"✓ {pais}: {len(df_pais):,} registros procesados")
                    else:
                        self.add_log(f"⚠ {pais}: No se obtuvieron datos (DataFrame vacío o None)")
                
                except Exception as e:
                    self.add_log(f"✗ Error en {pais}: {str(e)}")
                    self.add_log(f"DEBUG: Traceback completo:\n{traceback.format_exc()}")
                    self.error_message = f"Error procesando {pais}: {str(e)}"
            
            # Consolidar resultados
            if resultados:
                self.df_consolidado = pd.concat(resultados, ignore_index=True)
                
                # Calcular métricas globales
                self.registros_totales = len(self.df_consolidado)
                self.total_sql = float(self.df_consolidado['CANTIDAD_SQL'].sum())
                self.total_erp = float(self.df_consolidado['CANTIDAD_ERP'].sum())
                self.total_sellin = float(self.df_consolidado['CANTIDAD_SELLIN'].sum())
                self.productos_unicos = int(self.df_consolidado['EAN'].nunique())
                
                self.success_message = f"✓ Comparación completada: {len(resultados)} países procesados"
                self.add_log(f"\n{'='*60}")
                self.add_log("RESUMEN CONSOLIDADO")
                self.add_log(f"Registros totales: {self.registros_totales:,}")
                self.add_log(f"Productos únicos: {self.productos_unicos:,}")
                self.add_log(f"Total SQL Server: {self.total_sql:,.0f}")
                self.add_log(f"Total Snowflake ERP: {self.total_erp:,.0f}")
                self.add_log(f"Total Snowflake Sellin: {self.total_sellin:,.0f}")
            else:
                self.error_message = "No se obtuvieron datos de ningún país"
            
            self.progress_value = 100
            self.progress_text = "Completado"
            
        except Exception as e:
            self.error_message = f"Error ejecutando comparación: {str(e)}"
            self.add_log(f"ERROR: {str(e)}")
            self.add_log(traceback.format_exc())
        
        finally:
            self.loading = False
            yield
    
    async def ejecutar_verificacion(self):
        """Ejecutar verificación ERP"""
        self.loading = True
        self.clear_results()
        self.clear_messages()
        self.clear_logs()
        self.progress_value = 0
        yield
        
        try:
            # Validar fechas
            if self.fecha_inicio >= self.fecha_fin:
                self.error_message = "La fecha de inicio debe ser anterior a la fecha de fin"
                self.loading = False
                yield
                return
            
            if not self.paises_seleccionados:
                self.error_message = "Selecciona al menos un país"
                self.loading = False
                yield
                return
            
            # Configurar logging
            log_file = None
            if self.guardar_log:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                log_file = f"logs/verificacion_reflex_{timestamp}.log"
            
            configurar_logging(log_file=log_file, verbose=True)
            self.add_log(f"Iniciando verificación ERP")
            self.add_log(f"Países: {', '.join(self.paises_seleccionados)}")
            self.add_log(f"Período: {self.fecha_inicio} a {self.fecha_fin}")
            
            # Procesar cada país
            resultados = []
            total_paises = len(self.paises_seleccionados)
            
            for idx, pais in enumerate(self.paises_seleccionados):
                self.progress_text = f"Verificando {pais}... ({idx+1}/{total_paises})"
                self.progress_value = int((idx / total_paises) * 100)
                yield
                
                self.add_log(f"\n{'='*60}")
                self.add_log(f"Verificando {pais}")
                
                try:
                    resultado = verificar_pais(
                        pais=pais,
                        fecha_inicio=self.fecha_inicio,
                        fecha_fin=self.fecha_fin
                    )
                    
                    resultados.append(resultado)
                    self.add_log(f"✓ {pais} verificado")
                    
                except Exception as e:
                    self.add_log(f"✗ Error verificando {pais}: {str(e)}")
                    # Agregar resultado de error
                    resultados.append({
                        'pais': pais,
                        'sql_registros': 0,
                        'snow_erp_registros': 0,
                        'snow_sellin_registros': 0,
                        'diferencia_sql_erp': 0,
                        'diferencia_sql_sellin': 0,
                        'diferencia_erp_sellin': 0,
                        'match_sql_erp': 'ERROR',
                        'match_sql_sellin': 'ERROR',
                        'match_erp_sellin': 'ERROR'
                    })
            
            # Crear DataFrame de resultados
            if resultados:
                self.df_verificacion = pd.DataFrame(resultados)
                self.total_paises_verificados = len(resultados)
                self.matches_erp = len([r for r in resultados if r.get('match_sql_erp') == '✓ SI'])
                self.matches_sellin = len([r for r in resultados if r.get('match_sql_sellin') == '✓ SI'])
                
                self.success_message = f"✓ Verificación completada: {self.total_paises_verificados} países"
                self.add_log(f"\n{'='*60}")
                self.add_log("RESUMEN VERIFICACIÓN")
                self.add_log(f"Países verificados: {self.total_paises_verificados}")
                self.add_log(f"Matches SQL-ERP: {self.matches_erp}/{self.total_paises_verificados}")
                self.add_log(f"Matches SQL-Sellin: {self.matches_sellin}/{self.total_paises_verificados}")
            else:
                self.error_message = "No se pudo verificar ningún país"
            
            self.progress_value = 100
            self.progress_text = "Completado"
            
        except Exception as e:
            self.error_message = f"Error ejecutando verificación: {str(e)}"
            self.add_log(f"ERROR: {str(e)}")
            self.add_log(traceback.format_exc())
        
        finally:
            self.loading = False
            yield
    
    def get_filtered_data(self) -> pd.DataFrame:
        """Obtener datos filtrados para la tabla"""
        if self.df_consolidado.empty:
            return pd.DataFrame()
        
        df = self.df_consolidado.copy()
        
        # Filtrar por país
        if self.pais_filter != "Todos":
            df = df[df['PAIS'] == self.pais_filter]
        
        # Filtrar por búsqueda
        if self.search_query:
            query_lower = self.search_query.lower()
            mask = (
                df['DESCRIPCION'].str.lower().str.contains(query_lower, na=False) |
                df['EAN'].astype(str).str.contains(query_lower, na=False)
            )
            df = df[mask]
        
        return df
    
    def export_csv(self) -> str:
        """Exportar resultados a CSV"""
        if self.modo == "comparacion" and not self.df_consolidado.empty:
            return self.df_consolidado.to_csv(index=False)
        elif self.modo == "verificacion" and not self.df_verificacion.empty:
            return self.df_verificacion.to_csv(index=False)
        return ""
    
    def export_logs(self) -> str:
        """Exportar logs"""
        return "\n".join(self.log_messages)
    
    def download_csv(self):
        """Trigger descarga CSV"""
        if self.modo == "comparacion" and not self.df_consolidado.empty:
            filename = f"resultados_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            return rx.download(data=self.export_csv(), filename=filename)
        elif self.modo == "verificacion" and not self.df_verificacion.empty:
            filename = f"verificacion_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            return rx.download(data=self.export_csv(), filename=filename)
    
    def download_logs(self):
        """Trigger descarga logs"""
        if len(self.log_messages) > 0:
            filename = f"logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            return rx.download(data=self.export_logs(), filename=filename)


# ============================================================================
# COMPONENTES DE UI
# ============================================================================

def sidebar() -> rx.Component:
    """Barra lateral con configuración"""
    return rx.box(
        rx.vstack(
            # Header
            rx.heading("⚙️ Configuración", size="6", mb="4"),
            
            # Modo de operación
            rx.text("Modo de Operación", weight="bold", size="2"),
            rx.radio_group(
                ["comparacion", "verificacion"],
                value=AppState.modo,
                on_change=AppState.set_modo,
            ),
            
            rx.divider(),
            
            # Fechas
            rx.text("Fecha Inicio", weight="bold", size="2"),
            rx.input(
                type="date",
                value=AppState.fecha_inicio,
                on_change=AppState.set_fecha_inicio,
                width="100%",
            ),
            
            rx.text("Fecha Fin", weight="bold", size="2", mt="2"),
            rx.input(
                type="date",
                value=AppState.fecha_fin,
                on_change=AppState.set_fecha_fin,
                width="100%",
            ),
            
            rx.divider(),
            
            # Países
            rx.text("Países", weight="bold", size="2"),
            rx.vstack(
                rx.checkbox(
                    "Chile",
                    checked=AppState.paises_seleccionados.contains("CHILE"),
                    on_change=lambda: AppState.toggle_pais("CHILE"),
                ),
                rx.checkbox(
                    "Perú",
                    checked=AppState.paises_seleccionados.contains("PERU"),
                    on_change=lambda: AppState.toggle_pais("PERU"),
                ),
                rx.checkbox(
                    "Colombia",
                    checked=AppState.paises_seleccionados.contains("COLOMBIA"),
                    on_change=lambda: AppState.toggle_pais("COLOMBIA"),
                ),
                rx.checkbox(
                    "Ecuador",
                    checked=AppState.paises_seleccionados.contains("ECUADOR"),
                    on_change=lambda: AppState.toggle_pais("ECUADOR"),
                ),
                spacing="2",
                align="start",
            ),
            
            rx.divider(),
            
            # Opciones
            rx.checkbox(
                "Guardar log en archivo",
                checked=AppState.guardar_log,
                on_change=AppState.toggle_guardar_log,
            ),
            
            rx.divider(),
            
            # Botón ejecutar
            rx.cond(
                AppState.modo == "comparacion",
                rx.button(
                    "🚀 Ejecutar Comparación",
                    on_click=AppState.ejecutar_comparacion,
                    loading=AppState.loading,
                    width="100%",
                    size="3",
                    color_scheme="blue",
                ),
                rx.button(
                    "🔍 Ejecutar Verificación",
                    on_click=AppState.ejecutar_verificacion,
                    loading=AppState.loading,
                    width="100%",
                    size="3",
                    color_scheme="green",
                ),
            ),
            
            # Progreso
            rx.cond(
                AppState.loading,
                rx.vstack(
                    rx.text(AppState.progress_text, size="1", color="gray"),
                    rx.progress(value=AppState.progress_value, width="100%"),
                    mt="2",
                    spacing="2",
                ),
                rx.fragment(),
            ),
            
            spacing="4",
            width="100%",
        ),
        width="300px",
        height="100vh",
        padding="6",
        bg=rx.color("gray", 2),
        border_right=f"1px solid {rx.color('gray', 6)}",
        overflow_y="auto",
    )


def metric_card(titulo: str, valor: str, delta: Optional[str] = None, delta_color: str = "gray") -> rx.Component:
    """Tarjeta de métrica"""
    return rx.card(
        rx.vstack(
            rx.text(titulo, size="2", color=rx.color("gray", 11)),
            rx.heading(valor, size="7"),
            rx.cond(
                delta is not None,
                rx.text(delta, size="1", color=rx.color(delta_color, 11)),
                rx.fragment(),
            ),
            spacing="1",
            align="start",
        ),
        width="100%",
    )


def metricas_comparacion() -> rx.Component:
    """Métricas para modo comparación"""
    return rx.grid(
        metric_card(
            "Total SQL Server",
            f"{AppState.total_sql:,.0f}",
        ),
        metric_card(
            "Total Snowflake ERP",
            f"{AppState.total_erp:,.0f}",
            delta=f"Δ {AppState.total_sql - AppState.total_erp:,.0f}",
            delta_color="blue",
        ),
        metric_card(
            "Total Snowflake Sellin",
            f"{AppState.total_sellin:,.0f}",
            delta=f"Δ {AppState.total_sql - AppState.total_sellin:,.0f}",
            delta_color="orange",
        ),
        metric_card(
            "Productos Únicos",
            f"{AppState.productos_unicos:,}",
        ),
        metric_card(
            "Registros Totales",
            f"{AppState.registros_totales:,}",
        ),
        metric_card(
            "Países Procesados",
            AppState.paises_seleccionados.length().to_string(),
        ),
        columns="3",
        spacing="4",
        width="100%",
    )


def metricas_verificacion() -> rx.Component:
    """Métricas para modo verificación"""
    return rx.grid(
        metric_card(
            "Países Verificados",
            str(AppState.total_paises_verificados),
        ),
        metric_card(
            "Matches SQL-ERP",
            f"{AppState.matches_erp}/{AppState.total_paises_verificados}",
            delta="100%",
            delta_color="green",
        ),
        metric_card(
            "Matches SQL-Sellin",
            f"{AppState.matches_sellin}/{AppState.total_paises_verificados}",
            delta="Var",
            delta_color="orange",
        ),
        columns="3",
        spacing="4",
        width="100%",
    )


def tabla_comparacion() -> rx.Component:
    """Tabla de resultados de comparación"""
    return rx.vstack(
        # Filtros
        rx.hstack(
            rx.input(
                placeholder="🔍 Buscar por EAN o descripción...",
                value=AppState.search_query,
                on_change=AppState.set_search_query,
                width="400px",
            ),
            rx.select(
                ["Todos", "CHILE", "PERU", "COLOMBIA", "ECUADOR"],
                value=AppState.pais_filter,
                on_change=AppState.set_pais_filter,
                placeholder="Filtrar por país",
            ),
            spacing="4",
            width="100%",
        ),
        
        # Tabla
        rx.cond(
            AppState.df_consolidado.empty,
            rx.callout(
                "No hay datos disponibles. Ejecuta una comparación primero.",
                icon="info",
                color_scheme="blue",
            ),
            rx.data_table(
                data=AppState.get_filtered_data(),
                pagination=True,
                search=False,  # Ya tenemos búsqueda custom
                sort=True,
            ),
        ),
        
        spacing="4",
        width="100%",
    )


def tabla_verificacion() -> rx.Component:
    """Tabla de resultados de verificación"""
    return rx.cond(
        AppState.df_verificacion.empty,
        rx.callout(
            "No hay datos disponibles. Ejecuta una verificación primero.",
            icon="info",
            color_scheme="blue",
        ),
        rx.data_table(
            data=AppState.df_verificacion,
            pagination=False,
            search=False,
            sort=True,
        ),
    )


def panel_logs() -> rx.Component:
    """Panel de logs"""
    return rx.accordion.root(
        rx.accordion.item(
            header=rx.text("📄 Logs (", AppState.log_messages.length(), " mensajes)"),
            content=rx.box(
                rx.text_area(
                    value=AppState.log_messages.join("\n"),
                    width="100%",
                    height="400px",
                    read_only=True,
                    font_family="monospace",
                    size="1",
                ),
                width="100%",
            ),
        ),
        collapsible=True,
        width="100%",
    )


def main_content() -> rx.Component:
    """Contenido principal"""
    return rx.box(
        rx.vstack(
            # Header
            rx.heading(
                rx.cond(
                    AppState.modo == "comparacion",
                    "📊 Comparación de Facturación Multi-Fuente",
                    "🔍 Verificación de Integridad de Datos ERP",
                ),
                size="8",
            ),
            
            rx.text(
                f"Período: {AppState.fecha_inicio} a {AppState.fecha_fin}",
                size="2",
                color=rx.color("gray", 11),
            ),
            
            # Mensajes
            rx.cond(
                AppState.error_message != "",
                rx.callout(
                    AppState.error_message,
                    icon="triangle_alert",
                    color_scheme="red",
                ),
                rx.fragment(),
            ),
            
            rx.cond(
                AppState.success_message != "",
                rx.callout(
                    AppState.success_message,
                    icon="circle_check",
                    color_scheme="green",
                ),
                rx.fragment(),
            ),
            
            rx.divider(),
            
            # Métricas
            rx.cond(
                AppState.modo == "comparacion",
                metricas_comparacion(),
                metricas_verificacion(),
            ),
            
            rx.divider(),
            
            # Tabla
            rx.heading("📋 Resultados", size="5"),
            rx.cond(
                AppState.modo == "comparacion",
                tabla_comparacion(),
                tabla_verificacion(),
            ),
            
            rx.divider(),
            
            # Logs
            panel_logs(),
            
            # Botones de descarga
            rx.hstack(
                rx.button(
                    "📅 Descargar CSV",
                    on_click=AppState.download_csv,
                    disabled=AppState.df_consolidado.empty & AppState.df_verificacion.empty,
                ),
                rx.button(
                    "📄 Descargar Logs",
                    on_click=AppState.download_logs,
                    disabled=AppState.log_messages.length() == 0,
                ),
                spacing="4",
            ),
            
            spacing="6",
            width="100%",
        ),
        flex="1",
        padding="6",
        overflow_y="auto",
    )


# ============================================================================
# PÁGINAS
# ============================================================================

def index() -> rx.Component:
    """Página principal"""
    return rx.flex(
        sidebar(),
        main_content(),
        direction="row",
        width="100%",
        height="100vh",
    )


# ============================================================================
# CONFIGURACIÓN DE LA APP
# ============================================================================

# Estilos globales
app = rx.App(
    theme=rx.theme(
        appearance="light",
        has_background=True,
        radius="medium",
        accent_color="blue",
    ),
)

app.add_page(index, route="/", title="Sistema de Comparación - Reflex")
