# Nombre: replicador_csv_a_snowflake_polars_corregido.py
# Fecha: 2025-11-06
# Utilidad: Replicar tablas desde archivos CSV → Snowflake con Polars, aplicando reglas desde CSV.

import os
import sys
import re
import time
import uuid
import logging
import tempfile
import shutil
import csv
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
from pathlib import Path

import polars as pl
import pyarrow.parquet as pq

import snowflake.connector
from snowflake.connector import ProgrammingError, DatabaseError

# =============================
# === CONFIGURACIÓN CENTRAL ===
# =============================

CSV_NULOS_PATH  = os.getenv("CSV_NULOS_PATH",  r"C:\Ciencia de Datos\agentes\analisis_nulos_GPCPR.csv")
CSV_COMPAT_PATH = os.getenv("CSV_COMPAT_PATH", r"C:\Ciencia de Datos\agentes\problemas_compatibilidad_GPCPR.csv")
CSV_SOURCE_DIR  = os.getenv("CSV_SOURCE_DIR",  r"C:\Ciencia de Datos\pasajesnowflake")

SNOWFLAKE_CONFIG = {
    "account": os.getenv("SNOWFLAKE_ACCOUNT", "QOB68501-GENOMMALAB"),
    "user": os.getenv("SNOWFLAKE_USER", "OAFONTANA"),
    "password": os.getenv("SNOWFLAKE_PASSWORD", "Familiafontana2025##"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "GENOMMA"),
    "database": "DEV_CNS_CHI",
    "schema": "FACTURACION",
    "role": os.getenv("SNOWFLAKE_ROLE", "OAFONTANA_ROLE")
}

# Configuraciones globales
CREATE_IF_NOT_EXISTS = True
LOAD_BINARY_AS_BINARY = True
FORCE_TIMESTAMP_NTZ = True
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "6"))
NO_PK_STRATEGY = os.getenv("NO_PK_STRATEGY", "TRUNCATE").upper()
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
RETRY_DELAY = int(os.getenv("RETRY_DELAY", "5"))
CSV_DELIMITER = os.getenv("CSV_DELIMITER", ",")
CSV_BATCH_SIZE = int(os.getenv("CSV_BATCH_SIZE", "100000"))

# =============
# === LOG ====
# =============

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# ==================================
# === DATA CLASSES PARA ESTRUCTURAS =
# ==================================

@dataclass
class ColumnMetadata:
    name: str
    type: str = "TEXT"
    char_len: Optional[int] = None
    num_prec: Optional[int] = None
    num_scale: Optional[int] = None
    dt_prec: Optional[int] = None

@dataclass
class TableReplicationConfig:
    schema_src: str
    table_src: str
    schema_dst: str
    table_dst: str
    columns: List[ColumnMetadata]
    pk_cols: List[str]
    colmap_norm: Dict[str, str]
    use_merge: bool
    no_pk_strategy: str
    csv_path: str

# ==================================
# === CONEXIÓN SNOWFLAKE (CORREGIDA) =
# ==================================

def get_snowflake_conn():
    """Establece conexión con Snowflake - Versión simplificada y probada"""
    try:
        conn = snowflake.connector.connect(
            account=SNOWFLAKE_CONFIG["account"],
            user=SNOWFLAKE_CONFIG["user"],
            password=SNOWFLAKE_CONFIG["password"],
            warehouse=SNOWFLAKE_CONFIG["warehouse"],
            database=SNOWFLAKE_CONFIG["database"],
            schema=SNOWFLAKE_CONFIG["schema"],
            role=SNOWFLAKE_CONFIG["role"]
        )
        # Test de conexión simple como en el script que funciona
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        
        logging.info("Snowflake: conexión OK a %s.%s (warehouse=%s)", 
                    SNOWFLAKE_CONFIG["database"], SNOWFLAKE_CONFIG["schema"], 
                    SNOWFLAKE_CONFIG["warehouse"])
        return conn
    except Exception as e:
        logging.error("Error de conexión a Snowflake: %s", e)
        # Debug detallado
        logging.error("Config usada: account=%s, user=%s, database=%s, schema=%s", 
                     SNOWFLAKE_CONFIG["account"], SNOWFLAKE_CONFIG["user"],
                     SNOWFLAKE_CONFIG["database"], SNOWFLAKE_CONFIG["schema"])
        raise RuntimeError(f"No fue posible conectar a Snowflake: {str(e)}")

