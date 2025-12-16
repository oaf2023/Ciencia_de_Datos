# Análisis de Impacto en Stored Procedures
## Diferencias de Estructura SQL Server Multi-País

**Fecha de Análisis:** 2025-12-12  
**Archivo Base:** [resumen_comparacion.log](resumen_comparacion.log)  
**Servidor Referencia:** Chile  
**Servidores Comparados:** Colombia, Ecuador, Peru

---

## 📊 Resumen Ejecutivo

| Servidor | Total Difs | COLUMN_MISSING | COLUMN_EXTRA | TYPE_MISMATCH | LENGTH_MISMATCH | Impacto SPs |
|----------|-----------|----------------|--------------|---------------|-----------------|-------------|
| **Colombia** | 888 | 1 ⚠️ | 16 ⚠️ | 11 ⚠️ | 352 | **ALTO** |
| **Ecuador** | 846 | 6 ⚠️ | 3 ⚠️ | 0 | 344 | **CRÍTICO** |
| **Peru** | 872 | 5 ⚠️ | 28 ⚠️ | 0 | 344 | **CRÍTICO** |

---

## ⚠️ DIFERENCIAS CRÍTICAS QUE AFECTAN STORED PROCEDURES

### 1. **CAMPOS FALTANTES (COLUMN_MISSING)** - IMPACTO CRÍTICO

Estos campos existen en Chile pero **NO existen** en otros países. Cualquier SP que referencie estos campos **FALLARÁ** con error de columna inexistente.

#### **Colombia (1 campo):**
```sql
-- FALTANTE en Colombia:
movGC_VtDocumentoVtaCab.eExterior (bit, nullable)
```

**Impacto:**
- ✅ **SELECT** con `eExterior` → ERROR: "Invalid column name 'eExterior'"
- ✅ **INSERT** que incluya `eExterior` → ERROR
- ✅ **UPDATE** de `eExterior` → ERROR

**Ejemplo de error:**
```sql
-- Este SP FALLA en Colombia:
SELECT cDocumentoVtaCab, eExterior 
FROM movGC_VtDocumentoVtaCab
WHERE eExterior = 1;

-- Error: Msg 207, Level 16, State 1
-- Invalid column name 'eExterior'.
```

#### **Ecuador (6 campos):**
```sql
-- FALTANTES en Ecuador:
maeGC_CfConcepto.eRebateFacturado (bit)
maeGC_CfConcepto.cCtaCompra (int)
maeGC_CfConcepto.cCtaMiscelaneo (int)
maeGC_CfConcepto.cCtaDescuento (int)
movGC_VtDocumentoVtaCab.eExterior (bit)
movGC_VtDocumentoVtaCab.eControl (bit)
```

**Impacto:**
- SPs de gestión de **conceptos de facturación** fallan (4 campos)
- SPs de **documentos de venta** fallan (2 campos)

#### **Peru (5 campos):**
```sql
-- FALTANTES en Peru:
maeGC_CfConcepto.eRebateFacturado (bit)
maeGC_CfConcepto.cCtaCompra (int)
maeGC_CfConcepto.cCtaMiscelaneo (int)
maeGC_CfConcepto.cCtaDescuento (int)
movGC_VtDocumentoVtaCab.eExterior (bit)
```

---

### 2. **CAMPOS EXTRA (COLUMN_EXTRA)** - IMPACTO ALTO

Estos campos existen en otros países pero **NO en Chile**. SPs genéricos que intenten INSERT/UPDATE de estos campos **FALLARÁN en Chile**.

