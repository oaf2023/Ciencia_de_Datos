"""
Script para analizar facturación por ERP de país vs catálogo de clientes en Snowflake.

Para cada ERP (CHI, COL, ECU, PER):
1. Trae CATALOGO_CLIENTES y FACTURACION desde DEV_LND
2. Agrupa facturación por mes
3. Identifica:
   - Clientes existentes en catálogo que compraron
   - Clientes NO existentes en catálogo que compraron
4. Exporta resumen por país y mes

Requiere: .env con credenciales de Snowflake
"""

import argparse
import json
import logging
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple

import pandas as pd
from dotenv import load_dotenv
import snowflake.connector

# --- CONFIGURACIÓN ---
ENV_FILE = Path(__file__).parent / '.env'
if not ENV_FILE.exists():
    # Buscar en raíz del workspace
    ENV_FILE = Path(__file__).parent.parent / '.env'

LOG_FORMAT = '[%(levelname)s] %(message)s'

# Mapeo: país -> sufijo de esquema
PAISES = {
    'CHILE': '_ERP_CHI',
    'COLOMBIA': '_ERP_COL',
    'ECUADOR': '_ERP_ECU',
    'PERU': '_ERP_PER'
}


def load_env_config() -> Dict[str, str]:
    """Carga credenciales desde .env."""
    load_dotenv(ENV_FILE)
    config = {
        'account': os.getenv('SNOWFLAKE_ACCOUNT'),
        'user': os.getenv('SNOWFLAKE_USER'),
        'password': os.getenv('SNOWFLAKE_PASSWORD'),
        'warehouse': os.getenv('SNOWFLAKE_WAREHOUSE'),
        'role': os.getenv('SNOWFLAKE_ROLE'),
        'database': os.getenv('SNOWFLAKE_DATABASE', 'DEV_LND'),
    }
    for k, v in config.items():
        if not v:
            raise ValueError(f"Credencial faltante: {k} (revisa .env)")
    logging.info('Credenciales cargadas desde: %s', ENV_FILE)
    return config


def connect_snowflake(config: Dict[str, str]) -> snowflake.connector.SnowflakeConnection:
    """Conecta a Snowflake."""
    try:
        conn = snowflake.connector.connect(
            account=config['account'],
            user=config['user'],
            password=config['password'],
            warehouse=config['warehouse'],
            role=config['role'],
            database=config['database'],
        )
        logging.info('Conectado a Snowflake (account=%s, db=%s)', config['account'], config['database'])
        return conn
    except Exception as e:
        logging.error('Fallo al conectar a Snowflake: %s', e)
        raise


def fetch_catalogo_clientes(conn: snowflake.connector.SnowflakeConnection, schema: str) -> pd.DataFrame:
    """Trae CATALOGO_CLIENTES desde el esquema del país."""
    # Detectar columnas reales en la tabla usando INFORMATION_SCHEMA
    try:
        cols = get_table_columns(conn, schema, 'CATALOGO_CLIENTES')
    except Exception as e:
        logging.exception('No se pudieron obtener columnas de CATALOGO_CLIENTES (%s): %s', schema, e)
        cols = []

    # Preferencia explícita según tu comentario: 'Cod. Cliente'
    cand_client = ['cod. cliente', 'cod_cliente', 'codcliente', 'cod.', 'cod', 'cod cliente', 'cod_cliente', 'cod. cliente']
    cand_code = ['codigo cliente', 'codigo_cliente', 'codigo', 'client_code']
    cand_name = ['razon', 'razon social', 'nombre', 'client_name']

    def pick(col_candidates):
        for c in cols:
            lc = c.lower().strip()
            for cand in col_candidates:
                if lc == cand or lc.replace(' ', '_') == cand.replace(' ', '_') or cand in lc:
                    return c
        return None

    client_col = pick(cand_client)
    code_col = pick(cand_code)
    name_col = pick(cand_name)

    if client_col is None:
        logging.error('No se encontró columna de cliente en CATALOGO_CLIENTES (%s). Columnas detectadas: %s', schema, cols)
        return pd.DataFrame()

    # Construir SELECT seguro
    select_cols = [f'"{client_col}" AS "client_id"']
    if code_col:
        select_cols.append(f'"{code_col}" AS "client_code"')
    if name_col:
        select_cols.append(f'"{name_col}" AS "client_name"')

    select_sql = ', '.join(select_cols)
    query = f'SELECT DISTINCT {select_sql} FROM {config_schema_ref(conn)}{schema}.CATALOGO_CLIENTES WHERE "{client_col}" IS NOT NULL'
    try:
        df = pd.read_sql(query, conn)
        logging.info('CATALOGO_CLIENTES (%s): %d registros', schema, len(df))
        return df
    except Exception as e:
        logging.error('Fallo al ejecutar consulta CATALOGO_CLIENTES (%s): %s', schema, e)
        return pd.DataFrame()


