/*
================================================================================
SCRIPT DE ANÁLISIS - STORED PROCEDURES AFECTADOS POR DIFERENCIAS
================================================================================
Propósito: Identificar stored procedures que usan columnas inexistentes en otros países
Fecha: 2025-12-12
Autor: Equipo Ciencia de Datos

EJECUTAR EN: Servidor de Chile (base de referencia)
OUTPUT: Lista de SPs que fallarán en Colombia, Ecuador o Peru
================================================================================
*/

SET NOCOUNT ON;

PRINT '========================================================================';
PRINT 'ANÁLISIS DE STORED PROCEDURES AFECTADOS POR DIFERENCIAS MULTI-PAÍS';
PRINT 'Fecha: ' + CONVERT(varchar, GETDATE(), 120);
PRINT '========================================================================';
PRINT '';

-- ============================================================================
-- TABLA TEMPORAL PARA ALMACENAR RESULTADOS
-- ============================================================================

IF OBJECT_ID('tempdb..#SPsAfectados') IS NOT NULL
    DROP TABLE #SPsAfectados;

CREATE TABLE #SPsAfectados (
    StoredProcedure nvarchar(255),
    PaisAfectado varchar(20),
    Tabla varchar(100),
    CampoProblematico varchar(100),
    TipoProblema varchar(50),
    Severidad varchar(20),
    LineaAproximada int NULL,
    FragmentoSQL nvarchar(MAX) NULL
);

-- ============================================================================
-- DEFINIR CAMPOS PROBLEMÁTICOS POR PAÍS
-- ============================================================================

-- Campos que FALTAN en cada país (causan ERROR)
IF OBJECT_ID('tempdb..#CamposFaltantes') IS NOT NULL
    DROP TABLE #CamposFaltantes;

CREATE TABLE #CamposFaltantes (
    Pais varchar(20),
    Tabla varchar(100),
    Campo varchar(100),
    Severidad varchar(20)
);

-- COLOMBIA - 1 campo faltante
INSERT INTO #CamposFaltantes VALUES 
('Colombia', 'movGC_VtDocumentoVtaCab', 'eExterior', 'CRÍTICA');

-- ECUADOR - 6 campos faltantes
INSERT INTO #CamposFaltantes VALUES 
('Ecuador', 'maeGC_CfConcepto', 'eRebateFacturado', 'CRÍTICA'),
('Ecuador', 'maeGC_CfConcepto', 'cCtaCompra', 'CRÍTICA'),
('Ecuador', 'maeGC_CfConcepto', 'cCtaMiscelaneo', 'CRÍTICA'),
('Ecuador', 'maeGC_CfConcepto', 'cCtaDescuento', 'CRÍTICA'),
('Ecuador', 'movGC_VtDocumentoVtaCab', 'eExterior', 'CRÍTICA'),
('Ecuador', 'movGC_VtDocumentoVtaCab', 'eControl', 'CRÍTICA');

-- PERU - 5 campos faltantes
INSERT INTO #CamposFaltantes VALUES 
('Peru', 'maeGC_CfConcepto', 'eRebateFacturado', 'CRÍTICA'),
('Peru', 'maeGC_CfConcepto', 'cCtaCompra', 'CRÍTICA'),
('Peru', 'maeGC_CfConcepto', 'cCtaMiscelaneo', 'CRÍTICA'),
('Peru', 'maeGC_CfConcepto', 'cCtaDescuento', 'CRÍTICA'),
('Peru', 'movGC_VtDocumentoVtaCab', 'eExterior', 'CRÍTICA');

PRINT 'Campos problemáticos cargados:';
SELECT Pais, COUNT(*) AS CamposFaltantes
FROM #CamposFaltantes
GROUP BY Pais;
PRINT '';

-- ============================================================================
-- ANALIZAR STORED PROCEDURES
-- ============================================================================

PRINT 'Analizando stored procedures...';
PRINT '';

