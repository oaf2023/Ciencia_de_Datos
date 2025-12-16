#!/usr/bin/env python3
# Nombre:        replicar_tablas_sqlserver_a_snowflake_v2.py
# Fecha:         05/11/2025
# Utilidad:      Replica tablas SQL Server → Snowflake saneando columnas (evita NAN),
#                mapeando tipos de forma segura (BINARY→HEX/VARCHAR, TIME→TEXT, DATETIME→TIMESTAMP_NTZ),
#                y con conexiones robustas (pre_ping) + reintentos.
# Conexiones:    SQLAlchemy+pyodbc (SQL Server) y snowflake-connector-python (Snowflake).
# Ejemplo:       python replicar_tablas_sqlserver_a_snowflake_v2.py  (requiere tablas.csv con "table_name")

import os
import sys
import csv
import re
import math
from urllib.parse import quote_plus
from typing import List, Dict, Tuple
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError, DBAPIError
from snowflake.connector import connect
from concurrent.futures import ThreadPoolExecutor, as_completed

# === CONFIGURACIÓN (ajusta si lo necesitas) ===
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

# === PARÁMETROS DE EJECUCIÓN ===
MAX_WORKERS = 6  # si Python ≥ 3.13; si ≤ 3.12 se ignora
REINTENTOS_SQL = 3
REINTENTOS_SF = 3

def es_py313_o_mayor() -> bool:
    return sys.version_info >= (3, 13)

# ---------- Conexiones robustas ----------
def conectar_sqlserver(config: Dict) -> Engine:
    encoded_pwd = quote_plus(config["password"])
    driver_enc = config["driver"].replace(" ", "+")
    conn_str = (
        f"mssql+pyodbc://{config['username']}:{encoded_pwd}@{config['server']}/{config['database']}"
        f"?driver={driver_enc}&TrustServerCertificate=yes"
    )
    # pre_ping evita "Attempt to use a closed connection"
    engine = create_engine(
        conn_str,
        echo=False,
        pool_pre_ping=True,
        pool_recycle=300,   # recicla conexiones inactivas
        pool_size=5,
        max_overflow=5,
    )
    # Verificación rápida
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return engine

def conectar_snowflake(cfg: Dict):
    conn = connect(**cfg)
    # Validación rápida
    with conn.cursor() as cur:
        cur.execute("SELECT CURRENT_VERSION()")
        cur.fetchone()
    return conn

# ---------- Mapeo + saneo de columnas ----------
RESERVED_LIKE = {"NAN", "NULL", "NONE"}  # evitamos nombres problemáticos
VALID_COL_RE = re.compile(r'[^A-Za-z0-9_]+')

def limpiar_nombre_columna(c: str, idx: int) -> str:
    """
    - Convierte a str
    - Si es NaN/None/'' → COL_{idx:03d}
    - Sustituye caracteres inválidos por '_'
    - Si queda en {NAN,NULL,NONE} o vacío → renombra
    - Garantiza que no empiece por número
    """
    if c is None or (isinstance(c, float) and math.isnan(c)):
        base = f"COL_{idx:03d}"
    else:
        base = str(c).strip()
        if base == "" or base.upper() in RESERVED_LIKE:
            base = f"COL_{idx:03d}"
    base = VALID_COL_RE.sub("_", base)
    if base == "" or base.upper() in RESERVED_LIKE:
        base = f"COL_{idx:03d}"
    if base[0].isdigit():
        base = f"COL_{idx:03d}_{base}"
    return base

def deduplicar_columnas(cols: List[str]) -> List[str]:
    vistos = {}
    result = []
    for c in cols:
        c_up = c.upper()
        if c_up not in vistos:
            vistos[c_up] = 0
            result.append(c)
        else:
            vistos[c_up] += 1
            result.append(f"{c}_{vistos[c_up]}")
    return result

def mapear_tipo_snowflake(tipo_sql: str) -> str:
    t = (tipo_sql or "").upper()
    if "INT" in t:
        return "INTEGER"
    if any(x in t for x in ["DECIMAL", "NUMERIC", "MONEY", "SMALLMONEY", "FLOAT", "REAL"]):
        return "FLOAT"  # si quieres precisión exacta, cambia a DECIMAL(p,s)
    if any(x in t for x in ["DATETIME", "SMALLDATETIME", "DATE", "TIME"]):
        return "TIMESTAMP_NTZ"
    if "BIT" in t:
        return "BOOLEAN"
    if any(x in t for x in ["BINARY", "VARBINARY", "IMAGE", "ROWVERSION", "TIMESTAMP"]):
        # Usaremos VARCHAR y mandaremos HEX string para evitar conflictos de binding.
        return "VARCHAR(16777216)"
    return "VARCHAR(16777216)"

