# ============================================================
# Nombre   : comparar_esquemas_sqlserver.py
# Fecha    : 2025-11-11
# Utilidad : Comparar estructuras de tablas específicas entre
#            múltiples servidores SQL Server, generando:
#            - estructura_referencia.csv (esquema baseline)
#            - no_coincide.csv (diferencias por servidor)
#            Solo considera las tablas listadas en
#            tablas_a_comparar.csv (columna: nombre_tabla).
# ============================================================

import os
import sys
from dataclasses import dataclass
from typing import Dict, Tuple, List, Optional

import pandas as pd
from sqlalchemy import create_engine
from urllib.parse import quote_plus

# ------------------------------------------------------------
# Bandera de versión / concurrencia
# ------------------------------------------------------------
IS_CONCURRENT: bool = sys.version_info > (3, 13)

if IS_CONCURRENT:
    from concurrent.futures import ThreadPoolExecutor, as_completed


# ------------------------------------------------------------
# Configuración de servidores
# ------------------------------------------------------------
@dataclass
class SqlServerConfig:
    name: str           # Alias lógico del servidor
    server: str         # host\instancia
    database: str
    user: str
    password: str
    driver: str = "ODBC Driver 17 for SQL Server"
    trust_certificate: bool = True


# Servidor de referencia (esquema completo “correcto”)
SERVER_REFERENCIA = SqlServerConfig(
    name="REFERENCIA",
    server=r"IBMSQLN1\DynamicsChile",   # ajustar si hace falta
    database="GPCPR",
    user="rdgp",
    password="P3muGP@386x",
)

# Servidores destino a comparar contra la referencia
SERVERS_TARGET = [
    # Ejemplos: completar con tus servidores reales
    SqlServerConfig(
        name="Colombia",
        server=r"IBMSQLN1\DynamicsColombia",   # ajustar si hace falta
        database="GPCOP",
        user="rdgp",
        password="P3muGP@386x",
    ),
    SqlServerConfig(
        name="Ecuador",
        server=r"IBMSQLN1\DynamicsEcuador",   # ajustar si hace falta
        database="GPECP",
        user="rdgp",
        password="P3muGP@386x",
    ),
    SqlServerConfig(
        name="Peru",
        server=r"IBMSQLN1\DynamicsPeru",   # ajustar si hace falta
        database="GPPER",
        user="rdgp",
        password="P3ruGP@386x",
    ),
    # Agregar más si corresponde...
]

# Directorio de salida y archivo de tablas
BASE_DIR = r"C:\Ciencia de Datos\comparacion"
os.makedirs(BASE_DIR, exist_ok=True)

CSV_TABLAS = os.path.join(BASE_DIR, "tablas_a_comparar.csv")
CSV_REFERENCIA = os.path.join(BASE_DIR, "estructura_referencia.csv")
CSV_NO_COINCIDE = os.path.join(BASE_DIR, "no_coincide.csv")


# ------------------------------------------------------------
# Utilidades de conexión
# ------------------------------------------------------------
def build_engine(config: SqlServerConfig):
    odbc_str = (
        f"DRIVER={config.driver};"
        f"SERVER={config.server};"
        f"DATABASE={config.database};"
        f"UID={config.user};PWD={config.password};"
        f"TrustServerCertificate={'Yes' if config.trust_certificate else 'No'};"
    )
    return create_engine("mssql+pyodbc:///?odbc_connect=" + quote_plus(odbc_str))


# ------------------------------------------------------------
# Lectura de estructura desde INFORMATION_SCHEMA.COLUMNS
# ------------------------------------------------------------
SCHEMA_QUERY = """
SELECT 
    TABLE_SCHEMA      AS table_schema,
    TABLE_NAME        AS table_name,
    COLUMN_NAME       AS column_name,
    DATA_TYPE         AS data_type,
    CHARACTER_MAXIMUM_LENGTH AS char_max_length,
    NUMERIC_PRECISION AS numeric_precision,
    NUMERIC_SCALE     AS numeric_scale,
    IS_NULLABLE       AS is_nullable
FROM INFORMATION_SCHEMA.COLUMNS
{where_clause}
ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION;
"""


