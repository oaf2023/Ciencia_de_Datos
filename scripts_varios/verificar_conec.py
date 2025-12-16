# nombre: check_sql_tls_driver.py
# fecha: 2025-11-12
# utilidad: Validar conexión a IBMSQLN1\DynamicsPeru probando ODBC Driver 18 y fallback a 17, con manejo de TLS.
# función/API: Conexión ODBC vía pyodbc (no usa APIs externas).
# descripción: Intenta Driver 18 con cifrado. Si falla por TLS, prueba Driver 17 (legado) y reporta causa.
# ejemplo: python check_sql_tls_driver.py --server IBMSQLN1 --instance DynamicsPeru --user rdgp --password "P3ruGP@386x"

import argparse, sys

def try_conn(conn_str: str) -> tuple[bool,str]:
    try:
        import pyodbc
        cn = pyodbc.connect(conn_str, timeout=8)
        cn.cursor().execute("SELECT 1").fetchone()
        cn.close()
        return True, "OK"
    except Exception as e:
        return False, str(e)

def build_target(server: str, instance: str|None, port: int|None) -> str:
    if port:
        return f"tcp:{server},{port}"
    return f"{server}\\{instance}" if instance else server

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", required=True)
    ap.add_argument("--instance")
    ap.add_argument("--port", type=int)
    ap.add_argument("--database", default="master")
    ap.add_argument("--user")
    ap.add_argument("--password")
    ap.add_argument("--trusted", action="store_true")
    args = ap.parse_args()

    target = build_target(args.server, args.instance, args.port)
    auth = "Trusted_Connection=yes" if args.trusted else f"UID={args.user};PWD={args.password};"

    d18 = (
        f"Driver={{ODBC Driver 18 for SQL Server}};"
        f"Server={target};Database={args.database};"
        f"{auth}Encrypt=Yes;TrustServerCertificate=Yes;Connection Timeout=8;"
    )
    ok18, msg18 = try_conn(d18)
    print(f"[Driver 18 / TLS] -> {'OK' if ok18 else 'FAIL'}  {msg18}")

    if not ok18:
        d17 = (
            f"Driver={{ODBC Driver 17 for SQL Server}};"
            f"Server={target};Database={args.database};"
            f"{auth}Encrypt=No;TrustServerCertificate=Yes;Connection Timeout=8;"
        )
        ok17, msg17 = try_conn(d17)
        print(f"[Driver 17 / legado] -> {'OK' if ok17 else 'FAIL'}  {msg17}")

if __name__ == "__main__":
    if sys.version_info >= (3,13):
        import asyncio
        asyncio.run(asyncio.to_thread(main))
    else:
        main()
