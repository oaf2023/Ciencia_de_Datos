# Ejemplo de Configuración de Tablas

## Script SQL para verificar estructura de tablas

```sql
-- ============================================================================
-- VERIFICACIÓN DE TABLAS PARA COMPARATIVA FACTURACIÓN
-- ============================================================================

USE DATABASE DEV_LND;
USE WAREHOUSE mi_warehouse;

-- ----------------------------------------------------------------------------
-- 1. VERIFICAR TABLAS DE FACTURACIÓN (por país)
-- ----------------------------------------------------------------------------

-- Chile
DESC TABLE DEV_LND._ERP_CHI.FACTURACION_CHILE;
SELECT COUNT(*) as total_registros FROM DEV_LND._ERP_CHI.FACTURACION_CHILE;
SELECT MIN(FEC_FECHA_DOCUMENTO) as fecha_min, 
       MAX(FEC_FECHA_DOCUMENTO) as fecha_max 
FROM DEV_LND._ERP_CHI.FACTURACION_CHILE;

-- Peru
DESC TABLE DEV_LND._ERP_PER.FACTURACION_PERU;
SELECT COUNT(*) as total_registros FROM DEV_LND._ERP_PER.FACTURACION_PERU;

-- Colombia
DESC TABLE DEV_LND._ERP_COL.FACTURACION_COLOMBIA;
SELECT COUNT(*) as total_registros FROM DEV_LND._ERP_COL.FACTURACION_COLOMBIA;

-- Ecuador
DESC TABLE DEV_LND._ERP_ECU.FACTURACION_ECUADOR;
SELECT COUNT(*) as total_registros FROM DEV_LND._ERP_ECU.FACTURACION_ECUADOR;

-- ----------------------------------------------------------------------------
-- 2. VERIFICAR TABLAS SELLIN/FORECAST
-- ----------------------------------------------------------------------------

-- Chile
DESC TABLE DEV_LND._SQL_CHI.BASE_SELLIN_FCST_CHILE;
SELECT COUNT(*) as total_registros FROM DEV_LND._SQL_CHI.BASE_SELLIN_FCST_CHILE;
SELECT DISTINCT ANIO, NUM_MES 
FROM DEV_LND._SQL_CHI.BASE_SELLIN_FCST_CHILE 
ORDER BY ANIO DESC, NUM_MES DESC 
LIMIT 12;

-- Peru
DESC TABLE DEV_LND._SQL_PER.BASE_SELLIN_FCST_PERU;
SELECT COUNT(*) as total_registros FROM DEV_LND._SQL_PER.BASE_SELLIN_FCST_PERU;

-- Colombia
DESC TABLE DEV_LND._SQL_COL.BASE_SELLIN_FCST_COLOMBIA;
SELECT COUNT(*) as total_registros FROM DEV_LND._SQL_COL.BASE_SELLIN_FCST_COLOMBIA;

-- Ecuador
DESC TABLE DEV_LND._SQL_ECU.BASE_SELLIN_FCST_ECUADOR;
SELECT COUNT(*) as total_registros FROM DEV_LND._SQL_ECU.BASE_SELLIN_FCST_ECUADOR;

-- ----------------------------------------------------------------------------
-- 3. VERIFICAR TABLAS DE CATÁLOGO
-- ----------------------------------------------------------------------------

-- Chile
DESC TABLE DEV_LND._SQL_CHI.CATALOGO_PRODUCTO;
SELECT COUNT(*) as total_productos FROM DEV_LND._SQL_CHI.CATALOGO_PRODUCTO;
SELECT COUNT(DISTINCT EAN) as eans_unicos FROM DEV_LND._SQL_CHI.CATALOGO_PRODUCTO;

-- Peru
DESC TABLE DEV_LND._SQL_PER.CATALOGO_PRODUCTO;
SELECT COUNT(*) as total_productos FROM DEV_LND._SQL_PER.CATALOGO_PRODUCTO;

-- Colombia
DESC TABLE DEV_LND._SQL_COL.CATALOGO_PRODUCTO;
SELECT COUNT(*) as total_productos FROM DEV_LND._SQL_COL.CATALOGO_PRODUCTO;

-- Ecuador
DESC TABLE DEV_LND._SQL_ECU.CATALOGO_PRODUCTO;
SELECT COUNT(*) as total_productos FROM DEV_LND._SQL_ECU.CATALOGO_PRODUCTO;

-- ----------------------------------------------------------------------------
-- 4. VERIFICAR COLUMNAS CRÍTICAS
-- ----------------------------------------------------------------------------

-- Verificar que existen las columnas necesarias en tabla de facturación
SELECT 
    COUNT(CASE WHEN EAN IS NOT NULL AND EAN != '' THEN 1 END) as con_ean,
    COUNT(CASE WHEN EAN IS NULL OR EAN = '' THEN 1 END) as sin_ean,
    COUNT(*) as total
FROM DEV_LND._ERP_CHI.FACTURACION_CHILE
WHERE FEC_FECHA_DOCUMENTO >= DATEADD(day, -30, CURRENT_DATE());

-- Verificar valores de filtros
SELECT 
    REBATE,
    ESTADO_DOCUMENTO,
    ESTADO_ANULADO,
    COUNT(*) as cantidad
FROM DEV_LND._ERP_CHI.FACTURACION_CHILE
WHERE FEC_FECHA_DOCUMENTO >= DATEADD(day, -30, CURRENT_DATE())
GROUP BY REBATE, ESTADO_DOCUMENTO, ESTADO_ANULADO
ORDER BY cantidad DESC;

-- ----------------------------------------------------------------------------
-- 5. PRUEBA DE QUERY DE EXTRACCIÓN (Chile)
-- ----------------------------------------------------------------------------

-- Query similar a la que usa la aplicación
WITH facturacion AS (
    SELECT 
        'CHILE' AS PAIS,
        COALESCE(f.EAN, '') AS EAN,
        f.DESC_NOMBRE_PRODUCTO AS DESCRIPCION,
        MONTH(f.FEC_FECHA_DOCUMENTO) AS NUM_MES,
        YEAR(f.FEC_FECHA_DOCUMENTO) AS ANIO,
        SUM(f.ID_CANTIDAD) AS CANTIDAD
    FROM DEV_LND._ERP_CHI.FACTURACION_CHILE f
    WHERE f.FEC_FECHA_DOCUMENTO BETWEEN DATEADD(day, -7, CURRENT_DATE()) AND CURRENT_DATE()
        AND f.REBATE = 0
        AND f.ESTADO_DOCUMENTO = 'Terminado'
        AND f.ESTADO_ANULADO = 'No'
    GROUP BY f.EAN, f.DESC_NOMBRE_PRODUCTO, NUM_MES, ANIO
)
SELECT 
    COUNT(*) as total_registros,
    SUM(CANTIDAD) as cantidad_total,
    COUNT(DISTINCT EAN) as productos_unicos,
    COUNT(CASE WHEN EAN = '' THEN 1 END) as productos_sin_ean
FROM facturacion;

-- Mostrar primeros 10 registros
SELECT * FROM facturacion LIMIT 10;

-- ----------------------------------------------------------------------------
-- 6. VERIFICAR PERMISOS
-- ----------------------------------------------------------------------------

-- Ver permisos del rol actual
SHOW GRANTS TO ROLE CURRENT_ROLE();

-- Verificar acceso a las tablas
SELECT CURRENT_ROLE() as rol_actual,
       CURRENT_USER() as usuario_actual,
       CURRENT_WAREHOUSE() as warehouse_actual;

-- ----------------------------------------------------------------------------
-- 7. CREAR VISTAS SIMPLIFICADAS (OPCIONAL)
-- ----------------------------------------------------------------------------

-- Si los nombres de tablas son muy largos, crear vistas con nombres cortos

CREATE OR REPLACE VIEW DEV_LND.PUBLIC.VW_FACTURACION_CHILE AS
SELECT * FROM DEV_LND._ERP_CHI.FACTURACION_CHILE;

CREATE OR REPLACE VIEW DEV_LND.PUBLIC.VW_SELLIN_CHILE AS
SELECT * FROM DEV_LND._SQL_CHI.BASE_SELLIN_FCST_CHILE;

CREATE OR REPLACE VIEW DEV_LND.PUBLIC.VW_CATALOGO_CHILE AS
SELECT * FROM DEV_LND._SQL_CHI.CATALOGO_PRODUCTO;

-- Repetir para otros países...

-- Luego en streamlit_app.py usar:
-- 'sql_server_table': 'DEV_LND.PUBLIC.VW_FACTURACION_CHILE',
```

