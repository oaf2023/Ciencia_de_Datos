# nombre: listar_bases_sqlserver.py
# fecha: 2025-11-12
# utilidad: Conectarse a servidores/instancias SQL Server, listar bases de datos y comparar inventarios entre múltiples hosts.
# función/API: Usa ODBC (pyodbc). No se conecta a ninguna API externa.
# descripción: Intenta conectar con Driver 18 (Encrypt=Yes; TrustServerCertificate=Yes). Si falla, prueba Driver 17 como fallback. Lista sys.databases y, si hay más de un destino, calcula diferencias (faltantes/sobrantes) vs el primero.
# ejemplo (instancia nombrada): python listar_bases_sqlserver.py --targets "IBMSQLN1\\DynamicsPeru" --user rdgp --password "P3ruGP@386x"
# ejemplo (puerto explícito):   python listar_bases_sqlserver.py --targets "IBMSQLN1,51432" --trusted
# ejemplo (comparación 3 hosts): python listar_bases_sqlserver.py --targets "IBMSQLN1\\DynamicsPeru" "IBMSQLN1\\DynamicsChile" "IBMSQLN2\\ERP" --user rdgp --password "P3ruGP@386x"

from __future__ import annotations
import argparse
import sys
import re
from typing import List, Tuple, Dict, Set

QUERY_DB = """
SELECT
    name,
    database_id,
    create_date,
    state_desc
FROM sys.databases
ORDER BY name;
"""

def parse_target(raw: str) -> Tuple[str, str | None, int | None]:
    """
    Acepta formatos:
      - "SERVER\\INSTANCIA"
      - "SERVER,PUERTO"
      - "SERVER"
    Devuelve (server, instance, port)
    """
    # SERVER\INSTANCE
    if "\\" in raw:
        server, instance = raw.split("\\", 1)
        return server.strip(), instance.strip(), None
    # SERVER,PORT
    if "," in raw:
        server, port = raw.split(",", 1)
        return server.strip(), None, int(port.strip())
    # SERVER solo
    return raw.strip(), None, None

def build_server_string(server: str, instance: str | None, port: int | None) -> str:
    if port:
        return f"tcp:{server},{port}"
    if instance:
        return f"{server}\\{instance}"
    return server

def try_connect_and_list(
    server: str, instance: str | None, port: int | None,
    user: str | None, password: str | None, trusted: bool, timeout: int
) -> Tuple[str, List[Tuple[str, int, str, str]], str]:
    """
    Devuelve: (target_humano, lista_db, info_driver)
    lista_db = [(name, id, create_date_iso, state_desc)]
    """
    import pyodbc  # noqa

    target = build_server_string(server, instance, port)
    auth = "Trusted_Connection=yes" if trusted else f"UID={user};PWD={password};"
    # 1) Driver 18 (seguro). TLS cifrado con aceptación del certificado del servidor (workaround si no hay PKI).
    conn18 = (
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server={target};Database=master;"
        f"{auth}Encrypt=Yes;TrustServerCertificate=Yes;"
        f"Connection Timeout={timeout};"
    )
    # 2) Fallback Driver 17 (legado)
    conn17 = (
        "Driver={ODBC Driver 17 for SQL Server};"
        f"Server={target};Database=master;"
        f"{auth}Encrypt=No;TrustServerCertificate=Yes;"
        f"Connection Timeout={timeout};"
    )

    last_err = None
    for conn_str, label in ((conn18, "ODBC Driver 18"), (conn17, "ODBC Driver 17 (fallback)")):
        try:
            cn = pyodbc.connect(conn_str, timeout=timeout)
            cur = cn.cursor()
            rows = cur.execute(QUERY_DB).fetchall()
            info_name = cur.getinfo(pyodbc.SQL_DRIVER_NAME)
            info_ver = cur.getinfo(pyodbc.SQL_DRIVER_VER)
            cn.close()
            # Normalizamos salida
            dbs = []
            for r in rows:
                # r = (name, database_id, create_date, state_desc)
                name = str(r[0])
                dbid = int(r[1])
                cdate = str(r[2])
                state = str(r[3])
                dbs.append((name, dbid, cdate, state))
            info_driver = f"{label} -> {info_name} {info_ver}"
            return target, dbs, info_driver
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"No fue posible conectar a {target}. Último error: {last_err}")

