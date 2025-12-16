# Sistema de Control de Hashing con Detección de Cambios
## Proyecto Hash - Anexo D: Configuración Flexible de Búsqueda de Diferencias

---

## **ANEXO D: CONFIGURACIÓN FLEXIBLE - buscar_diferencias**

### **1. Descripción General**

El parámetro `buscar_diferencias` permite controlar si el sistema debe realizar una comparación detallada de diferencias cuando detecta un cambio mediante hash, o solo alertar sobre el cambio sin analizar los detalles.

**Valores:**
- `0` = **NO buscar diferencias** (solo detectar cambio con hash) - **MÁS RÁPIDO**
- `1` = **SÍ buscar diferencias** (detectar Y comparar cambios) - **ANÁLISIS COMPLETO**

---

### **2. Casos de Uso**

#### **Caso 1: Tabla Grande - Solo Detección (buscar_diferencias=0)**

**Escenario:**
- Tabla histórica con 5,000,000 de filas
- Solo necesita saber SI cambió, no QUÉ cambió
- Prioridad: Performance

**Configuración:**
```json
{
  "nombre": "VentasHistorico",
  "buscar_diferencias": 0
}
```

**Resultado:**
```python
{
  'verificacion': {
    'resultado': 'MODIFICADO',
    'mensaje': '⚠️ Datos modificados (hash difiere)'
  },
  'diferencias_path': None  # NO genera CSV
}
```

**Performance:**
- Tiempo: **~30 segundos** (solo hash)
- Sin CSV de diferencias
- Ideal para tablas grandes donde la comparación detallada tomaría demasiado tiempo

---

#### **Caso 2: Tabla Crítica - Análisis Completo (buscar_diferencias=1)**

**Escenario:**
- Tabla de facturación con 100,000 filas
- Necesita saber QUÉ filas cambiaron y QUÉ valores
- Prioridad: Auditoría y trazabilidad

**Configuración:**
```json
{
  "nombre": "Facturacion",
  "buscar_diferencias": 1
}
```

**Resultado:**
```python
{
  'verificacion': {
    'resultado': 'MODIFICADO',
    'mensaje': '⚠️ Datos modificados - Ver reporte de diferencias'
  },
  'diferencias_path': 'control/diferencias/20241210_153045_Chile_Facturacion_diferencias.csv'
}
```

**Performance:**
- Tiempo: **~2 segundos** (hash + comparación)
- CSV generado con diferencias detalladas:
  - Filas eliminadas
  - Filas nuevas
  - Filas modificadas (con valores anteriores y nuevos)

---

### **3. Configuración en config_tablas.json**

#### **3.1. Por Tabla (Configuración Específica)**

```json
{
  "tablas": [
    {
      "nombre": "facGC_VtClienteProducto",
      "paises": ["Chile", "Peru"],
      "columnas_clave": ["Fecha", "Cliente", "Producto"],
      "columnas_float": ["Monto"],
      "ventana_dias": 90,
      "buscar_diferencias": 1  ← BUSCAR diferencias
    },
    {
      "nombre": "movGC_vtDocumentoVtaCab",
      "paises": ["Chile"],
      "columnas_clave": ["Fecha", "Documento"],
      "buscar_diferencias": 1  ← BUSCAR diferencias
    },
    {
      "nombre": "movGC_VtDocumentoVtaPrecioDet",
      "paises": ["Chile"],
      "columnas_clave": ["Fecha", "Documento", "Producto"],
      "buscar_diferencias": 0  ← NO buscar (solo hash) - Tabla grande
    }
  ],
  "configuracion_global": {
    "base_dir": "C:/Ciencia de Datos/hashados",
    "decimales_float": 2,
    "encoding": "utf-8",
    "backup_automatico": true,
    "dias_retencion": 365,
    "buscar_diferencias_default": 1  ← Default global
  }
}
```

#### **3.2. Prioridad de Configuración**

**Orden de evaluación:**
1. **Parámetro explícito en código** (override manual)
   ```python
   resultado = controlador.procesar_tabla(
       ...,
       buscar_diferencias=0  # ← PRIORIDAD MÁXIMA
   )
   ```

