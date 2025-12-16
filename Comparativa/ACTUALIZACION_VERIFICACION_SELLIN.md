# Actualización Verificación ERP - Comparación con Sellin

**Fecha:** 8 de diciembre de 2025  
**Versión:** 2.1  
**Estado:** ✅ Completado

---

## 📋 Resumen de Cambios

Se ha agregado la comparación con las tablas **Base_Sellin_Fcst_xxx** en el modo de Verificación ERP, permitiendo una **comparación triple** entre SQL Server, Snowflake ERP y Snowflake Sellin.

---

## 🎯 Objetivo

Incluir la verificación de datos Sellin (datos de sucursales) en el proceso de validación de integridad ERP, permitiendo detectar diferencias entre:

1. **SQL Server** → **Snowflake ERP**
2. **SQL Server** → **Snowflake Sellin**  
3. **Snowflake ERP** → **Snowflake Sellin**

---

## 🔧 Cambios Técnicos

### 1. Archivo: `verificar_erp_snowflake.py`

#### Función `verificar_pais()` - Modificaciones

**Antes (solo verificaba ERP):**
```python
# Query count en Snowflake
query_count = f"""
SELECT COUNT(*) as total
FROM "DEV_LND"."{config_snow['erp_schema']}"."{config_snow['erp_table']}"
WHERE FEC_FECHA_DOCUMENTO >= '{fecha_inicio}'
AND FEC_FECHA_DOCUMENTO <= '{fecha_fin}'
"""

count_snow = 0
# ... solo una verificación
```

**Ahora (verifica ERP + Sellin):**
```python
# [5] Verificar Snowflake ERP
query_count_erp = f"""
SELECT COUNT(*) as total
FROM "DEV_LND"."{config_snow['erp_schema']}"."{config_snow['erp_table']}"
WHERE FEC_FECHA_DOCUMENTO >= '{fecha_inicio}'
AND FEC_FECHA_DOCUMENTO <= '{fecha_fin}'
"""
count_snow_erp = 0

# [7] Verificar Snowflake Sellin  
query_count_sellin = f"""
SELECT COUNT(*) as total
FROM "DEV_LND"."{config_snow['forecast_schema']}"."{config_snow['forecast_table']}"
WHERE FECHA >= '{fecha_inicio}'
AND FECHA <= '{fecha_fin}'
"""
count_snow_sellin = 0
```

#### Estructura de retorno actualizada

**Antes:**
```python
return {
    'pais': pais,
    'sql_registros': len(df_sql),
    'snow_registros': count_snow,
    'diferencia': len(df_sql) - count_snow,
    'exito': True
}
```

**Ahora:**
```python
return {
    'pais': pais,
    'sql_registros': len(df_sql),
    'snow_erp_registros': count_snow_erp,
    'snow_sellin_registros': count_snow_sellin,
    'diferencia_sql_erp': len(df_sql) - count_snow_erp,
    'diferencia_sql_sellin': len(df_sql) - count_snow_sellin,
    'diferencia_erp_sellin': count_snow_erp - count_snow_sellin,
    'exito': True
}
```

#### Logs actualizados

**Nuevos pasos en logging:**

- `[5] Verificando datos en Snowflake ERP...`
  - Total registros en Snowflake ERP
  - Diferencia SQL-ERP
  - Estructura tabla Snowflake ERP

- `[7] Verificando datos en Snowflake Sellin...`
  - Total registros en Snowflake Sellin
  - Diferencia SQL-Sellin
  - Estructura tabla Snowflake Sellin

- `[9] RESUMEN {pais}:`
  ```
  ✓ SQL Server: X,XXX registros
  ✓ Snowflake ERP: X,XXX registros
  ✓ Snowflake Sellin: X,XXX registros
  ✓ Diferencia SQL-ERP: ±XXX
  ✓ Diferencia SQL-Sellin: ±XXX
  ✓ Diferencia ERP-Sellin: ±XXX
  ✓ Match SQL-ERP: SI/NO
  ✓ Match SQL-Sellin: SI/NO
  ```

---

### 2. Archivo: `app.py` - UI Streamlit

#### Tabla de resultados expandida

**Antes (3 columnas):**
```python
'País', 'SQL Server', 'Snowflake', 'Diferencia', 'Match', 'Estado'
```

