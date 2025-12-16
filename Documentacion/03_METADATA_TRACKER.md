# 📊 METADATA TRACKER
## Sistema de Trazabilidad y Governance

**Archivo:** `utils/metadata_tracker.py`  
**Script SQL:** `pasajesnowflake/create_metadata_tables.sql`  
**Versión:** 1.0  
**Fecha:** 12 de diciembre de 2025

---

## 🎯 PROPÓSITO

Registrar metadata completa de todas las ejecuciones ETL para:
- ✅ **Trazabilidad:** Saber qué se ejecutó, cuándo y por quién
- ✅ **Auditoría:** Histórico completo de ejecuciones
- ✅ **Calidad:** Validaciones automáticas registradas
- ✅ **Lineage:** Flujo de datos desde origen a destino
- ✅ **Debugging:** Logs estructurados para troubleshooting

---

## 🗄️ ARQUITECTURA

### **3 Tablas en Snowflake:**

```
DEV_LND.METADATA
├── INGESTION_RUNS          - Registro de ejecuciones
├── DATA_QUALITY_RESULTS    - Resultados de validaciones
└── DATA_LINEAGE            - Trazabilidad de datos
```

### **3 Views de consulta:**

```
DEV_LND.METADATA
├── V_LAST_RUNS             - Últimas 100 ejecuciones
├── V_FAILED_RUNS_RECENT    - Fallos últimos 7 días
└── V_TABLE_SUMMARY_30D     - Resumen por tabla (30d)
```

---

## 📦 INSTALACIÓN

### **1. Crear tablas en Snowflake:**

```sql
-- Ejecutar en Snowflake Web UI
-- Archivo: pasajesnowflake/create_metadata_tables.sql

USE DATABASE DEV_LND;

-- Ejecutar script completo (400 líneas)
-- Crea schema METADATA, tablas, índices y views
```

### **2. Validar creación:**

```sql
-- Ver tablas creadas
USE SCHEMA DEV_LND.METADATA;
SHOW TABLES;

-- Deberías ver:
-- INGESTION_RUNS
-- DATA_QUALITY_RESULTS
-- DATA_LINEAGE

-- Test insert
SELECT * FROM V_LAST_RUNS LIMIT 5;
```

### **3. Python - Sin instalación adicional:**

```python
# Ya está incluido en utils/
from utils.metadata_tracker import MetadataTracker
```

---

## 💻 USO BÁSICO

### **1. Tracking simple de ejecución:**

```python
from utils.secret_manager import get_snowflake_connection
from utils.metadata_tracker import MetadataTracker

# Conectar a Snowflake
conn = get_snowflake_connection('CHI')

# Crear tracker
tracker = MetadataTracker(conn, pais='CHI')

# Iniciar ejecución
exec_id = tracker.start_execution(
    tabla='FACTURACION_CHILE',
    archivos=['archivo1.csv', 'archivo2.csv'],
    metadata={'version': '1.0', 'tipo': 'incremental'}
)

try:
    # Tu código ETL aquí
    filas_cargadas = procesar_datos()  # Tu función
    
    # Registrar éxito
    tracker.end_execution(
        exec_id,
        estado='SUCCESS',
        filas_leidas=1000,
        filas_cargadas=995,
        filas_rechazadas=5
    )
    print(f"✅ ETL exitoso - {filas_cargadas:,} filas")
    
except Exception as e:
    # Registrar error
    tracker.end_execution(
        exec_id,
        estado='FAILED',
        error_message=str(e)
    )
    print(f"❌ ETL falló: {e}")
    raise

finally:
    conn.close()
```

### **2. Tracking con validaciones de calidad:**

```python
from utils.metadata_tracker import MetadataTracker

tracker = MetadataTracker(conn, 'CHI')
exec_id = tracker.start_execution(tabla='FACTURACION_CHILE')

# ... proceso ETL ...

# Registrar validación de calidad
tracker.register_data_quality(
    execution_id=exec_id,
    tabla='FACTURACION_CHILE',
    columna='CODIGO_PRODUCTO',
    regla_id='NULL_CHECK_CODIGO',
    regla_tipo='NULL_CHECK',
    filas_evaluadas=1000,
    filas_con_error=5,
    severidad='ERROR',
    valores_invalidos=['', None, 'N/A', 'NULL', '0']
)

tracker.end_execution(exec_id, 'SUCCESS', filas_cargadas=995)
```

### **3. Tracking con lineage (trazabilidad):**

