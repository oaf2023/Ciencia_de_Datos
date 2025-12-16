# 📝 LOGGING CENTRALIZADO
## Sistema de Logs Estructurados

**Archivo:** `utils/centralized_logger.py`  
**Versión:** 1.0  
**Fecha:** 12 de diciembre de 2025

---

## 🎯 PROPÓSITO

Sistema de logging centralizado para:
- ✅ **Consistencia:** Mismo formato en todas las apps
- ✅ **Trazabilidad:** Logs con metadata completa
- ✅ **Debugging:** Logs estructurados fáciles de buscar
- ✅ **Observabilidad:** Integración con sistemas de monitoreo
- ✅ **Performance:** Medir duración de operaciones

---

## 📦 CARACTERÍSTICAS

### **3 Handlers simultáneos:**

1. **Consola con colores** - Para desarrollo
   - Formato legible para humanos
   - Colores según nivel (INFO=verde, ERROR=rojo)
   - Campos extra compactos

2. **Archivo JSON rotativo** - Para producción
   - Formato JSON estructurado
   - Rotación automática (10 MB por archivo)
   - 5 backups históricos
   - Ubicación: `C:/Ciencia de Datos/logs/`

3. **Azure Log Analytics** - Para enterprise (opcional)
   - Integración con Azure Monitor
   - Queries con Kusto (KQL)
   - Alertas y dashboards

### **Formato JSON estructurado:**

```json
{
  "timestamp": "2025-12-12T15:30:45.123Z",
  "level": "INFO",
  "logger": "consulta_snowflake",
  "message": "Proceso completado",
  "module": "consulta_snowflake",
  "function": "ejecutar_consulta",
  "line": 245,
  "execution_id": "abc123...",
  "pais": "CHI",
  "tabla": "FACTURACION_CHILE",
  "filas": 712372,
  "duracion_segundos": 45.2
}
```

---

## 💻 USO BÁSICO

### **1. Logger simple:**

```python
from utils.centralized_logger import CentralizedLogger

# Crear logger
logger = CentralizedLogger(
    app_name='mi_app',
    pais='CHI'
)

# Logs básicos
logger.info("Proceso iniciado")
logger.warning("Datos faltantes", columna='PRECIO', cantidad=5)
logger.error("Error crítico", error_code='E001')
```

**Output consola:**
```
2025-12-12 15:30:45 [INFO    ] mi_app - Proceso iniciado | pais=CHI
2025-12-12 15:30:46 [WARNING ] mi_app - Datos faltantes | pais=CHI, columna=PRECIO, cantidad=5
2025-12-12 15:30:47 [ERROR   ] mi_app - Error crítico | pais=CHI, error_code=E001
```

### **2. Logger con metadata:**

```python
logger = CentralizedLogger('etl_pipeline', pais='CHI')

# Log con campos extra
logger.info(
    "Cargando datos",
    execution_id='abc-123',
    tabla='FACTURACION_CHILE',
    filas=1000,
    bytes_procesados=5242880
)
```

**Output JSON (archivo):**
```json
{
  "timestamp": "2025-12-12T15:30:45Z",
  "level": "INFO",
  "message": "Cargando datos",
  "execution_id": "abc-123",
  "pais": "CHI",
  "tabla": "FACTURACION_CHILE",
  "filas": 1000,
  "bytes_procesados": 5242880
}
```

### **3. Medir duración de operaciones:**

```python
logger = CentralizedLogger('etl_pipeline', 'CHI')

# Context manager mide automáticamente
with logger.timed_operation("Carga de datos", tabla='FACTURACION'):
    # Tu código aquí
    df = procesar_datos()
    # ...

# Automáticamente registra:
# - Log inicio: "Iniciando: Carga de datos"
# - Log fin: "Completado: Carga de datos | duracion=45.2s"
```

**Output:**
```
[INFO] Iniciando: Carga de datos | tabla=FACTURACION
[INFO] Completado: Carga de datos | tabla=FACTURACION, duracion=45.2s
```

### **4. Log de excepciones:**