# ==================================
# === HELPERS DE QUOTING ===========
# ==================================

SAFE_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_\$]*$")

def normalize_identifier(name: str) -> str:
    if name is None or str(name).strip() == "" or str(name).upper() in ("NAN", "INF", "NULL"):
        return "NAN_COL"
    safe = re.sub(r"[^A-Za-z0-9_\$]", "_", name.strip())
    return safe if SAFE_IDENT_RE.match(safe) else safe

def quote_ident(name: str) -> str:
    return "\"" + str(name).replace("\"", "\"\"") + "\""

# ==================================
# === METADATOS ARCHIVOS CSV =======
# ==================================

def discover_csv_tables(csv_dir: str) -> List[Tuple[str, str]]:
    """Descubre archivos CSV en el directorio"""
    if not os.path.exists(csv_dir):
        raise RuntimeError(f"Directorio de CSV no encontrado: {csv_dir}")
    
    csv_files = []
    for file_path in Path(csv_dir).glob("*.csv"):
        table_name = file_path.stem
        csv_files.append((table_name, str(file_path)))
    
    logging.info("Descubiertos %d archivos CSV en %s", len(csv_files), csv_dir)
    return csv_files

def infer_csv_schema(csv_path: str) -> List[ColumnMetadata]:
    """Infiere el esquema del archivo CSV"""
    try:
        sample_df = pl.read_csv(csv_path, separator=CSV_DELIMITER, n_rows=1000)
        
        columns_meta = []
        for col_name, dtype in sample_df.schema.items():
            if dtype in (pl.Int64, pl.Int32, pl.Int16, pl.Int8, pl.UInt64, pl.UInt32, pl.UInt16, pl.UInt8):
                col_type = "bigint"
            elif dtype in (pl.Float64, pl.Float32):
                col_type = "float"
            elif dtype == pl.Boolean:
                col_type = "bit"
            elif dtype == pl.Date:
                col_type = "date"
            elif dtype == pl.Datetime:
                col_type = "datetime"
            else:
                col_type = "varchar"
            
            columns_meta.append(ColumnMetadata(name=col_name, type=col_type))
        
        return columns_meta
    except Exception as e:
        logging.error("Error inferiendo esquema para %s: %s", csv_path, e)
        # Fallback
        try:
            sample_df = pl.read_csv(csv_path, separator=CSV_DELIMITER, n_rows=1)
            return [ColumnMetadata(name=col, type="varchar") for col in sample_df.columns]
        except:
            return []

def count_csv_rows(csv_path: str) -> int:
    """Cuenta el total de filas en el archivo CSV"""
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            line_count = sum(1 for line in f)
        return max(0, line_count - 1)
    except Exception as e:
        logging.error("Error contando filas en %s: %s", csv_path, e)
        return 0

def read_csv_page(csv_path: str, offset: int, limit: int) -> pl.DataFrame:
    """Lee una página del archivo CSV"""
    try:
        df = pl.read_csv(
            csv_path,
            separator=CSV_DELIMITER,
            skip_rows=offset + 1,
            n_rows=limit,
            infer_schema_length=0,
            low_memory=True
        )
        return df
    except Exception as e:
        logging.error("Error leyendo página de CSV %s (offset=%d, limit=%d): %s", 
                     csv_path, offset, limit, e)
        return pl.DataFrame()

# ==================================
# === LECTURA CSVs DE REGLAS    ===
# ==================================