**Ahora (8 columnas):**
```python
'País', 
'SQL Server', 
'Snowflake ERP', 
'Snowflake Sellin',
'Dif SQL-ERP',
'Dif SQL-Sellin',
'Match SQL-ERP',
'Match SQL-Sellin',
'Estado'
```

#### Métricas generales ampliadas

**Antes (4 métricas):**
- Total SQL Server
- Total Snowflake
- Diferencia Total
- Países con Match

**Ahora (6 métricas):**
- Total SQL Server
- Total Snowflake ERP
- Total Snowflake Sellin
- Dif SQL-ERP
- Dif SQL-Sellin
- Países Match 100% (ambos matches)

#### Detalles por país mejorados

**Primera fila - Fuentes de datos:**
```
📊 SQL Server          📦 Snowflake ERP          📈 Snowflake Sellin
   X,XXX registros         X,XXX registros           X,XXX registros
   (delta vs SQL)          (delta vs SQL)
```

**Segunda fila - Diferencias:**
```
Dif SQL-ERP    Dif SQL-Sellin    Dif ERP-Sellin    Columnas SQL
```

**Estados de match:**
```
✅ Match perfecto SQL-ERP          ✅ Match perfecto SQL-Sellin
⚠️ Diferencias SQL-ERP detectadas  ⚠️ Diferencias SQL-Sellin detectadas
```

---

## 📊 Ejemplo de Salida

### Log de verificación

```
[5] Verificando datos en Snowflake ERP...
    ✓ Snowflake ERP conectado
    Total registros en Snowflake ERP: 4,679
    Diferencia SQL-ERP: 0

[6] Estructura tabla Snowflake ERP (32 columnas):
     1. REBATE                         | VARCHAR(16777216)
     2. ESTADO_DOCUMENTO               | VARCHAR(16777216)
     ...

[7] Verificando datos en Snowflake Sellin...
    ✓ Snowflake Sellin conectado
    Total registros en Snowflake Sellin: 4,234
    Diferencia SQL-Sellin: -445

[8] Estructura tabla Snowflake Sellin (15 columnas):
     1. FECHA                          | DATE
     2. EAN                            | VARCHAR(16777216)
     ...

[9] RESUMEN CHILE:
    ✓ SQL Server: 4,679 registros
    ✓ Snowflake ERP: 4,679 registros
    ✓ Snowflake Sellin: 4,234 registros
    ✓ Diferencia SQL-ERP: 0
    ✓ Diferencia SQL-Sellin: -445
    ✓ Diferencia ERP-Sellin: -445
    ✓ Match SQL-ERP: SI
    ✓ Match SQL-Sellin: NO
```

### Tabla Streamlit

| País     | SQL Server | Snowflake ERP | Snowflake Sellin | Dif SQL-ERP | Dif SQL-Sellin | Match SQL-ERP | Match SQL-Sellin | Estado |
|----------|------------|---------------|------------------|-------------|----------------|---------------|------------------|--------|
| CHILE    | 4,679      | 4,679         | 4,234            | 0           | -445           | ✓ SI          | ✗ NO             | ✅ OK  |
| PERU     | 7,959      | 9,155         | 7,200            | -1,196      | -759           | ✗ NO          | ✗ NO             | ✅ OK  |

---

## 🗂️ Tablas Sellin por País

### Configuración en `config.py`

```python
SNOWFLAKE_CONFIG = {
    'CHILE': {
        'forecast_table': 'Base_Sellin_Fcst_Chile',
        'forecast_schema': '_SQL_CHI',
        ...
    },
    'PERU': {
        'forecast_table': 'Base_Sellin_Fcst_Peru',
        'forecast_schema': '_SQL_CHI',
        ...
    },
    'ECUADOR': {
        'forecast_table': 'Base_Sellin_Fcst_Ecuador',
        'forecast_schema': '_SQL_CHI',
        ...
    },
    'COLOMBIA': {
        'forecast_table': 'Base_Sellin_Fcst_Colombia',
        'forecast_schema': '_SQL_CHI',
        ...
    }
}
```

### Columnas principales tablas Sellin

- `FECHA`: Fecha del registro (usado para filtro temporal)
- `EAN`: Código de producto
- `CANTIDAD`: Cantidad vendida
- `CLIENTE`: Cliente/sucursal
- Otras columnas específicas por país

---

## 📝 Uso Actualizado

### Desde Línea de Comandos