```python
logger = CentralizedLogger('mi_app', 'CHI')

try:
    result = operacion_riesgosa()
except Exception as e:
    # Registra excepción con stack trace completo
    logger.exception(
        "Error procesando datos",
        tabla='FACTURACION',
        operation='transform'
    )
    raise
```

**Output JSON:**
```json
{
  "level": "ERROR",
  "message": "Error procesando datos",
  "tabla": "FACTURACION",
  "operation": "transform",
  "exception": "Traceback (most recent call last):\n  File ...\nValueError: ..."
}
```

---

## 📋 API COMPLETA

### **Clase CentralizedLogger**

```python
class CentralizedLogger:
    """Logger centralizado con múltiples handlers"""
    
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
        Args:
            app_name: Nombre de la aplicación
            pais: Código de país (CHI, COL, ECU, PER)
            log_dir: Directorio para archivos
            console_level: DEBUG, INFO, WARNING, ERROR, CRITICAL
            file_level: Nivel para archivo (default: DEBUG)
            enable_azure: Habilitar Azure Log Analytics
        """
    
    def debug(self, message: str, **kwargs):
        """Log nivel DEBUG - Información detallada"""
    
    def info(self, message: str, **kwargs):
        """Log nivel INFO - Información general"""
    
    def warning(self, message: str, **kwargs):
        """Log nivel WARNING - Advertencias"""
    
    def error(self, message: str, **kwargs):
        """Log nivel ERROR - Errores recuperables"""
    
    def critical(self, message: str, **kwargs):
        """Log nivel CRITICAL - Errores críticos"""
    
    def exception(self, message: str, **kwargs):
        """Log con stack trace (usar en except block)"""
    
    def timed_operation(self, operation_name: str, **kwargs):
        """Context manager para medir duración"""
```

### **Función Helper**

```python
from utils.centralized_logger import get_logger

# Forma rápida
logger = get_logger('mi_app', 'CHI')
logger.info("Test")
```

---

## 🎨 NIVELES DE LOG

| Nivel | Cuándo usar | Ejemplo |
|-------|-------------|---------|
| **DEBUG** | Información detallada para debugging | `logger.debug("Variable X =", valor=x)` |
| **INFO** | Flujo normal de ejecución | `logger.info("Proceso iniciado")` |
| **WARNING** | Algo inesperado pero no crítico | `logger.warning("Datos faltantes", columna='X')` |
| **ERROR** | Error recuperable | `logger.error("No se pudo conectar", retry=True)` |
| **CRITICAL** | Error grave que para la app | `logger.critical("Base de datos inaccesible")` |

---

## 🔄 MIGRACIÓN DE CÓDIGO EXISTENTE

### **Antes (logging básico):**

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info("Proceso iniciado")
logger.error(f"Error: {e}")
```

### **Después (logging centralizado):**

```python
from utils.centralized_logger import get_logger

logger = get_logger('mi_app', 'CHI')

logger.info("Proceso iniciado")
logger.error("Error detectado", error=str(e), tabla='FACTURACION')
```

**Ventajas:**
- ✅ Logs estructurados en JSON
- ✅ Metadata automática (pais, timestamp, etc.)
- ✅ Archivos rotativos automáticos
- ✅ Consola con colores

---

## 📂 ESTRUCTURA DE ARCHIVOS

### **Directorio de logs:**

```
C:/Ciencia de Datos/logs/
├── consulta_snowflake_CHI_20251212.json
├── consulta_snowflake_CHI_20251212.json.1   # Backup 1
├── consulta_snowflake_CHI_20251212.json.2   # Backup 2
├── app_reportes_sql_GLOBAL_20251212.json
├── paso_CHI_20251212.json
└── markov_analyzer_GLOBAL_20251212.json
```

### **Rotación automática:**

- Tamaño máximo: **10 MB por archivo**
- Backups: **5 archivos históricos**
- Compresión: Automática por Snowflake si se sube
- Retención: Definida por usuario (sugerido: 30 días)

---

## 🔍 BUSCAR EN LOGS

### **Búsqueda en JSON con PowerShell:**

```powershell
# Buscar errores en log específico
Get-Content "C:/Ciencia de Datos/logs/mi_app_CHI_20251212.json" | 
    Where-Object { $_ -like '*ERROR*' }