DECLARE @SPName nvarchar(255);
DECLARE @SPDefinition nvarchar(MAX);
DECLARE @Pais varchar(20);
DECLARE @Tabla varchar(100);
DECLARE @Campo varchar(100);
DECLARE @Severidad varchar(20);
DECLARE @LineNum int;

DECLARE sp_cursor CURSOR FOR
SELECT 
    SCHEMA_NAME(p.schema_id) + '.' + p.name AS SPName,
    OBJECT_DEFINITION(p.object_id) AS SPDefinition
FROM sys.procedures p
WHERE OBJECT_DEFINITION(p.object_id) IS NOT NULL
  AND p.name NOT LIKE 'sp_%'  -- Excluir system SPs
  AND p.name NOT LIKE 'dt_%'  -- Excluir diagram SPs
ORDER BY p.name;

OPEN sp_cursor;

FETCH NEXT FROM sp_cursor INTO @SPName, @SPDefinition;

WHILE @@FETCH_STATUS = 0
BEGIN
    -- Verificar cada campo problemático
    DECLARE campo_cursor CURSOR FOR
    SELECT Pais, Tabla, Campo, Severidad
    FROM #CamposFaltantes;
    
    OPEN campo_cursor;
    FETCH NEXT FROM campo_cursor INTO @Pais, @Tabla, @Campo, @Severidad;
    
    WHILE @@FETCH_STATUS = 0
    BEGIN
        -- Buscar referencias al campo en el SP
        IF @SPDefinition LIKE '%' + @Campo + '%'
           AND @SPDefinition LIKE '%' + @Tabla + '%'
        BEGIN
            -- Extraer fragmento de código aproximado
            DECLARE @Fragmento nvarchar(MAX);
            DECLARE @Pos int = CHARINDEX(@Campo, @SPDefinition);
            
            IF @Pos > 0
            BEGIN
                SET @Fragmento = SUBSTRING(
                    @SPDefinition, 
                    CASE WHEN @Pos - 50 < 1 THEN 1 ELSE @Pos - 50 END,
                    150
                );
                
                -- Estimar número de línea (contar saltos de línea antes)
                SET @LineNum = LEN(@SPDefinition) - LEN(REPLACE(LEFT(@SPDefinition, @Pos), CHAR(10), '')) + 1;
                
                INSERT INTO #SPsAfectados (
                    StoredProcedure,
                    PaisAfectado,
                    Tabla,
                    CampoProblematico,
                    TipoProblema,
                    Severidad,
                    LineaAproximada,
                    FragmentoSQL
                )
                VALUES (
                    @SPName,
                    @Pais,
                    @Tabla,
                    @Campo,
                    'CAMPO_FALTANTE',
                    @Severidad,
                    @LineNum,
                    REPLACE(REPLACE(@Fragmento, CHAR(13), ' '), CHAR(10), ' ')
                );
            END
        END
        
        FETCH NEXT FROM campo_cursor INTO @Pais, @Tabla, @Campo, @Severidad;
    END
    
    CLOSE campo_cursor;
    DEALLOCATE campo_cursor;
    
    FETCH NEXT FROM sp_cursor INTO @SPName, @SPDefinition;
END

CLOSE sp_cursor;
DEALLOCATE sp_cursor;

PRINT 'Análisis completado.';
PRINT '';

-- ============================================================================
-- REPORTES DE RESULTADOS
-- ============================================================================

PRINT '========================================================================';
PRINT 'REPORTE 1: STORED PROCEDURES AFECTADOS POR PAÍS';
PRINT '========================================================================';
PRINT '';

SELECT 
    PaisAfectado AS [País],
    COUNT(DISTINCT StoredProcedure) AS [SPs Afectados],
    COUNT(*) AS [Total Problemas]
FROM #SPsAfectados
GROUP BY PaisAfectado
ORDER BY COUNT(DISTINCT StoredProcedure) DESC;

