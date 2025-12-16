# Nombre: comparador_productos_snowflake.py
# Fecha: 2025-11-11
# Utilidad: Comparar catálogos de productos de países (en Snowflake) contra el catálogo central de México,
#           identificando EAN que NO existen en México y validando la coherencia de códigos Atlas.
# Conexión/API: Se conecta únicamente a Snowflake usando snowflake-connector-python. No usa otras APIs externas.
# Ejemplo de uso:
#   python comparador_productos_snowflake.py ^
#       --salida_no_en_mexico "out/no_en_mexico.csv" ^
#       --salida_atlas_mismatch "out/atlas_inconsistencias.csv"
#
# Ejemplo de registro en 'no_en_mexico':
#   Servidor=CHILE, Codigo_EAN=7801234567890, Descripcion="SHAMPOO 2 EN 1 200ML"
#
# Requisitos:
#   pip install snowflake-connector-python pandas
#   Ajustar el diccionario SNOWFLAKE_CONFIG con las credenciales / warehouse / role.

import argparse
import concurrent.futures
import logging
import os
from dotenv import load_dotenv
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import snowflake.connector


# ======================================
# CONFIGURACIÓN SNOWFLAKE
# ======================================
# --- Cargar archivo .env ---
load_dotenv()
# Ajustá estos valores a tu tenant / usuario.
# Podés dejarlos parametrizados con variables de entorno si preferís.
SNOWFLAKE_CONFIG: Dict[str, str] = {
    "account": os.getenv("SNOWFLAKE_ACCOUNT"),           
    "user": os.getenv("SNOWFLAKE_USER"),
    "password": os.getenv("SNOWFLAKE_PASSWORD"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE"),
    "role": os.getenv("SNOWFLAKE_ROLE"),
    # database y schema se setean explícitamente por comando USE en cada consulta
}

# Definición de tablas de países: (Etiqueta Servidor, DB, Schema, Table)
PAISES_TABLAS: List[Tuple[str, str, str, str]] = [
    ("CHILE",    "DEV_LND", "_SQL_CHI", "catalogo_producto_chile"),
    ("COLOMBIA", "DEV_LND", "_SQL_CHI", "catalogo_producto_colombia"),
    ("ECUADOR",  "DEV_LND", "_SQL_CHI", "catalogo_producto_ecuador"),
]

# Vista catálogo central de México
MX_DB = "PRD_CNS_MX"
MX_SCHEMA = "CATALOGOS"
MX_VISTA = "VW_ESTRUCTURAPRODUCTOSTOTALPAISES"

# Columnas catálogo México
MX_COL_COD_BARRAS = "PROPSTCODBARRAS"
MX_COL_COD_ATLAS = "PROPSTCODIGOATLAS"
MX_COL_NOMBRE = "PROPSTNOMBRE"

# Alias normalizados que vamos a usar en los DataFrame
MX_ALIAS_COD_BARRAS = "COD_BARRAS"
MX_ALIAS_COD_ATLAS = "COD_ATLAS"
MX_ALIAS_DESCRIPCION = "DESCRIPCION"

# Alias normalizados columnas país
PAIS_ALIAS_COD_ATLAS = "COD_ATLAS_P"
PAIS_ALIAS_EAN = "EAN"
PAIS_ALIAS_DESCRIPCION = "DESCRIPCION"

# Bandera de ejecución concurrente en función de la versión de Python
IS_CONCURRENT = sys.version_info > (3, 13)


# ======================================
# UTILIDADES
# ======================================

def get_snowflake_connection() -> snowflake.connector.SnowflakeConnection:
    """
    Crea una conexión nueva a Snowflake usando la configuración global.
    Cada hilo debe usar su propia conexión.
    """
    conn = snowflake.connector.connect(
        account=SNOWFLAKE_CONFIG["account"],
        user=SNOWFLAKE_CONFIG["user"],
        password=SNOWFLAKE_CONFIG["password"],
        warehouse=SNOWFLAKE_CONFIG["warehouse"],
        role=SNOWFLAKE_CONFIG["role"],
    )
    return conn


def normalizar_codigo(valor) -> str:
    """
    Normaliza códigos (EAN / Atlas) para comparaciones:
    - Convierte a string
    - strip()
    - upper()
    """
    if pd.isna(valor):
        return ""
    return str(valor).strip().upper()


def cargar_catalogo_mexico() -> pd.DataFrame:
    """
    Lee el catálogo central de México desde Snowflake.

    Retorna columnas normalizadas:
      - COD_BARRAS
      - COD_ATLAS
      - DESCRIPCION
    """
    logging.info("Conectando a Snowflake para leer catálogo México...")
    conn = get_snowflake_connection()
    try:
        # Seteamos DB y schema antes de leer
        with conn.cursor() as cur:
            cur.execute(f'USE DATABASE {MX_DB}')
            cur.execute(f'USE SCHEMA {MX_SCHEMA}')

        query = f"""
            SELECT
                {MX_COL_COD_BARRAS}     AS {MX_ALIAS_COD_BARRAS},
                {MX_COL_COD_ATLAS}      AS {MX_ALIAS_COD_ATLAS},
                {MX_COL_NOMBRE}         AS {MX_ALIAS_DESCRIPCION}
            FROM {MX_DB}.{MX_SCHEMA}.{MX_VISTA}
        """
        df_mx = pd.read_sql(query, conn)
        print(df_mx.head())

        # Normalización de códigos
        df_mx["COD_BARRAS_NORM"] = df_mx[MX_ALIAS_COD_BARRAS].apply(normalizar_codigo)
        df_mx["COD_ATLAS_NORM"] = df_mx[MX_ALIAS_COD_ATLAS].apply(normalizar_codigo)

        # Filtramos registros sin código de barras y removemos duplicados
        df_mx = df_mx[df_mx["COD_BARRAS_NORM"] != ""].copy()
        df_mx = df_mx.drop_duplicates(subset=["COD_BARRAS_NORM"])

        logging.info("Catálogo México leído y normalizado. Registros únicos por código de barras: %s", len(df_mx))
        print(df_mx.head())
        return df_mx

    finally:
        conn.close()
        logging.info("Conexión Snowflake (México) cerrada.")




def cargar_catalogo_pais(db: str, schema: str, tabla: str) -> pd.DataFrame:
    """
    Lee el catálogo de un país desde Snowflake.

    Retorna columnas normalizadas:
      - EAN
      - COD_ATLAS_P
      - DESCRIPCION
    """
    logging.info("Conectando a Snowflake para leer país: %s.%s.%s", db, schema, tabla)
    conn = get_snowflake_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"USE DATABASE {db}")
            cur.execute(f"USE SCHEMA {schema}")
            cur.execute("SELECT CURRENT_DATABASE(), CURRENT_SCHEMA()")
            db_actual, schema_actual = cur.fetchone()
            logging.info("Contexto país → database=%s | schema=%s", db_actual, schema_actual)

        query = f"""
            SELECT
                "EAN"                  AS {PAIS_ALIAS_EAN},
                "Cod. Atlas"           AS {PAIS_ALIAS_COD_ATLAS},
                "LATAM - Descripción" AS {PAIS_ALIAS_DESCRIPCION}
            FROM {db}.{schema}."{tabla}"
        """
        df = pd.read_sql(query, conn)

        # Normalizamos
        df["EAN_NORM"] = df[PAIS_ALIAS_EAN].apply(normalizar_codigo)
        df["ATLAS_P_NORM"] = df[PAIS_ALIAS_COD_ATLAS].apply(normalizar_codigo)

        # Filtramos filas sin EAN
        df = df[df["EAN_NORM"] != ""].copy()
        df = df.drop_duplicates(subset=["EAN_NORM"])

        logging.info(
            "Catálogo país leído y normalizado: %s.%s.%s (registros únicos por EAN: %s)",
            db, schema, tabla, len(df)
        )
        return df

    finally:
        conn.close()
        logging.info("Conexión Snowflake (país %s.%s.%s) cerrada.", db, schema, tabla)

