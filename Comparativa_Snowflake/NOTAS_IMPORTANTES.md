# ⚠️ NOTAS IMPORTANTES - Versión Snowflake

## Pre-requisitos CRÍTICOS

### 1. ⚠️ Datos de SQL Server DEBEN estar en Snowflake

**IMPORTANTE**: Esta versión NO puede conectarse a SQL Server externo.

Antes de instalar la aplicación, necesitas:

1. **Migrar los datos de SQL Server a tablas en Snowflake**
2. **Configurar un proceso ETL** para mantener los datos sincronizados
3. **Verificar que las tablas tienen la estructura correcta**

#### Ejemplo de migración:

```sql
-- Opción 1: Carga inicial manual desde CSV export de SQL Server
CREATE TABLE DEV_LND._ERP_CHI.FACTURACION_CHILE (
    EAN VARCHAR,
    DESC_NOMBRE_PRODUCTO VARCHAR,
    FEC_FECHA_DOCUMENTO DATE,
    ID_CANTIDAD FLOAT,
    REBATE INT,
    ESTADO_DOCUMENTO VARCHAR,
    ESTADO_ANULADO VARCHAR
    -- ... otras columnas
);

-- Cargar desde stage
COPY INTO DEV_LND._ERP_CHI.FACTURACION_CHILE
FROM @mi_stage/datos_sql_server/
FILE_FORMAT = (TYPE = 'CSV' FIELD_OPTIONALLY_ENCLOSED_BY = '"');

-- Opción 2: Usar herramienta de migración
-- - Snowflake Connector for SQL Server
-- - Airbyte
-- - Fivetran
-- - dbt con external tables
```

### 2. ⚠️ Nombres de Tablas y Columnas

**CRÍTICO**: Debes editar `TABLAS_CONFIG` en `streamlit_app.py` (líneas 38-63) para que coincida con TUS nombres de tablas.

```python
TABLAS_CONFIG = {
    'CHILE': {
        'sql_server_table': 'TU_DATABASE.TU_SCHEMA.TU_TABLA',  # ⚠️ CAMBIAR ESTO
        'erp_table': 'TU_DATABASE.TU_SCHEMA.TU_TABLA',         # ⚠️ CAMBIAR ESTO
        'sellin_table': 'TU_DATABASE.TU_SCHEMA.TU_TABLA',      # ⚠️ CAMBIAR ESTO
        'catalogo_table': 'TU_DATABASE.TU_SCHEMA.TU_TABLA'     # ⚠️ CAMBIAR ESTO
    }
}
```

### 3. ⚠️ Nombres de Columnas en Queries

Si tus columnas tienen nombres diferentes a los asumidos, **DEBES** editar las queries SQL en:

- `extraer_datos_sql_server_snowflake()` - línea 143
- `extraer_datos_snowflake_erp()` - línea 207
- `extraer_datos_snowflake_sellin()` - línea 256
- `verificar_pais()` - línea 543

Columnas asumidas:
- `EAN` - Código de producto
- `DESC_NOMBRE_PRODUCTO` - Descripción
- `FEC_FECHA_DOCUMENTO` - Fecha
- `ID_CANTIDAD` - Cantidad
- `REBATE` - Indicador de rebate
- `ESTADO_DOCUMENTO` - Estado
- `ESTADO_ANULADO` - Anulación

### 4. ⚠️ Permisos en Snowflake

El rol que ejecuta la aplicación DEBE tener:

```sql
-- Permisos en database y schemas
GRANT USAGE ON DATABASE DEV_LND TO ROLE mi_rol;
GRANT USAGE ON SCHEMA DEV_LND._ERP_CHI TO ROLE mi_rol;
GRANT USAGE ON SCHEMA DEV_LND._SQL_CHI TO ROLE mi_rol;

-- Permisos en tablas
GRANT SELECT ON ALL TABLES IN SCHEMA DEV_LND._ERP_CHI TO ROLE mi_rol;
GRANT SELECT ON ALL TABLES IN SCHEMA DEV_LND._SQL_CHI TO ROLE mi_rol;

-- Permisos en warehouse
GRANT USAGE ON WAREHOUSE mi_warehouse TO ROLE mi_rol;

-- Permisos en la app
GRANT USAGE ON STREAMLIT COMPARATIVA_FACTURACION TO ROLE mi_rol;
```

