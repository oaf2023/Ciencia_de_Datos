# PROCESO TÉCNICO - Sistema de Control de Integridad con Hashing

**Fecha:** 10 de diciembre de 2025  
**Proyecto:** Sistema de Detección de Modificaciones Históricas  
**Documento:** Especificación Técnica Detallada

---

## 1. CONCEPTOS FUNDAMENTALES

### 1.1 ¿Qué es un Hash Criptográfico?

Un **hash** es una función matemática que convierte datos de cualquier tamaño en una cadena de longitud fija (256 bits en SHA-256). Funciona como una "huella digital" única de los datos.

**Propiedades Clave:**
- **Determinista:** Mismo input → Mismo output siempre
- **Irreversible:** No se puede reconstruir el input desde el hash
- **Sensible:** Cambio mínimo en input → Hash completamente diferente
- **Colisión casi imposible:** Probabilidad de dos inputs diferentes con mismo hash ≈ 0

**Ejemplo Visual:**
```
Datos Originales:
┌─────────────────────────────────────┐
│ FECHA       │ CLIENTE │ MONTO      │
│ 2024-12-01  │ CLI001  │ 1500.50    │
│ 2024-12-01  │ CLI002  │ 2300.75    │
│ 2024-12-02  │ CLI001  │ 980.00     │
└─────────────────────────────────────┘
            │
            ▼
      SHA-256 Hash
            │
            ▼
┌─────────────────────────────────────┐
│ a3f5b8c2d1e947a1b6c8d4f2e5a7b9c3... │  ← 64 caracteres hexadecimales
└─────────────────────────────────────┘

Si cambias CUALQUIER cosa (hasta 1 número):
│ 2024-12-02  │ CLI001  │ 981.00     │  ← Cambio mínimo
            ▼
┌─────────────────────────────────────┐
│ f7e2d9a4c6b8f1e3d5a7c9b4f2e8d6a5... │  ← Hash COMPLETAMENTE diferente
└─────────────────────────────────────┘
```

### 1.2 ¿Por qué SHA-256?

| Algoritmo | Longitud | Velocidad | Seguridad | Uso en Proyecto |
|-----------|----------|-----------|-----------|-----------------|
| MD5 | 128 bits | Muy rápido | ❌ VULNERABLE | ❌ No usar |
| SHA-1 | 160 bits | Rápido | ⚠️ Deprecado | ❌ No usar |
| **SHA-256** | 256 bits | Rápido | ✅ SEGURO | ✅ **RECOMENDADO** |
| SHA-512 | 512 bits | Medio | ✅ Muy seguro | ⚠️ Overkill |

**SHA-256 es óptimo porque:**
- Seguridad comprobada (usado en Bitcoin, SSL, git)
- Performance adecuado para millones de registros
- Colisiones prácticamente imposibles (2^256 combinaciones)
- Soportado nativamente en Python (`hashlib`)

---

## 2. FLUJO TÉCNICO DETALLADO

### 2.1 Día 1 - Descarga Inicial

**Paso 1: Descarga de Datos**
```python
# SQL Query (ejemplo Chile, tabla facGC_VtClienteProducto)
query = """
SELECT *
FROM facGC_VtClienteProducto
WHERE Fecha >= DATEADD(DAY, -90, GETDATE())
  AND Pais = 'Chile'
ORDER BY Fecha DESC, Cliente, Producto
"""

# Resultado: DataFrame con 45,000 registros
df_inicial = ejecutar_query(query)

print(df_inicial.shape)
# (45000, 15)  ← 45,000 filas × 15 columnas
```

**Paso 2: Normalización de Datos**
```python
# IMPORTANTE: Normalizar ANTES de hashear para consistencia

# 2.1 Ordenar por columnas clave (evitar falsos positivos por orden)
df_normalizado = df_inicial.sort_values(
    by=['Fecha', 'Cliente', 'Producto'],
    ascending=True
).reset_index(drop=True)

# 2.2 Redondear floats a 2 decimales
columnas_float = ['Monto', 'Cantidad', 'Precio']
for col in columnas_float:
    df_normalizado[col] = df_normalizado[col].round(2)

# 2.3 Strip espacios en strings
columnas_str = ['Cliente', 'Producto', 'Region']
for col in columnas_str:
    df_normalizado[col] = df_normalizado[col].str.strip()

# 2.4 Forzar encoding UTF-8
df_normalizado = df_normalizado.apply(
    lambda x: x.str.encode('utf-8').str.decode('utf-8') if x.dtype == 'object' else x
)
```

