"""
Centralized Logger - Sistema de logging estructurado
====================================================

Funcionalidades:
- Logs en consola con colores
- Logs en archivo con rotación automática
- Formato JSON estructurado
- Soporte Azure Log Analytics (opcional)
- Context managers para tracking de tiempo

Uso básico:
    from utils.centralized_logger import CentralizedLogger
    
    logger = CentralizedLogger(
        app_name='mi_app',
        pais='CHI',
        log_dir='C:/logs'
    )
    
    logger.info("Proceso iniciado", filas=1000, tabla='FACTURACION')
    logger.warning("Datos faltantes", columna='PRECIO', cantidad=5)
    logger.error("Error crítico", error=str(e))

Context manager para tracking:
    with logger.timed_operation("Carga de datos"):
        # Tu código aquí
        procesar_datos()
    # Automáticamente registra duración
"""
import logging
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from logging.handlers import RotatingFileHandler
import sys


class JsonFormatter(logging.Formatter):
    """
    Formatea logs en JSON estructurado
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """
        Convierte LogRecord a JSON
        """
        log_data = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }
        
        # Agregar campos extra
        if hasattr(record, 'execution_id'):
            log_data['execution_id'] = record.execution_id
        if hasattr(record, 'pais'):
            log_data['pais'] = record.pais
        if hasattr(record, 'tabla'):
            log_data['tabla'] = record.tabla
        if hasattr(record, 'filas'):
            log_data['filas'] = record.filas
        if hasattr(record, 'duracion_segundos'):
            log_data['duracion_segundos'] = record.duracion_segundos
        
        # Agregar todos los kwargs pasados
        for key, value in record.__dict__.items():
            if key not in [
                'name', 'msg', 'args', 'created', 'filename', 'funcName',
                'levelname', 'levelno', 'lineno', 'module', 'msecs',
                'message', 'pathname', 'process', 'processName',
                'relativeCreated', 'thread', 'threadName', 'exc_info',
                'exc_text', 'stack_info', 'getMessage', 'execution_id',
                'pais', 'tabla', 'filas', 'duracion_segundos'
            ]:
                log_data[key] = value
        
        # Exception info
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False, default=str)


class ColoredConsoleFormatter(logging.Formatter):
    """
    Formatea logs con colores para consola
    """
    
    # Colores ANSI
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record: logging.LogRecord) -> str:
        """
        Formatea con color
        """
        color = self.COLORS.get(record.levelname, self.RESET)
        
        # Formato: TIMESTAMP [LEVEL] app_name - message
        timestamp = datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S')
        
        # Construir mensaje base
        base_msg = f"{timestamp} [{color}{record.levelname:8}{self.RESET}] {record.name} - {record.getMessage()}"
        
        # Agregar campos extra si existen
        extras = []
        if hasattr(record, 'execution_id'):
            extras.append(f"exec_id={record.execution_id[:8]}...")
        if hasattr(record, 'tabla'):
            extras.append(f"tabla={record.tabla}")
        if hasattr(record, 'filas'):
            extras.append(f"filas={record.filas:,}")
        if hasattr(record, 'duracion_segundos'):
            extras.append(f"duracion={record.duracion_segundos:.1f}s")
        
        if extras:
            base_msg += f" | {', '.join(extras)}"
        
        return base_msg


class CentralizedLogger:
    """
    Logger centralizado con múltiples handlers
    """
    
    def __init__(
        self,
        app_name: str,
        pais: Optional[str] = None,
        log_dir: str = 'C:/Ciencia de Datos/logs',
        console_level: str = 'INFO',
        file_level: str = 'DEBUG',
        enable_azure: bool = False
    ):
        """
        Inicializa logger centralizado
        
        Args:
            app_name: Nombre de la aplicación
            pais: Código de país (opcional)
            log_dir: Directorio para archivos de log
            console_level: Nivel mínimo para consola (DEBUG, INFO, WARNING, ERROR)
            file_level: Nivel mínimo para archivo
            enable_azure: Habilitar Azure Log Analytics (requiere config)
        """
        self.app_name = app_name
        self.pais = pais
        self.log_dir = Path(log_dir)
        self.enable_azure = enable_azure
        
        # Crear directorio de logs si no existe
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Crear logger
        self.logger = logging.getLogger(app_name)
        self.logger.setLevel(logging.DEBUG)  # Capturar todo, filtrar en handlers
        
        # Limpiar handlers existentes
        self.logger.handlers.clear()
        
        # Handler 1: Consola con colores
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, console_level.upper()))
        console_handler.setFormatter(ColoredConsoleFormatter())
        self.logger.addHandler(console_handler)
        
        # Handler 2: Archivo JSON con rotación
        log_file = self.log_dir / f"{app_name}_{pais or 'GLOBAL'}_{datetime.now().strftime('%Y%m%d')}.json"
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, file_level.upper()))
        file_handler.setFormatter(JsonFormatter())
        self.logger.addHandler(file_handler)
        
        # Handler 3: Azure Log Analytics (si está habilitado)
        if enable_azure:
            self._setup_azure_handler()
        
        # Context para operaciones
        self._operation_stack = []
        
        self.logger.info(
            f"Logger inicializado - App: {app_name}, País: {pais or 'N/A'}, Log dir: {log_dir}"
        )
    
    def _setup_azure_handler(self):
        """
        Configura handler para Azure Log Analytics
        Requiere: pip install azure-monitor-opentelemetry
        """
        try:
            # TODO: Implementar cuando se tenga Azure configurado
            # from azure.monitor.opentelemetry import AzureMonitorLogHandler
            # azure_handler = AzureMonitorLogHandler(
            #     connection_string=os.getenv('AZURE_LOG_ANALYTICS_CONNECTION_STRING')
            # )
            # self.logger.addHandler(azure_handler)
            pass
        except ImportError:
            self.logger.warning(
                "Azure Monitor no disponible. "
                "Instalar: pip install azure-monitor-opentelemetry"
            )
    
    def _log(self, level: str, message: str, **kwargs):
        """
        Log interno con campos extra
        """
        # Agregar pais si está configurado
        if self.pais and 'pais' not in kwargs:
            kwargs['pais'] = self.pais
        
        # Log con extra fields
        log_method = getattr(self.logger, level.lower())
        log_method(message, extra=kwargs)
    
    def debug(self, message: str, **kwargs):
        """Log nivel DEBUG"""
        self._log('DEBUG', message, **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log nivel INFO"""
        self._log('INFO', message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log nivel WARNING"""
        self._log('WARNING', message, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log nivel ERROR"""
        self._log('ERROR', message, **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log nivel CRITICAL"""
        self._log('CRITICAL', message, **kwargs)
    
    def exception(self, message: str, **kwargs):
        """
        Log de excepción con stack trace
        Usar dentro de except block
        """
        if self.pais and 'pais' not in kwargs:
            kwargs['pais'] = self.pais
        self.logger.exception(message, extra=kwargs)
    
    def timed_operation(self, operation_name: str, **kwargs):
        """
        Context manager para medir duración de operaciones
        
        Uso:
            with logger.timed_operation("Carga de datos", tabla='FACTURACION'):
                procesar_datos()
        """
        return TimedOperation(self, operation_name, **kwargs)


class TimedOperation:
    """
    Context manager para operaciones con timing
    """
    
    def __init__(self, logger: CentralizedLogger, operation_name: str, **kwargs):
        self.logger = logger
        self.operation_name = operation_name
        self.kwargs = kwargs
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        self.logger.info(
            f"Iniciando: {self.operation_name}",
            operation=self.operation_name,
            **self.kwargs
        )
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duracion = (datetime.now() - self.start_time).total_seconds()
        
        if exc_type is None:
            # Operación exitosa
            self.logger.info(
                f"Completado: {self.operation_name}",
                operation=self.operation_name,
                duracion_segundos=duracion,
                **self.kwargs
            )
        else:
            # Operación falló
            self.logger.error(
                f"Falló: {self.operation_name} - {exc_val}",
                operation=self.operation_name,
                duracion_segundos=duracion,
                error_type=exc_type.__name__,
                **self.kwargs
            )
        
        return False  # No suprimir excepción


# Función helper para crear logger rápidamente
def get_logger(app_name: str, pais: Optional[str] = None) -> CentralizedLogger:
    """
    Crea un logger centralizado
    
    Ejemplo:
        >>> from utils.centralized_logger import get_logger
        >>> logger = get_logger('mi_app', 'CHI')
        >>> logger.info("Proceso iniciado")
    """
    return CentralizedLogger(app_name, pais)


if __name__ == "__main__":
    # Test del logger
    print("Testing Centralized Logger...\n")
    
    logger = CentralizedLogger('test_app', pais='CHI')
    
    logger.debug("Mensaje de debug", variable='valor123')
    logger.info("Proceso iniciado", filas=1000, tabla='FACTURACION_CHILE')
    logger.warning("Datos faltantes", columna='PRECIO', cantidad=5)
    logger.error("Error detectado", error_code='E001')
    
    # Test context manager
    print("\nTest timed operation:")
    with logger.timed_operation("Operación de prueba", tabla='TEST'):
        import time
        time.sleep(1)
    
    # Test exception logging
    print("\nTest exception:")
    try:
        raise ValueError("Error intencional para test")
    except Exception:
        logger.exception("Excepción capturada", contexto='test')
    
    print(f"\n✅ Logger funcionando correctamente")
    print(f"📂 Logs guardados en: {logger.log_dir}")