PRINT '';
PRINT '========================================================================';
PRINT 'REPORTE 2: TOP 10 STORED PROCEDURES MÁS AFECTADOS';
PRINT '========================================================================';
PRINT '';

SELECT TOP 10
    StoredProcedure AS [Stored Procedure],
    COUNT(DISTINCT PaisAfectado) AS [Países Afectados],
    COUNT(*) AS [Total Problemas],
    STRING_AGG(DISTINCT PaisAfectado, ', ') AS [Países]
FROM #SPsAfectados
GROUP BY StoredProcedure
ORDER BY COUNT(DISTINCT PaisAfectado) DESC, COUNT(*) DESC;

PRINT '';
PRINT '========================================================================';
PRINT 'REPORTE 3: PROBLEMAS POR TABLA';
PRINT '========================================================================';
PRINT '';

SELECT 
    Tabla,
    COUNT(DISTINCT StoredProcedure) AS [SPs Afectados],
    COUNT(*) AS [Total Problemas],
    STRING_AGG(DISTINCT PaisAfectado, ', ') AS [Países]
FROM #SPsAfectados
GROUP BY Tabla
ORDER BY COUNT(DISTINCT StoredProcedure) DESC;

PRINT '';
PRINT '========================================================================';
PRINT 'REPORTE 4: DETALLE COMPLETO DE STORED PROCEDURES AFECTADOS';
PRINT '========================================================================';
PRINT '';

SELECT 
    StoredProcedure AS [Stored Procedure],
    PaisAfectado AS [País],
    Tabla,
    CampoProblematico AS [Campo],
    Severidad,
    LineaAproximada AS [Línea~],
    LEFT(FragmentoSQL, 100) + '...' AS [Fragmento Código]
FROM #SPsAfectados
ORDER BY 
    StoredProcedure,
    PaisAfectado,
    Tabla,
    CampoProblematico;

PRINT '';
PRINT '========================================================================';
PRINT 'REPORTE 5: LISTADO DE SPs PARA REVISIÓN URGENTE';
PRINT '========================================================================';
PRINT '';

-- SPs que afectan a múltiples países (prioridad CRÍTICA)
PRINT 'PRIORIDAD CRÍTICA - SPs que fallan en 2+ países:';
PRINT '';

SELECT DISTINCT
    StoredProcedure AS [Stored Procedure a Revisar]
FROM #SPsAfectados
GROUP BY StoredProcedure
HAVING COUNT(DISTINCT PaisAfectado) >= 2
ORDER BY StoredProcedure;

PRINT '';
PRINT 'PRIORIDAD ALTA - SPs que usan campos de documentos de venta:';
PRINT '';

SELECT DISTINCT
    StoredProcedure AS [Stored Procedure a Revisar]
FROM #SPsAfectados
WHERE Tabla LIKE 'movGC_VtDocumento%'
ORDER BY StoredProcedure;

PRINT '';
PRINT 'PRIORIDAD ALTA - SPs que usan campos de conceptos (rebates/cuentas):';
PRINT '';

SELECT DISTINCT
    StoredProcedure AS [Stored Procedure a Revisar]
FROM #SPsAfectados
WHERE Tabla = 'maeGC_CfConcepto'
ORDER BY StoredProcedure;

-- ============================================================================
-- REPORTE 6: ANÁLISIS DE OPERACIONES SQL
-- ============================================================================

PRINT '';
PRINT '========================================================================';
PRINT 'REPORTE 6: ANÁLISIS DE OPERACIONES SQL EN SPs AFECTADOS';
PRINT '========================================================================';
PRINT '';