```python
tracker = MetadataTracker(conn, 'CHI')
exec_id = tracker.start_execution(tabla='FACTURACION_CHILE')

# ... proceso ETL ...

# Registrar lineage
tracker.register_lineage(
    execution_id=exec_id,
    tipo_origen='CSV',
    origen_path='C:/datos/ventas_chile_202510.csv',
    destino_tabla='FACTURACION_CHILE',
    transformaciones=[
        'normalize_column_names',
        'apply_compatibility_rules',
        'convert_date_formats',
        'filter_null_values'
    ],
    filas_origen=1000,
    filas_destino=995
)

tracker.end_execution(exec_id, 'SUCCESS', filas_cargadas=995)
```

---

## 📋 API COMPLETA

### **Clase MetadataTracker**

```python
class MetadataTracker:
    """Rastrea y registra metadata de ejecuciones"""
    
    def __init__(self, snowflake_conn, pais: str):
        """
        Args:
            snowflake_conn: Conexión activa a Snowflake
            pais: Código de país (CHI, COL, ECU, PER)
        """
    
    def start_execution(
        self, 
        tabla: str,
        archivos: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Inicia ejecución y retorna execution_id (UUID)
        
        Registra automáticamente:
        - execution_id (UUID)
        - usuario (del entorno)
        - git_sha (commit actual)
        - rules_hash (MD5 de reglas)
        - timestamp de inicio
        - estado = RUNNING
        """
    
    def end_execution(
        self,
        execution_id: str,
        estado: str,
        filas_leidas: int = 0,
        filas_cargadas: int = 0,
        filas_rechazadas: int = 0,
        bytes_procesados: Optional[int] = None,
        error_message: Optional[str] = None
    ):
        """
        Finaliza ejecución
        
        Args:
            estado: SUCCESS, FAILED, PARTIAL
            error_message: Si estado=FAILED, mensaje del error
        
        Registra automáticamente:
        - timestamp fin
        - duración en segundos
        - stack trace si hay error
        """
    
    def register_data_quality(
        self,
        execution_id: str,
        tabla: str,
        regla_id: str,
        regla_tipo: str,
        filas_evaluadas: int,
        filas_con_error: int,
        columna: Optional[str] = None,
        severidad: str = 'WARNING',
        valores_invalidos: Optional[List] = None
    ):
        """
        Registra resultado de validación de calidad
        
        Args:
            regla_tipo: NULL_CHECK, RANGE, UNIQUE, FORMAT, CUSTOM
            severidad: ERROR, WARNING, INFO
            valores_invalidos: Máximo 10 ejemplos
        """
    
    def register_lineage(
        self,
        execution_id: str,
        tipo_origen: str,
        origen_path: str,
        destino_tabla: str,
        transformaciones: Optional[List[str]] = None,
        filas_origen: Optional[int] = None,
        filas_destino: Optional[int] = None
    ):
        """
        Registra trazabilidad de datos
        
        Args:
            tipo_origen: CSV, SQL_SERVER, API, MANUAL, OTRO
            transformaciones: Lista de transformaciones aplicadas
        """
```

---

## 🗂️ ESTRUCTURA DE TABLAS

### **INGESTION_RUNS**

```sql
CREATE TABLE DEV_LND.METADATA.INGESTION_RUNS (
    EXECUTION_ID VARCHAR(36) PRIMARY KEY,        -- UUID único
    PAIS VARCHAR(3) NOT NULL,                    -- CHI, COL, ECU, PER
    TABLA_DESTINO VARCHAR(255) NOT NULL,         -- Tabla destino
    FECHA_INICIO TIMESTAMP_NTZ NOT NULL,         -- Timestamp inicio
    FECHA_FIN TIMESTAMP_NTZ,                     -- Timestamp fin
    DURACION_SEGUNDOS FLOAT,                     -- Duración calculada
    USUARIO VARCHAR(100),                        -- Usuario ejecutor
    GIT_SHA VARCHAR(40),                         -- Hash commit Git
    RULES_HASH VARCHAR(64),                      -- MD5 reglas usadas
    ARCHIVOS_ORIGEN ARRAY,                       -- Lista archivos CSV
    TOTAL_ARCHIVOS INTEGER,                      -- Cantidad archivos
    FILAS_LEIDAS INTEGER DEFAULT 0,              -- Filas origen
    FILAS_CARGADAS INTEGER DEFAULT 0,            -- Filas insertadas
    FILAS_RECHAZADAS INTEGER DEFAULT 0,          -- Filas con error
    BYTES_PROCESADOS BIGINT,                     -- Tamaño procesado
    ESTADO VARCHAR(20) NOT NULL,                 -- SUCCESS, FAILED, PARTIAL
    ERROR_MESSAGE VARCHAR(4000),                 -- Mensaje error
    ERROR_STACK TEXT,                            -- Stack trace completo
    METADATA VARIANT,                            -- JSON metadata extra
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
```

