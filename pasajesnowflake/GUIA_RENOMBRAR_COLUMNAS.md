# Renombre de Columnas en Snowflake - Guía de Uso

## Script: `renombrar_columnas_snowflake.py`

**Propósito:** Renombrar columnas existentes en tablas Snowflake aplicando normalización estándar (mayúsculas, sin acentos, sin puntos, sin ñ, sin espacios).

---

## Configuración Inicial

### 1. Variables de Entorno (.env)

```bash
SNOWFLAKE_ACCOUNT=tu_cuenta
SNOWFLAKE_USER=tu_usuario
SNOWFLAKE_PASSWORD=tu_password
SNOWFLAKE_WAREHOUSE=tu_warehouse
SNOWFLAKE_ROLE=tu_role  # Opcional
```

### 2. Instalación de Dependencias

```powershell
pip install snowflake-connector-python python-dotenv
```

---

## Uso Básico

### Sintaxis

```powershell
python renombrar_columnas_snowflake.py --database <DB> --schema <SCHEMA> [opciones]
```

### Parámetros

| Parámetro | Requerido | Descripción | Ejemplo |
|-----------|-----------|-------------|---------|
| `--database` | ✅ | Base de datos Snowflake | `DEV_LND` |
| `--schema` | ✅ | Schema dentro de la BD | `ERP_CHI` |
| `--table` | ❌ | Tabla específica (opcional) | `FACTURACION_CHILE` |
| `--dry-run` | ❌ | Solo genera DDL sin ejecutar | (flag) |
| `--no-prefijos` | ❌ | No aplicar prefijos semánticos | (flag) |
| `--output-dir` | ❌ | Directorio para reportes | `./reportes` |

---

## Ejemplos de Uso

### 1. Dry-Run en Todo el Schema (RECOMENDADO PRIMERO)

```powershell
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --dry-run
```

**Resultado:**
- ✅ Genera reporte CSV con transformaciones
- ✅ Genera script SQL con todos los ALTER TABLE
- ❌ NO ejecuta nada en Snowflake

**Archivos generados:**
- `transformaciones_columnas_20251205_183045.csv`
- `renombrar_columnas_DEV_LND_ERP_CHI_20251205_183045.sql`

### 2. Dry-Run en Tabla Específica

```powershell
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --table FACTURACION_CHILE `
    --dry-run
```

### 3. Ejecución Real en Tabla Específica (CUIDADO)

```powershell
# ADVERTENCIA: Esto modificará la tabla en Snowflake
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --table FACTURACION_CHILE
```

**Confirmación antes de ejecutar:**
- Revisar script DDL generado en dry-run
- Validar transformaciones en reporte CSV
- Tener backup de la tabla

### 4. Sin Prefijos Semánticos (Solo Normalización)

```powershell
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --no-prefijos `
    --dry-run
```

**Diferencia:**
- ❌ Sin prefijos: `codigo` → `CODIGO`
- ✅ Con prefijos (default): `codigo` → `ID_CODIGO`

### 5. Especificar Directorio de Salida

```powershell
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --output-dir "C:\Ciencia de Datos\reportes_snowflake" `
    --dry-run
```

---

## Transformaciones Aplicadas

### Normalización Base

| Original | Normalizado | Regla |
|----------|-------------|-------|
| Precio Total Func. | PRECIO_TOTAL_FUNC | Sin punto, mayúsculas, espacio→_ |
| Código | CODIGO | Sin acento |
| Año | ANO | Sin tilde |
| Región | REGION | Sin acento |
| Nombre Compañía | NOMBRE_COMPANIA | Sin ñ |

### Prefijos Semánticos (Por Defecto)

| Normalizado | Con Prefijo | Tipo Inferido |
|-------------|-------------|---------------|
| CODIGO | ID_CODIGO | Identificador |
| FECHA_DOCUMENTO | FEC_FECHA_DOCUMENTO | Fecha |
| PRECIO_TOTAL_FUNC | MONTO_PRECIO_TOTAL_FUNC | Monto |
| CANTIDAD | NUM_CANTIDAD | Número |
| ESTADO_ANULADO | IND_ESTADO_ANULADO | Indicador |
| NOMBRE_PRODUCTO | DESC_NOMBRE_PRODUCTO | Descripción |

### Detección Automática de Prefijos

El script detecta el prefijo adecuado basándose en:
1. **Tipo de dato Snowflake:** DATE→FEC_, BOOLEAN→IND_, NUMBER→MONTO_/NUM_
2. **Palabras clave en el nombre:**
   - `codigo`, `id`, `key` → `ID_`
   - `fecha`, `date`, `time` → `FEC_`
   - `precio`, `monto`, `total`, `costo` → `MONTO_`
   - `cantidad`, `numero`, `qty` → `NUM_`
   - `nombre`, `descripcion`, `desc` → `DESC_`
   - `activo`, `flag`, `es_`, `is_` → `IND_`

---

## Reportes Generados

### 1. Reporte CSV de Transformaciones

**Nombre:** `transformaciones_columnas_YYYYMMDD_HHMMSS.csv`

**Columnas:**
- `tabla` - Nombre de la tabla
- `original` - Nombre original de columna
- `normalizado` - Nombre normalizado (sin acentos/puntos)
- `final` - Nombre final (con prefijo semántico)
- `tipo_dato` - Tipo de dato Snowflake
- `cambio` - RENOMBRADO o SIN CAMBIO

**Ejemplo:**

```csv
tabla,original,normalizado,final,tipo_dato,cambio
FACTURACION_CHILE,codigo,CODIGO,ID_CODIGO,VARCHAR,RENOMBRADO
FACTURACION_CHILE,Precio Total Func.,PRECIO_TOTAL_FUNC,MONTO_PRECIO_TOTAL_FUNC,NUMBER,RENOMBRADO
FACTURACION_CHILE,Año,ANO,ANO,NUMBER,RENOMBRADO
```

### 2. Script SQL de Renombre

**Nombre:** `renombrar_columnas_DEV_LND_ERP_CHI_YYYYMMDD_HHMMSS.sql`

**Contenido:**

```sql
-- Script de renombre de columnas
-- Database: DEV_LND
-- Schema: ERP_CHI
-- Generado: 2025-12-05 18:30:45
-- Total sentencias: 96

