# Normalización de Nombres de Campos y Tablas Snowflake

**Versión:** 1.1.0  
**Fecha:** 2025-12-05  
**Modificación:** Normalización completa de nombres según estándares Snowflake

---

## Resumen de Mejora

Se agregó normalización automática de nombres de campos y tablas en `paso_por_normas.py` para garantizar que **TODOS** los nombres en Snowflake cumplan estándares corporativos:

✅ **Mayúsculas** - Todos los nombres en UPPERCASE  
✅ **Sin acentos** - á→a, é→e, í→i, ó→o, ú→u  
✅ **Sin ñ** - ñ→n, Ñ→N  
✅ **Sin puntos** - Eliminados completamente  
✅ **Sin espacios** - Reemplazados por guiones bajos `_`  
✅ **Sin caracteres especiales** - Solo alfanuméricos y `_`

---

## Función Agregada

### `normalizar_nombre_campo(nombre: str) -> str`

```python
def normalizar_nombre_campo(nombre: str) -> str:
    """
    Normaliza un nombre de campo según estándares:
    - Elimina acentos (á→a, é→e, í→i, ó→o, ú→u, ñ→n)
    - Elimina puntos, comas, espacios
    - Convierte a mayúsculas
    - Reemplaza espacios por guiones bajos
    - Elimina caracteres especiales
    
    Ejemplo: "Precio Total Func." → "PRECIO_TOTAL_FUNC"
    """
```

**Ubicación:** `pasajesnowflake/paso_por_normas.py`, líneas ~135-165

---

## Transformaciones Aplicadas

### Ejemplos de Columnas

| Original | Normalizado | Reglas Aplicadas |
|----------|-------------|------------------|
| Precio Total Func. | PRECIO_TOTAL_FUNC | Mayúsculas + eliminar punto |
| Código | CODIGO | Eliminar acento |
| Año | ANO | Eliminar tilde |
| Región | REGION | Eliminar acento |
| Nombre Compañía | NOMBRE_COMPANIA | Eliminar ñ + espacio→_ |
| Dirección | DIRECCION | Eliminar acento |
| Razón Social | RAZON_SOCIAL | Eliminar acento + espacio→_ |

### Ejemplos de Tablas

| Original | Normalizado |
|----------|-------------|
| facGC_VtClienteProducto | STG_FACGC_VTCLIENTEPRODUCTO |
| dim_Cliente_Año_2024 | STG_DIM_CLIENTE_ANO_2024 |
| fact_Ventas_Región | STG_FACT_VENTAS_REGION |

---

## Validación de Archivos CSV

### Script de Validación

**Archivo:** `validar_csv_normalizados.py`

```powershell
python validar_csv_normalizados.py
```

**Salida:**

```
✅ facturacion_chile_normalizado.csv
   Columnas: 32
   ✅ Todos los headers cumplen normalización

✅ facturacion_colombia_normalizado.csv
   Columnas: 32
   ✅ Todos los headers cumplen normalización

✅ facturacion_ecuador_normalizado.csv
   Columnas: 32
   ✅ Todos los headers cumplen normalización

✅ facturacion_peru_normalizado.csv
   Columnas: 32
   ✅ Todos los headers cumplen normalización
```

---

## Integración con paso_por_normas.py

### Flujo de Normalización

1. **Lectura CSV:**
   - Los headers normalizados se leen directamente del CSV
   - Ejemplo: `PRECIO_TOTAL_FUNC`, `FECHA_DOCUMENTO`

2. **Aplicación de nomenclatura:**
   - `normalizar_nombre_campo()` ya aplicado en CSV
   - `aplicar_nomenclatura_columna()` añade prefijos según tipo:
     - `FECHA_DOCUMENTO` → `FEC_FECHA_DOCUMENTO`
     - `PRECIO_TOTAL_FUNC` → `MONTO_PRECIO_TOTAL_FUNC`
     - `CODIGO` → `ID_CODIGO`

