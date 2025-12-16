# Nombre: analisis_ventas_diarias_local.py
# Fecha: 2025-11-10
# Utilidad: Ejecutar la query de ventas Snowflake desde entorno local con Snowpark.

import snowflake.snowpark.functions as F
from snowflake.snowpark import Session

# === Conexión a Snowflake (local) ===
connection_parameters = {
    "account": "QOB68501-GENOMMALAB",
    "user": "OAFONTANA",
    "password": "Familiafontana2025##",  # mejor no hardcodear en claro
    "warehouse": "GENOMMA",
    "database": "DEV_LND",
    "schema": "_SQL_CHI",
    "role": "OAFONTANA_ROLE"
}

session = Session.builder.configs(connection_parameters).create()

# === Verificación ===
#session.sql("SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE(), CURRENT_DATABASE(), CURRENT_SCHEMA()").show()

# === Query Snowpark ===
ventas = session.table('_SQL_CHI."facturacion_chile"')

resultado = (
    ventas
    # Ojo: columna original es "Fecha Documento" (con espacio y mayúsculas)
    .with_column("FECHA", F.to_date(F.col('"Fecha Documento"'), "YYYY-MM-DD"))
    .filter(F.col("FECHA").is_not_null())
    .filter(F.col('"Tipo"') == F.lit("FACTURA"))
    .filter(F.col('"Estado Documento"') == F.lit("CONTABILIZADO"))
    .filter(F.col('"Estado Anulado"') == F.lit("NO"))
    #.filter(F.col('"Concepto"') == F.lit("VTA NORMAL"))
    .filter(F.col('"Concepto"') == F.lit("VENTA NORMAL"))
    #.filter(F.col('"Numero Cliente"') == F.lit("70.251.100-3"))
    .filter(F.year(F.col("FECHA")) == 2025)
    .filter(F.month(F.col("FECHA")) == 4)
    #.filter(F.col('"Codigo Producto"') == F.lit("1SUEROXFRUTRO"))
    .group_by("FECHA")
    .agg(
        F.sum(F.col('"Precio Total Func"')).alias("SUMA_PRECIO_TOTAL_FUNC"),
        F.sum(F.col('"Cantidad"')).alias("SUMA_CANTIDAD"),
        F.sum(F.col('"Canal Total Func"')).alias("SUMA_CANAL_TOTAL_FUNC")
    )
    .sort("FECHA")
)

#resultado.show()


# === Exportar a Pandas y graficar (opcional) ===
df = resultado.to_pandas()
print(df)
import matplotlib.pyplot as plt

plt.bar(df["FECHA"], df["SUMA_PRECIO_TOTAL_FUNC"])
plt.title("Ventas diarias (PRECIO_TOTAL_FUNC)")
plt.xlabel("Fecha")
plt.ylabel("Monto total")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()
