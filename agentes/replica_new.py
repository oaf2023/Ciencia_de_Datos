#!/usr/bin/env python3
# Nombre:        replicar_tablas_sqlserver_a_snowflake_v2_1.py
# Fecha:         05/11/2025
# Utilidad:      Replica SQL Server→Snowflake con saneo extremo de identificadores (evita 'NAN'),
#                validación final de DDL/INSERT y conexiones resilientes. Concurrencia si Python ≥ 3.13.
# Conexiones:    SQLAlchemy+pyodbc (SQL Server) y snowflake-connector-python (Snowflake).
# Ejemplo:       python replicar_tablas_sqlserver_a_snowflake_v2_1.py

import os, sys, csv, re, math
from urllib.parse import quote_plus
from typing import List, Dict, Tuple
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from snowflake.connector import connect
from concurrent.futures import ThreadPoolExecutor, as_completed

# === CONFIG ===
SQL_CONFIG = {
    "username": "rdgp",
    "password": "P3muGP@386x",
    "server": r"IBMSQLN1\DynamicsChile",
    "database": "GPCPR",
    "schema": "dbo",
    "driver": "ODBC Driver 17 for SQL Server",
}
SNOWFLAKE_CONFIG = {
    "account": os.getenv("SNOWFLAKE_ACCOUNT", "QOB68501-GENOMMALAB"),
    "user": os.getenv("SNOWFLAKE_USER", "OAFONTANA"),
    "password": os.getenv("SNOWFLAKE_PASSWORD", "Familiafontana2025##"),
    "warehouse": "GENOMMA",
    "database": "DEV_CNS_CHI",
    "schema": "FACTURACION",
    "role": os.getenv("SNOWFLAKE_ROLE", "OAFONTANA_ROLE"),
}
MAX_WORKERS = 6

# === helpers versión ===
def es_py313_o_mayor() -> bool:
    return sys.version_info >= (3, 13)

# === conexión robusta ===
def conectar_sqlserver(cfg: Dict) -> Engine:
    driver_enc = cfg["driver"].replace(" ", "+")
    conn_str = (
        f"mssql+pyodbc://{cfg['username']}:{quote_plus(cfg['password'])}"
        f"@{cfg['server']}/{cfg['database']}?driver={driver_enc}&TrustServerCertificate=yes"
    )
    eng = create_engine(conn_str, echo=False, pool_pre_ping=True, pool_recycle=300, pool_size=5, max_overflow=5)
    with eng.connect() as c:
        c.execute(text("SELECT 1"))
    return eng

def conectar_snowflake(cfg: Dict):
    cn = connect(**cfg)
    with cn.cursor() as cur:
        cur.execute("SELECT CURRENT_VERSION()")
        cur.fetchone()
    return cn

# === saneo de nombres ===
_RESERVED = {"NAN", "NULL", "NONE"}
_VALID_COL_RE = re.compile(r'[^A-Za-z0-9_]+')

def _force_str(x) -> str:
    try:
        return "" if x is None or (isinstance(x, float) and math.isnan(x)) else str(x)
    except Exception:
        return str(x)

def limpiar_nombre_columna(c: str, idx: int) -> str:
    raw = _force_str(c).strip()
    up = raw.upper()
    if (raw == "") or (up in _RESERVED):
        raw = f"COL_{idx:03d}"
    raw = _VALID_COL_RE.sub("_", raw)
    if raw == "" or raw.upper() in _RESERVED:
        raw = f"COL_{idx:03d}"
    if raw[0].isdigit():
        raw = f"COL_{idx:03d}_{raw}"
    return raw

def deduplicar(cols: List[str]) -> List[str]:
    seen = {}
    out = []
    for c in cols:
        key = c.upper()
        if key not in seen:
            seen[key] = 0
            out.append(c)
        else:
            seen[key] += 1
            out.append(f"{c}_{seen[key]}")
    return out

def _validar_identificadores_final(cols: List[str]) -> List[str]:
    """Segundo cinturón de seguridad: si algo quedó como NAN/NULL/NONE o vacío, renombra COL_###."""
    res = []
    for i, c in enumerate(cols):
        if not c or c.strip() == "" or c.upper() in _RESERVED:
            res.append(f"COL_{i:03d}")
        else:
            res.append(c)
    return deduplicar(res)