3. **Creación tabla Snowflake:**
   - DDL con nombres completamente normalizados
   - Metadata agregada: `ID_LOAD_EXECUTION`, `FEC_LOAD_TIMESTAMP`, `DESC_SOURCE_FILE`

### Ejemplo de DDL Generado

```sql
CREATE TABLE IF NOT EXISTS STG_FACTURACION_CHILE_DLY (
    ID_CODIGO VARCHAR(255),
    MONTO_PRECIO_TOTAL_FUNC DECIMAL(18,2),
    FEC_FECHA_DOCUMENTO DATE,
    DESC_NOMBRE_PRODUCTO VARCHAR(500),
    NUM_CANTIDAD INTEGER,
    -- ... resto de columnas
    ID_LOAD_EXECUTION VARCHAR(36),
    FEC_LOAD_TIMESTAMP TIMESTAMP_NTZ,
    DESC_SOURCE_FILE VARCHAR(500)
);
```

---

## Compatibilidad con Archivos Existentes

### Opción 1: Usar archivos normalizados

```powershell
# Usar archivos ya normalizados de la carpeta normalizar/
$env:CSV_SOURCE_DIR = "C:\Ciencia de Datos\normalizar"
python paso_por_normas.py
```

**Ventaja:** Headers ya cumplen normalización (REBATE, PRECIO_TOTAL_FUNC, etc.)

### Opción 2: Normalizar archivos originales

Si necesitas procesar archivos con nombres originales (con acentos/puntos):

```powershell
# La función normalizar_nombre_campo se aplicará automáticamente
$env:CSV_SOURCE_DIR = "C:\Ciencia de Datos\pasajesnowflake"
python paso_por_normas.py
```

**Comportamiento:**
- "Precio Total Func." → se normaliza a "PRECIO_TOTAL_FUNC"
- "Año" → se normaliza a "ANO"
- "Región" → se normaliza a "REGION"

---

## Pruebas Realizadas

### Test de Normalización

**Archivo:** `test_normalizacion_campos.py`

```powershell
python test_normalizacion_campos.py
```

**Casos probados:** 43 transformaciones

```
Año                  → ANO
Región               → REGION
Descripción          → DESCRIPCION
Código Único         → CODIGO_UNICO
Nombre Compañía      → NOMBRE_COMPANIA
Razón Social         → RAZON_SOCIAL
Dirección Principal  → DIRECCION_PRINCIPAL
País de Origen       → PAIS_DE_ORIGEN
```

### Validación de Archivos CSV

✅ 4 archivos validados (25.1M filas)  
✅ 32 columnas por archivo  
✅ 100% headers en mayúsculas  
✅ 0 headers con puntos  
✅ 0 headers con espacios  
✅ 0 headers con acentos/ñ

---

## Configuración

### Variables de Entorno

```powershell
# Activar normalización completa (por defecto: true)
$env:APPLY_UPPERCASE = "true"

# Prefijo de tablas (STG, TBL, DIM, FACT)
$env:TABLA_PREFIJO = "STG"

# Sufijo de tablas (_HIST, _DLY, _MNTH)
$env:TABLA_SUFIJO = "_DLY"

# Agregar columnas de metadata
$env:ADD_METADATA_COLS = "true"
```

### Desactivar Normalización (no recomendado)

```powershell
# Conservar nombres en minúsculas
$env:APPLY_UPPERCASE = "false"
```

---

## Reglas de Prefijos por Tipo de Columna

La normalización se combina con prefijos semánticos:

| Tipo de Dato | Prefijo | Ejemplo Original | Normalizado | Con Prefijo |
|--------------|---------|------------------|-------------|-------------|
| Identificador | ID_ | codigo | CODIGO | ID_CODIGO |
| Fecha | FEC_ | fecha_documento | FECHA_DOCUMENTO | FEC_FECHA_DOCUMENTO |
| Monto | MONTO_ | precio_total | PRECIO_TOTAL | MONTO_PRECIO_TOTAL |
| Cantidad | NUM_ | cantidad | CANTIDAD | NUM_CANTIDAD |
| Indicador | IND_ | estado_anulado | ESTADO_ANULADO | IND_ESTADO_ANULADO |
| Descripción | DESC_ | nombre_producto | NOMBRE_PRODUCTO | DESC_NOMBRE_PRODUCTO |

