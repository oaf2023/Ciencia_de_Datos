# nombre: listar_tablas_sqlserver.py
# fecha: 2025-11-12
# utilidad: Conectarse a una base de datos SQL Server y listar sus tablas (nombre, esquema y tipo).
# función/API: Conexión ODBC vía pyodbc. No usa APIs externas.
# descripción: Usa ODBC Driver 18 cifrado; muestra tablas de usuario y vistas del catálogo sys.tables/sys.views.
# ejemplo: python listar_tablas_sqlserver.py --server IBMSQLN1 --instance DynamicsPeru --database ERP_PRODUCCION --user rdgp --password "P3ruGP@386x"

import argparse, sys, pyodbc

SQL = """
SELECT 
    s.name AS schema_name,
    t.name AS table_name,
    t.type_desc AS table_type,
    t.create_date
FROM sys.objects AS t
INNER JOIN sys.schemas AS s ON t.schema_id = s.schema_id
WHERE t.type IN ('U', 'V')  -- U = User Table, V = View
ORDER BY s.name, t.name;
"""

def main():
    parser = argparse.ArgumentParser(description="Listar tablas de una base de datos SQL Server.")
    parser.add_argument("--server", required=True)
    parser.add_argument("--instance")
    parser.add_argument("--port", type=int)
    parser.add_argument("--database", required=True)
    parser.add_argument("--user")
    parser.add_argument("--password")
    parser.add_argument("--trusted", action="store_true")
    parser.add_argument("--timeout", type=int, default=10)
    args = parser.parse_args()

    if not args.trusted and (not args.user or not args.password):
        raise SystemExit("Si no usás --trusted, pasá --user y --password.")

    # Construcción del destino
    target = f"tcp:{args.server},{args.port}" if args.port else (f"{args.server}\\{args.instance}" if args.instance else args.server)
    auth = "Trusted_Connection=yes" if args.trusted else f"UID={args.user};PWD={args.password};"

    conn_str = (
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server={target};Database={args.database};"
        f"{auth}Encrypt=Yes;TrustServerCertificate=Yes;Connection Timeout={args.timeout};"
    )

    print(f"🔍 Conectando a {target} / BD: {args.database} ...")
    cn = pyodbc.connect(conn_str, timeout=args.timeout)
    cur = cn.cursor()

    driver_name = cn.getinfo(pyodbc.SQL_DRIVER_NAME)
    driver_ver = cn.getinfo(pyodbc.SQL_DRIVER_VER)
    print(f"✅ Driver: {driver_name} {driver_ver}\n")

    rows = cur.execute(SQL).fetchall()
    if not rows:
        print("No se encontraron tablas (verifica permisos o base vacía).")
    else:
        print(f"Tablas/Vistas encontradas: {len(rows)}\n")
        for schema, name, ttype, cdate in rows:
            print(f" - {schema}.{name:<40} | {ttype:<15} | {cdate}")

    cn.close()
    print("\n✅ Conexión cerrada correctamente.")

if __name__ == "__main__":
    if sys.version_info >= (3,13):
        import asyncio
        asyncio.run(asyncio.to_thread(main))
    else:
        main()
