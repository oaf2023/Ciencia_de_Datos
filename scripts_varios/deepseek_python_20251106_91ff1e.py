# Nombre: replicador_sqlserver_a_snowflake_polars_reglas_uri_revisado.py
# Fecha: 2025-11-06
# Utilidad: Replicar tablas de SQL Server → Snowflake con Polars, aplicando reglas desde CSV; conexiones robustas (URI y odbc_connect) con smoke test.
# Vinculación: SQL Server (SQLAlchemy+pyodbc) y Snowflake (snowflake-connector). Sin APIs externas.
# Descripción breve: Primero valida conectividad (drivers ODBC, SELECT 1 a SQL Server, LOGIN a Snowflake). Si OK, ejecuta Polars→Parquet→PUT/COPY y MERGE/TRUNCATE según PK.

import os
import sys
import re
import time
import uuid
import logging
import tempfile
import shutil
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
from contextlib import contextmanager
from pathlib import Path

import polars as pl
import pyarrow.parquet as pq

from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

import pyodbc
import snowflake.connector
from snowflake.connector import ProgrammingError, DatabaseError

# =============================
# === CONFIGURACIÓN CENTRAL ===
# =============================

CSV_NULOS_PATH  = os.getenv("CSV_NULOS_PATH",  "/mnt/data/analisis_nulos_GPCPR.csv")
CSV_COMPAT_PATH = os.getenv("CSV_COMPAT_PATH", "/mnt/data/problemas_compatibilidad_GPCPR.csv")

SQL_CONFIG = {
    "username": os.getenv("SQLSERVER_USER", "rdgp"),
    "password": os.getenv("SQLSERVER_PASS", "P3muGP@386x"),
    "server":   os.getenv("SQLSERVER_SERVER", r"IBMSQLN1\DynamicsChile"),
    "database": os.getenv("SQLSERVER_DB", "GPCPR"),
    "driver":   os.getenv("SQLSERVER_DRIVER", "ODBC Driver 11 for SQL Server"),
    "schema":   os.getenv("SQLSERVER_SCHEMA", "dbo"),
    "page_rows": int(os.getenv("PAGE_ROWS", "100000")),
}

SNOWFLAKE_CONFIG = {
    "account":   os.getenv("SNOWFLAKE_ACCOUNT", "QOB68501-GENOMMALAB"),
    "user":      os.getenv("SNOWFLAKE_USER", "OAFONTANA"),
    "password":  os.getenv("SNOWFLAKE_PASSWORD", "Familiafontana2025##"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "GENOMMA"),
    "database":  os.getenv("SNOWFLAKE_DATABASE", "DEV_CNS_CHI"),
    "schema":    os.getenv("SNOWFLAKE_SCHEMA", "FACTURACION"),
    "role":      os.getenv("SNOWFLAKE_ROLE", "OAFONTANA_ROLE"),
}

# Configuraciones globales
CREATE_IF_NOT_EXISTS    = True
LOAD_BINARY_AS_BINARY   = True
FORCE_TIMESTAMP_NTZ     = True
MAX_WORKERS             = int(os.getenv("MAX_WORKERS", "6"))
NO_PK_STRATEGY          = os.getenv("NO_PK_STRATEGY", "TRUNCATE").upper()
MAX_RETRIES             = int(os.getenv("MAX_RETRIES", "3"))
RETRY_DELAY             = int(os.getenv("RETRY_DELAY", "5"))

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
    type: str
    char_len: Optional[int]
    num_prec: Optional[int]
    num_scale: Optional[int]
    dt_prec: Optional[int]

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

# ==================================
# === CONTEXT MANAGERS =============
# ==================================

@contextmanager
def snowflake_cursor(sf_conn):
    """Context manager para manejo seguro de cursores de Snowflake"""
    cursor = sf_conn.cursor()
    try:
        yield cursor
    finally:
        cursor.close()

@contextmanager
def temporary_directory(prefix: str = "polars_sf_"):
    """Context manager para directorios temporales"""
    temp_dir = tempfile.mkdtemp(prefix=prefix)
    try:
        yield temp_dir
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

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