def fetch_facturacion_por_mes(conn: snowflake.connector.SnowflakeConnection, schema: str) -> pd.DataFrame:
    """Trae FACTURACION agrupada por mes y cliente."""
    # Detectar columnas en FACTURACION
    try:
        cols = get_table_columns(conn, schema, 'FACTURACION')
    except Exception as e:
        logging.exception('No se pudieron obtener columnas de FACTURACION (%s): %s', schema, e)
        cols = []

    # Preferencias explícitas: 'Numero Cliente' y 'Fecha Documento', 'Precio Total Func'
    cand_client = ['numero cliente', 'numero_cliente', 'numero', 'client_id']
    cand_date = ['fecha documento', 'fecha_documento', 'fecha', 'date']
    cand_amount = ['precio total func', 'precio_total_func', 'precio_total', 'total', 'monto', 'importe']

    def pick_col(candidates):
        for c in cols:
            lc = c.lower().strip()
            for cand in candidates:
                if lc == cand or cand in lc or lc.replace(' ', '_') == cand.replace(' ', '_'):
                    return c
        return None

    # attempt to prefer exact known names first
    def find_preferred(cols, preferred):
        for p in preferred:
            for c in cols:
                if c.lower().strip() == p.lower().strip():
                    return c
        return None

    client_col = find_preferred(cols, ['Numero Cliente', 'NUMERO CLIENTE', 'numero cliente']) or pick_col(cand_client)
    date_col = find_preferred(cols, ['Fecha Documento', 'FECHA DOCUMENTO', 'fecha documento']) or pick_col(cand_date)
    amount_col = find_preferred(cols, ['Precio Total Func', 'PRECIO TOTAL FUNC', 'precio total func']) or pick_col(cand_amount)

    if client_col is None or date_col is None or amount_col is None:
        logging.error('No se detectaron columnas necesarias en FACTURACION (%s). Detectadas: %s', schema, cols)
        return pd.DataFrame()

    query = (
        f"SELECT \"{client_col}\" AS \"client_id\", "
        f"DATE_TRUNC('MONTH', TO_DATE(\"{date_col}\")) AS \"month\", "
        f"SUM(TO_NUMBER(\"{amount_col}\")) AS \"total_amount\", COUNT(*) AS \"doc_count\" "
        f"FROM {config_schema_ref(conn)}{schema}.FACTURACION "
        f"WHERE \"{client_col}\" IS NOT NULL AND \"{date_col}\" IS NOT NULL AND TO_NUMBER(\"{amount_col}\") > 0 "
        f"GROUP BY \"{client_col}\", DATE_TRUNC('MONTH', TO_DATE(\"{date_col}\")) "
        f"ORDER BY \"month\" DESC"
    )
    try:
        df = pd.read_sql(query, conn)
        logging.info('FACTURACION (%s): %d registros (cliente-mes)', schema, len(df))
        return df
    except Exception as e:
        logging.error('Fallo al ejecutar consulta FACTURACION (%s): %s', schema, e)
        return pd.DataFrame()


def get_table_columns(conn: snowflake.connector.SnowflakeConnection, schema: str, table: str) -> List[str]:
    """Devuelve la lista de columnas (names) de una tabla usando INFORMATION_SCHEMA."""
    # Snowflake almacena nombres en mayúsculas por defecto
    db = conn.database if hasattr(conn, 'database') and conn.database else os.getenv('SNOWFLAKE_DATABASE', 'DEV_LND')
    schema_up = schema.upper().lstrip('"').rstrip('"')
    table_up = table.upper()
    sql = (
        f"SELECT column_name FROM {db}.information_schema.columns "
        f"WHERE table_schema = '{schema_up}' AND table_name = '{table_up}' ORDER BY ordinal_position"
    )
    try:
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        cols = [r[0] for r in rows]
        cur.close()
        return cols
    except Exception as e:
        logging.exception('Error consultando information_schema: %s', e)
        return []


def config_schema_ref(conn: snowflake.connector.SnowflakeConnection) -> str:
    """Auxiliar: devuelve referencia al database. Puede necesitar ser vacío si ya se incluye en la consulta."""
    # normalmente ya pasamos database explícito en la consulta, pero mantener la compatibilidad
    db = os.getenv('SNOWFLAKE_DATABASE', 'DEV_LND')
    return f'{db}.'


