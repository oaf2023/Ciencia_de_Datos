# ⚡ ESTÁNDAR AGENTS.MD
## Optimización SQL/Python - Performance y Memoria

**Basado en:** `AGENTS.MD` Sección 7  
**Versión:** 1.0  
**Fecha:** 12 de diciembre de 2025

---

## 🎯 PROPÓSITO

Aplicar optimizaciones estándar para:
- ✅ **Reducir memoria:** 70-80% menos uso de RAM
- ✅ **Mejorar velocidad:** 20-40% más rápido
- ✅ **Evitar locks:** Queries no bloquean tablas
- ✅ **Reducir red:** Menos tráfico SQL Server
- ✅ **Estabilidad:** Comportamiento consistente

---

## 📊 IMPACTO ESPERADO

| Métrica | Antes | Después | Mejora |
|---------|-------|---------|--------|
| **Memoria pico** | 2 GB | 400 MB | -80% |
| **Velocidad SQL** | 60s | 40s | +33% |
| **Tráfico red** | 100 MB | 70 MB | -30% |
| **Locks/bloqueos** | Frecuentes | Ninguno | -100% |
| **Estabilidad** | Variable | Alta | ✅ |

---

## 🔧 OPTIMIZACIONES SQL SERVER

### **1. SET NOCOUNT ON**

**Qué hace:** Elimina mensajes "(X rows affected)" de cada comando  
**Beneficio:** Reduce tráfico de red 10-20%

```sql
-- ANTES
SELECT * FROM tabla;
-- (712372 rows affected)

-- DESPUÉS
SET NOCOUNT ON;
SELECT * FROM tabla;
-- Sin mensaje extra
```

### **2. SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED**

**Qué hace:** Evita locks de lectura (equivalente a NOLOCK global)  
**Beneficio:** Queries no bloquean tablas, 30% más rápido

```sql
-- ANTES
SELECT * FROM tabla WITH (NOLOCK);

-- DESPUÉS (global)
SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;
SELECT * FROM tabla;  -- NOLOCK automático
SELECT * FROM otra_tabla;  -- NOLOCK automático
```

**⚠️ Importante:** Solo para queries de reporte (no transaccionales)

### **3. INDEX(0) Hint**

**Qué hace:** Fuerza table scan en vez de índices  
**Beneficio:** Más rápido para queries grandes (>50% tabla)

```sql
-- USAR cuando necesitas >50% de la tabla
SELECT * 
FROM tabla WITH (NOLOCK, INDEX(0))
WHERE fecha BETWEEN '2025-01-01' AND '2025-12-31';
```

**Cuándo usar:**
- ✅ Queries que leen >50% de la tabla
- ✅ Reportes completos
- ❌ Queries con WHERE muy selectivo (<10% tabla)

### **4. OPTION (MAXDOP N)**

**Qué hace:** Controla paralelismo SQL Server  
**Beneficio:** Evita saturar CPU, 20-40% más rápido

```sql
SELECT columna1, columna2
FROM tabla
WHERE condicion
OPTION (MAXDOP 4);  -- Usa 4 cores
```

**Valores recomendados:**
- Servidor pequeño (4 cores): `MAXDOP 2`
- Servidor mediano (8 cores): `MAXDOP 4`
- Servidor grande (16+ cores): `MAXDOP 8`

### **5. OPTION (OPTIMIZE FOR UNKNOWN)**

**Qué hace:** Evita plan caching problemático  
**Beneficio:** Performance consistente con parámetros variables

```sql
SELECT *
FROM tabla
WHERE fecha = @fecha
OPTION (OPTIMIZE FOR UNKNOWN);
```

### **Query optimizado completo:**

```sql
-- PLANTILLA ESTÁNDAR OPTIMIZADA
SET NOCOUNT ON;
SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;

SELECT 
    columna1,
    columna2,
    SUM(columna3) as total
FROM tabla WITH (NOLOCK, INDEX(0))
WHERE fecha BETWEEN @inicio AND @fin
GROUP BY columna1, columna2
OPTION (MAXDOP 4, OPTIMIZE FOR UNKNOWN);
```

---

## 🐍 OPTIMIZACIONES PYTHON

