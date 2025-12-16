"""
Streamlit app: Análisis de cadenas de Markov desde CSV (OPTIMIZADO para matrices grandes)
Subir CSV → seleccionar columna → analizar transiciones, distribución estacionaria y simular.
Versión 2: Sparse matrices + limpieza automática de estados raros.
"""

import streamlit as st
import pandas as pd
import numpy as np
from collections import defaultdict
import matplotlib.pyplot as plt
import networkx as nx
from scipy import sparse
from io import StringIO

st.set_page_config(page_title="Analizador Markov", layout="wide")

st.title("📊 Analizador de Cadenas de Markov desde CSV")
st.markdown(
    """
    Sube un CSV, indica la columna a analizar y obtén:
    - Matriz de transición (probabilidades) — **optimizada para datasets grandes**
    - Distribución estacionaria
    - Simulaciones de la cadena
    - Visualización del grafo de estados
    """
)

with st.expander("❓ **¿Qué es una cadena de Markov? (Guía rápida)**"):
    st.markdown("""
    Una **cadena de Markov** es un modelo matemático que describe cómo un sistema transita entre estados.
    
    **Propiedad clave:** El siguiente estado depende SOLO del estado actual, no del historial. (Memoryless)
    
    **Ejemplo:**
    - Estados: `iniciado`, `confirmado`, `cancelado`, `reembolsado`.
    - Si estoy en `confirmado`, la probabilidad de ir a `cancelado` es siempre la misma, sin importar cómo llegué.
    
    **Conceptos principales:**
    - **Transición:** Cambio de un estado a otro (ej: `confirmado` → `cancelado`).
    - **Matriz P:** Tabla de probabilidades P[i,j] = P(ir de estado i a estado j en 1 paso).
    - **Distribución estacionaria (π):** A largo plazo, probabilidad de estar en cada estado.
    - **Ergódica:** La cadena "olvida" el estado inicial y converge a π.
    
    **Usos reales:**
    - Análisis de flujos de procesos (pedidos, tickets, pacientes).
    - Predicción de comportamiento a largo plazo.
    - Detección de cuellos de botella (estados donde la cadena se "atasca").
    """)

# ============================================================================
# SUBIR CSV
# ============================================================================
st.header("1. Subir archivo CSV")
uploaded_file = st.file_uploader("Elige un CSV", type=["csv"])

if uploaded_file is None:
    st.info("👉 Sube un CSV para comenzar. Ejemplo: estado, transacción, categoría, etc.")
    st.stop()

# Leer CSV
df = pd.read_csv(uploaded_file)
st.success(f"✅ CSV cargado: {df.shape[0]} filas × {df.shape[1]} columnas")

# Vista previa
with st.expander("📋 Previsualizar datos"):
    st.dataframe(df.head(10))

# ============================================================================
# SELECCIONAR COLUMNA
# ============================================================================
st.header("2. Seleccionar columna para análisis")

col_options = df.columns.tolist()
selected_col = st.selectbox(
    "¿Qué columna contiene los estados?",
    col_options,
    help="Elige la columna que contiene la secuencia de estados para el análisis Markov"
)

# Validar: convertir a strings y verificar nulos
seq = df[selected_col].astype(str).dropna().tolist()

if len(seq) < 2:
    st.error("⚠️ La columna seleccionada tiene menos de 2 valores no-nulos. No se puede analizar.")
    st.stop()

states = sorted(set(seq))
n_states = len(states)

# ============================================================================
# OPTIMIZACIÓN: si hay demasiados estados, ofrecer opciones
# ============================================================================
st.sidebar.markdown("### ⚙️ Opciones de optimización")

