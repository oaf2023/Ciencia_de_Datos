# 🔐 SECRET MANAGER
## Gestión Centralizada de Credenciales

**Archivo:** `utils/secret_manager.py`  
**Versión:** 1.0  
**Fecha:** 12 de diciembre de 2025

---

## 🎯 PROPÓSITO

Centralizar la gestión de credenciales para:
- ✅ **Seguridad:** No guardar passwords en código
- ✅ **Flexibilidad:** Soporte dev (.env) y prod (Azure Key Vault)
- ✅ **Simplicidad:** API única para todos los servicios
- ✅ **Migración fácil:** De .env a Azure Key Vault sin cambiar código

---

## 📦 INSTALACIÓN

### **Dependencias mínimas (Dev):**
```powershell
pip install python-dotenv
```

### **Dependencias completas (Prod - Azure Key Vault):**
```powershell
pip install python-dotenv azure-identity azure-keyvault-secrets
```

---

## 🔧 CONFIGURACIÓN

### **Modo DEV (Actual - $0):**

**1. Archivo `.env` en raíz del proyecto:**
```env
# Configuración de entorno
ENVIRONMENT=dev

# Snowflake
SNOWFLAKE_ACCOUNT=QOB68501-GENOMMALAB
SNOWFLAKE_USER=OAFONTANA
SNOWFLAKE_PASSWORD=tu_password_aqui
SNOWFLAKE_WAREHOUSE=WH_DEV
SNOWFLAKE_ROLE=DEVELOPER

# Snowflake por país
SNOWFLAKE_DATABASE_CHI=DEV_LND
SNOWFLAKE_SCHEMA_CHI=_ERP_CHI

SNOWFLAKE_DATABASE_COL=DEV_LND
SNOWFLAKE_SCHEMA_COL=_ERP_COL

SNOWFLAKE_DATABASE_ECU=DEV_LND
SNOWFLAKE_SCHEMA_ECU=_ERP_ECU

SNOWFLAKE_DATABASE_PER=DEV_LND
SNOWFLAKE_SCHEMA_PER=_ERP_PER

# SQL Server por país
SQL_SERVER_CHILE=servidor_chile.com
SQL_DATABASE_CHILE=ERP_CHILE
SQL_USERNAME_CHILE=usuario
SQL_PASSWORD_CHILE=password

SQL_SERVER_COLOMBIA=servidor_colombia.com
SQL_DATABASE_COLOMBIA=ERP_COLOMBIA
SQL_USERNAME_COLOMBIA=usuario
SQL_PASSWORD_COLOMBIA=password

# ... ECU, PER igual
```

**2. `.gitignore` debe incluir:**
```
.env
*.env
.env.*
```

### **Modo PROD (Futuro - ~$0.30/mes):**

**1. Variables de entorno adicionales:**
```env
ENVIRONMENT=prod
AZURE_VAULT_URL=https://tu-keyvault.vault.azure.net/
```

**2. Configuración Azure:**
```powershell
# Login Azure
az login

# Crear Key Vault
az keyvault create `
  --name tu-keyvault `
  --resource-group tu-resource-group `
  --location eastus

# Agregar secretos (guiones en vez de guiones bajos)
az keyvault secret set --vault-name tu-keyvault --name SNOWFLAKE-ACCOUNT --value "QOB68501-GENOMMALAB"
az keyvault secret set --vault-name tu-keyvault --name SNOWFLAKE-PASSWORD --value "tu_password"
# ... más secretos
```

**3. Permisos:**
```powershell
# Dar acceso a tu identidad
az keyvault set-policy `
  --name tu-keyvault `
  --upn tu-email@empresa.com `
  --secret-permissions get list
```

---

## 💻 USO BÁSICO

### **1. Obtener secreto individual:**

```python
from utils.secret_manager import SecretManager

secrets = SecretManager()

# Obtener un secreto
password = secrets.get_secret('SNOWFLAKE_PASSWORD')
account = secrets.get_secret('SNOWFLAKE_ACCOUNT')

print(f"Account: {account}")
print(f"Password: ***")  # No imprimir passwords!
```

### **2. Conexión Snowflake (Recomendado):**