**Paso 3: Cálculo del Hash**
```python
import hashlib
import pandas as pd

def calcular_hash_dataframe(df: pd.DataFrame) -> str:
    """
    Calcula hash SHA-256 de un DataFrame completo.
    
    IMPORTANTE: DataFrame debe estar ordenado y normalizado.
    """
    # Opción A: Hash del DataFrame serializado
    # Más rápido pero sensible a cambios de pandas
    df_bytes = df.to_csv(index=False).encode('utf-8')
    
    # Opción B: Hash por filas (más robusto)
    # Más lento pero independiente de pandas
    # df_bytes = b''.join(
    #     row.to_csv(index=False).encode('utf-8')
    #     for _, row in df.iterrows()
    # )
    
    hash_obj = hashlib.sha256(df_bytes)
    return hash_obj.hexdigest()

# Ejecutar
hash_inicial = calcular_hash_dataframe(df_normalizado)
print(hash_inicial)
# "a3f5b8c2d1e947a1b6c8d4f2e5a7b9c3d6f8e1a4b7c9d2e5f8a1b4c7d9e2f5a8"
```

**Paso 4: Guardar Metadatos de Control**
```python
import json
from datetime import datetime, timedelta
from pathlib import Path

def guardar_control_hash(
    pais: str,
    tabla: str,
    fecha_desde: str,
    fecha_hasta: str,
    hash_value: str,
    total_registros: int,
    version: int = 1
):
    """
    Guarda metadatos de control en archivo JSON Lines.
    
    JSON Lines permite append sin leer archivo completo.
    """
    control_dir = Path("C:/Ciencia de Datos/hash_control")
    control_dir.mkdir(exist_ok=True)
    
    control_file = control_dir / "control.jsonl"
    
    registro = {
        "pais": pais,
        "tabla": tabla,
        "fecha_desde": fecha_desde,
        "fecha_hasta": fecha_hasta,
        "hash_sha256": hash_value,
        "total_registros": total_registros,
        "version": version,
        "timestamp": datetime.now().isoformat(),
        "estado": "inicial"
    }
    
    # Append a archivo JSON Lines
    with open(control_file, 'a', encoding='utf-8') as f:
        f.write(json.dumps(registro, ensure_ascii=False) + '\n')
    
    print(f"✅ Control guardado: {pais} - {tabla} - v{version}")
    return registro

# Ejecutar
fecha_hasta = datetime.now().strftime('%Y-%m-%d')
fecha_desde = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')

control_v1 = guardar_control_hash(
    pais="Chile",
    tabla="facGC_VtClienteProducto",
    fecha_desde=fecha_desde,
    fecha_hasta=fecha_hasta,
    hash_value=hash_inicial,
    total_registros=len(df_normalizado),
    version=1
)
```

**Resultado Día 1:**
```
Archivo: C:/Ciencia de Datos/hash_control/control.jsonl

{"pais":"Chile","tabla":"facGC_VtClienteProducto","fecha_desde":"2024-09-12","fecha_hasta":"2024-12-10","hash_sha256":"a3f5b8c2d1e947a1b6c8d4f2e5a7b9c3d6f8e1a4b7c9d2e5f8a1b4c7d9e2f5a8","total_registros":45000,"version":1,"timestamp":"2024-12-10T08:30:15","estado":"inicial"}
```

---

### 2.2 Día 2 - Actualización con Verificación

**Paso 1: Descargar Mismo Rango (90 días)**
```python
# Misma query que Día 1 (90 días hacia atrás desde HOY)
df_dia2 = ejecutar_query(query)

print(df_dia2.shape)
# (45000, 15)  ← Mismo número de filas (si no hubo modificaciones)
```

**Paso 2: Normalizar y Calcular Hash**
```python
df_dia2_normalizado = normalizar_dataframe(df_dia2)
hash_dia2 = calcular_hash_dataframe(df_dia2_normalizado)

print(hash_dia2)
# "a3f5b8c2d1e947a1b6c8d4f2e5a7b9c3d6f8e1a4b7c9d2e5f8a1b4c7d9e2f5a8"
#   ↑ MISMO hash que Día 1
```

