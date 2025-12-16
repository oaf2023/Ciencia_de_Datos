"""Script base para calcular métricas de negocio y exportarlas a CSV.

Genera una tabla por país con las principales métricas y las fórmulas aplicadas.
Uso:
    python calcular_metricas.py --clientes back/catalogo_clientes_peru_enriquecido.csv --facturacion back/facturacion_colombia.csv --output metricas_pais.csv --year 2024
"""
from __future__ import annotations
import argparse
import pandas as pd
from pathlib import Path
from typing import Dict

CLIENT_ID_COLS = ['Cod. Cliente','Cod. cliente','Cliente','ID','Numero Cliente']
COUNTRY_COLS = ['País','Pais']
CITY_COL = 'Ciudad'
STATE_COL = 'Estado'
AMOUNT_COL_CANDIDATES = ['Precio Total Func','Total','Importe','Monto','Amount','Valor','TOTAL']
DATE_COL_CANDIDATES = ['Fecha Documento','Fecha','Date','FechaFactura','FECHA','Año','Ano','Year']


def detect_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    for c in candidates:
        if c in df.columns:
            return c
    # normalizado
    lowmap = {c.lower().replace(' ', '').replace('.', '').replace('_',''): c for c in df.columns}
    for c in candidates:
        key = c.lower().replace(' ', '').replace('.', '').replace('_','')
        if key in lowmap:
            return lowmap[key]
    return None


def load_billing(path: str) -> pd.DataFrame:
    sample = pd.read_csv(path, nrows=150, low_memory=False)
    client_col = detect_col(sample, CLIENT_ID_COLS)
    amount_col = detect_col(sample, AMOUNT_COL_CANDIDATES)
    date_col = detect_col(sample, DATE_COL_CANDIDATES)
    usecols = [c for c in [client_col, amount_col, date_col] if c]
    all_rows = []
    for chunk in pd.read_csv(path, usecols=usecols if usecols else None, chunksize=200_000, low_memory=False):
        if client_col and client_col in chunk.columns:
            chunk.rename(columns={client_col:'client'}, inplace=True)
        else:
            chunk['client'] = 'N/A'
        if amount_col and amount_col in chunk.columns:
            chunk.rename(columns={amount_col:'amount'}, inplace=True)
            chunk['amount'] = pd.to_numeric(chunk['amount'], errors='coerce').fillna(0.0)
        else:
            chunk['amount'] = 0.0
        if date_col and date_col in chunk.columns:
            chunk.rename(columns={date_col:'date'}, inplace=True)
            year_series = pd.to_datetime(chunk['date'], errors='coerce').dt.year
            year_series = year_series.fillna(pd.to_numeric(chunk['date'], errors='coerce'))
            chunk['year'] = year_series.fillna(0).astype(int)
        else:
            chunk['year'] = 0
        all_rows.append(chunk[['client','year','amount']])
    return pd.concat(all_rows, ignore_index=True) if all_rows else pd.DataFrame(columns=['client','year','amount'])


def aggregate_billing(df_billing: pd.DataFrame) -> Dict[str, Dict[int,float]]:
    agg: Dict[str, Dict[int,float]] = {}
    if df_billing.empty:
        return agg
    gp = df_billing.groupby(['client','year'], dropna=False)['amount'].sum()
    for (client, year), val in gp.items():
        client = str(client).strip()
        year = int(year)
        agg.setdefault(client, {})[year] = float(val)
    return agg


