**AGENTS - Orquestación, Gobierno de Datos y Seguridad**

- **Propósito:**
  - Documento guía para describir los "agents" (procesos/servicios) que operan en este workspace, junto con recomendaciones prácticas de Gobierno de Datos y Seguridad para proyectos relacionados con ingestión y pasaje de datos a Snowflake, análisis y generación de vistas.

- **Alcance:**
  - Repositorios/Áreas detectadas en el workspace: `pasajesnowflake/`, `agentes/`, `analisis/`, `scripts_varios/`, `tablas/`, `datos/`, y scripts sueltos en la raíz (`paso.py`, `run_local_tests.py`, etc.).
  - Técnicas y tecnologías cubiertas: Polars, PyArrow, Parquet, Snowflake (connector), Python scripts, CSV pipelines.

**1. Agentes (Agents) - Tipos y responsabilidades**
- Ingestión (Ingest Agent)
  - Toma archivos fuente (CSV, Parquet) desde `CSV_SOURCE_DIR` y los convierte a formatos óptimos (Parquet) y los sube a stages en Snowflake.
  - Validaciones mínimas: esquema, recuento de filas, checksum/huella (md5) por archivo.
  - Implementación: `pasajesnowflake/paso.py` (funciones: `discover_csv_tables`, `read_csv_page`, `copy_parquet_batch`).

- Transformación (Transform Agent)
  - Aplica reglas de compatibilidad y transformaciones (tipo, normalización, sustituciones de nulos) antes del COPY/MERGE.
  - Implementación: `apply_compat_rules`, `apply_null_rules`.

- Calidad de Datos (DQ Agent)
  - Reglas de calidad (nulos, rangos, unicidad, cardinalidad) leídas desde CSVs de reglas (`agentes/analisis_nulos_GPCPR.csv`, `agentes/problemas_compatibilidad_GPCPR.csv`).
  - Genera reportes y métricas por ejecución (filas totales, filas con errores, % completitud).

- Orquestador (Coordinator)
  - Ejecuta jobs por tabla (secuencial o paralelo controlado por `MAX_WORKERS`).
  - Responsable de retries, backoff y retiros seguros de stage.

- Auditoría / Monitor (Audit Agent)
  - Registra metadatos de ejecución (timestamps, usuario, commit/git-hash, id de ejecución, archivos procesados, size, duración).
  - Exporta logs estructurados (JSON) a un almacenamiento accesible por SIEM o consola.

**2. Gobierno de Datos (Data Governance)**
- Catálogo y Metadatos
  - Mantener un catálogo (puede ser un JSON o una tabla en Snowflake) con `estructura_tabla.json` / `estructura_tablas.csv` como fuente inicial.
  - Para cada tabla/archivo guardar: nombre lógico, esquema (columnas+tipos), origen (path), frecuencia de carga, responsable/owner, SLAs.

- Lineage (Trazabilidad)
  - Registrar lineage por ejecución: archivo origen -> transformaciones aplicadas -> tabla destino en Snowflake.
  - Incluir versión de reglas usadas (hash del CSV de reglas) y commit del repositorio.

- Calidad y Reglas
  - Definir reglas canónicas en `agentes/` (CSV) e implementarlas en `load_rules()`.
  - Mantener resultados de validación por ejecución (tabla `data_quality_results` en Snowflake o CSV en `Cienciadatos_pdf/` para informes).

- Gobernanza de Esquemas
  - Evitar cambios silenciosos de schema: para cambios que afectan tipos o columnas, requerir PR y migración controlada (usar versiones de tablas `_v1`, `_v2` o alterar con DDL revisado).

- Retención y Archivado
  - Políticas por tabla (en `table_policies`): retención, purga, tiering (hot/cold), y copia en bucket/archivo para auditoría.

- Metadata mínima por ejecución
  - execution_id (uuid), user, timestamp, source_files, rows_in, rows_out, errors, rules_hash, git_sha.

**3. Seguridad (Security)**
- Gestión de secretos
  - NO guardar credenciales en el repo. Usar `python-dotenv` solo para desarrollo local; en producción usar secret stores (Azure Key Vault, AWS Secrets Manager, HashiCorp Vault) o variables CI.
  - Variables del entorno mínimas: `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`, `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE_CHI`, `SNOWFLAKE_SCHEMA_CHI`, `SNOWFLAKE_ROLE`.

- Principio de privilegio mínimo (Least Privilege)
  - Crear roles en Snowflake con permisos limitados: ingestion-role (COPY INTO, PUT a stage, SELECT en stage temporal), read-only roles para analistas, roles admin restringidos.

- Encriptación y transporte
  - Usar HTTPS/TLS para todas las comunicaciones. Snowflake ya cifra en tránsito y en reposo por defecto.
  - Para datos sensibles, aplicar enmascaramiento dinámico o columnas tokenizadas antes del persistir.

- Masking y PII
  - Identificar columnas PII y aplicar políticas de masking (Snowflake Dynamic Data Masking o generar versiones tokenizadas/anónimas).

- Auditoría y alertas
  - Habilitar logging de auditoría en Snowflake y enviar events críticos (fallos de COPY, accesos inusuales) a sistema de alertas.

- Seguridad en stages
  - Evitar stages públicos; si se usa `@~` (home) preferir stages nombrados con ACLs, y borrar/limpiar objetos temporales después de COPY o conservar logs si COPY falla.

**4. Operaciones y buenas prácticas**
- CI / PR
  - Validar cambios en scripts con `ruff`/`flake8` y tests (`pytest`) antes de merge.
  - PRs que cambien reglas o mapeos de tipos deben incluir un plan de migración de datos.

