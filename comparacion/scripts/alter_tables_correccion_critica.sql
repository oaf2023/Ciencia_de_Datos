/*
================================================================================
SCRIPT DE CORRECCIÓN - DIFERENCIAS CRÍTICAS MULTI-PAÍS
================================================================================
Propósito: Agregar columnas faltantes identificadas en comparación de estructuras
Servidor Base: Chile
Fecha: 2025-12-12
Autor: Equipo Ciencia de Datos

IMPORTANTE: 
- Ejecutar en entorno de PRUEBAS primero
- Validar backups antes de ejecutar en PRODUCCIÓN
- Ejecutar país por país según la sección correspondiente
================================================================================
*/

-- ============================================================================
-- SECCIÓN 1: CORRECCIONES PARA COLOMBIA
-- ============================================================================
-- Total diferencias: 888
-- Diferencias críticas: 1 campo faltante

PRINT '==========================================';
PRINT 'INICIANDO CORRECCIONES PARA COLOMBIA';
PRINT 'Fecha: ' + CONVERT(varchar, GETDATE(), 120);
PRINT '==========================================';
PRINT '';

USE [nombre_base_datos_colombia];  -- CAMBIAR POR NOMBRE REAL
GO

-- Verificar conexión
PRINT 'Servidor conectado: ' + @@SERVERNAME;
PRINT 'Base de datos: ' + DB_NAME();
PRINT '';

-- 1.1 Agregar campo faltante: eExterior
PRINT '[Colombia] Agregando columna movGC_VtDocumentoVtaCab.eExterior...';

IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.movGC_VtDocumentoVtaCab') 
    AND name = 'eExterior'
)
BEGIN
    ALTER TABLE dbo.movGC_VtDocumentoVtaCab
    ADD eExterior bit NULL;
    
    -- Valor por defecto para registros existentes
    UPDATE dbo.movGC_VtDocumentoVtaCab
    SET eExterior = 0
    WHERE eExterior IS NULL;
    
    PRINT '  ✓ Columna eExterior agregada exitosamente';
    PRINT '  ✓ ' + CAST(@@ROWCOUNT AS varchar) + ' registros actualizados con valor por defecto (0)';
END
ELSE
BEGIN
    PRINT '  ⚠ Columna eExterior ya existe, omitiendo...';
END
PRINT '';

PRINT '[Colombia] Correcciones completadas.';
PRINT '';
GO

-- ============================================================================
-- SECCIÓN 2: CORRECCIONES PARA ECUADOR
-- ============================================================================
-- Total diferencias: 846
-- Diferencias críticas: 6 campos faltantes

PRINT '==========================================';
PRINT 'INICIANDO CORRECCIONES PARA ECUADOR';
PRINT 'Fecha: ' + CONVERT(varchar, GETDATE(), 120);
PRINT '==========================================';
PRINT '';

USE [nombre_base_datos_ecuador];  -- CAMBIAR POR NOMBRE REAL
GO

PRINT 'Servidor conectado: ' + @@SERVERNAME;
PRINT 'Base de datos: ' + DB_NAME();
PRINT '';

-- 2.1 Agregar campos faltantes en maeGC_CfConcepto
PRINT '[Ecuador] Agregando columnas en maeGC_CfConcepto...';

-- eRebateFacturado
IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.maeGC_CfConcepto') 
    AND name = 'eRebateFacturado'
)
BEGIN
    ALTER TABLE dbo.maeGC_CfConcepto
    ADD eRebateFacturado bit NULL;
    
    UPDATE dbo.maeGC_CfConcepto
    SET eRebateFacturado = 0
    WHERE eRebateFacturado IS NULL;
    
    PRINT '  ✓ Columna eRebateFacturado agregada';
END
ELSE
    PRINT '  ⚠ Columna eRebateFacturado ya existe';

-- cCtaCompra
IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.maeGC_CfConcepto') 
    AND name = 'cCtaCompra'
)
BEGIN
    ALTER TABLE dbo.maeGC_CfConcepto
    ADD cCtaCompra int NULL;
    
    PRINT '  ✓ Columna cCtaCompra agregada';
END
ELSE
    PRINT '  ⚠ Columna cCtaCompra ya existe';

-- cCtaMiscelaneo
IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.maeGC_CfConcepto') 
    AND name = 'cCtaMiscelaneo'
)
BEGIN
    ALTER TABLE dbo.maeGC_CfConcepto
    ADD cCtaMiscelaneo int NULL;
    
    PRINT '  ✓ Columna cCtaMiscelaneo agregada';
END
ELSE
    PRINT '  ⚠ Columna cCtaMiscelaneo ya existe';

-- cCtaDescuento
IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.maeGC_CfConcepto') 
    AND name = 'cCtaDescuento'
)
BEGIN
    ALTER TABLE dbo.maeGC_CfConcepto
    ADD cCtaDescuento int NULL;
    
    PRINT '  ✓ Columna cCtaDescuento agregada';
