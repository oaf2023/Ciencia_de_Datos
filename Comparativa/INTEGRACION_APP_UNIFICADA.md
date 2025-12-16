# Integración App Unificada - Sistema de Comparación y Verificación

**Fecha:** 8 de diciembre de 2024  
**Versión:** 2.0  
**Estado:** ✅ Completado

---

## 📋 Resumen de Cambios

Se ha integrado exitosamente la funcionalidad de **Verificación ERP** en la aplicación principal `app.py`, consolidando dos aplicaciones Streamlit independientes en una sola interfaz unificada.

### Aplicaciones Previas (Independientes)

1. **app.py** (puerto 8504): Comparación Facturación
2. **streamlit_verificacion.py** (puerto 8502): Verificación ERP

### Aplicación Nueva (Unificada)

**app.py v2.0** (puerto 8504): Sistema integrado con **dos modos de operación**

---

## 🎯 Modos de Operación

### 📊 Modo 1: Comparación Facturación

Compara datos de facturación entre **tres fuentes**:

1. **SQL Server**: Datos directos de servidores (`movGC_vtDocumentoVtaDet`)
2. **Snowflake ERP**: Datos procesados en Snowflake (`FACTURACION_xxx`)
3. **Snowflake Sellin**: Datos de sucursales (`Base_Sellin_Fcst_xxx`)

**Funcionalidades:**
- ✅ Métricas comparativas por país (Total SQL, ERP, Sellin)
- ✅ Tablas de diferencias (SQL-ERP, SQL-Sellin, ERP-Sellin)
- ✅ Filtros por producto (EAN/Descripción) y diferencias
- ✅ Exportación a CSV por país
- ✅ Resumen consolidado multipaís
- ✅ Guardado automático en `resultados/`

---

### 🔍 Modo 2: Verificación ERP

Verifica la **integridad de datos ERP** usando query completo de producción:

- **SQL Server**: Query completo (282 líneas, 6 CTEs, 37 columnas, rebates, devoluciones)
- **Snowflake**: Comparación contra tablas ERP procesadas

**Funcionalidades:**
- ✅ Comparación de conteo de registros (SQL vs Snowflake)
- ✅ Verificación de estructura de tablas (columnas)
- ✅ Logging detallado con timestamps
- ✅ Descarga de logs en archivo `.log`
- ✅ Visualización de diferencias por país
- ✅ Muestra de datos (primeras 100 filas)
- ✅ Métricas generales (Total SQL, Snowflake, Diferencia, Países con Match)
- ✅ Guardado automático en `logs/`

---

## 🔧 Cambios Técnicos Realizados

### 1. Imports Agregados

```python
from verificar_erp_snowflake import verificar_pais, verificar_todos_paises, configurar_logging
import time
import io
```

### 2. Configuración Actualizada

```python
st.set_page_config(
    page_title="Sistema de Comparación y Verificación",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)
```

### 3. Navegación Principal (Sidebar)

**Radio buttons para selección de modo:**

```python
modo = st.sidebar.radio(
    "🎯 Modo de Operación",
    ["📊 Comparación Facturación", "🔍 Verificación ERP"],
    help="Selecciona el modo de operación"
)
```

### 4. Configuración Compartida

- **Fechas**: `fecha_inicio`, `fecha_fin` (compartidas entre ambos modos)
- **Países**: `paises` multiselect (compartido)
- **Session State**: Manejo unificado de estado

### 5. Configuración Específica por Modo

**Para Verificación ERP:**

```python
if modo == "🔍 Verificación ERP":
    verbose_mode = st.sidebar.checkbox("Modo verbose (detallado)", value=True)
    guardar_log = st.sidebar.checkbox("Guardar log en archivo", value=True)
```

### 6. Botón Dinámico

```python
boton_label = "🚀 Ejecutar Comparación" if modo == "📊 Comparación Facturación" else "🔍 Ejecutar Verificación"
```

### 7. Bloques Condicionales

**Estructura de código:**