### 5. ⚠️ Warehouse Size

**IMPORTANTE**: El warehouse debe tener capacidad suficiente.

Recomendaciones:
- **Desarrollo/Testing**: X-Small (1 país, 1 mes)
- **Producción (1-2 países)**: Small
- **Producción (3-4 países)**: Medium
- **Producción (4 países, >3 meses)**: Large

Configurar auto-suspend para ahorrar costos:
```sql
ALTER WAREHOUSE mi_warehouse SET 
    AUTO_SUSPEND = 60 
    AUTO_RESUME = TRUE;
```

## Limitaciones Conocidas

### ❌ NO Soportado

1. **Conexión a SQL Server externo**: Datos deben estar en Snowflake
2. **Guardar archivos en disco**: Solo descargas temporales
3. **Logs persistentes**: Logs se pierden al recargar la app
4. **Librerías custom**: Solo librerías pre-aprobadas por Snowflake
5. **Variables de entorno locales**: No hay `.env` file

### ⚠️ Comportamiento Diferente

1. **Session State**: Los datos se pierden al recargar la página
2. **Logs**: Están en memoria, no en archivos
3. **Descargas**: Se generan al momento, no se guardan en servidor
4. **Conexiones**: Gestionadas automáticamente por Snowflake

## Troubleshooting Común

### Error: "Table 'XXX' does not exist"

**Causa**: Nombre de tabla incorrecto en `TABLAS_CONFIG`

**Solución**:
```sql
-- Verificar nombre correcto de tabla
SHOW TABLES IN SCHEMA DEV_LND._ERP_CHI;

-- Copiar nombre exacto a TABLAS_CONFIG
```

### Error: "SQL compilation error: Column 'XXX' does not exist"

**Causa**: Nombre de columna incorrecto en query SQL

**Solución**:
```sql
-- Verificar estructura de tabla
DESC TABLE DEV_LND._ERP_CHI.FACTURACION_CHILE;

-- Ajustar nombres de columnas en las queries
```

### Error: "Insufficient privileges to operate on table"

**Causa**: Falta permiso SELECT en la tabla

**Solución**:
```sql
-- Otorgar permiso
GRANT SELECT ON TABLE DEV_LND._ERP_CHI.FACTURACION_CHILE TO ROLE mi_rol;

-- Verificar permisos
SHOW GRANTS TO ROLE mi_rol;
```

### Error: "Warehouse 'XXX' cannot be resumed because resource monitor"

**Causa**: Warehouse suspendido por límite de créditos

**Solución**:
```sql
-- Verificar estado del warehouse
SHOW WAREHOUSES;

-- Revisar resource monitor
SHOW RESOURCE MONITORS;

-- Contactar administrador para aumentar límite
```

### No aparecen datos en la comparación

**Causas posibles**:
1. Fechas sin datos en ese rango
2. Filtros muy restrictivos (REBATE, ESTADO, etc.)
3. Tabla vacía

**Solución**:
```sql
-- Verificar datos en el rango
SELECT COUNT(*) 
FROM DEV_LND._ERP_CHI.FACTURACION_CHILE
WHERE FEC_FECHA_DOCUMENTO BETWEEN '2024-12-01' AND '2024-12-31';

-- Verificar valores de filtros
SELECT DISTINCT REBATE, ESTADO_DOCUMENTO, ESTADO_ANULADO
FROM DEV_LND._ERP_CHI.FACTURACION_CHILE
LIMIT 100;
```

### La aplicación es muy lenta

**Causas posibles**:
1. Warehouse muy pequeño
2. Demasiados datos
3. Queries sin optimizar

**Solución**:
```sql
-- Aumentar tamaño de warehouse
ALTER WAREHOUSE mi_warehouse SET WAREHOUSE_SIZE = 'MEDIUM';

-- Agregar filtros a las queries
-- Crear índices o clustering keys si es necesario
ALTER TABLE DEV_LND._ERP_CHI.FACTURACION_CHILE 
CLUSTER BY (FEC_FECHA_DOCUMENTO);
```