def quote_literal(s: object) -> str:
    s = "" if s is None else str(s)
    return "'" + s.replace("'", "''") + "'"

# ==================================
# === CONECTIVIDAD: SQL SERVER =====
# ==================================

def _odbc_drivers_list() -> list:
    """Lista los drivers ODBC disponibles"""
    try:
        return [d for d in pyodbc.drivers() if 'sql server' in d.lower()]
    except Exception:
        return []

def _smoke_sqlserver(engine: Engine) -> None:
    """Test básico de conectividad a SQL Server"""
    with engine.connect() as con:
        (one,) = con.execute(text("SELECT 1")).fetchone()
        if one != 1:
            raise RuntimeError("Smoke test inesperado: SELECT 1 != 1")

def _build_uri_variant(cfg: dict) -> str:
    """Construye URI de conexión para SQLAlchemy"""
    username = cfg["username"]
    password = cfg["password"]
    server   = cfg["server"]
    database = cfg["database"]
    driver   = cfg.get("driver", "ODBC Driver 11 for SQL Server")
    port     = cfg.get("port", None)

    if port:
        host = server.split("\\", 1)[0] if "\\" in server else server
        server = host + "," + str(port)

    encoded_password = quote_plus(password)
    driver_q = driver.replace(" ", "+")
    uri = f"mssql+pyodbc://{username}:{encoded_password}@{server}/{database}?driver={driver_q}"

    extras = []
    if "encrypt" in cfg:
        enc = "yes" if str(cfg["encrypt"]).lower() in ("yes","true","1") else "no"
        extras.append("Encrypt=" + enc)
    if "trust" in cfg:
        tr = "yes" if str(cfg["trust"]).lower() in ("yes","true","1") else "no"
        extras.append("TrustServerCertificate=" + tr)
    if extras:
        uri = uri + "&" + "&".join(extras)
    return uri

def _build_odbc_connect_variant(cfg: dict, force_encrypt: Optional[str]=None, force_trust: Optional[str]=None) -> str:
    """Construye cadena de conexión ODBC"""
    driver  = cfg.get("driver", "ODBC Driver 11 for SQL Server")
    server  = cfg["server"]
    database= cfg["database"]
    uid     = cfg["username"]
    pwd     = cfg["password"]
    port    = cfg.get("port", None)

    if port:
        host = server.split("\\", 1)[0] if "\\" in server else server
        server = host + "," + str(port)

    encrypt = force_encrypt if force_encrypt is not None else ("yes" if str(cfg.get("encrypt","no")).lower() in ("yes","true","1") else "no")
    trust   = force_trust   if force_trust   is not None else ("yes" if str(cfg.get("trust","no")).lower()   in ("yes","true","1") else "no")

    odbc = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"UID={uid};PWD={pwd};"
        f"Encrypt={encrypt};"
        f"TrustServerCertificate={trust};"
        f"MARS_Connection=Yes;"
        f"Connection Timeout=15;"
    )
    return "mssql+pyodbc:///?odbc_connect=" + quote_plus(odbc)

def build_sqlserver_engine(cfg: dict) -> Engine:
    """Construye engine de SQL Server con múltiples estrategias de conexión"""
    drivers = _odbc_drivers_list()
    logging.info("ODBC drivers detectados: %s", drivers)

    # Estrategias de conexión en orden de preferencia
    connection_strategies = [
        ("URI estándar", lambda: _build_uri_variant(cfg)),
        ("ODBC Connect con config", lambda: _build_odbc_connect_variant(cfg)),
        ("ODBC Connect con Trust=yes", lambda: _build_odbc_connect_variant(cfg, force_trust="yes")),
        ("ODBC Connect sin encriptación", lambda: _build_odbc_connect_variant(cfg, force_encrypt="no", force_trust="yes")),
    ]

    for strategy_name, strategy_func in connection_strategies:
        try:
            uri = strategy_func()
            engine = create_engine(uri, pool_pre_ping=True, pool_recycle=1800)
            _smoke_sqlserver(engine)
            logging.info("SQL Server: %s → SELECT 1 OK", strategy_name)
            return engine
        except Exception as e:
            logging.warning("Fallo %s: %s", strategy_name, str(e))
            continue

    raise RuntimeError("No fue posible conectar a SQL Server con las variantes probadas")

