"""Dashboard interactivo en Streamlit para responder preguntas de negocio.

Métricas principales calculadas:
- Penetración País (clientes activos / población país)
- Ingresos Normalizados (facturación total país / GDP país)
- Concentración Top N (participación facturación top 5 y top 10)
- Calidad Geocodificación (EXITO, PARCIAL, NO_ENCONTRADA)
- % Ingreso clientes sin dirección
- Churn incipiente (clientes con ingresos año anterior y 0 en año seleccionado)
- Score Oportunidad (baja penetración + alto GDP + alta población)

Uso rápido:
    streamlit run dashboard_streamlit.py -- --clientes back/catalogo_clientes_peru_enriquecido.csv --facturacion back/facturacion_colombia.csv

En la interfaz se pueden subir archivos alternativos.
"""
from __future__ import annotations
import argparse
import pandas as pd
import streamlit as st
from pathlib import Path
import json
from typing import Dict, Any, Tuple

# ---------------- Utilidades de carga -----------------
CLIENT_ID_COLS = ['Cod. Cliente','Cod. cliente','Cliente','ID','Numero Cliente']
COUNTRY_COLS = ['País','Pais']
CITY_COL = 'Ciudad'
STATE_COL = 'Estado'
AMOUNT_COL_CANDIDATES = ['Precio Total Func','Total','Importe','Monto','Amount','Valor','TOTAL']
DATE_COL_CANDIDATES = ['Fecha Documento','Fecha','Date','FechaFactura','FECHA','Año','Ano','Year']

