"""
Configuración Centralizada - Sistema de Hashing
Versión 2.1.0

Gestión de configuración flexible mediante:
1. Variables de entorno (.env)
2. Archivo config_tablas.json
3. Parámetros por código
4. Valores por defecto

Soporta ejecución en:
- Local (Windows/Linux/Mac)
- Docker
- Cloud (Azure, AWS, GCP)
- CI/CD pipelines

Autor: Ciencia de Datos
Fecha: 16 de diciembre de 2025
"""

import os
import json
from pathlib import Path
from typing import Dict, Optional, Any
import logging

# Intentar cargar python-dotenv (opcional)
try:
    from dotenv import load_dotenv
    load_dotenv()  # Carga variables de .env si existe
except ImportError:
    pass

logger = logging.getLogger(__name__)


class ConfiguracionHash:
    """
    Configuración centralizada del sistema de hashing.
    
    Prioridad de configuración (de mayor a menor):
    1. Variables de entorno (ej: HASH_BASE_DIR)
    2. Parámetros del constructor
    3. config_tablas.json
    4. Valores por defecto
    
    Variables de entorno soportadas:
        HASH_BASE_DIR: Directorio base del sistema
        HASH_CONTROL_DIR: Directorio de archivos de control
        HASH_BACKUP_DIR: Directorio de backups
        HASH_DIFERENCIAS_DIR: Directorio de reportes de diferencias
        HASH_LOGS_DIR: Directorio de logs
        HASH_BACKUP_AUTO: true/false para backup automático
        HASH_EMAIL_ENABLED: true/false para notificaciones
        HASH_CONFIG_FILE: Ruta al archivo config_tablas.json
    
    Ejemplo uso local:
        >>> config = ConfiguracionHash()
        >>> print(config.control_dir)
        C:\\Ciencia de Datos\\hashados\\control
    
    Ejemplo uso Docker:
        # .env
        HASH_BASE_DIR=/app/hashados
        HASH_LOGS_DIR=/var/log/hashados
        
        >>> config = ConfiguracionHash()
        >>> print(config.control_dir)
        /app/hashados/control
    
    Ejemplo uso Cloud (Azure):
        # Variables de entorno
        HASH_BASE_DIR=/mnt/storage/hashados
        HASH_BACKUP_DIR=/mnt/backups
        
        >>> config = ConfiguracionHash()
        >>> print(config.backup_dir)
        /mnt/backups
    """
    
    # Valores por defecto (Windows local)
    DEFAULT_BASE_DIR = "C:/Ciencia de Datos/hashados"
    DEFAULT_CONFIG_FILE = "config_tablas.json"
    
    def __init__(
        self,
        base_dir: Optional[str] = None,
        config_file: Optional[str] = None,
        crear_directorios: bool = True
    ):
        """
        Inicializa configuración del sistema.
        
        Args:
            base_dir (Optional[str]): Directorio base (override env/config)
            config_file (Optional[str]): Ruta a config_tablas.json
            crear_directorios (bool): Si True, crea directorios automáticamente
        """
        # 1. Resolver base_dir (parámetro > env > default)
        self.base_dir = Path(self._resolver_path(
            parametro=base_dir,
            env_var='HASH_BASE_DIR',
            default=self.DEFAULT_BASE_DIR
        ))
        
        # 2. Resolver config_file
        self.config_file = Path(self._resolver_path(
            parametro=config_file,
            env_var='HASH_CONFIG_FILE',
            default=str(self.base_dir / self.DEFAULT_CONFIG_FILE)
        ))
        
        # 3. Cargar configuración desde JSON
        self.config_json = self._cargar_config_json()
        
        # 4. Resolver directorios (env > JSON > default)
        self._configurar_directorios()
        
        # 5. Configurar opciones de comportamiento
        self._configurar_opciones()
        
        # 6. Crear directorios si es necesario
        if crear_directorios:
            self._crear_directorios()
        
        logger.info(f"✅ Configuración cargada: base_dir={self.base_dir}")
    
    def _resolver_path(
        self,
        parametro: Optional[str],
        env_var: str,
        default: str
    ) -> str:
        """Resuelve path con prioridad: parámetro > env > default."""
        if parametro:
            return parametro
        
        env_value = os.getenv(env_var)
        if env_value:
            return env_value
        
        return default
    
    def _cargar_config_json(self) -> Dict:
        """Carga config_tablas.json si existe."""
        if not self.config_file.exists():
            logger.warning(f"Config file no encontrado: {self.config_file}")
            return {}
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                logger.info(f"Config JSON cargado: {self.config_file}")
                return config
        except Exception as e:
            logger.error(f"Error al cargar config JSON: {e}")
            return {}
    
    def _configurar_directorios(self):
        """Configura todos los directorios del sistema."""
        config_global = self.config_json.get('configuracion_global', {})
        
        # Control dir
        self.control_dir = Path(self._resolver_path(
            parametro=None,
            env_var='HASH_CONTROL_DIR',
            default=str(self.base_dir / "control")
        ))
        
        # Backup dir
        self.backup_dir = Path(self._resolver_path(
            parametro=None,
            env_var='HASH_BACKUP_DIR',
            default=str(self.control_dir / "backups")
        ))
        
        # Diferencias dir
        self.diferencias_dir = Path(self._resolver_path(
            parametro=None,
            env_var='HASH_DIFERENCIAS_DIR',
            default=str(self.control_dir / "diferencias")
        ))
        
        # Logs dir
        self.logs_dir = Path(self._resolver_path(
            parametro=None,
            env_var='HASH_LOGS_DIR',
            default=str(self.control_dir)
        ))
        
        # Archivos específicos
        self.control_file = self.control_dir / "control.jsonl"
        self.alertas_file = self.logs_dir / "alertas.log"
    
    def _configurar_opciones(self):
        """Configura opciones de comportamiento."""
        config_global = self.config_json.get('configuracion_global', {})
        config_notif = self.config_json.get('notificaciones', {})
        
        # Backup automático
        backup_auto_str = os.getenv('HASH_BACKUP_AUTO', '').lower()
        if backup_auto_str in ('true', '1', 'yes'):
            self.backup_automatico = True
        elif backup_auto_str in ('false', '0', 'no'):
            self.backup_automatico = False
        else:
            self.backup_automatico = config_global.get('backup_automatico', False)
        
        # Notificaciones email
        email_enabled_str = os.getenv('HASH_EMAIL_ENABLED', '').lower()
        if email_enabled_str in ('true', '1', 'yes'):
            self.email_enabled = True
        elif email_enabled_str in ('false', '0', 'no'):
            self.email_enabled = False
        else:
            self.email_enabled = config_notif.get('email_enabled', False)
        
        # Buscar diferencias por defecto
        self.buscar_diferencias_default = config_global.get('buscar_diferencias_default', 1)
        
        # Decimales para floats
        self.decimales_float = config_global.get('decimales_float', 2)
        
        # Encoding
        self.encoding = config_global.get('encoding', 'utf-8')
        
        # Días retención diferencias
        self.dias_retencion_diferencias = int(
            os.getenv('HASH_DIAS_RETENCION_DIFERENCIAS', 
                     config_global.get('dias_retencion_diferencias', 30))
        )
        
        # Configuración avanzada
        self.max_workers = int(os.getenv('HASH_MAX_WORKERS', 4))
        self.sample_size = float(os.getenv('HASH_SAMPLE_SIZE', 0.1))
        self.log_level = os.getenv('HASH_LOG_LEVEL', 'INFO')
        self.date_format = os.getenv('HASH_DATE_FORMAT', '%Y%m%d_%H%M%S')
        self.backup_prefix = os.getenv('HASH_BACKUP_PREFIX', 'control_backup_')
        self.diferencias_prefix = os.getenv('HASH_DIFERENCIAS_PREFIX', 'diff_')
        self.control_extension = os.getenv('HASH_CONTROL_EXTENSION', '.jsonl')
        self.diferencias_extension = os.getenv('HASH_DIFERENCIAS_EXTENSION', '.csv')
        
        # Opciones booleanas avanzadas
        enable_cache_str = os.getenv('HASH_ENABLE_CACHE', 'true').lower()
        self.enable_cache = enable_cache_str in ('true', '1', 'yes')
        
        auto_create_str = os.getenv('HASH_AUTO_CREATE_DIRS', 'true').lower()
        self.auto_create_dirs = auto_create_str in ('true', '1', 'yes')
        
        # SMTP avanzado
        self.smtp_timeout = int(os.getenv('HASH_SMTP_TIMEOUT', 30))
        smtp_tls_str = os.getenv('HASH_SMTP_USE_TLS', 'true').lower()
        self.smtp_use_tls = smtp_tls_str in ('true', '1', 'yes')
        
        # Performance
        enable_parallel_str = os.getenv('HASH_ENABLE_PARALLEL', 'true').lower()
        self.enable_parallel = enable_parallel_str in ('true', '1', 'yes')
        
        enable_fast_str = os.getenv('HASH_ENABLE_FAST_MODE', 'false').lower()
        self.enable_fast_mode = enable_fast_str in ('true', '1', 'yes')
        
        self.chunk_size = int(os.getenv('HASH_CHUNK_SIZE', 10000))
        self.memory_limit = int(os.getenv('HASH_MEMORY_LIMIT', 2048))
    
    def _crear_directorios(self):
        """Crea todos los directorios necesarios."""
        directorios = [
            self.base_dir,
            self.control_dir,
            self.backup_dir,
            self.diferencias_dir,
            self.logs_dir
        ]
        
        for directorio in directorios:
            try:
                directorio.mkdir(parents=True, exist_ok=True)
                logger.debug(f"Directorio creado/verificado: {directorio}")
            except Exception as e:
                logger.error(f"Error al crear directorio {directorio}: {e}")
    
    def obtener_config_notificaciones(self) -> Dict:
        """Obtiene configuración de notificaciones con variables de entorno."""
        config_notif = self.config_json.get('notificaciones', {})
        
        # Override con variables de entorno
        return {
            'email_enabled': self.email_enabled,
            'smtp_server': os.getenv('HASH_SMTP_SERVER', config_notif.get('smtp_server', '')),
            'smtp_port': int(os.getenv('HASH_SMTP_PORT', config_notif.get('smtp_port', 587))),
            'smtp_user': os.getenv('HASH_SMTP_USER', config_notif.get('smtp_user', '')),
            'smtp_password': os.getenv('HASH_SMTP_PASSWORD', config_notif.get('smtp_password', '')),
            'destinatarios': self._obtener_destinatarios(config_notif),
            'asunto_plantilla': config_notif.get('asunto_plantilla', '[ALERTA HASH] {tabla} - {pais}'),
            'smtp_timeout': self.smtp_timeout,
            'smtp_use_tls': self.smtp_use_tls
        }
    
    def _obtener_destinatarios(self, config_notif: Dict) -> list:
        """Obtiene lista de destinatarios desde env o config."""
        # Variable de entorno (separada por comas)
        env_dest = os.getenv('HASH_EMAIL_DESTINATARIOS')
        if env_dest:
            return [email.strip() for email in env_dest.split(',')]
        
        # Config JSON
        return config_notif.get('destinatarios', [])
    
    def obtener_config_tabla(self, tabla: str) -> Optional[Dict]:
        """
        Obtiene configuración específica de una tabla.
        
        Args:
            tabla (str): Nombre de la tabla
        
        Returns:
            Optional[Dict]: Configuración de la tabla o None
        """
        tablas = self.config_json.get('tablas', [])
        for tabla_config in tablas:
            if tabla_config.get('nombre') == tabla:
                return tabla_config
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Exporta configuración completa como diccionario."""
        return {
            # Directorios
            'base_dir': str(self.base_dir),
            'control_dir': str(self.control_dir),
            'backup_dir': str(self.backup_dir),
            'diferencias_dir': str(self.diferencias_dir),
            'logs_dir': str(self.logs_dir),
            'control_file': str(self.control_file),
            'alertas_file': str(self.alertas_file),
            
            # Opciones principales
            'backup_automatico': self.backup_automatico,
            'email_enabled': self.email_enabled,
            'buscar_diferencias_default': self.buscar_diferencias_default,
            'decimales_float': self.decimales_float,
            'encoding': self.encoding,
            'dias_retencion_diferencias': self.dias_retencion_diferencias,
            
            # Configuración avanzada
            'max_workers': self.max_workers,
            'sample_size': self.sample_size,
            'log_level': self.log_level,
            'date_format': self.date_format,
            'backup_prefix': self.backup_prefix,
            'diferencias_prefix': self.diferencias_prefix,
            'control_extension': self.control_extension,
            'diferencias_extension': self.diferencias_extension,
            'enable_cache': self.enable_cache,
            'auto_create_dirs': self.auto_create_dirs,
            
            # SMTP
            'smtp_timeout': self.smtp_timeout,
            'smtp_use_tls': self.smtp_use_tls,
            
            # Performance
            'enable_parallel': self.enable_parallel,
            'enable_fast_mode': self.enable_fast_mode,
            'chunk_size': self.chunk_size,
            'memory_limit': self.memory_limit
        }
    
    def __repr__(self) -> str:
        """Representación string de la configuración."""
        return (
            f"ConfiguracionHash(\n"
            f"  base_dir={self.base_dir}\n"
            f"  control_dir={self.control_dir}\n"
            f"  backup_automatico={self.backup_automatico}\n"
            f"  email_enabled={self.email_enabled}\n"
            f")"
        )


# Instancia global de configuración (singleton pattern)
_config_global: Optional[ConfiguracionHash] = None


def obtener_configuracion(
    base_dir: Optional[str] = None,
    config_file: Optional[str] = None,
    forzar_recarga: bool = False
) -> ConfiguracionHash:
    """
    Obtiene instancia de configuración (singleton).
    
    Args:
        base_dir (Optional[str]): Directorio base (solo primera vez)
        config_file (Optional[str]): Archivo de config (solo primera vez)
        forzar_recarga (bool): Si True, recarga configuración
    
    Returns:
        ConfiguracionHash: Instancia de configuración
    
    Ejemplo:
        >>> config = obtener_configuracion()
        >>> print(config.control_dir)
    """
    global _config_global
    
    if _config_global is None or forzar_recarga:
        _config_global = ConfiguracionHash(
            base_dir=base_dir,
            config_file=config_file
        )
    
    return _config_global


def limpiar_configuracion():
    """Limpia configuración global (útil para testing)."""
    global _config_global
    _config_global = None