### **DATA_QUALITY_RESULTS**

```sql
CREATE TABLE DEV_LND.METADATA.DATA_QUALITY_RESULTS (
    DQ_ID VARCHAR(36) PRIMARY KEY,
    EXECUTION_ID VARCHAR(36) NOT NULL,           -- FK a INGESTION_RUNS
    TABLA VARCHAR(255) NOT NULL,
    COLUMNA VARCHAR(255),                        -- NULL = validación tabla
    REGLA_ID VARCHAR(100) NOT NULL,              -- ID regla
    REGLA_TIPO VARCHAR(50) NOT NULL,             -- NULL_CHECK, RANGE, etc
    REGLA_DESCRIPCION VARCHAR(500),
    FILAS_EVALUADAS INTEGER NOT NULL,
    FILAS_CON_ERROR INTEGER DEFAULT 0,
    FILAS_OK INTEGER GENERATED ALWAYS AS (FILAS_EVALUADAS - FILAS_CON_ERROR),
    PORCENTAJE_ERROR FLOAT GENERATED ALWAYS AS (
        CASE WHEN FILAS_EVALUADAS > 0 
        THEN (FILAS_CON_ERROR::FLOAT / FILAS_EVALUADAS * 100)
        ELSE 0 END
    ),
    VALORES_INVALIDOS ARRAY,                     -- Ejemplos (max 10)
    SEVERIDAD VARCHAR(20) NOT NULL,              -- ERROR, WARNING, INFO
    ESTADO VARCHAR(20) NOT NULL,                 -- PASS, FAIL
    FECHA_VALIDACION TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
```

### **DATA_LINEAGE**

```sql
CREATE TABLE DEV_LND.METADATA.DATA_LINEAGE (
    LINEAGE_ID VARCHAR(36) PRIMARY KEY,
    EXECUTION_ID VARCHAR(36) NOT NULL,
    TIPO_ORIGEN VARCHAR(50) NOT NULL,            -- CSV, SQL_SERVER, API
    ORIGEN_PATH VARCHAR(500),                    -- Path completo
    ORIGEN_SISTEMA VARCHAR(100),                 -- ERP_CHILE, CRM_COL
    ORIGEN_TABLA VARCHAR(255),
    TRANSFORMACIONES ARRAY,                      -- Lista transformaciones
    REGLAS_APLICADAS ARRAY,                      -- IDs reglas
    DESTINO_DATABASE VARCHAR(100) NOT NULL,
    DESTINO_SCHEMA VARCHAR(100) NOT NULL,
    DESTINO_TABLA VARCHAR(255) NOT NULL,
    VERSION_ORIGEN VARCHAR(50),
    VERSION_DESTINO VARCHAR(50),
    FILAS_ORIGEN INTEGER,
    FILAS_DESTINO INTEGER,
    COLUMNAS_ORIGEN INTEGER,
    COLUMNAS_DESTINO INTEGER,
    FECHA_LINEAGE TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
```

---

## 📊 CONSULTAS ÚTILES

### **Ver últimas 10 ejecuciones:**

```sql
SELECT * FROM DEV_LND.METADATA.V_LAST_RUNS LIMIT 10;
```

### **Ver ejecuciones fallidas:**

```sql
SELECT * FROM DEV_LND.METADATA.V_FAILED_RUNS_RECENT;
```

### **Resumen por tabla:**

```sql
SELECT * FROM DEV_LND.METADATA.V_TABLE_SUMMARY_30D
ORDER BY TOTAL_FILAS_CARGADAS DESC;
```

### **Buscar ejecución específica:**

```sql
SELECT 
    EXECUTION_ID,
    TABLA_DESTINO,
    FECHA_INICIO,
    DURACION_SEGUNDOS,
    ESTADO,
    FILAS_CARGADAS
FROM DEV_LND.METADATA.INGESTION_RUNS
WHERE TABLA_DESTINO = 'FACTURACION_CHILE'
  AND FECHA_INICIO >= DATEADD(day, -7, CURRENT_TIMESTAMP())
ORDER BY FECHA_INICIO DESC;
```