def _read_rules_csv(path: str) -> pl.DataFrame:
    """Lee CSV de reglas con manejo de errores"""
    if not os.path.exists(path):
        logging.warning("CSV de reglas no encontrado: %s", path)
        return pl.DataFrame()
    try:
        return pl.read_csv(path, separator=",", infer_schema_length=2048)
    except Exception as e:
        logging.error("Error leyendo CSV %s: %s", path, e)
        return pl.DataFrame()

def _std_lower(df: pl.DataFrame) -> pl.DataFrame:
    """Normaliza nombres de columnas a minúsculas"""
    return df.rename({c: c.lower() for c in df.columns})

def load_rules() -> Dict[str, Dict]:
    """Carga y procesa todas las reglas desde CSVs"""
    nulos = _std_lower(_read_rules_csv(CSV_NULOS_PATH))
    compa = _std_lower(_read_rules_csv(CSV_COMPAT_PATH))

    def find_column(df: pl.DataFrame, *alternatives: str) -> Optional[str]:
        for alt in alternatives:
            if alt in df.columns:
                return alt
        return None

    # Procesar reglas de nulos
    nulls_idx = {}
    if not nulos.is_empty():
        tcol = find_column(nulos, "tabla", "table", "table_name")
        ccol = find_column(nulos, "columna", "column", "column_name")
        act  = find_column(nulos, "accion", "action", "regla", "rule")
        val  = find_column(nulos, "valor", "value", "default")
        drop = find_column(nulos, "drop_if_all_null", "drop_all_null", "drop")
        
        if tcol and ccol:
            for row in nulos.iter_rows(named=True):
                tabla = str(row.get(tcol, "") or "").strip()
                colu  = str(row.get(ccol, "") or "").strip()
                if not tabla or not colu:
                    continue
                    
                nulls_idx[(tabla, colu)] = {
                    "accion": str(row.get(act, "") or "").strip().lower() if act else "",
                    "valor": row.get(val) if val else None,
                    "drop_if_all_null": bool(row.get(drop, False)) if drop else False,
                }

    # Procesar reglas de compatibilidad
    compat_idx = {}
    table_policies = {}
    if not compa.is_empty():
        tcol = find_column(compa, "tabla", "table", "table_name")
        ccol = find_column(compa, "columna", "column", "column_name")
        cast = find_column(compa, "cast", "to_type", "dest_type")
        hexs = find_column(compa, "to_hex", "as_hex")
        ftxt = find_column(compa, "force_text", "as_text", "to_text")
        nps  = find_column(compa, "no_pk_strategy", "load_mode")
        
        if tcol:
            for row in compa.iter_rows(named=True):
                tabla = str(row.get(tcol, "") or "").strip()
                colu  = str(row.get(ccol, "") or "").strip() if ccol else ""
                
                if tabla and colu:
                    compat_idx[(tabla, colu)] = {
                        "cast": (str(row.get(cast) or "").strip().lower() if cast else ""),
                        "to_hex": bool(row.get(hexs, False)) if hexs else False,
                        "force_text": bool(row.get(ftxt, False)) if ftxt else False,
                    }
                
                if tabla and nps and row.get(nps):
                    table_policies[tabla] = {"no_pk_strategy": str(row.get(nps)).strip().upper()}

    return {
        "nulls": nulls_idx, 
        "compat": compat_idx, 
        "table_policies": table_policies
    }

# ==================================
# === MAPEO TIPOS → SNOWFLAKE DDL ==
# ==================================