# Buscar por execution_id
Get-Content "C:/Ciencia de Datos/logs/*.json" | 
    Where-Object { $_ -like '*abc-123*' }

# Parsear JSON y filtrar
Get-Content "C:/Ciencia de Datos/logs/mi_app_CHI_20251212.json" | 
    ConvertFrom-Json | 
    Where-Object { $_.level -eq 'ERROR' } | 
    Select-Object timestamp, message, tabla
```

### **Búsqueda con Python:**

```python
import json

# Leer logs JSON
with open('C:/Ciencia de Datos/logs/mi_app_CHI_20251212.json') as f:
    for line in f:
        log = json.loads(line)
        if log['level'] == 'ERROR':
            print(f"{log['timestamp']} - {log['message']}")
```

### **Búsqueda en Azure Log Analytics (futuro):**

```kql
// KQL query
CentralizedLogs
| where timestamp > ago(1h)
| where level == "ERROR"
| where pais == "CHI"
| summarize count() by tabla
| order by count_ desc
```

---

## 💡 EJEMPLOS COMPLETOS

### **Ejemplo 1: Script ETL completo**

```python
from utils.centralized_logger import CentralizedLogger
from utils.secret_manager import get_snowflake_connection
from utils.metadata_tracker import MetadataTracker

# Setup
logger = CentralizedLogger('etl_facturacion', pais='CHI')
conn = get_snowflake_connection('CHI')
tracker = MetadataTracker(conn, 'CHI')

# Inicio
logger.info("Iniciando ETL", tabla='FACTURACION_CHILE')
exec_id = tracker.start_execution(tabla='FACTURACION_CHILE')

try:
    # Paso 1: Leer CSV
    with logger.timed_operation("Lectura CSV", archivo='ventas.csv'):
        df = pd.read_csv('ventas.csv')
        logger.info("CSV leído", filas=len(df), columnas=len(df.columns))
    
    # Paso 2: Transformar
    with logger.timed_operation("Transformaciones"):
        df_clean = transformar_datos(df)
        logger.info("Datos transformados", filas_validas=len(df_clean))
    
    # Paso 3: Cargar
    with logger.timed_operation("Carga a Snowflake"):
        cursor = conn.cursor()
        cursor.execute("INSERT INTO FACTURACION ...")
        logger.info("Datos cargados", filas_insertadas=len(df_clean))
    
    # Éxito
    tracker.end_execution(
        exec_id, 'SUCCESS',
        filas_leidas=len(df),
        filas_cargadas=len(df_clean)
    )
    logger.info("ETL completado exitosamente", execution_id=exec_id)

except Exception as e:
    # Error
    tracker.end_execution(exec_id, 'FAILED', error_message=str(e))
    logger.exception("ETL falló", execution_id=exec_id)
    raise

finally:
    conn.close()
    logger.info("Recursos liberados")
```

### **Ejemplo 2: App Streamlit con logging**

```python
import streamlit as st
from utils.centralized_logger import get_logger

logger = get_logger('dashboard_ventas', 'CHI')

st.title("Dashboard de Ventas")

# Log de acceso
logger.info(
    "Usuario accedió al dashboard",
    usuario=st.experimental_user.email if hasattr(st, 'experimental_user') else 'UNKNOWN'
)

# Query con logging
try:
    with logger.timed_operation("Consulta Snowflake"):
        df = ejecutar_consulta()
    
    st.dataframe(df)
    logger.info("Datos mostrados", filas=len(df))

except Exception as e:
    st.error(f"Error: {e}")
    logger.error("Error en consulta", error=str(e))
```

---

## ⚙️ CONFIGURACIÓN AVANZADA

### **Personalizar niveles por handler:**

```python
logger = CentralizedLogger(
    app_name='mi_app',
    pais='CHI',
    console_level='WARNING',  # Solo warnings y errores en consola
    file_level='DEBUG'         # Todo en archivo
)
```

### **Deshabilitar consola (producción):**

```python
import logging

