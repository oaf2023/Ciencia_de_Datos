# Nombre: comparar_catalogos_productos.py
# Fecha: 06/11/2025
# Utilidad: Comparar tablas de productos entre Chile y una tabla central, detectar faltantes y discrepancias en 'Cod. Atlas'.
# Conexión a API: Sí, se conecta a Snowflake usando credenciales definidas en SNOWFLAKE_CONFIG
# Descripción: Este script lee dos tablas de productos (Chile y central), compara por EAN y Cod. Atlas,
#              y genera dos archivos CSV: uno con EANs faltantes y otro con discrepancias en Cod. Atlas.
# Ejemplo de uso: El script detecta si un EAN de Chile no existe en la tabla central (falta),
#                 o si existe pero el 'Cod. Atlas' no coincide (discrepancia).
# Nota: Requiere instalar `snowflake-connector-python` y `pandas`.

import os
import sys
import pandas as pd
from datetime import datetime
from snowflake.snowpark import Session
import snowflake.snowpark.functions as F
from snowflake.snowpark.types import StringType, IntegerType
from dotenv import load_dotenv

load_dotenv()

user=os.getenv("SNOWFLAKE_USER")
password=os.getenv("SNOWFLAKE_PASSWORD")
account=os.getenv("SNOWFLAKE_ACCOUNT")
warehouse=os.getenv("SNOWFLAKE_WAREHOUSE")

role=os.getenv("SNOWFLAKE_ROLE")
# Verificación de versión para futuro soporte concurrente
PYTHON_SUPPORTS_ASYNC_THREADS = sys.version_info >= (3, 13)

# Configuración de conexión a Snowflake
SNOWFLAKE_CONFIG = {
    "account":account,
    "user": user,
    "password": password,
    "warehouse": warehouse,
    "role": role,
}

def get_session():
    """Obtiene una sesión activa de Snowflake."""
    session = Session.builder.configs(SNOWFLAKE_CONFIG).create()
    return session

def comparar_catalogos():
    """
    Compara el catálogo de productos con el catálogo central.
    Genera dos archivos CSV:
    - faltantes.csv: EANs de los demas Paises que no existen en la tabla central.
    - discrepancias.csv: EANs que existen pero con Cod. Atlas distinto.
    """
    session = get_session()

    # Leer tabla de Chile
    df_chile = session.table('DEV_LND._SQL_CHI."catalogo_producto_ecuador"')
    df_chile = df_chile.select(
            F.col("EAN").cast("string").alias("EAN_CHILE"),
            F.col('"Cod. Atlas"').cast("string").alias("COD_ATLAS_CHILE"),
            # Agregar otras columnas si es necesario
            *[F.col(f'{col}').cast("string").alias(f"'{col}'_CHILE") for col in df_chile.columns if col not in ["EAN", '"Cod. Atlas"']]
        )
    
    # Leer tabla central (aquí sí hay que usar comillas)
    df_central = session.table("PRD_CNS_MX.CATALOGOS.VW_ESTRUCTURAPRODUCTOSTOTALPAISES")
    df_central = df_central.select(
            F.col("PROPSTCODBARRAS").cast("string").alias("EAN_CENTRAL"),  # ❗ Con comillas
            F.col("PROPSTCODIGOATLAS").cast("string").alias("COD_ATLAS_CENTRAL") # ❗ Con comillas
        )
    
    # 1. Detectar EANs que están en Chile pero no en la tabla central (faltantes)
    faltantes = df_chile.join(
            df_central, F.col("EAN_CHILE") == F.col("EAN_CENTRAL"), "left"  # ✅ Usar F.col()
        ).filter(
            F.col("EAN_CENTRAL").is_null()  # ✅ Usar F.col() también aquí
        ).select(
            df_chile["EAN_CHILE"],
            df_chile["COD_ATLAS_CHILE"],
            # Incluir todas las columnas de Chile
            *[col for col in df_chile.columns if col not in ["EAN_CHILE", "COD_ATLAS_CHILE"]]
        )

    # 2. Detectar EANs que existen en ambas tablas pero con Cod. Atlas diferente
    discrepancias = df_chile.join(
            df_central, F.col("EAN_CHILE") == F.col("EAN_CENTRAL"), "inner"  # ✅ Usar F.col()
        ).filter(
            F.col("COD_ATLAS_CHILE") != F.col("COD_ATLAS_CENTRAL")  # ✅ Usar F.col()
        ).select(
            F.col("EAN_CHILE"),
            F.col("COD_ATLAS_CHILE"),
            F.col("COD_ATLAS_CENTRAL")
        )

    # Convertir a pandas para exportar a CSV
    df_faltantes = faltantes.to_pandas()
    df_discrepancias = discrepancias.to_pandas()

    # Exportar a CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if not df_faltantes.empty:
        df_faltantes.to_csv(f"faltantes_{timestamp}.csv", index=False, encoding="utf-8-sig")
        print(f"✅ Archivo 'faltantes_{timestamp}.csv' generado con {len(df_faltantes)} registros.")
    else:
        print("ℹ️ No se encontraron EANs faltantes.")

    if not df_discrepancias.empty:
        df_discrepancias.to_csv(f"discrepancias_{timestamp}.csv", index=False, encoding="utf-8-sig")
        print(f"✅ Archivo 'discrepancias_{timestamp}.csv' generado con {len(df_discrepancias)} registros.")
    else:
        print("ℹ️ No se encontraron discrepancias en Cod. Atlas.")

    session.close()

if __name__ == "__main__":
    comparar_catalogos()