```python
from utils.secret_manager import SecretManager
import snowflake.connector

secrets = SecretManager()

# Obtener config completa
config = secrets.get_snowflake_config('CHI')

# Conectar
conn = snowflake.connector.connect(**config)

# Usar conexión
cursor = conn.cursor()
cursor.execute("SELECT CURRENT_VERSION()")
print(cursor.fetchone())

cursor.close()
conn.close()
```

### **3. Conexión Snowflake (Función helper):**

```python
from utils.secret_manager import get_snowflake_connection

# Forma más corta
conn = get_snowflake_connection('CHI')

# Usar...
cursor = conn.cursor()
cursor.execute("SELECT COUNT(*) FROM MI_TABLA")
print(cursor.fetchone())

cursor.close()
conn.close()
```

### **4. Conexión SQL Server:**

```python
from utils.secret_manager import SecretManager
import pyodbc

secrets = SecretManager()

# Obtener config SQL Server
config = secrets.get_sqlserver_config('CHILE')

# Construir connection string
conn_str = (
    f"DRIVER={{SQL Server}};"
    f"SERVER={config['server']};"
    f"DATABASE={config['database']};"
    f"UID={config['username']};"
    f"PWD={config['password']}"
)

# Conectar
conn = pyodbc.connect(conn_str)

# Usar...
cursor = conn.cursor()
cursor.execute("SELECT @@VERSION")
print(cursor.fetchone())

cursor.close()
conn.close()
```

### **5. Test de conexión:**

```python
from utils.secret_manager import SecretManager

secrets = SecretManager()

# Test Snowflake
if secrets.test_connection('snowflake', 'CHI'):
    print("✅ Snowflake Chile OK")
else:
    print("❌ Error conexión Snowflake Chile")

# Test SQL Server
if secrets.test_connection('sqlserver', 'CHILE'):
    print("✅ SQL Server Chile OK")
else:
    print("❌ Error conexión SQL Server Chile")
```

---

## 🔄 MIGRACIÓN DE SCRIPTS EXISTENTES

### **Antes (método antiguo):**

```python
import os
from dotenv import load_dotenv
import snowflake.connector

load_dotenv()

conn = snowflake.connector.connect(
    account=os.getenv('SNOWFLAKE_ACCOUNT'),
    user=os.getenv('SNOWFLAKE_USER'),
    password=os.getenv('SNOWFLAKE_PASSWORD'),
    warehouse=os.getenv('SNOWFLAKE_WAREHOUSE'),
    database=os.getenv('SNOWFLAKE_DATABASE_CHI'),
    schema=os.getenv('SNOWFLAKE_SCHEMA_CHI'),
    role=os.getenv('SNOWFLAKE_ROLE'),
)
```

### **Después (Secret Manager):**

```python
from utils.secret_manager import get_snowflake_connection

conn = get_snowflake_connection('CHI')
```

**Ventajas:**
- ✅ 1 línea vs 11 líneas
- ✅ Listo para Azure Key Vault
- ✅ Validación automática
- ✅ Mejor logging

---

## 📋 API COMPLETA

### **Clase SecretManager**

```python
class SecretManager:
    """Gestor de secretos para dev y prod"""
    
    def __init__(self):
        """Detecta entorno automáticamente"""
        
    def get_secret(self, name: str) -> Optional[str]:
        """Obtiene un secreto por nombre"""
        
    def get_snowflake_config(self, pais: str) -> Dict[str, str]:
        """Config completa Snowflake para un país"""
        
    def get_sqlserver_config(self, pais: str) -> Dict[str, str]:
        """Config completa SQL Server para un país"""
        
    def test_connection(self, service: str, pais: str) -> bool:
        """Prueba conexión a un servicio"""
```

### **Funciones Helper**

```python
def get_snowflake_connection(pais: str):
    """Obtiene conexión Snowflake directamente"""
```

---

## 🔍 DEBUGGING

### **Ver entorno actual:**

```python
from utils.secret_manager import SecretManager

secrets = SecretManager()
print(f"Entorno: {secrets.env}")  # dev o prod
```

### **Ver configuración (sin passwords):**