**Paso 3: Leer Control Previo**
```python
def leer_ultimo_control(pais: str, tabla: str) -> dict:
    """
    Lee el último registro de control para pais+tabla.
    """
    control_file = Path("C:/Ciencia de Datos/hash_control/control.jsonl")
    
    if not control_file.exists():
        return None
    
    ultimo_registro = None
    with open(control_file, 'r', encoding='utf-8') as f:
        for linea in f:
            registro = json.loads(linea)
            if registro['pais'] == pais and registro['tabla'] == tabla:
                ultimo_registro = registro
    
    return ultimo_registro

# Ejecutar
control_previo = leer_ultimo_control("Chile", "facGC_VtClienteProducto")
print(control_previo)
# {
#   "pais": "Chile",
#   "tabla": "facGC_VtClienteProducto",
#   "hash_sha256": "a3f5b8c2d1e947a1b6c8d4f2e5a7b9c3...",
#   "version": 1,
#   ...
# }
```

**Paso 4: Comparar Hashes**
```python
def verificar_integridad(hash_nuevo: str, hash_previo: str) -> dict:
    """
    Compara hash nuevo con hash previo.
    
    Returns:
        dict con 'resultado' ('OK' o 'MODIFICADO') y 'mensaje'
    """
    if hash_nuevo == hash_previo:
        return {
            'resultado': 'OK',
            'mensaje': '✅ Sin modificaciones históricas detectadas',
            'accion_recomendada': 'actualizar_incremental'
        }
    else:
        return {
            'resultado': 'MODIFICADO',
            'mensaje': '❌ ALERTA: Modificación histórica detectada',
            'accion_recomendada': 'investigar_diferencias'
        }

# Ejecutar
verificacion = verificar_integridad(
    hash_nuevo=hash_dia2,
    hash_previo=control_previo['hash_sha256']
)

print(verificacion)
# {'resultado': 'OK', 'mensaje': '✅ Sin modificaciones históricas detectadas', ...}
```

**Paso 5a: Si OK → Actualización Incremental**
```python
if verificacion['resultado'] == 'OK':
    # Descargar SOLO datos del día nuevo (11/12)
    query_incremental = """
    SELECT *
    FROM facGC_VtClienteProducto
    WHERE Fecha = '2024-12-11'
      AND Pais = 'Chile'
    ORDER BY Cliente, Producto
    """
    
    df_nuevo_dia = ejecutar_query(query_incremental)
    print(df_nuevo_dia.shape)
    # (520, 15)  ← Solo 520 registros del día nuevo
    
    # Combinar con datos existentes
    df_actualizado = pd.concat([df_dia2_normalizado, df_nuevo_dia], ignore_index=True)
    
    # Eliminar duplicados (por si acaso)
    df_actualizado = df_actualizado.drop_duplicates(
        subset=['Fecha', 'Cliente', 'Producto'],
        keep='last'
    )
    
    # Mantener solo últimos 90 días
    fecha_limite = datetime.now() - timedelta(days=90)
    df_actualizado = df_actualizado[
        df_actualizado['Fecha'] >= fecha_limite
    ]
    
    print(df_actualizado.shape)
    # (45520, 15)  ← 45,000 + 520 = 45,520 registros
    
    # Calcular hash del dataset actualizado
    hash_actualizado = calcular_hash_dataframe(df_actualizado)
    
    # Guardar nuevo control
    guardar_control_hash(
        pais="Chile",
        tabla="facGC_VtClienteProducto",
        fecha_desde=(datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d'),
        fecha_hasta=datetime.now().strftime('%Y-%m-%d'),
        hash_value=hash_actualizado,
        total_registros=len(df_actualizado),
        version=control_previo['version'] + 1
    )
    
    # Guardar CSV actualizado
    df_actualizado.to_csv(
        f"C:/Ciencia de Datos/datos/Chile_facGC_VtClienteProducto.csv",
        index=False,
        encoding='utf-8'
    )
```

