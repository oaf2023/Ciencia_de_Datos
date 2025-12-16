#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Nombre:        replicar_tablas_sqlserver_a_snowflake.py
# Fecha:         2025-11-04
# Autor:         OAF (mejorado por ChatGPT)
# Utilidad:      Replica todas las tablas "BASE TABLE" de un esquema en SQL Server → Snowflake,
#                creando/alterando estructura, normalizando tipos/NULLs y evitando duplicados.
#
# Requisitos:
#   pip install pandas sqlalchemy pyodbc snowflake-connector-python
#
# Seguridad:
# - Para Snowflake y SQL Server se recomienda usar variables de entorno (este script tolera defaults).

import os
import sys
import uuid
import json
import decimal
import warnings
import re
from typing import List, Dict, Tuple
from datetime import datetime, date, time

import numpy as np
import pandas as pd
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from snowflake.connector import connect, DictCursor

# ============ CONFIGURACIÓN ============

# SQL Server (origen)
SQL_CONFIG = {
    "username": os.getenv("MSSQL_USER", "rdgp"),
    "password": os.getenv("MSSQL_PASSWORD", "P3muGP@386x"),  # puede contener '@'
    "server":   os.getenv("MSSQL_SERVER", r"IBMSQLN1\DynamicsChile"),
    "database": os.getenv("MSSQL_DB", "GPCPR"),
    "schema":   os.getenv("MSSQL_SCHEMA", "dbo"),
    "driver":   os.getenv("MSSQL_ODBC_DRIVER", "ODBC Driver 17 for SQL Server"),
}

# Snowflake (destino)
SNOWFLAKE_CONFIG = {
    "account":   os.getenv("SNOWFLAKE_ACCOUNT", "QOB68501-GENOMMALAB"),
    "user":      os.getenv("SNOWFLAKE_USER", "OAFONTANA"),
    "password":  os.getenv("SNOWFLAKE_PASSWORD", "Familiafontana2025##"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "GENOMMA"),
    "database":  os.getenv("SNOWFLAKE_DATABASE", "DEV_CNS_CHI"),
    "schema":    os.getenv("SNOWFLAKE_SCHEMA", "FACTURACION"),
    "role":      os.getenv("SNOWFLAKE_ROLE", "OAFONTANA_ROLE"),
}

# Opciones generales
READ_CHUNK_ROWS = None      # None → lee la tabla completa; o un entero para leer por chunks desde SQL
INSERT_BATCH_SIZE = 5000    # tamaño de lote para executemany a Snowflake
STRING_SAMPLE_ROWS = 10000  # filas a muestrear para estimar longitudes de VARCHAR
MAX_VARCHAR = 16777216      # límite máximo de VARCHAR en Snowflake
VERBOSE_SQL = False

# (Opcional) filtros por nombre para incluir/excluir (regex, ignore case)
INCLUDE_REGEX = None                        # ej. r"^(Fact|Sales_).*"
EXCLUDE_REGEX = r"^sysdiagram|^_dta_|^sys"  # saltear típicas

# Política para “hora sola”: None → NULL; o setear una fecha base (p. ej. 1970-01-01)
DEFAULT_DATE_FOR_TIME_ONLY = date(1970, 1, 1)

# ============ PATRONES FECHA/HORA ============

DATE_PATTERNS = [
    r"^\d{4}-\d{2}-\d{2}$",                        # 2025-11-04
    r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(:\d{2})?$", # 2025-11-04 13:45[:ss]
    r"^\d{2}/\d{2}/\d{4}$",                        # 04/11/2025
    r"^\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}(:\d{2})?$",
    r"^\d{2}-\d{2}-\d{4}$",
    r"^\d{2}-\d{2}-\d{4}\s+\d{2}:\d{2}(:\d{2})?$",
]

DATE_FORMATS = [
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%d/%m/%Y",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y %H:%M:%S",
    "%d-%m-%Y",
    "%d-%m-%Y %H:%M",
    "%d-%m-%Y %H:%M:%S",
]

