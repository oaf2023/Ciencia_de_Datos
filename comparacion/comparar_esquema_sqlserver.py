# ============================================================
# Nombre   : comparar_esquemas_sqlserver.py
# Fecha    : 2025-11-11
# Utilidad : Comparar estructuras de tablas específicas entre
#            múltiples servidores SQL Server, generando:
#            - estructura_referencia.csv (esquema baseline)
#            - no_coincide.csv (diferencias por servidor)
#            Solo considera las tablas listadas en
#            tablas_a_comparar.csv (columna: nombre_tabla).
# ============================================================

import os
import sys
from dataclasses import dataclass
from typing import Dict, Tuple, List, Optional

import pandas as pd
from sqlalchemy import create_engine
from urllib.parse import quote_plus

# ------------------------------------------------------------
# Concurrencia: usar ThreadPoolExecutor si está disponible
# ------------------------------------------------------------
try:
    from concurrent.futures import ThreadPoolExecutor, as_completed  # type: ignore
    IS_CONCURRENT: bool = True
except Exception:
    IS_CONCURRENT = False

# Logging básico
import logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
log = logging.getLogger(__name__)


# ------------------------------------------------------------
# Configuración de servidores
# ------------------------------------------------------------
@dataclass
class SqlServerConfig:
    name: str           # Alias lógico del servidor
    server: str         # host\instancia
    database: str
    user: str
    password: str
    driver: str = "ODBC Driver 17 for SQL Server"
    trust_certificate: bool = True


def _override_config_from_env(config: SqlServerConfig, prefix: str) -> SqlServerConfig:
    """Override config fields from environment variables.
    Env vars: {PREFIX}_SERVER, {PREFIX}_DATABASE, {PREFIX}_USER, {PREFIX}_PASSWORD,
    {PREFIX}_DRIVER, {PREFIX}_TRUST_CERT (true/false)
    """
    prefix = prefix.upper()
    server = os.getenv(f"{prefix}_SERVER") or config.server
    database = os.getenv(f"{prefix}_DATABASE") or config.database
    user = os.getenv(f"{prefix}_USER") or config.user
    password = os.getenv(f"{prefix}_PASSWORD") or config.password
    driver = os.getenv(f"{prefix}_DRIVER") or config.driver
    trust_env = os.getenv(f"{prefix}_TRUST_CERT")
    if trust_env is None:
        trust_certificate = config.trust_certificate
    else:
        trust_certificate = str(trust_env).lower() in ("1", "true", "yes")
    if (
        server != config.server
        or database != config.database
        or user != config.user
        or password != config.password
        or driver != config.driver
    ):
        log.info("Overriding config for %s from environment variables", prefix)
    return SqlServerConfig(
        name=config.name,
        server=server,
        database=database,
        user=user,
        password=password,
        driver=driver,
        trust_certificate=trust_certificate,
    )


# Servidor de referencia (esquema completo “correcto”)
SERVER_REFERENCIA = SqlServerConfig(
    name="REFERENCIA",
    server=r"IBMSQLN1\DynamicsChile",   # ajustar si hace falta
    database="GPCPR",
    user="rdgp",
    password="P3muGP@386x",
)

# Servidores destino a comparar contra la referencia
SERVERS_TARGET = [
    # Ejemplos: completar con tus servidores reales
    SqlServerConfig(
        name="Colombia",
        server=r"IBMSQLN1\DynamicsColombia",   # ajustar si hace falta
        database="GPCOP",
        user="rdgp",
        password="P3muGP@386x",
    ),
    SqlServerConfig(
        name="Ecuador",
        server=r"IBMSQLN1\DynamicsEcuador",   # ajustar si hace falta
        database="GPECP",
        user="rdgp",
        password="P3muGP@386x",
    ),
    SqlServerConfig(
        name="Peru",
        server=r"IBMSQLN1\DynamicsPeru",   # ajustar si hace falta
        database="GPPER",
        user="rdgp",
        password="P3ruGP@386x",
    ),
    # Agregar más si corresponde...
]

# Directorio de salida y archivo de tablas
BASE_DIR = r"C:\Ciencia de Datos\comparacion"
os.makedirs(BASE_DIR, exist_ok=True)

