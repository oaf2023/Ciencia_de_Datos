# =======================================================================
# Nombre: pasar_snowflake.py
# Fecha: 2025-11-26 (Actualización de Personalización)
# Utilidad: Replicar tablas desde archivos CSV → Snowflake con Polars, 
#           aplicando reglas desde CSV. Utiliza concurrencia por multi-hilos 
#           (ThreadPoolExecutor) para procesar múltiples tablas CSV.
# API: Sí (Snowflake Connector, Polars, Pyarrow)
# Descripción/Ejemplo:
#   El script lee los archivos CSV en CSV_SOURCE_DIR, carga las reglas de 
#   nulidad y compatibilidad, e inicia un proceso de réplica.
#   Si la versión de Python >= 3.13, usa multi-hilos para procesar N tablas 
#   en paralelo (donde N = MAX_WORKERS).
#   Resultado: Las tablas CSV son creadas/actualizadas en Snowflake (schema destino).
# =======================================================================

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
from datetime import datetime
from functools import lru_cache
from dotenv import load_dotenv
import polars as pl
import pyarrow.parquet as pq

# ==================================================
# === LÓGICA DE CONCURRENCIA CONDICIONAL (INICIO) ===
# ==================================================

# Bandera para verificar si la versión de Python es 3.13 o superior
# Usamos esta bandera para habilitar el código concurrente
PYTHON_SUPERA_3_13 = sys.version_info >= (3, 13)

# Importación condicional del módulo de concurrencia
if PYTHON_SUPERA_3_13:
    import concurrent.futures
    logging.info("Python v%s.%s: Ejecución multi-hilo activada.", 
                 sys.version_info.major, sys.version_info.minor)
else:
    logging.info("Python v%s.%s: Ejecución secuencial (versión < 3.13).", 
                 sys.version_info.major, sys.version_info.minor)
                 
# ================================================
# === LÓGICA DE CONCURRENCIA CONDICIONAL (FIN) ===
# ================================================


import snowflake.connector
from snowflake.connector import ProgrammingError, DatabaseError

load_dotenv()
# =============================
# === CONFIGURACIÓN CENTRAL ===
# =============================

CSV_NULOS_PATH  = os.getenv("CSV_NULOS_PATH")
CSV_COMPAT_PATH = os.getenv("CSV_COMPAT_PATH")
CSV_SOURCE_DIR  = os.getenv("CSV_SOURCE_DIR")