ZERO_TS_STRINGS = {
    "00:00:00",
    "0000-00-00",
    "0000-00-00 00:00:00",
    "00000000",
    "00000000000000",
}
_time_only_re = re.compile(r"^\s*\d{1,2}:\d{2}(:\d{2}(\.\d{1,6})?)?\s*$")

# ============ HELPERS PARSE ============

def looks_like_date_series(s: pd.Series, sample_n: int = 200, threshold: float = 0.8) -> bool:
    if s.empty:
        return False
    sample = s.dropna().astype(str).head(sample_n)
    if sample.empty:
        return False
    def is_dateish(x: str) -> bool:
        for pat in DATE_PATTERNS:
            if re.match(pat, x.strip()):
                return True
        return False
    ratio = (sample.apply(is_dateish).sum() / len(sample))
    return ratio >= threshold

def parse_with_known_formats(s: pd.Series) -> pd.Series:
    """Intenta formatos explícitos; si no, infiere (silenciando warnings) sólo si parece fecha."""
    ss = s.astype(str)
    parsed = None
    for fmt in DATE_FORMATS:
        try:
            tmp = pd.to_datetime(ss, format=fmt, errors="coerce")
            if tmp.notna().mean() >= 0.7:
                parsed = tmp
                break
        except Exception:
            continue
    if parsed is None:
        if looks_like_date_series(s):
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Could not infer format.*")
                parsed = pd.to_datetime(ss, errors="coerce", utc=False)
        else:
            return s
    return parsed

def _is_zero_or_time_only_string(x: str) -> bool:
    xs = x.strip()
    return xs in ZERO_TS_STRINGS or bool(_time_only_re.match(xs))

def _parse_timestamp_or_none(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, datetime):
        return v
    if isinstance(v, date) and not isinstance(v, datetime):
        return datetime(v.year, v.month, v.day)
    s = str(v).strip()
    if _is_zero_or_time_only_string(s):
        # hora sola o “fecha cero” → None (o fecha base abajo en _fix_time_only_for_timestamp)
        return None
    ts = pd.to_datetime(s, errors="coerce")
    return None if pd.isna(ts) else ts

def _parse_date_or_none(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, date) and not isinstance(v, datetime):
        return v
    s = str(v).strip()
    if s in ZERO_TS_STRINGS or _time_only_re.match(s):
        return None
    ts = pd.to_datetime(s, errors="coerce")
    return None if pd.isna(ts) else ts.date()

def _fix_time_only_for_timestamp(v):
    """Para columnas TIMESTAMP: hora-sola → None o combinar con fecha base."""
    if v is None:
        return None
    if isinstance(v, time):
        return datetime.combine(DEFAULT_DATE_FOR_TIME_ONLY, v) if DEFAULT_DATE_FOR_TIME_ONLY else None
    s = str(v).strip()
    if _time_only_re.match(s):
        try:
            t = time.fromisoformat(s)
            return datetime.combine(DEFAULT_DATE_FOR_TIME_ONLY, t) if DEFAULT_DATE_FOR_TIME_ONLY else None
        except Exception:
            return None
    if s in ZERO_TS_STRINGS:
        return None
    return v

# ============ DB UTILS ============

def qident(name: str) -> str:
    return '"' + str(name).replace('"', '""') + '"'

def conectar_sqlserver(cfg: Dict) -> Engine:
    encoded_pwd = quote_plus(cfg["password"])
    driver_enc = cfg["driver"].replace(" ", "+")
    conn_str = (
        f"mssql+pyodbc://{cfg['username']}:{encoded_pwd}@{cfg['server']}/{cfg['database']}?driver={driver_enc}&TrustServerCertificate=yes"
    )
    engine = create_engine(conn_str, echo=VERBOSE_SQL, fast_executemany=True)
    engine.connect().close()
    return engine

def conectar_snowflake(cfg: Dict):
    return connect(
        account=cfg["account"],
        user=cfg["user"],
        password=cfg["password"],
        warehouse=cfg["warehouse"],
        database=cfg["database"],
        schema=cfg["schema"],
        role=cfg["role"],
        client_session_keep_alive=True
    )

