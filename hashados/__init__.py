"""
__init__.py para el paquete hashados.

Permite importar directamente:
    from hashados import HashControlador

Versión 2.1.0 - Nuevas funcionalidades:
- Configuración centralizada multi-entorno
- Backup automático de control (configurable)
- Notificaciones por email (configurable)
- Dashboard Streamlit interactivo
"""

from .hash_control import HashControlador
from .utils import (
    cargar_config_tablas,
    generar_query_sql,
    leer_historial_completo,
    obtener_estadisticas_control,
    formatear_fecha_rango,
    validar_columnas_clave,
    crear_backup_control,
    limpiar_diferencias_antiguas,
    generar_reporte_alertas
)

# Importar configuración centralizada
try:
    from .config import ConfiguracionHash, obtener_configuracion, limpiar_configuracion
    __all_config__ = ["ConfiguracionHash", "obtener_configuracion", "limpiar_configuracion"]
except ImportError:
    __all_config__ = []

# Importar notificaciones solo si está disponible
try:
    from .notificaciones import NotificadorEmail
    __all_notif__ = ["NotificadorEmail"]
except ImportError:
    __all_notif__ = []

__version__ = "2.1.0"
__author__ = "Ciencia de Datos"
__all__ = [
    "HashControlador",
    "cargar_config_tablas",
    "generar_query_sql",
    "leer_historial_completo",
    "obtener_estadisticas_control",
    "formatear_fecha_rango",
    "validar_columnas_clave",
    "crear_backup_control",
    "limpiar_diferencias_antiguas",
    "generar_reporte_alertas"
] + __all_config__ + __all_notif__
