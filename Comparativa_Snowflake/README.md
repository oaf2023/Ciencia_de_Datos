# Configuración de Snowflake Streamlit

Esta es una aplicación **Streamlit in Snowflake** adaptada desde la versión tradicional.

## Diferencias Clave vs Versión Tradicional

### ✅ Qué cambió:

1. **Conexión a Datos**:
   - ❌ Antes: `snowflake.connector`, SQLAlchemy, credenciales en `.env`
   - ✅ Ahora: `st.connection("snowflake")` - automático, sin credenciales

2. **Acceso a SQL Server**:
   - ❌ Antes: Conexión directa a SQL Server externo
   - ✅ Ahora: Los datos de SQL Server deben estar **previamente migrados a Snowflake**

3. **Logging**:
   - ❌ Antes: Archivos en disco (`logs/`)
   - ✅ Ahora: En memoria (`st.session_state`) con descarga opcional

4. **Outputs**:
   - ❌ Antes: Guardar CSV/Excel en filesystem
   - ✅ Ahora: `st.download_button()` para descargas directas

5. **Librerías**:
   - ❌ Antes: Cualquier librería pip
   - ✅ Ahora: Solo librerías pre-aprobadas

## Estructura de Datos Requerida en Snowflake

### Configuración Actual (adaptar según tu estructura):

```python
TABLAS_CONFIG = {
    'CHILE': {
        'sql_server_table': 'DEV_LND._ERP_CHI.FACTURACION_CHILE',  # Datos migrados de SQL Server
        'erp_table': 'DEV_LND._ERP_CHI.FACTURACION_CHILE',          # Tabla ERP
        'sellin_table': 'DEV_LND._SQL_CHI.BASE_SELLIN_FCST_CHILE',  # Tabla Sellin/Forecast
        'catalogo_table': 'DEV_LND._SQL_CHI.CATALOGO_PRODUCTO'      # Catálogo de productos
    },
    # ... similar para PERU, COLOMBIA, ECUADOR
}
```

### Esquema Esperado de Tablas:

#### Tabla de Facturación (SQL Server migrado / ERP):
```sql
CREATE TABLE FACTURACION_CHILE (
    EAN VARCHAR,                      -- Código de producto (puede ser NULL)
    DESC_NOMBRE_PRODUCTO VARCHAR,      -- Descripción del producto
    FEC_FECHA_DOCUMENTO DATE,          -- Fecha del documento
    ID_CANTIDAD FLOAT,                 -- Cantidad vendida
    REBATE INT,                        -- Indicador de rebate (0/1)
    ESTADO_DOCUMENTO VARCHAR,          -- Estado del documento
    ESTADO_ANULADO VARCHAR,            -- Indicador de anulación (Si/No)
    -- ... otras columnas según tu estructura
);
```

#### Tabla Sellin/Forecast:
```sql
CREATE TABLE BASE_SELLIN_FCST_CHILE (
    EAN VARCHAR,                       -- Código de producto
    DESCRIPCION VARCHAR,               -- Descripción del producto
    ANIO INT,                          -- Año del forecast
    NUM_MES INT,                       -- Mes del forecast (1-12)
    CANTIDAD FLOAT                     -- Cantidad proyectada
);
```

#### Tabla Catálogo de Productos:
```sql
CREATE TABLE CATALOGO_PRODUCTO (
    EAN VARCHAR,                       -- Código EAN
    DESCRIPCION VARCHAR,               -- Descripción del producto
    -- ... otras columnas
);
```

## Instalación en Snowflake

### Paso 1: Crear Streamlit App en Snowflake

```sql
-- En Snowflake Worksheet
USE DATABASE DEV_LND;
USE SCHEMA _ERP_CHI;

-- Crear la aplicación
CREATE STREAMLIT comparativa_facturacion
    ROOT_LOCATION = '@mi_stage/comparativa_snowflake/'
    MAIN_FILE = 'streamlit_app.py'
    QUERY_WAREHOUSE = mi_warehouse;
```

### Paso 2: Subir archivos al Stage

```sql
-- Crear stage si no existe
CREATE STAGE IF NOT EXISTS mi_stage;

-- Subir archivos (desde SnowSQL o Snowsight UI)
PUT file://C:/Ciencia_de_Datos/Comparativa_Snowflake/streamlit_app.py @mi_stage/comparativa_snowflake/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file://C:/Ciencia_de_Datos/Comparativa_Snowflake/requirements.txt @mi_stage/comparativa_snowflake/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
```