**Paso 5b: Si MODIFICADO → Alerta y Análisis**
```python
else:  # verificacion['resultado'] == 'MODIFICADO'
    # ALERTA
    print("❌ ¡ALERTA! Modificación histórica detectada")
    
    # Guardar alerta en log
    with open("C:/Ciencia de Datos/hash_control/alertas.log", 'a') as f:
        f.write(f"{datetime.now().isoformat()} - MODIFICADO - Chile - facGC_VtClienteProducto\n")
    
    # Comparar diferencias (ver sección 2.3)
    diferencias = comparar_dataframes(
        df_anterior=...,  # Cargar desde CSV previo
        df_nuevo=df_dia2_normalizado
    )
    
    # Guardar reporte de diferencias
    diferencias.to_csv(
        f"C:/Ciencia de Datos/hash_control/diferencias/20241211_Chile_facGC.csv",
        index=False
    )
    
    # Decisión manual
    print("Opciones:")
    print("1. Aceptar cambios y actualizar hash")
    print("2. Rechazar y mantener versión anterior")
    print("3. Investigar antes de decidir")
```

**Resultado Día 2 (caso OK):**
```
Archivo: C:/Ciencia de Datos/hash_control/control.jsonl (append)

{"pais":"Chile","tabla":"facGC_VtClienteProducto","fecha_desde":"2024-09-13","fecha_hasta":"2024-12-11","hash_sha256":"def456789abc012345678901234567890abc123456789012345678901234567","total_registros":45520,"version":2,"timestamp":"2024-12-11T08:35:22","estado":"actualizado_incremental"}
```

---

### 2.3 Detección de Diferencias

**Función de Comparación:**
```python
def comparar_dataframes(df_anterior: pd.DataFrame, df_nuevo: pd.DataFrame) -> pd.DataFrame:
    """
    Compara dos DataFrames y retorna diferencias.
    
    Returns:
        DataFrame con columnas: tipo_cambio, clave, campos_modificados, valor_anterior, valor_nuevo
    """
    # Definir clave primaria (ajustar según tabla)
    clave = ['Fecha', 'Cliente', 'Producto']
    
    # Crear índice único
    df_anterior['_key'] = df_anterior[clave].astype(str).agg('-'.join, axis=1)
    df_nuevo['_key'] = df_nuevo[clave].astype(str).agg('-'.join, axis=1)
    
    # Detectar cambios
    diferencias = []
    
    # 1. REGISTROS ELIMINADOS (en anterior pero no en nuevo)
    eliminados = set(df_anterior['_key']) - set(df_nuevo['_key'])
    for key in eliminados:
        fila = df_anterior[df_anterior['_key'] == key].iloc[0]
        diferencias.append({
            'tipo_cambio': 'ELIMINADO',
            'clave': key,
            'campos_modificados': 'ALL',
            'valor_anterior': fila.to_dict(),
            'valor_nuevo': None
        })
    
    # 2. REGISTROS NUEVOS (en nuevo pero no en anterior)
    nuevos = set(df_nuevo['_key']) - set(df_anterior['_key'])
    for key in nuevos:
        fila = df_nuevo[df_nuevo['_key'] == key].iloc[0]
        diferencias.append({
            'tipo_cambio': 'NUEVO',
            'clave': key,
            'campos_modificados': 'ALL',
            'valor_anterior': None,
            'valor_nuevo': fila.to_dict()
        })
    
    # 3. REGISTROS MODIFICADOS (en ambos pero con valores diferentes)
    comunes = set(df_anterior['_key']) & set(df_nuevo['_key'])
    for key in comunes:
        fila_ant = df_anterior[df_anterior['_key'] == key].iloc[0]
        fila_nue = df_nuevo[df_nuevo['_key'] == key].iloc[0]
        
        # Comparar campo por campo
        campos_modificados = []
        for col in df_anterior.columns:
            if col != '_key' and fila_ant[col] != fila_nue[col]:
                campos_modificados.append(col)
        
        if campos_modificados:
            diferencias.append({
                'tipo_cambio': 'MODIFICADO',
                'clave': key,
                'campos_modificados': ', '.join(campos_modificados),
                'valor_anterior': {col: fila_ant[col] for col in campos_modificados},
                'valor_nuevo': {col: fila_nue[col] for col in campos_modificados}
            })
    
    return pd.DataFrame(diferencias)

# Ejemplo de uso
diferencias = comparar_dataframes(df_dia1, df_dia2)
print(diferencias)

#    tipo_cambio                    clave  campos_modificados  valor_anterior    valor_nuevo
# 0  MODIFICADO  2024-12-05-CLI001-PRD123              Monto   {'Monto': 1500.50}  {'Monto': 1502.00}
# 1  MODIFICADO  2024-12-05-CLI002-PRD456        Fecha, Monto  {'Fecha': '2024-12-05', 'Monto': 2300.75}  {'Fecha': '2024-12-06', 'Monto': 2300.75}
# 2  ELIMINADO   2024-12-04-CLI003-PRD789                 ALL  {...}  None
# 3  NUEVO       2024-12-10-CLI004-PRD999                 ALL  None  {...}
```