- Observabilidad
  - Logs estructurados (JSON) + métricas (conteo de filas, latencia) expuestas a Prometheus/Datadog o logs centralizados.

- Testing local
  - Tests de integración que usen un Snowflake Sandbox o un emulador (si no disponible, mockear con fakes o usar SQLite para flujos no-Snowflake).

- Runbooks
  - Documentar pasos de recuperación: limpiar stage, rerun con `--dry-run`, recrear tabla con DDL, restore desde backup.

**5. Templates y snippets útiles**
- Variables de entorno (ejemplo `.env` dev):
  - `SNOWFLAKE_ACCOUNT=xxx`
  - `SNOWFLAKE_USER=yyy`
  - `SNOWFLAKE_PASSWORD=zzz`
  - `SNOWFLAKE_WAREHOUSE=WH_X`
  - `SNOWFLAKE_DATABASE_CHI=DB`
  - `SNOWFLAKE_SCHEMA_CHI=SCHEMA`

- Comandos recomendados para instalar dependencias:
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```

- Ejemplo: crear role mínimo en Snowflake (SQL):
  ```sql
  CREATE ROLE ingestion_role;
  GRANT USAGE ON WAREHOUSE my_wh TO ROLE ingestion_role;
  GRANT USAGE ON DATABASE my_db TO ROLE ingestion_role;
  GRANT USAGE ON SCHEMA my_db.public TO ROLE ingestion_role;
  GRANT CREATE TABLE, INSERT, TRUNCATE, SELECT ON SCHEMA my_db.public TO ROLE ingestion_role;
  ```

**6. Recomendaciones inmediatas (prioritarias)**
- Implementar almacenamiento de metadatos (tabla `ingestion_runs`) para cada ejecución.
- Registrar `rules_hash` y `git_sha` en metadata para trazabilidad.
- Mover credenciales a secret store en producción; mantener `.env` solo para desarrollo con `.gitignore`.
- Agregar `--dry-run` y `--verbose` al orquestador para validación previa.
- Añadir test suite básica (`tests/test_paso.py`) que valide `infer_csv_schema`, `apply_compat_rules`, `apply_null_rules`.

**7. Optimización de Rendimiento y Memoria - ESTÁNDAR OBLIGATORIO**

**7.1 Queries SQL Server (pyodbc)**
- **SET NOCOUNT ON** - Reducir tráfico de red eliminando mensajes de conteo
- **SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED** - Evitar locks (alternativa global a NOLOCK)
- **INDEX(0) hints** - Forzar table scan cuando sea más eficiente que índices
- **OPTION (MAXDOP N)** - Paralelismo SQL Server (usar 4 cores: MAXDOP 4)
- **OPTION (OPTIMIZE FOR UNKNOWN)** - Evitar plan caching problemático con parámetros variables
- **WITH (NOLOCK)** en todas las consultas SELECT de reportes

**Ejemplo query optimizado:**
```sql
SET NOCOUNT ON;
SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;

SELECT columna1, columna2
FROM tabla WITH (NOLOCK, INDEX(0))
WHERE fecha BETWEEN @inicio AND @fin
OPTION (MAXDOP 4, OPTIMIZE FOR UNKNOWN);
```

**7.2 Python - Gestión de Memoria**
- **fetchmany(chunk_size)** en vez de fetchall() - **Reduce memoria 70-80%**
- **chunk_size recomendado:**
  - Datasets grandes (>100K): `chunk_size=5000`
  - Datasets pequeños (<50K): `chunk_size=50000`
  - Default balanceado: `chunk_size=10000`

**Ejemplo código optimizado:**
```python
def consultar_datos(conexion, query, params, chunk_size=10000):
    cursor = conexion.cursor()
    cursor.execute(query, params)
    
    rows = []
    while True:
        chunk = cursor.fetchmany(chunk_size)
        if not chunk:
            break
        rows.extend(chunk)
    
    cursor.close()
    return rows
```

**7.3 Conexiones - NO usar @st.cache_resource**
- Evitar cache de conexiones SQL en Streamlit
- Cada ejecución debe crear y cerrar su propia conexión
- Previene errores: "Connection is busy with results"

**Ejemplo conexión sin cache:**
```python
def get_connection(pais):  # SIN @st.cache_resource
    conn = pyodbc.connect(conn_str)
    return conn

# Uso
conn = get_connection(pais)
try:
    # usar conexión
    cursor = conn.cursor()
    # ...
finally:
    cursor.close()
    conn.close()  # Siempre cerrar
```

**7.4 Impacto Esperado**
| Métrica | Mejora |
|---------|--------|
| Memoria pico | -70-80% |
| Velocidad SQL | +20-40% |
| Red/Locks | -30% |
| Estabilidad | +Alta (consistente) |

**7.5 Scripts que DEBEN aplicar este estándar**
- ✅ `rpt_ventas_unico_query.py` - Implementado 2025-12-11
- ✅ `app_reporte_ventas_multipais.py` - Implementado 2025-12-11
- ⏳ `app_reportes_sql.py` - Pendiente aplicar
- ⏳ Todos los scripts de consulta SQL en `otros_datos/`
- ⏳ Todos los scripts de extracción en `pasajesnowflake/`

---

**8. Próximos pasos sugeridos**
- Crear `ingestion_runs` en Snowflake y modificar `paso.py` para insertar un registro por ejecución.
- Añadir CI que ejecute `run_local_tests.py` en un runner con dependencias pinedas.
- Implementar alertas para errores críticos en COPY/MERGE y fallos repetidos (exceder `MAX_RETRIES`).
- **Aplicar estándar de optimización (Sección 7) a todos los scripts SQL existentes**

---
*Documento actualizado: 2025-12-11 - Añadidas optimizaciones SQL/Python estándar obligatorias*