def load_schema(
    engine,
    table_filter: Optional[List[Tuple[Optional[str], str]]] = None,
) -> pd.DataFrame:
    """
    Lee el esquema (columnas) del servidor indicado.
    - Si table_filter es None → todas las tablas.
    - Si no, filtra por lista de (schema, table_name):
        * schema = None → solo filtra por nombre de tabla.
        * schema != None → filtra por schema y nombre.
    """
    if table_filter:
        conditions = []
        params: List[str] = []
        for schema, table in table_filter:
            if schema:
                conditions.append("(TABLE_SCHEMA = ? AND TABLE_NAME = ?)")
                params.extend([schema, table])
            else:
                conditions.append("(TABLE_NAME = ?)")
                params.append(table)
        where_clause = "WHERE " + " OR ".join(conditions)
        query = SCHEMA_QUERY.format(where_clause=where_clause)
        df = pd.read_sql(query, engine, params=tuple(params))
    else:
        query = SCHEMA_QUERY.format(where_clause="")
        df = pd.read_sql(query, engine)

    # Normalización de campos
    df["data_type"] = df["data_type"].str.lower()
    df["char_max_length"] = pd.to_numeric(df["char_max_length"], errors="coerce")
    df["numeric_precision"] = pd.to_numeric(df["numeric_precision"], errors="coerce")
    df["numeric_scale"] = pd.to_numeric(df["numeric_scale"], errors="coerce")
    df["is_nullable"] = df["is_nullable"].str.upper()
    return df