#### **Colombia (16 campos extra):**
```sql
-- EXTRA en Colombia (NO existen en Chile):
maeGC_CfConcepto.cCtaPuente (int)
maeGC_Producto.cSubMarca (varchar 150)
maeGC_Producto.cUnidadMedida (char 5)

movGC_VtDocumentoVtaCab.nCajasOrg (int)
movGC_VtDocumentoVtaCab.nCajasMst (int)
movGC_VtDocumentoVtaCab.nCajasTotal (int)
movGC_VtDocumentoVtaCab.dTipoOV (varchar 100)
movGC_VtDocumentoVtaCab.cDocumentoVtaAnulacionTEMP (char 15)
movGC_VtDocumentoVtaCab.cTipoDocumentoAnulacionTEMP (char 10)

movGC_VtDocumentoVtaDet.cAlmacenVMIOrg (?)
movGC_VtDocumentoVtaDet.dAlmacenVMIOrg (?)
movGC_VtDocumentoVtaDet.nEmpaqueOrg (int)
movGC_VtDocumentoVtaDet.nEmpaqueMst (int)
movGC_VtDocumentoVtaDet.nCajasOrg (int)
movGC_VtDocumentoVtaDet.nCajasMst (int)
movGC_VtDocumentoVtaDet.nCajasTotal (int)
```

**Impacto:**
- SP que haga `INSERT INTO movGC_VtDocumentoVtaCab` incluyendo `nCajasOrg` → **ERROR en Chile**
- SP que replique datos de Colombia → Chile → **FALLA**

#### **Ecuador (3 campos extra):**
```sql
-- EXTRA en Ecuador:
movGC_VtDocumentoVtaCab.eAutorizadoLC (bit, NOT NULL)
movGC_VtDocumentoVtaCab.eEditable (bit, nullable)
movGC_VtDocumentoVtaCab.dTipoOV (varchar 100, NOT NULL)
```

#### **Peru (28 campos extra - MAYOR PROBLEMA):**
```sql
-- EXTRA en Peru (producto):
maeGC_Producto.cUnidadMedida (char 5)
maeGC_Producto.nAltoSku, nAnchoSku, nProfundidadSku (numeric 19,5)
maeGC_Producto.nAltoMst, nAnchoMst, nProfundidadMst (numeric 19,5)
maeGC_Producto.nVolumenMst, nPesoMst (numeric 19,5)
maeGC_Producto.nCamas, nCajasXCama, nUndXCama (int)
maeGC_Producto.nCajasXPaleta, nUndXPaleta (int)
maeGC_Producto.cFormula (varchar 20)
maeGC_Producto.cEstado (char 3)
maeGC_Producto.dPrincipioActivo (varchar 250)
maeGC_Producto.dOrigen (varchar 50)
maeGC_Producto.dFabricante (varchar 500)
maeGC_Producto.dSublinea (varchar 30)
maeGC_Producto.eClimatizado (bit)
maeGC_Producto.nMesesVida (int)

-- EXTRA en Peru (documentos venta):
movGC_VtDocumentoVtaCab.fEntregaMercaderia (datetime)
movGC_VtDocumentoVtaCab.fCobroTeorico (datetime)
movGC_VtDocumentoVtaCab.fCobroEfectivo (date)
movGC_VtDocumentoVtaCab.eFEAutorizada (bit)

movGC_VtDocumentoVtaDet.nEmpaqueOrg (int, NOT NULL)
movGC_VtDocumentoVtaDet.nEmpaqueMst (int, NOT NULL)
```

**Impacto:**
- Peru tiene **estructura extendida** para productos (dimensiones, paletizado, farmacia)
- SPs de Peru que inserten productos → **INCOMPATIBLES** con otros países

---

### 3. **CAMBIOS DE TIPO (TYPE_MISMATCH)** - IMPACTO MEDIO

Solo Colombia tiene cambios de tipo (11 campos de inventario):

#### **Colombia - int → bigint (11 campos):**
```sql
-- Campos de inventario:
maeGC_Producto.nExistencia       (int → bigint)
maeGC_Producto.nDisponible       (int → bigint)
maeGC_Producto.nOrdenado         (int → bigint)
maeGC_Producto.nComprometido     (int → bigint)
maeGC_Producto.nRecibidas        (int → bigint)
maeGC_Producto.nEnsambladas      (int → bigint)
maeGC_Producto.nDevoluciones     (int → bigint)
maeGC_Producto.nTransferidas     (int → bigint)
maeGC_Producto.nVentas           (int → bigint)
maeGC_Producto.nDestruccion      (int → bigint)
maeGC_Producto.nConsumidas       (int → bigint)
```

