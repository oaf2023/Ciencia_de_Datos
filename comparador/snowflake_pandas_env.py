# nombre: snowflake_pandas_env.py
# fecha: 2025-11-12
# utilidad: leer tablas de Snowflake usando Pandas y variables de entorno
# función/API: usa Snowflake Connector y python-dotenv
# descripción: lectura segura de una tabla en DataFrame Pandas
# ejemplo: lee 100 filas de una tabla del esquema FACTURACION y muestra las columnas

import os
import pandas as pd
from dotenv import load_dotenv
import snowflake.connector
import sys
import warnings
warnings.filterwarnings("ignore", message=".*SQLAlchemy connectable.*")

# --- Cargar variables de entorno ---
load_dotenv()

user=os.getenv("SNOWFLAKE_USER")
password=os.getenv("SNOWFLAKE_PASSWORD")
account=os.getenv("SNOWFLAKE_ACCOUNT")
warehouse=os.getenv("SNOWFLAKE_WAREHOUSE")
databasechi=os.getenv("SNOWFLAKE_DATABASE_CHI")
schemachi=os.getenv("SNOWFLAKE_SCHEMA_CHI")
role=os.getenv("SNOWFLAKE_ROLE")
# --- Detectar versión de Python ---
version = sys.version_info
modo_concurrente = version >= (3, 13)

# --- Configuración de conexión ---
conn = snowflake.connector.connect(
    user=user,
    password=password,
    account=account,
    warehouse=warehouse,
    database=databasechi,
    schema=schemachi,
    role=role
)
archivo='"facturacion_chile"'
# --- Consulta ---
query = f"SELECT * FROM {databasechi}.{schemachi}.{archivo} LIMIT 100;"

# --- Lectura con Pandas ---
df = pd.read_sql(query, conn)
print("✅ Tabla cargada con Pandas:")
print(df.head())

conn.close()
