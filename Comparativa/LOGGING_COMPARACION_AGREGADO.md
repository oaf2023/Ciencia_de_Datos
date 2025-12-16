# Logging Completo Agregado a Comparación de Facturación

**Fecha:** 8 de diciembre de 2025  
**Versión:** data_extractor.py v2.0.0

## Cambios Realizados

### 1. Sistema de Logging en `data_extractor.py`

#### Funciones agregadas:
- `configurar_logging(log_file=None, verbose=True)`: Configura el sistema de logging con handlers para archivo y consola
- `log_msg(msg, level='INFO')`: Función helper para registrar mensajes con niveles INFO, WARNING, ERROR

#### Logging implementado en todas las funciones:

**`extraer_datos_sql_server()`:**
- Inicio de extracción con período
- Conexión exitosa a SQL Server
- Obtención de catálogo desde Snowflake
- Ejecución de query con conteo de registros
- Mapeo de productos (catálogo país, ERP, pseudo-EANs)
- Resumen final: registros totales, cantidad, productos únicos
- Gestión de errores con traceback completo

**`extraer_datos_snowflake_erp()`:**
- Inicio de extracción con período
- Conexión a Snowflake
- Ejecución de query ERP
- Resumen final: registros, cantidad total, productos únicos

**`extraer_datos_snowflake_sellin()`:**
- Inicio de extracción con período
- Conexión a Snowflake
- Filtro año/mes aplicado
- Ejecución de query Sellin
- Resumen final: registros, cantidad total, productos únicos

**`comparar_fuentes()`:**
- Banner de inicio con separador visual (80 caracteres)
- Período de comparación
- Normalización de pseudo-EANs (cuando aplica)
- **Resumen consolidado final:**
  - Registros totales en comparación
  - Productos únicos
  - Totales por fuente (SQL, ERP, Sellin)
  - Diferencias entre fuentes
  - Estadísticas de coincidencias (registros con dif=0)

### 2. Integración con Streamlit (`app.py`)

#### Cambios:
- Import de `configurar_logging` y `__version__` desde `data_extractor`
- Versión mostrada en sidebar: `"🔧 Verificador v2.1.0 | Comparador v2.0.0"`
- Configuración automática de logging al ejecutar comparación
- Opción de guardar log en archivo (checkbox "Guardar log en archivo")
- Visualización del log en expander al finalizar

#### Flujo de logging:
```python
if guardar_log:
    log_file = f"logs/comparacion_facturacion_{timestamp}.log"
    config_log_comparacion(log_file=log_file, verbose=False)
    # Log se guarda en archivo
else:
    config_log_comparacion(log_file=None, verbose=True)
    # Log solo en consola
```

### 3. Formato de Logs

#### Ejemplo de salida:

```
2025-12-08 14:30:15 - INFO - ================================================================================
2025-12-08 14:30:15 - INFO - COMPARACIÓN FACTURACIÓN - CHILE
2025-12-08 14:30:15 - INFO - ================================================================================
2025-12-08 14:30:15 - INFO - Fecha inicio: 2025-10-01
2025-12-08 14:30:15 - INFO - Fecha fin: 2025-10-31
2025-12-08 14:30:15 - INFO - 

2025-12-08 14:30:15 - INFO - [SNOWFLAKE ERP - CHILE] Iniciando extracción...
2025-12-08 14:30:15 - INFO -   Período: 2025-10-01 a 2025-10-31
2025-12-08 14:30:15 - INFO -   Conectando a Snowflake...
2025-12-08 14:30:16 - INFO -   ✓ Conexión establecida
2025-12-08 14:30:16 - INFO -   Ejecutando query ERP...
2025-12-08 14:30:18 - INFO -   ✓ Finalizado Snowflake ERP: 4,679 registros
2025-12-08 14:30:18 - INFO -   Total cantidad: 712,372
2025-12-08 14:30:18 - INFO -   Productos únicos (EAN): 172

2025-12-08 14:30:18 - INFO - [SQL SERVER - CHILE] Iniciando extracción...
2025-12-08 14:30:18 - INFO -   Período: 2025-10-01 a 2025-10-31
2025-12-08 14:30:18 - INFO -   Conectando a SQL Server...
2025-12-08 14:30:19 - INFO -   ✓ Conexión establecida
2025-12-08 14:30:19 - INFO -   Obteniendo catálogo de productos desde Snowflake...
2025-12-08 14:30:20 - INFO -   Ejecutando query de facturación...
2025-12-08 14:30:25 - INFO -   ✓ Extraídos 4,679 registros antes de mapeo EAN
2025-12-08 14:30:25 - INFO -   Productos únicos: 172
2025-12-08 14:30:25 - INFO -   Total cantidad: 712,372
2025-12-08 14:30:25 - INFO -   Mapeando por DESCRIPCION (catálogo país: 180 productos)
2025-12-08 14:30:25 - INFO -     ✓ Mapeados con catálogo país: 4,679 (100.0%)
2025-12-08 14:30:25 - INFO -   ✓ Finalizado SQL Server: 4,679 registros
2025-12-08 14:30:25 - INFO -   Total cantidad: 712,372
2025-12-08 14:30:25 - INFO -   Productos únicos (EAN): 172

2025-12-08 14:30:25 - INFO - [SNOWFLAKE SELLIN - CHILE] Iniciando extracción...
2025-12-08 14:30:25 - INFO -   Período: 2025-10-01 a 2025-10-31
2025-12-08 14:30:25 - INFO -   Conectando a Snowflake...
2025-12-08 14:30:26 - INFO -   ✓ Conexión establecida
2025-12-08 14:30:26 - INFO -   Filtro: Año 2025 Mes 10 hasta Año 2025 Mes 10
2025-12-08 14:30:26 - INFO -   Ejecutando query Sellin...
2025-12-08 14:30:28 - INFO -   ✓ Finalizado Snowflake Sellin: 4,234 registros
2025-12-08 14:30:28 - INFO -   Total cantidad: 658,900
2025-12-08 14:30:28 - INFO -   Productos únicos (EAN): 165

2025-12-08 14:30:28 - INFO - ================================================================================
2025-12-08 14:30:28 - INFO - RESUMEN COMPARACIÓN - CHILE
2025-12-08 14:30:28 - INFO - ================================================================================
2025-12-08 14:30:28 - INFO - Registros totales en comparación: 4,850
2025-12-08 14:30:28 - INFO - Productos únicos (EAN): 178
2025-12-08 14:30:28 - INFO - 
2025-12-08 14:30:28 - INFO - TOTALES POR FUENTE:
2025-12-08 14:30:28 - INFO -   SQL Server:              712,372
2025-12-08 14:30:28 - INFO -   Snowflake ERP:           712,372
2025-12-08 14:30:28 - INFO -   Snowflake Sellin:        658,900
2025-12-08 14:30:28 - INFO - 
2025-12-08 14:30:28 - INFO - DIFERENCIAS:
2025-12-08 14:30:28 - INFO -   SQL vs ERP:                    0
2025-12-08 14:30:28 - INFO -   SQL vs Sellin:            53,472
2025-12-08 14:30:28 - INFO -   ERP vs Sellin:            53,472
2025-12-08 14:30:28 - INFO - 
2025-12-08 14:30:28 - INFO - COINCIDENCIAS (registros con diferencia = 0):
2025-12-08 14:30:28 - INFO -   SQL vs ERP:       4,679 (96.5%)
2025-12-08 14:30:28 - INFO -   SQL vs Sellin:    3,120 (64.3%)
2025-12-08 14:30:28 - INFO -   ERP vs Sellin:    3,120 (64.3%)
2025-12-08 14:30:28 - INFO - ================================================================================
```

### 4. Archivos de Log Generados

**Ubicación:** `logs/`  
**Formato:** `comparacion_facturacion_YYYYMMDD_HHMMSS.log`  
**Ejemplo:** `comparacion_facturacion_20251208_143015.log`

### 5. Beneficios del Logging

✅ **Trazabilidad completa**: Cada paso del proceso queda registrado  
✅ **Debugging facilitado**: Errores con traceback completo  
✅ **Métricas detalladas**: Conteos, porcentajes, totales por etapa  
✅ **Auditoría**: Historial de ejecuciones para análisis  
✅ **Performance**: Timestamps permiten identificar cuellos de botella  
✅ **Transparencia**: Visualización del proceso en tiempo real  

### 6. Compatibilidad

- ✅ Compatible con modo Verificación ERP (logging ya existente)
- ✅ Sin cambios en la lógica de negocio
- ✅ Backward compatible (puede ejecutarse sin logging si no se configura)
- ✅ Formato de salida idéntico al modo Verificación

## Próximos Pasos Recomendados

1. ✅ Ejecutar limpieza de caché: `.\run_app_clean.ps1`
2. ✅ Probar comparación con logging activado
3. ⏸️ Validar logs generados
4. ⏸️ Ajustar niveles de log si es necesario
5. ⏸️ Agregar rotación de logs (opcional)

## Versiones

- **data_extractor.py**: v2.0.0 (logging agregado)
- **verificar_erp_snowflake.py**: v2.1.0 (query Sellin corregida)
- **app.py**: Actualizado para soportar logging en ambos modos