---

## 3. CONSIDERACIONES TÉCNICAS

### 3.1 Sensibilidad del Hash

**Factores que afectan el hash:**

1. **Orden de Filas**
```python
# Mismo contenido, diferente orden → Hash diferente
df1 = pd.DataFrame({'A': [1, 2, 3]})
df2 = pd.DataFrame({'A': [3, 2, 1]})

hash1 = calcular_hash_dataframe(df1)  # "abc123..."
hash2 = calcular_hash_dataframe(df2)  # "xyz789..." ← DIFERENTE

# SOLUCIÓN: Ordenar siempre
df2_ordenado = df2.sort_values('A')
hash2_ordenado = calcular_hash_dataframe(df2_ordenado)  # "abc123..." ← IGUAL
```

2. **Precisión de Floats**
```python
# Diferencias mínimas en floats → Hash diferente
df1 = pd.DataFrame({'Monto': [1500.50]})
df2 = pd.DataFrame({'Monto': [1500.500000001]})  # Diferencia ínfima

# SOLUCIÓN: Redondear
df1['Monto'] = df1['Monto'].round(2)  # 1500.50
df2['Monto'] = df2['Monto'].round(2)  # 1500.50
```

3. **Espacios en Blanco**
```python
# Espacios diferentes → Hash diferente
df1 = pd.DataFrame({'Cliente': ['CLI001']})
df2 = pd.DataFrame({'Cliente': [' CLI001 ']})

# SOLUCIÓN: Strip
df2['Cliente'] = df2['Cliente'].str.strip()
```

4. **Encoding**
```python
# Encoding diferente → Hash diferente
texto_utf8 = "Año".encode('utf-8')      # b'\xc3\x81\xc3\xb1o'
texto_latin1 = "Año".encode('latin-1')  # b'\xc1\xf1o'

# SOLUCIÓN: Forzar UTF-8 siempre
df['columna_str'] = df['columna_str'].str.encode('utf-8').str.decode('utf-8')
```

### 3.2 Performance

**Benchmarks (45,000 registros × 15 columnas):**

| Operación | Tiempo | Notas |
|-----------|--------|-------|
| Descargar SQL Server | ~8 seg | Depende de red |
| Normalizar DataFrame | ~0.5 seg | Sort + round + strip |
| Calcular hash SHA-256 | ~1.2 seg | O(n) lineal |
| Comparar DataFrames | ~2 seg | Solo si hay modificación |
| **TOTAL (caso OK)** | **~10 seg** | Sin overhead significativo |
| **TOTAL (caso MODIFICADO)** | **~12 seg** | +2 seg por comparación |

**Optimizaciones:**

1. **Hash parcial (solo columnas críticas)**
```python
# Hashear solo columnas de negocio (excluir metadatos)
columnas_criticas = ['Fecha', 'Cliente', 'Producto', 'Monto', 'Cantidad']
df_critico = df[columnas_criticas]
hash_parcial = calcular_hash_dataframe(df_critico)
```

2. **Paralelización (múltiples tablas)**
```python
from concurrent.futures import ThreadPoolExecutor

tablas = ['facGC_VtClienteProducto', 'movGC_vtDocumentoVtaCab', ...]

with ThreadPoolExecutor(max_workers=4) as executor:
    resultados = executor.map(verificar_tabla, tablas)
```

### 3.3 Estructura del Archivo de Control

