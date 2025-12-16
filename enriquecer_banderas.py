"""
Script: enriquecer_banderas.py

Enriquece archivos catalogo_clientes_*.csv agregando la columna URL_Bandera
usando la vista Snowflake PRD_CNS_MX.CATALOGOS.VW_DIM_PAIS (PAIS, BANDERA).

Flujo:
1. Conecta a Snowflake con credenciales de .env (igual a otros scripts).
2. Descarga mapping país -> url_bandera y lo cachea en JSON local (--cache-json).
3. Busca archivos que cumplan el patrón (--input-glob, default 'catalogo_clientes_*.csv').
4. Para cada archivo agrega columna URL_Bandera; si ya existe puede sobrescribirse con --overwrite.
5. Genera un resumen JSON con estadísticas y lista de archivos procesados.

Uso rápido:
    python enriquecer_banderas.py --verbose
    python enriquecer_banderas.py --input-glob "catalogo_clientes_*chile*.csv" --overwrite

Args:
    --input-glob     Patrón glob de archivos a enriquecer.
    --cache-json     Archivo cache para mapping banderas (default banderas_cache.json).
    --overwrite      Fuerza reemplazo de columna existente URL_Bandera.
    --limit          Máximo de archivos a procesar (para pruebas).
    --verbose        Logging DEBUG.

Requisitos:
    - snowflake-connector-python
    - python-dotenv

Salida:
    - Archivos *_banderas.csv con la nueva columna.
    - banderas_cache.json (mapping pais->url) si no existía.
    - resumen_enriquecimiento_banderas_{timestamp}.json
"""

import argparse
import logging
import os
import unicodedata
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List

import pandas as pd
import snowflake.connector
from dotenv import load_dotenv

LOG_FORMAT = "[%(levelname)s] %(message)s"
ENV_FILE = Path('.env')
if not ENV_FILE.exists():
    ENV_FILE = Path(__file__).parent / '.env'

DEFAULT_GLOB = 'catalogo_clientes_*.csv'
DEFAULT_CACHE = 'banderas_cache.json'
VW_FQN = 'PRD_CNS_MX.CATALOGOS.VW_DIM_PAIS'  # Ajustar si el nombre difiere


def load_env():
    load_dotenv(ENV_FILE)
    cfg = {
        'account': os.getenv('SNOWFLAKE_ACCOUNT'),
        'user': os.getenv('SNOWFLAKE_USER'),
        'password': os.getenv('SNOWFLAKE_PASSWORD'),
        'warehouse': os.getenv('SNOWFLAKE_WAREHOUSE'),
        'role': os.getenv('SNOWFLAKE_ROLE'),
        'database': os.getenv('SNOWFLAKE_DATABASE', 'DEV_LND'),  # Podría no ser el mismo
    }
    missing = [k for k, v in cfg.items() if not v]
    if missing:
        raise ValueError(f"Credenciales faltantes en .env: {missing}")
    return cfg


def connect(cfg):
    return snowflake.connector.connect(
        account=cfg['account'],
        user=cfg['user'],
        password=cfg['password'],
        warehouse=cfg['warehouse'],
        role=cfg['role'],
        database=cfg['database'],
    )


def normalize_country(value: str) -> str:
    if not isinstance(value, str):
        return ''
    v = value.strip().upper()
    # Quitar acentos
    v = ''.join(c for c in unicodedata.normalize('NFD', v) if unicodedata.category(c) != 'Mn')
    # Reemplazos específicos si hiciera falta
    return v


def fetch_flag_mapping(conn) -> Dict[str, str]:
    sql = f"SELECT PAIS, BANDERA FROM {VW_FQN} WHERE PAIS IS NOT NULL AND BANDERA IS NOT NULL"
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    mapping = {}
    for pais, bandera in rows:
        key = normalize_country(pais)
        if key and key not in mapping:
            mapping[key] = bandera
    cur.close()
    logging.info("Mapping banderas obtenido: %d países", len(mapping))
    return mapping