@st.cache_data(show_spinner=False)
def load_clients(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    return df

@st.cache_data(show_spinner=False)
def load_billing(path_or_file) -> pd.DataFrame:
    """Carga facturación de forma tolerante a variaciones de encabezado.

    - Acepta ruta o UploadedFile.
    - Normaliza columnas buscando variantes (sin espacios, minúsculas).
    - Si falla usecols, reintenta leyendo todo el archivo.
    """
    # Preparar manejador y reiniciar puntero si es file-like
    file_obj = path_or_file
    try:
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        sample = pd.read_csv(file_obj, nrows=150, low_memory=False)
    except Exception:
        return pd.DataFrame(columns=['client','year','amount'])

    # Normalización de nombres
    original_cols = list(sample.columns)
    norm_map = {c: c.lower().replace(' ', '').replace('.', '').replace('_', '') for c in original_cols}
    inv_norm = {v: k for k, v in norm_map.items()}

    def find_col(candidates):
        # intenta match directo, luego normalizado
        for cand in candidates:
            if cand in original_cols:
                return cand
        for cand in candidates:
            key = cand.lower().replace(' ', '').replace('.', '').replace('_', '')
            if key in inv_norm:
                return inv_norm[key]
        return None

    client_col = find_col(CLIENT_ID_COLS)
    amount_col = find_col(AMOUNT_COL_CANDIDATES)
    date_col = find_col(DATE_COL_CANDIDATES)
    usecols = [c for c in [client_col, amount_col, date_col] if c]

    # Reiniciar puntero para lectura completa
    if hasattr(file_obj, 'seek'):
        file_obj.seek(0)
    else:
        # si era ruta, reutilizamos path
        file_obj = path_or_file

    all_rows = []
    def _process_chunk(chunk: pd.DataFrame):
        if client_col:
            chunk.rename(columns={client_col: 'client'}, inplace=True)
        else:
            chunk['client'] = 'N/A'
        if amount_col:
            chunk.rename(columns={amount_col: 'amount'}, inplace=True)
            chunk['amount'] = pd.to_numeric(chunk['amount'], errors='coerce').fillna(0.0)
        else:
            chunk['amount'] = 0.0
        if date_col and date_col in chunk.columns:
            chunk.rename(columns={date_col: 'date'}, inplace=True)
            year_series = pd.to_datetime(chunk['date'], errors='coerce').dt.year
            year_series = year_series.fillna(pd.to_numeric(chunk['date'], errors='coerce'))
            chunk['year'] = year_series.fillna(0).astype(int)
        else:
            chunk['year'] = 0
        all_rows.append(chunk[['client','year','amount']])

    try:
        for chunk in pd.read_csv(file_obj, usecols=usecols if usecols else None, chunksize=200_000, low_memory=False):
            _process_chunk(chunk)
    except ValueError:
        # fallback: leer todo sin usecols
        if hasattr(path_or_file, 'seek'):
            path_or_file.seek(0)
        full = pd.read_csv(path_or_file, low_memory=False)
        _process_chunk(full)
    except Exception:
        return pd.DataFrame(columns=['client','year','amount'])

    if not all_rows:
        return pd.DataFrame(columns=['client','year','amount'])
    return pd.concat(all_rows, ignore_index=True)

# --------------- Cálculo de métricas -------------------

def detect_client_id(df: pd.DataFrame) -> str | None:
    for c in CLIENT_ID_COLS:
        if c in df.columns:
            return c
    return None

def detect_country_col(df: pd.DataFrame) -> str | None:
    for c in COUNTRY_COLS:
        if c in df.columns:
            return c
    return None

@st.cache_data(show_spinner=False)
def aggregate_billing(df_billing: pd.DataFrame) -> Dict[str, Dict[int,float]]:
    agg: Dict[str, Dict[int,float]] = {}
    if df_billing.empty:
        return agg
    gp = df_billing.groupby(['client','year'], dropna=False)['amount'].sum()
    for (client, year), val in gp.items():
        client = str(client).strip()
        year = int(year)
        if client not in agg:
            agg[client] = {}
        agg[client][year] = float(val)
    return agg

def build_country_metrics(df_clients: pd.DataFrame, billing_map: Dict[str, Dict[int,float]], year_focus: int | None) -> pd.DataFrame:
    country_col = detect_country_col(df_clients)
    client_col = detect_client_id(df_clients)
    if not country_col or not client_col:
        return pd.DataFrame()

    rows = []
    for country, sub in df_clients.groupby(country_col):
        if pd.isna(country) or str(country).strip()=='' :
            continue
        total_clients = len(sub)
        # activos (no suspendidos/inactivos)
        inactive_mask = (sub.get('Inactivo','No').astype(str).str.lower()=='si') | (sub.get('Suspendido','No').astype(str).str.lower()=='si')
        active_clients = total_clients - inactive_mask.sum()
        pop = sub['Country_Poblacion'].dropna().iloc[0] if 'Country_Poblacion' in sub.columns and sub['Country_Poblacion'].notna().any() else None
        gdp = sub['Country_GDP'].dropna().iloc[0] if 'Country_GDP' in sub.columns and sub['Country_GDP'].notna().any() else None
        gdp_year = sub['Country_GDP_Year'].dropna().iloc[0] if 'Country_GDP_Year' in sub.columns and sub['Country_GDP_Year'].notna().any() else None

        # billing
        revenue_total = 0.0
        revenue_focus_year = 0.0
        client_revenues = []
        for cid in sub[client_col].astype(str):
            revs = billing_map.get(str(cid).strip())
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

        # geocodificación
        # Estado geocodificación robusto (puede faltar la columna -> crear serie vacía)
        if 'Estado_Geocodificacion' in sub.columns:
            estado_series = sub['Estado_Geocodificacion'].astype(str)
        else:
            estado_series = pd.Series([''] * len(sub), index=sub.index)
        exito = (estado_series == 'EXITO').sum()
        parcial = (estado_series == 'PARCIAL').sum()
        no_encontrada = (estado_series.isin(['NO_ENCONTRADA','NO_DIRECCION'])).sum()
        geo_rate = exito / total_clients * 100 if total_clients>0 else 0

        # ingreso clientes sin dirección
        sin_dir_mask = sub[CITY_COL].isna() & sub[STATE_COL].isna() if CITY_COL in sub.columns and STATE_COL in sub.columns else pd.Series([False]*len(sub))
        ingreso_sin_dir = 0.0
        for cid in sub.loc[sin_dir_mask, client_col].astype(str):
            revs = billing_map.get(str(cid).strip())
            if revs:
                ingreso_sin_dir += sum(revs.values())
        pct_ingreso_sin_dir = ingreso_sin_dir / revenue_total * 100 if revenue_total>0 else 0

        # churn incipiente: clientes con revenue en año_focus-1 y cero en año_focus
        churn_count = 0
        if year_focus:
            prev_year = year_focus - 1
            for cid in sub[client_col].astype(str):
                revs = billing_map.get(str(cid).strip(), {})
                if revs.get(prev_year,0)>0 and revs.get(year_focus,0)==0:
                    churn_count += 1

        # métricas derivadas
        penetracion = (active_clients / pop * 1_000_000) if pop and pop>0 else None  # clientes activos por millón habitantes
        ingresos_normalizados = (revenue_total / gdp) if gdp and gdp>0 else None
        oportunidad_score = None
        if pop and gdp and pop>0 and gdp>0:
            # score simple: baja penetración (invertir penetracion normalizada) + GDP alto
            penetracion_raw = active_clients / pop if pop else 0
            oportunidad_score = ( (1 - penetracion_raw) * 0.6 + (gdp / 1_000_000_000_000) * 0.4 )  # gdp escalado en trillones

        rows.append({
            'País': country,
            'Clientes Totales': total_clients,
            'Clientes Activos': active_clients,
            'Facturación Total': revenue_total,
            f'Facturación {year_focus}' if year_focus else 'Facturación Año Seleccionado': revenue_focus_year if year_focus else None,
            'Top5 %': conc_top5,
            'Top10 %': conc_top10,
            '% Geocodificación Éxito': geo_rate,
            '% Ingreso sin dirección': pct_ingreso_sin_dir,
            'Churn (prev->focus)': churn_count,
            'Población País': pop,
            'GDP País': gdp,
            'GDP Año': gdp_year,
            'Penetración Activos / millón': penetracion,
            'Ingresos / GDP': ingresos_normalizados,
            'Score Oportunidad': oportunidad_score,
        })
    return pd.DataFrame(rows)

# --------------- Interfaz Streamlit --------------------

def main(clientes_path: str | None, fact_path: str | None):
    st.set_page_config(page_title='Dashboard Clientes', layout='wide')
    st.title('📊 Dashboard de Clientes Enriquecidos')
    st.markdown('Responde preguntas de expansión, concentración, calidad de datos y riesgo.')

    with st.sidebar:
        st.header('⚙ Configuración')
        clientes_input = clientes_path or st.text_input('Ruta CSV clientes', value=str(clientes_path or ''))
        fact_input = fact_path or st.text_input('Ruta CSV facturación', value=str(fact_path or ''))
        st.markdown('O subir archivos:')
        up_clientes = st.file_uploader('Subir CSV clientes', type='csv')
        up_fact = st.file_uploader('Subir CSV facturación', type='csv')
        year_focus = st.number_input('Año foco análisis (opcional)', min_value=0, max_value=2100, value=0, step=1)
        top_n_show = st.slider('Top N mostrar en concentración detallada', 5, 50, 10)
        show_raw = st.checkbox('Mostrar tablas crudas')

    # Carga de datos
    df_clientes = None
    if up_clientes is not None:
        df_clientes = pd.read_csv(up_clientes)
    elif clientes_input and Path(clientes_input).exists():
        df_clientes = load_clients(clientes_input)

    df_billing_long = None
    if up_fact is not None:
        df_billing_long = load_billing(up_fact)
    elif fact_input and Path(fact_input).exists():
        df_billing_long = load_billing(fact_input)

    if df_clientes is None:
        st.warning('Cargar archivo de clientes para comenzar.')
        return

    if df_billing_long is None:
        st.warning('Cargar archivo de facturación para métricas de ingresos.')

    billing_map = aggregate_billing(df_billing_long) if df_billing_long is not None else {}
    year = int(year_focus) if year_focus and year_focus>0 else None

    # Métricas por país
    df_country_metrics = build_country_metrics(df_clientes, billing_map, year)

    if df_country_metrics.empty:
        st.error('No se pudieron construir métricas por país (verificar columnas Paìs/Pais y Cod. Cliente).')
        return

    # Filtros dinámicos
    st.subheader('🌎 Métricas por País')
    selected_countries = st.multiselect('Filtrar países', options=sorted(df_country_metrics['País'].unique()), default=list(df_country_metrics['País'].unique())[:10])
    df_filtered = df_country_metrics[df_country_metrics['País'].isin(selected_countries)] if selected_countries else df_country_metrics.copy()

    # KPIs agregados
    col1, col2, col3, col4, col5 = st.columns(5)
    total_fact_global = df_filtered['Facturación Total'].sum()
    avg_geo = df_filtered['% Geocodificación Éxito'].mean()
    churn_global = df_filtered['Churn (prev->focus)'].sum()
    ingreso_sin_dir_pct = (df_filtered['% Ingreso sin dirección'] * df_filtered['Facturación Total']).sum() / total_fact_global if total_fact_global>0 else 0
    oportunidad_top = df_filtered.sort_values('Score Oportunidad', ascending=False).head(1)

    col1.metric('Facturación Total Selección', f"${total_fact_global:,.2f}")
    col2.metric('Geocodificación Éxito Promedio', f"{avg_geo:,.1f}%")
    col3.metric('Churn Incipiente', f"{int(churn_global)} clientes")
    col4.metric('% Ingreso sin Dirección (ponderado)', f"{ingreso_sin_dir_pct:,.2f}%")
    if not oportunidad_top.empty and pd.notna(oportunidad_top.iloc[0]['Score Oportunidad']):
        col5.metric('País Mayor Oportunidad', oportunidad_top.iloc[0]['País'])

    st.dataframe(df_filtered.sort_values('Facturación Total', ascending=False), use_container_width=True)

    # Concentración detallada
    st.subheader('🔍 Concentración de Facturación')
    conc_chart = df_filtered[['País','Top5 %','Top10 %']].set_index('País')
    st.bar_chart(conc_chart)

    # Scatter Oportunidad vs Penetración
    st.subheader('🚀 Oportunidad vs Penetración')
    scatter_df = df_filtered.dropna(subset=['Score Oportunidad','Penetración Activos / millón'])
    if not scatter_df.empty:
        st.scatter_chart(scatter_df, x='Penetración Activos / millón', y='Score Oportunidad', color='País')
    else:
        st.info('No hay suficientes datos para scatter (verificar población y GDP).')

    # Tabla ordenada por Score Oportunidad
    st.subheader('🏁 Ranking Oportunidad')
    st.dataframe(df_filtered.sort_values('Score Oportunidad', ascending=False)[['País','Score Oportunidad','Penetración Activos / millón','Ingresos / GDP','Facturación Total']], use_container_width=True)

    # Calidad de datos
    st.subheader('🧪 Calidad de Datos / Geocodificación')
    geo_df = df_filtered[['País','% Geocodificación Éxito','% Ingreso sin dirección']].set_index('País')
    st.line_chart(geo_df)

    # Churn detalle
    if year:
        st.subheader('⚠ Churn Incipiente (prev->focus)')
        churn_list = []
        client_col = detect_client_id(df_clientes)
        country_col = detect_country_col(df_clientes)
        prev_year = year - 1
        for _, row in df_clientes.iterrows():
            cid = str(row.get(client_col))
            ctry = row.get(country_col)
            revs = billing_map.get(cid, {})
            if revs.get(prev_year,0) > 0 and revs.get(year,0) == 0:
                churn_list.append({'Cliente': cid, 'País': ctry, f'Rev {prev_year}': revs.get(prev_year,0)})
        if churn_list:
            st.dataframe(pd.DataFrame(churn_list).sort_values(f'Rev {prev_year}', ascending=False).head(top_n_show), use_container_width=True)
        else:
            st.info('No se detectó churn incipiente según criterio (revenue prev>0 y focus=0).')

    if show_raw:
        st.subheader('📂 Datos Crudos Clientes (primeras 200 filas)')
        st.dataframe(df_clientes.head(200), use_container_width=True)
        if df_billing_long is not None:
            st.subheader('📂 Facturación Normalizada (primeras 200 filas)')
            st.dataframe(df_billing_long.head(200), use_container_width=True)

    st.caption('Generado dinámicamente. Ajustar parámetros en la barra lateral para refinar análisis.')

# --------------- CLI para ejecución local --------------

def parse_args():
    ap = argparse.ArgumentParser(description='Dashboard Streamlit para análisis de clientes enriquecidos')
    ap.add_argument('--clientes', help='Ruta CSV clientes enriquecidos')
    ap.add_argument('--facturacion', help='Ruta CSV facturación')
    return ap.parse_args()

if __name__ == '__main__':
    # El script se ejecuta vía: streamlit run dashboard_streamlit.py -- --clientes archivo.csv --facturacion fact.csv
    args = parse_args()
    main(args.clientes, args.facturacion)