-- Detectar tipo de operación (SELECT, INSERT, UPDATE, DELETE)
SELECT 
    StoredProcedure,
    PaisAfectado,
    CampoProblematico,
    CASE 
        WHEN FragmentoSQL LIKE '%SELECT%' + CampoProblematico + '%' THEN 'SELECT'
        WHEN FragmentoSQL LIKE '%INSERT%' + CampoProblematico + '%' THEN 'INSERT'
        WHEN FragmentoSQL LIKE '%UPDATE%SET%' + CampoProblematico + '%' THEN 'UPDATE'
        WHEN FragmentoSQL LIKE '%DELETE%' + CampoProblematico + '%' THEN 'DELETE'
        WHEN FragmentoSQL LIKE '%WHERE%' + CampoProblematico + '%' THEN 'WHERE/FILTER'
        ELSE 'OTRO'
    END AS [Tipo Operación],
    LEFT(FragmentoSQL, 80) + '...' AS [Fragmento]
FROM #SPsAfectados
ORDER BY 
    CASE 
        WHEN FragmentoSQL LIKE '%INSERT%' + CampoProblematico + '%' THEN 1
        WHEN FragmentoSQL LIKE '%UPDATE%SET%' + CampoProblematico + '%' THEN 2
        WHEN FragmentoSQL LIKE '%DELETE%' + CampoProblematico + '%' THEN 3
        WHEN FragmentoSQL LIKE '%WHERE%' + CampoProblematico + '%' THEN 4
        WHEN FragmentoSQL LIKE '%SELECT%' + CampoProblematico + '%' THEN 5
        ELSE 6
    END;

-- ============================================================================
-- EXPORTAR RESULTADOS A ARCHIVO (OPCIONAL)
-- ============================================================================

PRINT '';
PRINT '========================================================================';
PRINT 'EXPORTAR RESULTADOS';
PRINT '========================================================================';
PRINT '';
PRINT 'Para exportar resultados a CSV, ejecutar:';
PRINT '';
PRINT 'bcp "SELECT * FROM tempdb..#SPsAfectados" queryout "C:\Ciencia de Datos\comparacion\sps_afectados.csv" -c -t"," -S SERVIDOR -T';
PRINT '';
PRINT 'O usar SQL Server Management Studio:';
PRINT '  1. Ejecutar: SELECT * FROM #SPsAfectados';
PRINT '  2. Clic derecho en resultados → Save Results As...';
PRINT '  3. Guardar como: sps_afectados.csv';
PRINT '';

-- ============================================================================
-- RECOMENDACIONES FINALES
-- ============================================================================

PRINT '========================================================================';
PRINT 'RECOMENDACIONES DE CORRECCIÓN';
PRINT '========================================================================';
PRINT '';

DECLARE @TotalSPs int;
DECLARE @SPsColombia int;
DECLARE @SPsEcuador int;
DECLARE @SPsPeru int;

SELECT @TotalSPs = COUNT(DISTINCT StoredProcedure) FROM #SPsAfectados;
SELECT @SPsColombia = COUNT(DISTINCT StoredProcedure) FROM #SPsAfectados WHERE PaisAfectado = 'Colombia';
SELECT @SPsEcuador = COUNT(DISTINCT StoredProcedure) FROM #SPsAfectados WHERE PaisAfectado = 'Ecuador';
SELECT @SPsPeru = COUNT(DISTINCT StoredProcedure) FROM #SPsAfectados WHERE PaisAfectado = 'Peru';

PRINT 'TOTAL DE STORED PROCEDURES AFECTADOS: ' + CAST(@TotalSPs AS varchar);
PRINT '  - Fallan en Colombia: ' + CAST(@SPsColombia AS varchar);
PRINT '  - Fallan en Ecuador: ' + CAST(@SPsEcuador AS varchar);
PRINT '  - Fallan en Peru: ' + CAST(@SPsPeru AS varchar);
PRINT '';