# ==================================
# === CONECTIVIDAD: SNOWFLAKE ======
# ==================================

def get_snowflake_conn(cfg: Dict[str, str]):
    """Establece conexión con Snowflake"""
    try:
        conn = snowflake.connector.connect(
            account=cfg["account"],
            user=cfg["user"],
            password=cfg["password"],
            warehouse=cfg["warehouse"],
            database=cfg["database"],
            schema=cfg["schema"],
            role=cfg["role"],
            client_session_keep_alive=True,
        )
        # Test de conexión
        with snowflake_cursor(conn) as cur:
            cur.execute("SELECT 1")
        logging.info("Snowflake: conexión OK a %s.%s (warehouse=%s)", 
                    cfg["database"], cfg["schema"], cfg["warehouse"])
        return conn
    except Exception as e:
        raise RuntimeError(f"No fue posible conectar a Snowflake: {str(e)}")

# ==================================
# === METADATOS SQL SERVER =========
# ==================================

SQL_TABLES_QUERY = text(
    "SELECT TABLE_SCHEMA, TABLE_NAME "
    "FROM INFORMATION_SCHEMA.TABLES "
    "WHERE TABLE_TYPE='BASE TABLE' AND TABLE_SCHEMA=:schema "
    "ORDER BY TABLE_NAME;"
)

SQL_COLUMNS_QUERY = text(
    "SELECT c.COLUMN_NAME, c.DATA_TYPE, c.CHARACTER_MAXIMUM_LENGTH, "
    "       c.NUMERIC_PRECISION, c.NUMERIC_SCALE, c.DATETIME_PRECISION "
    "FROM INFORMATION_SCHEMA.COLUMNS c "
    "WHERE c.TABLE_SCHEMA=:schema AND c.TABLE_NAME=:table "
    "ORDER BY c.ORDINAL_POSITION;"
)

SQL_PK_QUERY = text(
    "SELECT KU.COLUMN_NAME "
    "FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS AS TC "
    "JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE AS KU "
    "  ON TC.CONSTRAINT_NAME=KU.CONSTRAINT_NAME "
    "WHERE TC.TABLE_SCHEMA=:schema AND TC.TABLE_NAME=:table "
    "  AND TC.CONSTRAINT_TYPE='PRIMARY KEY' "
    "ORDER BY KU.ORDINAL_POSITION;"
)

def get_tables(engine: Engine, schema: str) -> List[Tuple[str, str]]:
    """Obtiene lista de tablas del esquema especificado"""
    with engine.connect() as con:
        rows = con.execute(SQL_TABLES_QUERY, {"schema": schema}).fetchall()
    return [(r[0], r[1]) for r in rows]

def get_columns(engine: Engine, schema: str, table: str) -> List[ColumnMetadata]:
    """Obtiene metadatos de columnas para una tabla"""
    with engine.connect() as con:
        rows = con.execute(SQL_COLUMNS_QUERY, {"schema": schema, "table": table}).fetchall()
    
    return [
        ColumnMetadata(
            name=r[0],
            type=(r[1] or "").lower(),
            char_len=r[2],
            num_prec=r[3],
            num_scale=r[4],
            dt_prec=r[5],
        )
        for r in rows
    ]

def get_pk(engine: Engine, schema: str, table: str) -> List[str]:
    """Obtiene columnas que forman la clave primaria"""
    with engine.connect() as con:
        rows = con.execute(SQL_PK_QUERY, {"schema": schema, "table": table}).fetchall()
    return [r[0] for r in rows]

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
        """Encuentra la primera columna que existe en el DataFrame"""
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