USE DATABASE DEV_LND;
USE SCHEMA ERP_CHI;

ALTER TABLE DEV_LND.ERP_CHI.FACTURACION_CHILE RENAME COLUMN "codigo" TO ID_CODIGO;
ALTER TABLE DEV_LND.ERP_CHI.FACTURACION_CHILE RENAME COLUMN "Precio Total Func." TO MONTO_PRECIO_TOTAL_FUNC;
ALTER TABLE DEV_LND.ERP_CHI.FACTURACION_CHILE RENAME COLUMN "Año" TO ANO;
-- ... más sentencias
```

---

## Flujo de Trabajo Recomendado

### Paso 1: Análisis Inicial (Dry-Run)

```powershell
# Generar reportes sin modificar Snowflake
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --dry-run
```

**Validar:**
- ✅ Reporte CSV: verificar transformaciones correctas
- ✅ Script SQL: revisar DDL generado
- ✅ Logs: confirmar tablas y columnas detectadas

### Paso 2: Validación del Script SQL

```powershell
# Abrir script generado
code renombrar_columnas_DEV_LND_ERP_CHI_*.sql
```

**Revisar:**
- ¿Todos los renombres son correctos?
- ¿Hay columnas críticas que no deberían cambiar?
- ¿Los prefijos semánticos tienen sentido?

### Paso 3: Backup de Tablas (CRÍTICO)

```sql
-- En Snowflake, crear backup de tablas importantes
CREATE TABLE FACTURACION_CHILE_BACKUP_20251205 
AS SELECT * FROM FACTURACION_CHILE;

-- O backup del schema completo
CREATE SCHEMA ERP_CHI_BACKUP_20251205 CLONE ERP_CHI;
```

### Paso 4: Ejecución en Tabla de Prueba

```powershell
# Probar con una tabla pequeña primero
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --table TABLA_PRUEBA_PEQUEÑA
```

### Paso 5: Validación Post-Renombre

```sql
-- Verificar estructura de tabla
DESCRIBE TABLE DEV_LND.ERP_CHI.TABLA_PRUEBA_PEQUEÑA;

-- Verificar datos (nombres de columnas en SELECT)
SELECT * FROM DEV_LND.ERP_CHI.TABLA_PRUEBA_PEQUEÑA LIMIT 10;
```

### Paso 6: Ejecución en Todo el Schema

```powershell
# Solo después de validar tabla de prueba
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI
```

---

## Casos de Uso Específicos

### Caso 1: Schema con Archivos de Facturación

```powershell
# Normalizar todas las tablas de facturación
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --dry-run

# Revisar reportes, luego ejecutar
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI
```

### Caso 2: Solo Normalización (Sin Prefijos)

```powershell
# Si solo quieres mayúsculas, sin acentos, sin puntos
# pero NO quieres ID_, FEC_, MONTO_, etc.
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --no-prefijos
```

### Caso 3: Ejecutar Script SQL Manualmente

```powershell
# 1. Generar script en dry-run
python renombrar_columnas_snowflake.py `
    --database DEV_LND `
    --schema ERP_CHI `
    --dry-run

# 2. Editar script SQL si es necesario
code renombrar_columnas_DEV_LND_ERP_CHI_*.sql

# 3. Ejecutar manualmente en Snowflake UI o SnowSQL
snowsql -f renombrar_columnas_DEV_LND_ERP_CHI_*.sql
```