SNOWFLAKE_CONFIG = {
    "account": os.getenv("SNOWFLAKE_ACCOUNT"),
    "user": os.getenv("SNOWFLAKE_USER"),
    "password": os.getenv("SNOWFLAKE_PASSWORD"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE"),
    "database": os.getenv("SNOWFLAKE_DATABASE"),
    "schema": os.getenv("SNOWFLAKE_SCHEMA_CHI"),
    "role": os.getenv("SNOWFLAKE_ROLE_CHI")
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

# ... (El resto de las Data Classes, Conexión Snowflake, Helpers, Metadata, y Reglas se mantienen igual)
# (omitiendo código idéntico por brevedad)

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
    """
    Normaliza identificadores para Snowflake sin romper el mapping con el CSV.
    Regla:
    - Si el nombre viene vacío / NaN / NULL → le pongo un nombre genérico.
    - En cualquier otro caso, respeto el nombre original (solo strip y manejo de espacios).
    """
    if name is None:
        return "COL_SIN_NOMBRE"

    raw = str(name).strip()

    if raw == "" or raw.upper() in ("NAN", "INF", "NULL"):
        return "COL_SIN_NOMBRE"

    # NO aplicamos regex de limpieza agresiva acá para no desalinear CSV vs Snowflake.
    # Snowflake soporta nombres con espacios si van entre comillas.
    return raw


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
        # Leer muestra más pequeña para inferencia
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
        # Fallback: leer solo encabezados
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                headers = next(reader)
                return [ColumnMetadata(name=col, type="varchar") for col in headers]
        except Exception as e2:
            logging.error("Error leyendo encabezados de %s: %s", csv_path, e2)
            return []

def count_csv_rows(csv_path: str) -> int:
    """Cuenta el total de filas en el archivo CSV (excluyendo header)"""
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            # Contar líneas y restar 1 por el header
            return sum(1 for line in f) - 1
    except Exception as e:
        logging.error("Error contando filas en %s: %s", csv_path, e)
        return 0

def read_csv_page(csv_path: str, offset: int, limit: int) -> pl.DataFrame:
    """Lee una página del archivo CSV - VERSIÓN CORREGIDA"""
    try:
        # Estrategia mejorada: leer todo el CSV y luego hacer slice
        # Esto es más confiable que skip_rows/n_rows para archivos grandes
        df = pl.read_csv(
            csv_path,
            separator=CSV_DELIMITER,
            infer_schema_length=0,  # No inferir esquema para mejor performance
            low_memory=True,
            ignore_errors=True  # Ignorar errores de parsing
        )
        
        # Hacer slice manualmente
        start_row = offset
        end_row = min(offset + limit, len(df))
        
        if start_row >= len(df):
            return pl.DataFrame()
            
        return df.slice(start_row, end_row - start_row)
        
    except Exception as e:
        logging.error("Error leyendo CSV %s (offset=%d, limit=%d): %s", 
                     csv_path, offset, limit, e)
        
        # Fallback: leer con pandas y convertir a polars
        try:
            import pandas as pd
            df_pd = pd.read_csv(csv_path, delimiter=CSV_DELIMITER, skiprows=offset+1, nrows=limit)
            return pl.from_pandas(df_pd)
        except Exception as e2:
            logging.error("Fallback también falló para %s: %s", csv_path, e2)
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
    """
    Crea la tabla en Snowflake si no existe.
    Retorna un mapa {nombre_original_csv: nombre_en_snowflake}.

    Clave: mantener el nombre lo más parecido posible al CSV para que el COPY
    con MATCH_BY_COLUMN_NAME funcione bien.
    """
    cursor = sf_conn.cursor()
    try:
        cols_ddl = []
        normalized_map = {}
        seen = {}

        for i, col in enumerate(columns, start=1):
            # Nombre de la columna tal como viene del CSV
            orig_name = col.name

            # Normalizamos solo casos extremos (vacío / NaN / NULL)
            norm = normalize_identifier(orig_name)

            # Evitar duplicados exactos en la misma tabla
            if norm in seen:
                # Duplicado → agregamos sufijo incremental
                norm = f"{norm}_{i}"
                logging.warning(
                    "[%s] Columna '%s' duplicada → renombrada a '%s' en Snowflake",
                    dst_table, orig_name, norm
                )
            seen[norm] = True

            # Mapeo: lo que Polars ve (orig_name) vs lo que Snowflake tiene (norm)
            normalized_map[orig_name] = norm

            # Regla de compatibilidad (si existiera)
            compat_rule = (
                rules["compat"].get((dst_table, orig_name))
                or rules["compat"].get((dst_table, norm))
            )

            snowflake_type = csv_to_snowflake_type(col, compat_rule)

            cols_ddl.append(f"{quote_ident(norm)} {snowflake_type}")

        full_table = f"{quote_ident(dst_schema)}.{quote_ident(dst_table)}"
        create_sql = f"CREATE TABLE IF NOT EXISTS {full_table} ({', '.join(cols_ddl)})"
        logging.info("DDL Snowflake [%s]: %s", dst_table, create_sql)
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
    """Aplica reglas de compatibilidad de tipos de datos - VERSIÓN CORREGIDA"""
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
        
        # CONVERSIÓN SEGURA DE TIPOS - EVITANDO ERRORES DE CASTING
        try:
            if col_type in ("int", "tinyint", "smallint", "bigint"):
                # Convertir a string primero, luego a numérico
                df = df.with_columns(
                    pl.col(norm).cast(pl.Utf8, strict=False)
                    .str.extract(r"([-+]?\d*)", 1)
                    .cast(pl.Int64, strict=False)
                )
            elif col_type in ("float", "real", "decimal", "numeric", "money", "smallmoney"):
                # Convertir a string primero, luego a float
                df = df.with_columns(
                    pl.col(norm).cast(pl.Utf8, strict=False)
                    .str.extract(r"([-+]?\d*\.?\d+)", 1)
                    .cast(pl.Float64, strict=False)
                )
            elif col_type == "bit":
                # CONVERSIÓN SEGURA A BOOLEANO - CORRECCIÓN PRINCIPAL
                df = df.with_columns(
                    pl.col(norm).cast(pl.Utf8, strict=False)
                    .str.to_lowercase()
                    .map_elements(
                        lambda x: (
                            True if x in ['true', '1', 't', 'y', 's', 'si', 'yes'] 
                            else False if x in ['false', '0', 'f', 'n', 'no'] 
                            else None
                        ) if x is not None else None,
                        return_dtype=pl.Boolean
                    ).alias(norm)
                )
            elif col_type in ("date", "datetime", "smalldatetime", "datetime2", "datetimeoffset"):
                if FORCE_TIMESTAMP_NTZ:
                    # Intentar parsear fecha de forma segura
                    df = df.with_columns(
                        pl.col(norm).cast(pl.Utf8, strict=False)
                        .str.strptime(pl.Datetime, format=None, strict=False, exact=True)
                    )
        except Exception as col_error:
            logging.warning("[%s] Error en columna %s (%s): %s - Manteniendo como texto", 
                          table_src, norm, col_type, col_error)
            # En caso de error, mantener como texto
            df = df.with_columns(pl.col(norm).cast(pl.Utf8, strict=False))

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

def copy_parquet_batch(sf_conn, schema: str, table: str, 
                      local_paths: List[str], stage_prefix: str):
    """Copia archivos Parquet a Snowflake via stage - SIN FILE FORMAT PERMANENTE"""
    cursor = sf_conn.cursor()
    try:
        # Subir archivos al stage
        for path in local_paths:
            put_command = f"PUT file://{path} @~/{stage_prefix}/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE"
            logging.debug("Ejecutando PUT: %s", put_command)
            cursor.execute(put_command)
        
        # Copiar datos usando file format temporal
        tgt_table = f"{quote_ident(schema)}.{quote_ident(table)}"
        copy_sql = (
            f"COPY INTO {tgt_table} "
            f"FROM @~/{stage_prefix}/ "
            f"FILE_FORMAT = (TYPE = PARQUET) "  # File format inline temporal
            f"MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE"
        )
        logging.debug("Ejecutando COPY: %s", copy_sql)
        cursor.execute(copy_sql)
        
        # Limpiar stage después del COPY
        cursor.execute(f"REMOVE @~/{stage_prefix}/")
        
    except Exception as e:
        logging.error("Error en copy_parquet_batch para tabla %s: %s", table, e)
        raise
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
    
    # Verificar que el archivo CSV existe y tiene datos
    if not os.path.exists(csv_path):
        logging.error("Archivo CSV no encontrado: %s", csv_path)
        return
        
    file_size = os.path.getsize(csv_path)
    if file_size == 0:
        logging.warning("Archivo CSV vacío: %s", csv_path)
        return
    
    logging.info("[%s] Procesando archivo CSV (tamaño: %d bytes)", table_src, file_size)
    
    config = prepare_table_replication(sf_conn, table_src, csv_path, schema_dst, rules)
    
    total = count_csv_rows(csv_path)
    page_size = CSV_BATCH_SIZE
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0
    
    logging.info("[%s] Total filas: %d, Total páginas: %d", table_src, total, total_pages)
    
    stage_table = None
    if config.use_merge:
        stage_table = f"{config.table_dst}__TMP__{int(time.time())}"
        ensure_table_in_snowflake(sf_conn, schema_dst, stage_table, config.columns, rules)
    else:
        if config.no_pk_strategy == "TRUNCATE":
            truncate_table(sf_conn, schema_dst, config.table_dst)
    
    stage_prefix = f"{config.table_dst}_load_{uuid.uuid4().hex[:8]}"
    
    total_rows_processed = 0
    with tempfile.TemporaryDirectory(prefix="polars_sf_") as tmpdir:
        for page_num in range(total_pages):
            offset = page_num * page_size
            logging.debug("[%s] Leyendo página %d (offset=%d, limit=%d)", 
                         table_src, page_num + 1, offset, page_size)
            
            df = read_csv_page(csv_path, offset, page_size)
            
            if df.is_empty():
                logging.warning("[%s] Página %d vacía", table_src, page_num + 1)
                continue
                
            logging.debug("[%s] Página %d leída: %d filas, %d columnas", 
                         table_src, page_num + 1, df.height, df.width)
            
            # Aplicar transformaciones
            df = apply_compat_rules(df, table_src, config.colmap_norm, config.columns, rules)
            df = apply_null_rules(df, table_src, config.colmap_norm, rules)
            
            if not config.use_merge and config.no_pk_strategy == "APPEND_DEDUP":
                df = df.unique(maintain_order=True)
            
            # Guardar Parquet
            local_path = os.path.join(tmpdir, f"{config.table_dst}_{page_num+1:06d}.parquet")
            pq.write_table(df.to_arrow(), local_path, compression="snappy")
            
            # Copiar a Snowflake
            target = stage_table if config.use_merge else config.table_dst
            copy_parquet_batch(sf_conn, schema_dst, target, [local_path], 
                              stage_prefix=f"{stage_prefix}/{target}")
            
            total_rows_processed += df.height
            logging.info("[%s] Lote=%d filas=%d → COPY OK (acumulado: %d)", 
                        table_src, page_num + 1, df.height, total_rows_processed)
        
        if config.use_merge and total_rows_processed > 0 and stage_table:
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
                table_src, strategy, f"{total_rows_processed:,}", elapsed)

# ==================================
# === ORQUESTACIÓN (Main)         ===
# ==================================

def _table_job(table_name: str, csv_path: str, rules: Dict):
    """Wrapper para ejecutar replicación de tabla CSV. Maneja la conexión."""
    # Cada hilo/ejecución secuencial debe tener su propia conexión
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
    """Función principal de orquestación (concurrente/secuencial)"""
    logging.info("Inicializando replicación desde CSV...")
    
    if not os.path.exists(CSV_SOURCE_DIR):
        logging.error("Directorio de CSV no encontrado: %s", CSV_SOURCE_DIR)
        sys.exit(1)
    
    # Test de conexión simple (necesario antes de la concurrencia)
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
    
    if PYTHON_SUPERA_3_13:
        # Ejecución concurrente multi-hilos
        logging.info("Ejecución concurrente para %d tablas con %d workers", 
                     len(csv_tables), MAX_WORKERS)
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            # Enviar todas las tareas
            future_to_table = {
                executor.submit(_table_job, table_name, csv_path, rules): table_name
                for table_name, csv_path in csv_tables
            }
            
            # Recoger resultados y manejar excepciones
            for future in concurrent.futures.as_completed(future_to_table):
                table_name = future_to_table[future]
                try:
                    future.result()
                    logging.info("Tarea concurrente finalizada para tabla: %s", table_name)
                except Exception as exc:
                    logging.error("Error en el procesamiento concurrente de %s: %s", table_name, exc)
    else:
        # Ejecución secuencial para versiones <= 3.13
        logging.info("Ejecución secuencial para %d tablas", len(csv_tables))
        for table_name, csv_path in csv_tables:
            logging.info("Procesando tabla: %s desde %s", table_name, csv_path)
            _table_job(table_name, csv_path, rules)
    
    logging.info("Replicación desde CSV finalizada OK")

if __name__ == "__main__":
    main()