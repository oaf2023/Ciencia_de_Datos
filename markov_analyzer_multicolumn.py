#!/usr/bin/env python
# -*- coding: utf-8 -*-

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import networkx as nx
from scipy.sparse import csr_matrix
from datetime import datetime, timedelta
import io

# ========================================================================
# CONFIGURACIÓN DE STREAMLIT
# ========================================================================

st.set_page_config(page_title="Markov Chain Analyzer", layout="wide")
st.title("🔗 Analizador de Cadenas de Markov")

# Ocultar menu de Streamlit
hide_menu_style = """
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
"""
st.markdown(hide_menu_style, unsafe_allow_html=True)

# ========================================================================
# FUNCIÓN: BUILD MARKOV CHAIN (OPTIMIZADA CON SPARSE)
# ========================================================================

def build_markov_chain(seq, sparse_option="full_sparse", top_n=None):
    """Construye la matriz de transición de una cadena de Markov."""
    
    seq = seq.dropna().astype(str)
    
    if len(seq) < 2:
        return None
    
    # Crear secuencia de transiciones
    transitions = list(zip(seq.iloc[:-1], seq.iloc[1:]))
    
    # Estados únicos
    states = list(dict.fromkeys([t[0] for t in transitions] + [t[1] for t in transitions]))
    states = sorted(set(states))
    state_to_idx = {state: idx for idx, state in enumerate(states)}
    n_states = len(states)
    
    if n_states > 100000 and sparse_option != "full_sparse":
        st.warning(f"⚠️ {n_states} estados detectados. Usando sparse completo.")
        sparse_option = "full_sparse"
    
    # Contar transiciones
    if sparse_option == "top_n":
        assert top_n, "top_n requerido para esta opción"
        transition_counts = {}
        for src, dst in transitions:
            transition_counts[(state_to_idx[src], state_to_idx[dst])] = \
                transition_counts.get((state_to_idx[src], state_to_idx[dst]), 0) + 1
        
        top_transitions = sorted(transition_counts.items(), key=lambda x: x[1], reverse=True)[:top_n]
        rows, cols, data = [], [], []
        for (i, j), count in top_transitions:
            rows.append(i)
            cols.append(j)
            data.append(count)
    elif sparse_option == "grouping":
        transition_counts = {}
        for src, dst in transitions:
            key = (state_to_idx[src], state_to_idx[dst])
            transition_counts[key] = transition_counts.get(key, 0) + 1
        
        rows = [k[0] for k in transition_counts.keys()]
        cols = [k[1] for k in transition_counts.keys()]
        data = list(transition_counts.values())
    else:  # full_sparse (default)
        transition_counts = {}
        for src, dst in transitions:
            key = (state_to_idx[src], state_to_idx[dst])
            transition_counts[key] = transition_counts.get(key, 0) + 1
        
        rows = [k[0] for k in transition_counts.keys()]
        cols = [k[1] for k in transition_counts.keys()]
        data = list(transition_counts.values())
    
    # Crear matriz dispersa
    P_sparse = csr_matrix((data, (rows, cols)), shape=(n_states, n_states), dtype=float)
    
    # Normalizar filas (cada fila suma a 1)
    row_sums = np.array(P_sparse.sum(axis=1)).flatten()
    row_sums[row_sums == 0] = 1
    P_sparse = P_sparse.multiply(1.0 / row_sums[:, np.newaxis])
    
    # Calcular distribución estacionaria (power iteration)
    pi = np.ones(n_states) / n_states
    for _ in range(100):
        pi = P_sparse.T @ pi
        pi = pi / np.sum(pi)
    
    # Calcular entropía
    entropy = -np.sum(pi[pi > 0] * np.log2(pi[pi > 0] + 1e-10))
    
    return {
        'column': 'N/A',
        'n_states': n_states,
        'states': states,
        'state_to_idx': state_to_idx,
        'P_sparse': P_sparse,
        'stationary': pi,
        'entropy': entropy,
        'n_transitions': len(seq) - 1,
        'series_length': len(seq)
    }

# ========================================================================
# FUNCIÓN: MOSTRAR ANÁLISIS INDIVIDUAL (REUTILIZABLE)
# ========================================================================