```python
from utils.secret_manager import SecretManager

secrets = SecretManager()
config = secrets.get_snowflake_config('CHI')

for key, value in config.items():
    if 'password' in key.lower():
        print(f"{key}: ***")
    else:
        print(f"{key}: {value}")
```

### **Test desde terminal:**

```powershell
# Test básico
python -c "from utils.secret_manager import SecretManager; s = SecretManager(); print(f'Entorno: {s.env}')"

# Test conexión Snowflake
python -c "from utils.secret_manager import SecretManager; s = SecretManager(); s.test_connection('snowflake', 'CHI')"

# Test script completo
python utils/secret_manager.py
```

---

## ⚠️ SOLUCIÓN DE PROBLEMAS

### **Error: "No module named 'utils.secret_manager'"**

**Causa:** Carpeta `utils/` no existe o no tiene `__init__.py`

**Solución:**
```powershell
# Verificar que existe
ls utils/__init__.py

# Si no existe, crear
New-Item -Path "utils/__init__.py" -ItemType File
```

### **Error: "Secreto 'XXX' no encontrado en .env"**

**Causa:** Variable falta en archivo `.env`

**Solución:**
1. Abrir `.env`
2. Agregar variable: `XXX=valor`
3. Reiniciar script

### **Error al conectar Azure Key Vault**

**Causa:** No instaladas librerías o no tienes permisos

**Solución:**
```powershell
# Instalar librerías
pip install azure-identity azure-keyvault-secrets

# Verificar login Azure
az login

# Verificar permisos
az keyvault secret show --vault-name tu-keyvault --name SNOWFLAKE-ACCOUNT
```

### **Fallback a .env en producción**

Si Azure Key Vault falla, Secret Manager hace fallback automático a `.env`:

```
❌ Error conectando a Azure Key Vault: ...
✅ Fallback a .env
✓ Conexión Snowflake exitosa via Secret Manager (entorno: dev)
```

Esto asegura **zero downtime** aunque falle Azure.

---

## 🔒 SEGURIDAD

### **Buenas prácticas:**

1. ✅ **Nunca** commitar `.env` a Git
2. ✅ `.env` debe estar en `.gitignore`
3. ✅ No imprimir passwords en logs
4. ✅ Usar variables de entorno en CI/CD
5. ✅ Rotar passwords regularmente

### **Variables sensibles:**
- `SNOWFLAKE_PASSWORD`
- `SQL_PASSWORD_*`
- `AZURE_VAULT_URL`
- Tokens, API keys

### **Auditoría:**
Secret Manager registra en logs cuando obtiene secretos:
```
INFO: Secret Manager inicializado - Entorno: dev
INFO: Usando .env para secretos (modo DEV)
```

---

## 💰 COSTOS

| Entorno | Servicio | Costo Mensual |
|---------|----------|---------------|
| DEV | .env | $0 |
| PROD | Azure Key Vault | ~$0.03/secreto |
| PROD | Total (10 secretos) | ~$0.30/mes |

**Operaciones incluidas gratis en Azure:**
- Primeras 10,000 operaciones/mes
- GET secret: gratuito
- SET secret: $0.03/10,000 ops

---

## 📊 MÉTRICAS DE USO

**Scripts actualizados (Fase 1-2):**
- ✅ `Procedimientos/consulta_snowflake.py`
- ✅ `otros_datos/app_reportes_sql.py`
- ✅ `Procedimientos/rpt_ventas_unico_query.py`

**Próximos a actualizar:**
- ⏳ `pasajesnowflake/paso.py`
- ⏳ Scripts en `scripts_varios/`
- ⏳ Dashboards Streamlit

---

## 🔗 REFERENCIAS

- **Archivo:** [utils/secret_manager.py](../utils/secret_manager.py)
- **Documentación Azure Key Vault:** https://learn.microsoft.com/azure/key-vault/
- **python-dotenv:** https://pypi.org/project/python-dotenv/

---

**Anterior:** [01_INDICE.md](01_INDICE.md) ← | → **Siguiente:** [03_METADATA_TRACKER.md](03_METADATA_TRACKER.md)
