# nombre: listar_bases_min.py
# fecha: 2025-11-12
# utilidad: Conectarse a SQL Server y listar las bases disponibles (sys.databases).
# función/API: Conexión ODBC vía pyodbc; no usa API externa.
# descripción: Usa ODBC Driver 18 con cifrado (Encrypt=Yes; TrustServerCertificate=Yes).
# ejemplo: python listar_bases_min.py --server IBMSQLN1 --instance DynamicsPeru --user rdgp --password "P3ruGP@386x"

import argparse, sys, pyodbc

SQL = """SELECT name, state_desc, create_date FROM sys.databases ORDER BY name;"""

def main():
    parser = argparse.ArgumentParser(description="Listar bases de datos de SQL Server.")
    parser.add_argument("--server", required=True)
    parser.add_argument("--instance")
    parser.add_argument("--port", type=int)
    parser.add_argument("--database", default="master")
    parser.add_argument("--user")
    parser.add_argument("--password")
    parser.add_argument("--trusted", action="store_true")
    parser.add_argument("--timeout", type=int, default=10)
    args = parser.parse_args()

    if not args.trusted and (not args.user or not args.password):
        raise SystemExit("Si no usás --trusted, pasá --user y --password.")

    # Construir destino
    target = f"tcp:{args.server},{args.port}" if args.port else (f"{args.server}\\{args.instance}" if args.instance else args.server)
    auth = "Trusted_Connection=yes" if args.trusted else f"UID={args.user};PWD={args.password};"

    conn_str = (
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server={target};Database={args.database};"
        f"{auth}Encrypt=Yes;TrustServerCertificate=Yes;Connection Timeout={args.timeout};"
    )

    print(f"🔍 Conectando a {target}...")
    cn = pyodbc.connect(conn_str, timeout=args.timeout)
    cur = cn.cursor()

    # ✅ Corregido: usar el objeto de conexión, no el cursor
    driver_name = cn.getinfo(pyodbc.SQL_DRIVER_NAME)
    driver_ver = cn.getinfo(pyodbc.SQL_DRIVER_VER)
    print(f"✅ Driver: {driver_name} {driver_ver}\n")

    rows = cur.execute(SQL).fetchall()
    if not rows:
        print("No se devolvieron bases (verifica permisos VIEW ANY DATABASE).")
    else:
        print(f"Bases encontradas: {len(rows)}\n")
        for name, state, cdate in rows:
            print(f" - {name:<30} | {state:<15} | {cdate}")

    cn.close()
    print("\n✅ Conexión cerrada correctamente.")

if __name__ == "__main__":
    # Python 3.13+ → multi-hilo preparado
    if sys.version_info >= (3,13):
        import asyncio
        asyncio.run(asyncio.to_thread(main))
    else:
        main()