### Los cambios no se reflejan

**Causa**: Archivos en stage no actualizados o caché de Streamlit

**Solución**:
```sql
-- Verificar archivos en stage
LIST @mi_stage/comparativa_snowflake/;

-- Resubir archivos
PUT file://streamlit_app.py @mi_stage/comparativa_snowflake/ OVERWRITE=TRUE;

-- En la app, hacer hard refresh: Ctrl+Shift+R
```

## Mejores Prácticas

### 1. Testing

Antes de usar en producción:

```python
# En streamlit_app.py, agregar al inicio:
if st.sidebar.checkbox("🧪 Modo Debug"):
    st.write("Config actual:", TABLAS_CONFIG)
    st.write("Conexión:", get_snowflake_connection())
```

### 2. Monitoreo

Configurar alertas en Snowflake:

```sql
-- Crear resource monitor
CREATE RESOURCE MONITOR comparativa_monitor
WITH CREDIT_QUOTA = 100
TRIGGERS 
    ON 75 PERCENT DO NOTIFY
    ON 100 PERCENT DO SUSPEND;

-- Asignar a warehouse
ALTER WAREHOUSE mi_warehouse SET RESOURCE_MONITOR = comparativa_monitor;
```

### 3. Optimización de Queries

Para mejor performance:

```sql
-- Agregar clustering key en tablas grandes
ALTER TABLE DEV_LND._ERP_CHI.FACTURACION_CHILE 
CLUSTER BY (FEC_FECHA_DOCUMENTO);

-- Crear vistas materializadas para queries comunes
CREATE MATERIALIZED VIEW DEV_LND._ERP_CHI.VW_FACTURACION_MENSUAL AS
SELECT 
    YEAR(FEC_FECHA_DOCUMENTO) AS ANIO,
    MONTH(FEC_FECHA_DOCUMENTO) AS MES,
    EAN,
    SUM(ID_CANTIDAD) AS CANTIDAD
FROM DEV_LND._ERP_CHI.FACTURACION_CHILE
WHERE REBATE = 0 
  AND ESTADO_DOCUMENTO = 'Terminado'
GROUP BY ANIO, MES, EAN;
```

### 4. Backup y Versionado

Mantener versiones de la aplicación:

```sql
-- Crear stage con versionado
CREATE STAGE IF NOT EXISTS streamlit_apps_versioned
  DIRECTORY = (ENABLE = TRUE);

-- Subir con timestamp
PUT file://streamlit_app.py @streamlit_apps_versioned/v3.0.0_20241208/ OVERWRITE=TRUE;
```

### 5. Documentación

Mantener actualizado:
- Nombres de tablas en `TABLAS_CONFIG`
- Cambios en estructura de datos
- Nuevos filtros o columnas
- Permisos requeridos

## Contacto y Soporte

### Documentación Relacionada

- **README.md**: Descripción general y configuración
- **INSTALACION.md**: Pasos detallados de instalación
- **DIFERENCIAS.md**: Comparación con versión tradicional
- **ejemplo_config.sql**: Scripts de verificación

### Recursos Externos

- **Snowflake Docs**: https://docs.snowflake.com/en/developer-guide/streamlit/about-streamlit
- **Streamlit Docs**: https://docs.streamlit.io/
- **Documentación original**: `C:\Ciencia de Datos\Comparativa\Comparativa.docx`

### Logs y Debugging

Para debugging avanzado:

```python
# Agregar en streamlit_app.py
import traceback

try:
    # ... código ...
except Exception as e:
    st.error(f"Error: {str(e)}")
    st.code(traceback.format_exc())
    log_to_session(traceback.format_exc(), "ERROR")
```

---

**⚠️ RECUERDA**: Esta es una versión ADAPTADA para Snowflake Streamlit. No puede conectarse a sistemas externos. Todos los datos deben estar en Snowflake.

**Versión**: 3.0.0-snowflake  
**Última actualización**: Diciembre 2025