2. **Configuración por tabla** en `config_tablas.json`
   ```json
   {
     "nombre": "MiTabla",
     "buscar_diferencias": 0  # ← PRIORIDAD MEDIA
   }
   ```

3. **Configuración global** en `configuracion_global`
   ```json
   {
     "configuracion_global": {
       "buscar_diferencias_default": 1  # ← PRIORIDAD BAJA
     }
   }
   ```

4. **Default hardcoded**: Si ninguno está definido → `1` (buscar diferencias)

---

### **4. Implementación en Código**

#### **4.1. Uso Manual (Override)**

```python
from hash_control import HashControlador

controlador = HashControlador()

# Tabla grande - Solo hash (rápido)
resultado = controlador.procesar_tabla(
    df=df_grande,
    pais="Chile",
    tabla="VentasHistorico",
    columnas_clave=['Fecha', 'Cliente'],
    buscar_diferencias=0  # ← Solo detectar, no comparar
)

# Tabla crítica - Análisis completo
resultado = controlador.procesar_tabla(
    df=df_critica,
    pais="Chile",
    tabla="Facturacion",
    columnas_clave=['Fecha', 'Cliente'],
    buscar_diferencias=1  # ← Detectar Y comparar
)
```

#### **4.2. Lectura Automática desde Config**

```python
from utils import cargar_config_tablas, obtener_buscar_diferencias

# Cargar config
config = cargar_config_tablas("config_tablas.json")

# Obtener valor para tabla específica
tabla_nombre = "VentasHistorico"
buscar_dif = obtener_buscar_diferencias(tabla_nombre, config)

print(f"buscar_diferencias para {tabla_nombre}: {buscar_dif}")
# Output: buscar_diferencias para VentasHistorico: 0

# Procesar usando valor de config
resultado = controlador.procesar_tabla(
    df=df,
    pais="Chile",
    tabla=tabla_nombre,
    columnas_clave=['Fecha'],
    buscar_diferencias=buscar_dif  # ← Automático desde config
)
```

#### **4.3. Procesamiento Paralelo**

```python
# Preparar config para paralelo
tablas_config = []

for tabla_conf in config['tablas']:
    tabla_nombre = tabla_conf['nombre']
    
    # Leer buscar_diferencias de config
    buscar_dif = obtener_buscar_diferencias(tabla_nombre, config)
    
    for pais in tabla_conf.get('paises', ['Chile']):
        tablas_config.append({
            'df': cargar_datos(tabla_nombre, pais),
            'pais': pais,
            'tabla': tabla_nombre,
            'columnas_clave': tabla_conf['columnas_clave'],
            'buscar_diferencias': buscar_dif  # ← De config
        })

# Procesar en paralelo con config individual
resultados = controlador.procesar_tablas_paralelo(
    tablas_config=tablas_config,
    max_workers=4
)
```

---

### **5. Lógica Interna**

#### **5.1. Flujo en procesar_tabla()**

```
┌─────────────────────────────────────┐
│ procesar_tabla()                    │
├─────────────────────────────────────┤
│ 1. Normalizar DataFrame             │
│ 2. Calcular hash completo           │
│ 3. Leer control previo              │
│                                     │
│ SI hash == hash_previo:             │
│   → OK (sin cambios)                │
│   → NO comparar diferencias         │
│                                     │
│ SI hash != hash_previo:             │
│   ┌──────────────────────────────┐  │
│   │ buscar_diferencias == 0?     │  │
│   ├──────────────────────────────┤  │
│   │ SÍ → Solo alertar MODIFICADO │  │
│   │      NO generar CSV          │  │
│   │                              │  │
│   │ NO → Comparar diferencias    │  │
│   │      Generar CSV detallado   │  │
│   └──────────────────────────────┘  │
└─────────────────────────────────────┘
```

#### **5.2. Código Interno**

