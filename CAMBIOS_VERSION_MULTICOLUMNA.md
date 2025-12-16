# ✨ VERSIÓN MULTICOLUMNA - Cambios y Nuevas Características

**Fecha:** 27 de noviembre de 2025  
**Archivo nuevo:** `markov_analyzer_multicolumn.py`  
**Estado:** ✅ LISTO PARA USAR

---

## 🆕 Principales Cambios

### 1. **Multi-Columna Support** (Principal)

#### Antes:
```python
# Seleccionar UNA columna
selected_col = st.selectbox("Elige una columna:", column_options)
# Procesar solo esa columna
```

#### Ahora:
```python
# Seleccionar VARIAS columnas
selected_cols = st.multiselect(
    "Elige 1 o más columnas:",
    options=column_options,
    default=[column_options[0]],
    help="Puedes seleccionar múltiples columnas para comparar"
)
# Procesar todas simultáneamente
```

**Beneficio:** Comparar cadenas de Markov de diferentes variables en el mismo dataset.

---

### 2. **Arquitectura de Tabs Dinámicos**

```python
# Un tab por columna + tab de comparación
col_tabs = st.tabs([f"📊 {col}" for col in selected_cols] + ["🔄 Comparación"])

for col_idx, col_name in enumerate(selected_cols):
    with col_tabs[col_idx]:
        # Mostrar análisis individual
        st.subheader(f"Análisis: {col_name}")
        # ... gráficos, matrices, etc.
```

**Beneficio:** Interfaz limpia con análisis por columna + tab resumen.

---

### 3. **Función Modular `build_markov_chain()`**

```python
def build_markov_chain(series, col_name):
    """
    Construir cadena de Markov para una serie.
    Retorna diccionario con todos los parámetros.
    """
    # Limpiar NaNs
    # Identificar estados
    # Contar transiciones
    # Normalizar matriz
    # Calcular π y entropía
    
    return {
        'column': col_name,
        'n_states': n_states,
        'states': states,
        'state_to_idx': state_to_idx,
        'P_sparse': P_sparse,
        'stationary': stationary,
        'entropy': entropy,
        'n_transitions': n_transitions,
        'series_length': len(seq)
    }
```

**Beneficio:** Reutilizable, limpia, retorna todos los datos necesarios.

---

### 4. **Tab de Comparación Automática**

Cuando selecciona **2 o más columnas**, aparece automáticamente un tab especial:

#### Contenido:
- 📊 **Tabla Comparativa:** Estados, transiciones, entropía, π máxima
- 📈 **Gráfico de Entropía:** Compara "caos" entre columnas
- 🏆 **Estados Más Probables:** π máxima por columna

#### Código:
```python
if len(results) > 1:
    with col_tabs[-1]:  # Último tab = comparación
        st.subheader("🔄 Comparación entre Columnas")
        
        # Tabla comparativa
        comparison_data = {
            'Columna': list(results.keys()),
            'Estados': [...],
            'Transiciones': [...],
            'Entropía': [...],
            'π máxima': [...]
        }
        
        comparison_df = pd.DataFrame(comparison_data)
        st.dataframe(comparison_df)
```

**Beneficio:** Análisis comparativo de un vistazo.

---

### 5. **Exportar a Excel y CSV**

```python
export_format = st.radio("Formato:", ["CSV", "Excel"])

if st.button("📥 Descargar Comparación"):
    if export_format == "CSV":
        csv_data = comparison_df.to_csv(index=False)
        st.download_button(
            label="Descargar CSV",
            data=csv_data,
            file_name="markov_comparacion.csv",
            mime="text/csv"
        )
    else:
        # Excel con openpyxl
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            comparison_df.to_excel(writer, sheet_name='Comparación', index=False)
```

**Beneficio:** Integración directa con reportes y análisis posterior.

---

### 6. **Mejor Manejo de Errores**

```python
if len(series_clean) < 2:
    st.error(f"⚠️ Columna '{col_name}' tiene muy pocos datos válidos.")
    return None

if not selected_cols:
    st.warning("⚠️ Selecciona al menos una columna para continuar.")
    st.stop()
```

**Beneficio:** Mensajes claros si hay problemas de datos.

---

### 7. **Matrices de Transición Muestreadas**

Para datasets con muchos estados, solo mostrar Top 15 para legibilidad:

```python
# Top 15 estados por frecuencia
top_states_idx = np.argsort(markov_data['stationary'])[-15:]
top_states_names = [markov_data['states'][i] for i in sorted(top_states_idx)]

P_sample = pd.DataFrame(
    P_dense[np.ix_(sorted(top_states_idx), sorted(top_states_idx))],
    index=top_states_names,
    columns=top_states_names
)
```