def compare_sets(baseline: Set[str], current: Set[str]) -> Tuple[Set[str], Set[str]]:
    """
    Devuelve (faltan_en_current, sobran_en_current) respecto a baseline.
    """
    return baseline - current, current - baseline

def print_inventory(tag: str, dbs: List[Tuple[str, int, str, str]], info_driver: str) -> None:
    print(f"\n=== {tag} ===")
    print(f"Driver: {info_driver}")
    print(f"Bases: {len(dbs)}")
    print(" - " + "\n - ".join(f"{name}" for name, *_ in dbs))

def main(sequential: bool = True) -> None:
    ap = argparse.ArgumentParser(description="Listar bases de datos en SQL Server y comparar entre múltiples destinos.")
    ap.add_argument("--targets", nargs="+", required=True, help=r'Uno o varios destinos. Formatos: "SERVER\INSTANCIA" | "SERVER,PUERTO" | "SERVER"')
    ap.add_argument("--user", help="Usuario SQL (si no usás --trusted)")
    ap.add_argument("--password", help="Password SQL (si no usás --trusted)")
    ap.add_argument("--trusted", action="store_true", help="Autenticación integrada de Windows")
    ap.add_argument("--timeout", type=int, default=10, help="Timeout de conexión (segundos)")
    args = ap.parse_args()

    if not args.trusted and (not args.user or not args.password):
        raise SystemExit("Cuando no usás --trusted, --user y --password son obligatorios.")

    parsed = [parse_target(t) for t in args.targets]

    results: Dict[str, Tuple[List[Tuple[str, int, str, str]], str]] = {}

    def worker(item):
        srv, inst, port = item
        tgt, dbs, info = try_connect_and_list(
            server=srv, instance=inst, port=port,
            user=args.user, password=args.password,
            trusted=args.trusted, timeout=args.timeout
        )
        results[tgt] = (dbs, info)

    if sequential:
        for it in parsed:
            worker(it)
    else:
        # Concurrencia preparada para 3.13+
        import asyncio
        async def run_all():
            tasks = [asyncio.to_thread(worker, it) for it in parsed]
            await asyncio.gather(*tasks)
        asyncio.run(run_all())

    # Impresión de inventarios
    ordered_keys = list(results.keys())
    for k in ordered_keys:
        dbs, info = results[k]
        print_inventory(k, dbs, info)

    # Comparación si hay más de un target
    if len(ordered_keys) > 1:
        base_key = ordered_keys[0]
        base_names = {name for name, *_ in results[base_key][0]}
        print(f"\n=== Comparaciones respecto a: {base_key} ===")
        for k in ordered_keys[1:]:
            curr_names = {name for name, *_ in results[k][0]}
            faltan, sobran = compare_sets(base_names, curr_names)
            if not faltan and not sobran:
                print(f"[OK] {k}: inventario de bases idéntico.")
            else:
                if faltan:
                    print(f"[Δ] En {k} FALTAN (presentes en base y ausentes aquí): {sorted(faltan)}")
                if sobran:
                    print(f"[Δ] En {k} SOBRAN (no están en la base): {sorted(sobran)}")

if __name__ == "__main__":
    # Bandera de compatibilidad:
    # - Python 3.13 o superior: corre en modo concurrente (multi-hilo con asyncio.to_thread)
    # - Python 3.12 o inferior: ejecuta en modo secuencial
    if sys.version_info >= (3, 13):
        main(sequential=False)
    else:
        main(sequential=True)