**Detección automática** basada en palabras clave en el nombre del campo.

---

## Beneficios

### 1. Cumplimiento de Estándares

✅ **Snowflake:** Compatible con convenciones uppercase  
✅ **SQL:** Nombres sin caracteres especiales  
✅ **Internacional:** Sin dependencias de acentos/ñ

### 2. Consistencia

✅ **Mismo formato** en todos los objetos (tablas, columnas, vistas)  
✅ **Predecible** - fácil de generar nombres programáticamente  
✅ **Auditable** - logs muestran transformaciones aplicadas

### 3. Mantenibilidad

✅ **Queries SQL limpios** - sin comillas dobles `"Año"`  
✅ **Join simplificados** - nombres consistentes entre tablas  
✅ **Documentación clara** - sin ambigüedades de encoding

---

## Troubleshooting

### Problema: "Nombres no se normalizan"

**Solución:** Verificar `APPLY_UPPERCASE=true`

```powershell
$env:APPLY_UPPERCASE = "true"
python paso_por_normas.py
```

### Problema: "Acentos no se eliminan"

**Solución:** La función `normalizar_nombre_campo()` usa `unicodedata.normalize('NFKD')` para eliminar acentos. Verificar encoding del CSV:

```powershell
# Verificar encoding
Get-Content .\archivo.csv -Encoding UTF8 | Select-Object -First 1
```

### Problema: "Ñ no se convierte a N"

**Solución:** Reemplazo explícito implementado:

```python
sin_acentos = sin_acentos.replace('ñ', 'n').replace('Ñ', 'N')
```

---

## Próximos Pasos

### 1. Validar DDL en Dry-Run

```powershell
$env:DRY_RUN = "true"
$env:CSV_SOURCE_DIR = "C:\Ciencia de Datos\normalizar"
python paso_por_normas.py
```

**Verificar:**
- Nombres de tablas: `STG_FACTURACION_CHILE_DLY`
- Nombres de columnas: `ID_CODIGO`, `FEC_FECHA_DOCUMENTO`, `MONTO_PRECIO_TOTAL_FUNC`

### 2. Carga a Snowflake

```powershell
$env:DRY_RUN = "false"
python paso_por_normas.py
```

### 3. Validar en Snowflake

```sql
-- Ver tablas creadas
SHOW TABLES LIKE 'STG_%';

-- Ver estructura de tabla
DESCRIBE TABLE STG_FACTURACION_CHILE_DLY;

-- Verificar datos
SELECT * FROM STG_FACTURACION_CHILE_DLY LIMIT 10;
```

---

## Logs de Ejemplo

```
2025-12-05 17:30:15 INFO [aplicar_nomenclatura_columna] Normalizando: "Precio Total Func." → "PRECIO_TOTAL_FUNC"
2025-12-05 17:30:15 INFO [aplicar_nomenclatura_columna] Agregando prefijo: "PRECIO_TOTAL_FUNC" → "MONTO_PRECIO_TOTAL_FUNC"
2025-12-05 17:30:15 INFO [aplicar_nomenclatura_tabla] Normalizando tabla: "facturacion_chile" → "FACTURACION_CHILE"
2025-12-05 17:30:15 INFO [aplicar_nomenclatura_tabla] Agregando prefijo/sufijo: "FACTURACION_CHILE" → "STG_FACTURACION_CHILE_DLY"
```

---

## Conclusión

La normalización de nombres de campos y tablas está **completamente implementada** en `paso_por_normas.py`. Todos los nombres cumplirán automáticamente con:

- ✅ Mayúsculas
- ✅ Sin acentos
- ✅ Sin ñ
- ✅ Sin puntos
- ✅ Sin espacios (reemplazados por `_`)
- ✅ Prefijos semánticos según tipo de dato

**Estado:** Listo para carga a Snowflake con nomenclatura corporativa completa.