# === tipos ===
def mapear_tipo_snowflake(tipo_sql: str) -> str:
    t = (tipo_sql or "").upper()
    if "INT" in t:
        return "INTEGER"
    if any(x in t for x in ["DECIMAL", "NUMERIC", "MONEY", "SMALLMONEY", "FLOAT", "REAL"]):
        return "FLOAT"
    if any(x in t for x in ["DATETIME", "SMALLDATETIME", "DATE", "TIME"]):
        return "TIMESTAMP_NTZ"
    if "BIT" in t:
        return "BOOLEAN"
    if any(x in t for x in ["BINARY", "VARBINARY", "IMAGE", "ROWVERSION"]):
        return "VARCHAR(16777216)"
    return "VARCHAR(16777216)"

def obtener_metadatos(engine: Engine, schema: str, tabla: str) -> List[Dict]:
    q = """
    SELECT COLUMN_NAME, DATA_TYPE
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = :schema AND TABLE_NAME = :tabla
    ORDER BY ORDINAL_POSITION
    """
    with engine.connect() as conn:
        dfm = pd.read_sql_query(text(q), conn, params={"schema": schema, "tabla": tabla})
    out = []
    for _, r in dfm.iterrows():
        out.append({"col_orig": r["COLUMN_NAME"], "tipo_sql": r["DATA_TYPE"], "tipo_sf": mapear_tipo_snowflake(r["DATA_TYPE"])})
    return out

def normalizar_df(df: pd.DataFrame, metas: List[Dict]) -> Tuple[pd.DataFrame, List[str]]:
    cols = [limpiar_nombre_columna(c, i) for i, c in enumerate(df.columns)]
    cols = deduplicar(cols)
    df = df.copy()
    df.columns = cols

    tipos = []
    for col in df.columns:
        s = df[col]
        # datetimes → texto estándar (Snowflake parsea si quisieras)
        if pd.api.types.is_datetime64_any_dtype(s):
            df[col] = s.dt.strftime("%Y-%m-%d %H:%M:%S").where(s.notna(), None)
            tipos.append("TIMESTAMP_NTZ"); continue
        # TIME/objetos → str
        if s.map(lambda x: hasattr(x, "isoformat")).any():
            df[col] = s.map(lambda v: None if pd.isna(v) else str(v))
            tipos.append("VARCHAR(16777216)"); continue
        # bytes → HEX
        if s.map(lambda x: isinstance(x, (bytes, bytearray))).any():
            df[col] = s.map(lambda b: (b.hex() if isinstance(b, (bytes, bytearray)) else (None if pd.isna(b) else str(b))))
            tipos.append("VARCHAR(16777216)"); continue
        if pd.api.types.is_bool_dtype(s):
            tipos.append("BOOLEAN"); continue
        if pd.api.types.is_numeric_dtype(s):
            tipos.append("FLOAT"); continue
        # por defecto
        tipos.append("VARCHAR(16777216)")

    # **validación final** (evita NAN definitivo)
    df.columns = _validar_identificadores_final(list(df.columns))
    tipos = [str(t or "VARCHAR(16777216)") for t in tipos]
    return df, tipos

# === DDL / INSERT con cinturón final ===
def _quote_ident(s: str) -> str:
    return '"' + s.replace('"', '""') + '"'

def crear_tabla_en_snowflake(conn_sf, schema: str, tabla: str, columnas: List[str], tipos: List[str], debug_preview: bool = True):
    columnas = _validar_identificadores_final(columnas)
    ddl_cols = [f'{_quote_ident(c)} {str(t)}' for c, t in zip(columnas, tipos)]
    ddl = f'CREATE OR REPLACE TABLE {_quote_ident(schema)}.{_quote_ident(tabla)} (\n  {", ".join(ddl_cols)}\n);'
    if debug_preview:
        print("  🧪 DDL preview:", ddl[:180].replace("\n", " "), "...")
    with conn_sf.cursor() as cur:
        cur.execute(ddl)