**Impacto:**
- ✅ **Riesgo BAJO** - bigint es compatible hacia arriba con int
- ⚠️ **Posible problema:** SP con casting explícito a int de valores >2,147,483,647
- ⚠️ **Posible problema:** Aplicaciones que esperan int32 y reciben int64

**Ejemplo problema potencial:**
```sql
-- Funciona en Chile, puede fallar en Colombia si nExistencia > 2B:
DECLARE @stock int;
SELECT @stock = CAST(nExistencia AS int) 
FROM maeGC_Producto 
WHERE cProducto = 'PROD123';
-- Si nExistencia = 3,000,000,000 → OVERFLOW
```

---

### 4. **DIFERENCIAS DE LONGITUD (LENGTH_MISMATCH)** - IMPACTO MEDIO

Más de 340 campos en cada país tienen diferencias de longitud varchar/char.

#### **Ejemplos críticos:**

| Campo | Chile | Colombia/Ecuador/Peru | Impacto |
|-------|-------|----------------------|---------|
| `maeGC_Producto.cCategoria` | 5 | 100 | Truncamiento si >5 chars |
| `maeGC_ProductoEquiv.cProductoEquiv` | 31 | 100 | Truncamiento si >31 chars |
| `movGC_VtDocumentoVtaCab.cTipoArchivo` | 3 | 10 | Truncamiento si >3 chars |
| `movGC_VtDocumentoVtaCab.cOrdenCompraCliente` | 15 | 21 | Truncamiento si >15 chars |

**Impacto:**
- ✅ **INSERT/UPDATE** con valores que excedan la longitud menor → **TRUNCAMIENTO SILENCIOSO** (sin error)
- ⚠️ Datos de Colombia/Ecuador/Peru con strings >longitud de Chile → **PÉRDIDA DE DATOS**

---

### 5. **DIFERENCIAS DE NULLABLE (NULLABLE_MISMATCH)** - IMPACTO BAJO

#### **Colombia:**
```sql
movGC_VtDocumentoVtaCab.cTipoArchivo
  Chile: NOT NULL → Colombia: NULL
```

#### **Ecuador:**
```sql
movGC_VtDocumentoVtaCab.eAutorizado
  Chile: NOT NULL → Ecuador: NULL
```

**Impacto:**
- ✅ **Riesgo BAJO** - Pasar de NOT NULL a NULL es compatible
- ⚠️ **Cuidado:** SP que asuma valor nunca NULL puede recibir NULL en otros países

---

## 🔍 ANÁLISIS POR TABLA

### **Tabla: maeGC_CfConcepto** (Conceptos de facturación)

| País | Diferencias | Impacto |
|------|-------------|---------|
| Colombia | 16 campos extra: `cCtaPuente` | MEDIO |
| Ecuador | 4 campos faltantes: `eRebateFacturado`, `cCtaCompra`, `cCtaMiscelaneo`, `cCtaDescuento` | **CRÍTICO** |
| Peru | 4 campos faltantes (mismos que Ecuador) | **CRÍTICO** |

**Stored Procedures Afectados:**
- ✅ SPs de creación/actualización de conceptos
- ✅ SPs de cálculo de rebates
- ✅ SPs de contabilización (cuentas)

---

### **Tabla: maeGC_Producto** (Maestro de productos)

| País | Diferencias | Impacto |
|------|-------------|---------|
| Colombia | 11 campos tipo int→bigint, 3 campos extra (`cSubMarca`, `cUnidadMedida`) | MEDIO-ALTO |
| Ecuador | - | BAJO |
| Peru | **28 campos extra** (dimensiones, paletizado, farmacia) | **CRÍTICO** |

**Stored Procedures Afectados:**
- ✅ SPs de sincronización de productos entre países
- ✅ SPs de cálculo de inventario
- ✅ SPs de logística (paletizado, solo Peru)
- ✅ SPs farmacéuticos (solo Peru)

---