def display_markov_analysis(markov_data, col_name, key_suffix=""):
    """Mostrar análisis completo de Markov para una columna."""
    
    # ESTADÍSTICAS BÁSICAS
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Estados únicos", markov_data['n_states'])
    with col2:
        st.metric("Transiciones", markov_data['n_transitions'])
    with col3:
        st.metric("Entropía (bits)", f"{markov_data['entropy']:.4f}")
    with col4:
        st.metric("Longitud serie", markov_data['series_length'])
    
    st.markdown("---")
    
    # DISTRIBUCIÓN ESTACIONARIA
    st.subheader("📈 Distribución Estacionaria (π)")
    with st.expander("ℹ️ **¿Qué es la distribución estacionaria?**"):
        st.markdown("""
        La **distribución estacionaria π** es el estado límite de la cadena.
        - **Definición:** π*P = π
        - **Interpretación:** A largo plazo, probabilidad de estar en cada estado
        - **Independencia:** No depende del estado inicial
        """)
    
    pi_series = pd.Series(markov_data['stationary'], index=markov_data['states'])
    pi_top = pi_series.nlargest(10)
    
    fig, ax = plt.subplots(figsize=(12, 5))
    pi_top.plot(kind='barh', ax=ax, color='steelblue')
    ax.set_xlabel("Probabilidad")
    ax.set_title(f"Top 10 Estados Más Probables (π) - {col_name}")
    ax.grid(alpha=0.3, axis='x')
    st.pyplot(fig)
    plt.close()
    
    with st.expander("📋 Ver distribución completa"):
        st.dataframe(pi_series.sort_values(ascending=False), use_container_width=True)
    
    # MATRIZ DE TRANSICIÓN
    st.subheader("🔗 Matriz de Transición (P) - Muestra")
    with st.expander("ℹ️ **¿Qué es la matriz de transición?**"):
        st.markdown("""
        P[i,j] = Probabilidad de ir del estado i al estado j en 1 paso.
        - Cada fila suma a ~1.0 (propiedad estocástica)
        - Elementos = 0 significan transiciones imposibles
        """)
    
    top_states_idx = np.argsort(markov_data['stationary'])[-15:]
    top_states_sorted = sorted(top_states_idx)
    top_states_names = [markov_data['states'][i] for i in top_states_sorted]
    
    P_sample_data = []
    for i in top_states_sorted:
        row_data = []
        for j in top_states_sorted:
            val = markov_data['P_sparse'].getrow(i).getcol(j).data
            row_data.append(val[0] if len(val) > 0 else 0.0)
        P_sample_data.append(row_data)
    
    P_sample = pd.DataFrame(P_sample_data, index=top_states_names, columns=top_states_names)
    
    fig, ax = plt.subplots(figsize=(10, 8))
    im = ax.imshow(P_sample.values, cmap='YlOrRd', aspect='auto')
    ax.set_xticks(range(len(top_states_names)))
    ax.set_yticks(range(len(top_states_names)))
    ax.set_xticklabels(top_states_names, rotation=45, ha='right')
    ax.set_yticklabels(top_states_names)
    ax.set_title(f"Matriz P (Top 15 estados) - {col_name}")
    plt.colorbar(im, ax=ax, label='Probabilidad')
    st.pyplot(fig)
    plt.close()
    
    # GRAFO (OPTIMIZADO)
    st.subheader("🕸️ Grafo de Transiciones (Top 20 estados)")
    with st.expander("ℹ️ **Cómo interpretar el grafo**"):
        st.markdown("""
        - **Nodos:** Estados (mostrando solo top 20 por performance)
        - **Aristas:** Transiciones (grosor = probabilidad)
        - **Ciclos:** Loops (vuelve al mismo estado)
        - **Hubs:** Estados "centrales" (muchas conexiones)
        """)
    
    # Seleccionar solo top-20 estados por entropía
    top_20_idx = np.argsort(markov_data['stationary'])[-20:]
    top_20_states = set([markov_data['states'][i] for i in top_20_idx])
    
    G = nx.DiGraph()
    for state in top_20_states:
        G.add_node(state)
    
    for i in top_20_idx:
        row = markov_data['P_sparse'].getrow(i)
        neighbors = row.nonzero()[1]
        for col_idx, j in enumerate(neighbors):
            if j in top_20_idx:
                prob = row.data[col_idx]
                if prob > 0.01:
                    G.add_edge(markov_data['states'][i], markov_data['states'][j], weight=prob)
    
    if len(G.edges()) == 0:
        st.warning("⚠️ No hay suficientes transiciones para mostrar el grafo")
    else:
        fig, ax = plt.subplots(figsize=(12, 8))
        # Usar circular layout (más rápido que spring_layout)
        if len(G.nodes()) > 15:
            pos = nx.circular_layout(G)
        else:
            pos = nx.spring_layout(G, k=1, iterations=20, seed=42)
        
        node_sizes = [markov_data['stationary'][markov_data['state_to_idx'][node]] * 3000 for node in G.nodes()]
        nx.draw_networkx_nodes(G, pos, node_size=node_sizes, node_color='lightblue', ax=ax)
        edges = G.edges()
        weights = [G[u][v]['weight'] for u, v in edges]
        nx.draw_networkx_edges(G, pos, width=[w*2 for w in weights], edge_color='gray', alpha=0.6, ax=ax,
                              arrowsize=15, arrowstyle='->', connectionstyle='arc3,rad=0.1')
        nx.draw_networkx_labels(G, pos, font_size=7, font_weight='bold', ax=ax)
        ax.set_title(f"Grafo de Transiciones (Top 20) - {col_name}")
        ax.axis('off')
        st.pyplot(fig)
        plt.close()
    
    # SIMULACIONES
    st.subheader("🎲 Simulaciones de Trayectorias")
    with st.expander("ℹ️ **¿Qué es una simulación?**"):
        st.markdown("""
        Simular = seguir un camino aleatorio desde un estado inicial.
        - Basado en probabilidades de P
        - Útil para validación y exploración
        """)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        initial_state = st.selectbox("Estado inicial:", markov_data['states'], key=f"init_{col_name}{key_suffix}")
    with col2:
        n_steps = st.slider("Pasos:", 5, 100, 30, key=f"steps_{col_name}{key_suffix}")
    with col3:
        n_sims = st.slider("# Simulaciones:", 1, 100, 10, key=f"sims_{col_name}{key_suffix}")
    
    def simulate_path(n_steps_sim, initial_state_sim):
        idx_to_state = {v: k for k, v in markov_data['state_to_idx'].items()}
        current_idx = markov_data['state_to_idx'][initial_state_sim]
        path = [initial_state_sim]
        for _ in range(n_steps_sim):
            row_sparse = markov_data['P_sparse'].getrow(current_idx)
            row_array = row_sparse.toarray().flatten()
            current_idx = np.random.choice(markov_data['n_states'], p=row_array)
            path.append(idx_to_state[current_idx])
        return path
    
    final_states = [simulate_path(n_steps, initial_state)[-1] for _ in range(n_sims)]
    final_dist = pd.Series(final_states).value_counts(normalize=True)
    
    fig, ax = plt.subplots(figsize=(12, 5))
    final_dist.plot(kind='bar', ax=ax, color='coral')
    ax.set_title(f"Distribución Final ({n_sims} simulaciones, {n_steps} pasos) - {col_name}")
    ax.set_ylabel("Frecuencia relativa")
    ax.set_xlabel("Estado final")
    ax.grid(alpha=0.3, axis='y')
    st.pyplot(fig)
    plt.close()
    
    # CONVERGENCIA
    st.subheader("📉 Convergencia (P^n)")
    with st.expander("ℹ️ **¿Qué es la convergencia de P^n?**"):
        st.markdown("""
        P^n = matriz después de n pasos.
        Si ergódica, P^n → π (todas las filas convergen a π).
        """)
    
    n_iter = st.slider("Iteraciones (P^n):", 1, 50, 15, key=f"conv_{col_name}{key_suffix}")
    
    P_n = markov_data['P_sparse'].copy()
    for _ in range(n_iter - 1):
        P_n = P_n @ markov_data['P_sparse']
    
    top_10_idx = np.argsort(markov_data['stationary'])[-10:]
    fig, ax = plt.subplots(figsize=(12, 5))
    for col_idx in top_10_idx:
        col_data = P_n.getcol(col_idx).toarray().flatten()
        ax.plot(col_data, marker='o', label=markov_data['states'][col_idx], linewidth=1, markersize=3)
    
    ax.set_xlabel("Estado inicial")
    ax.set_ylabel("Probabilidad después de P^n")
    ax.set_title(f"Convergencia: P^{n_iter} (Top 10 destinos) - {col_name}")
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
    ax.grid(alpha=0.3)
    st.pyplot(fig)
    plt.close()