## Ejemplo de TABLAS_CONFIG adaptado

Si tus tablas tienen nombres diferentes, edita así en `streamlit_app.py`:

```python
TABLAS_CONFIG = {
    'CHILE': {
        # Si tus tablas están en schemas diferentes:
        'sql_server_table': 'MI_DB.MI_SCHEMA_ERP.TBL_VENTAS_CHILE',
        'erp_table': 'MI_DB.MI_SCHEMA_ERP.TBL_VENTAS_CHILE',
        'sellin_table': 'MI_DB.MI_SCHEMA_FORECAST.TBL_FORECAST_CHILE',
        'catalogo_table': 'MI_DB.MI_SCHEMA_MAESTROS.TBL_PRODUCTOS'
    },
    # O usando vistas:
    'CHILE': {
        'sql_server_table': 'DEV_LND.PUBLIC.VW_FACTURACION_CHILE',
        'erp_table': 'DEV_LND.PUBLIC.VW_FACTURACION_CHILE',
        'sellin_table': 'DEV_LND.PUBLIC.VW_SELLIN_CHILE',
        'catalogo_table': 'DEV_LND.PUBLIC.VW_CATALOGO_CHILE'
    }
}
```

## Ejemplo de Query Adaptada

Si tus columnas tienen nombres diferentes:

