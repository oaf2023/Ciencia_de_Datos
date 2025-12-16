# GUÍA DE INSTALACIÓN - Streamlit in Snowflake

## Requisitos Previos

1. **Cuenta de Snowflake** con permisos para:
   - Crear Streamlit apps
   - Acceder a las tablas de datos
   - Usar un warehouse

2. **Datos migrados a Snowflake**:
   - Tablas de facturación (SQL Server migrado)
   - Tablas ERP
   - Tablas Sellin/Forecast
   - Tabla de catálogo de productos

## Paso 1: Preparar los Archivos

1. Adapta `streamlit_app.py`:
   - Edita líneas 38-63: nombres de tablas
   - Edita queries SQL si tus columnas tienen nombres diferentes

2. Verifica `requirements.txt` (generalmente no requiere cambios)

## Paso 2: Crear Stage en Snowflake

```sql
-- Conectarse a Snowflake (Snowsight o SnowSQL)
USE DATABASE DEV_LND;
USE SCHEMA _ERP_CHI;
USE WAREHOUSE mi_warehouse;

-- Crear stage para la aplicación
CREATE STAGE IF NOT EXISTS streamlit_apps
  DIRECTORY = (ENABLE = TRUE);
```

## Paso 3: Subir Archivos al Stage

### Opción A: Desde Snowsight UI

1. En Snowsight, ir a **Data > Databases**
2. Navegar a tu database y schema
3. Clic en **Stages** > seleccionar `streamlit_apps`
4. Clic en **+ Files** > Upload
5. Subir `streamlit_app.py` y `requirements.txt`
6. Crear carpeta `comparativa_snowflake` y mover archivos ahí

### Opción B: Desde SnowSQL

```bash
# Conectar con SnowSQL
snowsql -a mi_cuenta -u mi_usuario

# Subir archivos
PUT file://C:/Ciencia_de_Datos/Comparativa_Snowflake/streamlit_app.py @streamlit_apps/comparativa_snowflake/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file://C:/Ciencia_de_Datos/Comparativa_Snowflake/requirements.txt @streamlit_apps/comparativa_snowflake/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
```

### Opción C: Desde PowerShell (Windows) con SnowSQL instalado

```powershell
# Navegar a la carpeta
cd "C:\Ciencia de Datos\Comparativa_Snowflake"

# Ejecutar SnowSQL
snowsql -a mi_cuenta -u mi_usuario -q "PUT file://streamlit_app.py @streamlit_apps/comparativa_snowflake/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;"
snowsql -a mi_cuenta -u mi_usuario -q "PUT file://requirements.txt @streamlit_apps/comparativa_snowflake/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;"
```

## Paso 4: Crear la Aplicación Streamlit

```sql
-- Crear la aplicación
CREATE STREAMLIT DEV_LND._ERP_CHI.COMPARATIVA_FACTURACION
    ROOT_LOCATION = '@streamlit_apps/comparativa_snowflake/'
    MAIN_FILE = 'streamlit_app.py'
    QUERY_WAREHOUSE = mi_warehouse
    COMMENT = 'Aplicación de comparación y verificación de datos de facturación v3.0.0';
```

## Paso 5: Otorgar Permisos

```sql
-- Otorgar permisos al rol que usará la app
GRANT USAGE ON STREAMLIT COMPARATIVA_FACTURACION TO ROLE mi_rol;

-- Asegurar permisos en las tablas
GRANT USAGE ON DATABASE DEV_LND TO ROLE mi_rol;
GRANT USAGE ON SCHEMA DEV_LND._ERP_CHI TO ROLE mi_rol;
GRANT USAGE ON SCHEMA DEV_LND._SQL_CHI TO ROLE mi_rol;
GRANT SELECT ON ALL TABLES IN SCHEMA DEV_LND._ERP_CHI TO ROLE mi_rol;
GRANT SELECT ON ALL TABLES IN SCHEMA DEV_LND._SQL_CHI TO ROLE mi_rol;

-- Permisos en warehouse
GRANT USAGE ON WAREHOUSE mi_warehouse TO ROLE mi_rol;
```

## Paso 6: Ejecutar la Aplicación