CSV_TABLAS = os.path.join(BASE_DIR, "tablas_a_comparar.csv")
CSV_REFERENCIA = os.path.join(BASE_DIR, "estructura_referencia.csv")
CSV_NO_COINCIDE = os.path.join(BASE_DIR, "no_coincide.csv")
LOG_RESUMEN = os.path.join(BASE_DIR, "resumen_comparacion.log")
CSV_ESTRUCTURA_COMPLETA = os.path.join(BASE_DIR, "estructura_completa_todos_paises.csv")


# ------------------------------------------------------------
# Utilidades de conexión
# ------------------------------------------------------------
def build_engine(config: SqlServerConfig):
    odbc_str = (
        f"DRIVER={config.driver};"
        f"SERVER={config.server};"
        f"DATABASE={config.database};"
        f"UID={config.user};PWD={config.password};"
        f"TrustServerCertificate={'Yes' if config.trust_certificate else 'No'};"
    )
    conn_str = "mssql+pyodbc:///?odbc_connect=" + quote_plus(odbc_str)
    try:
        engine = create_engine(conn_str)
    except Exception as e:
        log.error(
            "Error creando engine para server %s@%s: %s",
            config.name,
            config.server,
            e,
        )
        raise
    return engine


# ------------------------------------------------------------
# Lectura de estructura desde INFORMATION_SCHEMA.COLUMNS
# ------------------------------------------------------------
SCHEMA_QUERY = """
SELECT 
    TABLE_SCHEMA      AS table_schema,
    TABLE_NAME        AS table_name,
    COLUMN_NAME       AS column_name,
    DATA_TYPE         AS data_type,
    CHARACTER_MAXIMUM_LENGTH AS char_max_length,
    NUMERIC_PRECISION AS numeric_precision,
    NUMERIC_SCALE     AS numeric_scale,
    IS_NULLABLE       AS is_nullable
FROM INFORMATION_SCHEMA.COLUMNS
{where_clause}
ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION;
"""


def load_schema(
    engine,
    table_filter: Optional[List[Tuple[Optional[str], str]]] = None,
) -> pd.DataFrame:
    """
    Lee el esquema (columnas) del servidor indicado.
    - Si table_filter es None → todas las tablas.
    - Si no, filtra por lista de (schema, table_name):
        * schema = None → solo filtra por nombre de tabla.
        * schema != None → filtra por schema y nombre.
    """
    try:
        if table_filter:
            conditions = []
            params: List[str] = []
            for schema, table in table_filter:
                if schema:
                    conditions.append("(TABLE_SCHEMA = ? AND TABLE_NAME = ?)")
                    params.extend([schema, table])
                else:
                    conditions.append("(TABLE_NAME = ?)")
                    params.append(table)
            where_clause = "WHERE " + " OR ".join(conditions)
            query = SCHEMA_QUERY.format(where_clause=where_clause)
            df = pd.read_sql(query, engine, params=tuple(params))
        else:
            query = SCHEMA_QUERY.format(where_clause="")
            df = pd.read_sql(query, engine)
    except Exception as e:
        log.error("Error ejecutando consulta de esquema: %s", e)
        raise

    # Normalización de campos
    df["data_type"] = df["data_type"].str.lower()
    df["char_max_length"] = pd.to_numeric(df["char_max_length"], errors="coerce")
    df["numeric_precision"] = pd.to_numeric(df["numeric_precision"], errors="coerce")
    df["numeric_scale"] = pd.to_numeric(df["numeric_scale"], errors="coerce")
    df["is_nullable"] = df["is_nullable"].str.upper()
    return df