```python
# MODO: COMPARACIÓN FACTURACIÓN
if st.session_state.get('modo') == "📊 Comparación Facturación":
    # Código existente de comparación (250+ líneas)
    # - Tabs por país
    # - Métricas SQL/ERP/Sellin
    # - Tablas comparativas
    # - Exportación CSV
    # - Resumen consolidado

# MODO: VERIFICACIÓN ERP
elif st.session_state.get('modo') == "🔍 Verificación ERP":
    # Código integrado de verificación (140+ líneas)
    # - Progress bar
    # - Logging a archivo
    # - Descarga de logs
    # - Métricas generales
    # - Tabs por país con detalles
    # - Muestra de datos

# INSTRUCCIONES INICIALES
else:
    # Guía de uso para ambos modos
```

### 8. Directorio de Logs

```powershell
c:\Ciencia de Datos\Comparativa\logs\
```

**Archivos generados:**
- `verificacion_streamlit_YYYYMMDD_HHMMSS.log`

---

## 📁 Estructura de Archivos

```
c:\Ciencia de Datos\Comparativa\
│
├── app.py                              ← 🆕 Aplicación unificada v2.0 (506 líneas)
├── streamlit_verificacion.py           ← 📦 Aplicación standalone (mantener como fallback)
├── verificar_erp_snowflake.py          ← Backend verificación (564 líneas)
├── data_extractor.py                   ← Backend comparación
│
├── resultados/                         ← CSV de comparación
│   ├── comparacion_CHILE_YYYYMMDD.csv
│   ├── comparacion_PERU_YYYYMMDD.csv
│   └── resumen_consolidado_YYYYMMDD.csv
│
├── logs/                               ← 🆕 Logs de verificación
│   └── verificacion_streamlit_YYYYMMDD_HHMMSS.log
│
└── INTEGRACION_APP_UNIFICADA.md        ← 🆕 Este documento
```

---

## 🚀 Ejecución

### Aplicación Unificada

```powershell
cd "c:\Ciencia de Datos\Comparativa"
streamlit run app.py --server.port 8504
```

**URL:** http://localhost:8504

### Aplicación Standalone Verificación (Fallback)

```powershell
streamlit run streamlit_verificacion.py --server.port 8502
```

**URL:** http://localhost:8502

---

## 📖 Guía de Uso

### Flujo de Trabajo - Comparación Facturación

1. **Selecciona** modo "📊 Comparación Facturación"
2. **Configura** fechas (inicio - fin)
3. **Selecciona** países (CHILE, PERU, COLOMBIA, ECUADOR)
4. **Click** en "🚀 Ejecutar Comparación"
5. **Revisa** resultados en tabs por país:
   - Métricas (Total SQL, ERP, Sellin, Productos Únicos)
   - Tabla de detalle con filtros
   - Columnas de diferencias
6. **Descarga** CSV por país o resumen consolidado
7. **Archivos guardados** en `resultados/`

### Flujo de Trabajo - Verificación ERP

1. **Selecciona** modo "🔍 Verificación ERP"
2. **Configura** fechas (inicio - fin)
3. **Selecciona** países
4. **Configura** opciones:
   - ✅ Modo verbose (detallado)
   - ✅ Guardar log en archivo
5. **Click** en "🔍 Ejecutar Verificación"
6. **Espera** procesamiento (progress bar)
7. **Revisa** resultados:
   - Tabla resumen por país (SQL, Snowflake, Diferencia, Match)
   - Métricas generales (Total SQL, Total Snowflake, Diferencia Total, Países con Match)
   - Tabs por país con detalles (registros, columnas, período, muestra de datos)
8. **Descarga** log desde expander "Ver Log Completo"
9. **Archivos guardados** en `logs/`

---

## 🔍 Características Clave

### Configuración Compartida

- **Reutilización de selectores**: Fechas y países son compartidos entre ambos modos
- **Session State unificado**: Manejo centralizado de estado
- **UI consistente**: Misma estructura de sidebar y navegación

### Logging Inteligente

- **Modo Comparación**: Logs en consola/terminal
- **Modo Verificación**: Logs en archivo con timestamps (opcional)
- **Formato estructurado**: `YYYY-MM-DD HH:MM:SS - NIVEL - MENSAJE`
- **Descarga desde UI**: Botón de descarga integrado

### Métricas y Visualización

- **Comparación**: 4 métricas por país + resumen consolidado
- **Verificación**: 4 métricas generales + detalles por país
- **Tabs por país**: Navegación horizontal clara
- **Expandables**: Log completo y muestra de datos colapsables

### Exportación de Datos