# ========================================================================
# SECCIÓN PRINCIPAL: CARGA Y CONFIGURACIÓN
# ========================================================================

# Tabs de configuración
tab_upload, tab_help = st.tabs(["📁 Cargar Datos", "❓ Ayuda"])

with tab_upload:
    st.subheader("1️⃣ Carga tu archivo CSV")
    uploaded_file = st.file_uploader("Selecciona un CSV", type=["csv"])
    
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        st.success(f"✅ Archivo cargado: {df.shape[0]} filas, {df.shape[1]} columnas")
        st.dataframe(df.head(), use_container_width=True)
        
        # Detectar columna de fecha
        date_columns = [col for col in df.columns if 'fecha' in col.lower() or 'date' in col.lower() or 'time' in col.lower()]
        
        st.subheader("2️⃣ Configuración de análisis")
        
        col1, col2 = st.columns(2)
        with col1:
            if date_columns:
                date_col = st.selectbox("Columna de fecha:", date_columns)
                try:
                    df[date_col] = pd.to_datetime(df[date_col])
                except:
                    st.warning("No se pudo convertir la columna de fecha")
                    date_col = None
            else:
                date_col = None
            
            sparse_option = st.radio("Estrategia para matrices grandes:",
                                    ["full_sparse", "grouping", "top_n"],
                                    help="full_sparse: Mantener todas / grouping: Contar transiciones / top_n: Solo top N")
        
        with col2:
            if sparse_option == "top_n":
                top_n = st.slider("Top N transiciones:", 1000, 100000, 10000, step=1000)
            else:
                top_n = None
            
            if date_col:
                st.markdown("---")
                st.markdown("**Rango de fechas**")
                min_date = df[date_col].min().date()
                max_date = df[date_col].max().date()
                date_range = st.slider("Selecciona rango:", min_date, max_date, (min_date, max_date))
                df = df[(df[date_col].dt.date >= date_range[0]) & (df[date_col].dt.date <= date_range[1])]
                st.info(f"✅ Filas filtradas: {len(df)}")
        
        # Selector de columnas y modo de análisis
        st.subheader("3️⃣ Columnas y modo de análisis")
        
        col1, col2 = st.columns(2)
        with col1:
            selected_columns = st.multiselect("Columnas a analizar:", df.select_dtypes(include=['object', 'int', 'float']).columns)
        
        with col2:
            if date_col:
                analyze_by_period = st.checkbox("Analizar por período (mes/trimestre/semestre)?", value=False)
                if analyze_by_period:
                    period_type = st.radio("Tipo de período:", ["Mes", "Trimestre", "Semestre"])
            else:
                analyze_by_period = False
        
        st.markdown("---")
        
        if st.button("▶️ Ejecutar análisis", use_container_width=True, type="primary"):
            if not selected_columns:
                st.error("❌ Selecciona al menos una columna")
            else:
                # ====================================================================
                # LÓGICA: ANÁLISIS POR PERÍODO vs TRADICIONAL
                # ====================================================================
                
                if analyze_by_period and date_col:
                    # MODO: ANÁLISIS POR PERÍODO
                    st.subheader(f"📊 Análisis por {period_type}")
                    
                    # Crear columna de período
                    if period_type == "Mes":
                        df['_period'] = df[date_col].dt.to_period('M')
                    elif period_type == "Trimestre":
                        df['_period'] = df[date_col].dt.to_period('Q')
                    else:  # Semestre
                        df['_period'] = df[date_col].dt.to_period('6M')
                    
                    for col_name in selected_columns:
                        st.subheader(f"📈 Columna: {col_name}")
                        
                        periods = sorted(df['_period'].unique())
                        col_tabs = st.tabs([f"General"] + [f"{p}" for p in periods] + ["Comparación"])
                        
                        # TAB 0: General (todas las fechas)
                        with col_tabs[0]:
                            markov_data = build_markov_chain(df[col_name], sparse_option, top_n)
                            if markov_data:
                                display_markov_analysis(markov_data, f"{col_name} (General)", key_suffix="_general")
                        
                        # TABS 1 a N: Por período
                        results_by_period = {}
                        for tab_idx, period in enumerate(periods, start=1):
                            data_period = df[df['_period'] == period]
                            markov_data = build_markov_chain(data_period[col_name], sparse_option, top_n)
                            results_by_period[str(period)] = markov_data
                            
                            with col_tabs[tab_idx]:
                                if markov_data:
                                    display_markov_analysis(markov_data, f"{col_name} - {period}", key_suffix=f"_{period}")
                        
                        # TAB FINAL: Comparación
                        with col_tabs[-1]:
                            st.subheader("📊 Comparación de Períodos")
                            
                            # Tabla de entropía
                            entropy_data = []
                            for period in periods:
                                if str(period) in results_by_period and results_by_period[str(period)]:
                                    entropy_data.append({
                                        "Período": str(period),
                                        "Entropía": results_by_period[str(period)]['entropy'],
                                        "Estados": results_by_period[str(period)]['n_states'],
                                        "Transiciones": results_by_period[str(period)]['n_transitions']
                                    })
                            
                            df_comp = pd.DataFrame(entropy_data)
                            st.dataframe(df_comp, use_container_width=True)
                            
                            # Gráfico de evolución
                            if len(df_comp) > 0:
                                fig, ax = plt.subplots(figsize=(12, 5))
                                ax.plot(range(len(periods)), df_comp["Entropía"], marker='o', color='purple', linewidth=2, markersize=8)
                                ax.set_xticks(range(len(periods)))
                                ax.set_xticklabels([str(p) for p in periods], rotation=45)
                                ax.set_ylabel("Entropía (bits)")
                                ax.set_title(f"Evolución de Entropía - {col_name}")
                                ax.grid(alpha=0.3)
                                st.pyplot(fig)
                                plt.close()
                
                else:
                    # MODO: ANÁLISIS TRADICIONAL (TODO JUNTO)
                    st.subheader("📊 Análisis Tradicional (Todo junto)")
                    
                    col_tabs = st.tabs([f"📊 {col}" for col in selected_columns] + ["🔄 Comparación"])
                    
                    results = {}
                    for col_idx, col_name in enumerate(selected_columns):
                        markov_data = build_markov_chain(df[col_name], sparse_option, top_n)
                        
                        if markov_data:
                            results[col_name] = markov_data
                            
                            with col_tabs[col_idx]:
                                display_markov_analysis(markov_data, col_name)
                    
                    # TAB DE COMPARACIÓN
                    with col_tabs[-1]:
                        st.subheader("🔄 Comparación entre columnas")
                        
                        comp_data = []
                        for col_name, markov_data in results.items():
                            comp_data.append({
                                "Columna": col_name,
                                "Entropía": markov_data['entropy'],
                                "Estados": markov_data['n_states'],
                                "Transiciones": markov_data['n_transitions']
                            })
                        
                        df_comp = pd.DataFrame(comp_data)
                        st.dataframe(df_comp, use_container_width=True)
                        
                        if len(results) > 1:
                            fig, ax = plt.subplots(figsize=(10, 5))
                            ax.bar(df_comp["Columna"], df_comp["Entropía"], color='teal')
                            ax.set_ylabel("Entropía (bits)")
                            ax.set_title("Comparación de Entropía entre Columnas")
                            ax.grid(alpha=0.3, axis='y')
                            st.pyplot(fig)
                            plt.close()

with tab_help:
    st.markdown("""
    # ❓ Ayuda y Conceptos
    
    ## 🔗 ¿Qué es una Cadena de Markov?
    Una secuencia de eventos donde el siguiente estado depende solo del estado actual.
    - **Memoria:** Solo ve el estado anterior
    - **Aplicaciones:** Modelos de clima, colas de espera, análisis de patrones
    
    ## 📊 Términos principales
    
    ### Matriz de Transición (P)
    - P[i,j] = Probabilidad de ir del estado i al estado j
    - Cada fila suma a 1.0 (propiedad estocástica)
    
    ### Distribución Estacionaria (π)
    - Estado límite de la cadena: π*P = π
    - A largo plazo, probabilidad de estar en cada estado
    
    ### Entropía
    - Medida de "desorden" o incertidumbre
    - 0 = Cadena determinística
    - Máxima = Distribución uniforme
    
    ## 🚀 Consejos
    1. Usa CSV con columnas de texto para mejores resultados
    2. La fecha es opcional pero necesaria para análisis por período
    3. Sparse = optimización para muchos estados (80K+)
    4. Simulaciones: Valida el modelo siguiendo trayectorias aleatorias
    """)

