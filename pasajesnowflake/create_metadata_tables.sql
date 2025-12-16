-- ===========================================
-- TABLAS DE METADATOS PARA GOVERNANCE
-- Implementación Fase 1
-- ===========================================
-- 
-- Propósito: Registrar todas las ejecuciones de pipelines ETL
--            para trazabilidad, auditoría y gobierno de datos
--
-- Uso: Ejecutar este script UNA VEZ en Snowflake
--      Luego los scripts Python registrarán automáticamente
--
-- Costo: $0 adicional (usa Snowflake existente)
-- ===========================================

-- Crear schema si no existe
CREATE SCHEMA IF NOT EXISTS DEV_LND.METADATA
    COMMENT = 'Schema para metadatos de governance y auditoría';

USE SCHEMA DEV_LND.METADATA;

-- ===========================================
-- 1. Tabla Principal: INGESTION_RUNS
-- ===========================================
-- Registra cada ejecución de pipeline ETL

CREATE TABLE IF NOT EXISTS INGESTION_RUNS (
    -- Identificadores
    EXECUTION_ID VARCHAR(36) PRIMARY KEY 
        COMMENT 'UUID único por ejecución',
    
    PAIS VARCHAR(3) NOT NULL
        COMMENT 'Código de país: CHI, COL, ECU, PER',
    
    TABLA_DESTINO VARCHAR(255) NOT NULL
        COMMENT 'Tabla de destino en Snowflake',
    
    -- Timing
    FECHA_INICIO TIMESTAMP_NTZ NOT NULL
        COMMENT 'Timestamp de inicio de ejecución',
    
    FECHA_FIN TIMESTAMP_NTZ
        COMMENT 'Timestamp de fin de ejecución',
    
    DURACION_SEGUNDOS FLOAT
        COMMENT 'Duración total en segundos',
    
    -- Usuario y versión
    USUARIO VARCHAR(100)
        COMMENT 'Usuario que ejecutó el proceso',
    
    GIT_SHA VARCHAR(40)
        COMMENT 'Hash del commit Git',
    
    RULES_HASH VARCHAR(64)
        COMMENT 'MD5 hash de archivos de reglas usados',
    
    -- Archivos procesados
    ARCHIVOS_ORIGEN ARRAY
        COMMENT 'Lista de archivos CSV procesados',
    
    TOTAL_ARCHIVOS INTEGER
        COMMENT 'Cantidad total de archivos',
    
    -- Métricas de datos
    FILAS_LEIDAS INTEGER DEFAULT 0
        COMMENT 'Total de filas leídas de fuente',
    
    FILAS_CARGADAS INTEGER DEFAULT 0
        COMMENT 'Total de filas cargadas exitosamente',
    
    FILAS_RECHAZADAS INTEGER DEFAULT 0
        COMMENT 'Filas rechazadas por errores',
    
    BYTES_PROCESADOS BIGINT
        COMMENT 'Tamaño total procesado en bytes',
    
    -- Estado
    ESTADO VARCHAR(20) NOT NULL
        COMMENT 'SUCCESS, FAILED, PARTIAL, RUNNING',
    
    ERROR_MESSAGE VARCHAR(4000)
        COMMENT 'Mensaje de error si ESTADO = FAILED',
    
    ERROR_STACK TEXT
        COMMENT 'Stack trace completo del error',
    
    -- Metadata adicional en JSON
    METADATA VARIANT
        COMMENT 'JSON con información adicional flexible',
    
    -- Audit fields
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
        COMMENT 'Timestamp de creación del registro',
    
    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
        COMMENT 'Timestamp de última actualización'
)
COMMENT = 'Registro de todas las ejecuciones de pipelines ETL';

-- ===========================================
-- 2. Tabla de Calidad de Datos: DATA_QUALITY_RESULTS
-- ===========================================
-- Registra resultados de validaciones de calidad