logger = CentralizedLogger('mi_app', 'CHI')
# Remover handler de consola
logger.logger.handlers = [
    h for h in logger.logger.handlers 
    if not isinstance(h, logging.StreamHandler)
]
```

### **Múltiples loggers en una app:**

```python
# Logger principal
main_logger = get_logger('app_principal', 'CHI')

# Logger de consultas SQL
sql_logger = get_logger('app_principal_sql', 'CHI')

# Logger de transformaciones
transform_logger = get_logger('app_principal_transform', 'CHI')

# Cada uno tiene su propio archivo JSON
```

---

## 📊 MEJORES PRÁCTICAS

### **✅ HACER:**

1. **Usar kwargs para metadata:**
   ```python
   logger.info("Proceso OK", tabla='X', filas=1000)
   ```

2. **Logs en puntos clave:**
   - Inicio/fin de función
   - Antes/después de operaciones críticas
   - En bloques try/except

3. **Usar timed_operation:**
   ```python
   with logger.timed_operation("Operación"):
       ...
   ```

4. **Log de decisiones:**
   ```python
   if validar_datos():
       logger.info("Validación OK")
   else:
       logger.warning("Validación falló", razón='...')
   ```

### **❌ NO HACER:**

1. **Logs en loops:**
   ```python
   # MAL
   for row in df.iterrows():
       logger.info(f"Procesando {row}")  # 1 millón de logs!
   
   # BIEN
   logger.info("Procesando filas", total=len(df))
   # ... loop ...
   logger.info("Filas procesadas", exitosas=count)
   ```

2. **Información sensible:**
   ```python
   # MAL
   logger.info(f"Password: {password}")
   
   # BIEN
   logger.info("Credenciales validadas")
   ```

3. **Exceso de DEBUG:**
   ```python
   # MAL - Demasiado verbose
   logger.debug(f"Variable x = {x}")
   logger.debug(f"Variable y = {y}")
   
   # BIEN - Solo lo necesario
   logger.debug("Variables inicializadas", x=x, y=y)
   ```

---

## ⚠️ SOLUCIÓN DE PROBLEMAS

### **Error: "Permission denied" al escribir logs**

**Causa:** Directorio de logs no tiene permisos

**Solución:**
```powershell
# Crear directorio con permisos
New-Item -Path "C:/Ciencia de Datos/logs" -ItemType Directory -Force

# O cambiar ubicación
logger = CentralizedLogger('app', log_dir='./logs')
```

### **Logs no aparecen en consola**

**Causa:** Nivel de console_level muy alto

**Solución:**
```python
logger = CentralizedLogger('app', console_level='DEBUG')
```

### **Archivos JSON muy grandes**

**Causa:** Demasiados logs DEBUG

**Solución:**
```python
# Reducir nivel de archivo
logger = CentralizedLogger('app', file_level='INFO')

# O reducir tamaño máximo
# Editar centralized_logger.py línea ~150:
# maxBytes=5 * 1024 * 1024,  # 5 MB
```

---

## 💰 COSTOS

**Local (actual):**
- Almacenamiento: Despreciable (~50 MB/mes)
- Performance: <1ms por log
- **Costo:** $0

**Azure Log Analytics (futuro):**
- Ingestión: $2.30/GB
- Retención 90 días: Incluida
- Queries: Gratuitas
- **Costo estimado:** ~$5-10/mes (1-5 GB)

---

## 🔗 REFERENCIAS

- **Archivo:** [utils/centralized_logger.py](../utils/centralized_logger.py)
- **Python logging:** https://docs.python.org/3/library/logging.html
- **Azure Monitor:** https://learn.microsoft.com/azure/azure-monitor/

---

**Anterior:** [03_METADATA_TRACKER.md](03_METADATA_TRACKER.md) ← | → **Siguiente:** [05_ESTANDAR_AGENTS.md](05_ESTANDAR_AGENTS.md)