### **Tabla: movGC_VtDocumentoVtaCab** (Cabecera documentos venta)

| País | Diferencias | Impacto |
|------|-------------|---------|
| Colombia | 1 campo faltante (`eExterior`), 7 campos extra (cajas, anulación temporal) | **ALTO** |
| Ecuador | 2 campos faltantes (`eExterior`, `eControl`), 3 campos extra | **CRÍTICO** |
| Peru | 1 campo faltante (`eExterior`), 4 campos extra (fechas cobro/entrega) | **ALTO** |

**Stored Procedures Afectados:**
- ✅ SPs de creación/anulación de facturas
- ✅ SPs de control de documentos exterior
- ✅ SPs de gestión de cajas (Colombia)
- ✅ SPs de fechas de cobro (Peru)

---

### **Tabla: movGC_VtDocumentoVtaDet** (Detalle documentos venta)

| País | Diferencias | Impacto |
|------|-------------|---------|
| Colombia | 7 campos extra (cajas, empaques, VMI) | ALTO |
| Ecuador | - | BAJO |
| Peru | 2 campos extra (`nEmpaqueOrg`, `nEmpaqueMst` - NOT NULL) | MEDIO |

---

## 📋 RECOMENDACIONES POR PRIORIDAD

### **PRIORIDAD CRÍTICA (Ejecutar esta semana):**

1. **Inventariar TODOS los Stored Procedures** que usen:
   - `movGC_VtDocumentoVtaCab.eExterior` (falta en Colombia, Ecuador, Peru)
   - `movGC_VtDocumentoVtaCab.eControl` (falta en Ecuador)
   - Tabla `maeGC_CfConcepto` (4 campos faltantes en Ecuador y Peru)

2. **Crear scripts de ALTER TABLE** para agregar campos faltantes:
   ```sql
   -- Para Colombia:
   ALTER TABLE movGC_VtDocumentoVtaCab 
   ADD eExterior bit NULL;
   
   -- Para Ecuador:
   ALTER TABLE movGC_VtDocumentoVtaCab 
   ADD eExterior bit NULL,
       eControl bit NULL;
   
   ALTER TABLE maeGC_CfConcepto
   ADD eRebateFacturado bit NULL,
       cCtaCompra int NULL,
       cCtaMiscelaneo int NULL,
       cCtaDescuento int NULL;
   
   -- Para Peru (mismos campos maeGC_CfConcepto que Ecuador + eExterior)
   ```

3. **Modificar SPs para manejar campos opcionales por país:**
   ```sql
   -- Patrón recomendado:
   IF EXISTS (SELECT 1 FROM sys.columns 
              WHERE object_id = OBJECT_ID('movGC_VtDocumentoVtaCab') 
              AND name = 'eExterior')
   BEGIN
       -- Lógica con eExterior
       SELECT cDocumento, eExterior FROM movGC_VtDocumentoVtaCab;
   END
   ELSE
   BEGIN
       -- Lógica sin eExterior
       SELECT cDocumento, 0 AS eExterior FROM movGC_VtDocumentoVtaCab;
   END
   ```

---

### **PRIORIDAD ALTA (Ejecutar próximo mes):**

1. **Estandarizar longitudes de campos varchar/char:**
   - Usar longitud **MÁXIMA** entre todos los países
   - Ejemplo: `cCategoria` → 100 chars en todos los países (actualmente 5 en Chile)

2. **Revisar SPs con INSERT/UPDATE de campos extra:**
   - SPs de Colombia que insertan `nCajasOrg` → No ejecutar en Chile o agregar columna
   - SPs de Peru que insertan dimensiones de producto → Crear columnas en otros países

3. **Validar operaciones aritméticas sobre campos bigint (Colombia):**
   - Buscar SPs con `CAST(... AS int)` sobre `nExistencia`, `nDisponible`, etc.
   - Cambiar a `CAST(... AS bigint)` o eliminar casting

---

### **PRIORIDAD MEDIA (Ejecutar próximo trimestre):**