END
ELSE
    PRINT '  ⚠ Columna cCtaDescuento ya existe';

PRINT '';

-- 2.2 Agregar campos faltantes en movGC_VtDocumentoVtaCab
PRINT '[Ecuador] Agregando columnas en movGC_VtDocumentoVtaCab...';

-- eExterior
IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.movGC_VtDocumentoVtaCab') 
    AND name = 'eExterior'
)
BEGIN
    ALTER TABLE dbo.movGC_VtDocumentoVtaCab
    ADD eExterior bit NULL;
    
    UPDATE dbo.movGC_VtDocumentoVtaCab
    SET eExterior = 0
    WHERE eExterior IS NULL;
    
    PRINT '  ✓ Columna eExterior agregada';
END
ELSE
    PRINT '  ⚠ Columna eExterior ya existe';

-- eControl
IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.movGC_VtDocumentoVtaCab') 
    AND name = 'eControl'
)
BEGIN
    ALTER TABLE dbo.movGC_VtDocumentoVtaCab
    ADD eControl bit NULL;
    
    UPDATE dbo.movGC_VtDocumentoVtaCab
    SET eControl = 0
    WHERE eControl IS NULL;
    
    PRINT '  ✓ Columna eControl agregada';
END
ELSE
    PRINT '  ⚠ Columna eControl ya existe';

PRINT '';
PRINT '[Ecuador] Correcciones completadas.';
PRINT '';
GO

-- ============================================================================
-- SECCIÓN 3: CORRECCIONES PARA PERU
-- ============================================================================
-- Total diferencias: 872
-- Diferencias críticas: 5 campos faltantes

PRINT '==========================================';
PRINT 'INICIANDO CORRECCIONES PARA PERU';
PRINT 'Fecha: ' + CONVERT(varchar, GETDATE(), 120);
PRINT '==========================================';
PRINT '';

USE [nombre_base_datos_peru];  -- CAMBIAR POR NOMBRE REAL
GO

PRINT 'Servidor conectado: ' + @@SERVERNAME;
PRINT 'Base de datos: ' + DB_NAME();
PRINT '';

-- 3.1 Agregar campos faltantes en maeGC_CfConcepto (igual que Ecuador)
PRINT '[Peru] Agregando columnas en maeGC_CfConcepto...';

IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.maeGC_CfConcepto') 
    AND name = 'eRebateFacturado'
)
BEGIN
    ALTER TABLE dbo.maeGC_CfConcepto
    ADD eRebateFacturado bit NULL;
    UPDATE dbo.maeGC_CfConcepto SET eRebateFacturado = 0 WHERE eRebateFacturado IS NULL;
    PRINT '  ✓ Columna eRebateFacturado agregada';
END
ELSE
    PRINT '  ⚠ Columna eRebateFacturado ya existe';

IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.maeGC_CfConcepto') 
    AND name = 'cCtaCompra'
)
BEGIN
    ALTER TABLE dbo.maeGC_CfConcepto
    ADD cCtaCompra int NULL;
    PRINT '  ✓ Columna cCtaCompra agregada';
END
ELSE
    PRINT '  ⚠ Columna cCtaCompra ya existe';

IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.maeGC_CfConcepto') 
    AND name = 'cCtaMiscelaneo'
)
BEGIN
    ALTER TABLE dbo.maeGC_CfConcepto
    ADD cCtaMiscelaneo int NULL;
    PRINT '  ✓ Columna cCtaMiscelaneo agregada';
END
ELSE
    PRINT '  ⚠ Columna cCtaMiscelaneo ya existe';

IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.maeGC_CfConcepto') 
    AND name = 'cCtaDescuento'
)
BEGIN
    ALTER TABLE dbo.maeGC_CfConcepto
    ADD cCtaDescuento int NULL;
    PRINT '  ✓ Columna cCtaDescuento agregada';
END
ELSE
    PRINT '  ⚠ Columna cCtaDescuento ya existe';

PRINT '';

-- 3.2 Agregar campo faltante en movGC_VtDocumentoVtaCab
PRINT '[Peru] Agregando columnas en movGC_VtDocumentoVtaCab...';

IF NOT EXISTS (
    SELECT 1 FROM sys.columns 
    WHERE object_id = OBJECT_ID('dbo.movGC_VtDocumentoVtaCab') 
    AND name = 'eExterior'
)
BEGIN
    ALTER TABLE dbo.movGC_VtDocumentoVtaCab
    ADD eExterior bit NULL;
    
    UPDATE dbo.movGC_VtDocumentoVtaCab
    SET eExterior = 0
    WHERE eExterior IS NULL;
    
    PRINT '  ✓ Columna eExterior agregada';
END
ELSE
    PRINT '  ⚠ Columna eExterior ya existe';

PRINT '';
PRINT '[Peru] Correcciones completadas.';
PRINT '';
GO