### **Ver calidad de datos de una ejecución:**

```sql
SELECT 
    REGLA_ID,
    COLUMNA,
    FILAS_EVALUADAS,
    FILAS_CON_ERROR,
    PORCENTAJE_ERROR,
    ESTADO,
    VALORES_INVALIDOS
FROM DEV_LND.METADATA.DATA_QUALITY_RESULTS
WHERE EXECUTION_ID = 'tu-execution-id-aqui';
```

### **Ver lineage completo:**

```sql
SELECT 
    l.TIPO_ORIGEN,
    l.ORIGEN_PATH,
    l.DESTINO_TABLA,
    l.TRANSFORMACIONES,
    l.FILAS_ORIGEN,
    l.FILAS_DESTINO,
    r.ESTADO,
    r.DURACION_SEGUNDOS
FROM DEV_LND.METADATA.DATA_LINEAGE l
JOIN DEV_LND.METADATA.INGESTION_RUNS r 
    ON l.EXECUTION_ID = r.EXECUTION_ID
WHERE l.DESTINO_TABLA = 'FACTURACION_CHILE'
ORDER BY l.FECHA_LINEAGE DESC
LIMIT 20;
```

---

## 🔍 METADATA AUTOMÁTICA

El tracker captura automáticamente:

### **1. Usuario:**
```python
usuario = os.getenv('USER') or os.getenv('USERNAME') or 'UNKNOWN'
```

### **2. Git SHA:**
```python
# Hash del último commit
git_sha = subprocess.check_output(['git', 'rev-parse', 'HEAD']).decode().strip()
```

### **3. Rules Hash:**
```python
# MD5 de todos los archivos de reglas
import hashlib
files = glob.glob('agentes/*.csv')
combined_hash = hashlib.md5(combined_content).hexdigest()
```

### **4. Duración:**
```python
# Calculada automáticamente
duracion = (datetime.now() - inicio).total_seconds()
```

---

## 💡 EJEMPLOS COMPLETOS

### **Ejemplo 1: Pipeline ETL completo**

Ver archivo: [07_EJEMPLOS_USO.md](07_EJEMPLOS_USO.md#ejemplo-1-pipeline-etl-completo)

### **Ejemplo 2: Múltiples validaciones DQ**

Ver archivo: [07_EJEMPLOS_USO.md](07_EJEMPLOS_USO.md#ejemplo-2-validaciones-calidad)

### **Ejemplo 3: Tracking con retry logic**

Ver archivo: [07_EJEMPLOS_USO.md](07_EJEMPLOS_USO.md#ejemplo-3-retry-logic)

---

## ⚠️ SOLUCIÓN DE PROBLEMAS

### **Error: "Table INGESTION_RUNS does not exist"**

**Causa:** No ejecutaste `create_metadata_tables.sql`

**Solución:**
```sql
-- En Snowflake Web UI
USE DATABASE DEV_LND;
-- Ejecutar pasajesnowflake/create_metadata_tables.sql completo
```

### **Error: "Cannot insert NULL into EXECUTION_ID"**

**Causa:** Bug en código

**Solución:**
```python
# Verificar que start_execution() retorna UUID
exec_id = tracker.start_execution(tabla='MI_TABLA')
print(f"Execution ID: {exec_id}")  # Debe ser UUID
```

### **Warnings "Secreto no encontrado"**

**Causa:** Variables faltantes en `.env`

**Solución:** No afecta metadata tracking, solo significa que git_sha o rules_hash no se capturaron.

---

## 💰 COSTOS

**Almacenamiento en Snowflake:**
- Tablas metadata muy pequeñas (~KB por ejecución)
- Compresión automática de Snowflake
- **Costo incremental:** ~$0 (despreciable)

**Cómputo:**
- INSERTs muy rápidos (<100ms)
- Sin impact en pipeline ETL
- **Overhead:** <1% del tiempo total

---

## 🔗 REFERENCIAS

- **Archivo Python:** [utils/metadata_tracker.py](../utils/metadata_tracker.py)
- **Script SQL:** [pasajesnowflake/create_metadata_tables.sql](../pasajesnowflake/create_metadata_tables.sql)
- **AGENTS.MD Sección 2:** Gobierno de Datos

---

**Anterior:** [02_SECRET_MANAGER.md](02_SECRET_MANAGER.md) ← | → **Siguiente:** [04_LOGGING_CENTRALIZADO.md](04_LOGGING_CENTRALIZADO.md)