if n_states > 5000:
    st.warning(f"⚠️ **{n_states:,} estados únicos detectados.** Esto requiere optimización.")
    
    optimize_choice = st.sidebar.radio(
        "¿Cómo proceder?",
        [
            "Top-N estados (por frecuencia)",
            "Agrupar estados raros",
            "Usar matriz dispersa (todo)",
            "Cancelar"
        ],
        index=2
    )
    
    if optimize_choice == "Cancelar":
        st.stop()
    elif optimize_choice == "Top-N estados (por frecuencia)":
        top_n = st.sidebar.slider("Seleccionar top-N estados:", 10, 1000, 100)
        state_freq = pd.Series(seq).value_counts()
        states = state_freq.head(top_n).index.tolist()
        seq = [s if s in states else "OTROS" for s in seq]
        states = sorted(set(seq))
        st.info(f"✅ Usando top-{top_n} estados + categoría 'OTROS'")
    elif optimize_choice == "Agrupar estados raros":
        min_freq = st.sidebar.slider("Frecuencia mínima para mantener estado:", 1, 100, 10)
        state_freq = pd.Series(seq).value_counts()
        keep_states = set(state_freq[state_freq >= min_freq].index)
        seq = [s if s in keep_states else "OTROS" for s in seq]
        states = sorted(set(seq))
        st.info(f"✅ Agrupados estados con frecuencia < {min_freq} en categoría 'OTROS'")
    # else: "Usar matriz dispersa (todo)" → continuar con todos

n_states = len(states)
st.write(f"**Estados a analizar:** {n_states}")
if n_states <= 100:
    st.write(f"**Estados:** {', '.join(states)}")
else:
    st.write(f"**Primeros 20 estados:** {', '.join(states[:20])} ...")


# ============================================================================
# CALCULAR MATRIZ DE TRANSICIÓN (con optimización para matrices grandes)
# ============================================================================
st.header("3. Matriz de transición")

with st.expander("ℹ️ **¿Qué es la matriz de transición?**"):
    st.markdown("""
    La **matriz de transición P** describe las probabilidades de pasar de un estado a otro.
    
    - **P[i,j]** = probabilidad de ir del estado i al estado j en un paso.
    - **Propiedad:** Cada fila suma 1.0 (matriz estocástica).
    - **Interpretación:** Si estamos en estado i, ¿cuál es la probabilidad de llegar a cada estado j?
    
    **Ejemplo:** Si P[iniciado, confirmado] = 0.75, significa que el 75% de las transiciones desde "iniciado" van a "confirmado".
    """)

# Contar transiciones con dict (eficiente incluso para grandes matrices)
trans_counts = defaultdict(lambda: defaultdict(int))
for a, b in zip(seq, seq[1:]):
    trans_counts[a][b] += 1

# Decidir si usar matriz densa o dispersa
use_sparse = n_states > 500
st.info(f"📊 Usando {'**matriz dispersa**' if use_sparse else '**matriz densa**'} ({n_states}×{n_states})")

if use_sparse:
    # Matriz dispersa (mucho más eficiente en memoria)
    state_to_idx = {s: i for i, s in enumerate(states)}
    row_idx = []
    col_idx = []
    data = []
    
    for s1 in states:
        for s2, count in trans_counts[s1].items():
            row_idx.append(state_to_idx[s1])
            col_idx.append(state_to_idx[s2])
            data.append(count)
    
    # Construir matriz dispersa de conteos en formato CSR (eficiente para acceso por índice)
    P_counts_sparse = sparse.csr_matrix((data, (row_idx, col_idx)), shape=(n_states, n_states), dtype=np.float64)
    
    # Normalizar por fila (convertir a probabilidades)
    row_sums = np.array(P_counts_sparse.sum(axis=1)).flatten()
    row_sums[row_sums == 0] = 1  # evitar división por cero
    
    # P = D^{-1} * P_counts (normalización por fila)
    inv_row_sums = 1.0 / row_sums
    P_sparse = P_counts_sparse.multiply(inv_row_sums[:, np.newaxis]).tocsr()  # Asegurar formato CSR
    
    # Convertir a dense para visualización (solo si n_states <= 200)
    if n_states <= 200:
        P = pd.DataFrame(P_sparse.toarray(), index=states, columns=states)
        st.subheader("Matriz de probabilidades P[i→j]:")
        st.dataframe(P.style.format("{:.4f}"), use_container_width=True)
    else:
        st.write(f"Matriz demasiado grande para mostrar ({n_states}×{n_states}). Mostrando estadísticas:")
        st.write(f"- **Densidad:** {P_sparse.nnz / (n_states**2):.4f} (% celdas no-cero)")
        st.write(f"- **No-ceros:** {P_sparse.nnz:,}")
        
        # Mostrar tabla resumen de algunos estados
        st.write("**Resumen de transiciones (primeros 20 estados):**")
        summary_list = []
        for i, s in enumerate(states[:20]):
            out_transitions = P_sparse.getrow(i).nnz  # Usar getrow() para acceso seguro
            row_i = P_sparse.getrow(i)
            outgoing_indices = row_i.nonzero()[1]
            outgoing = [(states[j], row_i[0, j]) for j in outgoing_indices]
            top_dest = max(outgoing, key=lambda x: x[1], default=(None, 0))
            summary_list.append({
                "Estado": s,
                "Transiciones salientes": out_transitions,
                "Principal destino": top_dest[0],
                "Prob": f"{float(top_dest[1]):.4f}" if top_dest[0] else "N/A"
            })
        st.dataframe(pd.DataFrame(summary_list))
        
        # Descargar matriz en formato sparse
        st.write("**Para análisis avanzados, descarga la matriz:**")