CREATE TABLE IF NOT EXISTS DATA_QUALITY_RESULTS (
    -- Identificadores
    DQ_ID VARCHAR(36) PRIMARY KEY
        COMMENT 'UUID único por validación',
    
    EXECUTION_ID VARCHAR(36) NOT NULL
        COMMENT 'FK a INGESTION_RUNS',
    
    TABLA VARCHAR(255) NOT NULL
        COMMENT 'Tabla validada',
    
    COLUMNA VARCHAR(255)
        COMMENT 'Columna validada (NULL si es validación de tabla)',
    
    -- Regla aplicada
    REGLA_ID VARCHAR(100) NOT NULL
        COMMENT 'Identificador de la regla',
    
    REGLA_TIPO VARCHAR(50) NOT NULL
        COMMENT 'Tipo: NULL_CHECK, RANGE, UNIQUE, FORMAT, CUSTOM',
    
    REGLA_DESCRIPCION VARCHAR(500)
        COMMENT 'Descripción legible de la regla',
    
    -- Resultados
    FILAS_EVALUADAS INTEGER NOT NULL
        COMMENT 'Cantidad de filas evaluadas',
    
    FILAS_CON_ERROR INTEGER DEFAULT 0
        COMMENT 'Filas que no pasaron la validación',
    
    FILAS_OK INTEGER GENERATED ALWAYS AS (FILAS_EVALUADAS - FILAS_CON_ERROR)
        COMMENT 'Filas que pasaron la validación',
    
    PORCENTAJE_ERROR FLOAT GENERATED ALWAYS AS (
        CASE 
            WHEN FILAS_EVALUADAS > 0 
            THEN (FILAS_CON_ERROR::FLOAT / FILAS_EVALUADAS * 100)
            ELSE 0 
        END
    ) COMMENT 'Porcentaje de error calculado',
    
    -- Ejemplos de valores inválidos
    VALORES_INVALIDOS ARRAY
        COMMENT 'Ejemplos de valores que fallaron (máximo 10)',
    
    -- Clasificación
    SEVERIDAD VARCHAR(20) NOT NULL
        COMMENT 'ERROR, WARNING, INFO',
    
    ESTADO VARCHAR(20) NOT NULL
        COMMENT 'PASS, FAIL',
    
    -- Timing
    FECHA_VALIDACION TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
        COMMENT 'Timestamp de la validación',
    
    -- Audit
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    
    -- Foreign key (informativa, Snowflake no enforcea)
    CONSTRAINT fk_execution 
        FOREIGN KEY (EXECUTION_ID) 
        REFERENCES INGESTION_RUNS(EXECUTION_ID)
)
COMMENT = 'Resultados de validaciones de calidad de datos';

-- ===========================================
-- 3. Tabla de Lineage: DATA_LINEAGE
-- ===========================================
-- Registra el flujo de datos desde origen hasta destino

CREATE TABLE IF NOT EXISTS DATA_LINEAGE (
    -- Identificadores
    LINEAGE_ID VARCHAR(36) PRIMARY KEY
        COMMENT 'UUID único por registro de lineage',
    
    EXECUTION_ID VARCHAR(36) NOT NULL
        COMMENT 'FK a INGESTION_RUNS',
    
    -- Origen
    TIPO_ORIGEN VARCHAR(50) NOT NULL
        COMMENT 'CSV, SQL_SERVER, API, MANUAL, OTRO',
    
    ORIGEN_PATH VARCHAR(500)
        COMMENT 'Path completo del archivo o endpoint',
    
    ORIGEN_SISTEMA VARCHAR(100)
        COMMENT 'Sistema origen (ej: ERP_CHILE, CRM_COLOMBIA)',
    
    ORIGEN_TABLA VARCHAR(255)
        COMMENT 'Tabla origen si aplica',
    
    -- Transformaciones aplicadas
    TRANSFORMACIONES ARRAY
        COMMENT 'Lista de transformaciones: ["normalize_columns", "apply_rules", "convert_types"]',
    
    REGLAS_APLICADAS ARRAY
        COMMENT 'IDs de reglas de transformación aplicadas',
    
    -- Destino
    DESTINO_DATABASE VARCHAR(100) NOT NULL
        COMMENT 'Base de datos destino',
    
    DESTINO_SCHEMA VARCHAR(100) NOT NULL
        COMMENT 'Schema destino',
    
    DESTINO_TABLA VARCHAR(255) NOT NULL
        COMMENT 'Tabla destino',
    
    -- Versiones
    VERSION_ORIGEN VARCHAR(50)
        COMMENT 'Versión del sistema origen',
    
    VERSION_DESTINO VARCHAR(50)
        COMMENT 'Versión del schema destino',
    
    -- Estadísticas
    FILAS_ORIGEN INTEGER
        COMMENT 'Filas en origen',
    
    FILAS_DESTINO INTEGER
        COMMENT 'Filas insertadas en destino',
    
    COLUMNAS_ORIGEN INTEGER
        COMMENT 'Cantidad de columnas en origen',
    
    COLUMNAS_DESTINO INTEGER
        COMMENT 'Cantidad de columnas en destino',
    
    -- Timing
    FECHA_LINEAGE TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    
    -- Audit
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    
    CONSTRAINT fk_lineage_execution 
        FOREIGN KEY (EXECUTION_ID) 
        REFERENCES INGESTION_RUNS(EXECUTION_ID)
)
COMMENT = 'Trazabilidad de flujo de datos (lineage)';