# ------------------------------------------------------------
# Lectura de tablas a comparar desde CSV
# ------------------------------------------------------------
def load_tablas_a_comparar(path: str) -> List[str]:
    """
    Lee tablas_a_comparar.csv (columna: nombre_tabla) y devuelve
    la lista de nombres de tabla a considerar.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"No se encontró el archivo de tablas a comparar: {path}"
        )
    df = pd.read_csv(path)
    if "nombre_tabla" not in df.columns:
        raise ValueError(
            "El archivo tablas_a_comparar.csv debe tener una columna 'nombre_tabla'."
        )
    tablas = (
        df["nombre_tabla"]
        .astype(str)
        .str.strip()
        .dropna()
        .unique()
        .tolist()
    )
    return tablas


# ------------------------------------------------------------
# Construir baseline (referencia) solo para esas tablas
# ------------------------------------------------------------
def build_baseline(config: SqlServerConfig) -> pd.DataFrame:
    log.info("🔍 Leyendo estructura desde servidor de referencia: %s", config.name)
    tablas = load_tablas_a_comparar(CSV_TABLAS)
    log.info("   Tablas a comparar (desde CSV): %s", tablas)

    # Permitir override por variables de entorno: REF_SERVER, REF_DATABASE, etc.
    config = _override_config_from_env(config, "REF")

    engine = build_engine(config)

    # Filtro: schema = None, nombre de tabla como viene
    table_filter = [(None, t) for t in tablas]

    with engine.begin() as conn:
        df = load_schema(conn, table_filter=table_filter)

    df.insert(0, "server", config.name)
    df.to_csv(CSV_REFERENCIA, index=False, encoding="utf-8-sig")
    log.info("✅ Estructura de referencia exportada a: %s", CSV_REFERENCIA)
    return df


# ------------------------------------------------------------
# Estructuras en memoria para comparación
# ------------------------------------------------------------
ColumnKey = Tuple[str, str, str]  # (schema, table, column)


@dataclass
class ColumnDef:
    data_type: str
    char_max_length: Optional[int]
    numeric_precision: Optional[int]
    numeric_scale: Optional[int]
    is_nullable: str

    def __str__(self) -> str:
        parts = [self.data_type]
        if self.char_max_length is not None and not pd.isna(self.char_max_length):
            parts.append(f"len={int(self.char_max_length)}")
        if self.numeric_precision is not None and not pd.isna(self.numeric_precision):
            parts.append(f"prec={int(self.numeric_precision)}")
        if self.numeric_scale is not None and not pd.isna(self.numeric_scale):
            parts.append(f"scale={int(self.numeric_scale)}")
        parts.append(f"nullable={self.is_nullable}")
        return "|".join(parts)


def df_to_dict(df: pd.DataFrame) -> Dict[ColumnKey, ColumnDef]:
    mapping: Dict[ColumnKey, ColumnDef] = {}
    # itertuples es más rápido que iterrows
    for r in df.itertuples(index=False):
        key = (r.table_schema, r.table_name, r.column_name)
        mapping[key] = ColumnDef(
            data_type=r.data_type,
            char_max_length=r.char_max_length,
            numeric_precision=r.numeric_precision,
            numeric_scale=r.numeric_scale,
            is_nullable=r.is_nullable,
        )
    return mapping


def df_tables(df: pd.DataFrame) -> List[Tuple[str, str]]:
    # Usar operaciones de pandas para eficiencia
    pairs = df[["table_schema", "table_name"]].drop_duplicates()
    return sorted([tuple(x) for x in pairs.values.tolist()])


# ------------------------------------------------------------
# Comparación de esquemas
# ------------------------------------------------------------
def compare_server_schema(
    baseline_df: pd.DataFrame,
    baseline_map: Dict[ColumnKey, ColumnDef],
    target_config: SqlServerConfig,
) -> pd.DataFrame:
    """
    Compara el esquema de target_config contra baseline_df/baseline_map,
    únicamente para las tablas presentes en baseline_df.
    Devuelve un DataFrame con las diferencias detectadas.
    """
    log.info("🔄 Comparando servidor: %s", target_config.name)
    # Permitir override por variables de entorno: TARGET_<NAME>_SERVER, etc.
    target_config = _override_config_from_env(target_config, f"TARGET_{target_config.name.upper()}")
    engine = build_engine(target_config)
    tables_ref = df_tables(baseline_df)  # (schema, table_name) concretos

    # Armamos filtro para target con schema conocido
    table_filter = [(schema, table) for (schema, table) in tables_ref]

    with engine.begin() as conn:
        target_df = load_schema(conn, table_filter=table_filter)

    target_map = df_to_dict(target_df)

    rows_diff: List[Dict[str, object]] = []

    # 1) Recorrer columnas baseline (lo que *debería* existir)
    baseline_keys = set(baseline_map.keys())
    for (schema, table, column), base_def in baseline_map.items():
        key = (schema, table, column)
        tgt_def = target_map.get(key)
        if tgt_def is None:
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "COLUMN_MISSING",
                "baseline_value": str(base_def),
                "target_value": None,
            })
            continue

        if base_def.data_type != tgt_def.data_type:
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "TYPE_MISMATCH",
                "baseline_value": base_def.data_type,
                "target_value": tgt_def.data_type,
            })

        if (base_def.char_max_length or 0) != (tgt_def.char_max_length or 0):
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "LENGTH_MISMATCH",
                "baseline_value": base_def.char_max_length,
                "target_value": tgt_def.char_max_length,
            })

        if (base_def.numeric_precision or 0) != (tgt_def.numeric_precision or 0):
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "PRECISION_MISMATCH",
                "baseline_value": base_def.numeric_precision,
                "target_value": tgt_def.numeric_precision,
            })

        if (base_def.numeric_scale or 0) != (tgt_def.numeric_scale or 0):
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "SCALE_MISMATCH",
                "baseline_value": base_def.numeric_scale,
                "target_value": tgt_def.numeric_scale,
            })

        if base_def.is_nullable != tgt_def.is_nullable:
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "NULLABLE_MISMATCH",
                "baseline_value": base_def.is_nullable,
                "target_value": tgt_def.is_nullable,
            })

    # 2) Columnas extra en target
    for (schema, table, column), tgt_def in target_map.items():
        key = (schema, table, column)
        if key not in baseline_keys:
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "COLUMN_EXTRA",
                "baseline_value": None,
                "target_value": str(tgt_def),
            })

    return pd.DataFrame(rows_diff)


# ------------------------------------------------------------
# Orquestador principal
# ------------------------------------------------------------
def generar_log_resumen(baseline_df: pd.DataFrame, diffs_list: List[pd.DataFrame], log_path: str):
    """Genera un archivo .log con resumen de la comparación"""
    with open(log_path, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("RESUMEN DE COMPARACIÓN DE ESTRUCTURAS SQL SERVER\n")
        f.write(f"Fecha: {pd.Timestamp.now()}\n")
        f.write("="*80 + "\n\n")
        
        # Resumen de tablas analizadas
        tablas_ref = baseline_df[['table_schema', 'table_name']].drop_duplicates()
        f.write(f"📊 TABLAS ANALIZADAS: {len(tablas_ref)}\n")
        f.write("-" * 80 + "\n")
        for _, row in tablas_ref.iterrows():
            f.write(f"  • {row['table_schema']}.{row['table_name']}\n")
        f.write("\n")
        
        # Resumen por servidor
        if diffs_list:
            df_all_diffs = pd.concat(diffs_list, ignore_index=True)
            
            f.write("="*80 + "\n")
            f.write("🔍 RESUMEN DE DIFERENCIAS POR SERVIDOR\n")
            f.write("="*80 + "\n\n")
            
            for server in df_all_diffs['server_target'].unique():
                df_server = df_all_diffs[df_all_diffs['server_target'] == server]
                
                f.write(f"\n{'─'*80}\n")
                f.write(f"SERVIDOR: {server}\n")
                f.write(f"{'─'*80}\n")
                
                # Resumen por tipo de problema
                issue_counts = df_server['issue_type'].value_counts()
                f.write(f"\nTotal de diferencias: {len(df_server)}\n\n")
                
                f.write("Desglose por tipo:\n")
                for issue_type, count in issue_counts.items():
                    f.write(f"  • {issue_type}: {count}\n")
                
                # Detalle de campos faltantes
                missing = df_server[df_server['issue_type'] == 'COLUMN_MISSING']
                if not missing.empty:
                    f.write(f"\n⚠️  CAMPOS FALTANTES ({len(missing)}):\n")
                    for _, row in missing.iterrows():
                        f.write(f"  - {row['table_schema']}.{row['table_name']}.{row['column_name']}\n")
                        f.write(f"    Esperado: {row['baseline_value']}\n")
                
                # Detalle de campos extra
                extra = df_server[df_server['issue_type'] == 'COLUMN_EXTRA']
                if not extra.empty:
                    f.write(f"\n➕ CAMPOS EXTRA ({len(extra)}):\n")
                    for _, row in extra.iterrows():
                        f.write(f"  - {row['table_schema']}.{row['table_name']}.{row['column_name']}\n")
                        f.write(f"    Definición: {row['target_value']}\n")
                
                # Diferencias de tipo
                type_diff = df_server[df_server['issue_type'] == 'TYPE_MISMATCH']
                if not type_diff.empty:
                    f.write(f"\n🔄 DIFERENCIAS DE TIPO ({len(type_diff)}):\n")
                    for _, row in type_diff.iterrows():
                        f.write(f"  - {row['table_schema']}.{row['table_name']}.{row['column_name']}\n")
                        f.write(f"    Chile: {row['baseline_value']} → {server}: {row['target_value']}\n")
                
                # Diferencias de longitud
                length_diff = df_server[df_server['issue_type'] == 'LENGTH_MISMATCH']
                if not length_diff.empty:
                    f.write(f"\n📏 DIFERENCIAS DE LONGITUD ({len(length_diff)}):\n")
                    for _, row in length_diff.iterrows():
                        f.write(f"  - {row['table_schema']}.{row['table_name']}.{row['column_name']}\n")
                        f.write(f"    Chile: {row['baseline_value']} → {server}: {row['target_value']}\n")
                
                # Diferencias de precisión numérica
                prec_diff = df_server[df_server['issue_type'] == 'PRECISION_MISMATCH']
                if not prec_diff.empty:
                    f.write(f"\n🔢 DIFERENCIAS DE PRECISIÓN ({len(prec_diff)}):\n")
                    for _, row in prec_diff.iterrows():
                        f.write(f"  - {row['table_schema']}.{row['table_name']}.{row['column_name']}\n")
                        f.write(f"    Chile: {row['baseline_value']} → {server}: {row['target_value']}\n")
                
                # Diferencias de nullable
                null_diff = df_server[df_server['issue_type'] == 'NULLABLE_MISMATCH']
                if not null_diff.empty:
                    f.write(f"\n🚫 DIFERENCIAS DE NULLABLE ({len(null_diff)}):\n")
                    for _, row in null_diff.iterrows():
                        f.write(f"  - {row['table_schema']}.{row['table_name']}.{row['column_name']}\n")
                        f.write(f"    Chile: {row['baseline_value']} → {server}: {row['target_value']}\n")
            
            # Resumen final
            f.write("\n" + "="*80 + "\n")
            f.write("📈 RESUMEN GENERAL\n")
            f.write("="*80 + "\n")
            
            total_servidores = df_all_diffs['server_target'].nunique()
            total_diferencias = len(df_all_diffs)
            
            f.write(f"\nServidores comparados: {total_servidores}\n")
            f.write(f"Total de diferencias encontradas: {total_diferencias}\n\n")
            
            # Ranking de servidores por diferencias
            f.write("Ranking de servidores (por número de diferencias):\n")
            server_counts = df_all_diffs['server_target'].value_counts()
            for i, (server, count) in enumerate(server_counts.items(), 1):
                f.write(f"  {i}. {server}: {count} diferencias\n")
            
        else:
            f.write("✅ NO SE ENCONTRARON DIFERENCIAS\n")
            f.write("Todos los servidores tienen estructuras idénticas a Chile.\n")
        
        f.write("\n" + "="*80 + "\n")
        f.write("FIN DEL REPORTE\n")
        f.write("="*80 + "\n")


def main():
    # Validar que las credenciales estén configuradas
    if "<undefined>" in [SERVER_REFERENCIA.server, SERVER_REFERENCIA.database, SERVER_REFERENCIA.user, SERVER_REFERENCIA.password]:
        log.error("❌ Credenciales de referencia no configuradas. Véase README.md y configure variables de entorno.")
        sys.exit(1)

    # 1) Construir baseline desde servidor de referencia
    log.info("="*60)
    log.info("INICIANDO COMPARACIÓN DE ESTRUCTURAS SQL SERVER")
    log.info("="*60)
    baseline_df = build_baseline(SERVER_REFERENCIA)
    baseline_map = df_to_dict(baseline_df)

    # 2) Comparar contra cada servidor target y recolectar estructuras completas
    diffs_list: List[pd.DataFrame] = []
    all_structures: List[pd.DataFrame] = [baseline_df]  # Incluir Chile

    if IS_CONCURRENT and SERVERS_TARGET:
        max_workers = min(8, max(1, len(SERVERS_TARGET)))
        log.info("🧵 Modo concurrente activado. workers=%s", max_workers)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_server = {
                executor.submit(
                    compare_server_schema, baseline_df, baseline_map, cfg
                ): cfg
                for cfg in SERVERS_TARGET
            }
            for future in as_completed(future_to_server):
                cfg = future_to_server[future]
                try:
                    df_diff = future.result()
                    diffs_list.append(df_diff)
                    
                    # También capturar la estructura completa del servidor
                    engine = build_engine(cfg)
                    tables_ref = df_tables(baseline_df)
                    table_filter = [(schema, table) for (schema, table) in tables_ref]
                    with engine.begin() as conn:
                        target_structure = load_schema(conn, table_filter=table_filter)
                    target_structure.insert(0, "server", cfg.name)
                    all_structures.append(target_structure)
                except Exception:
                    log.exception("❌ Error comparando servidor %s", cfg.name)
    else:
        log.info("▶ Modo secuencial (sin concurrencia).")
        for cfg in SERVERS_TARGET:
            try:
                df_diff = compare_server_schema(baseline_df, baseline_map, cfg)
                diffs_list.append(df_diff)
                
                # También capturar la estructura completa del servidor
                engine = build_engine(cfg)
                tables_ref = df_tables(baseline_df)
                table_filter = [(schema, table) for (schema, table) in tables_ref]
                with engine.begin() as conn:
                    target_structure = load_schema(conn, table_filter=table_filter)
                target_structure.insert(0, "server", cfg.name)
                all_structures.append(target_structure)
            except Exception:
                log.exception("❌ Error comparando servidor %s", cfg.name)

    # 3) Consolidar estructura completa de todos los países
    if all_structures:
        df_estructura_completa = pd.concat(all_structures, ignore_index=True)
        df_estructura_completa.to_csv(CSV_ESTRUCTURA_COMPLETA, index=False, encoding="utf-8-sig")
        log.info("📋 Estructura completa de todos los países exportada a: %s", CSV_ESTRUCTURA_COMPLETA)

    # 4) Consolidar y exportar diferencias
    if diffs_list:
        df_all = pd.concat(diffs_list, ignore_index=True)
        df_all.to_csv(CSV_NO_COINCIDE, index=False, encoding="utf-8-sig")
        log.warning("⚠ Diferencias detectadas exportadas a: %s", CSV_NO_COINCIDE)
    else:
        df_empty = pd.DataFrame(
            columns=[
                "server_target",
                "table_schema",
                "table_name",
                "column_name",
                "issue_type",
                "baseline_value",
                "target_value",
            ]
        )
        df_empty.to_csv(CSV_NO_COINCIDE, index=False, encoding="utf-8-sig")
        log.info("✅ No se detectaron diferencias de esquema.")
        log.info("(Se generó igualmente un CSV vacío en %s)", CSV_NO_COINCIDE)
    
    # 5) Generar log de resumen detallado
    generar_log_resumen(baseline_df, diffs_list, LOG_RESUMEN)
    log.info("📄 Log de resumen generado: %s", LOG_RESUMEN)
    
    log.info("="*60)
    log.info("✅ COMPARACIÓN FINALIZADA")
    log.info("="*60)
    log.info("\nArchivos generados:")
    log.info(f"  1. {CSV_REFERENCIA} - Estructura de referencia (Chile)")
    log.info(f"  2. {CSV_ESTRUCTURA_COMPLETA} - Estructura completa de todos los países")
    log.info(f"  3. {CSV_NO_COINCIDE} - Diferencias detectadas (CSV)")
    log.info(f"  4. {LOG_RESUMEN} - Resumen detallado (LOG)")
    log.info("="*60)


if __name__ == "__main__":
    main()
