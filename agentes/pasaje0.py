#!/usr/bin/env python3
# Nombre: migrar_sqlserver_snowflake.py
# Fecha: 05/11/2025
# Utilidad: Migrar todas las tablas desde SQL Server (usando SQLAlchemy + pyodbc)
#           a Snowflake, evitando duplicados mediante MERGE (upsert por PRIMARY KEY).
#           Genera CSV de tablas vacías y errores detallados.
# Conexión: 
#   - SQL Server: mediante cadena mssql+pyodbc con ODBC Driver 11
#   - Snowflake: mediante snowflake-connector-python
# Requiere: pyodbc, sqlalchemy, snowflake-connector-python, pandas
# Nota: Usa variables de entorno para credenciales de Snowflake o valores por defecto.

import os
import sys
import csv
import re
import locale
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
import urllib.parse
from urllib.parse import quote_plus

import pandas as pd
from sqlalchemy import create_engine, text
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
import concurrent.futures
import threading

# Configurar locale en español (como en tu entorno)
try:
    locale.setlocale(locale.LC_ALL, 'es_ES.UTF-8')
except locale.Error:
    # Fallback si no está disponible en el sistema
    locale.setlocale(locale.LC_ALL, 'es_ES')

# === CONFIGURACIÓN DE CONEXIONES ===
SQL_CONFIG = {
    "username": "rdgp",
    "password": "P3muGP@386x",  # ¡sin codificar en el diccionario!
    "server": r"IBMSQLN1\DynamicsChile",
    "database": "GPCPR",
    "driver": "ODBC Driver 11 for SQL Server"
}

SNOWFLAKE_CONFIG = {
    "account": os.getenv("SNOWFLAKE_ACCOUNT", "QOB68501-GENOMMALAB"),
    "user": os.getenv("SNOWFLAKE_USER", "OAFONTANA"),
    "password": os.getenv("SNOWFLAKE_PASSWORD", "Familiafontana2025##"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "GENOMMA"),
    "database": "DEV_CNS_CHI",
    "schema": "FACTURACION",
    "role": os.getenv("SNOWFLAKE_ROLE", "OAFONTANA_ROLE")
}

# Directorio y archivos de salida
OUTPUT_DIR = "migracion_output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

VACIAS_FILE = os.path.join(OUTPUT_DIR, "tablas_vacias.csv")
ERRORES_FILE = os.path.join(OUTPUT_DIR, "errores_migracion.csv")

csv_lock = threading.Lock()

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(OUTPUT_DIR, "migracion.log")),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def get_sqlalchemy_engine():
    """Crea un motor SQLAlchemy usando tu cadena de conexión exacta."""
    pwd = quote_plus(SQL_CONFIG["password"])
    server = SQL_CONFIG["server"].replace("\\", "\\\\")  # Escapar backslash para URI
    conn_str = (
        f"mssql+pyodbc://{SQL_CONFIG['username']}:{pwd}@{server}/{SQL_CONFIG['database']}"
        f"?driver={SQL_CONFIG['driver'].replace(' ', '+')}"
    )
    return create_engine(conn_str, fast_executemany=True)


def get_snowflake_connection():
    return snowflake.connector.connect(
        account=SNOWFLAKE_CONFIG["account"],
        user=SNOWFLAKE_CONFIG["user"],
        password=SNOWFLAKE_CONFIG["password"],
        warehouse=SNOWFLAKE_CONFIG["warehouse"],
        database=SNOWFLAKE_CONFIG["database"],
        schema=SNOWFLAKE_CONFIG["schema"],
        role=SNOWFLAKE_CONFIG["role"]
    )


def get_all_tables_sqlserver(engine) -> List[str]:
    """Obtiene todas las tablas del esquema 'dbo'."""
    query = """
        SELECT TABLE_NAME
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_TYPE = 'BASE TABLE' AND TABLE_SCHEMA = 'dbo'
        ORDER BY TABLE_NAME
    """
    with engine.connect() as conn:
        result = conn.execute(text(query))
        return [row[0] for row in result.fetchall()]


def sanitize_identifier(name: str) -> str:
    """Convierte nombre a identificador válido en Snowflake (solo letras, números, guión bajo)."""
    name = re.sub(r"[^a-zA-Z0-9_]", "_", str(name))
    if name[0].isdigit():
        name = f"COL_{name}"
    return name.upper()


def detect_primary_keys_sqlserver(engine, table_name: str) -> List[str]:
    """Detecta claves primarias en SQL Server (para hacer upsert en Snowflake)."""
    query = """
        SELECT 
            COLUMN_NAME
        FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE k
        INNER JOIN INFORMATION_SCHEMA.TABLE_CONSTRAINTS t
            ON k.CONSTRAINT_NAME = t.CONSTRAINT_NAME
        WHERE 
            k.TABLE_NAME = ? 
            AND t.CONSTRAINT_TYPE = 'PRIMARY KEY'
            AND k.TABLE_SCHEMA = 'dbo'
        ORDER BY ORDINAL_POSITION
    """
    try:
        with engine.connect() as conn:
            result = conn.execute(text(query), (table_name,))
            return [row[0] for row in result.fetchall()]
    except Exception as e:
        logger.warning(f"No se pudieron obtener PKs de {table_name}: {e}")
        return []