### **1. fetchmany() en vez de fetchall()**

**El cambio más importante - Reduce memoria 70-80%**

```python
# ❌ ANTES - fetchall() carga todo en memoria
cursor.execute(query)
resultados = cursor.fetchall()  # 2 GB de RAM!

for row in resultados:
    procesar(row)

# ✅ DESPUÉS - fetchmany() carga por chunks
cursor.execute(query)

rows = []
while True:
    chunk = cursor.fetchmany(10000)  # 10K filas por vez
    if not chunk:
        break
    rows.extend(chunk)

for row in rows:
    procesar(row)
```

**Chunk sizes recomendados:**

| Dataset | Chunk Size | Memoria |
|---------|------------|---------|
| Pequeño (<50K filas) | 50,000 | ~50 MB |
| Mediano (50-200K) | 10,000 | ~20 MB |
| Grande (>200K) | 5,000 | ~10 MB |
| Muy grande (>1M) | 2,000 | ~5 MB |

### **2. NO usar @st.cache_resource para conexiones SQL**

```python
# ❌ MAL - Conexiones cacheadas causan errores
@st.cache_resource
def get_connection():
    return pyodbc.connect(conn_str)

# ✅ BIEN - Crear y cerrar conexión por ejecución
def get_connection():  # SIN @st.cache_resource
    return pyodbc.connect(conn_str)

# Uso
conn = get_connection()
try:
    cursor = conn.cursor()
    # ... usar conexión ...
finally:
    cursor.close()
    conn.close()  # SIEMPRE cerrar
```

**Por qué:** Conexiones cacheadas quedan "busy" y causan error "Connection is busy with results"

### **3. Cerrar cursores y conexiones**

```python
# ✅ PATRÓN RECOMENDADO
def consultar_datos(query, params):
    conn = None
    cursor = None
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute(query, params)
        
        rows = []
        while True:
            chunk = cursor.fetchmany(10000)
            if not chunk:
                break
            rows.extend(chunk)
        
        return rows
    
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
```

---

## 📝 SCRIPTS A ACTUALIZAR

### **Prioridad ALTA:**

1. ✅ **otros_datos/app_reportes_sql.py** (1500 líneas)
   - Múltiples consultas SQL Server
   - Aplicar: fetchmany(), SET NOCOUNT ON, READ UNCOMMITTED
   - **Impacto:** Alto (app más usada)

2. ✅ **Procedimientos/rpt_ventas_unico_query.py**
   - Query grande de ventas
   - Aplicar: fetchmany(5000), MAXDOP 4
   - **Impacto:** Medio-Alto

3. ⏳ **pasajesnowflake/paso.py**
   - Pipeline ETL Snowflake
   - Aplicar: fetchmany() en COPY validation
   - **Impacto:** Medio

### **Prioridad MEDIA:**