1. **Crear vista unificada por tabla:**
   ```sql
   -- Vista que funciona en todos los países:
   CREATE VIEW vw_ProductoUnificado AS
   SELECT 
       cProducto,
       dProducto,
       -- Campos comunes...
       CASE WHEN EXISTS(SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('maeGC_Producto') AND name = 'cSubMarca')
            THEN cSubMarca ELSE NULL END AS cSubMarca,
       -- ...
   FROM maeGC_Producto;
   ```

2. **Documentar diferencias aceptadas vs críticas:**
   - **Aceptadas:** Peru tiene estructura extendida farmacéutica (mantener)
   - **Críticas:** Campos faltantes en tablas core (corregir)

3. **Crear test suite de compatibilidad:**
   - Script que valide estructura antes de deploy de SPs
   - Alertar si SP usa columna inexistente en algún país

---

## 🚨 STORED PROCEDURES DE ALTO RIESGO

Buscar y revisar SPs que contengan:

```sql
-- 1. Referencias directas a campos faltantes:
SELECT ... FROM movGC_VtDocumentoVtaCab WHERE eExterior = ...
UPDATE movGC_VtDocumentoVtaCab SET eExterior = ...
INSERT INTO movGC_VtDocumentoVtaCab (..., eExterior, ...) VALUES ...

-- 2. INSERT con SELECT * (campos extra causan error):
INSERT INTO [servidor_chile].maeGC_Producto
SELECT * FROM [servidor_colombia].maeGC_Producto;  -- FALLA (Colombia tiene cSubMarca)

-- 3. Operaciones con tipos cambiados:
DECLARE @stock int;  -- Debería ser bigint en Colombia
SELECT @stock = nExistencia FROM maeGC_Producto;

-- 4. Longitud de strings:
INSERT INTO maeGC_Producto (cCategoria) VALUES ('CategoriaLargaMayorA5Caracteres');  
-- Trunca en Chile (len=5), OK en otros (len=100)
```

---

## 📊 MÉTRICAS DE IMPACTO

| Categoría | # Diferencias | Severidad | SPs Afectados (estimado) |
|-----------|---------------|-----------|--------------------------|
| Campos Faltantes | 12 total | **CRÍTICA** | 30-50 SPs |
| Campos Extra | 47 total | **ALTA** | 20-40 SPs |
| Tipos Cambiados | 11 (solo Colombia) | **MEDIA** | 5-15 SPs |
| Longitudes Varchar | 1040+ casos | **MEDIA** | 10-30 SPs |
| Nullable Different | 3 casos | **BAJA** | 0-5 SPs |

**Estimación:** **15-25% de los stored procedures** compartidos entre países tienen riesgo de fallo.

---

## ✅ CHECKLIST DE VALIDACIÓN

Antes de ejecutar un SP en múltiples países:

- [ ] Verificar que NO use columnas de la lista de "Campos Faltantes"
- [ ] Verificar que NO haga `INSERT INTO ... SELECT *` cross-server
- [ ] Validar longitudes de strings en INSERT/UPDATE
- [ ] Revisar casting explícito de tipos (int vs bigint)
- [ ] Probar en **entorno de pruebas** de cada país antes de producción
- [ ] Agregar manejo de errores específico para columnas inexistentes
- [ ] Documentar país-específico si SP solo funciona en ciertos países

---

## 📞 CONTACTO Y SEGUIMIENTO

**Responsable:** Equipo de Ciencia de Datos  
**Documento Vivo:** Actualizar después de cada cambio de estructura  
**Próxima Revisión:** 2025-01-15

**Relacionados:**
- [resumen_comparacion.log](resumen_comparacion.log) - Log completo de diferencias
- [AGENTS.MD](../AGENTS.MD) - Estándares de optimización SQL
- Scripts de corrección: `scripts/alter_tables_unificar_estructura.sql` (pendiente crear)

---

*Documento generado: 2025-12-12*  
*Basado en análisis de 11 tablas, 4 servidores SQL Server*  
*Total diferencias analizadas: 2,606 (Colombia: 888, Ecuador: 846, Peru: 872)*
