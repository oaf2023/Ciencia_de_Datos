"""Script de prueba local para validar funciones clave de paso.py sin Snowflake.
Este script importa funciones que no requieren la conexión a Snowflake y ejecuta
infer_csv_schema, read_csv_page, apply_compat_rules y apply_null_rules sobre
`test_sample.csv`.
"""
import sys
from pathlib import Path

repo_root = Path(__file__).resolve().parent
sys.path.insert(0, str(repo_root))

import paso
import polars as pl

CSV = repo_root / "test_sample.csv"

print("Archivo de prueba:", CSV)

# 1) Inferir esquema
try:
    cols = paso.infer_csv_schema(str(CSV))
    print("Inferido:")
    for c in cols:
        print(" -", c.name, c.type)
except Exception as e:
    print("Error infer_csv_schema:", e)

# 2) Leer primera página
try:
    df = paso.read_csv_page(str(CSV), 0, 10)
    print("DataFrame leido (rows,cols):", df.shape)
    print(df)
except Exception as e:
    print("Error read_csv_page:", e)

# 3) Aplicar reglas de compatibilidad simples (sin reglas cargadas)
try:
    rules = {'compat': {}, 'nulls': {}, 'table_policies': {}}
    cols_meta = [c for c in cols]
    df2 = paso.apply_compat_rules(df, 'test_sample', {c.name: c.name for c in cols_meta}, cols_meta, rules)
    print("Después de apply_compat_rules types:")
    for col, dtype in df2.schema.items():
        print(f" - {col}: {dtype}")
except Exception as e:
    print("Error apply_compat_rules:", e)

# 4) Aplicar reglas de nulos (sin reglas específicas)
try:
    df3 = paso.apply_null_rules(df2, 'test_sample', {c.name: c.name for c in cols_meta}, rules)
    print("Después de apply_null_rules (first rows):")
    print(df3.head())
except Exception as e:
    print("Error apply_null_rules:", e)