```powershell
cd "c:\Ciencia de Datos\Comparativa"
python verificar_erp_snowflake.py 2024-12-01 2024-12-07 CHILE
```

**Salida esperada:**
- Logs con 3 fuentes de datos
- Archivo log en `logs/verificacion_erp_YYYYMMDD_HHMMSS.log`

### Desde Streamlit

1. Abrir aplicación: http://localhost:8504
2. Seleccionar modo "🔍 Verificación ERP"
3. Configurar fechas y países
4. Activar "Guardar log en archivo" ✅
5. Click "🔍 Ejecutar Verificación"
6. Revisar:
   - Tabla con 8 columnas
   - 6 métricas generales
   - Tabs por país con 3 fuentes comparadas
   - Estados de match separados (SQL-ERP, SQL-Sellin)

---

## ✅ Validación

### Verificar funcionamiento

1. **Ejecutar script CLI:**
   ```powershell
   python verificar_erp_snowflake.py 2025-10-01 2025-10-31 CHILE
   ```
   
2. **Revisar log generado:**
   - Buscar `[7] Verificando datos en Snowflake Sellin...`
   - Verificar `[9] RESUMEN` incluye 3 fuentes

3. **Ejecutar Streamlit:**
   - Modo Verificación ERP
   - Verificar tabla tiene columnas ERP y Sellin
   - Confirmar métricas generales muestran 6 valores
   - Revisar tabs país muestran 3 cajas métricas

---

## 🔍 Casos de Uso

### Detectar diferencias entre fuentes

**Escenario 1: Match perfecto SQL-ERP pero diferencias Sellin**
- SQL Server: 4,679
- Snowflake ERP: 4,679 ✅
- Snowflake Sellin: 4,234 ⚠️

**Interpretación:** Datos ERP correctos, pero Sellin tiene datos faltantes o diferentes.

**Escenario 2: Diferencias en todas las fuentes**
- SQL Server: 7,959
- Snowflake ERP: 9,155 ⚠️
- Snowflake Sellin: 7,200 ⚠️

**Interpretación:** Inconsistencias generales, requiere investigación profunda.

**Escenario 3: Match triple perfecto**
- SQL Server: 4,679
- Snowflake ERP: 4,679 ✅
- Snowflake Sellin: 4,679 ✅

**Interpretación:** Integridad de datos completa en todas las fuentes.

---

## 📊 Métricas de Calidad

### Por país

- **Diferencia SQL-ERP**: Indica problemas en pasaje/procesamiento ERP
- **Diferencia SQL-Sellin**: Indica diferencias entre registros ERP y datos sucursales
- **Diferencia ERP-Sellin**: Calcula directamente discrepancia entre Snowflake ERP y Sellin

### Consolidado

- **Total diferencias**: Suma absoluta de todas las diferencias
- **Países Match 100%**: Cuenta países con ambos matches (SQL-ERP y SQL-Sellin)
- **Tasa de integridad**: `(Países Match 100% / Total Países) * 100%`

---

## 🚀 Próximos Pasos Sugeridos

1. **Análisis de causas raíz** para diferencias detectadas
2. **Alertas automáticas** cuando diferencias > umbral definido
3. **Dashboard histórico** con evolución de diferencias por período
4. **Drill-down por producto** para identificar productos problemáticos
5. **Reconciliación automática** para casos específicos

---

## 📁 Archivos Modificados

### `verificar_erp_snowflake.py` (613 líneas)
- ✅ Función `verificar_pais()` actualizada
- ✅ Retorno con 6 campos de diferencias
- ✅ Logs expandidos (pasos 5-9)

### `app.py` (563 líneas)
- ✅ Tabla resultados con 8 columnas
- ✅ Métricas generales ampliadas a 6
- ✅ Detalles por país con 3 fuentes
- ✅ Estados de match separados

### `config.py` (sin cambios)
- Configuración Sellin ya existía previamente

---

## 🎉 Resumen

La actualización agrega **comparación triple** en el modo Verificación ERP:

- **SQL Server** (fuente de verdad)
- **Snowflake ERP** (datos procesados)
- **Snowflake Sellin** (datos sucursales)

Esto permite detectar inconsistencias en múltiples niveles y facilita la reconciliación de datos entre diferentes sistemas.

---

**Última actualización:** 8 de diciembre de 2025 - 13:50