# ======================================
# LÓGICA DE NEGOCIO
# ======================================

def procesar_pais(
    etiqueta_servidor: str,
    db: str,
    schema: str,
    tabla: str,
    df_mx: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Procesa un país contra el catálogo de México.

    Retorna:
      - df_no_en_mexico: columnas [Servidor, Codigo_EAN, Descripcion]
      - df_atlas_mismatch: columnas [Servidor, Codigo_EAN, Atlas_Pais, Atlas_Mexico,
                                     Descripcion_Pais, Descripcion_Mexico]
    """
    logging.info("Iniciando comparación para servidor: %s", etiqueta_servidor)

    df_pais = cargar_catalogo_pais(db, schema, tabla)

    # Merge EAN_NORM (país) vs COD_BARRAS_NORM (México)
    df_merge = df_pais.merge(
        df_mx[["COD_BARRAS_NORM", "COD_ATLAS_NORM", MX_ALIAS_DESCRIPCION]],
        left_on="EAN_NORM",
        right_on="COD_BARRAS_NORM",
        how="left",
        indicator=True,
    )

    # 1) EAN que NO existen en México
    df_no_mx = df_merge[df_merge["_merge"] == "left_only"].copy()
    df_no_mx["Servidor"] = etiqueta_servidor
    df_no_mx.rename(
        columns={
            "EAN_NORM": "Codigo_EAN",
            PAIS_ALIAS_DESCRIPCION: "Descripcion",
        },
        inplace=True,
    )
    df_no_mx = df_no_mx[["Servidor", "Codigo_EAN", "Descripcion"]]

    # 2) Inconsistencias de Atlas donde el EAN existe en ambos lados
    df_en_ambos = df_merge[df_merge["_merge"] == "both"].copy()
    mask_mismatch = (
        (df_en_ambos["ATLAS_P_NORM"] != "") &
        (df_en_ambos["COD_ATLAS_NORM"] != "") &
        (df_en_ambos["ATLAS_P_NORM"] != df_en_ambos["COD_ATLAS_NORM"])
    )
    df_mismatch = df_en_ambos[mask_mismatch].copy()

    df_mismatch["Servidor"] = etiqueta_servidor
    df_mismatch.rename(
        columns={
            "EAN_NORM": "Codigo_EAN",
            PAIS_ALIAS_DESCRIPCION: "Descripcion_Pais",
            MX_ALIAS_DESCRIPCION: "Descripcion_Mexico",
        },
        inplace=True,
    )
    df_mismatch = df_mismatch[
        [
            "Servidor",
            "Codigo_EAN",
            "ATLAS_P_NORM",
            "COD_ATLAS_NORM",
            "Descripcion_Pais",
            "Descripcion_Mexico",
        ]
    ]
    df_mismatch.rename(
        columns={
            "ATLAS_P_NORM": "Atlas_Pais",
            "COD_ATLAS_NORM": "Atlas_Mexico",
        },
        inplace=True,
    )

    logging.info(
        "Servidor %s → no_en_mexico: %s | atlas_mismatch: %s",
        etiqueta_servidor, len(df_no_mx), len(df_mismatch)
    )

    return df_no_mx, df_mismatch


def ejecutar_comparacion(
    salida_no_en_mexico: Path,
    salida_atlas_mismatch: Optional[Path] = None,
) -> None:
    """
    Orquesta el proceso completo:
      - Lee catálogo México.
      - Procesa cada país (secuencial o concurrente).
      - Consolida resultados y genera CSV.
    """
    logging.info(
        "Versión Python: %s.%s.%s | Modo: %s",
        sys.version_info.major,
        sys.version_info.minor,
        sys.version_info.micro,
        "CONCURRENTE" if IS_CONCURRENT else "SECUENCIAL",
    )

    # 1) México
    df_mx = cargar_catalogo_mexico()

    resultados_no_mx: List[pd.DataFrame] = []
    resultados_mismatch: List[pd.DataFrame] = []

    # 2) Países
    if IS_CONCURRENT:
        # Multi-hilo preparado para versiones > 3.13
        with concurrent.futures.ThreadPoolExecutor() as executor:
            futuros = {
                executor.submit(
                    procesar_pais,
                    etiqueta,
                    db,
                    schema,
                    tabla,
                    df_mx,
                ): (etiqueta, db, schema, tabla)
                for (etiqueta, db, schema, tabla) in PAISES_TABLAS
            }
            for futuro in concurrent.futures.as_completed(futuros):
                etiqueta, db, schema, tabla = futuros[futuro]
                try:
                    df_no, df_mis = futuro.result()
                    resultados_no_mx.append(df_no)
                    resultados_mismatch.append(df_mis)
                except Exception as exc:
                    logging.exception(
                        "Error procesando servidor %s (%s.%s.%s): %s",
                        etiqueta, db, schema, tabla, exc
                    )
    else:
        # Modo estándar para Python 3.13 o inferior
        for (etiqueta, db, schema, tabla) in PAISES_TABLAS:
            try:
                df_no, df_mis = procesar_pais(etiqueta, db, schema, tabla, df_mx)
                resultados_no_mx.append(df_no)
                resultados_mismatch.append(df_mis)
            except Exception as exc:
                logging.exception(
                    "Error procesando servidor %s (%s.%s.%s): %s",
                    etiqueta, db, schema, tabla, exc
                )

    # 3) Consolidar y exportar resultados

    # 3.1 Códigos no existentes en México
    if resultados_no_mx:
        df_out_no_mx = pd.concat(resultados_no_mx, ignore_index=True)
        salida_no_en_mexico.parent.mkdir(parents=True, exist_ok=True)
        df_out_no_mx.to_csv(salida_no_en_mexico, index=False, encoding="utf-8-sig")
        logging.info(
            "Archivo generado (códigos NO existentes en México): %s (registros: %s)",
            salida_no_en_mexico,
            len(df_out_no_mx),
        )
    else:
        logging.info("No se detectaron EAN inexistentes en el catálogo de México.")

    # 3.2 Inconsistencias de Atlas
    if salida_atlas_mismatch and resultados_mismatch:
        df_out_mis = pd.concat(resultados_mismatch, ignore_index=True)
        salida_atlas_mismatch.parent.mkdir(parents=True, exist_ok=True)
        df_out_mis.to_csv(salida_atlas_mismatch, index=False, encoding="utf-8-sig")
        logging.info(
            "Archivo generado (inconsistencias de códigos Atlas): %s (registros: %s)",
            salida_atlas_mismatch,
            len(df_out_mis),
        )


# ======================================
# CLI
# ======================================

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Comparador de catálogos de productos (Snowflake) vs catálogo central México."
    )
    parser.add_argument(
        "--salida_no_en_mexico",
        required=True,
        type=str,
        help="Ruta del CSV de salida para EAN que no existen en México.",
    )
    parser.add_argument(
        "--salida_atlas_mismatch",
        required=False,
        type=str,
        help="Ruta opcional del CSV de salida para inconsistencias de códigos Atlas.",
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    args = parse_args()

    salida_no_en_mexico = Path(args.salida_no_en_mexico)
    salida_atlas_mismatch = Path(args.salida_atlas_mismatch) if args.salida_atlas_mismatch else None

    ejecutar_comparacion(
        salida_no_en_mexico=salida_no_en_mexico,
        salida_atlas_mismatch=salida_atlas_mismatch,
    )


if __name__ == "__main__":
    main()