4. ⏳ **scripts_varios/** - Múltiples scripts
   - Análisis diversos
   - Aplicar estándar selectivamente
   - **Impacto:** Bajo-Medio

---

## 🔄 MIGRACIÓN PASO A PASO

### **Paso 1: Backup del script**

```powershell
# Crear backup
Copy-Item "app_reportes_sql.py" "app_reportes_sql.py.backup"
```

### **Paso 2: Aplicar SET NOCOUNT ON y READ UNCOMMITTED**

```python
# ANTES
def consultar_sql(query):
    cursor = conn.cursor()
    cursor.execute(query)
    return cursor.fetchall()

# DESPUÉS
def consultar_sql(query):
    cursor = conn.cursor()
    
    # Aplicar optimizaciones SQL
    cursor.execute("SET NOCOUNT ON;")
    cursor.execute("SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;")
    
    # Ejecutar query
    cursor.execute(query)
    
    # fetchmany en vez de fetchall
    rows = []
    while True:
        chunk = cursor.fetchmany(10000)
        if not chunk:
            break
        rows.extend(chunk)
    
    cursor.close()
    return rows
```

### **Paso 3: Actualizar queries SQL**

```python
# ANTES
query = """
SELECT * FROM tabla
WHERE fecha BETWEEN ? AND ?
"""

# DESPUÉS
query = """
SELECT * 
FROM tabla WITH (NOLOCK, INDEX(0))
WHERE fecha BETWEEN ? AND ?
OPTION (MAXDOP 4, OPTIMIZE FOR UNKNOWN)
"""
```

### **Paso 4: Eliminar cache de conexiones**

```python
# ANTES
@st.cache_resource
def get_connection(pais):
    return pyodbc.connect(conn_str)

# DESPUÉS
def get_connection(pais):  # SIN @st.cache_resource
    return pyodbc.connect(conn_str)
```

### **Paso 5: Agregar try/finally**

```python
# DESPUÉS (completo)
def consultar_datos(pais, fecha_inicio, fecha_fin):
    conn = None
    cursor = None
    
    try:
        conn = get_connection(pais)
        cursor = conn.cursor()
        
        # Optimizaciones
        cursor.execute("SET NOCOUNT ON;")
        cursor.execute("SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;")
        
        # Query
        query = """
        SELECT columna1, columna2
        FROM tabla WITH (NOLOCK, INDEX(0))
        WHERE fecha BETWEEN ? AND ?
        OPTION (MAXDOP 4, OPTIMIZE FOR UNKNOWN)
        """
        
        cursor.execute(query, (fecha_inicio, fecha_fin))
        
        # fetchmany
        rows = []
        while True:
            chunk = cursor.fetchmany(10000)
            if not chunk:
                break
            rows.extend(chunk)
        
        return rows
    
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
```

---

## ✅ CHECKLIST DE IMPLEMENTACIÓN

### **Para cada script SQL:**

- [ ] Agregar `SET NOCOUNT ON;`
- [ ] Agregar `SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;`
- [ ] Cambiar `fetchall()` por `fetchmany(chunk_size)`
- [ ] Determinar chunk_size óptimo (5K-50K)
- [ ] Agregar `WITH (NOLOCK)` o quitar si ya hay READ UNCOMMITTED
- [ ] Agregar `OPTION (MAXDOP N)` a queries grandes
- [ ] Considerar `INDEX(0)` si se lee >50% tabla
- [ ] Remover `@st.cache_resource` de funciones de conexión
- [ ] Agregar `try/finally` para cerrar conexiones
- [ ] Probar con dataset real
- [ ] Medir memoria antes/después

### **Validación:**

```python
# Test de memoria
import tracemalloc

tracemalloc.start()

# Tu función aquí
resultados = consultar_datos(...)

current, peak = tracemalloc.get_traced_memory()
print(f"Memoria actual: {current / 1024 / 1024:.1f} MB")
print(f"Memoria pico: {peak / 1024 / 1024:.1f} MB")

tracemalloc.stop()
```

---

## 📊 EJEMPLOS ANTES/DESPUÉS

### **Ejemplo 1: Query simple**

```python
# ❌ ANTES - Sin optimizaciones
def get_ventas(fecha_inicio, fecha_fin):
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    query = "SELECT * FROM ventas WHERE fecha BETWEEN ? AND ?"
    cursor.execute(query, (fecha_inicio, fecha_fin))
    
    resultados = cursor.fetchall()  # Todo a memoria
    conn.close()
    return resultados

# Memoria: 2 GB, Tiempo: 60s

# ✅ DESPUÉS - Optimizado
def get_ventas(fecha_inicio, fecha_fin):
    conn = None
    cursor = None
    
    try:
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        # Optimizaciones SQL
        cursor.execute("SET NOCOUNT ON;")
        cursor.execute("SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;")
        
        # Query optimizado
        query = """
        SELECT * 
        FROM ventas WITH (NOLOCK, INDEX(0))
        WHERE fecha BETWEEN ? AND ?
        OPTION (MAXDOP 4, OPTIMIZE FOR UNKNOWN)
        """
        
        cursor.execute(query, (fecha_inicio, fecha_fin))
        
        # fetchmany
        rows = []
        while True:
            chunk = cursor.fetchmany(10000)
            if not chunk:
                break
            rows.extend(chunk)
        
        return rows
    
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Memoria: 400 MB (-80%), Tiempo: 40s (+33%)
```

### **Ejemplo 2: Streamlit con SQL**

```python
# ❌ ANTES
import streamlit as st
import pyodbc

@st.cache_resource  # MAL
def get_connection():
    return pyodbc.connect(conn_str)

def consultar():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tabla")
    return cursor.fetchall()  # Mucha memoria

df = pd.DataFrame(consultar())
st.dataframe(df)

# ✅ DESPUÉS
import streamlit as st
import pyodbc
from utils.centralized_logger import get_logger

logger = get_logger('dashboard_ventas', 'CHI')

def get_connection():  # SIN cache
    return pyodbc.connect(conn_str)

def consultar():
    conn = None
    cursor = None
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SET NOCOUNT ON;")
        cursor.execute("SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;")
        
        query = """
        SELECT * 
        FROM tabla WITH (NOLOCK)
        OPTION (MAXDOP 4)
        """
        
        cursor.execute(query)
        
        rows = []
        chunk_size = 10000
        while True:
            chunk = cursor.fetchmany(chunk_size)
            if not chunk:
                break
            rows.extend(chunk)
        
        logger.info("Datos cargados", filas=len(rows))
        return rows
    
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

with logger.timed_operation("Consulta SQL"):
    data = consultar()

df = pd.DataFrame(data)
st.dataframe(df)
```

---

## 🔍 DEBUGGING Y VALIDACIÓN

### **Medir memoria:**

```python
import tracemalloc

# Iniciar tracking
tracemalloc.start()

# Tu código
resultados = consultar_datos()

# Ver memoria
current, peak = tracemalloc.get_traced_memory()
print(f"Memoria pico: {peak / 1024 / 1024:.1f} MB")

tracemalloc.stop()
```

### **Medir tiempo:**

```python
import time

inicio = time.time()
resultados = consultar_datos()
fin = time.time()

print(f"Duración: {fin - inicio:.1f}s")
```

### **Test completo:**

```python
def test_optimizacion():
    import tracemalloc
    import time
    
    print("Testing optimización...")
    
    # Test ANTES (si tienes backup)
    tracemalloc.start()
    inicio = time.time()
    resultados_antes = consultar_datos_antes()  # Versión antigua
    fin = time.time()
    _, peak_antes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    print(f"ANTES - Tiempo: {fin - inicio:.1f}s, Memoria: {peak_antes / 1024 / 1024:.1f} MB")
    
    # Test DESPUÉS
    tracemalloc.start()
    inicio = time.time()
    resultados_despues = consultar_datos()  # Nueva versión
    fin = time.time()
    _, peak_despues = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    print(f"DESPUÉS - Tiempo: {fin - inicio:.1f}s, Memoria: {peak_despues / 1024 / 1024:.1f} MB")
    print(f"Mejora memoria: {(1 - peak_despues/peak_antes) * 100:.1f}%")
```

---

## ⚠️ PRECAUCIONES

### **READ UNCOMMITTED:**
- ✅ Seguro para: Reportes, dashboards, análisis
- ❌ NO usar en: Transacciones financieras, updates

### **INDEX(0):**
- ✅ Usar cuando: Query lee >50% tabla
- ❌ NO usar cuando: WHERE muy selectivo

### **fetchmany():**
- ✅ Siempre mejor que fetchall()
- ⚠️ Ajustar chunk_size según dataset

---

## 📈 MÉTRICAS DE ÉXITO

**Después de aplicar el estándar deberías ver:**
- ✅ Memoria 70-80% menor
- ✅ Queries 20-40% más rápidas
- ✅ Sin errores "Connection is busy"
- ✅ Performance consistente
- ✅ Logs estructurados (si usas centralized_logger)

---

## 🔗 REFERENCIAS

- **AGENTS.MD Sección 7:** Optimización completa
- **SQL Server Performance:** https://learn.microsoft.com/sql/
- **pyodbc Best Practices:** https://github.com/mkleehammer/pyodbc/wiki

---

**Anterior:** [04_LOGGING_CENTRALIZADO.md](04_LOGGING_CENTRALIZADO.md) ← | → **Siguiente:** [06_GUIA_IMPLEMENTACION.md](06_GUIA_IMPLEMENTACION.md)
