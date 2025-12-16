# 🔗 Markov Chain Analyzer v2.1

> **Herramienta interactiva para análisis de cadenas de Markov con soporte para análisis temporal y multi-columna**

![Status](https://img.shields.io/badge/Status-Production%20Ready-green) ![Version](https://img.shields.io/badge/Version-2.1.0-blue) ![Tests](https://img.shields.io/badge/Tests-7%2F7%20PASS-brightgreen)

## 🚀 Inicio Rápido

### 1. Instalar Dependencias
```powershell
cd "c:\Ciencia de Datos"
pip install -r requirements_markov.txt
```

### 2. Ejecutar la Aplicación
```powershell
streamlit run markov_analyzer_multicolumn.py
```

Se abrirá automáticamente en `http://localhost:8501`

### 3. Cargar Datos y Analizar
1. Sube un CSV
2. Selecciona columnas para analizar
3. (Opcional) Configura período si hay fechas
4. Haz clic en "▶️ Ejecutar análisis"

## 📊 ¿Qué es una Cadena de Markov?

Una **cadena de Markov** es un proceso estocástico donde el siguiente estado depende solo del estado actual (sin memoria del pasado).

### Ejemplo Real
```
Secuencia de estados: A → B → A → A → B → C → B → A
                     
P(B|A) = Probabilidad de que después de A venga B
π(A)   = Probabilidad a largo plazo de estar en A
```

### Aplicaciones
- 📊 Análisis de comportamiento de clientes
- 🌤️ Predicción de patrones climáticos
- 🎮 Sistemas de IA en videojuegos
- 📈 Modelado financiero
- 🔬 Biología molecular

## 📁 Estructura de Archivos

```
c:\Ciencia de Datos\
├── markov_analyzer_multicolumn.py       (App principal)
├── test_markov.py                       (Tests unitarios)
├── requirements_markov.txt              (Dependencias)
├── GUIA_RAPIDA_MARKOV.md               (Manual de usuario)
├── RESUMEN_FINAL_v2.1.md               (Resumen completo)
├── FIX_VISUALIZACIONES_PERIODO.md      (Detalles del fix)
├── CHANGELOG_FIX_DETALLADO.md          (Cambios específicos)
└── README.md                            (Este archivo)
```

## 🎯 Funcionalidades Principales

### ✅ Análisis Tradicional
Selecciona columnas y el sistema crea cadenas de Markov individuales

```
Entrada: CSV con columnas [A, B, C]
         ↓
Salida:  3 análisis independientes (uno por columna)
         + 1 tabla comparativa
```

### ✅ Análisis por Período
Agrupa datos por mes, trimestre o semestre para ver evolución temporal

```
Entrada: CSV con columna fecha + período (mes)
         ↓
Salida:  1 análisis general + N análisis por período
         + 1 tabla + gráfico de evolución
```

### ✅ Optimización para Datos Grandes
- **Sparse Matrix**: Soporta 100K+ estados sin MemoryError
- **Top-N Filtering**: Solo mantiene top N transiciones
- **Grouping**: Agrupa transiciones por frecuencia

## 📊 Visualizaciones por Análisis

Cada análisis incluye **6 visualizaciones principales**:

1. **📊 Métricas** - 4 cards: Estados, Transiciones, Entropía, Longitud
2. **📈 Distribución Estacionaria (π)** - Gráfico + tabla expandible
3. **🔗 Matriz de Transición (P)** - Heatmap de top-15 estados
4. **🕸️ Grafo de Transiciones** - NetworkX dirigido
5. **🎲 Simulaciones** - Distribución final desde N random walks
6. **📉 Convergencia** - Evolución de P^n

## 💡 Ejemplos de Uso

### Caso 1: Análisis de Estados de Venta
```
CSV: [fecha, producto, estado_venta]
     2024-01-01, A, En_Progreso
     2024-01-02, B, Cerrada
     2024-01-03, A, En_Progreso
     ...

Análisis: ¿Qué secuencias de estados son comunes?
          ¿Cuál es la entropía (incertidumbre)?
```

### Caso 2: Comparación Temporal de Patrones
```
CSV: [fecha, categoría, valor]
     2024-01-01, X, 1
     2024-01-02, Y, 2
     2024-01-03, X, 1
     ...

Análisis: Período = Mes
          ¿Cambia el patrón mes a mes?
          ¿Mejora/empeora la estabilidad?
```

### Caso 3: Multi-Columna
```
CSV: [fecha, vendedor, estado, producto]

Análisis: Comparar patrones entre:
          - Vendedor A vs B vs C
          - Productos X vs Y vs Z
          - Estados Activo vs Inactivo
```

## 🧪 Testing

### Ejecutar Tests
```powershell
python test_markov.py
```

### Resultados (7/7 PASS ✅)
```
✓ Test 1: Cadena Simple
✓ Test 2: Cadena Determinística
✓ Test 3: Datos con Fechas
✓ Test 4: Agrupación por Período
✓ Test 5: Matriz Dispersa (1000 estados)
✓ Test 6: Multi-Columna
✓ Test 7: Casos Límite
```

## 🔧 Configuración Avanzada

### Estrategia Sparse
- **full_sparse** (default): Mantiene todos los estados
- **grouping**: Agrupa por frecuencia
- **top_n**: Solo top N transiciones

### Periodo
- **Mes**: Agrupa por mes (M)
- **Trimestre**: Agrupa por trimestre (Q)
- **Semestre**: Agrupa por semestre (6M)

## 📈 Performance

### Benchmarks Esperados
| Tamaño | Modo | Tiempo |
|--------|------|--------|
| <10K filas | Tradicional | <2s |
| 10K-100K | Tradicional | 2-5s |
| 100K-1M | Período | 5-15s |
| 1M+ | Período (top_n) | 15-60s |

## 🐛 Resolución de Problemas

### Error: "MemoryError"
**Solución**: Usar `grouping` o `top_n`, o filtrar por fecha

### Error: "No se pudo convertir la columna de fecha"
**Solución**: Verificar formato de fecha (ISO, DD/MM/YYYY, etc)

### Error: "No aparecen gráficos"
**Solución**: Verificar que la columna tenga suficientes valores únicos

## 📚 Documentación Completa

| Documento | Contenido |
|-----------|----------|
| **GUIA_RAPIDA_MARKOV.md** | Manual de usuario con ejemplos |
| **RESUMEN_FINAL_v2.1.md** | Resumen técnico completo |
| **FIX_VISUALIZACIONES_PERIODO.md** | Detalles del último fix |
| **CHANGELOG_FIX_DETALLADO.md** | Comparación antes/después |

## 🔍 Conceptos Clave

### Distribución Estacionaria (π)
```
π*P = π
```
Estado límite donde la probabilidad no cambia más.
A largo plazo, probabilidad de estar en cada estado.

### Entropía
```
H = -Σ p(i) * log2(p(i))
```
- H=0: Determinístico (siempre el mismo resultado)
- H=alto: Muy aleatorio (equiprobable)

### Matriz de Transición (P)
```
P[i,j] = Probabilidad de ir de estado i a j en 1 paso
         Cada fila suma a 1.0
```

## 🚦 Status de Desarrollo

| Feature | Status | Nota |
|---------|--------|------|
| Análisis básico | ✅ Complete | |
| Multi-columna | ✅ Complete | |
| Período (temporal) | ✅ Complete | **v2.1** |
| Visualizaciones | ✅ Complete | **Fixed v2.1** |
| Tests | ✅ Complete | 7/7 PASS |
| Docs | ✅ Complete | |
| Export (CSV/Excel) | 🔲 Planned | |
| API REST | 🔲 Planned | |

## 📝 Versiones

| Versión | Cambios | Status |
|---------|---------|--------|
| 1.0 | Markov básico | Archived |
| 1.5 | Multi-columna | Archived |
| 2.0 | Período + filtrado | ❌ Issues |
| **2.1** | **FIX visualizaciones** | **✅ ACTUAL** |

## 🎓 Autor & Contribuidores

- **Asistente IA**: Desarrollo e implementación
- **Usuario**: Especificaciones y validación

## 📄 Licencia

MIT License - Libre para uso personal y comercial

## 🤝 Soporte

Para reportar issues o sugerencias:
1. Verifica los archivos de documentación
2. Ejecuta `test_markov.py` para validar
3. Revisa `CHANGELOG_FIX_DETALLADO.md` para cambios recientes

---

**Última actualización:** 2025-01-16  
**Versión:** 2.1.0 ✅  
**Status:** Production Ready  