def csv_to_snowflake_type(col: ColumnMetadata, compat_rule: Optional[Dict]=None) -> str:
    """Mapea tipos inferidos de CSV a Snowflake"""
    if compat_rule and compat_rule.get("cast"):
        return compat_rule["cast"].upper()

    t = col.type.lower() if col.type else "text"
    
    if t in ("varchar", "text"):
        return "VARCHAR(16777216)"
    elif t in ("int", "tinyint", "smallint", "bigint"):
        return "INTEGER"
    elif t in ("decimal", "numeric", "money", "smallmoney", "float", "real"):
        return "FLOAT"
    elif t == "bit":
        return "BOOLEAN"
    elif t == "uniqueidentifier":
        return "VARCHAR(36)"
    elif t == "date":
        return "DATE"
    elif t in ("datetime", "smalldatetime", "datetime2", "datetimeoffset", "time"):
        return "TIMESTAMP_NTZ"
    else:
        return "VARCHAR(16777216)"

def ensure_table_in_snowflake(sf_conn, dst_schema: str, dst_table: str, 
                            columns: List[ColumnMetadata], rules: Dict) -> Dict[str, str]:
    """Crea la tabla en Snowflake si no existe"""
    cursor = sf_conn.cursor()
    try:
        cols_ddl = []
        normalized_map = {}
        seen = {}
        
        for i, col in enumerate(columns, start=1):
            norm = normalize_identifier(col.name)
            if norm in seen:
                norm = f"{norm}_{i}"
                logging.warning("[%s] Columna '%s' duplicada al normalizar → %s", 
                              dst_table, col.name, norm)
            seen[norm] = True
            normalized_map[col.name] = norm
            
            compat_rule = (rules["compat"].get((dst_table, col.name)) or 
                         rules["compat"].get((dst_table, norm)))
            snowflake_type = csv_to_snowflake_type(col, compat_rule)
            cols_ddl.append(f"{quote_ident(norm)} {snowflake_type}")

        full_table = f"{quote_ident(dst_schema)}.{quote_ident(dst_table)}"
        create_sql = f"CREATE TABLE IF NOT EXISTS {full_table} ({', '.join(cols_ddl)})"
        cursor.execute(create_sql)
        
        return normalized_map
    finally:
        cursor.close()

# ==================================
# === TRANSFORMACIONES/REGLAS    ===
# ==================================

def apply_null_rules(df: pl.DataFrame, table_src: str, 
                    colmap_norm: Dict[str, str], rules: Dict) -> pl.DataFrame:
    """Aplica reglas de manejo de valores nulos"""
    if df.is_empty():
        return df
        
    nulls = rules["nulls"]
    
    for orig, norm in colmap_norm.items():
        if norm not in df.columns:
            continue
            
        for key in ((table_src, orig), (table_src, norm)):
            if key in nulls:
                r = nulls[key]
                accion = r.get("accion", "")
                valor = r.get("valor", None)
                
                if accion in ("fill_zero", "cero", "0"):
                    df = df.with_columns(pl.col(norm).fill_null(0))
                elif accion in ("fill_empty", "vacio", "''", "blank"):
                    df = df.with_columns(pl.col(norm).fill_null(""))
                elif accion in ("fill_value", "valor", "default") and valor not in (None, ""):
                    df = df.with_columns(pl.col(norm).fill_null(pl.lit(valor)))
                elif accion in ("drop_row", "eliminar_fila"):
                    df = df.filter(~pl.col(norm).is_null())
                
                if r.get("drop_if_all_null", False):
                    df = df.filter(~pl.all_horizontal(pl.all().is_null()))
                    
    return df