PRINT 'ACCIONES INMEDIATAS:';
PRINT '';
PRINT '1. EJECUTAR script: alter_tables_correccion_critica.sql';
PRINT '   - Agrega columnas faltantes en cada país';
PRINT '   - Elimina el 100% de errores de "columna inexistente"';
PRINT '';
PRINT '2. MODIFICAR stored procedures con lógica condicional:';
PRINT '   - Para SPs que NO se puedan corregir con ALTER TABLE';
PRINT '   - Usar IF EXISTS para detectar columnas por país';
PRINT '';
PRINT '3. CREAR VERSIONES POR PAÍS:';
PRINT '   - SPs con lógica muy diferente entre países';
PRINT '   - Nombrar: sp_NombreSP_COL, sp_NombreSP_ECU, sp_NombreSP_PER';
PRINT '';
PRINT '4. AGREGAR TESTS AUTOMATIZADOS:';
PRINT '   - Test de compatibilidad antes de deploy';
PRINT '   - Validar existencia de columnas requeridas';
PRINT '';

-- ============================================================================
-- TEMPLATE DE CORRECCIÓN DE SP
-- ============================================================================

PRINT '';
PRINT '========================================================================';
PRINT 'TEMPLATE DE CORRECCIÓN PARA STORED PROCEDURES';
PRINT '========================================================================';
PRINT '';
PRINT '-- Ejemplo: SP que usa eExterior (falta en Colombia, Ecuador, Peru)';
PRINT '';
PRINT 'ALTER PROCEDURE dbo.sp_MiProcedimiento';
PRINT 'AS';
PRINT 'BEGIN';
PRINT '    -- Detectar si columna existe';
PRINT '    IF EXISTS (';
PRINT '        SELECT 1 FROM sys.columns ';
PRINT '        WHERE object_id = OBJECT_ID(''movGC_VtDocumentoVtaCab'')';
PRINT '        AND name = ''eExterior''';
PRINT '    )';
PRINT '    BEGIN';
PRINT '        -- Lógica CON eExterior (Chile)';
PRINT '        SELECT cDocumento, eExterior ';
PRINT '        FROM movGC_VtDocumentoVtaCab';
PRINT '        WHERE eExterior = 1;';
PRINT '    END';
PRINT '    ELSE';
PRINT '    BEGIN';
PRINT '        -- Lógica SIN eExterior (otros países)';
PRINT '        SELECT cDocumento, 0 AS eExterior ';
PRINT '        FROM movGC_VtDocumentoVtaCab;';
PRINT '    END';
PRINT 'END';
PRINT 'GO';
PRINT '';

PRINT '========================================================================';
PRINT 'ANÁLISIS FINALIZADO';
PRINT 'Fecha: ' + CONVERT(varchar, GETDATE(), 120);
PRINT '========================================================================';

-- Limpiar
DROP TABLE #SPsAfectados;
DROP TABLE #CamposFaltantes;

/*
================================================================================
INSTRUCCIONES DE USO:
================================================================================

1. EJECUTAR EN SQL SERVER MANAGEMENT STUDIO (SSMS):
   - Conectarse al servidor de CHILE (base de referencia)
   - Ejecutar este script completo
   - Revisar mensajes y resultados

2. INTERPRETAR RESULTADOS:
   - Reporte 1: Cuántos SPs fallan por país
   - Reporte 2: SPs más críticos (afectan varios países)
   - Reporte 3: Tablas más problemáticas
   - Reporte 4: Detalle completo para revisión manual
   - Reporte 5: Listados de SPs para revisión prioritaria
   - Reporte 6: Tipos de operaciones SQL afectadas

3. EXPORTAR RESULTADOS:
   - Usar botón "Save Results As..." en SSMS
   - O ejecutar comando bcp indicado en el script
   - Compartir CSV con equipo de desarrollo

4. ACCIONES POSTERIORES:
   - Ejecutar alter_tables_correccion_critica.sql
   - Modificar SPs identificados
   - Validar en ambiente de pruebas
   - Deploy a producción país por país

================================================================================
NOTAS IMPORTANTES:
================================================================================

- Este script NO modifica nada, solo ANALIZA
- Puede tomar varios minutos si hay muchos SPs
- Resultados se almacenan en tablas temporales (#SPsAfectados)
- Los "fragmentos" son aproximados (±50 caracteres alrededor del campo)
- Líneas aproximadas pueden variar ligeramente

================================================================================
*/