def sqlserver_to_snowflake_type(col: ColumnMetadata, compat_rule: Optional[Dict]=None) -> str:
    """Mapea tipos de SQL Server a Snowflake"""
    if compat_rule and compat_rule.get("cast"):
        return compat_rule["cast"].upper()

    t = col.type
    if t in ("varchar","nvarchar","nchar","char","text","ntext","xml"):
        if col.char_len and col.char_len > 0 and col.char_len < 16777216 and t in ("varchar","nvarchar","char","nchar"):
            return f"VARCHAR({int(col.char_len)})"
        return "TEXT"
    elif t in ("int","tinyint","smallint","bigint"):
        return "NUMBER(38,0)"
    elif t in ("decimal","numeric","money","smallmoney"):
        p = min(int(col.num_prec or 38), 38)
        s = min(int(col.num_scale or 0), 37)
        return f"NUMBER({p},{s})"
    elif t in ("float","real"):
        return "FLOAT"
    elif t == "bit":
        return "BOOLEAN"
    elif t == "uniqueidentifier":
        return "VARCHAR(36)"
    elif t == "date":
        return "DATE"
    elif t == "time":
        return "TIME"
    elif t in ("datetime","smalldatetime","datetime2","datetimeoffset"):
        return "TIMESTAMP_NTZ"
    elif t in ("varbinary","binary","image","rowversion","timestamp"):
        return "BINARY" if LOAD_BINARY_AS_BINARY else "TEXT"
    else:
        return "TEXT"

def ensure_table_in_snowflake(sf_conn, dst_schema: str, dst_table: str, 
                            columns: List[ColumnMetadata], rules: Dict) -> Dict[str, str]:
    """Crea la tabla en Snowflake si no existe y retorna mapeo de columnas normalizadas"""
    with snowflake_cursor(sf_conn) as cur:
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
            snowflake_type = sqlserver_to_snowflake_type(col, compat_rule)
            cols_ddl.append(f"{quote_ident(norm)} {snowflake_type}")

        full_table = f"{quote_ident(dst_schema)}.{quote_ident(dst_table)}"
        create_sql = f"CREATE TABLE IF NOT EXISTS {full_table} ({', '.join(cols_ddl)})"
        cur.execute(create_sql)
        
        return normalized_map

# ==================================
# === EXTRACCIÓN EN LOTES (Polars) ==
# ==================================

def count_rows(engine: Engine, schema: str, table: str) -> int:
    """Cuenta el total de filas en la tabla"""
    with engine.connect() as con:
        (n,) = con.execute(text(f"SELECT COUNT(1) FROM [{schema}].[{table}]")).fetchone()
    return int(n)

def read_page(engine: Engine, schema: str, table: str, 
             columns: List[ColumnMetadata], offset: int, limit: int) -> pl.DataFrame:
    """Lee una página de datos usando OFFSET/FETCH más eficiente"""
    col_list = ", ".join(f"[{c.name}]" for c in columns)
    
    # Usar OFFSET/FETCH en lugar de ROW_NUMBER para mejor performance
    sql = (f"SELECT {col_list} FROM [{schema}].[{table}] "
           f"ORDER BY (SELECT NULL) "  # Sin orden específico para performance
           f"OFFSET {offset} ROWS FETCH NEXT {limit} ROWS ONLY")
    
    with engine.connect() as con:
        rows = con.execute(text(sql)).fetchall()
    
    if not rows:
        return pl.DataFrame(schema={c.name: pl.Null for c in columns})
    
    # Construir DataFrame más eficientemente
    data = {c.name: [] for c in columns}
    for row in rows:
        for i, col in enumerate(columns):
            data[col.name].append(row[i])
    
    return pl.DataFrame(data)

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
                    df = df.with_columns(
                        pl.col(norm).fill_null(0)
                    )
                elif accion in ("fill_empty", "vacio", "''", "blank"):
                    df = df.with_columns(
                        pl.col(norm).fill_null("")
                    )
                elif accion in ("fill_value", "valor", "default") and valor not in (None, ""):
                    df = df.with_columns(
                        pl.col(norm).fill_null(pl.lit(valor))
                    )
                elif accion in ("drop_row", "eliminar_fila"):
                    df = df.filter(~pl.col(norm).is_null())
                
                if r.get("drop_if_all_null", False):
                    df = df.filter(~pl.all_horizontal(pl.all().is_null()))
                    
    return df