def calcular_metricas(clientes_csv: str, fact_csv: str, output_csv: str, year_focus: int | None):
    df_clients = pd.read_csv(clientes_csv, low_memory=False)
    df_billing = load_billing(fact_csv)
    bill_map = aggregate_billing(df_billing)

    country_col = detect_col(df_clients, COUNTRY_COLS)
    client_col = detect_col(df_clients, CLIENT_ID_COLS)
    if not country_col or not client_col:
        raise ValueError('No se detectaron columnas País/Pais y/o Cod. Cliente en el CSV de clientes.')

    rows = []
    for country, sub in df_clients.groupby(country_col):
        if pd.isna(country) or str(country).strip()=='' :
            continue
        total_clients = len(sub)
        inactive_mask = (sub.get('Inactivo','No').astype(str).str.lower()=='si') | (sub.get('Suspendido','No').astype(str).str.lower()=='si')
        active_clients = total_clients - inactive_mask.sum()
        pop = sub['Country_Poblacion'].dropna().iloc[0] if 'Country_Poblacion' in sub.columns and sub['Country_Poblacion'].notna().any() else None
        gdp = sub['Country_GDP'].dropna().iloc[0] if 'Country_GDP' in sub.columns and sub['Country_GDP'].notna().any() else None
        gdp_year = sub['Country_GDP_Year'].dropna().iloc[0] if 'Country_GDP_Year' in sub.columns and sub['Country_GDP_Year'].notna().any() else None

        revenue_total = 0.0
        revenue_focus_year = 0.0
        client_revenues = []
        for cid in sub[client_col].astype(str):
            revs = bill_map.get(str(cid).strip())
            if revs:
                total_cid = sum(revs.values())
                revenue_total += total_cid
                if year_focus:
                    revenue_focus_year += revs.get(year_focus, 0.0)
                client_revenues.append(total_cid)
        client_revenues_sorted = sorted(client_revenues, reverse=True)
        top5 = sum(client_revenues_sorted[:5]) if client_revenues_sorted else 0.0
        top10 = sum(client_revenues_sorted[:10]) if client_revenues_sorted else 0.0
        conc_top5 = top5 / revenue_total * 100 if revenue_total > 0 else 0
        conc_top10 = top10 / revenue_total * 100 if revenue_total > 0 else 0

        estado_series = sub['Estado_Geocodificacion'].astype(str) if 'Estado_Geocodificacion' in sub.columns else pd.Series([''] * len(sub), index=sub.index)
        exito = (estado_series == 'EXITO').sum()
        parcial = (estado_series == 'PARCIAL').sum()
        no_encontrada = (estado_series.isin(['NO_ENCONTRADA','NO_DIRECCION'])).sum()
        geo_rate = exito / total_clients * 100 if total_clients>0 else 0

        sin_dir_mask = sub[CITY_COL].isna() & sub[STATE_COL].isna() if CITY_COL in sub.columns and STATE_COL in sub.columns else pd.Series([False]*len(sub))
        ingreso_sin_dir = 0.0
        for cid in sub.loc[sin_dir_mask, client_col].astype(str):
            revs = bill_map.get(str(cid).strip())
            if revs:
                ingreso_sin_dir += sum(revs.values())
        pct_ingreso_sin_dir = ingreso_sin_dir / revenue_total * 100 if revenue_total>0 else 0

        churn_count = 0
        if year_focus:
            prev_year = year_focus - 1
            for cid in sub[client_col].astype(str):
                revs = bill_map.get(str(cid).strip(), {})
                if revs.get(prev_year,0) > 0 and revs.get(year_focus,0) == 0:
                    churn_count += 1

        penetracion_millon = (active_clients / pop * 1_000_000) if pop and pop>0 else None
        ingresos_normalizados = (revenue_total / gdp) if gdp and gdp>0 else None
        oportunidad_score = None
        if pop and gdp and pop>0 and gdp>0:
            penetracion_raw = active_clients / pop
            oportunidad_score = ( (1 - penetracion_raw) * 0.6 + (gdp / 1_000_000_000_000) * 0.4 )

        rows.append({
            'País': country,
            'Clientes Totales': int(total_clients),
            'Clientes Activos': int(active_clients),
            'Facturación Total': float(revenue_total),
            f'Facturación {year_focus}' if year_focus else 'Facturación Año Seleccionado': float(revenue_focus_year) if year_focus else None,
            'Top5 %': float(conc_top5),
            'Top10 %': float(conc_top10),
            '% Geocodificación Éxito': float(geo_rate),
            '% Ingreso sin dirección': float(pct_ingreso_sin_dir),
            'Churn (prev->focus)': int(churn_count),
            'Población País': float(pop) if pop else None,
            'GDP País': float(gdp) if gdp else None,
            'GDP Año': gdp_year,
            'Penetración Activos / millón': float(penetracion_millon) if penetracion_millon else None,
            'Ingresos / GDP': float(ingresos_normalizados) if ingresos_normalizados else None,
            'Score Oportunidad': float(oportunidad_score) if oportunidad_score else None,
        })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(output_csv, index=False)
    print(f"Métricas exportadas: {output_csv} ({len(out_df)} filas)")


def parse_args():
    ap = argparse.ArgumentParser(description='Calcula métricas de negocio por país y exporta CSV')
    ap.add_argument('--clientes', required=True, help='CSV clientes enriquecidos')
    ap.add_argument('--facturacion', required=True, help='CSV facturación')
    ap.add_argument('--output', default='metricas_pais.csv', help='CSV de salida')
    ap.add_argument('--year', type=int, help='Año foco para métricas con periodo')
    return ap.parse_args()


if __name__ == '__main__':
    args = parse_args()
    calcular_metricas(args.clientes, args.facturacion, args.output, args.year)