def process_file(csv_path: Path, mapping: Dict[str, str], overwrite: bool) -> Path:
    df = pd.read_csv(csv_path)
    pais_col = None
    for cand in ['País', 'Pais', 'PAIS', 'pais']:
        if cand in df.columns:
            pais_col = cand
            break
    if pais_col is None:
        logging.warning("%s sin columna país", csv_path.name)
        return csv_path

    # construir nueva columna
    new_col = []
    for v in df[pais_col].astype(str).tolist():
        url = mapping.get(normalize_country(v), None)
        new_col.append(url)

    if 'URL_Bandera' in df.columns:
        if overwrite:
            df['URL_Bandera'] = new_col
            logging.debug("Columna URL_Bandera sobrescrita en %s", csv_path.name)
        else:
            logging.debug("Columna URL_Bandera ya existe y no se sobrescribe: %s", csv_path.name)
    else:
        df['URL_Bandera'] = new_col

    out_path = csv_path.parent / (csv_path.stem + '_banderas.csv')
    df.to_csv(out_path, index=False, encoding='utf-8')
    logging.info("Archivo enriquecido: %s", out_path.name)
    return out_path


def parse_args():
    p = argparse.ArgumentParser(description='Enriquece catalogo_clientes CSV con URL_Bandera desde Snowflake.')
    p.add_argument('--input-glob', default=DEFAULT_GLOB, help='Patrón glob de archivos (default catalogo_clientes_*.csv)')
    p.add_argument('--base-dir', default='.', help='Directorio base donde buscar (default .)')
    p.add_argument('--recursive', action='store_true', help='Buscar recursivamente (usa rglob)')
    p.add_argument('--cache-json', default=DEFAULT_CACHE, help='Archivo cache mapping país->url bandera')
    p.add_argument('--overwrite', action='store_true', help='Sobrescribe columna URL_Bandera si existe')
    p.add_argument('--limit', type=int, help='Máximo de archivos a procesar (debug)')
    p.add_argument('--verbose', '-v', action='store_true', help='Logging DEBUG')
    return p.parse_args()


def main():
    args = parse_args()
    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=level, format=LOG_FORMAT)

    try:
        cfg = load_env()
        conn = connect(cfg)
        logging.info("Conectado a Snowflake para banderas")
    except Exception as e:
        logging.exception("No se pudo conectar a Snowflake: %s", e)
        return

    # Intentar leer cache existente
    cache_path = Path(args.cache_json)
    mapping = {}
    if cache_path.exists():
        try:
            mapping = json.loads(cache_path.read_text(encoding='utf-8'))
            logging.info("Cache existente cargado (%d países)", len(mapping))
        except Exception:
            mapping = {}

    if not mapping:
        try:
            mapping = fetch_flag_mapping(conn)
            cache_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding='utf-8')
            logging.info("Cache de banderas escrito: %s", cache_path)
        except Exception as e:
            logging.exception("Fallo obteniendo mapping banderas: %s", e)
            return

    conn.close()

    # Buscar archivos (soporta recursivo)
    search_root = Path(args.base_dir).resolve()
    if not search_root.exists():
        logging.error('Directorio base no existe: %s', search_root)
        return
    if args.recursive:
        files = list(search_root.rglob(args.input_glob))
    else:
        files = list(search_root.glob(args.input_glob))
    if args.limit:
        files = files[:args.limit]
    if not files:
        logging.warning("No se encontraron archivos con patrón: %s en %s (recursive=%s)", args.input_glob, search_root, args.recursive)
        logging.info("Ejemplos de uso: \n  python enriquecer_banderas.py --base-dir back --input-glob 'catalogo_clientes_*.csv' \n  python enriquecer_banderas.py --recursive --input-glob 'catalogo_clientes_*enriquecido_*.csv'")
        return

    procesados: List[str] = []
    for f in files:
        try:
            out = process_file(f, mapping, args.overwrite)
            procesados.append(str(out))
        except Exception as e:
            logging.exception("Error procesando %s: %s", f, e)

    resumen = {
        'timestamp_utc': datetime.utcnow().isoformat(),
        'input_glob': args.input_glob,
        'cache': str(cache_path),
        'archivos_entrada': [str(p) for p in files],
        'archivos_salida': procesados,
        'total_entrada': len(files),
        'total_salida': len(procesados)
    }

    resumen_file = f'resumen_enriquecimiento_banderas_{datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")}.json'
    Path(resumen_file).write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding='utf-8')
    logging.info("Resumen guardado: %s", resumen_file)


if __name__ == '__main__':
    main()