def get_sqlserver_tables(engine: Engine, schema: str) -> List[str]:
    sql = """
    SELECT TABLE_NAME
    FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_SCHEMA = :schema
      AND TABLE_TYPE = 'BASE TABLE'
    ORDER BY TABLE_NAME
    """
    with engine.connect() as cx:
        names = [r[0] for r in cx.execute(text(sql), {"schema": schema}).fetchall()]
    def ok(n: str) -> bool:
        if INCLUDE_REGEX and not re.search(INCLUDE_REGEX, n, flags=re.IGNORECASE):
            return False
        if EXCLUDE_REGEX and re.search(EXCLUDE_REGEX, n, flags=re.IGNORECASE):
            return False
        return True
    return [n for n in names if ok(n)]

def get_sqlserver_pk_cols(engine: Engine, schema: str, table: str) -> List[str]:
    sql = """
    SELECT KCU.COLUMN_NAME
    FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS TC
    JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE KCU
      ON TC.CONSTRAINT_NAME = KCU.CONSTRAINT_NAME
     AND TC.TABLE_SCHEMA = KCU.TABLE_SCHEMA
     AND TC.TABLE_NAME = KCU.TABLE_NAME
    WHERE TC.TABLE_SCHEMA = :schema
      AND TC.TABLE_NAME   = :table
      AND TC.CONSTRAINT_TYPE = 'PRIMARY KEY'
    ORDER BY KCU.ORDINAL_POSITION
    """
    with engine.connect() as cx:
        rows = cx.execute(text(sql), {"schema": schema, "table": table}).fetchall()
    return [r[0] for r in rows]

def get_sqlserver_columns(engine: Engine, schema: str, table: str) -> List[Tuple[str, str, int, int, bool]]:
    sql = """
    SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH, NUMERIC_SCALE, IS_NULLABLE
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = :schema AND TABLE_NAME = :table
    ORDER BY ORDINAL_POSITION
    """
    with engine.connect() as cx:
        rows = cx.execute(text(sql), {"schema": schema, "table": table}).fetchall()
    out = []
    for r in rows:
        out.append((r[0], r[1], r[2] if r[2] is not None else -1, r[3] if r[3] is not None else 0, True if r[4] == "YES" else False))
    return out

def snowflake_table_exists(conn, schema: str, table: str) -> bool:
    """Check existencia usando INFORMATION_SCHEMA (case-insensitive)."""
    sql = """
    SELECT 1
    FROM INFORMATION_SCHEMA.TABLES
    WHERE UPPER(TABLE_SCHEMA) = UPPER(%s)
      AND UPPER(TABLE_NAME)   = UPPER(%s)
    LIMIT 1
    """
    cur = conn.cursor()
    try:
        cur.execute(sql, (schema, table))
        return cur.fetchone() is not None
    finally:
        cur.close()

def list_snowflake_columns(conn, schema: str, table: str) -> List[str]:
    cur = conn.cursor(DictCursor)
    try:
        cur.execute(f"DESC TABLE {qident(schema)}.{qident(table)}")
        rows = cur.fetchall()
        return [r['name'] for r in rows]
    finally:
        cur.close()

def build_table_ddl_from_df(schema: str, table: str, df: pd.DataFrame) -> str:
    cols = []
    sample_df = df.sample(min(len(df), STRING_SAMPLE_ROWS)) if len(df) > 0 else df
    for col in df.columns:
        sf_type = pandas_dtype_to_snowflake(col, df[col].dtype, sample_df[col] if col in sample_df else df[col])
        cols.append(f'{qident(col)} {sf_type}')
    cols_block = ",\n  ".join(cols)
    return f"CREATE TABLE {qident(schema)}.{qident(table)} (\n  {cols_block}\n)"