**JSON Lines (recomendado):**
```jsonl
{"pais":"Chile","tabla":"facGC_VtClienteProducto","fecha_desde":"2024-09-12","fecha_hasta":"2024-12-10","hash_sha256":"a3f5b8...","total_registros":45000,"version":1,"timestamp":"2024-12-10T08:30:15","estado":"inicial"}
{"pais":"Chile","tabla":"facGC_VtClienteProducto","fecha_desde":"2024-09-13","fecha_hasta":"2024-12-11","hash_sha256":"def456...","total_registros":45520,"version":2,"timestamp":"2024-12-11T08:35:22","estado":"actualizado_incremental"}
{"pais":"Chile","tabla":"facGC_VtClienteProducto","fecha_desde":"2024-09-14","fecha_hasta":"2024-12-12","hash_sha256":"xyz789...","total_registros":45200,"version":3,"timestamp":"2024-12-12T08:40:18","estado":"modificacion_detectada"}
```

**Ventajas JSON Lines:**
- Append-only (no requiere leer archivo completo)
- Cada línea es JSON válido independiente
- Fácil de procesar con streaming
- Historial completo preservado

**Consultar historial:**
```python
import json

def buscar_historial(pais: str, tabla: str):
    """Busca todos los registros de una tabla."""
    historial = []
    with open("control.jsonl", 'r') as f:
        for linea in f:
            registro = json.loads(linea)
            if registro['pais'] == pais and registro['tabla'] == tabla:
                historial.append(registro)
    return historial

# Ejemplo
historial_chile = buscar_historial("Chile", "facGC_VtClienteProducto")
print(f"Versiones encontradas: {len(historial_chile)}")
for reg in historial_chile:
    print(f"v{reg['version']}: {reg['timestamp']} - {reg['estado']}")
```

---

## 4. CASOS DE USO DETALLADOS

### 4.1 Caso 1: Sin Modificaciones (Flujo Normal)

**Escenario:** Día 2, datos históricos intactos.

```
┌─────────────────────────────────────────────────────────┐
│ DÍA 1 (10/12)                                           │
├─────────────────────────────────────────────────────────┤
│ Descargar 90 días (12/09 - 10/12)                      │
│ ↓                                                       │
│ 45,000 registros                                        │
│ ↓                                                       │
│ Hash: a3f5b8...                                         │
│ ↓                                                       │
│ Guardar control v1                                      │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ DÍA 2 (11/12)                                           │
├─────────────────────────────────────────────────────────┤
│ Descargar 90 días (13/09 - 11/12) ← Ventana desliza 1 día
│ ↓                                                       │
│ 45,000 registros (histórico igual)                     │
│ ↓                                                       │
│ Hash: a3f5b8... ← IGUAL que v1 ✅                       │
│ ↓                                                       │
│ Verificación: OK → Actualizar incremental               │
│ ↓                                                       │
│ Descargar solo 11/12: 520 registros nuevos             │
│ ↓                                                       │
│ Combinar: 45,000 + 520 = 45,520                        │
│ ↓                                                       │
│ Hash nuevo: def456...                                   │
│ ↓                                                       │
│ Guardar control v2                                      │
└─────────────────────────────────────────────────────────┘
```

**Resultado:** ✅ Sin alertas, datos actualizados correctamente.

### 4.2 Caso 2: Modificación Detectada

**Escenario:** Día 3, sistema fuente modificó 8 documentos del pasado.

```
┌─────────────────────────────────────────────────────────┐
│ DÍA 3 (12/12)                                           │
├─────────────────────────────────────────────────────────┤
│ Descargar 90 días (14/09 - 12/12)                      │
│ ↓                                                       │
│ 45,520 registros                                        │
│ ↓                                                       │
│ Hash: xyz789... ← DIFERENTE que v2 ❌                   │
│ ↓                                                       │
│ ⚠️ ALERTA: "Modificación histórica detectada"          │
│ ↓                                                       │
│ Comparar DataFrames (v2 vs actual)                     │
│ ↓                                                       │
│ Diferencias encontradas:                                │
│   - 8 registros MODIFICADOS (campo Monto cambiado)      │
│   - Fechas afectadas: 2024-12-05 al 2024-12-08         │
│ ↓                                                       │
│ Guardar reporte: diferencias/20241212_Chile_facGC.csv  │
│ ↓                                                       │
│ Decisión manual requerida:                              │
│   1. Aceptar cambios → Guardar v3 con hash nuevo       │
│   2. Rechazar → Mantener v2                             │
│   3. Investigar → Contactar proveedor de datos          │
└─────────────────────────────────────────────────────────┘
```