# ------------------------------------------------------------
# Lectura de tablas a comparar desde CSV
# ------------------------------------------------------------
def load_tablas_a_comparar(path: str) -> List[str]:
    """
    Lee tablas_a_comparar.csv (columna: nombre_tabla) y devuelve
    la lista de nombres de tabla a considerar.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"No se encontró el archivo de tablas a comparar: {path}"
        )
    df = pd.read_csv(path)
    if "nombre_tabla" not in df.columns:
        raise ValueError(
            "El archivo tablas_a_comparar.csv debe tener una columna 'nombre_tabla'."
        )
    tablas = (
        df["nombre_tabla"]
        .astype(str)
        .str.strip()
        .dropna()
        .unique()
        .tolist()
    )
    return tablas


# ------------------------------------------------------------
# Construir baseline (referencia) solo para esas tablas
# ------------------------------------------------------------
def build_baseline(config: SqlServerConfig) -> pd.DataFrame:
    print(f"🔍 Leyendo estructura desde servidor de referencia: {config.name}")
    tablas = load_tablas_a_comparar(CSV_TABLAS)
    print(f"   Tablas a comparar (desde CSV): {tablas}")

    engine = build_engine(config)

    # Filtro: schema = None, nombre de tabla como viene
    table_filter = [(None, t) for t in tablas]

    with engine.begin() as conn:
        df = load_schema(conn, table_filter=table_filter)

    df.insert(0, "server", config.name)
    df.to_csv(CSV_REFERENCIA, index=False, encoding="utf-8-sig")
    print(f"✅ Estructura de referencia exportada a: {CSV_REFERENCIA}")
    return df


# ------------------------------------------------------------
# Estructuras en memoria para comparación
# ------------------------------------------------------------
ColumnKey = Tuple[str, str, str]  # (schema, table, column)


@dataclass
class ColumnDef:
    data_type: str
    char_max_length: Optional[int]
    numeric_precision: Optional[int]
    numeric_scale: Optional[int]
    is_nullable: str


def df_to_dict(df: pd.DataFrame) -> Dict[ColumnKey, ColumnDef]:
    mapping: Dict[ColumnKey, ColumnDef] = {}
    for _, row in df.iterrows():
        key = (row["table_schema"], row["table_name"], row["column_name"])
        mapping[key] = ColumnDef(
            data_type=row["data_type"],
            char_max_length=row["char_max_length"],
            numeric_precision=row["numeric_precision"],
            numeric_scale=row["numeric_scale"],
            is_nullable=row["is_nullable"],
        )
    return mapping


def df_tables(df: pd.DataFrame) -> List[Tuple[str, str]]:
    return sorted(
        set((row["table_schema"], row["table_name"]) for _, row in df.iterrows())
    )


# ------------------------------------------------------------
# Comparación de esquemas
# ------------------------------------------------------------
def compare_server_schema(
    baseline_df: pd.DataFrame,
    baseline_map: Dict[ColumnKey, ColumnDef],
    target_config: SqlServerConfig,
) -> pd.DataFrame:
    """
    Compara el esquema de target_config contra baseline_df/baseline_map,
    únicamente para las tablas presentes en baseline_df.
    Devuelve un DataFrame con las diferencias detectadas.
    """
    print(f"🔄 Comparando servidor: {target_config.name}")
    engine = build_engine(target_config)
    tables_ref = df_tables(baseline_df)  # (schema, table_name) concretos

    # Armamos filtro para target con schema conocido
    table_filter = [(schema, table) for (schema, table) in tables_ref]

    with engine.begin() as conn:
        target_df = load_schema(conn, table_filter=table_filter)

    target_map = df_to_dict(target_df)

    rows_diff: List[Dict[str, object]] = []

    # 1) Recorrer columnas baseline (lo que *debería* existir)
    baseline_keys = set(baseline_map.keys())
    for (schema, table, column), base_def in baseline_map.items():
        key = (schema, table, column)
        tgt_def = target_map.get(key)
        if tgt_def is None:
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "COLUMN_MISSING",
                "baseline_value": str(base_def),
                "target_value": None,
            })
            continue

        if base_def.data_type != tgt_def.data_type:
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "TYPE_MISMATCH",
                "baseline_value": base_def.data_type,
                "target_value": tgt_def.data_type,
            })

        if (base_def.char_max_length or 0) != (tgt_def.char_max_length or 0):
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "LENGTH_MISMATCH",
                "baseline_value": base_def.char_max_length,
                "target_value": tgt_def.char_max_length,
            })

        if (base_def.numeric_precision or 0) != (tgt_def.numeric_precision or 0):
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "PRECISION_MISMATCH",
                "baseline_value": base_def.numeric_precision,
                "target_value": tgt_def.numeric_precision,
            })

        if (base_def.numeric_scale or 0) != (tgt_def.numeric_scale or 0):
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "SCALE_MISMATCH",
                "baseline_value": base_def.numeric_scale,
                "target_value": tgt_def.numeric_scale,
            })

        if base_def.is_nullable != tgt_def.is_nullable:
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "NULLABLE_MISMATCH",
                "baseline_value": base_def.is_nullable,
                "target_value": tgt_def.is_nullable,
            })

    # 2) Columnas extra en target
    for (schema, table, column), tgt_def in target_map.items():
        key = (schema, table, column)
        if key not in baseline_keys:
            rows_diff.append({
                "server_target": target_config.name,
                "table_schema": schema,
                "table_name": table,
                "column_name": column,
                "issue_type": "COLUMN_EXTRA",
                "baseline_value": None,
                "target_value": str(tgt_def),
            })

    return pd.DataFrame(rows_diff)


# ------------------------------------------------------------
# Orquestador principal
# ------------------------------------------------------------
def main():
    # 1) Construir baseline desde servidor de referencia
    baseline_df = build_baseline(SERVER_REFERENCIA)
    baseline_map = df_to_dict(baseline_df)

    # 2) Comparar contra cada servidor target
    diffs_list: List[pd.DataFrame] = []

    if IS_CONCURRENT and SERVERS_TARGET:
        print("🧵 Modo concurrente activado (Python > 3.13).")
        with ThreadPoolExecutor(max_workers=len(SERVERS_TARGET)) as executor:
            future_to_server = {
                executor.submit(
                    compare_server_schema, baseline_df, baseline_map, cfg
                ): cfg
                for cfg in SERVERS_TARGET
            }
            for future in as_completed(future_to_server):
                cfg = future_to_server[future]
                try:
                    df_diff = future.result()
                    diffs_list.append(df_diff)
                except Exception as exc:
                    print(f"❌ Error comparando servidor {cfg.name}: {exc}")
    else:
        print("▶ Modo secuencial (sin concurrencia).")
        for cfg in SERVERS_TARGET:
            df_diff = compare_server_schema(baseline_df, baseline_map, cfg)
            diffs_list.append(df_diff)

    # 3) Consolidar y exportar diferencias
    if diffs_list:
        df_all = pd.concat(diffs_list, ignore_index=True)
        df_all.to_csv(CSV_NO_COINCIDE, index=False, encoding="utf-8-sig")
        print(f"⚠ Diferencias detectadas exportadas a: {CSV_NO_COINCIDE}")
    else:
        df_empty = pd.DataFrame(
            columns=[
                "server_target",
                "table_schema",
                "table_name",
                "column_name",
                "issue_type",
                "baseline_value",
                "target_value",
            ]
        )
        df_empty.to_csv(CSV_NO_COINCIDE, index=False, encoding="utf-8-sig")
        print("✅ No se detectaron diferencias de esquema.")
        print(f"(Se generó igualmente un CSV vacío en {CSV_NO_COINCIDE})")


if __name__ == "__main__":
    main()
