#!/usr/bin/env python3
# Nombre:        cargar_campos_chile_a_snowflake_corregido.py
# Fecha:         04/11/2025
# Autor:         OAF
# Utilidad:      Carga 'campos_chile' desde SQLite a Snowflake en DEV_CNS_CHI.FACTURACION
#                Corregido para evitar error de timestamp.

import sqlite3
import pandas as pd
from snowflake.connector import connect
import os

# === CONFIGURACIÓN DE SNOWFLAKE ===
SNOWFLAKE_CONFIG = {
    "account": os.getenv("SNOWFLAKE_ACCOUNT", "QOB68501-GENOMMALAB"),
    "user": os.getenv("SNOWFLAKE_USER", "OAFONTANA"),
    "password": os.getenv("SNOWFLAKE_PASSWORD", "Familiafontana2025##"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "GENOMMA"),
    "database": "DEV_LND",
    "schema": "_SQL_CHI",
    "role": os.getenv("SNOWFLAKE_ROLE", "OAFONTANA_ROLE")
}

DB_SQLITE_PATH = "campos.db"

# Verificar existencia del archivo SQLite
if not os.path.exists(DB_SQLITE_PATH):
    raise FileNotFoundError(f"Base de datos SQLite '{DB_SQLITE_PATH}' no encontrada.")

# === 1. Leer desde SQLite ===
print("🔍 Leyendo desde SQLite...")
conn_sqlite = sqlite3.connect(DB_SQLITE_PATH)
df = pd.read_sql_query("SELECT * FROM campos_chile ORDER BY secuencia_global", conn_sqlite)
conn_sqlite.close()
print(f"✅ Leídos {len(df)} registros.")

# === 2. Convertir fechas a STRING en formato ISO (¡ES CLAVE!) ===
for col in ["fecha_creacion", "fecha_actualizacion", "fecha_carga"]:
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors='coerce')
        df[col] = df[col].dt.strftime('%Y-%m-%d %H:%M:%S').where(pd.notnull(df[col]), None)

# === 3. Conectar a Snowflake ===
print("☁️ Conectando a Snowflake...")
conn_sf = connect(**SNOWFLAKE_CONFIG)
cursor = conn_sf.cursor()

# === 4. Crear tabla en Snowflake ===
create_table_sql = """
CREATE OR REPLACE TABLE _SQL_CHI.campos_chile (
    id INTEGER,
    nombre_tecnico VARCHAR,
    nombre_funcional VARCHAR,
    definicion VARCHAR,
    tipo_dato VARCHAR,
    dominio_valores VARCHAR,
    origen VARCHAR,
    transformacion VARCHAR,
    destino VARCHAR,
    dueno VARCHAR,
    data_steward VARCHAR,
    usuarios_autorizados VARCHAR,
    sensibilidad VARCHAR,
    reglas_negocio_asociadas VARCHAR,
    calidad_del_campo VARCHAR,
    lineage VARCHAR,
    historial_de_cambios VARCHAR,
    numero_del_campo VARCHAR,
    nombre_de_la_tabla_o_base_de_datos VARCHAR,
    criticidad VARCHAR,
    replicas_del_campo_en_otros_sistemas VARCHAR,
    formacion_de_otros_campos VARCHAR,
    formato_de_salida_en_informes_y_visualizaciones VARCHAR,
    tabla_fuente VARCHAR,
    secuencia_global INTEGER,
    lo_consume VARCHAR,
    actua_en_api VARCHAR,
    pais VARCHAR,
    titulo_documento VARCHAR,
    fecha_creacion TIMESTAMP_NTZ,
    fecha_actualizacion TIMESTAMP_NTZ,
    fecha_carga TIMESTAMP_NTZ
);
"""
cursor.execute(create_table_sql)
print("✅ Tabla 'campos_chile' creada en Snowflake.")

# === 5. Insertar datos ===
print("📤 Insertando registros...")
data_tuples = [tuple(row) for row in df.itertuples(index=False, name=None)]

placeholders = ", ".join(["%s"] * len(df.columns))
insert_sql = f"""
INSERT INTO _SQL_CHI.campos_chile VALUES ({placeholders})
"""

try:
    cursor.executemany(insert_sql, data_tuples)
    conn_sf.commit()
    print(f"✅ {len(data_tuples)} registros cargados exitosamente en Snowflake.")
except Exception as e:
    print(f"❌ Error al insertar: {e}")
    conn_sf.rollback()
finally:
    cursor.close()
    conn_sf.close()

print("🎉 ¡Proceso completado!")