-- ===========================================
-- 4. Índices para Performance
-- ===========================================

-- INGESTION_RUNS
CREATE INDEX IF NOT EXISTS idx_ingestion_fecha 
    ON INGESTION_RUNS(FECHA_INICIO DESC)
    COMMENT 'Índice para búsquedas por fecha';

CREATE INDEX IF NOT EXISTS idx_ingestion_pais_tabla 
    ON INGESTION_RUNS(PAIS, TABLA_DESTINO, FECHA_INICIO DESC)
    COMMENT 'Índice para búsquedas por país y tabla';

CREATE INDEX IF NOT EXISTS idx_ingestion_estado 
    ON INGESTION_RUNS(ESTADO, FECHA_INICIO DESC)
    COMMENT 'Índice para filtrar por estado';

-- DATA_QUALITY_RESULTS
CREATE INDEX IF NOT EXISTS idx_dq_execution 
    ON DATA_QUALITY_RESULTS(EXECUTION_ID)
    COMMENT 'Índice para JOIN con INGESTION_RUNS';

CREATE INDEX IF NOT EXISTS idx_dq_tabla 
    ON DATA_QUALITY_RESULTS(TABLA, FECHA_VALIDACION DESC)
    COMMENT 'Índice para búsquedas por tabla';

-- DATA_LINEAGE
CREATE INDEX IF NOT EXISTS idx_lineage_execution 
    ON DATA_LINEAGE(EXECUTION_ID)
    COMMENT 'Índice para JOIN con INGESTION_RUNS';

CREATE INDEX IF NOT EXISTS idx_lineage_destino 
    ON DATA_LINEAGE(DESTINO_TABLA, FECHA_LINEAGE DESC)
    COMMENT 'Índice para búsquedas por tabla destino';

-- ===========================================
-- 5. Views de Consulta (Opcional - útiles)
-- ===========================================

-- View: Últimas 100 ejecuciones
CREATE OR REPLACE VIEW V_LAST_RUNS AS
SELECT 
    EXECUTION_ID,
    PAIS,
    TABLA_DESTINO,
    FECHA_INICIO,
    FECHA_FIN,
    DURACION_SEGUNDOS,
    ESTADO,
    FILAS_LEIDAS,
    FILAS_CARGADAS,
    USUARIO,
    ERROR_MESSAGE
FROM INGESTION_RUNS
ORDER BY FECHA_INICIO DESC
LIMIT 100;

-- View: Ejecuciones fallidas últimos 7 días
CREATE OR REPLACE VIEW V_FAILED_RUNS_RECENT AS
SELECT 
    EXECUTION_ID,
    PAIS,
    TABLA_DESTINO,
    FECHA_INICIO,
    ESTADO,
    ERROR_MESSAGE,
    USUARIO
FROM INGESTION_RUNS
WHERE ESTADO = 'FAILED'
  AND FECHA_INICIO >= DATEADD(day, -7, CURRENT_TIMESTAMP())
