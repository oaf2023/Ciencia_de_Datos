# 📊 NUEVA FUNCIONALIDAD: Agrupación por Período

**Fecha:** 27 de noviembre de 2025  
**Versión:** markov_analyzer_multicolumn.py v2.1  
**Característica:** Análisis temporal por mes, trimestre o semestre

---

## 🎯 Descripción General

Ahora puedes agrupar datos por período temporal y analizar cómo cambia la cadena de Markov en el tiempo:

```
Datos originales (1M filas, 85K estados)
    ↓
Filtrar por rango (Ene 2025 - Dic 2025)
    ↓
Agrupar por: Mes / Trimestre / Semestre
    ↓
Analizar cada período por separado
    ↓
Comparar evolución entre períodos
```

---

## 🎨 Interfaz de Usuario

### Paso 1: Rango de Fechas
```
📅 Filtrado y Agrupación por Período

📆 Columna de fecha: [Fecha Documento ▼]

¿Cómo filtrar?
○ Sin filtro (todos los datos)
● Rango personalizado

📌 Fecha inicio: [01/01/2025]
📌 Fecha fin:   [31/12/2025]

✅ Filas después del filtro: 250,000
```

### Paso 2: Agrupar por Período (NUEVO)
```
🕐 Agrupar por Período (Opcional)

¿Cómo agrupar?
○ Todo (sin agrupar)
● Por mes
○ Por trimestre
○ Por semestre

ℹ️ Períodos disponibles (Mes): 2025-01, 2025-02, ..., 2025-12

Selecciona los meses a analizar:
☑️ 2025-01  ☑️ 2025-02  ☑️ 2025-03 ... ☑️ 2025-12

✅ Seleccionado: 12 meses | Filas: 250,000
```

### Paso 3: Modo de Análisis (NUEVO)
```
🔄 Análisis por Período

¿Analizar por período o todo junto?
● Todo junto
○ Por período (comparación)

[Si selecciona "Por período"]
ℹ️ Se generará un análisis separado para cada mes
```

---

## 📊 Estructura de Tabs Dinámicos

### Modo: "Todo junto"
```
Tabs: [📊 columna1] [📊 columna2] [📊 columna3] [🔄 Comparación]

- Análisis usual por columna
- Comparación entre columnas (igual que antes)
```

### Modo: "Por período (comparación)" ← NUEVO
```
Tabs: [📊 columna1] [📊 columna2] [📊 columna3] 
      [📅 2025-01] [📅 2025-02] [📅 2025-03] ... [📅 2025-12]
      [🔄 Comparación]

- Análisis individual por columna (todo el rango)
- Análisis individual por período (todas las columnas)
- Tab de comparación: Matriz de entropía por columna/período
- Gráfico: Evolución de entropía en el tiempo
```

---

## 🔍 Ejemplo Práctico: Análisis de Pedidos

### Escenario
```
CSV: pedidos_2025.csv
Columnas: fecha_documento, estado_pedido, estado_pago, estado_envio
Filas: 250,000
Período: Enero - Diciembre 2025
```

### Paso 1: Configurar rango y período
```
Filtrar: 01/01/2025 - 31/12/2025
Agrupar: Por mes
Períodos: 2025-01 a 2025-12 (todos seleccionados)
```

### Paso 2: Elegir columnas y modo
```
Columnas: ☑️ estado_pedido, ☑️ estado_pago, ☑️ estado_envio
Modo: Por período (comparación)
```

### Paso 3: Resultados

#### Tab: "📊 estado_pedido"
- Análisis Markov de TODO el año 2025
- Matriz P, distribución π, gráfo, simulaciones
- Entropía anual

#### Tab: "📊 estado_pago"
- Similar para estado_pago (año completo)

#### Tab: "📅 2025-01" (Enero)
```
Tabla: Entropía por Columna (Enero)

| Columna | Estados | Entropía | π máxima |
|---------|---------|----------|----------|
| estado_pedido | 8 | 1.234 | 0.45 |
| estado_pago | 5 | 0.892 | 0.60 |
| estado_envio | 6 | 1.567 | 0.35 |
```

#### Tab: "📅 2025-02" (Febrero)
- Similar a Enero, pero con datos de Febrero

#### ... (Meses 3-12)

#### Tab: "🔄 Comparación"
```
Tabla: Entropía por Columna y Período

| Columna | 2025-01 | 2025-02 | 2025-03 | ... | 2025-12 |
|---------|---------|---------|---------|-----|---------|
| estado_pedido | 1.234 | 1.156 | 1.389 | ... | 1.101 |
| estado_pago | 0.892 | 0.945 | 0.876 | ... | 0.934 |
| estado_envio | 1.567 | 1.623 | 1.489 | ... | 1.702 |

Gráfico: Líneas que muestran evolución temporal de entropía
```

---

## 💡 Casos de Uso

### 1. Detectar Cambios Estacionales
```
¿La entropía de "estado_pedido" varía entre meses?
→ Posible cambio estacional en comportamiento de clientes
```

### 2. Evaluar Mejoras Operacionales
```
¿La entropía disminuyó en Marzo?
→ Implementación de mejora en Marzo mostró resultados
```

### 3. Identificar Anomalías
```
¿Pico anómalo de entropía en un mes?
→ Evento especial, campaña, o problema operacional
```

### 4. Comparar Períodos
```
¿Cuál trimestre tuvo mejor convergencia?
→ Trimestre Q2 vs Q3 comparación
```

---

## 🎯 Opciones de Agrupación

### 1. "Todo (sin agrupar)"
```
- Ignora período
- Usa todas las filas del rango de fechas
- Análisis uniforme
- Resultado: 1 análisis general
```