### Desde Snowsight UI:

1. En Snowsight, ir a **Projects > Streamlit**
2. Buscar `COMPARATIVA_FACTURACION`
3. Clic en el nombre de la aplicación
4. La aplicación se abrirá en una nueva pestaña

### Desde SQL:

```sql
-- Ver aplicaciones disponibles
SHOW STREAMLITS;

-- Obtener URL de la aplicación
DESC STREAMLIT COMPARATIVA_FACTURACION;
```

La URL será algo como:
```
https://app.snowflake.com/<account>/streamlit/COMPARATIVA_FACTURACION
```

## Paso 7: Prueba Inicial

1. **Seleccionar modo**: Comparación Facturación
2. **Fechas**: Últimos 7 días
3. **País**: Solo CHILE
4. **Activar**: "Mostrar logs detallados"
5. **Ejecutar**: Clic en botón

Si aparecen errores:
- Revisar nombres de tablas en `TABLAS_CONFIG`
- Verificar permisos en tablas
- Revisar logs detallados

## Actualización de la Aplicación

Para actualizar la aplicación después de cambios:

```sql
-- Opción 1: Reemplazar archivos en el stage
PUT file://streamlit_app.py @streamlit_apps/comparativa_snowflake/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

-- Opción 2: Recrear la aplicación
DROP STREAMLIT COMPARATIVA_FACTURACION;
CREATE STREAMLIT COMPARATIVA_FACTURACION
    ROOT_LOCATION = '@streamlit_apps/comparativa_snowflake/'
    MAIN_FILE = 'streamlit_app.py'
    QUERY_WAREHOUSE = mi_warehouse;
```

**Nota**: Después de actualizar archivos, recarga la página de la aplicación (Ctrl+F5).

## Troubleshooting

### Error: "Permission denied"
```sql
-- Verificar permisos del rol actual
SHOW GRANTS TO ROLE mi_rol;

-- Otorgar permisos faltantes
GRANT USAGE ON STREAMLIT COMPARATIVA_FACTURACION TO ROLE mi_rol;
```

### Error: "Table not found"
```sql
-- Verificar que las tablas existen
SHOW TABLES IN SCHEMA DEV_LND._ERP_CHI;
SHOW TABLES IN SCHEMA DEV_LND._SQL_CHI;

-- Ajustar TABLAS_CONFIG en streamlit_app.py
```

### Error: "Warehouse not available"
```sql
-- Verificar warehouse
SHOW WAREHOUSES;

-- Iniciar warehouse si está suspendido
ALTER WAREHOUSE mi_warehouse RESUME;
```

### La aplicación no refleja cambios
- Hacer hard refresh (Ctrl+Shift+R o Ctrl+F5)
- Verificar que los archivos se subieron correctamente:
  ```sql
  LIST @streamlit_apps/comparativa_snowflake/;
  ```
- Recrear la aplicación (DROP + CREATE)

## Configuración Recomendada

### Warehouse Size:
- **Desarrollo/Testing**: X-Small
- **Producción (1-2 países)**: Small
- **Producción (3-4 países)**: Medium

### Auto-suspend:
```sql
ALTER WAREHOUSE mi_warehouse SET 
    AUTO_SUSPEND = 60  -- 60 segundos de inactividad
    AUTO_RESUME = TRUE;
```

## Monitoreo

### Ver historial de ejecuciones:
```sql
-- Query history de la app
SELECT * 
FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
WHERE USER_NAME = 'COMPARATIVA_FACTURACION'
ORDER BY START_TIME DESC
LIMIT 100;
```

### Ver consumo de créditos:
```sql
-- Consumo por warehouse
SELECT * 
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE WAREHOUSE_NAME = 'mi_warehouse'
ORDER BY START_TIME DESC;
```

## Recursos Adicionales

- **Documentación Snowflake Streamlit**: https://docs.snowflake.com/en/developer-guide/streamlit/about-streamlit
- **Documentación aplicación original**: `C:\Ciencia de Datos\Comparativa\Comparativa.docx`
- **README técnico**: `README.md` en esta carpeta

---

**Versión**: 3.0.0-snowflake  
**Última actualización**: Diciembre 2025