### Paso 3: Ejecutar la aplicación

```sql
-- En Snowflake UI, ir a:
-- Apps > Streamlit > comparativa_facturacion
-- O ejecutar:
SHOW STREAMLITS;
```

## Configuración Importante

### 1. Adaptar nombres de tablas

Edita `streamlit_app.py` líneas 38-63:

```python
TABLAS_CONFIG = {
    'CHILE': {
        'sql_server_table': 'TU_DB.TU_SCHEMA.TU_TABLA_SQL',
        'erp_table': 'TU_DB.TU_SCHEMA.TU_TABLA_ERP',
        'sellin_table': 'TU_DB.TU_SCHEMA.TU_TABLA_SELLIN',
        'catalogo_table': 'TU_DB.TU_SCHEMA.TU_CATALOGO'
    },
    # ... repetir para otros países
}
```

### 2. Ajustar nombres de columnas

Las queries SQL en las funciones de extracción asumen estos nombres:
- `EAN` - Código de producto
- `DESC_NOMBRE_PRODUCTO` - Descripción
- `FEC_FECHA_DOCUMENTO` - Fecha
- `ID_CANTIDAD` - Cantidad
- `REBATE`, `ESTADO_DOCUMENTO`, `ESTADO_ANULADO` - Filtros

**Si tus columnas tienen nombres diferentes**, edita las queries en:
- `extraer_datos_sql_server_snowflake()` (línea 143)
- `extraer_datos_snowflake_erp()` (línea 207)
- `extraer_datos_snowflake_sellin()` (línea 256)
- `verificar_pais()` (línea 543)

### 3. Verificar filtros

Asegúrate de que estos filtros sean correctos para tu estructura:
```sql
WHERE REBATE = 0
  AND ESTADO_DOCUMENTO = 'Terminado'
  AND ESTADO_ANULADO = 'No'
```

## Uso de la Aplicación

### Modo Comparación Facturación

1. Seleccionar "📊 Comparación Facturación"
2. Elegir rango de fechas
3. Seleccionar países
4. Clic en "🚀 Ejecutar Comparación"
5. Revisar tabs por país con métricas
6. Descargar CSV/Excel por país o consolidado

### Modo Verificación ERP

1. Seleccionar "🔍 Verificación ERP"
2. Elegir rango de fechas
3. Seleccionar países
4. Clic en "🔍 Ejecutar Verificación"
5. Revisar tabla comparativa con match/no-match
6. Expandir detalles por país
7. Descargar log TXT (opcional)

## Características

✅ **Sin credenciales externas**: Usa conexión nativa de Snowflake
✅ **Logging en memoria**: Logs descargables como TXT
✅ **Descarga directa**: CSV y Excel sin guardar en disco
✅ **Multi-país**: Soporte para 4 países simultáneos
✅ **Pseudo-EANs**: Generación automática para productos sin código
✅ **OUTER JOIN**: Incluye todos los productos de todas las fuentes
✅ **Métricas interactivas**: KPIs con deltas y colores

## Limitaciones

❌ **No puede conectarse a SQL Server externo**: Los datos deben estar en Snowflake
❌ **No filesystem**: No puede guardar archivos en disco
❌ **Librerías limitadas**: Solo las pre-aprobadas por Snowflake
❌ **Session state temporal**: Los datos se pierden al recargar la app

## Troubleshooting

### Error: "Table does not exist"
- Verifica los nombres de tablas en `TABLAS_CONFIG`
- Asegúrate de tener permisos de SELECT en las tablas
- Verifica que el warehouse esté activo

### Error: "Column not found"
- Ajusta los nombres de columnas en las queries SQL
- Verifica el esquema real con `DESCRIBE TABLE`

### No aparecen datos
- Verifica que haya datos en el rango de fechas seleccionado
- Revisa los filtros (REBATE, ESTADO_DOCUMENTO, etc.)
- Activa "Mostrar logs detallados" para ver errores

### Error de permisos
- El rol debe tener `USAGE` en database, schema y warehouse
- El rol debe tener `SELECT` en todas las tablas usadas

## Contacto y Soporte

Para dudas o mejoras, consulta la documentación original en:
`C:\Ciencia de Datos\Comparativa\Comparativa.docx`

---

**Versión**: 3.0.0-snowflake  
**Fecha**: Diciembre 2025  
**Basado en**: Comparativa v2.0.0 (versión tradicional)