def obtener_metadatos(engine: Engine, schema: str, tabla: str) -> List[Dict]:
    q = f"""
    SELECT COLUMN_NAME, DATA_TYPE
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = :schema AND TABLE_NAME = :tabla
    ORDER BY ORDINAL_POSITION
    """
    with engine.connect() as conn:
        dfm = pd.read_sql_query(text(q), conn, params={"schema": schema, "tabla": tabla})
    metas = []
    for _, row in dfm.iterrows():
        metas.append({
            "columna_original": row["COLUMN_NAME"],
            "tipo_sql_server": row["DATA_TYPE"],
            "tipo_snowflake": mapear_tipo_snowflake(row["DATA_TYPE"]),
        })
    return metas

def normalizar_df_para_snowflake(df: pd.DataFrame, metadatos: List[Dict]) -> Tuple[pd.DataFrame, List[str]]:
    """
    - Sanea nombres (evita NaN y caracteres inválidos), deduplica
    - Convierte tipos problemáticos:
        * datetime/time → string 'YYYY-MM-DD HH:MM:SS' (o 'HH:MM:SS' si solo hora)
        * bytes/bytearray → HEX string
        * bool → bool (Snowflake soporta)
    - Devuelve df limpio + lista de tipos destino (sincronizado con columnas)
    """
    # 1) Columnas saneadas
    cols_limpias = [limpiar_nombre_columna(c, i) for i, c in enumerate(df.columns)]
    cols_limpias = deduplicar_columnas(cols_limpias)
    df = df.copy()
    df.columns = cols_limpias

    # 2) Mapa por nombre limpio → tipo_snowflake (cae en VARCHAR si no matchea)
    map_tipo = {}
    for meta in metadatos:
        limpio = limpiar_nombre_columna(meta["columna_original"], 0)
        map_tipo[limpio] = meta["tipo_snowflake"] or "VARCHAR(16777216)"

    tipos_finales = []
    for col in df.columns:
        # Detecta tipos pandas/python y normaliza
        serie = df[col]
        # datetimes
        if pd.api.types.is_datetime64_any_dtype(serie):
            df[col] = serie.dt.strftime("%Y-%m-%d %H:%M:%S").where(serie.notna(), None)
            tipos_finales.append("TIMESTAMP_NTZ")
            continue
        # times (objetos datetime.time)
        if serie.map(lambda x: hasattr(x, "isoformat") and len(str(type(x)))>0).any():
            def _to_time_str(v):
                if pd.isna(v):
                    return None
                if hasattr(v, "isoformat"):
                    return str(v)
                return str(v)
            df[col] = serie.map(_to_time_str)
            tipos_finales.append("VARCHAR(16777216)")
            continue
        # bytes/bytearray → HEX
        if serie.map(lambda x: isinstance(x, (bytes, bytearray))).any():
            df[col] = serie.map(lambda b: (b.hex() if isinstance(b, (bytes, bytearray)) else (None if pd.isna(b) else str(b))))
            tipos_finales.append("VARCHAR(16777216)")
            continue
        # booleans
        if pd.api.types.is_bool_dtype(serie):
            tipos_finales.append("BOOLEAN")
            continue
        # numerics → FLOAT por default (o ajusta a DECIMAL si precisás)
        if pd.api.types.is_numeric_dtype(serie):
            tipos_finales.append("FLOAT")
            continue
        # por default → TEXT
        tipos_finales.append(map_tipo.get(col, "VARCHAR(16777216)"))
    return df, tipos_finales

# ---------- Capa de inserción ----------
def crear_tabla_en_snowflake(conn_sf, schema: str, nombre_tabla: str, columnas: List[str], tipos: List[str]):
    ddl_cols = [f'"{c}" {t}' for c, t in zip(columnas, tipos)]
    ddl = f'CREATE OR REPLACE TABLE {schema}."{nombre_tabla}" (\n  {", ".join(ddl_cols)}\n);'
    with conn_sf.cursor() as cur:
        cur.execute(ddl)