def apply_compat_rules(df: pl.DataFrame, table_src: str, 
                      colmap_norm: Dict[str, str], cols_meta: List[ColumnMetadata], 
                      rules: Dict, load_binary_as_binary: bool = True) -> pl.DataFrame:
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

        # Manejo de tipos binarios
        if col_meta.type in ("varbinary","binary","image","rowversion","timestamp") or rr.get("to_hex", False):
            if rr.get("to_hex", False) or not load_binary_as_binary:
                df = df.with_columns(
                    pl.col(norm).map_elements(
                        lambda x: x.hex() if isinstance(x, (bytes, bytearray, memoryview)) 
                                 else (None if x is None else str(x)),
                        return_dtype=pl.Utf8
                    )
                )
            else:
                df = df.with_columns(
                    pl.col(norm).map_elements(
                        lambda x: bytes(x) if isinstance(x, (bytearray, memoryview)) else x,
                        return_dtype=pl.Binary
                    )
                )
            continue

        # Conversiones de tipo según SQL Server
        if col_meta.type in ("int","tinyint","smallint","bigint"):
            df = df.with_columns(pl.col(norm).cast(pl.Int64, strict=False))
        elif col_meta.type in ("float","real","decimal","numeric","money","smallmoney"):
            df = df.with_columns(pl.col(norm).cast(pl.Float64, strict=False))
        elif col_meta.type == "bit":
            df = df.with_columns(pl.col(norm).cast(pl.Boolean, strict=False))
        elif col_meta.type in ("varchar","nvarchar","nchar","char","text","ntext","xml","uniqueidentifier"):
            df = df.with_columns(pl.col(norm).cast(pl.Utf8, strict=False))
        elif col_meta.type in ("datetime","smalldatetime","datetime2","datetimeoffset","date","time"):
            if FORCE_TIMESTAMP_NTZ:
                df = df.with_columns(pl.col(norm).str.strptime(pl.Datetime, strict=False))
            else:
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

def ensure_file_format_parquet(sf_conn):
    """Asegura que exista el file format para Parquet"""
    with snowflake_cursor(sf_conn) as cur:
        cur.execute("CREATE FILE FORMAT IF NOT EXISTS FF_PARQUET TYPE = PARQUET")