-- ============================================================================
-- SECCIÓN 4: VALIDACIÓN POST-EJECUCIÓN
-- ============================================================================

PRINT '==========================================';
PRINT 'VALIDACIÓN DE CORRECCIONES';
PRINT '==========================================';
PRINT '';

-- Script de validación (ejecutar en cada servidor)
PRINT 'Ejecutar este query de validación en CADA servidor:';
PRINT '';
PRINT 'SELECT ';
PRINT '    t.name AS Tabla,';
PRINT '    c.name AS Columna,';
PRINT '    ty.name AS Tipo,';
PRINT '    c.max_length AS Longitud,';
PRINT '    c.is_nullable AS Nullable';
PRINT 'FROM sys.columns c';
PRINT 'INNER JOIN sys.tables t ON c.object_id = t.object_id';
PRINT 'INNER JOIN sys.types ty ON c.user_type_id = ty.user_type_id';
PRINT 'WHERE t.name IN (';
PRINT '    ''maeGC_CfConcepto'',';
PRINT '    ''movGC_VtDocumentoVtaCab''';
PRINT ')';
PRINT 'AND c.name IN (';
PRINT '    ''eRebateFacturado'', ''cCtaCompra'', ''cCtaMiscelaneo'',';
PRINT '    ''cCtaDescuento'', ''eExterior'', ''eControl''';
PRINT ')';
PRINT 'ORDER BY t.name, c.name;';
PRINT '';

-- ============================================================================
-- SECCIÓN 5: RECOMENDACIONES ADICIONALES
-- ============================================================================

PRINT '==========================================';
PRINT 'RECOMENDACIONES ADICIONALES';
PRINT '==========================================';
PRINT '';
PRINT '1. ESTANDARIZACIÓN DE LONGITUDES:';
PRINT '   - maeGC_Producto.cCategoria: Cambiar de 5 a 100 en Chile';
PRINT '   - movGC_VtDocumentoVtaCab.cOrdenCompraCliente: Cambiar de 15 a 21 en Chile';
PRINT '';
PRINT '2. CAMPOS EXTRA (NO CRÍTICOS - Evaluar agregar):';
PRINT '   Colombia: 16 campos extra en tablas de ventas/productos';
PRINT '   Ecuador: 3 campos extra en movGC_VtDocumentoVtaCab';
PRINT '   Peru: 28 campos extra (estructura extendida farmacéutica)';
PRINT '';
PRINT '3. TIPOS DE DATOS (Colombia):';
PRINT '   - 11 campos de inventario cambiados de int a bigint';
PRINT '   - Revisar SPs que hagan casting explícito a int';
PRINT '';
PRINT '4. PRÓXIMOS PASOS:';
PRINT '   - Revisar stored procedures que usen las columnas agregadas';
PRINT '   - Actualizar documentación de base de datos';
PRINT '   - Agregar tests de compatibilidad en CI/CD';
PRINT '   - Monitorear logs de aplicación por errores relacionados';
PRINT '';

PRINT '==========================================';
PRINT 'SCRIPT FINALIZADO';
PRINT 'Fecha: ' + CONVERT(varchar, GETDATE(), 120);
PRINT '==========================================';
GO

/*
================================================================================
INSTRUCCIONES DE EJECUCIÓN:
================================================================================

1. PREPARACIÓN:
   - Hacer backup completo de cada base de datos
   - Ejecutar en entorno de PRUEBAS primero
   - Validar con equipo de desarrollo/DBAs

2. EJECUCIÓN (PAÍS POR PAÍS):
   
   A. COLOMBIA:
      - Conectarse al servidor de Colombia
      - Cambiar línea 35: USE [nombre_real_base_datos_colombia];
      - Ejecutar SECCIÓN 1 completa (líneas 19-79)
   
   B. ECUADOR:
      - Conectarse al servidor de Ecuador
      - Cambiar línea 96: USE [nombre_real_base_datos_ecuador];
      - Ejecutar SECCIÓN 2 completa (líneas 81-213)
   
   C. PERU:
      - Conectarse al servidor de Peru
      - Cambiar línea 230: USE [nombre_real_base_datos_peru];
      - Ejecutar SECCIÓN 3 completa (líneas 215-305)

3. VALIDACIÓN:
   - Ejecutar query de SECCIÓN 4 en cada servidor
   - Verificar que todas las columnas existan
   - Comparar resultados entre países

4. POST-EJECUCIÓN:
   - Actualizar documentación de esquema
   - Notificar a equipo de desarrollo
   - Monitorear errores en logs por 48 horas
   - Ejecutar tests de regresión de stored procedures

5. ROLLBACK (SI ES NECESARIO):
   - Restaurar desde backups
   - Reversar usando DROP COLUMN (no recomendado si hay datos)

================================================================================
HISTORIAL DE CAMBIOS:
================================================================================
2025-12-12: Creación inicial basada en análisis de resumen_comparacion.log
            Cubre 12 campos faltantes críticos en 3 países

================================================================================
*/
