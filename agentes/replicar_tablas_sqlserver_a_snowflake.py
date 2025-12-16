#!/usr/bin/env python3
# Nombre:        replicar_tablas_sqlserver_a_snowflake.py
# Fecha:         04/11/2025
# Autor:         OAF
# Utilidad:      Lee tablas desde SQL Server (usando tablas.csv) y las crea/replica en Snowflake.
#                Convierte tipos de datos y maneja contraseñas con '@' de forma segura.

import os
import sys
import csv
import re
from urllib.parse import quote_plus
import pandas as pd
from snowflake.connector import connect
from sqlalchemy import create_engine, text
import pyodbc  # Implícito vía SQLAlchemy + pyodbc

# === CONFIGURACIÓN DE CONEXIONES ===

# SQL Server (origen)
SQL_CONFIG = {
    "username": "rdgp",
    "password": "P3muGP@386x",          # ¡sin codificar previamente!
    "server": r"IBMSQLN1\DynamicsChile",
    "database": "GPCPR",
    "schema": "dbo",
    "driver": "ODBC Driver 17 for SQL Server"
}

# Snowflake (destino)
SNOWFLAKE_CONFIG = {
    "account": os.getenv("SNOWFLAKE_ACCOUNT", "QOB68501-GENOMMALAB"),
    "user": os.getenv("SNOWFLAKE_USER", "OAFONTANA"),
    "password": os.getenv("SNOWFLAKE_PASSWORD", "Familiafontana2025##"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "GENOMMA"),
    "database": "DEV_CNS_CHI",
    "schema": "FACTURACION",
    "role": os.getenv("SNOWFLAKE_ROLE", "OAFONTANA_ROLE")
}


# === FUNCIONES ===

def conectar_sqlserver(config):
    encoded_pwd = quote_plus(config["password"])
    driver_enc = config["driver"].replace(" ", "+")
    conn_str = (
        f"mssql+pyodbc://{config['username']}:{encoded_pwd}@{config['server']}/{config['database']}"
        f"?driver={driver_enc}&TrustServerCertificate=yes"
    )
    engine = create_engine(conn_str, echo=False)
    engine.connect().close()
    return engine


def mapear_tipo_snowflake(tipo_sql):
    """Convierte tipos de SQL Server a Snowflake."""
    tipo = str(tipo_sql).upper()
    if "INT" in tipo or "BIGINT" in tipo:
        return "INTEGER"
    elif "DECIMAL" in tipo or "NUMERIC" in tipo or "MONEY" in tipo:
        return "FLOAT"  # o DECIMAL si necesitas precisión exacta
    elif "DATETIME" in tipo or "DATE" in tipo or "TIME" in tipo:
        return "TIMESTAMP_NTZ"
    elif "BIT" in tipo:
        return "BOOLEAN"
    else:
        return "VARCHAR(16777216)"  # STRING en Snowflake


def crear_tabla_en_snowflake(conn, nombre_tabla, df):
    cursor = conn.cursor()
    schema = SNOWFLAKE_CONFIG["schema"]
    
    # Construir DDL
    columnas_ddl = []
    for col in df.columns:
        tipo_sf = mapear_tipo_snowflake(df[col].dtype)
        columnas_ddl.append(f'"{col}" {tipo_sf}')
    
    ddl = f"""
    CREATE OR REPLACE TABLE {schema}."{nombre_tabla}" (
        {", ".join(columnas_ddl)}
    );
    """
    cursor.execute(ddl)
    cursor.close()
    print(f"✅ Tabla {schema}.{nombre_tabla} creada en Snowflake.")


def limpiar_nombre_columna(nombre):
    """Limpia nombres de columna para Snowflake (evita caracteres problemáticos)."""
    return re.sub(r'[^a-zA-Z0-9_]', '_', str(nombre))


# === EJECUCIÓN PRINCIPAL ===

if __name__ == "__main__":
    if not os.path.exists("tablas.csv"):
        raise FileNotFoundError("Archivo 'tablas.csv' no encontrado.")

    # Leer lista de tablas
    with open("tablas.csv", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        tablas = [
            row["table_name"].strip()
            for row in reader
            if row.get("table_name", "").strip()
        ]

    if not tablas:
        print("⚠️ No se encontraron nombres de tablas en 'tablas.csv'.")
        sys.exit(0)

    print(f"📊 Procesando {len(tablas)} tablas desde SQL Server...")

    # Conexiones
    engine_sql = conectar_sqlserver(SQL_CONFIG)
    conn_sf = connect(**SNOWFLAKE_CONFIG)

    for nombre_tabla in tablas:
        try:
            print(f"\n🔍 Procesando tabla: {nombre_tabla}")
            # Leer datos desde SQL Server
            query = f'SELECT * FROM "{SQL_CONFIG["schema"]}"."{nombre_tabla}"'
            df = pd.read_sql_query(query, engine_sql)
            print(f"  → Leídos {len(df)} registros.")

            if df.empty:
                print(f"  ⚠️ La tabla {nombre_tabla} está vacía. Se creará estructura vacía.")
                # Crear DF vacío con tipos inferidos de INFORMATION_SCHEMA
                # (opcional: mejorar si necesitas estructura sin datos)

            # Limpiar nombres de columnas
            df.columns = [limpiar_nombre_columna(c) for c in df.columns]

            # Crear tabla en Snowflake
            crear_tabla_en_snowflake(conn_sf, nombre_tabla, df)

            # Insertar datos
            if not df.empty:
                cursor = conn_sf.cursor()
                # Convertir fechas a string
                for col in df.select_dtypes(include=['datetime', 'datetimetz']).columns:
                    df[col] = df[col].dt.strftime('%Y-%m-%d %H:%M:%S').where(pd.notnull(df[col]), None)

                data_tuples = [tuple(row) for row in df.itertuples(index=False, name=None)]
                placeholders = ", ".join(["%s"] * len(df.columns))
                insert_sql = f'INSERT INTO "{SNOWFLAKE_CONFIG["schema"]}"."{nombre_tabla}" VALUES ({placeholders})'
                cursor.executemany(insert_sql, data_tuples)
                cursor.close()
                print(f"  ✅ {len(df)} registros insertados en Snowflake.")

        except Exception as e:
            print(f"  ❌ Error en tabla '{nombre_tabla}': {e}")
            continue

    conn_sf.close()
    print("\n🎉 ¡Proceso completado! Todas las tablas han sido replicadas a Snowflake.")