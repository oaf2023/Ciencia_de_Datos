# Comparativa de Facturación

Aplicación Streamlit para comparar datos de facturación entre SQL Server y Snowflake.

## Descripción

Esta aplicación compara cantidades vendidas por producto entre tres fuentes de datos:

1. **SQL Server**: Datos directos de los servidores SQL (tablas `movGC_vtDocumentoVtaDet`)
2. **Snowflake ERP**: Datos procesados y almacenados en Snowflake (tablas `FACTURACION_xxx`)
3. **Snowflake Sellin**: Datos entregados por las sucursales (tablas `Base_Sellin_Fcst_xxx`)

## Países Soportados

- Chile
- Perú
- Colombia
- Ecuador

## Instalación

1. Instalar dependencias:
```powershell
pip install -r requirements.txt
```

2. Configurar archivo `.env` con credenciales de Snowflake.

## Uso

### Desde PowerShell:
```powershell
.\run_app.ps1
```

### Desde Python:
```powershell
streamlit run app.py
```

## Estructura de Archivos

```
Comparativa/
├── app.py                    # Aplicación Streamlit principal
├── config.py                 # Configuración de conexiones
├── data_extractor.py         # Extracción de datos
├── requirements.txt          # Dependencias
├── .env                      # Credenciales (NO SUBIR A GIT)
├── run_app.ps1              # Script de inicio
└── resultados/              # Carpeta de salida (generada automáticamente)
```

## Funcionalidades

### Comparación por País
- Vista separada por país en pestañas
- Métricas totales por fuente de datos
- Tabla detallada con diferencias por producto

### Filtros
- Búsqueda por EAN o Descripción
- Mostrar solo productos con diferencias

### Exportación
- Descarga de CSV por país
- Resumen consolidado de todos los países
- Archivos guardados automáticamente en `resultados/`

## Columnas de Diferencia

- **Dif SQL-ERP**: Diferencia entre SQL Server y Snowflake ERP
- **Dif SQL-Sellin**: Diferencia entre SQL Server y Snowflake Sellin  
- **Dif ERP-Sellin**: Diferencia entre Snowflake ERP y Snowflake Sellin

## Notas Técnicas

### Mapeo de Productos
- SQL Server usa `COD_ATLAS` (dProductoVta)
- Se mapea a `EAN` usando la tabla `CATALOGO_PRODUCTO` de Snowflake
- Solo se comparan productos con EAN válido

### Filtros de Datos
- SQL Server: Solo documentos con `cTipoDocumento = 'FT'`
- Snowflake: Todos los registros en el rango de fechas

### Agregación
- Datos agregados por: EAN, MES, AÑO
- Suma de cantidades por cada combinación

## Troubleshooting

### Error de conexión a SQL Server
- Verificar que el driver ODBC 18 esté instalado
- Revisar credenciales en `config.py`
- Verificar conectividad de red a los servidores

### Error de conexión a Snowflake
- Verificar credenciales en archivo `.env`
- Confirmar permisos en las tablas requeridas

### Datos faltantes
- Verificar que existan registros en el rango de fechas seleccionado
- Confirmar que los productos tengan EAN en el catálogo

## Versión
1.0 - Versión inicial
