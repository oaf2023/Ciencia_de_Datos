# DIFERENCIAS: Versión Tradicional vs Snowflake Streamlit

## Comparación Detallada

### 1. Arquitectura de Conexión

| Aspecto | Versión Tradicional | Versión Snowflake |
|---------|-------------------|-------------------|
| **Conexión Snowflake** | `snowflake.connector.connect()` con credenciales explícitas | `st.connection("snowflake")` automático |
| **Credenciales** | `.env` file con usuario/password | Gestión interna de Snowflake |
| **SQL Server** | Conexión directa con SQLAlchemy + pyodbc | ❌ NO soportado - datos deben estar en Snowflake |
| **Seguridad** | Responsabilidad del usuario | Gestionada por Snowflake |

### 2. Gestión de Datos

| Aspecto | Versión Tradicional | Versión Snowflake |
|---------|-------------------|-------------------|
| **Fuente SQL Server** | Conexión en vivo a SQL Server | Tabla espejo en Snowflake (migrada previamente) |
| **Fuente ERP** | Snowflake | Snowflake (sin cambios) |
| **Fuente Sellin** | Snowflake | Snowflake (sin cambios) |
| **Catálogo** | Snowflake | Snowflake (sin cambios) |

### 3. Logging

| Aspecto | Versión Tradicional | Versión Snowflake |
|---------|-------------------|-------------------|
| **Almacenamiento** | Archivos en `logs/` | `st.session_state` (memoria) |
| **Persistencia** | Archivos permanentes en disco | Temporal - se pierde al recargar app |
| **Descarga** | Archivo ya existe en disco | `st.download_button()` genera al momento |
| **Formato** | TXT con timestamps | TXT con timestamps (similar) |
| **Configuración** | `configurar_logging(log_file=path)` | `log_to_session(msg, level)` |

### 4. Outputs y Descargas

| Aspecto | Versión Tradicional | Versión Snowflake |
|---------|-------------------|-------------------|
| **CSV** | Guardar en `resultados/` + botón descarga | Solo botón descarga (no guarda en disco) |
| **Excel** | Guardar en `resultados/` + botón descarga | Solo botón descarga (no guarda en disco) |
| **Logs** | Guardar en `logs/` + botón descarga | Solo botón descarga (no guarda en disco) |
| **Resumen consolidado** | CSV guardado + descarga | Solo descarga |

### 5. Librerías y Dependencias

| Librería | Versión Tradicional | Versión Snowflake | Notas |
|----------|-------------------|-------------------|-------|
| `streamlit` | ✅ Requerido | ✅ Pre-instalado | Sin cambios |
| `pandas` | ✅ Requerido | ✅ Pre-instalado | Sin cambios |
| `snowflake-connector-python` | ✅ Requerido | ❌ NO usar | Usar `st.connection()` |
| `sqlalchemy` | ✅ Requerido | ❌ NO requerido | Solo para SQL Server |
| `pyodbc` | ✅ Requerido | ❌ NO requerido | Solo para SQL Server |
| `python-dotenv` | ✅ Requerido | ❌ NO requerido | No hay `.env` |
| `openpyxl` | ✅ Requerido | ✅ Requerido | Para Excel export |
| `xlsxwriter` | ✅ Opcional | ✅ Opcional | Para Excel styling |

### 6. Configuración

| Archivo | Versión Tradicional | Versión Snowflake |
|---------|-------------------|-------------------|
| `config.py` | ✅ Existe - credenciales SQL Server | ❌ NO existe - no se necesita |
| `.env` | ✅ Requerido - credenciales Snowflake | ❌ NO existe - credenciales gestionadas por Snowflake |
| `TABLAS_CONFIG` | ❌ NO existe | ✅ En `streamlit_app.py` - mapeo de tablas |
| `requirements.txt` | Completo (11 libs) | Reducido (3 libs) |

### 7. Funciones Principales

| Función | Versión Tradicional | Versión Snowflake | Cambios |
|---------|-------------------|-------------------|---------|
| `get_snowflake_connection()` | Con credenciales explícitas | `st.connection("snowflake")` | ✅ Simplificado |
| `extraer_datos_sql_server()` | Conexión SQLAlchemy + query | Query a tabla espejo en Snowflake | ✅ Adaptado |
| `extraer_datos_snowflake_erp()` | `snowflake.connector` | `st.connection()` | ✅ Adaptado |
| `extraer_datos_snowflake_sellin()` | `snowflake.connector` | `st.connection()` | ✅ Adaptado |
| `comparar_fuentes()` | Lógica similar | Lógica similar | ✅ Sin cambios mayores |
| `verificar_pais()` | Lógica similar | Lógica similar | ✅ Sin cambios mayores |
| `configurar_logging()` | Archivo + consola | Session state | ✅ Reescrito |
| `log_msg()` | Logger Python | `log_to_session()` | ✅ Reescrito |

