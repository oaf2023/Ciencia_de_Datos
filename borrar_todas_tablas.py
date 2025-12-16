import snowflake.connector
import logging

# Configuración (usa tus valores)
config = {
    "account": "QOB68501-GENOMMALAB",
    "user": "OAFONTANA",
    "password": "Familiafontana2025##",
    "warehouse": "GENOMMA",
    "database": "DEV_CNS_CHI",
    "schema": "FACTURACION",
    "role": "OAFONTANA_ROLE"
}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

def borrar_todas_tablas():
    conn = snowflake.connector.connect(**config)
    cur = conn.cursor()

    try:
        # 1. Obtener todas las tablas del esquema
        cur.execute("""
            SELECT TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_SCHEMA = 'FACTURACION'
        """)
        tablas = [r[0] for r in cur.fetchall()]
        logging.info(f"Se encontraron {len(tablas)} tablas para borrar.")

        # 2. Borrar una por una
        for tabla in tablas:
            try:
                sql = f'DROP TABLE IF EXISTS "{config["database"]}"."{config["schema"]}"."{tabla}";'
                cur.execute(sql)
                logging.info(f"✔️ Tabla {tabla} eliminada.")
            except Exception as e:
                logging.error(f"❌ Error eliminando {tabla}: {e}")

    finally:
        cur.close()
        conn.close()
        logging.info("Conexión cerrada.")

if __name__ == "__main__":
    borrar_todas_tablas()