def analyze_by_country(conn: snowflake.connector.SnowflakeConnection, pais: str, schema: str) -> pd.DataFrame:
    """Analiza clientes existentes vs no existentes que compraron cada mes."""
    logging.info('\n=== Analizando %s (%s) ===', pais, schema)

    # Traer catálogo
    catalogo = fetch_catalogo_clientes(conn, schema)
    if catalogo.empty:
        logging.warning('Catálogo vacío para %s', pais)
        return pd.DataFrame()

    # Traer facturación por mes
    facturacion = fetch_facturacion_por_mes(conn, schema)
    if facturacion.empty:
        logging.warning('Facturación vacía para %s', pais)
        return pd.DataFrame()

    # Convertir client_id a string para comparación
    catalogo_ids = set(catalogo['client_id'].astype(str).str.strip())
    logging.info('Clientes únicos en catálogo: %d', len(catalogo_ids))

    # Determinar primer mes de compra por cliente (first purchase)
    first_purchase = (
        facturacion.groupby('client_id')['month']
        .min()
        .reset_index()
        .rename(columns={'month': 'first_month'})
    )
    # Marcar si el cliente está en el catálogo
    first_purchase['in_catalog'] = first_purchase['client_id'].astype(str).str.strip().isin(catalogo_ids)

    # Contar nuevos clientes por mes (primer compra)
    nuevos_total = first_purchase.groupby('first_month').size().to_dict()
    nuevos_catalogo = first_purchase[first_purchase['in_catalog']].groupby('first_month').size().to_dict()
    nuevos_no_catalogo = first_purchase[~first_purchase['in_catalog']].groupby('first_month').size().to_dict()
    
    logging.info('Clientes nuevos detectados: %d', len(first_purchase))

    # Crear columna de existencia en catálogo
    facturacion['in_catalog'] = facturacion['client_id'].astype(str).str.strip().isin(catalogo_ids)

    # Agrupar por mes y estado (in_catalog)
    resumen_mes = facturacion.groupby(['month', 'in_catalog']).agg({
        'client_id': 'nunique',  # cantidad de clientes únicos
        'total_amount': 'sum',   # suma de facturación
        'doc_count': 'sum'        # cantidad de documentos
    }).reset_index()

    resumen_mes.columns = ['mes', 'en_catalogo', 'cantidad_clientes', 'facturacion_total', 'documentos']

    # Pivotar para claridad (en_catalogo: True/False)
    pivot = resumen_mes.pivot_table(
        index='mes',
        columns='en_catalogo',
        values=['cantidad_clientes', 'facturacion_total'],
        aggfunc='first'
    )

    # Asegurar que ambas combinaciones (False/True) existan para cada métrica
    for metric in ['cantidad_clientes', 'facturacion_total']:
        for flag in [False, True]:
            if (metric, flag) not in pivot.columns:
                pivot[(metric, flag)] = 0

    # Orden consistente de columnas
    pivot = pivot.sort_index(axis=1, level=[0, 1])

    # Construir DataFrame plano con nombres claros
    df_flat = pd.DataFrame({
        'mes': pivot.index,
        'clientes_no_en_catalogo': pivot[('cantidad_clientes', False)].astype(int).values,
        'clientes_en_catalogo': pivot[('cantidad_clientes', True)].astype(int).values,
        'facturacion_no_en_catalogo': pivot[('facturacion_total', False)].astype(float).values,
        'facturacion_en_catalogo': pivot[('facturacion_total', True)].astype(float).values,
    }).reset_index(drop=True)

    # Añadir país y ordenar por mes descendente
    df_flat.insert(0, 'pais', pais)
    df_flat = df_flat.sort_values('mes', ascending=False).reset_index(drop=True)

    # Añadir columnas de nuevos clientes (primer compra) al resultado final
    df_flat['nuevos_clientes'] = df_flat['mes'].map(nuevos_total).fillna(0).astype(int)
    df_flat['nuevos_clientes_en_catalogo'] = df_flat['mes'].map(nuevos_catalogo).fillna(0).astype(int)
    df_flat['nuevos_clientes_no_en_catalogo'] = df_flat['mes'].map(nuevos_no_catalogo).fillna(0).astype(int)

    logging.info('Resumen para %s: %d meses', pais, len(df_flat))
    return df_flat


