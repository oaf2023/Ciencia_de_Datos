"""
Secret Manager - Gestión centralizada de credenciales
=======================================================

Soporta dos modos:
1. DEV: Lee de .env (actual, sin costo)
2. PROD: Lee de Azure Key Vault (futuro, cuando estés listo)

Uso:
    from utils.secret_manager import SecretManager
    
    secrets = SecretManager()
    
    # Obtener secreto individual
    password = secrets.get_secret('SNOWFLAKE_PASSWORD')
    
    # Obtener config completa
    config = secrets.get_snowflake_config('CHI')
    conn = snowflake.connector.connect(**config)

Variables de entorno requeridas:
    ENVIRONMENT=dev|prod  (default: dev)
    
    # Si ENVIRONMENT=prod:
    AZURE_VAULT_URL=https://tu-vault.vault.azure.net/
"""
import os
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class SecretManager:
    """
    Gestor de secretos que funciona en dev (.env) y prod (Azure Key Vault)
    """
    
    def __init__(self):
        """
        Inicializa el Secret Manager detectando el entorno automáticamente
        """
        self.env = os.getenv('ENVIRONMENT', 'dev').lower()
        self.vault_client = None
        
        logger.info(f"Secret Manager inicializado - Entorno: {self.env}")
        
        if self.env == 'prod':
            self._init_azure_vault()
        else:
            self._init_dotenv()
    
    def _init_dotenv(self):
        """Inicializa dotenv para desarrollo (GRATIS)"""
        try:
            from dotenv import load_dotenv
            load_dotenv()
            logger.info("✅ Usando .env para secretos (modo DEV)")
        except ImportError:
            logger.warning("python-dotenv no instalado, usando solo os.getenv()")
    
    def _init_azure_vault(self):
        """Inicializa Azure Key Vault para producción (OPCIONAL)"""
        try:
            from azure.identity import DefaultAzureCredential
            from azure.keyvault.secrets import SecretClient
            
            vault_url = os.getenv('AZURE_VAULT_URL')
            if not vault_url:
                logger.error("AZURE_VAULT_URL no configurado, fallback a .env")
                self.env = 'dev'
                self._init_dotenv()
                return
            
            credential = DefaultAzureCredential()
            self.vault_client = SecretClient(
                vault_url=vault_url,
                credential=credential
            )
            logger.info(f"✅ Conectado a Azure Key Vault: {vault_url}")
            
        except ImportError:
            logger.error(
                "azure-identity o azure-keyvault-secrets no instalados. "
                "Instalar con: pip install azure-identity azure-keyvault-secrets"
            )
            logger.info("Fallback a .env")
            self.env = 'dev'
            self._init_dotenv()
        except Exception as e:
            logger.error(f"Error conectando a Azure Key Vault: {e}")
            logger.info("Fallback a .env")
            self.env = 'dev'
            self._init_dotenv()
    
    def get_secret(self, name: str) -> Optional[str]:
        """
        Obtiene un secreto por nombre
        
        Args:
            name: Nombre del secreto (ej: 'SNOWFLAKE_PASSWORD')
        
        Returns:
            Valor del secreto o None si no existe
        
        Ejemplo:
            >>> secrets = SecretManager()
            >>> password = secrets.get_secret('SNOWFLAKE_PASSWORD')
        """
        if self.env == 'dev':
            # Leer de .env o variables de entorno
            value = os.getenv(name)
            if value is None:
                logger.warning(f"Secreto '{name}' no encontrado en .env")
            return value
        
        else:
            # Leer de Azure Key Vault
            try:
                # Azure Key Vault usa guiones en vez de guiones bajos
                vault_name = name.replace('_', '-')
                secret = self.vault_client.get_secret(vault_name)
                return secret.value
            except Exception as e:
                logger.error(f"Error obteniendo secreto '{name}' de Key Vault: {e}")
                # Fallback a variable de entorno
                return os.getenv(name)
    
    def get_snowflake_config(self, pais: str) -> Dict[str, str]:
        """
        Obtiene configuración completa de Snowflake para un país
        
        Args:
            pais: Código de país (CHI, COL, ECU, PER)
        
        Returns:
            Dict con configuración lista para snowflake.connector.connect()
        
        Ejemplo:
            >>> secrets = SecretManager()
            >>> config = secrets.get_snowflake_config('CHI')
            >>> conn = snowflake.connector.connect(**config)
        """
        pais_upper = pais.upper()
        
        config = {
            'account': self.get_secret('SNOWFLAKE_ACCOUNT'),
            'user': self.get_secret('SNOWFLAKE_USER'),
            'password': self.get_secret('SNOWFLAKE_PASSWORD'),
            'warehouse': self.get_secret('SNOWFLAKE_WAREHOUSE'),
            'database': self.get_secret(f'SNOWFLAKE_DATABASE_{pais_upper}'),
            'schema': self.get_secret(f'SNOWFLAKE_SCHEMA_{pais_upper}'),
            'role': self.get_secret('SNOWFLAKE_ROLE'),
        }
        
        # Validar que todos los valores existan
        missing = [k for k, v in config.items() if v is None]
        if missing:
            logger.warning(
                f"Faltan configuraciones de Snowflake para {pais}: {missing}"
            )
        
        return config
    
    def get_sqlserver_config(self, pais: str) -> Dict[str, str]:
        """
        Obtiene configuración completa de SQL Server para un país
        
        Args:
            pais: Código de país (CHILE, COLOMBIA, ECUADOR, PERU)
        
        Returns:
            Dict con configuración de SQL Server
        
        Ejemplo:
            >>> secrets = SecretManager()
            >>> config = secrets.get_sqlserver_config('CHILE')
            >>> conn_str = (
            ...     f"DRIVER={{SQL Server}};"
            ...     f"SERVER={config['server']};"
            ...     f"DATABASE={config['database']};"
            ...     f"UID={config['username']};"
            ...     f"PWD={config['password']}"
            ... )
        """
        pais_upper = pais.upper()
        
        config = {
            'server': self.get_secret(f'SQL_SERVER_{pais_upper}'),
            'database': self.get_secret(f'SQL_DATABASE_{pais_upper}'),
            'username': self.get_secret(f'SQL_USERNAME_{pais_upper}'),
            'password': self.get_secret(f'SQL_PASSWORD_{pais_upper}'),
        }
        
        # Validar
        missing = [k for k, v in config.items() if v is None]
        if missing:
            logger.warning(
                f"Faltan configuraciones de SQL Server para {pais}: {missing}"
            )
        
        return config
    
    def test_connection(self, service: str, pais: str = None) -> bool:
        """
        Prueba la conexión a un servicio
        
        Args:
            service: 'snowflake' o 'sqlserver'
            pais: Código de país (requerido para ambos)
        
        Returns:
            True si la conexión es exitosa
        
        Ejemplo:
            >>> secrets = SecretManager()
            >>> if secrets.test_connection('snowflake', 'CHI'):
            ...     print("✅ Conexión exitosa")
        """
        if service == 'snowflake':
            try:
                import snowflake.connector
                config = self.get_snowflake_config(pais)
                conn = snowflake.connector.connect(**config)
                conn.cursor().execute("SELECT CURRENT_VERSION()")
                conn.close()
                logger.info(f"✅ Conexión Snowflake {pais} exitosa")
                return True
            except Exception as e:
                logger.error(f"❌ Error conexión Snowflake {pais}: {e}")
                return False
        
        elif service == 'sqlserver':
            try:
                import pyodbc
                config = self.get_sqlserver_config(pais)
                conn_str = (
                    f"DRIVER={{SQL Server}};"
                    f"SERVER={config['server']};"
                    f"DATABASE={config['database']};"
                    f"UID={config['username']};"
                    f"PWD={config['password']}"
                )
                conn = pyodbc.connect(conn_str)
                conn.cursor().execute("SELECT @@VERSION")
                conn.close()
                logger.info(f"✅ Conexión SQL Server {pais} exitosa")
                return True
            except Exception as e:
                logger.error(f"❌ Error conexión SQL Server {pais}: {e}")
                return False
        
        else:
            logger.error(f"Servicio '{service}' no soportado")
            return False


# Función de conveniencia para uso rápido
def get_snowflake_connection(pais: str):
    """
    Obtiene una conexión a Snowflake de manera simple
    
    Ejemplo:
        >>> from utils.secret_manager import get_snowflake_connection
        >>> conn = get_snowflake_connection('CHI')
    """
    import snowflake.connector
    secrets = SecretManager()
    config = secrets.get_snowflake_config(pais)
    return snowflake.connector.connect(**config)


if __name__ == "__main__":
    # Test básico
    print("Testing Secret Manager...")
    
    secrets = SecretManager()
    
    print(f"\nEntorno: {secrets.env}")
    print(f"Snowflake Account: {secrets.get_secret('SNOWFLAKE_ACCOUNT')}")
    
    print("\nConfig Snowflake Chile:")
    config_chi = secrets.get_snowflake_config('CHI')
    for key, value in config_chi.items():
        # Ocultar passwords
        if 'password' in key.lower():
            print(f"  {key}: ***")
        else:
            print(f"  {key}: {value}")
    
    print("\n✅ Secret Manager listo para usar")
    print("💡 Para producción, configurar ENVIRONMENT=prod y AZURE_VAULT_URL")