### 2. "Por mes"
```
- Agrupa por mes (YYYY-MM)
- Ej: 2025-01, 2025-02, ..., 2025-12
- Granularidad: Mes
- Tabs generados: 1 por cada mes
```

### 3. "Por trimestre"
```
- Agrupa por trimestre (YYYY-QN)
- Ej: 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4
- Granularidad: Trimestre (3 meses)
- Tabs generados: 1 por cada trimestre
```

### 4. "Por semestre"
```
- Agrupa por semestre (YYYY-SN)
- Ej: 2025-S1 (Ene-Jun), 2025-S2 (Jul-Dic)
- Granularidad: Semestre (6 meses)
- Tabs generados: 1 por cada semestre
```

---

## 📈 Gráfico de Comparación

### Visualización
```
Líneas de Evolución (uno por columna):

Entropía
  │
  │     ╱─╲    ╱─╲    ╱─╲
  │ ───╱───╲──╱───╲──╱───╲─── estado_pedido
  │    
  │        ╱╲    ╱╲    ╱╲
  │ ──────╱──╲──╱──╲──╱──╲─── estado_pago
  │
  │    ╱╲  ╱╲  ╱╲  ╱╲  ╱╲
  │ ──╱──╲╱──╲╱──╲╱──╲╱──╲── estado_envio
  │
  └────────────────────────────── Mes
    En  Feb Mar Abr May Jun Jul...
```

**Interpretación:**
- Línea hacia arriba = Mayor caos (más transiciones equiprobables)
- Línea hacia abajo = Menos caos (transiciones concentradas)
- Intersecciones = Períodos donde columnas tienen similar complejidad

---

## 🔧 Implementación Técnica

### Detección Automática de Fechas
```python
date_columns = []
for col in df.columns:
    try:
        pd.to_datetime(df[col], errors='coerce')
        if is_datetime_type(df[col]):
            date_columns.append(col)
    except:
        pass
```

### Creación de Período
```python
# Por mes
df['Período'] = df['Fecha'].dt.to_period('M').astype(str)
# Resultado: "2025-01", "2025-02", ...

# Por trimestre
df['Período'] = df['Fecha'].dt.to_period('Q').astype(str)
# Resultado: "2025Q1", "2025Q2", ...

# Por semestre (manual)
df['Período'] = df['Fecha'].dt.year.astype(str) + '-' + \
                (1 + (df['Fecha'].dt.month - 1) // 6).astype(str).map(lambda x: 'S' + x)
# Resultado: "2025-S1", "2025-S2", ...
```

### Análisis por Período
```python
period_results = {}
for period in selected_periods:
    df_period = df[df['Período'] == period]
    
    for col in selected_cols:
        markov_data = build_markov_chain(df_period[col], col)
        period_results[period][col] = markov_data
```

### Matriz de Comparación
```python
comparison_matrix = []
for col in selected_cols:
    row = {'Columna': col}
    for period in periods:
        row[period] = period_results[period][col]['entropy']
    comparison_matrix.append(row)

df_comparison = pd.DataFrame(comparison_matrix)
```

---

## ✅ Cambios Realizados

| Componente | Cambio |
|-----------|--------|
| **Interfaz** | ✅ Radio buttons para agrupar (Todo/Mes/Trimestre/Semestre) |
| **Lógica** | ✅ Crear columna "Período" con pd.Period |
| **Selección** | ✅ Multi-select para períodos disponibles |
| **Tabs** | ✅ Tabs dinámicos según modo (por columna + por período) |
| **Análisis** | ✅ build_markov_chain se ejecuta por período |
| **Comparación** | ✅ Matriz de entropía por columna/período |
| **Gráfico** | ✅ Líneas de evolución temporal |

---

## 🚀 Cómo Usar

1. **Upload CSV**
   ```
   Click "Browse files" → Selecciona CSV
   ```

2. **Configurar rango**
   ```
   Selecciona columna de fecha
   Elige "Rango personalizado"
   Ingresa Fecha inicio y Fecha fin
   ```

3. **Agrupar por período**
   ```
   Selecciona: Por mes / Por trimestre / Por semestre
   Multi-select: Elige qué períodos analizar
   ```

4. **Seleccionar columnas**
   ```
   Multi-select: Elige 2+ columnas para comparar
   ```

5. **Elegir modo de análisis**
   ```
   "Por período (comparación)" para ver evolución temporal
   ```

6. **Explorar resultados**
   ```
   Tabs por columna: Análisis individual
   Tabs por período: Métricas por período
   Tab Comparación: Gráfico de evolución
   ```

---

## 📊 Ventajas

- ✅ **Análisis temporal:** Ver cómo cambia Markov en el tiempo
- ✅ **Granularidad flexible:** Mes, trimestre o semestre
- ✅ **Comparación visual:** Gráficos de evolución
- ✅ **Detección de anomalías:** Identificar cambios bruscos
- ✅ **Export simple:** Descargar matriz de comparación

---

## 🔮 Próximas Mejoras

1. **Predicción:** Forecasting de entropía para próximos períodos
2. **Análisis de tendencia:** Calcular pendiente de cambio
3. **Estadísticas:** p-values para diferencias significativas
4. **Clustering:** Agrupar períodos similares
5. **Filtros adicionales:** Combinar fecha + categoría

---

## 📁 Fichero Modificado

- `markov_analyzer_multicolumn.py` (v2.1)
  - ✅ Detección automática de fechas
  - ✅ Radio buttons para agrupación
  - ✅ Creación de columna "Período"
  - ✅ Análisis por período
  - ✅ Matriz de comparación temporal
  - ✅ Gráfico de evolución

---

**Status:** ✅ LISTO PARA USAR

Ejecuta:
```powershell
.\run_markov_multicolumn.ps1
```

Luego sube un CSV con columna de fecha y selecciona "Por período (comparación)". 🎉