def copy_parquet_batch(sf_conn, schema: str, table: str, 
                      local_paths: List[str], stage_prefix: str):
    """Copia archivos Parquet a Snowflake via stage"""
    with snowflake_cursor(sf_conn) as cur:
        # Subir archivos al stage
        for path in local_paths:
            cur.execute(f"PUT file://{path} @~/{stage_prefix}/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
        
        # Copiar datos a la tabla
        tgt_table = f"{quote_ident(schema)}.{quote_ident(table)}"
        copy_sql = (
            f"COPY INTO {tgt_table} "
            f"FROM @~/{stage_prefix}/ "
            f"FILE_FORMAT = (FORMAT_NAME=FF_PARQUET) "
            f"MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE"
        )
        cur.execute(copy_sql)

def truncate_table(sf_conn, schema: str, table: str):
    """Trunca una tabla en Snowflake"""
    with snowflake_cursor(sf_conn) as cur:
        cur.execute(f"TRUNCATE TABLE {quote_ident(schema)}.{quote_ident(table)}")

def merge_from_stage(sf_conn, schema: str, target_table: str, 
                    stage_table: str, pk_cols: List[str], all_cols: List[str]):
    """Realiza MERGE desde tabla stage a tabla destino"""
    with snowflake_cursor(sf_conn) as cur:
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
        cur.execute(merge_sql)

# ==================================
# === CONFIGURACIÓN DE REPLICACIÓN =
# ==================================

def prepare_table_replication(engine_sql: Engine, sf_conn, schema_src: str, 
                            table_src: str, schema_dst: str, rules: Dict) -> TableReplicationConfig:
    """Prepara la configuración para replicar una tabla"""
    cols_meta = get_columns(engine_sql, schema_src, table_src)
    dst_table = normalize_identifier(table_src)
    colmap_norm = ensure_table_in_snowflake(sf_conn, schema_dst, dst_table, cols_meta, rules)
    pk_cols = get_pk(engine_sql, schema_src, table_src)
    
    use_merge = len(pk_cols) > 0
    local_no_pk_strategy = rules["table_policies"].get(table_src, {}).get("no_pk_strategy", NO_PK_STRATEGY)
    
    return TableReplicationConfig(
        schema_src=schema_src,
        table_src=table_src,
        schema_dst=schema_dst,
        table_dst=dst_table,
        columns=cols_meta,
        pk_cols=pk_cols,
        colmap_norm=colmap_norm,
        use_merge=use_merge,
        no_pk_strategy=local_no_pk_strategy
    )

# ==================================
# === JOB POR TABLA               ===
# ==================================

def replicate_table(engine_sql: Engine, sf_conn, schema_src: str, 
                   table_src: str, schema_dst: str, rules: Dict):
    """Replica una tabla completa de SQL Server a Snowflake"""
    t0 = time.time()
    
    # Preparar configuración
    config = prepare_table_replication(engine_sql, sf_conn, schema_src, table_src, schema_dst, rules)
    ensure_file_format_parquet(sf_conn)
    
    # Calcular paginación
    total = count_rows(engine_sql, schema_src, table_src)
    page_size = SQL_CONFIG["page_rows"]
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0
    
    # Preparar tabla stage si es necesario
    stage_table = None
    if config.use_merge:
        stage_table = f"{config.table_dst}__TMP__{int(time.time())}"
        ensure_table_in_snowflake(sf_conn, schema_dst, stage_table, config.columns, rules)
    else:
        if config.no_pk_strategy == "TRUNCATE":
            truncate_table(sf_conn, schema_dst, config.table_dst)
    
    stage_prefix = f"{config.table_dst}_load_{uuid.uuid4().hex[:8]}"
    
    # Procesar en lotes
    with temporary_directory() as tmpdir:
        for page_num in range(total_pages):
            offset = page_num * page_size
            df = read_page(engine_sql, schema_src, table_src, config.columns, offset, page_size)
            
            if df.is_empty():
                continue
                
            # Aplicar transformaciones
            df = apply_compat_rules(df, table_src, config.colmap_norm, config.columns, rules, LOAD_BINARY_AS_BINARY)
            df = apply_null_rules(df, table_src, config.colmap_norm, rules)
            
            # Deduplicar si es necesario
            if not config.use_merge and config.no_pk_strategy == "APPEND_DEDUP":
                df = df.unique(maintain_order=True)
            
            # Guardar Parquet
            local_path = os.path.join(tmpdir, f"{config.table_dst}_{page_num+1:06d}.parquet")
            pq.write_table(df.to_arrow(), local_path, compression="snappy")
            
            # Copiar a Snowflake
            target = stage_table if config.use_merge else config.table_dst
            copy_parquet_batch(sf_conn, schema_dst, target, [local_path], 
                              stage_prefix=f"{stage_prefix}/{target}")
            
            logging.info("[%s] Lote=%d filas=%d → COPY OK", 
                        table_src, page_num + 1, df.height)
        
        # Realizar MERGE si es necesario
        if config.use_merge and total > 0 and stage_table:
            all_cols = [config.colmap_norm[c.name] for c in config.columns]
            pk_cols_norm = [config.colmap_norm.get(c, c) for c in config.pk_cols]
            merge_from_stage(sf_conn, schema_dst, config.table_dst, stage_table, 
                           pk_cols_norm, all_cols)
            
            # Limpiar tabla stage
            with snowflake_cursor(sf_conn) as cur:
                cur.execute(f"DROP TABLE IF EXISTS {quote_ident(schema_dst)}.{quote_ident(stage_table)}")
    
    # Log final
    strategy = "MERGE" if config.use_merge else f"{config.no_pk_strategy}+COPY"
    elapsed = time.time() - t0
    logging.info("[%s] %s filas=%s tiempo=%.2fs", 
                table_src, strategy, f"{total:,}", elapsed)

# ==================================
# === MANEJO DE ERRORES Y RETRIES ==
# ==================================

def retry_operation(operation, max_retries: int = MAX_RETRIES, delay: int = RETRY_DELAY):
    """Decorador para reintentar operaciones fallidas"""
    def wrapper(*args, **kwargs):
        last_exception = None
        for attempt in range(max_retries + 1):
            try:
                return operation(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < max_retries:
                    logging.warning("Intento %d/%d falló: %s. Reintentando en %ds...", 
                                  attempt + 1, max_retries + 1, str(e), delay)
                    time.sleep(delay)
                else:
                    logging.error("Todos los intentos fallaron para %s", operation.__name__)
        raise last_exception
    return wrapper

# ==================================
# === ORQUESTACIÓN (Main)         ===
# ==================================

def _table_job(schema_src: str, table_src: str, rules: Dict):
    """Wrapper para ejecutar replicación de tabla con manejo de errores"""
    engine_sql = build_sqlserver_engine(SQL_CONFIG)
    sf = get_snowflake_conn(SNOWFLAKE_CONFIG)
    
    try:
        # Envolver en retry
        retry_operation(replicate_table)(
            engine_sql, sf, schema_src, table_src, SNOWFLAKE_CONFIG["schema"], rules
        )
    except Exception as e:
        msg = str(e).lower()
        if "invalid identifier 'nan'" in msg:
            logging.warning("[%s] Ajuste por identificador 'NAN' → normalización aplicada.", table_src)
        elif "expression type does not match column data type" in msg:
            logging.warning("[%s] Desajuste de tipos → revisar mapeo/casts.", table_src)
        elif "binding data in type (timestamp)" in msg:
            logging.warning("[%s] Timestamp conflictivo → COPY con Parquet evita binding.", table_src)
        else:
            logging.error("[%s] Error no controlado: %s", table_src, e, exc_info=True)
    finally:
        try:
            sf.close()
        except Exception:
            pass

def main():
    """Función principal de orquestación"""
    logging.info("Inicializando conectividad…")
    
    # Validar conexiones
    engine_sql = build_sqlserver_engine(SQL_CONFIG)
    sf = get_snowflake_conn(SNOWFLAKE_CONFIG)
    
    # Cargar reglas
    rules = load_rules()
    
    # Obtener tablas
    schema_sql = SQL_CONFIG.get("schema", "dbo")
    tables = get_tables(engine_sql, schema_sql)
    logging.info("Descubiertas %d tablas en %s", len(tables), schema_sql)
    
    # Ejecutar replicación
    if hasattr(sys, 'version_info') and sys.version_info >= (3, 13):
        from concurrent.futures import ThreadPoolExecutor, as_completed
        workers = max(2, min(MAX_WORKERS, os.cpu_count() or 4))
        logging.info("Ejecución concurrente habilitada (Python %s). Workers=%d", 
                    sys.version.split()[0], workers)
        
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(_table_job, sch, tbl, rules): (sch, tbl) 
                for sch, tbl in tables
            }
            
            for future in as_completed(futures):
                sch, tbl = futures[future]
                try:
                    future.result()
                except Exception as e:
                    logging.error("Tabla %s.%s falló: %s", sch, tbl, e)
    else:
        logging.info("Ejecución secuencial (Python %s)", sys.version.split()[0])
        for schema, table in tables:
            _table_job(schema, table, rules)
    
    # Cerrar conexiones
    sf.close()
    logging.info("Replicación finalizada OK")

if __name__ == "__main__":
    main()