### 8. Interfaz de Usuario

| Componente | Versión Tradicional | Versión Snowflake | Cambios |
|------------|-------------------|-------------------|---------|
| **Layout** | Idéntico | Idéntico | ✅ Sin cambios |
| **Radio buttons** | ✅ | ✅ | Sin cambios |
| **Date inputs** | ✅ | ✅ | Sin cambios |
| **Multiselect** | ✅ | ✅ | Sin cambios |
| **Tabs** | ✅ | ✅ | Sin cambios |
| **Metrics** | ✅ | ✅ | Sin cambios |
| **DataFrames** | ✅ | ✅ | Sin cambios |
| **Download buttons** | ✅ | ✅ | Sin cambios |
| **Expanders** | ✅ | ✅ | Sin cambios |
| **Checkbox "Guardar log"** | ✅ Guarda archivo | ❌ Removido | No aplica en Snowflake |
| **Checkbox "Mostrar logs"** | ✅ | ✅ | Muestra expander |

### 9. Flujo de Datos

#### Versión Tradicional:
```
Usuario → Streamlit → SQLAlchemy → SQL Server (externo)
                   ↓
                   → snowflake.connector → Snowflake
                   ↓
                   → pandas → Comparación
                   ↓
                   → Archivos (logs/, resultados/)
                   ↓
                   → UI + Download buttons
```

#### Versión Snowflake:
```
Usuario → Streamlit in Snowflake → st.connection() → Snowflake (todas las fuentes)
                                 ↓
                                 → pandas → Comparación
                                 ↓
                                 → Session State (logs)
                                 ↓
                                 → UI + Download buttons (sin guardar archivos)
```

### 10. Instalación y Deploy

| Paso | Versión Tradicional | Versión Snowflake |
|------|-------------------|-------------------|
| **1. Preparar entorno** | Instalar Python 3.11+ | ❌ NO necesario |
| **2. Crear venv** | `python -m venv .venv` | ❌ NO necesario |
| **3. Instalar dependencias** | `pip install -r requirements.txt` | ❌ Auto-gestionado por Snowflake |
| **4. Configurar credenciales** | Crear `.env` con credenciales | ❌ NO necesario |
| **5. Ejecutar** | `streamlit run app.py` | Crear app en Snowflake + subir archivos |
| **6. Acceso** | `localhost:8501` | URL de Snowflake app |
| **7. Actualizar** | `git pull` + restart | Subir archivos al stage + reload |

### 11. Limitaciones

| Limitación | Versión Tradicional | Versión Snowflake |
|------------|-------------------|-------------------|
| **Conexiones externas** | ✅ Permitidas (SQL Server, APIs, etc.) | ❌ NO permitidas |
| **Filesystem** | ✅ Acceso completo | ❌ NO hay acceso |
| **Librerías** | ✅ Cualquier librería pip | ❌ Solo pre-aprobadas |
| **Persistencia** | ✅ Archivos permanentes | ❌ Solo session_state (temporal) |
| **Multi-usuario** | ✅ Cada sesión independiente | ✅ Cada sesión independiente |
| **Escalabilidad** | 🟡 Limitada por servidor | ✅ Gestionada por Snowflake |

### 12. Ventajas y Desventajas

#### Versión Tradicional

**Ventajas:**
- ✅ Conexión directa a SQL Server (datos en vivo)
- ✅ Persistencia de logs y resultados
- ✅ Cualquier librería Python
- ✅ Control total del entorno
- ✅ Fácil debugging local

**Desventajas:**
- ❌ Requiere infraestructura (servidor/VM)
- ❌ Gestión manual de credenciales
- ❌ Escalabilidad limitada
- ❌ Mantenimiento de dependencias
- ❌ VPN requerida para SQL Server

#### Versión Snowflake

**Ventajas:**
- ✅ Sin infraestructura externa
- ✅ Credenciales gestionadas por Snowflake
- ✅ Escalabilidad automática
- ✅ Sin mantenimiento de entorno
- ✅ Acceso web desde cualquier lugar

**Desventajas:**
- ❌ NO puede conectarse a SQL Server externo
- ❌ Requiere migración previa de datos
- ❌ Sin persistencia de archivos
- ❌ Librerías limitadas
- ❌ Debugging más complejo

### 13. Cuándo Usar Cada Versión

#### Usar Versión Tradicional si:
- ✅ Necesitas conexión en vivo a SQL Server
- ✅ Requieres guardar logs y archivos permanentes
- ✅ Necesitas librerías específicas no soportadas
- ✅ Tienes infraestructura para hostear Streamlit
- ✅ Control total del entorno es prioritario