- **CSV**: Comparación por país y resumen consolidado
- **Logs**: Archivos `.log` con timestamp en nombre
- **Automático**: Guardado sin intervención del usuario
- **Manual**: Descarga desde UI cuando se necesita

---

## ✅ Testing Realizado

### Verificación de Funcionalidad

- ✅ Importación de módulos sin errores
- ✅ Creación de directorio `logs/` automática
- ✅ Aplicación ejecutándose en http://localhost:8504
- ✅ Navegación entre modos funcional
- ✅ Configuración compartida (fechas, países) operativa
- ✅ Session state preservando selecciones

### Verificaciones Pendientes (Usuario)

- ⏸️ Modo Comparación con países seleccionados
- ⏸️ Modo Verificación con logging activado
- ⏸️ Descarga de logs desde UI
- ⏸️ Descarga de CSV desde comparación
- ⏸️ Cambio entre modos sin pérdida de configuración

---

## 📊 Mejoras Implementadas

### Respecto a Aplicaciones Independientes

| Característica | Antes (2 apps) | Ahora (1 app) |
|---|---|---|
| Navegación | Cambiar puerto/URL | Radio buttons |
| Configuración | Duplicada | Compartida |
| Session State | Independiente x2 | Unificado |
| Puertos | 8502 + 8504 | 8504 |
| Mantenibilidad | Código duplicado | Código único |
| UX | Fragmentada | Consistente |
| Logs | Separados | Centralizados |

### Ventajas de Integración

1. **Experiencia de usuario mejorada**: Un solo punto de acceso
2. **Configuración reutilizable**: Fechas y países compartidos
3. **Mantenimiento simplificado**: Un solo archivo principal
4. **Consistencia visual**: UI unificada
5. **Gestión de logs centralizada**: Directorio `logs/` único
6. **Menor footprint**: Un solo proceso Streamlit

---

## 🛠️ Dependencias

### Python Packages

```txt
streamlit==1.50.0
pandas==2.3.3
sqlalchemy==2.0.44
pyodbc==5.2.0
snowflake-connector-python==4.0.0
python-dotenv
pyOpenSSL
pyjwt
tomlkit
cffi<2.0.0,>=1.9
```

### Módulos Locales

- `data_extractor.py`: Backend comparación facturación
- `verificar_erp_snowflake.py`: Backend verificación ERP

### Configuración SQL Server

- **Server**: IBMSQLN1
- **Driver**: ODBC Driver 18 for SQL Server
- **Databases**: DynamicsPeru, DynamicsChile, DynamicsColombia, DynamicsEcuador

### Configuración Snowflake

- **Account**: Configurado en `.env`
- **Warehouse**: DEV_LND
- **Schemas**: CHI_ERP_FACTURACION, PER_ERP_FACTURACION, COL_ERP_FACTURACION, ECU_ERP_FACTURACION

---

## 📝 Notas Adicionales

### Fallback Strategy

Se mantiene `streamlit_verificacion.py` como aplicación standalone para:
- Testing independiente de verificación
- Fallback si app principal tiene problemas
- Desarrollo/debug de funcionalidad verificación

### Próximos Pasos Sugeridos

1. **Testing exhaustivo** de ambos modos con datos reales
2. **Optimización de queries** si hay problemas de performance
3. **Agregar filtros adicionales** en modo comparación
4. **Dashboard consolidado** con métricas históricas (opcional)
5. **Alertas automáticas** cuando diferencias > umbral (opcional)

### Recomendaciones

- **Ejecutar verificación periódicamente** (semanal/mensual) para detectar inconsistencias
- **Revisar logs** cuando hay diferencias significativas
- **Mantener backups** de archivos CSV y logs generados
- **Documentar hallazgos** de diferencias para análisis posterior

---

## 🎉 Conclusión

La integración se ha completado exitosamente, consolidando dos aplicaciones Streamlit independientes en una sola interfaz unificada con navegación por radio buttons. La aplicación ahora ofrece:

- **Modo Comparación Facturación**: Análisis detallado entre SQL Server, Snowflake ERP y Snowflake Sellin
- **Modo Verificación ERP**: Validación de integridad de datos con query completo de producción

Ambos modos comparten configuración (fechas, países) y mantienen sus funcionalidades específicas intactas, proporcionando una experiencia de usuario mejorada y consistente.

---

**Última actualización:** 8 de diciembre de 2024 - 13:45