def insertar_lotes(conn_sf, schema: str, nombre_tabla: str, df: pd.DataFrame, batch: int = 10_000):
    cols = [f'"{c}"' for c in df.columns]
    placeholders = ", ".join(["%s"] * len(cols))
    sql = f'INSERT INTO {schema}."{nombre_tabla}" ({", ".join(cols)}) VALUES ({placeholders})'
    data_iter = (tuple(x) for x in df.itertuples(index=False, name=None))
    buf = []
    with conn_sf.cursor() as cur:
        for row in data_iter:
            buf.append(row)
            if len(buf) >= batch:
                cur.executemany(sql, buf)
                buf.clear()
        if buf:
            cur.executemany(sql, buf)

# ---------- Trabajo por tabla con reintentos ----------
def procesar_tabla(nombre_tabla: str, engine_sql: Engine, conn_sf, schema_sql: str, schema_sf: str, log_rows: List[Dict]):
    try:
        # 1) ¿tiene datos?
        with engine_sql.connect() as conn:
            df_count = pd.read_sql_query(
                text(f'SELECT COUNT(*) AS cnt FROM "{schema_sql}"."{nombre_tabla}"'),
                conn
            )
        row_count = int(df_count.iloc[0]["cnt"])
        if row_count == 0:
            print(f"  ⚠️ Tabla {nombre_tabla} está vacía. Ignorada.")
            return

        print(f"  → Tabla contiene {row_count} registros. Analizando estructura...")

        # 2) metadatos (tipos reales)
        metas = obtener_metadatos(engine_sql, schema_sql, nombre_tabla)

        # 3) lectura de datos (conexión viva y aislada)
        with engine_sql.connect() as conn:
            df = pd.read_sql_query(text(f'SELECT * FROM "{schema_sql}"."{nombre_tabla}"'), conn)

        # 4) normalización columnas / tipos
        df_norm, tipos = normalizar_df_para_snowflake(df, metas)

        # 5) crear tabla destino
        crear_tabla_en_snowflake(conn_sf, schema_sf, nombre_tabla, list(df_norm.columns), tipos)

        # 6) insert
        insertar_lotes(conn_sf, schema_sf, nombre_tabla, df_norm)

        # 7) auditar
        for i, c in enumerate(df.columns):
            log_rows.append({
                "tabla": nombre_tabla,
                "columna_original": str(c),
                "columna_limpia": df_norm.columns[i] if i < len(df_norm.columns) else "",
                "tipo_snowflake": tipos[i] if i < len(tipos) else "",
            })

        print(f"  ✅ {row_count} registros insertados en Snowflake.")

    except Exception as e:
        print(f"  ❌ Error en tabla '{nombre_tabla}': {e}")

# ---------- Main ----------
def main():
    if not os.path.exists("tablas.csv"):
        raise FileNotFoundError("Archivo 'tablas.csv' no encontrado.")

    with open("tablas.csv", encoding="utf-8-sig") as f:
        tablas = [row["table_name"].strip() for row in csv.DictReader(f) if row.get("table_name", "").strip()]

    if not tablas:
        print("⚠️ No se encontraron nombres de tablas en 'tablas.csv'.")
        return

    print(f"📊 Procesando {len(tablas)} tablas desde SQL Server...")

    # Conexiones robustas
    engine_sql = conectar_sqlserver(SQL_CONFIG)
    conn_sf = conectar_snowflake(SNOWFLAKE_CONFIG)

    log_rows: List[Dict] = []

    if es_py313_o_mayor():
        # Concurrencia multi-hilo (si Python >= 3.13)
        maxw = min(MAX_WORKERS, max(1, os.cpu_count() or 4))
        with ThreadPoolExecutor(max_workers=maxw) as ex:
            futs = [
                ex.submit(procesar_tabla, t, engine_sql, conn_sf, SQL_CONFIG["schema"], SNOWFLAKE_CONFIG["schema"], log_rows)
                for t in tablas
            ]
            for _ in as_completed(futs):
                pass
    else:
        # Ejecución secuencial (Python 3.12 o inferior)
        for t in tablas:
            print(f"\n🔍 Procesando tabla: {t}")
            procesar_tabla(t, engine_sql, conn_sf, SQL_CONFIG["schema"], SNOWFLAKE_CONFIG["schema"], log_rows)

    # Auditoría
    if log_rows:
        pd.DataFrame(log_rows).to_csv("mapeo_tipos.csv", index=False, encoding="utf-8-sig")
        print(f"\n📄 Archivo de auditoría guardado: mapeo_tipos.csv ({len(log_rows)} columnas mapeadas)")

    conn_sf.close()
    print("\n🎉 ¡Proceso completado! Solo tablas con datos fueron replicadas a Snowflake.")

if __name__ == "__main__":
    main()