#### Usar Versión Snowflake si:
- ✅ Todos los datos ya están en Snowflake
- ✅ No necesitas persistencia de archivos
- ✅ Prefieres gestión automática de infraestructura
- ✅ Escalabilidad es importante
- ✅ Acceso web simple es prioritario

### 14. Migración de Datos Requerida

Para usar la versión Snowflake, necesitas:

1. **Migrar datos de SQL Server a Snowflake**:
   ```sql
   -- Crear tablas en Snowflake con estructura de SQL Server
   CREATE TABLE DEV_LND._ERP_CHI.FACTURACION_CHILE AS
   SELECT * FROM <origen_sql_server>;
   ```

2. **Configurar ETL periódico**:
   - Pipeline para sincronizar SQL Server → Snowflake
   - Frecuencia: Diaria, horaria, o tiempo real según necesidad

3. **Verificar esquemas**:
   - Asegurar que columnas coincidan
   - Ajustar queries en `streamlit_app.py` si es necesario

### 15. Resumen de Cambios en Código

#### Archivos Eliminados:
- ❌ `config.py` - No se necesita configuración de SQL Server
- ❌ `.env` - Credenciales gestionadas por Snowflake

#### Archivos Modificados:
- ✅ `streamlit_app.py` (antes `app.py`)
  - Reescrito completamente
  - Sin imports de `sqlalchemy`, `pyodbc`, `dotenv`
  - Logging a session_state
  - `TABLAS_CONFIG` embebido

#### Archivos Nuevos:
- ✅ `README.md` - Documentación adaptada
- ✅ `INSTALACION.md` - Guía de instalación en Snowflake
- ✅ `ejemplo_config.sql` - Scripts de verificación

#### Archivos Reducidos:
- ✅ `requirements.txt` - De 11 a 3 librerías

### 16. Código Ejemplo: Antes y Después

#### Conexión a Snowflake:

**Antes (Tradicional):**
```python
import snowflake.connector
from dotenv import load_dotenv
import os

load_dotenv()

conn = snowflake.connector.connect(
    account=os.getenv('SNOWFLAKE_ACCOUNT'),
    user=os.getenv('SNOWFLAKE_USER'),
    password=os.getenv('SNOWFLAKE_PASSWORD'),
    warehouse=os.getenv('SNOWFLAKE_WAREHOUSE'),
    database=os.getenv('SNOWFLAKE_DATABASE_CHI'),
    role=os.getenv('SNOWFLAKE_ROLE')
)
```

**Después (Snowflake):**
```python
import streamlit as st

conn = st.connection("snowflake")
```

#### Logging:

**Antes (Tradicional):**
```python
import logging

logger = logging.getLogger('app')
file_handler = logging.FileHandler('logs/app.log')
logger.addHandler(file_handler)
logger.info("Mensaje de log")
```

**Después (Snowflake):**
```python
def log_to_session(msg, level='INFO'):
    if 'log_messages' not in st.session_state:
        st.session_state.log_messages = []
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    st.session_state.log_messages.append(f"{timestamp} - {level} - {msg}")

log_to_session("Mensaje de log", "INFO")
```

#### Descarga de Archivos:

**Antes (Tradicional):**
```python
# Guardar archivo
df.to_csv('resultados/resultado.csv', index=False)

# Botón de descarga
with open('resultados/resultado.csv', 'rb') as f:
    st.download_button(
        label="Descargar CSV",
        data=f,
        file_name="resultado.csv"
    )
```

**Después (Snowflake):**
```python
# Solo botón de descarga (sin guardar archivo)
csv = df.to_csv(index=False).encode('utf-8')
st.download_button(
    label="Descargar CSV",
    data=csv,
    file_name="resultado.csv",
    mime="text/csv"
)
```

---

## Checklist de Migración

Si quieres migrar de Tradicional a Snowflake:

- [ ] Migrar datos de SQL Server a Snowflake
- [ ] Configurar ETL periódico
- [ ] Adaptar nombres de tablas en `TABLAS_CONFIG`
- [ ] Verificar nombres de columnas en queries
- [ ] Probar queries de extracción
- [ ] Eliminar dependencias no soportadas
- [ ] Cambiar logging a session_state
- [ ] Remover guardado de archivos
- [ ] Crear stage en Snowflake
- [ ] Subir archivos al stage
- [ ] Crear aplicación Streamlit
- [ ] Otorgar permisos
- [ ] Probar aplicación
- [ ] Documentar configuración específica

---

**Versión**: 3.0.0-snowflake  
**Basado en**: Comparativa v2.0.0 (tradicional)