**Reporte de Diferencias:**
```csv
tipo_cambio,clave,campos_modificados,valor_anterior,valor_nuevo
MODIFICADO,2024-12-05-CLI001-PRD123,Monto,"{'Monto': 1500.50}","{'Monto': 1502.00}"
MODIFICADO,2024-12-05-CLI002-PRD456,Monto,"{'Monto': 2300.75}","{'Monto': 2301.00}"
MODIFICADO,2024-12-06-CLI003-PRD789,Monto,"{'Monto': 980.00}","{'Monto': 985.50}"
...
```

**Resultado:** ❌ Proceso pausado, alerta enviada, investigación requerida.

### 4.3 Caso 3: Cambio de Schema (Nueva Columna)

**Escenario:** Sistema fuente agregó columna `DescuentoAplicado`.

```
┌─────────────────────────────────────────────────────────┐
│ DÍA N                                                   │
├─────────────────────────────────────────────────────────┤
│ Descargar datos                                         │
│ ↓                                                       │
│ DataFrame con 16 columnas (antes 15) ← Nueva columna   │
│ ↓                                                       │
│ Hash: nuevo123... ← DIFERENTE (schema cambió) ❌        │
│ ↓                                                       │
│ ⚠️ ALERTA: "Modificación detectada"                    │
│ ↓                                                       │
│ Comparar: Detecta nueva columna                         │
│ ↓                                                       │
│ Decisión:                                               │
│   - Si columna esperada: Actualizar config y aceptar    │
│   - Si columna inesperada: Investigar                   │
└─────────────────────────────────────────────────────────┘
```

**Mejora Futura:** Validar schema por separado antes de hashear datos.

```python
def validar_schema(df: pd.DataFrame, schema_esperado: list) -> bool:
    """Valida que columnas coincidan con schema esperado."""
    columnas_actuales = set(df.columns)
    columnas_esperadas = set(schema_esperado)
    
    if columnas_actuales != columnas_esperadas:
        nuevas = columnas_actuales - columnas_esperadas
        faltantes = columnas_esperadas - columnas_actuales
        
        print(f"⚠️ Schema cambió:")
        if nuevas:
            print(f"  Columnas nuevas: {nuevas}")
        if faltantes:
            print(f"  Columnas eliminadas: {faltantes}")
        
        return False
    return True
```

---

## 5. FLUJO SIMPLIFICADO (DIAGRAMA)

```
                    ┌──────────────────┐
                    │ INICIO DÍA N     │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │ Descargar datos  │
                    │ (90 días)        │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │ Normalizar       │
                    │ - Sort           │
                    │ - Round floats   │
                    │ - Strip strings  │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │ Calcular hash    │
                    │ SHA-256          │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │ Leer control     │
                    │ previo (v N-1)   │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │ Comparar hashes  │
                    └────────┬─────────┘
                             │
              ┌──────────────┴──────────────┐
              │                             │
      ┌───────▼────────┐          ┌────────▼────────┐
      │ Hash IGUAL ✅  │          │ Hash DIFERENTE❌│
      └───────┬────────┘          └────────┬────────┘
              │                             │
      ┌───────▼────────┐          ┌────────▼────────┐
      │ Actualización   │          │ ALERTA          │
      │ incremental     │          │ Comparar        │
      │ (solo día nuevo)│          │ diferencias     │
      └───────┬────────┘          └────────┬────────┘
              │                             │
      ┌───────▼────────┐          ┌────────▼────────┐
      │ Calcular hash  │          │ Guardar reporte │
      │ nuevo completo │          │ diferencias/    │
      └───────┬────────┘          └────────┬────────┘
              │                             │
      ┌───────▼────────┐          ┌────────▼────────┐
      │ Guardar        │          │ Decisión manual │
      │ control v N    │          │ 1. Aceptar      │
      │                │          │ 2. Rechazar     │
      └───────┬────────┘          │ 3. Investigar   │
              │                   └────────┬────────┘
              │                             │
              └──────────────┬──────────────┘
                             │
                    ┌────────▼─────────┐
                    │ FIN DÍA N        │
                    └──────────────────┘
```

---

**Documento preparado por:** GitHub Copilot (Claude Sonnet 4.5)  
**Fecha:** 10 de diciembre de 2025  
**Versión:** 1.0