else:
    # Matriz densa (para n_states pequeño)
    P = pd.DataFrame(0.0, index=states, columns=states)
    for s in states:
        row = trans_counts.get(s, {})
        total = sum(row.values())
        if total > 0:
            for t, c in row.items():
                P.loc[s, t] = c / total
    
    st.subheader("Matriz de probabilidades P[i→j]:")
    st.dataframe(P.style.format("{:.4f}"), use_container_width=True)
    P_sparse = None

# Descargar matriz como CSV
if not use_sparse or n_states <= 200:
    csv_p = P.to_csv() if not use_sparse else pd.DataFrame(P_sparse.toarray(), index=states, columns=states).to_csv()
    st.download_button(
        label="📥 Descargar matriz (CSV)",
        data=csv_p,
        file_name="matriz_transicion.csv",
        mime="text/csv"
    )


# ============================================================================
# DISTRIBUCIÓN ESTACIONARIA (optimizado para sparse)
# ============================================================================
st.header("4. Distribución estacionaria")

with st.expander("ℹ️ **¿Qué es la distribución estacionaria?**"):
    st.markdown("""
    La **distribución estacionaria π** es el estado límite de la cadena.
    
    - **Definición:** π*P = π (es decir, π es el eigenvector asociado a eigenvalue = 1).
    - **Interpretación:** Si simulamos la cadena infinitos pasos, la probabilidad de estar en cada estado converge a π.
    - **Propiedad:** Es única (si la cadena es ergódica).
    - **Independencia:** π no depende del estado inicial.
    
    **Ejemplo:** Si π[confirmado] = 0.6, significa que a largo plazo, el 60% del tiempo la cadena estará en estado "confirmado".
    
    **¿Cuándo existe?** Existe si la cadena es:
    - **Irreducible:** todos los estados son accesibles desde cualquier otro.
    - **Aperiódica:** no hay ciclos de período fijo.
    """)