```python
def procesar_tabla(
    self,
    df: pd.DataFrame,
    pais: str,
    tabla: str,
    columnas_clave: List[str],
    columnas_float: Optional[List[str]] = None,
    df_anterior: Optional[pd.DataFrame] = None,
    buscar_diferencias: Optional[int] = None
) -> Dict:
    
    # ... normalización y hash ...
    
    if hash_nuevo == hash_previo:
        # Sin cambios - NO comparar
        return {'verificacion': {'resultado': 'OK', ...}}
    
    else:
        # Cambio detectado - Evaluar buscar_diferencias
        if buscar_diferencias is None:
            buscar_diferencias = 1  # Default
        
        if buscar_diferencias == 1 and df_anterior is not None:
            # COMPARAR diferencias
            logger.warning("Comparando diferencias...")
            diferencias = self.comparar_dataframes(...)
            
            if len(diferencias) > 0:
                resultado['diferencias_path'] = self.guardar_reporte_diferencias(...)
        
        elif buscar_diferencias == 0:
            # SOLO alertar, NO comparar
            logger.info("⚙️ buscar_diferencias=0 - Comparación desactivada")
        
        return {
            'verificacion': {'resultado': 'MODIFICADO', ...},
            'diferencias_path': ...,  # None si buscar_diferencias=0
            ...
        }
```

---

### **6. Comparación de Performance**

#### **Tabla de Referencia**

| **Tamaño** | **buscar_diferencias=0** | **buscar_diferencias=1** | **Diferencia** |
|------------|--------------------------|--------------------------|----------------|
| 10K filas  | 0.3 seg                  | 0.5 seg                  | +0.2 seg       |
| 100K filas | 1.5 seg                  | 2.0 seg                  | +0.5 seg       |
| 500K filas | 6 seg                    | 12 seg                   | +6 seg         |
| 1M filas   | 15 seg                   | 35 seg                   | +20 seg        |
| 5M filas   | 30 seg                   | 90 seg                   | **+60 seg**    |

**Conclusiones:**
- Para tablas pequeñas (<100K): Diferencia mínima → Usar `buscar_diferencias=1`
- Para tablas grandes (>1M): Diferencia significativa → Usar `buscar_diferencias=0` si solo necesitas alerta

---

### **7. Ejemplos de Salida**

#### **7.1. buscar_diferencias=0 (Sin CSV)**

```python
{
  'verificacion': {
    'resultado': 'MODIFICADO',
    'mensaje': '⚠️ Datos modificados (hash difiere)',
    'accion_recomendada': 'revisar_datos_fuente'
  },
  'hash_nuevo': 'a1b2c3d4...',
  'hash_anterior': 'e5f6g7h8...',
  'version': 5,
  'total_registros': 5000000,
  'diferencias_path': None,  ← NO generado
  'modo': 'hash_only'
}
```

**Log:**
```
2024-12-10 15:30:45 WARNING: Hash difiere - Ejecutando comparación
2024-12-10 15:30:45 INFO: ⚙️ buscar_diferencias=0 - Comparación desactivada
```

---

#### **7.2. buscar_diferencias=1 (Con CSV)**

```python
{
  'verificacion': {
    'resultado': 'MODIFICADO',
    'mensaje': '⚠️ Datos modificados - Ver reporte de diferencias',
    'accion_recomendada': 'revisar_diferencias'
  },
  'hash_nuevo': 'a1b2c3d4...',
  'hash_anterior': 'e5f6g7h8...',
  'version': 5,
  'total_registros': 100000,
  'diferencias_path': 'control/diferencias/20241210_153045_Chile_Facturacion_diferencias.csv',
  'total_diferencias': 152,
  'eliminados': 12,
  'nuevos': 35,
  'modificados': 105
}
```

**CSV Generado (`diferencias.csv`):**
```csv
tipo_cambio,clave,campos_modificados,valor_anterior,valor_nuevo
MODIFICADO,2024-01-01|CLI001|PROD001,Monto,100.50,150.75
NUEVO,2024-01-02|CLI002|PROD002,,,
ELIMINADO,2023-12-31|CLI000|PROD000,,,
```

**Log:**
```
2024-12-10 15:30:45 WARNING: Hash difiere - Ejecutando comparación
2024-12-10 15:30:45 WARNING: Comparando diferencias...
2024-12-10 15:30:47 INFO: 📊 Diferencias encontradas: 152 (ELIMINADO: 12, NUEVO: 35, MODIFICADO: 105)
2024-12-10 15:30:47 INFO: 💾 Reporte guardado: control/diferencias/20241210_153045_Chile_Facturacion_diferencias.csv
```