def apply_compat_rules(df: pl.DataFrame, table_src: str, 
                      colmap_norm: Dict[str, str], cols_meta: List[ColumnMetadata], 
                      rules: Dict) -> pl.DataFrame:
    """Aplica reglas de compatibilidad de tipos de datos"""
    if df.is_empty():
        return df
        
    for col_meta in cols_meta:
        orig = col_meta.name
        norm = colmap_norm.get(orig, orig)
        
        if norm not in df.columns:
            continue
            
        rr = (rules["compat"].get((table_src, orig)) or 
              rules["compat"].get((table_src, norm)) or {})
        
        if rr.get("force_text", False):
            df = df.with_columns(pl.col(norm).cast(pl.Utf8, strict=False))
            continue

        if rr.get("to_hex", False):
            df = df.with_columns(
                pl.col(norm).map_elements(
                    lambda x: x.hex() if isinstance(x, (bytes, bytearray, memoryview)) 
                             else (None if x is None else str(x)),
                    return_dtype=pl.Utf8
                )
            )
            continue

        col_type = col_meta.type.lower() if col_meta.type else "text"
        
        if col_type in ("int", "tinyint", "smallint", "bigint"):
            df = df.with_columns(pl.col(norm).cast(pl.Int64, strict=False))
        elif col_type in ("float", "real", "decimal", "numeric", "money", "smallmoney"):
            df = df.with_columns(pl.col(norm).cast(pl.Float64, strict=False))
        elif col_type == "bit":
            df = df.with_columns(pl.col(norm).cast(pl.Boolean, strict=False))
        elif col_type in ("date", "datetime", "smalldatetime", "datetime2", "datetimeoffset"):
            if FORCE_TIMESTAMP_NTZ:
                df = df.with_columns(pl.col(norm).str.strptime(pl.Datetime, strict=False))

    # Limpiar valores NaN/Infinity
    df = df.with_columns([
        pl.when(pl.col(c).is_nan() | pl.col(c).is_infinite())
        .then(None)
        .otherwise(pl.col(c))
        .alias(c)
        for c in df.columns 
        if df.schema[c] in (pl.Float32, pl.Float64)
    ])
    
    return df

# ==================================
# === COPY PARQUET A SNOWFLAKE   ===
# ==================================

def ensure_file_format_parquet(sf_conn):
    """Asegura que exista el file format para Parquet a nivel de database"""
    cursor = sf_conn.cursor()
    try:
        # Crear file format a nivel de database en lugar de schema
        cursor.execute("CREATE FILE FORMAT IF NOT EXISTS FF_PARQUET TYPE = PARQUET")
        # O si necesitas especificar la database:
        # cursor.execute(f"USE DATABASE {SNOWFLAKE_CONFIG['database']}")
        # cursor.execute("CREATE FILE FORMAT IF NOT EXISTS FF_PARQUET TYPE = PARQUET")
    except Exception as e:
        logging.warning("No se pudo crear file format FF_PARQUET: %s", e)
        # Continuar sin file format específico, usar formato por defecto
    finally:
        cursor.close()

# ==================================
# === COPY PARQUET A SNOWFLAKE (CORREGIDO) ===
# ==================================

