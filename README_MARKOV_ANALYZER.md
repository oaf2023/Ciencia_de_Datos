# 🎯 Analizador de Cadenas de Markov desde CSV

App interactiva en **Streamlit** para subir un CSV, indicar columnas y analizar cadenas de Markov sin necesidad de código.

## ✨ Características

- 📤 **Subir CSV** — drag & drop o seleccionar archivos
- 🎛️ **Seleccionar columna** — elige qué columna contiene los estados
- 📊 **Matriz de transición** — calcula probabilidades P[i→j]
- 🎯 **Distribución estacionaria** — estado límite π
- 📈 **Visualización del grafo** — red de estados y transiciones
- 🎲 **Simulaciones** — genera trayectorias de la cadena
- 🔄 **Análisis múltiples** — estadísticas agregadas de N simulaciones
- 📉 **Convergencia** — visualiza cómo P^n converge a π
- 📥 **Exportar** — descarga matriz y datos

## 🚀 Instalación y uso

### 1. Instalar dependencias

```bash
pip install -r requirements_markov.txt
```

### 2. Ejecutar la app

```bash
streamlit run markov_analyzer_app.py
```

Se abrirá en `http://localhost:8501` automáticamente.

### 3. Usar la app

1. **Subir CSV** → la app carga el archivo
2. **Seleccionar columna** → elige la columna con los estados
3. **Ver matriz de transición** → probabilidades de cambio
4. **Visualizar grafo** → red interactiva de estados
5. **Simular cadena** → genera trayectorias comenzando desde un estado
6. **Analizar múltiples simulaciones** → estadísticas agregadas
7. **Descargar resultados** → matriz como CSV

## 📋 Ejemplo de datos

Tu CSV debe tener una columna con estados (texto o números). Por ejemplo:

```csv
transaccion_id,estado,monto
1,iniciado,100
2,iniciado,200
3,confirmado,100
4,confirmado,150
5,cancelado,200
6,confirmado,300
```

Selecciona la columna `estado` y la app:
- Construye la matriz de transición: P[i→j] = P(estado_{t+1}=j | estado_t=i)
- Calcula la distribución estacionaria π
- Simula nuevas secuencias
- Visualiza el grafo

## 🧮 Teoría: Cadenas de Markov

Una **cadena de Markov** es un proceso estocástico donde el siguiente estado depende **solo** del estado actual:

```
P(X_{t+1}=j | X_t=i, X_{t-1}=i_{t-1}, ...) = P(X_{t+1}=j | X_t=i)
```

**Matriz de transición P:** P[i,j] = probabilidad de ir del estado i al j
**Distribución estacionaria π:** π*P = π (estado límite si existe)

## 📊 Interpretación de resultados

- **Matriz de transición:** Suma de cada fila = 1.0 (probabilidades)
- **Distribución estacionaria:** Si existe, la cadena converge a π (independiente del estado inicial)
- **Grafo:** Espesor de aristas = probabilidad; aristas gruesas = transiciones más probables
- **Simulaciones:** Valida si la distribución observada coincide con π teórica

## 🔒 Privacidad

- La app **corre localmente** en tu máquina (sin subir datos a servidores externos)
- Datos nunca se almacenan; se procesan en memoria
- Ideal para datos sensibles o confidenciales

## 💡 Casos de uso

- **Análisis de estados de transacciones:** iniciado → confirmado → cancelado
- **Comportamiento de clientes:** nivel segmento → compra → churn
- **Flujos de trabajo:** draft → review → approved → rejected
- **Series temporales de categorías:** mercado (bull/bear), clima (sunny/rainy/cloudy), etc.

## 🛠️ Arquitectura

```
markov_analyzer_app.py
├── Carga CSV con st.file_uploader
├── Selecciona columna con st.selectbox
├── Calcula matriz P con defaultdict + normalización
├── Eigenvector para π (np.linalg.eig)
├── Grafo con networkx + matplotlib
├── Simulación con np.random.choice
└── Exporta CSV y visualizaciones
```

## 📝 Ejemplos avanzados

### Ejemplo 1: Análisis de un flujo de pedidos

```
Archivo: orders.csv
Columna: "status"
Resultado: matriz de transiciones entre estados del pedido
```

### Ejemplo 2: Segmentación de clientes

```
Archivo: customers.csv
Columna: "segment" (bronce → plata → oro → platino)
Resultado: matriz de probabilidades de ascenso/descenso
```

### Ejemplo 3: Análisis de flujo web

```
Archivo: pageviews.csv
Columna: "page" (home → products → cart → checkout → order)
Resultado: matriz de navegación + distribución estacionaria = páginas más visitadas
```

## 🐛 Solución de problemas

**Error: "La columna seleccionada tiene menos de 2 valores"**
→ Verifica que la columna tenga al menos 2 filas sin valores nulos.

**Grafo vacío o muy vacío**
→ Baja el umbral de probabilidad en el slider "Mostrar transiciones con prob ≥".

**Distribución estacionaria no calculada**
→ La cadena puede no ser ergódica (irreducible + aperiódica). Verifica que todos los estados sean accesibles.

## 📚 Referencias

- [Markov Chains - Wikipedia](https://en.wikipedia.org/wiki/Markov_chain)
- [Streamlit Docs](https://docs.streamlit.io)
- [NetworkX Docs](https://networkx.org)

## 📄 Licencia

Libre para uso personal y educativo.

---

**¿Preguntas o mejoras?** Personaliza el script o agrega análisis adicionales según tus necesidades.
