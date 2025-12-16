# 🚀 Guía Rápida - Analizador de Markov

## Instalación

```powershell
cd "c:\Ciencia de Datos"
pip install -r requirements_markov.txt
```

## Ejecutar la App

```powershell
streamlit run markov_analyzer_multicolumn.py
```

Abrirá `http://localhost:8501`

## Flujo de Uso

### 📁 Paso 1: Cargar Datos
1. Sube un CSV
2. La app detecta automáticamente columnas de fecha
3. Ajusta el rango de fechas si necesario

### ⚙️ Paso 2: Configurar
- **Estrategia Sparse**: 
  - `full_sparse` (defecto, para <100K estados)
  - `grouping` (contar transiciones)
  - `top_n` (solo top N transiciones)

- **Período** (opcional):
  - Mes, Trimestre o Semestre
  - Solo disponible si hay columna de fecha

### 🏃 Paso 3: Analizar
- Selecciona 1+ columnas
- Elige modo (tradicional o por período)
- Haz clic en "▶️ Ejecutar análisis"

## Resultados

### Modo Tradicional (sin período)
```
├── Pestaña 1: Columna A
│   ├── Métricas (4 cards)
│   ├── Distribución Estacionaria (π)
│   ├── Matriz de Transición (P)
│   ├── Grafo de Transiciones
│   ├── Simulaciones
│   └── Convergencia (P^n)
├── Pestaña 2: Columna B
│   └── [Mismo contenido]
└── Comparación
    ├── Tabla: Entropía por columna
    └── Gráfico: Barras de entropía
```

### Modo Por Período
```
├── Pestaña 0: General (todas fechas)
│   └── [Análisis completo]
├── Pestaña 1: Período 1
│   └── [Análisis completo]
├── Pestaña 2: Período 2
│   └── [Análisis completo]
└── Comparación
    ├── Tabla: Entropía por período
    └── Gráfico: Evolución temporal
```

## Ejemplos de Datos

### CSV Estructura Recomendada
```
fecha,producto,estado,vendedor
2024-01-01,A,Activo,Juan
2024-01-02,B,Inactivo,María
2024-01-03,A,Activo,Juan
```

### Columnas Detectadas Automáticamente
- Fechas: `fecha`, `date`, `time`, `timestamp`
- Datos: Cualquier columna de texto o números

## Consejos de Uso

### 🎯 Para Datos Pequeños (<1000 filas)
- Usa `full_sparse`
- Análisis tradicional es más rápido

### 🚀 Para Datos Grandes (>100K filas)
- Considera filtrar por fecha primero
- Usa `grouping` o `top_n`
- Analiza por período en lugar de todo junto

### 🔍 Interpretación de Resultados

| Métrica | Bajo | Medio | Alto |
|---|---|---|---|
| **Entropía** | Patrón claro | Mixto | Muy aleatorio |
| **Estados** | Pocos valores | Moderado | Muchos únicos |
| **Transiciones** | Pocas rutas | Varias | Muchas posibles |

### 💡 Casos de Uso

**1. Análisis de Vendedores:**
- Columna: Estado del vendedor
- Período: Mes
- Resultado: ¿Cambia el comportamiento mes a mes?

**2. Patrones de Compra:**
- Columna: Producto
- Modo: Tradicional
- Resultado: ¿Qué secuencias son comunes?

**3. Evolución Temporal:**
- Columna: Estado de proyecto
- Período: Trimestre
- Resultado: ¿Mejora la estabilidad?

## Troubleshooting

### ❌ "No se pudo convertir la columna de fecha"
→ Verifica que la fecha esté en formato reconocible (ISO, DD/MM/YYYY, etc.)

### ❌ "MemoryError"
→ Usa `grouping` o `top_n`, o filtra el rango de fechas más

### ❌ No aparecen gráficos
→ Asegúrate de que la columna tiene suficientes valores únicos (mín. 2)

### ❌ Simulaciones dan error
→ La cadena podría no ser ergódica; intenta cambiar el estado inicial

## Archivos Generados

| Archivo | Descripción |
|---|---|
| `markov_analyzer_multicolumn.py` | App principal |
| `requirements_markov.txt` | Dependencias |
| `CHAT01_HISTORIAL_COMPLETO.md` | Historial completo del proyecto |
| `FIX_VISUALIZACIONES_PERIODO.md` | Últimos cambios |

## Contacto / Soporte

Si encuentras un issue:
1. Verifica la estructura del CSV
2. Prueba con un CSV más pequeño
3. Revisa los logs de Streamlit

---

**Última actualización:** 2025-01-16  
**Versión:** 2.1.0 (Con análisis por período)  
**Status:** ✅ En producción