ORDER BY FECHA_INICIO DESC;

-- View: Resumen por tabla (últimos 30 días)
CREATE OR REPLACE VIEW V_TABLE_SUMMARY_30D AS
SELECT 
    TABLA_DESTINO,
    PAIS,
    COUNT(*) AS TOTAL_EJECUCIONES,
    COUNT(CASE WHEN ESTADO = 'SUCCESS' THEN 1 END) AS EXITOS,
    COUNT(CASE WHEN ESTADO = 'FAILED' THEN 1 END) AS FALLAS,
    AVG(DURACION_SEGUNDOS) AS DURACION_PROMEDIO_SEG,
    SUM(FILAS_CARGADAS) AS TOTAL_FILAS_CARGADAS,
    MAX(FECHA_INICIO) AS ULTIMA_EJECUCION
FROM INGESTION_RUNS
WHERE FECHA_INICIO >= DATEADD(day, -30, CURRENT_TIMESTAMP())
GROUP BY TABLA_DESTINO, PAIS
ORDER BY TOTAL_EJECUCIONES DESC;

-- ===========================================
-- 6. Grants (Permisos)
-- ===========================================

-- Dar permisos de lectura a rol de analistas
-- GRANT SELECT ON ALL TABLES IN SCHEMA DEV_LND.METADATA TO ROLE ANALYST_ROLE;
-- GRANT SELECT ON ALL VIEWS IN SCHEMA DEV_LND.METADATA TO ROLE ANALYST_ROLE;

-- Dar permisos de escritura a rol de ingestion
-- GRANT INSERT, UPDATE ON ALL TABLES IN SCHEMA DEV_LND.METADATA TO ROLE INGESTION_ROLE;

-- ===========================================
-- VALIDACIÓN Y TESTING
-- ===========================================

-- Test 1: Insertar ejecución de prueba
INSERT INTO INGESTION_RUNS (
    EXECUTION_ID,
    PAIS,
    TABLA_DESTINO,
    FECHA_INICIO,
    FECHA_FIN,
    DURACION_SEGUNDOS,
    USUARIO,
    GIT_SHA,
    RULES_HASH,
    ARCHIVOS_ORIGEN,
    TOTAL_ARCHIVOS,
    FILAS_LEIDAS,
    FILAS_CARGADAS,
    FILAS_RECHAZADAS,
    ESTADO,
    METADATA
)
VALUES (
    'test-' || UUID_STRING(),
    'CHI',
    'FACTURACION_CHILE_TEST',
    CURRENT_TIMESTAMP(),
    CURRENT_TIMESTAMP(),
    120.5,
    'OAFONTANA',
    'abc123def456',
    'md5hash123',
    ARRAY_CONSTRUCT('file1.csv', 'file2.csv'),
    2,
    1000,
    995,
    5,
    'SUCCESS',
    PARSE_JSON('{"test": true, "version": "1.0"}')
);

-- Test 2: Consultar ejecución de prueba
SELECT * FROM INGESTION_RUNS 
WHERE EXECUTION_ID LIKE 'test-%' 
ORDER BY CREATED_AT DESC 
LIMIT 1;

-- Test 3: Consultar views
SELECT * FROM V_LAST_RUNS LIMIT 5;
SELECT * FROM V_TABLE_SUMMARY_30D LIMIT 5;

-- Test 4: Limpiar datos de prueba
-- DELETE FROM INGESTION_RUNS WHERE EXECUTION_ID LIKE 'test-%';

-- ===========================================
-- FIN DEL SCRIPT
-- ===========================================

-- ✅ Tablas creadas y listas para usar
-- ✅ Índices creados para performance
-- ✅ Views creadas para consultas rápidas
-- 
-- Próximos pasos:
-- 1. Ejecutar este script en Snowflake (UNA VEZ)
-- 2. Actualizar pasajesnowflake/paso.py para registrar metadata
-- 3. Validar que funcione correctamente
--
-- Costo: $0 adicional (usa Snowflake existente)
-- Beneficio: Trazabilidad completa de todos los procesos ETL