---

## Troubleshooting

### Problema: "Variables de entorno faltantes"

**Solución:** Crear archivo `.env`:

```bash
SNOWFLAKE_ACCOUNT=abc12345.us-east-1
SNOWFLAKE_USER=mi_usuario
SNOWFLAKE_PASSWORD=mi_password
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
```

### Problema: "Error ejecutando DDL: Object does not exist"

**Causa:** Tabla/columna fue eliminada o renombrada entre dry-run y ejecución.

**Solución:** Ejecutar dry-run nuevamente para regenerar DDL actualizado.

### Problema: "Columnas con error: 5"

**Causa posible:**
- Columna ya existe con el nuevo nombre
- Permisos insuficientes
- Tabla bloqueada por otra sesión

**Solución:** Revisar logs, verificar permisos, reintentar columnas fallidas manualmente.

### Problema: "No se encontraron tablas"

**Causa:** Schema vacío o nombre incorrecto.

**Solución:**

```sql
-- Verificar schemas disponibles
SHOW SCHEMAS IN DATABASE DEV_LND;

-- Verificar tablas en schema
SHOW TABLES IN DEV_LND.ERP_CHI;
```

---

## Logs y Mensajes

### Ejecución Normal

```
2025-12-05 18:30:45 INFO [get_snowflake_connection] Conectando a Snowflake: account=abc12345 user=mi_usuario
2025-12-05 18:30:46 INFO [get_snowflake_connection] ✓ Conexión exitosa
2025-12-05 18:30:47 INFO [obtener_tablas] Encontradas 12 tablas en DEV_LND.ERP_CHI
2025-12-05 18:30:47 INFO [obtener_columnas] Tabla FACTURACION_CHILE: 32 columnas
2025-12-05 18:30:47 INFO [generar_ddl_renombre]   Columnas a renombrar: 28
2025-12-05 18:30:47 INFO [generar_ddl_renombre]   Columnas sin cambio: 4
```

### Dry-Run

```
2025-12-05 18:30:50 INFO [ejecutar_ddl] [DRY-RUN] Se ejecutarían 96 sentencias ALTER TABLE
2025-12-05 18:30:50 INFO [main] [DRY-RUN] Para ejecutar en Snowflake, ejecute sin --dry-run
2025-12-05 18:30:50 INFO [main] [DRY-RUN] O ejecute manualmente el script: renombrar_columnas_DEV_LND_ERP_CHI_20251205_183050.sql
```

---

## Seguridad y Mejores Prácticas

### ✅ Hacer

1. **Siempre dry-run primero:** Ver transformaciones antes de ejecutar
2. **Backup de tablas:** Clonar schema o tablas críticas
3. **Validar reportes:** Revisar CSV y SQL generados
4. **Probar en DEV:** Nunca ejecutar directamente en PROD
5. **Horario de baja actividad:** Ejecutar fuera de horas pico

### ❌ No Hacer

1. **Ejecutar sin dry-run:** Puede renombrar columnas inesperadamente
2. **Sin backup:** Riesgo de pérdida de metadata
3. **En producción directo:** Siempre probar en DEV primero
4. **Sin revisar reportes:** Pueden haber transformaciones incorrectas
5. **Ejecutar múltiples veces:** Verificar si ya se ejecutó antes

---

## Ejemplos de Salida

### Reporte de Ejecución

```
================================================================================
RESUMEN
================================================================================
Tablas procesadas: 4
Columnas totales: 128
Columnas a renombrar: 96
Columnas sin cambio: 32
✓ Reporte CSV: C:\...\transformaciones_columnas_20251205_183045.csv
✓ Script DDL: C:\...\renombrar_columnas_DEV_LND_ERP_CHI_20251205_183045.sql
Columnas renombradas exitosamente: 96
================================================================================
PROCESO FINALIZADO
================================================================================
```

---

## Referencias

- **Nomenclatura Snowflake:** [Manual_Nomenclatura_Snowflake 2.pdf](../Manual_Nomenclatura_Snowflake%202.pdf)
- **paso_por_normas.py:** Script base con lógica de normalización
- **Documentación Snowflake ALTER TABLE:** https://docs.snowflake.com/en/sql-reference/sql/alter-table-column.html

---

## Soporte

Para dudas o problemas:
1. Revisar logs detallados en consola
2. Validar permisos en Snowflake (OWNERSHIP o MODIFY en tablas)
3. Verificar reportes CSV/SQL generados
4. Contactar administrador Snowflake para permisos