def migrate_table(table_name: str) -> Dict[str, Any]:
    result = {
        "tabla": table_name,
        "filas_origen": 0,
        "filas_migradas": 0,
        "vacia": False,
        "error": None,
        "primary_keys": []
    }

    engine = None
    sf_conn = None
    try:
        engine = get_sqlalchemy_engine()
        df = pd.read_sql_table(table_name, engine, schema="dbo")
        result["filas_origen"] = len(df)
        result["vacia"] = (len(df) == 0)

        if len(df) == 0:
            logger.info(f"Tabla {table_name} está vacía.")
            return result

        # Sanitizar nombres de columnas
        original_cols = df.columns.tolist()
        df.columns = [sanitize_identifier(col) for col in df.columns]
        col_map = dict(zip(original_cols, df.columns))

        # Detectar PKs y mapear a nombres sanitizados
        pk_original = detect_primary_keys_sqlserver(engine, table_name)
        pk_sanitized = [col_map.get(pk, sanitize_identifier(pk)) for pk in pk_original]
        result["primary_keys"] = pk_sanitized

        # Conectar a Snowflake
        sf_conn = get_snowflake_connection()

        # Crear tabla temporal para carga
        temp_table = f"{table_name}_TEMP_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
        success, nchunks, nrows, _ = write_pandas(
            conn=sf_conn,
            df=df,
            table_name=temp_table,
            database=SNOWFLAKE_CONFIG["database"],
            schema=SNOWFLAKE_CONFIG["schema"],
            auto_create_table=True,
            quote_identifiers=False
        )

        # Si hay PKs, hacemos MERGE (upsert)
        final_table = table_name.upper()
        if pk_sanitized:
            # Asegurar que la tabla destino exista
            write_pandas(
                conn=sf_conn,
                df=df.head(0),  # solo estructura
                table_name=final_table,
                database=SNOWFLAKE_CONFIG["database"],
                schema=SNOWFLAKE_CONFIG["schema"],
                auto_create_table=True,
                quote_identifiers=False
            )

            join_clause = " AND ".join([f't.{pk} = s.{pk}' for pk in pk_sanitized])
            update_set = ", ".join([f't.{col} = s.{col}' for col in df.columns if col not in pk_sanitized])
            insert_cols = ", ".join(df.columns)
            insert_vals = ", ".join([f's.{col}' for col in df.columns])

            merge_sql = f"""
                MERGE INTO {SNOWFLAKE_CONFIG["database"]}.{SNOWFLAKE_CONFIG["schema"]}.{final_table} t
                USING {SNOWFLAKE_CONFIG["database"]}.{SNOWFLAKE_CONFIG["schema"]}.{temp_table} s
                ON {join_clause}
                WHEN MATCHED THEN
                    UPDATE SET {update_set}
                WHEN NOT MATCHED THEN
                    INSERT ({insert_cols}) VALUES ({insert_vals})
            """
            sf_conn.cursor().execute(merge_sql)
            result["filas_migradas"] = nrows
        else:
            # Sin PK: insertar todo (sin deduplicación)
            write_pandas(
                conn=sf_conn,
                df=df,
                table_name=final_table,
                database=SNOWFLAKE_CONFIG["database"],
                schema=SNOWFLAKE_CONFIG["schema"],
                auto_create_table=True,
                overwrite=False,
                quote_identifiers=False
            )
            result["filas_migradas"] = nrows

        # Limpiar tabla temporal
        sf_conn.cursor().execute(f"DROP TABLE IF EXISTS {temp_table}")

        logger.info(f"✅ Tabla {table_name} procesada: {result['filas_origen']} filas, PKs: {pk_sanitized}")

    except Exception as e:
        error_msg = f"{type(e).__name__}: {str(e)}"
        logger.error(f"❌ Error en tabla {table_name}: {error_msg}")
        result["error"] = error_msg

    finally:
        if sf_conn:
            sf_conn.close()

    return result


def write_to_csv_safe(filename: str, headers: List[str], rows: List[Dict]):
    with csv_lock:
        file_exists = os.path.isfile(filename)
        with open(filename, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            if not file_exists:
                writer.writeheader()
            writer.writerows(rows)


def main():
    logger.info("Iniciando migración SQL Server -> Snowflake")
    
    try:
        engine = get_sqlalchemy_engine()
        tables = get_all_tables_sqlserver(engine)
        logger.info(f"📊 Encontradas {len(tables)} tablas en dbo.")

        if not tables:
            logger.warning("⚠️ No hay tablas para migrar.")
            return

        # Inicializar CSVs
        open(VACIAS_FILE, 'w').close()
        open(ERRORES_FILE, 'w').close()

        # Detectar versión de Python para concurrencia
        PY_VER = sys.version_info
        USE_CONCURRENT = (PY_VER.major == 3 and PY_VER.minor > 13)

        if USE_CONCURRENT:
            logger.info("🧵 Usando modo concurrente (Python >= 3.14)")
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
                futures = [executor.submit(migrate_table, t) for t in tables]
                for future in concurrent.futures.as_completed(futures):
                    res = future.result()
                    if res["vacia"]:
                        write_to_csv_safe(VACIAS_FILE, ["tabla", "filas_origen"], [res])
                    if res["error"]:
                        write_to_csv_safe(ERRORES_FILE, ["tabla", "error"], [res])
        else:
            logger.info("🔁 Usando modo secuencial (Python <= 3.13)")
            for t in tables:
                res = migrate_table(t)
                if res["vacia"]:
                    write_to_csv_safe(VACIAS_FILE, ["tabla", "filas_origen"], [res])
                if res["error"]:
                    write_to_csv_safe(ERRORES_FILE, ["tabla", "error"], [res])

        logger.info("🏁 Migración completada.")

    except Exception as e:
        logger.exception("💥 Error crítico en el proceso principal")
        with open(ERRORES_FILE, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if f.tell() == 0:
                writer.writerow(["tabla", "error"])
            writer.writerow(["PROCESO_PRINCIPAL", f"{type(e).__name__}: {str(e)}"])


if __name__ == "__main__":
    main()