def main(verbose: bool = False):
    """Ejecuta análisis para todos los ERPs."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format=LOG_FORMAT)

    try:
        # Cargar config
        config = load_env_config()

        # Conectar a Snowflake
        conn = connect_snowflake(config)

        # Analizar cada país
        all_results = []
        for pais, schema in PAISES.items():
            try:
                resumen = analyze_by_country(conn, pais, schema)
                if not resumen.empty:
                    all_results.append(resumen)
                    logging.info('✓ %s completado', pais)
            except Exception as e:
                logging.exception('Error procesando %s: %s', pais, e)

        # Combinar resultados
        if all_results:
            df_final = pd.concat(all_results, ignore_index=True)

            # Guardar CSV
            timestamp = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
            output_file = f'analisis_clientes_erp_{timestamp}.csv'
            df_final.to_csv(output_file, index=False, encoding='utf-8')
            logging.info('\n✓ Análisis guardado en: %s', output_file)

            # Generar y guardar resumen ejecutivo
            resumen_file = f'resumen_clientes_erp_{timestamp}.txt'
            with open(resumen_file, 'w', encoding='utf-8') as f:
                f.write('=' * 80 + '\n')
                f.write('RESUMEN EJECUTIVO - ANÁLISIS CLIENTES ERP\n')
                f.write('=' * 80 + '\n')
                f.write(f'Fecha de generación: {datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")}\n')
                f.write(f'Archivo de datos: {output_file}\n')
                f.write('=' * 80 + '\n\n')

                for pais in PAISES.keys():
                    df_pais = df_final[df_final['pais'] == pais]
                    if not df_pais.empty:
                        total_clientes_catalogo = df_pais['clientes_en_catalogo'].sum()
                        total_clientes_no_catalogo = df_pais['clientes_no_en_catalogo'].sum()
                        facturacion_catalogo = df_pais['facturacion_en_catalogo'].sum()
                        facturacion_no_catalogo = df_pais['facturacion_no_en_catalogo'].sum()
                        total_nuevos = df_pais['nuevos_clientes'].sum()
                        total_nuevos_catalogo = df_pais['nuevos_clientes_en_catalogo'].sum()
                        total_nuevos_no_catalogo = df_pais['nuevos_clientes_no_en_catalogo'].sum()

                        f.write(f'{pais}\n')
                        f.write('-' * 80 + '\n')
                        f.write(f'  Clientes en catálogo que compraron: {int(total_clientes_catalogo):,}\n')
                        f.write(f'  Clientes NO en catálogo que compraron: {int(total_clientes_no_catalogo):,}\n')
                        f.write(f'  Facturación (en catálogo): ${facturacion_catalogo:,.2f}\n')
                        f.write(f'  Facturación (no en catálogo): ${facturacion_no_catalogo:,.2f}\n')
                        f.write(f'  Total clientes nuevos (primera compra): {int(total_nuevos):,}\n')
                        f.write(f'    - Nuevos en catálogo: {int(total_nuevos_catalogo):,}\n')
                        f.write(f'    - Nuevos NO en catálogo: {int(total_nuevos_no_catalogo):,}\n')
                        f.write(f'  Meses analizados: {len(df_pais)}\n')
                        f.write('\n')

                f.write('=' * 80 + '\n')
                f.write('TOTALES GENERALES\n')
                f.write('=' * 80 + '\n')
                f.write(f'  Total registros: {len(df_final):,}\n')
                f.write(f'  Clientes en catálogo (todos los países): {int(df_final["clientes_en_catalogo"].sum()):,}\n')
                f.write(f'  Clientes NO en catálogo (todos los países): {int(df_final["clientes_no_en_catalogo"].sum()):,}\n')
                f.write(f'  Facturación total (en catálogo): ${df_final["facturacion_en_catalogo"].sum():,.2f}\n')
                f.write(f'  Facturación total (no en catálogo): ${df_final["facturacion_no_en_catalogo"].sum():,.2f}\n')
                f.write(f'  Clientes nuevos totales: {int(df_final["nuevos_clientes"].sum()):,}\n')
                f.write('=' * 80 + '\n')

            logging.info('✓ Resumen guardado en: %s', resumen_file)

            # Imprimir resumen por país en consola
            logging.info('\n=== RESUMEN FINAL ===')
            for pais in PAISES.keys():
                df_pais = df_final[df_final['pais'] == pais]
                if not df_pais.empty:
                    total_clientes_catalogo = df_pais['clientes_en_catalogo'].sum()
                    total_clientes_no_catalogo = df_pais['clientes_no_en_catalogo'].sum()
                    facturacion_catalogo = df_pais['facturacion_en_catalogo'].sum()
                    facturacion_no_catalogo = df_pais['facturacion_no_en_catalogo'].sum()

                    logging.info('%s:', pais)
                    logging.info('  Clientes en catálogo que compraron: %d', int(total_clientes_catalogo))
                    logging.info('  Clientes NO en catálogo que compraron: %d', int(total_clientes_no_catalogo))
                    logging.info('  Facturación (en catálogo): %.2f', facturacion_catalogo)
                    logging.info('  Facturación (no en catálogo): %.2f', facturacion_no_catalogo)
        else:
            logging.error('No se obtuvieron resultados para ningún país')

        conn.close()
        logging.info('\nConexión cerrada.')

    except Exception as e:
        logging.exception('Fallo general: %s', e)


def parse_args():
    p = argparse.ArgumentParser(description='Analiza clientes que compraron vs. catálogo por ERP y país')
    p.add_argument('--verbose', '-v', action='store_true', help='Modo verbose (logging DEBUG)')
    return p.parse_args()


if __name__ == '__main__':
    args = parse_args()
    main(verbose=args.verbose)
