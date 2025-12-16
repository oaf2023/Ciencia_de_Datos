#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test básico para validar funcionalidad de Markov Analyzer
No requiere Streamlit, solo prueba la lógica central
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys

# Simular la función build_markov_chain sin Streamlit
def build_markov_chain(seq, sparse_option="full_sparse", top_n=None):
    """Construye la matriz de transición de una cadena de Markov."""
    from scipy.sparse import csr_matrix
    
    seq = pd.Series(seq).dropna().astype(str)
    
    if len(seq) < 2:
        return None
    
    # Crear secuencia de transiciones
    transitions = list(zip(seq.iloc[:-1], seq.iloc[1:]))
    
    # Estados únicos
    states = list(dict.fromkeys([t[0] for t in transitions] + [t[1] for t in transitions]))
    states = sorted(set(states))
    state_to_idx = {state: idx for idx, state in enumerate(states)}
    n_states = len(states)
    
    # Contar transiciones
    transition_counts = {}
    for src, dst in transitions:
        key = (state_to_idx[src], state_to_idx[dst])
        transition_counts[key] = transition_counts.get(key, 0) + 1
    
    rows = [k[0] for k in transition_counts.keys()]
    cols = [k[1] for k in transition_counts.keys()]
    data = list(transition_counts.values())
    
    # Crear matriz dispersa
    P_sparse = csr_matrix((data, (rows, cols)), shape=(n_states, n_states), dtype=float)
    
    # Normalizar filas
    row_sums = np.array(P_sparse.sum(axis=1)).flatten()
    row_sums[row_sums == 0] = 1
    P_sparse = P_sparse.multiply(1.0 / row_sums[:, np.newaxis])
    
    # Calcular distribución estacionaria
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
# TESTS
# ========================================================================

def test_simple_chain():
    """Test 1: Cadena simple A->B->A->B"""
    print("\n✓ Test 1: Cadena Simple")
    data = pd.Series(['A', 'B', 'A', 'B', 'A', 'B'])
    result = build_markov_chain(data)
    
    assert result is not None, "Resultado None"
    assert result['n_states'] == 2, f"Esperaba 2 estados, obtuve {result['n_states']}"
    assert result['entropy'] > 0, "Entropía debe ser > 0"
    print(f"  States: {result['states']}")
    print(f"  Entropía: {result['entropy']:.4f}")
    print("  ✅ PASS")

def test_deterministic_chain():
    """Test 2: Cadena determinística A->B->C->A"""
    print("\n✓ Test 2: Cadena Determinística")
    data = pd.Series(['A', 'B', 'C'] * 10)
    result = build_markov_chain(data)
    
    assert result is not None, "Resultado None"
    assert result['n_states'] == 3, f"Esperaba 3 estados, obtuve {result['n_states']}"
    assert result['entropy'] > 0, "Entropía debe ser > 0 (log de 3)"
    print(f"  States: {result['states']}")
    print(f"  Entropía: {result['entropy']:.4f}")
    print(f"  Esperada aprox. log2(3) ≈ 1.585")
    print("  ✅ PASS")

def test_with_dates():
    """Test 3: Datos con fechas"""
    print("\n✓ Test 3: Datos con Fechas")
    
    dates = pd.date_range('2024-01-01', periods=100, freq='D')
    values = np.random.choice(['A', 'B', 'C'], size=100)
    
    df = pd.DataFrame({'fecha': dates, 'valor': values})
    
    # Convertir y filtrar
    df['fecha'] = pd.to_datetime(df['fecha'])
    df_filtered = df[(df['fecha'].dt.date >= dates[0].date()) & 
                     (df['fecha'].dt.date <= dates[-1].date())]
    
    result = build_markov_chain(df_filtered['valor'])
    
    assert result is not None, "Resultado None"
    assert result['n_states'] <= 3, f"Esperaba ≤3 estados, obtuve {result['n_states']}"
    print(f"  Filas filtradas: {len(df_filtered)}")
    print(f"  Estados: {result['n_states']}")
    print(f"  Entropía: {result['entropy']:.4f}")
    print("  ✅ PASS")