```python
# Antes (query original):
query = f"""
SELECT 
    '{pais}' AS PAIS,
    COALESCE(EAN, '') AS EAN,
    DESC_NOMBRE_PRODUCTO AS DESCRIPCION,
    MONTH(FEC_FECHA_DOCUMENTO) AS NUM_MES,
    YEAR(FEC_FECHA_DOCUMENTO) AS ANIO,
    SUM(ID_CANTIDAD) AS CANTIDAD
FROM {tabla}
WHERE FEC_FECHA_DOCUMENTO BETWEEN '{fecha_inicio}' AND '{fecha_fin}'
    AND REBATE = 0
    AND ESTADO_DOCUMENTO = 'Terminado'
    AND ESTADO_ANULADO = 'No'
GROUP BY EAN, DESC_NOMBRE_PRODUCTO, NUM_MES, ANIO
"""

# Después (adaptado a tus columnas):
query = f"""
SELECT 
    '{pais}' AS PAIS,
    COALESCE(COD_PRODUCTO, '') AS EAN,              -- Tu columna de código
    NOMBRE_PRODUCTO AS DESCRIPCION,                  -- Tu columna de nombre
    MONTH(FECHA_VENTA) AS NUM_MES,                   -- Tu columna de fecha
    YEAR(FECHA_VENTA) AS ANIO,
    SUM(CANTIDAD_VENDIDA) AS CANTIDAD                -- Tu columna de cantidad
FROM {tabla}
WHERE FECHA_VENTA BETWEEN '{fecha_inicio}' AND '{fecha_fin}'
    AND TIPO_REBATE = 0                              -- Tu filtro de rebate
    AND ESTADO = 'COMPLETADO'                         -- Tu filtro de estado
    AND ANULADO = 'N'                                 -- Tu filtro de anulación
GROUP BY COD_PRODUCTO, NOMBRE_PRODUCTO, NUM_MES, ANIO
"""
```

## Checklist de Verificación

Antes de instalar la aplicación:

- [ ] Tablas de facturación existen y tienen datos
- [ ] Tablas de Sellin/Forecast existen y tienen datos
- [ ] Tablas de catálogo existen
- [ ] Columnas necesarias están presentes:
  - [ ] EAN (o equivalente)
  - [ ] Descripción de producto
  - [ ] Fecha de documento
  - [ ] Cantidad
  - [ ] Filtros (REBATE, ESTADO, etc.)
- [ ] Permisos SELECT en todas las tablas
- [ ] Warehouse disponible y con permisos
- [ ] TABLAS_CONFIG editado con nombres correctos
- [ ] Queries SQL editadas si columnas tienen nombres diferentes

---

**Tip**: Ejecuta este script completo en un Snowflake Worksheet antes de instalar la aplicación para asegurar que todo esté configurado correctamente.