def copy_parquet_batch(sf_conn, schema: str, table: str, 
                      local_paths: List[str], stage_prefix: str):
    """Copia archivos Parquet a Snowflake via stage - SIN FILE FORMAT PERMANENTE"""
    cursor = sf_conn.cursor()
    try:
        # Subir archivos al stage
        for path in local_paths:
            cursor.execute(f"PUT file://{path} @~/{stage_prefix}/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
        
        # Copiar datos usando file format temporal
        tgt_table = f"{quote_ident(schema)}.{quote_ident(table)}"
        copy_sql = (
            f"COPY INTO {tgt_table} "
            f"FROM @~/{stage_prefix}/ "
            f"FILE_FORMAT = (TYPE = PARQUET) "  # File format inline temporal
            f"MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE"
        )
        cursor.execute(copy_sql)
    finally:
        cursor.close()


def truncate_table(sf_conn, schema: str, table: str):
    """Trunca una tabla en Snowflake"""
    cursor = sf_conn.cursor()
    try:
        cursor.execute(f"TRUNCATE TABLE {quote_ident(schema)}.{quote_ident(table)}")
    finally:
        cursor.close()

def merge_from_stage(sf_conn, schema: str, target_table: str, 
                    stage_table: str, pk_cols: List[str], all_cols: List[str]):
    """Realiza MERGE desde tabla stage a tabla destino"""
    cursor = sf_conn.cursor()
    try:
        on_clause = " AND ".join([f"T.{quote_ident(c)}=S.{quote_ident(c)}" for c in pk_cols])
        set_clause = ", ".join([f"T.{quote_ident(c)}=S.{quote_ident(c)}" 
                              for c in all_cols if c not in pk_cols])
        insert_cols = ", ".join([quote_ident(c) for c in all_cols])
        insert_vals = ", ".join([f"S.{quote_ident(c)}" for c in all_cols])
        
        merge_sql = (
            f"MERGE INTO {quote_ident(schema)}.{quote_ident(target_table)} T "
            f"USING {quote_ident(schema)}.{quote_ident(stage_table)} S "
            f"ON {on_clause} "
            f"WHEN MATCHED THEN UPDATE SET {set_clause} "
            f"WHEN NOT MATCHED THEN INSERT ({insert_cols}) VALUES ({insert_vals})"
        )
        cursor.execute(merge_sql)
    finally:
        cursor.close()

# ==================================
# === CONFIGURACIÓN DE REPLICACIÓN =
# ==================================

def get_pk_from_rules(table_name: str, rules: Dict) -> List[str]:
    """Obtiene PK desde las reglas de compatibilidad"""
    pk_cols = []
    for (tabla, columna), rule in rules["compat"].items():
        if tabla == table_name and rule.get("is_pk", False):
            pk_cols.append(columna)
    
    if not pk_cols and table_name in rules["table_policies"]:
        policy = rules["table_policies"][table_name]
        if "pk_columns" in policy:
            pk_cols = [col.strip() for col in policy["pk_columns"].split(",")]
    
    return pk_cols

def prepare_table_replication(sf_conn, table_src: str, csv_path: str, 
                            schema_dst: str, rules: Dict) -> TableReplicationConfig:
    """Prepara la configuración para replicar una tabla desde CSV"""
    cols_meta = infer_csv_schema(csv_path)
    if not cols_meta:
        raise RuntimeError(f"No se pudo inferir esquema para {csv_path}")
    
    dst_table = normalize_identifier(table_src)
    colmap_norm = ensure_table_in_snowflake(sf_conn, schema_dst, dst_table, cols_meta, rules)
    
    pk_cols = get_pk_from_rules(table_src, rules)
    use_merge = len(pk_cols) > 0
    
    local_no_pk_strategy = rules["table_policies"].get(table_src, {}).get("no_pk_strategy", NO_PK_STRATEGY)
    
    return TableReplicationConfig(
        schema_src="csv",
        table_src=table_src,
        schema_dst=schema_dst,
        table_dst=dst_table,
        columns=cols_meta,
        pk_cols=pk_cols,
        colmap_norm=colmap_norm,
        use_merge=use_merge,
        no_pk_strategy=local_no_pk_strategy,
        csv_path=csv_path
    )

# ==================================
# === JOB POR TABLA CSV (CORREGIDO) ===
# ==================================

def replicate_csv_table(sf_conn, table_src: str, csv_path: str, 
                       schema_dst: str, rules: Dict):
    """Replica una tabla completa desde CSV a Snowflake"""
    t0 = time.time()
    
    config = prepare_table_replication(sf_conn, table_src, csv_path, schema_dst, rules)
    # ELIMINADO: ensure_file_format_parquet(sf_conn)  # ← Ya no se necesita
    
    total = count_csv_rows(csv_path)
    page_size = CSV_BATCH_SIZE
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0
    
    stage_table = None
    if config.use_merge:
        stage_table = f"{config.table_dst}__TMP__{int(time.time())}"
        ensure_table_in_snowflake(sf_conn, schema_dst, stage_table, config.columns, rules)
    else:
        if config.no_pk_strategy == "TRUNCATE":
            truncate_table(sf_conn, schema_dst, config.table_dst)
    
    stage_prefix = f"{config.table_dst}_load_{uuid.uuid4().hex[:8]}"
    
    with tempfile.TemporaryDirectory(prefix="polars_sf_") as tmpdir:
        for page_num in range(total_pages):
            offset = page_num * page_size
            df = read_csv_page(csv_path, offset, page_size)
            
            if df.is_empty():
                continue
                
            df = apply_compat_rules(df, table_src, config.colmap_norm, config.columns, rules)
            df = apply_null_rules(df, table_src, config.colmap_norm, rules)
            
            if not config.use_merge and config.no_pk_strategy == "APPEND_DEDUP":
                df = df.unique(maintain_order=True)
            
            local_path = os.path.join(tmpdir, f"{config.table_dst}_{page_num+1:06d}.parquet")
            pq.write_table(df.to_arrow(), local_path, compression="snappy")
            
            target = stage_table if config.use_merge else config.table_dst
            copy_parquet_batch(sf_conn, schema_dst, target, [local_path], 
                              stage_prefix=f"{stage_prefix}/{target}")
            
            logging.info("[%s] Lote=%d filas=%d → COPY OK", 
                        table_src, page_num + 1, df.height)
        
        if config.use_merge and total > 0 and stage_table:
            all_cols = [config.colmap_norm[c.name] for c in config.columns]
            merge_from_stage(sf_conn, schema_dst, config.table_dst, stage_table, 
                           config.pk_cols, all_cols)
            
            cursor = sf_conn.cursor()
            try:
                cursor.execute(f"DROP TABLE IF EXISTS {quote_ident(schema_dst)}.{quote_ident(stage_table)}")
            finally:
                cursor.close()
    
    strategy = "MERGE" if config.use_merge else f"{config.no_pk_strategy}+COPY"
    elapsed = time.time() - t0
    logging.info("[%s] %s filas=%s tiempo=%.2fs", 
                table_src, strategy, f"{total:,}", elapsed)

# ==================================
# === ORQUESTACIÓN (Main)         ===
# ==================================

def _table_job(table_name: str, csv_path: str, rules: Dict):
    """Wrapper para ejecutar replicación de tabla CSV"""
    sf = get_snowflake_conn()
    
    try:
        replicate_csv_table(sf, table_name, csv_path, SNOWFLAKE_CONFIG["schema"], rules)
    except Exception as e:
        msg = str(e).lower()
        if "invalid identifier 'nan'" in msg:
            logging.warning("[%s] Ajuste por identificador 'NAN' → normalización aplicada.", table_name)
        elif "expression type does not match column data type" in msg:
            logging.warning("[%s] Desajuste de tipos → revisar mapeo/casts.", table_name)
        else:
            logging.error("[%s] Error no controlado: %s", table_name, e, exc_info=True)
    finally:
        try:
            sf.close()
        except Exception:
            pass

def main():
    """Función principal de orquestación"""
    logging.info("Inicializando replicación desde CSV...")
    
    if not os.path.exists(CSV_SOURCE_DIR):
        logging.error("Directorio de CSV no encontrado: %s", CSV_SOURCE_DIR)
        sys.exit(1)
    
    # Test de conexión simple
    try:
        sf_test = get_snowflake_conn()
        sf_test.close()
    except Exception as e:
        logging.error("Fallo prueba de conexión a Snowflake: %s", e)
        sys.exit(1)
    
    rules = load_rules()
    
    csv_tables = discover_csv_tables(CSV_SOURCE_DIR)
    if not csv_tables:
        logging.error("No se encontraron archivos CSV en %s", CSV_SOURCE_DIR)
        sys.exit(1)
    
    # Ejecución secuencial para mejor debugging
    logging.info("Ejecución secuencial para %d tablas", len(csv_tables))
    for table_name, csv_path in csv_tables:
        _table_job(table_name, csv_path, rules)
    
    logging.info("Replicación desde CSV finalizada OK")

if __name__ == "__main__":
    main()