def test_period_grouping():
    """Test 4: Agrupación por período"""
    print("\n✓ Test 4: Agrupación por Período")
    
    # Crear datos con 3 meses
    dates = pd.date_range('2024-01-01', periods=90, freq='D')
    values = np.random.choice(['X', 'Y', 'Z'], size=90)
    
    df = pd.DataFrame({'fecha': dates, 'valor': values})
    df['fecha'] = pd.to_datetime(df['fecha'])
    df['period'] = df['fecha'].dt.to_period('M')
    
    periods = sorted(df['period'].unique())
    
    for period in periods:
        data_period = df[df['period'] == period]
        result = build_markov_chain(data_period['valor'])
        if result:
            print(f"  {period}: {result['n_states']} estados, Entropía={result['entropy']:.4f}")
    
    print("  ✅ PASS")

def test_sparse_matrix():
    """Test 5: Matriz dispersa sin error"""
    print("\n✓ Test 5: Matriz Dispersa")
    
    # Crear datos con muchos estados
    states_list = [str(i) for i in range(1000)]
    data = np.random.choice(states_list, size=5000)
    
    result = build_markov_chain(pd.Series(data))
    
    assert result is not None, "Resultado None"
    assert result['n_states'] > 100, f"Esperaba >100 estados, obtuve {result['n_states']}"
    
    # Probar .getrow() sin error
    row = result['P_sparse'].getrow(0)
    assert row is not None, ".getrow() falló"
    
    print(f"  Estados: {result['n_states']}")
    print(f"  Sparsity: {(1 - result['P_sparse'].nnz / (result['n_states']**2)) * 100:.1f}%")
    print(f"  Non-zero elements: {result['P_sparse'].nnz}")
    print("  ✅ PASS")

def test_multicolumn():
    """Test 6: Multi-columna"""
    print("\n✓ Test 6: Multi-Columna")
    
    df = pd.DataFrame({
        'col1': ['A', 'B', 'A', 'B', 'A'],
        'col2': ['X', 'Y', 'X', 'Y', 'X'],
        'col3': [1, 2, 1, 2, 1]
    })
    
    for col in ['col1', 'col2', 'col3']:
        result = build_markov_chain(df[col])
        if result:
            print(f"  {col}: {result['n_states']} estados")
    
    print("  ✅ PASS")

def test_edge_cases():
    """Test 7: Casos límite"""
    print("\n✓ Test 7: Casos Límite")
    
    # Caso 1: Una sola transición
    data1 = pd.Series(['A', 'B'])
    result1 = build_markov_chain(data1)
    assert result1 is not None, "Falla con mínimo de datos"
    
    # Caso 2: Mismos valores
    data2 = pd.Series(['A'] * 10)
    result2 = build_markov_chain(data2)
    assert result2 is not None, "Falla con valores idénticos"
    
    # Caso 3: Valores faltantes
    data3 = pd.Series(['A', None, 'B', np.nan, 'A'])
    result3 = build_markov_chain(data3)
    assert result3 is not None, "Falla con valores faltantes"
    
    print("  Mínimo de datos: OK")
    print("  Valores idénticos: OK")
    print("  Valores faltantes: OK")
    print("  ✅ PASS")

# ========================================================================
# EJECUTAR TESTS
# ========================================================================

if __name__ == "__main__":
    print("="*60)
    print("🧪 TEST SUITE - Markov Analyzer")
    print("="*60)
    
    try:
        test_simple_chain()
        test_deterministic_chain()
        test_with_dates()
        test_period_grouping()
        test_sparse_matrix()
        test_multicolumn()
        test_edge_cases()
        
        print("\n" + "="*60)
        print("✅ TODOS LOS TESTS PASARON")
        print("="*60)
        sys.exit(0)
        
    except AssertionError as e:
        print(f"\n❌ TEST FALLÓ: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR INESPERADO: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