try:
    if use_sparse:
        # Para sparse: usar eigsh (eigenvalores para matrices sparse)
        from scipy.sparse.linalg import eigs
        
        # Resolver: π^T * P^T = π^T (eigenvalue = 1)
        # Equivalentemente: (P^T - I) * π = 0
        A = P_sparse.T.tocsc()  # transponer y convertir a CSC para eficiencia
        
        try:
            # Buscar eigenvalue cercano a 1
            eigenvalues, eigenvectors = eigs(A, k=1, which='LM', v0=np.ones(n_states)/n_states)
            stat = np.real(eigenvectors[:, 0])
            stat = np.abs(stat)  # tomar valor absoluto
            stat = stat / stat.sum()
        except:
            # Fallback: usar potencia matriz (iterado P^n)
            st.warning("⚠️ No se pudo calcular eigenvalor directo. Usando aproximación iterativa...")
            # P^100 debería convergir a π
            stat = np.ones(n_states) / n_states
            for _ in range(100):
                stat = P_sparse.T @ stat
                stat = stat / stat.sum()
    else:
        # Para densa: método original
        w, v = np.linalg.eig(P.T.values)
        idx = np.argmax(np.isclose(w, 1.0))
        stat = np.real(v[:, idx])
        stat = stat / stat.sum()
    
    stationary = pd.Series(stat, index=states)
    
    st.subheader("Distribución estacionaria π:")
    stat_df = pd.DataFrame({
        "Estado": states,
        "Probabilidad": stat
    }).sort_values("Probabilidad", ascending=False)
    
    if n_states <= 100:
        st.dataframe(stat_df.set_index("Estado"), use_container_width=True)
    else:
        st.write(f"Top-20 estados más probables:")
        st.dataframe(stat_df.head(20).set_index("Estado"), use_container_width=True)
    
    # Gráfico
    fig, ax = plt.subplots(figsize=(10, min(4 + n_states//10, 12)))
    display_top = min(30, n_states)
    stat_df_sorted = stat_df.head(display_top).set_index("Estado").sort_values("Probabilidad", ascending=True)
    stat_df_sorted.plot(kind="barh", ax=ax, legend=False, color="steelblue")
    ax.set_xlabel("Probabilidad estacionaria")
    ax.set_title(f"Top-{display_top} estados en distribución estacionaria")
    st.pyplot(fig)
    plt.close()
    
except Exception as e:
    st.warning(f"⚠️ No se pudo calcular distribución estacionaria: {e}")
    stationary = None


# ============================================================================
# GRAFO DE TRANSICIONES (limitado a top-N si hay muchos estados)
# ============================================================================
st.header("5. Grafo de estados y transiciones")

with st.expander("ℹ️ **Cómo interpretar el grafo**"):
    st.markdown("""
    El **grafo visualiza** la estructura de la cadena:
    
    - **Nodos:** Representan estados.
    - **Aristas:** Representan transiciones posibles.
    - **Espesor de arista:** Proporcional a la probabilidad P[i→j]. Aristas gruesas = transiciones más probables.
    - **Dirección:** La flecha va del estado origen al estado destino.
    
    **Interpretación:**
    - Estados aislados: sin transiciones entrantes o salientes.
    - Ciclos: estados que pueden volver a sí mismos (o formar loops).
    - Hubs: estados con muchas conexiones (concentradores de flujo).
    
    **Filtrado:** Usa el slider para mostrar solo transiciones con probabilidad ≥ umbral.
    """)

# Si hay muchos estados, ofrecer opción de filtro más agresivo
if n_states > 50:
    st.write(f"⚠️ Muchos estados ({n_states}). Aplicando filtros automáticos...")
    threshold = st.slider("Mostrar transiciones con prob ≥", 0.0, 1.0, min(0.1, 1.0 / n_states * 10))
    max_edges = st.slider("Máximo de aristas a mostrar:", 20, 500, 100)
else:
    threshold = st.slider("Mostrar transiciones con prob ≥", 0.0, 1.0, 0.05)
    max_edges = 500

fig, ax = plt.subplots(figsize=(12, 8))

# Crear grafo dirigido
G = nx.DiGraph()
G.add_nodes_from(states)

# Agregar aristas con pesos (solo si P > umbral)
edge_list = []
if use_sparse:
    for i, s1 in enumerate(states):
        row_i = P_sparse.getrow(i)  # Acceso seguro a fila i
        for j in row_i.nonzero()[1]:
            prob = row_i[0, j]
            if prob > threshold:
                edge_list.append((s1, states[j], float(prob)))
else:
    for i, s1 in enumerate(states):
        for j, s2 in enumerate(states):
            prob = P.loc[s1, s2]
            if prob > threshold:
                edge_list.append((s1, s2, prob))

# Limitar número de aristas para visualización
edge_list = sorted(edge_list, key=lambda x: x[2], reverse=True)[:max_edges]

for s1, s2, prob in edge_list:
    G.add_edge(s1, s2, weight=prob)

if len(G.edges()) == 0:
    st.warning("⚠️ No hay transiciones con la probabilidad mínima seleccionada. Baja el umbral.")
else:
    # Layout
    pos = nx.spring_layout(G, k=1.5, iterations=50, seed=42)

    # Dibujar nodos
    nx.draw_networkx_nodes(G, pos, node_color="lightblue", node_size=800, ax=ax)
    nx.draw_networkx_labels(G, pos, font_size=8, font_weight="bold", ax=ax)

    # Dibujar aristas con espesor proporcional a peso
    edges = G.edges()
    weights = [G[u][v]["weight"] for u, v in edges]
    max_w = max(weights) if weights else 1.0

    nx.draw_networkx_edges(
        G, pos, ax=ax,
        width=[3 * (w / max_w) for w in weights],
        edge_color="gray",
        arrows=True,
        arrowsize=15,
        arrowstyle="-|>",
        connectionstyle="arc3,rad=0.1"
    )

    # Dibujar etiquetas de aristas (pesos) - solo si menos de 50 aristas
    if len(edges) <= 50:
        edge_labels = {(u, v): f"{G[u][v]['weight']:.2f}" for u, v in edges}
        nx.draw_networkx_edge_labels(G, pos, edge_labels, font_size=7, ax=ax)

    ax.set_title(f"Grafo de transiciones ({len(G.nodes())} nodos, {len(G.edges())} aristas)")
    ax.axis("off")
    st.pyplot(fig)
    plt.close()


# ============================================================================
# SIMULAR CADENA
# ============================================================================
st.header("6. Simulación de la cadena")

with st.expander("ℹ️ **¿Qué es una simulación?**"):
    st.markdown("""
    Una **simulación** genera una trayectoria (secuencia) de la cadena siguiendo las probabilidades de transición.
    
    - **Proceso:** Comenzamos en un estado inicial → en cada paso, elegimos el siguiente estado según P[actual, :].
    - **Aleatoriedad:** Cada simulación es diferente (proceso estocástico).
    - **Útil para:** Validar la matriz, explorar posibles trayectorias, estimar tiempos de retorno.
    
    **Ejemplo:** Si simulamos 20 pasos desde "iniciado", podríamos obtener:
    ```
    iniciado → confirmado → confirmado → cancelado → iniciado → confirmado → ...
    ```
    
    **Uso:** Simula varias veces y observa si los estados más frecuentes coinciden con π.
    """)

col_sim1, col_sim2 = st.columns(2)

with col_sim1:
    start_state = st.selectbox("Estado inicial:", states)

with col_sim2:
    n_steps = st.slider("Número de pasos:", 1, 100, 20)

def simulate_markov(P_mat, P_sparse, states, use_sparse, start, steps):
    """Simular cadena de Markov (optimizado para sparse)."""
    current_idx = states.index(start) if isinstance(start, str) else start
    path = [states[current_idx]]
    
    for _ in range(steps):
        if use_sparse:
            # Acceso sparse seguro
            row = P_sparse.getrow(current_idx).toarray().flatten()
            probs = row
        else:
            probs = P_mat.loc[states[current_idx]].values
        
        if probs.sum() == 0:
            current_idx = np.random.randint(0, len(states))
        else:
            current_idx = np.random.choice(len(states), p=probs)
        path.append(states[current_idx])
    
    return path

path = simulate_markov(P if not use_sparse else None, P_sparse if use_sparse else None, states, use_sparse, start_state, n_steps)

st.subheader(f"Simulación ({n_steps} pasos, inicio: {start_state}):")
col1, col2 = st.columns([3, 1])
with col1:
    st.write(" → ".join(path))
with col2:
    if st.button("🔄 Simular de nuevo"):
        path = simulate_markov(P, states, start_state, n_steps)
        st.rerun()

# Estadísticas de la simulación
state_counts = defaultdict(int)
for s in path:
    state_counts[s] += 1

sim_dist = pd.DataFrame({
    "Estado": list(state_counts.keys()),
    "Conteo": list(state_counts.values())
}).sort_values("Conteo", ascending=False)
sim_dist["Frecuencia"] = sim_dist["Conteo"] / n_steps

st.subheader("Distribución observada en la simulación:")
st.dataframe(sim_dist.set_index("Estado"), use_container_width=True)

# ============================================================================
# MÚLTIPLES SIMULACIONES
# ============================================================================
st.header("7. Análisis de múltiples simulaciones")

with st.expander("ℹ️ **¿Por qué múltiples simulaciones?**"):
    st.markdown("""
    Ejecutar muchas simulaciones permite estimar propiedades de la cadena sin resolver math complejas.
    
    - **Ley de los grandes números:** Conforme N → ∞, la distribución observada converge a π.
    - **Validación:** Compara la distribución de simulaciones con π teórica.
    - **Robustez:** Reduce efecto del azar en simulaciones cortas.
    
    **Interpretación:**
    - Si distribución simulada ≈ π teórica → la cadena es ergódica.
    - Si muy diferentes → revisar si la cadena es ergódica o si hay estados absorbentes.
    """)

n_sims = st.slider("Número de simulaciones:", 10, 1000, 100)
n_steps_multi = st.slider("Pasos por simulación:", 10, 500, 100)

if st.button("🚀 Ejecutar simulaciones"):
    all_paths = [simulate_markov(P if not use_sparse else None, P_sparse if use_sparse else None, states, use_sparse, start_state, n_steps_multi) for _ in range(n_sims)]
    
    # Estadísticas agregadas
    all_states = [s for path in all_paths for s in path]
    final_dist = defaultdict(int)
    for path in all_paths:
        final_dist[path[-1]] += 1
    
    final_dist_df = pd.DataFrame({
        "Estado": list(final_dist.keys()),
        "Frecuencia": list(final_dist.values())
    }).sort_values("Frecuencia", ascending=False)
    final_dist_df["Probabilidad"] = final_dist_df["Frecuencia"] / n_sims
    
    st.subheader(f"Distribución de estados finales ({n_sims} simulaciones):")
    
    col_dist1, col_dist2 = st.columns(2)
    with col_dist1:
        st.dataframe(final_dist_df.set_index("Estado"), use_container_width=True)
    with col_dist2:
        fig_final, ax_final = plt.subplots(figsize=(8, 5))
        final_dist_df.set_index("Estado")["Probabilidad"].sort_values(ascending=True).plot(
            kind="barh", ax=ax_final, color="coral"
        )
        ax_final.set_xlabel("Probabilidad")
        ax_final.set_title("Distribución de estados finales")
        st.pyplot(fig_final)

# ============================================================================
# ANÁLISIS ADICIONALES
# ============================================================================
st.header("8. Análisis adicionales")

tab1, tab2, tab3 = st.tabs(["Tiempo de mezcla", "Entropía", "Informes"])

with tab1:
    st.subheader("Análisis de convergencia")
    
    with st.expander("ℹ️ **¿Qué es la convergencia de P^n?**"):
        st.markdown("""
        **P^n** representa la matriz de probabilidades después de n pasos.
        
        - **P^1 = P:** Probabilidades de transición en 1 paso.
        - **P^n:** Probabilidades de estar en cada estado después de n pasos, comenzando desde cada estado inicial.
        - **Convergencia:** Si la cadena es ergódica, P^n → matriz donde todas filas son iguales a π.
        
        **Interpretación:**
        - Si filas de P^n convergen → cadena sin memoria a largo plazo.
        - Si algunas filas permanecen distintas → estados absorbentes o periódicos presentes.
        
        **En esta gráfica:**
        - Eje X: número de pasos.
        - Eje Y: probabilidad del estado seleccionado.
        - Línea plana = convergencia a π[estado].
        """)
    
    st.write("""
    La cadena converge a la distribución estacionaria.
    Iteramos P^n para ver cómo los renglones convergen a π.
    """)
    
    n_iter = st.slider("Iteraciones de P^n:", 1, 50, 10)
    
    if use_sparse:
        st.info("📊 Calculando P^n para matriz dispersa (esto puede tomar unos segundos)...")
        P_n_sparse = P_sparse.copy()
        for _ in range(n_iter - 1):
            P_n_sparse = P_n_sparse @ P_sparse
        P_n = P_n_sparse.toarray()
    else:
        P_n = np.linalg.matrix_power(P.values, n_iter)
    
    fig_conv, ax_conv = plt.subplots(figsize=(12, min(5, 2 + n_states // 20)))
    display_states_conv = min(20, n_states)
    for i in range(display_states_conv):
        ax_conv.plot(P_n[:, i], marker='o', label=f"{states[i]}", linewidth=1, markersize=3)
    ax_conv.set_xlabel("Estado inicial")
    ax_conv.set_ylabel("Probabilidad")
    ax_conv.set_xticks(range(min(10, n_states)))
    ax_conv.set_xticklabels(states[:min(10, n_states)], rotation=45)
    ax_conv.set_title(f"Convergencia: P^{n_iter} (primeros {display_states_conv} destinos)")
    ax_conv.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
    ax_conv.grid(alpha=0.3)
    st.pyplot(fig_conv)
    plt.close()

with tab2:
    st.subheader("Entropía de la cadena")
    
    with st.expander("ℹ️ **¿Qué es la entropía de Shannon?**"):
        st.markdown("""
        **Entropía (H)** mide cuánta incertidumbre o "desorden" hay en la distribución estacionaria π.
        
        - **Fórmula:** H = -Σ(π_i × log₂(π_i))
        - **Mínima (0):** Un solo estado con probabilidad 1 (certeza total).
        - **Máxima:** log₂(n_estados) cuando π es uniforme (máxima incertidumbre).
        
        **Interpretación:**
        - **Baja entropía:** La cadena tiende a estados pocos predecibles (concentrada).
        - **Alta entropía:** La cadena está distribuida entre muchos estados (dispersa).
        - **Uniforme:** Todos los estados son igualmente probables.
        
        **Casos de uso:**
        - Comparar cadenas: ¿Cuál es más "caótica"?
        - Validar modelos: ¿Coincide con intuición del dominio?
        """)
    
    if stationary is not None:
        # Entropía de Shannon de π
        entropy = -np.sum(stationary[stationary > 0] * np.log2(stationary[stationary > 0]))
        st.metric("Entropía de Shannon de π", f"{entropy:.4f} bits")
        st.write(f"- Máxima posible: {np.log2(len(states)):.4f} bits")
        st.write(f"- Si uniforme: {np.log2(len(states)):.4f} bits")
        st.write(f"- Valor: {entropy:.4f} bits")

with tab3:
    st.subheader("📄 Resumen del análisis")
    
    with st.expander("ℹ️ **¿Qué incluye este resumen?**"):
        st.markdown("""
        El resumen consolidado incluye todos los parámetros clave del análisis.
        
        - **Columna analizada:** De dónde se extrajeron los estados.
        - **Número de estados:** Cardinalidad del espacio de estados.
        - **Transiciones:** Cuántos cambios se observaron.
        - **Matriz:** Dimensiones y densidad (densa vs. dispersa).
        - **Estacionaria:** Estado límite de la cadena.
        
        **Cómo usarlo:**
        - Copiar y pegar en reportes.
        - Validar que datos se procesaron correctamente.
        - Documentar parámetros del modelo.
        """)
    
    if use_sparse:
        shape_info = f"{n_states}×{n_states} (matriz dispersa)"
        density_info = f"{P_sparse.nnz / (n_states**2):.6f}" if n_states > 0 else "N/A"
    else:
        shape_info = f"{P.shape[0]}×{P.shape[1]} (matriz densa)"
        density_info = f"~1.0 (densa)"
    
    report = f"""
    **Resumen estadístico**
    
    - **Columna analizada:** {selected_col}
    - **Número de estados:** {n_states}
    - **Total de transiciones:** {len(seq) - 1}
    
    **Matriz de transición**
    - Dimensiones: {shape_info}
    - Densidad: {density_info}
    - Propiedad: Estocástica (filas suman ≈ 1.0)
    
    **Distribución estacionaria**
    - Calculada vía eigenvector
    - Estado más probable: {states[np.argmax(stat)] if stationary is not None and len(stat) > 0 else "N/A"}
    """
    st.markdown(report)


st.markdown("---")
st.write("💡 **Tip:** Descarga la matriz y exporta datos para análisis posteriores en Excel o R.")