---

### **8. Mejores Prácticas**

#### **8.1. Cuándo usar buscar_diferencias=0**

✅ **Usar cuando:**
- Tabla tiene >1M filas
- Solo necesitas saber SI cambió (alertas/triggers)
- No necesitas auditoría detallada
- Performance es prioritaria
- Ejecuciones frecuentes (cada hora)

❌ **No usar cuando:**
- Tabla contiene datos críticos (facturación, pagos)
- Necesitas trazabilidad completa
- Auditorías requieren evidencia de cambios
- Tabla es pequeña (<100K filas)

#### **8.2. Cuándo usar buscar_diferencias=1**

✅ **Usar cuando:**
- Datos críticos o sensibles
- Necesitas saber QUÉ cambió
- Auditorías o compliance requieren evidencia
- Tabla es pequeña/mediana (<500K filas)
- Ejecuciones poco frecuentes (diario/semanal)

❌ **No usar cuando:**
- Tabla muy grande (>5M filas) y solo necesitas alerta
- Performance es crítica
- No hay df_anterior disponible (primera ejecución)

#### **8.3. Configuración Recomendada**

```json
{
  "tablas": [
    // Tablas críticas - Siempre comparar
    {
      "nombre": "Facturacion",
      "buscar_diferencias": 1
    },
    {
      "nombre": "Pagos",
      "buscar_diferencias": 1
    },
    
    // Tablas grandes - Solo alerta
    {
      "nombre": "LogsHistorico",
      "buscar_diferencias": 0
    },
    {
      "nombre": "TransaccionesHistorico",
      "buscar_diferencias": 0
    },
    
    // Tablas medianas - Decidir según frecuencia
    {
      "nombre": "Ventas",
      "buscar_diferencias": 1  // Auditoría prioritaria
    }
  ],
  "configuracion_global": {
    "buscar_diferencias_default": 1  // Default: buscar (más seguro)
  }
}
```

---

### **9. Troubleshooting**

#### **Problema 1: "No genera CSV de diferencias"**

**Causa:** `buscar_diferencias=0` configurado

**Solución:**
```python
# Verificar config
config = cargar_config_tablas()
buscar_dif = obtener_buscar_diferencias("MiTabla", config)
print(f"buscar_diferencias: {buscar_dif}")

# Si es 0 y necesitas CSV, cambiar a 1 en config_tablas.json
```

#### **Problema 2: "Muy lento en tablas grandes"**

**Causa:** `buscar_diferencias=1` en tabla con millones de filas

**Solución:**
```json
{
  "nombre": "TablaGrande",
  "buscar_diferencias": 0  ← Cambiar a 0
}
```

#### **Problema 3: "df_anterior es None"**

**Mensaje:** `⚠️ No df_anterior disponible - No se puede comparar`

**Causa:** Primera ejecución o no se pasó `df_anterior`

**Solución:**
- Primera ejecución: Normal, no hay comparación posible
- Ejecuciones posteriores: Pasar `df_anterior` al método:
  ```python
  df_anterior = cargar_control_previo(pais, tabla)
  resultado = controlador.procesar_tabla(
      ...,
      df_anterior=df_anterior,
      buscar_diferencias=1
  )
  ```

---

### **10. Resumen**

| **Aspecto** | **buscar_diferencias=0** | **buscar_diferencias=1** |
|-------------|--------------------------|--------------------------|
| **Función** | Solo detectar cambio (hash) | Detectar Y comparar diferencias |
| **Performance** | ⚡ Rápido (30 seg en 5M filas) | 🐢 Más lento (90 seg en 5M filas) |
| **Output** | Solo resultado MODIFICADO | CSV con diferencias detalladas |
| **Uso** | Tablas grandes, alertas | Tablas críticas, auditoría |
| **CSV** | ❌ NO generado | ✅ Generado |
| **Default** | Si config no definido → 1 | - |

**Configuración flexible permite:**
- Optimizar performance en tablas grandes
- Mantener auditoría completa en tablas críticas
- Override manual cuando sea necesario
- Configuración centralizada en `config_tablas.json`

---

**Fin Anexo D**