def insertar_lotes(conn_sf, schema: str, tabla: str, df: pd.DataFrame, batch: int = 10_000):
    cols = _validar_identificadores_final(list(df.columns))
    col_list = ", ".join(_quote_ident(c) for c in cols)
    placeholders = ", ".join(["%s"] * len(cols))
    sql = f'INSERT INTO {_quote_ident(schema)}.{_quote_ident(tabla)} ({col_list}) VALUES ({placeholders})'
    data_iter = (tuple(x) for x in df.itertuples(index=False, name=None))
    buf = []
    with conn_sf.cursor() as cur:
        for row in data_iter:
            buf.append(row)
            if len(buf) >= batch:
                cur.executemany(sql, buf); buf.clear()
        if buf:
            cur.executemany(sql, buf)

# === pipeline por tabla ===
def procesar_tabla(nombre_tabla: str, engine_sql: Engine, conn_sf, schema_sql: str, schema_sf: str, log_rows: List[Dict]):
    try:
        print(f"\n🔍 Procesando tabla: {nombre_tabla}")
        with engine_sql.connect() as conn:
            cnt = pd.read_sql_query(text('SELECT COUNT(*) AS cnt FROM "{}"."{}"'.format(schema_sql, nombre_tabla)), conn)
        n = int(cnt.iloc[0]["cnt"])
        if n == 0:
            print(f"  ⚠️ Tabla {nombre_tabla} vacía. Ignorada."); return

        print(f"  → Tabla contiene {n} registros. Analizando estructura...")
        metas = obtener_metadatos(engine_sql, schema_sql, nombre_tabla)
        with engine_sql.connect() as conn:
            df = pd.read_sql_query(text('SELECT * FROM "{}"."{}"'.format(schema_sql, nombre_tabla)), conn)

        df_norm, tipos = normalizar_df(df, metas)
        # **crear** y **cargar**
        crear_tabla_en_snowflake(conn_sf, SNOWFLAKE_CONFIG["schema"], nombre_tabla, list(df_norm.columns), tipos, debug_preview=True)
        insertar_lotes(conn_sf, SNOWFLAKE_CONFIG["schema"], nombre_tabla, df_norm)

        # auditoría
        for i, orig in enumerate(df.columns):
            log_rows.append({
                "tabla": nombre_tabla,
                "columna_original": str(orig),
                "columna_limpia": df_norm.columns[i] if i < len(df_norm.columns) else "",
                "tipo_snowflake": tipos[i] if i < len(tipos) else "",
            })
        print(f"  ✅ {n} registros insertados en Snowflake.")
    except Exception as e:
        print(f"  ❌ Error en tabla '{nombre_tabla}': {e}")

# === main ===
def main():
    if not os.path.exists("tablas.csv"):
        raise FileNotFoundError("Archivo 'tablas.csv' no encontrado.")
    with open("tablas.csv", encoding="utf-8-sig") as f:
        tablas = [r["table_name"].strip() for r in csv.DictReader(f) if r.get("table_name", "").strip()]
    if not tablas:
        print("⚠️ 'tablas.csv' vacío o sin columna table_name."); return

    print(f"📊 Procesando {len(tablas)} tablas desde SQL Server...")
    eng = conectar_sqlserver(SQL_CONFIG)
    sf = conectar_snowflake(SNOWFLAKE_CONFIG)

    log_rows: List[Dict] = []
    if es_py313_o_mayor():
        workers = min(MAX_WORKERS, max(1, os.cpu_count() or 4))
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(procesar_tabla, t, eng, sf, SQL_CONFIG["schema"], SNOWFLAKE_CONFIG["schema"], log_rows) for t in tablas]
            for _ in as_completed(futs): pass
    else:
        for t in tablas:
            procesar_tabla(t, eng, sf, SQL_CONFIG["schema"], SNOWFLAKE_CONFIG["schema"], log_rows)

    if log_rows:
        pd.DataFrame(log_rows).to_csv("mapeo_tipos.csv", index=False, encoding="utf-8-sig")
        print(f"\n📄 Auditoría: mapeo_tipos.csv ({len(log_rows)} columnas mapeadas)")
    sf.close()
    print("\n🎉 Proceso finalizado.")

if __name__ == "__main__":
    main()