def add_missing_columns(conn, schema: str, table: str, df: pd.DataFrame):
    cur = conn.cursor(DictCursor)
    try:
        cur.execute(f"DESC TABLE {qident(schema)}.{qident(table)}")
        dest_cols = {row['name'].upper(): row for row in cur.fetchall()}
        for col in df.columns:
            if col.upper() not in dest_cols:
                sf_type = pandas_dtype_to_snowflake(col, df[col].dtype, df[col])
                alter = f"ALTER TABLE {qident(schema)}.{qident(table)} ADD COLUMN {qident(col)} {sf_type}"
                cur.execute(alter)
                print(f"    ↳ Añadida columna {col} {sf_type} en {schema}.{table}.")
    finally:
        cur.close()

def pandas_dtype_to_snowflake(colname: str, dtype, sample_series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(dtype):
        return "BOOLEAN"
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return "TIMESTAMP_NTZ"
    if pd.api.types.is_integer_dtype(dtype):
        return "NUMBER(38,0)"
    if pd.api.types.is_float_dtype(dtype):
        return "NUMBER(38,10)"
    if pd.api.types.is_object_dtype(dtype):
        if sample_series.dropna().apply(lambda x: isinstance(x, (bytes, bytearray))).any():
            return "BINARY"
        if sample_series.dropna().apply(lambda x: isinstance(x, decimal.Decimal)).any():
            return "NUMBER(38,10)"
        lengths = sample_series.dropna().astype(str).str.len()
        max_len = int(lengths.max()) if not lengths.empty else 0
        if max_len <= 255:
            return "VARCHAR(255)"
        elif max_len <= 4000:
            return "VARCHAR(4000)"
        elif max_len <= 32000:
            return "VARCHAR(32000)"
        else:
            return f"VARCHAR({MAX_VARCHAR})"
    if pd.api.types.is_categorical_dtype(dtype):
        return "VARCHAR(4000)"
    return f"VARCHAR({MAX_VARCHAR})"

# ============ NORMALIZACIÓN Y COERCIÓN ============

def normalize_column_name(name: str) -> str:
    return re.sub(r'[^A-Za-z0-9_]', '_', str(name))

def normalize_dataframe_for_snowflake(df: pd.DataFrame) -> pd.DataFrame:
    """Limpieza inicial guiada por pandas (fechas, decimales, bytes, booleanos “raros”)."""
    df = df.copy()
    df.columns = [normalize_column_name(c) for c in df.columns]

    for col in df.columns:
        s = df[col]

        # Datetime nativo → NTZ (naive)
        if pd.api.types.is_datetime64_any_dtype(s) or str(s.dtype).startswith("datetime64[ns"):
            s = pd.to_datetime(s, errors='coerce')
            df[col] = s.dt.tz_localize(None)
            continue

        # Objetos con posibles fechas/decimales/bytes
        if s.dtype == object:
            if s.dropna().apply(lambda x: isinstance(x, decimal.Decimal)).any():
                df[col] = s.where(s.notna(), None)
                continue
            if s.dropna().apply(lambda x: isinstance(x, (bytes, bytearray))).any():
                df[col] = s.where(s.notna(), None)
                continue
            parsed = parse_with_known_formats(s)
            if pd.api.types.is_datetime64_any_dtype(parsed):
                df[col] = parsed.dt.tz_localize(None)
                continue

        # Booleanos “raros”: 0/1, Y/N, true/false
        if not pd.api.types.is_bool_dtype(s):
            unique_small = s.dropna().unique()
            if len(unique_small) <= 5:
                m = {'0': False, '1': True, 0: False, 1: True,
                     'true': True, 'false': False, 'TRUE': True, 'FALSE': False,
                     'Y': True, 'N': False, 'y': True, 'n': False}
                try:
                    mapped = pd.Series([m.get(v, v) for v in s], index=s.index)
                    if set(pd.unique(mapped.dropna())) <= {True, False}:
                        df[col] = mapped.astype('boolean')
                except Exception:
                    pass

    # NaN/NaT → None (Snowflake = NULL)
    df = df.where(pd.notnull(df), None)
    return df

def coerce_df_to_dest_types(df: pd.DataFrame, dest_types: dict) -> pd.DataFrame:
    """
    Ajusta valores del DF para que respeten los tipos del destino (DESC TABLE).
      - NUMBER: boolean -> 0/1; textos numéricos -> número
      - BOOLEAN: 0/1/Y/N/true/false -> bool
      - TIMESTAMP: strings -> datetime (None si “hora sola”/cero)
      - DATE: strings -> date (None si “hora sola”/cero)
      - TIME: → string 'HH:MM:SS[.ffffff]'
      - BINARY: bytearray/memoryview -> bytes
      - VARIANT: dict/list -> JSON string
      - VARCHAR: str (si bytes → UTF-8 o '0x...' hex)
    """
    out = df.copy()

    def is_number_type(t: str) -> bool:
        t = t.upper()
        return t.startswith(("NUMBER", "DECIMAL", "NUMERIC"))
    def is_timestamp_type(t: str) -> bool:
        return t.upper().startswith("TIMESTAMP")
    def is_date_type(t: str) -> bool:
        return t.upper().startswith("DATE")
    def is_time_type(t: str) -> bool:
        return t.upper().startswith("TIME")
    def is_boolean_type(t: str) -> bool:
        return t.upper().startswith("BOOLEAN")
    def is_varchar_type(t: str) -> bool:
        t = t.upper()
        return t.startswith(("VARCHAR", "TEXT", "STRING"))
    def is_binary_type(t: str) -> bool:
        t = t.upper()
        return t.startswith(("BINARY", "VARBINARY"))
    def is_variant_type(t: str) -> bool:
        return t.upper().startswith("VARIANT")

    for col in out.columns:
        t = dest_types.get(col.upper())
        if not t:
            continue
        s = out[col]

        # NUMBER
        if is_number_type(t):
            if pd.api.types.is_bool_dtype(s) or set(pd.unique(s.dropna())) <= {True, False}:
                out[col] = s.map({True: 1, False: 0})
                continue
            if s.dtype == object:
                def to_num(x):
                    if x is None or (isinstance(x, float) and pd.isna(x)):
                        return None
                    if isinstance(x, (int, float, decimal.Decimal)):
                        return float(x) if isinstance(x, decimal.Decimal) else x
                    xs = str(x).strip().replace(" ", "").replace("\u00A0", "")
                    # 1.000,50 → 1000.50
                    if re.match(r"^\d{1,3}(\.\d{3})+,\d+$", xs):
                        xs = xs.replace(".", "").replace(",", ".")
                    elif re.match(r"^\d+,\d+$", xs):
                        xs = xs.replace(",", ".")
                    else:
                        xs = xs.replace(",", "")
                    try:
                        return int(xs) if re.match(r"^[+-]?\d+$", xs) else float(xs)
                    except Exception:
                        return None
                out[col] = s.map(to_num)
                continue

        # BOOLEAN
        if is_boolean_type(t):
            m = {'0': False, '1': True, 0: False, 1: True,
                 'true': True, 'false': False, 'TRUE': True, 'FALSE': False,
                 'Y': True, 'N': False, 'y': True, 'n': False}
            out[col] = s.map(lambda v: m.get(v, v))
            continue

        # TIMESTAMP
        if is_timestamp_type(t):
            out[col] = s.map(_parse_timestamp_or_none).map(_fix_time_only_for_timestamp)
            continue

        # DATE
        if is_date_type(t):
            out[col] = s.map(_parse_date_or_none)
            continue

        # TIME
        if is_time_type(t):
            def to_timestr(v):
                if v is None or (isinstance(v, float) and pd.isna(v)):
                    return None
                if isinstance(v, time):
                    return v.isoformat()
                if isinstance(v, datetime):
                    return v.time().isoformat()
                try:
                    pv = pd.to_datetime(v, errors="coerce")
                    if pd.isna(pv):
                        return None
                    return pv.time().isoformat()
                except Exception:
                    return None
            out[col] = s.map(to_timestr)
            continue

        # BINARY/VARBINARY
        if is_binary_type(t) and s.dtype == object:
            out[col] = s.map(lambda x: (bytes(x) if isinstance(x, (bytearray, memoryview)) else x))
            continue

        # VARIANT
        if is_variant_type(t) and s.dtype == object:
            def to_json(v):
                if v is None or (isinstance(v, float) and pd.isna(v)):
                    return None
                if isinstance(v, (dict, list)):
                    return json.dumps(v, ensure_ascii=False)
                return v
            out[col] = s.map(to_json)
            continue

        # VARCHAR/TEXT/STRING
        if is_varchar_type(t):
            def to_str_if_bytes(v):
                if v is None or (isinstance(v, float) and pd.isna(v)):
                    return None
                if isinstance(v, (bytes, bytearray, memoryview)):
                    try:
                        return bytes(v).decode("utf-8")
                    except Exception:
                        return "0x" + bytes(v).hex()
                return v
            out[col] = s.map(to_str_if_bytes)

    return out

def sanitize_for_snowflake(df: pd.DataFrame) -> pd.DataFrame:
    """
    Deja el DF listo para bindear:
      - datetime64/Timestamp/numpy.datetime64 → datetime (naive)
      - date → date (ok)
      - time → string 'HH:MM:SS'
      - bytearray/memoryview → bytes
      - Timedelta → None
      - pd.NA/NaN/NaT → None
      - fuerza dtype object para eliminar NAType en Int64/boolean
    """
    out = df.copy()

    for col in out.columns:
        s = out[col]

        # datetime64 → datetime naive
        if pd.api.types.is_datetime64_any_dtype(s) or str(s.dtype).startswith("datetime64["):
            s = pd.to_datetime(s, errors="coerce")
            try:
                s = s.dt.tz_localize(None)
            except Exception:
                pass
            out[col] = s.apply(lambda x: x.to_pydatetime() if pd.notnull(x) else None)
            continue

        # timedelta → None
        if pd.api.types.is_timedelta64_dtype(s):
            out[col] = s.apply(lambda x: None)
            continue

        if s.dtype == object:
            def fix_obj(x):
                if x is None or (isinstance(x, float) and pd.isna(x)):
                    return None
                # strings “hora sola”/cero → None (última defensa)
                if isinstance(x, str) and _is_zero_or_time_only_string(x):
                    return None
                # pandas.Timestamp
                if isinstance(x, pd.Timestamp):
                    try:
                        if x.tzinfo is not None:
                            x = x.tz_convert(None)
                    except Exception:
                        try:
                            x = x.tz_localize(None)
                        except Exception:
                            pass
                    return x.to_pydatetime()
                # numpy.datetime64
                if isinstance(x, (np.datetime64,)):
                    xx = pd.to_datetime(x, errors="coerce")
                    return xx.to_pydatetime() if pd.notnull(xx) else None
                # datetime → naive
                if isinstance(x, datetime):
                    return x.replace(tzinfo=None)
                # date → ok
                if isinstance(x, date) and not isinstance(x, datetime):
                    return x
                # time → string
                if isinstance(x, time):
                    return x.isoformat()
                # bytearray/memoryview → bytes
                if isinstance(x, (bytearray, memoryview)):
                    return bytes(x)
                # pd.NA
                if x is pd.NA:
                    return None
                return x
            out[col] = s.map(fix_obj)

        # eliminar dtypes con NAType
        out[col] = out[col].astype(object)

    # NaN/NaT → None
    out = out.where(pd.notnull(out), None)
    return out

# ============ I/O Y DDL/DML ============

def chunk_iter(iterable, size):
    it = iter(iterable)
    while True:
        batch = []
        try:
            for _ in range(size):
                batch.append(next(it))
        except StopIteration:
            if batch:
                yield batch
            break
        yield batch

def prepare_insert_statement(schema: str, table: str, columns: List[str]) -> str:
    placeholders = ", ".join(["%s"] * len(columns))
    cols = ", ".join(qident(c) for c in columns)
    return f'INSERT INTO {qident(schema)}.{qident(table)} ({cols}) VALUES ({placeholders})'

def create_temp_like(conn, schema: str, table: str) -> str:
    temp_name = f"TMP_{table}_{uuid.uuid4().hex[:8]}"
    sql = f"CREATE TEMP TABLE {qident(schema)}.{qident(temp_name)} LIKE {qident(schema)}.{qident(table)}"
    cur = conn.cursor()
    try:
        cur.execute(sql)
    finally:
        cur.close()
    return temp_name

def merge_from_temp(conn, schema: str, target: str, temp: str, pk_cols: List[str], all_cols: List[str]):
    on_clause = " AND ".join([f"T.{qident(c)} = S.{qident(c)}" for c in pk_cols])
    set_clause = ", ".join([f"{qident(c)} = S.{qident(c)}" for c in all_cols if c.upper() not in {p.upper() for p in pk_cols}])
    insert_cols = ", ".join(qident(c) for c in all_cols)
    insert_vals = ", ".join([f"S.{qident(c)}" for c in all_cols])
    sql = f"""
    MERGE INTO {qident(schema)}.{qident(target)} AS T
    USING {qident(schema)}.{qident(temp)} AS S
      ON {on_clause}
    WHEN MATCHED THEN UPDATE SET {set_clause}
    WHEN NOT MATCHED THEN INSERT ({insert_cols}) VALUES ({insert_vals})
    """
    cur = conn.cursor()
    try:
        cur.execute(sql)
    finally:
        cur.close()

def truncate_table(conn, schema: str, table: str):
    cur = conn.cursor()
    try:
        cur.execute(f"TRUNCATE TABLE {qident(schema)}.{qident(table)}")
    finally:
        cur.close()

def ensure_table(conn, schema: str, table: str, df: pd.DataFrame):
    if not snowflake_table_exists(conn, schema, table):
        ddl = build_table_ddl_from_df(schema, table, df)
        cur = conn.cursor()
        try:
            cur.execute(ddl)
        finally:
            cur.close()
        print(f"  ✅ Tabla creada: {schema}.{table}")
    else:
        add_missing_columns(conn, schema, table, df)

def read_sqlserver_table(engine: Engine, schema: str, table: str) -> pd.DataFrame:
    query = f'SELECT * FROM {qident(schema)}.{qident(table)}'
    if READ_CHUNK_ROWS:
        chunks = []
        for chunk in pd.read_sql_query(text(query), engine, chunksize=READ_CHUNK_ROWS):
            chunks.append(chunk)
        return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
    else:
        return pd.read_sql_query(text(query), engine)

# ============ EJECUCIÓN PRINCIPAL ============

def main():
    print("🔗 Conectando a SQL Server y Snowflake…")
    engine_sql = conectar_sqlserver(SQL_CONFIG)
    conn_sf = conectar_snowflake(SNOWFLAKE_CONFIG)

    schema_sql = SQL_CONFIG["schema"]
    schema_sf = SNOWFLAKE_CONFIG["schema"]

    tablas = get_sqlserver_tables(engine_sql, schema_sql)
    if not tablas:
        print(f"⚠️ No se encontraron tablas BASE TABLE en el esquema {schema_sql}.")
        conn_sf.close()
        return

    print(f"📊 Se procesarán {len(tablas)} tablas desde SQL Server (esquema {schema_sql}).")

    resumen = []
    creadas_sin_datos = []

    try:
        for table in tablas:
            print(f"\n🔍 Tabla: {table}")
            try:
                # 1) Metadata origen
                pk_cols = get_sqlserver_pk_cols(engine_sql, schema_sql, table)
                src_cols_meta = get_sqlserver_columns(engine_sql, schema_sql, table)

                # 2) Datos
                df = read_sqlserver_table(engine_sql, schema_sql, table)
                print(f"   → Leídos {len(df)} registros de origen.")

                # 3) Normalización base
                if df.empty:
                    col_names = [normalize_column_name(c[0]) for c in src_cols_meta]
                    df = pd.DataFrame(columns=col_names)
                else:
                    df = normalize_dataframe_for_snowflake(df)

                # 4) Estructura destino
                ensure_table(conn_sf, schema_sf, table, df)

                # 5) Carga
                if len(df) == 0:
                    resumen.append({"table_name": table, "action": "CREATE_ONLY", "rows": 0, "had_pk": bool(pk_cols), "note": "Tabla creada sin datos"})
                    creadas_sin_datos.append({"table_name": table})
                    print(f"   ⚠️ Sin datos. Solo estructura en {schema_sf}.{table}.")
                    continue

                # Alinear columnas al destino
                dest_cols = list_snowflake_columns(conn_sf, schema_sf, table)
                for c in dest_cols:
                    if c not in df.columns:
                        df[c] = None
                df = df[dest_cols]

                # Tipos destino + coerción fuerte
                dest_types = snowflake_dest_coltypes(conn_sf, schema_sf, table)
                df = coerce_df_to_dest_types(df, dest_types)

                # Airbag para TIMESTAMP con hora-sola (ej. "11:02:20.070000")
                for col in df.columns:
                    t = dest_types.get(col.upper(), "")
                    if t.upper().startswith("TIMESTAMP"):
                        df[col] = df[col].map(_fix_time_only_for_timestamp)

                # Sanitizar para bindeo
                df = sanitize_for_snowflake(df)

                rows = [tuple(r) for r in df.itertuples(index=False, name=None)]

                if pk_cols:
                    print(f"   → PK detectada: {pk_cols}. Se hará MERGE (upsert).")
                    tmp = create_temp_like(conn_sf, schema_sf, table)
                    insert_sql_tmp = prepare_insert_statement(schema_sf, tmp, dest_cols)
                    cur = conn_sf.cursor()
                    try:
                        for batch in chunk_iter(rows, INSERT_BATCH_SIZE):
                            cur.executemany(insert_sql_tmp, batch)
                    finally:
                        cur.close()
                    merge_from_temp(conn_sf, schema_sf, table, tmp, pk_cols, dest_cols)
                    resumen.append({"table_name": table, "action": "MERGE", "rows": len(df), "had_pk": True, "note": f"Upsert por PK ({', '.join(pk_cols)})"})
                    print(f"   ✅ Upsert completado ({len(df)} filas).")
                else:
                    print("   → Sin PK. Se hará TRUNCATE + INSERT (recarga idempotente).")
                    truncate_table(conn_sf, schema_sf, table)
                    insert_sql = prepare_insert_statement(schema_sf, table, dest_cols)
                    cur = conn_sf.cursor()
                    try:
                        for batch in chunk_iter(rows, INSERT_BATCH_SIZE):
                            cur.executemany(insert_sql, batch)
                    finally:
                        cur.close()
                    resumen.append({"table_name": table, "action": "TRUNCATE+INSERT", "rows": len(df), "had_pk": False, "note": "Recarga completa sin duplicados"})
                    print(f"   ✅ Recarga completada ({len(df)} filas).")

            except Exception as e:
                resumen.append({"table_name": table, "action": "ERROR", "rows": 0, "had_pk": None, "note": f"{type(e).__name__}: {e}"})
                print(f"   ❌ Error en tabla '{table}': {e}")
                continue

    finally:
        conn_sf.close()

    # 6) Reportes finales
    df_resumen = pd.DataFrame(resumen)
    df_resumen.to_csv("replicacion_resumen.csv", index=False, encoding="utf-8")
    if creadas_sin_datos:
        pd.DataFrame(creadas_sin_datos).to_csv("tablas_creadas_vacias.csv", index=False, encoding="utf-8")

    print("\n🎉 ¡Proceso completado!")
    print("   → Resumen: replicacion_resumen.csv")
    if creadas_sin_datos:
        print("   → Tablas vacías creadas: tablas_creadas_vacias.csv")

if __name__ == "__main__":
    main()