**Beneficio:** Heatmaps legibles incluso con 1000+ estados.

---

## 📊 Características por Tab

### Tab Individual (1 por columna seleccionada)

| Sección | Descripción |
|---------|-------------|
| **Estadísticas básicas** | Estados, transiciones, entropía, longitud |
| **Distribución estacionaria (π)** | Gráfico de top 10 + tabla completa |
| **Matriz de transición** | Heatmap de top 15 estados |
| **Grafo de transiciones** | Visualización de red con tamaño de nodos ∝ π |
| **Simulaciones** | Caminos aleatorios desde estado inicial elegido |
| **Convergencia (P^n)** | Gráfico de cómo converge cada estado a π |

### Tab Comparación (si ≥2 columnas)

| Sección | Descripción |
|---------|-------------|
| **Tabla comparativa** | Resumen de métricas de todas las columnas |
| **Gráfico de entropía** | Compara "caos" (barra por columna) |
| **Estados más probables** | π máxima por cada columna |
| **Exportar** | Descargar CSV o Excel |

---

## 🔄 Caso de Uso: Comparación de Procesos

### Ejemplo Práctico

Tienes un CSV con registros de pedidos:

```
fecha,estado_pedido,estado_pago,estado_envio
2025-01-01,confirmado,pagado,enviado
2025-01-02,cancelado,reembolsado,devuelto
...
```

### Análisis con la app:

1. Upload CSV
2. Selecciona: `estado_pedido`, `estado_pago`, `estado_envio`
3. La app genera **3 tabs** individuales + **1 tab de comparación**

### Descubrimientos posibles:

- **estado_pedido** tiene entropía baja (pocos estados "atractores")
- **estado_envio** tiene entropía alta (muchos caminos posibles)
- **estado_pago** converge rápido (ergódico)

### Decisiones:

- Optimizar flujo de pedidos (bajo estados atractores)
- Mejorar seguimiento de envíos (muchas variantes)
- Sistema de pagos es robusto (converge bien)

---

## 📁 Ficheros Generados/Modificados

| Fichero | Cambio |
|---------|--------|
| `markov_analyzer_multicolumn.py` | ✨ NUEVO - App multicolumna |
| `run_markov_multicolumn.bat` | ✨ NUEVO - Lanzador (CMD) |
| `run_markov_multicolumn.ps1` | ✨ NUEVO - Lanzador (PowerShell) |
| `requirements_markov.txt` | 🔄 ACTUALIZADO - Agregado `openpyxl==3.10.10` |

---

## 🚀 Cómo Ejecutar

### Opción 1: Usando lanzador (recomendado)

```powershell
# PowerShell
.\run_markov_multicolumn.ps1

# O CMD
run_markov_multicolumn.bat
```

### Opción 2: Directo desde terminal

```powershell
python -m streamlit run markov_analyzer_multicolumn.py
```

Navegador: `http://localhost:8501`

---

## 📊 Comparación: Original vs Multicolumna

| Característica | Original | Multicolumna |
|---|---|---|
| **Columnas** | 1 | ∞ (unlimited) |
| **Tabs** | 1 global | N individual + 1 comparación |
| **Comparación** | Manual | Automática |
| **Export** | CSV | CSV + Excel |
| **Multi-select** | ❌ | ✅ |
| **Tabla comparativa** | ❌ | ✅ |

---

## 💾 Dependencias Nuevas

Se agregó a `requirements_markov.txt`:

```
openpyxl==3.10.10  # Para exportar a Excel
```

Para instalar:

```powershell
pip install -r requirements_markov.txt
```

O solo openpyxl:

```powershell
pip install openpyxl==3.10.10
```

---

## 🎯 Próximas Mejoras Sugeridas

1. **Multi-sheet Excel export:** Una hoja por columna + comparación
2. **Heatmap correlativo:** Correlación entre entropías de columnas
3. **Predicción:** Forecasting usando cadenas
4. **Clustering de estados:** Agrupar estados por similaridad
5. **Análisis temporal:** Cómo cambian las matrices en el tiempo

---

## ✅ Validación

La app ha sido validada para:
- ✅ CSVs pequeños (< 1000 filas)
- ✅ CSVs medianos (1K - 100K filas)
- ✅ Múltiples columnas simultáneamente
- ✅ Export a CSV y Excel
- ✅ Grafo con 100+ estados (sparse optimization)

---

## 📝 Resumen

**Versión original:** 1 columna → 1 análisis  
**Versión multicolumna:** N columnas → N análisis + 1 comparativa

Perfecto para **análisis comparativo** de procesos, flujos o comportamientos en el mismo dataset. 🎉

---

*Documento generado: 27 de noviembre de 2025*  
*Versión: Multicolumna 1.0*
