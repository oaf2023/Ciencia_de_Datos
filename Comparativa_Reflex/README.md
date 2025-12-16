# Sistema de Comparación de Facturación - Versión Reflex

**Versión:** 4.0.0-reflex  
**Framework:** Reflex (Python Full-Stack)  
**Deployment:** Servidor externo (NO Snowflake Streamlit)

## 🎯 ¿Qué es esta versión?

Esta es la versión **Reflex** de la aplicación de comparación de facturación. A diferencia de las versiones Streamlit (tradicional y Snowflake), esta versión:

- ✅ **UI Moderna**: Interfaz React generada automáticamente desde Python
- ✅ **Estado Reactivo**: Actualiza solo los componentes cambiados (más eficiente)
- ✅ **Backend FastAPI**: API REST automática generada por Reflex
- ✅ **Conexión Dual**: Accede a SQL Server Y Snowflake (ventaja sobre versión Snowflake)
- ✅ **Customizable**: Control total sobre estilos y componentes
- ⚠️ **Deployment Externo**: Requiere servidor propio (NO funciona dentro de Snowflake)

## 📋 Comparación de Versiones

| Característica | Tradicional (Streamlit) | Snowflake (Streamlit) | **Reflex** |
|----------------|-------------------------|------------------------|------------|
| Framework | Streamlit | Streamlit | Reflex |
| SQL Server | ✅ | ❌ | ✅ |
| Snowflake | ✅ | ✅ | ✅ |
| Deployment | Local/Cloud | Snowflake | Servidor propio |
| UI | Estándar | Estándar | React (customizable) |
| Estado | session_state | session_state | Clases reactivas |
| Credenciales | .env | Snowflake auto | .env |

## 🚀 Instalación

### Prerrequisitos

1. **Python 3.10+**
2. **Node.js 16+** (para compilar frontend React)
3. **Acceso a Snowflake y SQL Server**

### Paso 1: Clonar/Copiar archivos

```powershell
# Ya estás en C:\Ciencia de Datos\Comparativa_Reflex
```

### Paso 2: Crear entorno virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Paso 3: Instalar dependencias

```powershell
pip install -r requirements.txt
```

Esto instalará:
- Reflex framework
- Pandas, Polars, PyArrow
- Snowflake connector
- SQLAlchemy + pyodbc

### Paso 4: Copiar módulos de negocio

Copiar desde `C:\Ciencia de Datos\Comparativa\`:
- `data_extractor.py`
- `config.py`
- `verificar_erp_snowflake.py`

```powershell
Copy-Item "C:\Ciencia de Datos\Comparativa\data_extractor.py" .
Copy-Item "C:\Ciencia de Datos\Comparativa\config.py" .
Copy-Item "C:\Ciencia de Datos\Comparativa\verificar_erp_snowflake.py" .
```

### Paso 5: Configurar credenciales Snowflake

```powershell
# Copiar template de .env
Copy-Item .env.example .env

# Editar .env con tus credenciales
notepad .env
```

Llenar:
```env
SNOWFLAKE_ACCOUNT=tu_cuenta.region
SNOWFLAKE_USER=tu_usuario
SNOWFLAKE_PASSWORD=tu_password
SNOWFLAKE_WAREHOUSE=tu_warehouse
SNOWFLAKE_DATABASE=tu_database
SNOWFLAKE_ROLE=tu_role
```

### Paso 6: Inicializar Reflex

```powershell
reflex init
```

Esto crea estructura de proyecto y descarga dependencias Node.js.

## ▶️ Ejecutar la Aplicación

### Modo Desarrollo

```powershell
reflex run
```

Esto ejecuta:
- **Backend FastAPI**: http://localhost:8000
- **Frontend React**: http://localhost:3000

Acceder a: **http://localhost:3000**

### Modo Producción

```powershell
reflex export
```

Genera build optimizado en `.web/_static/`.

## 📖 Guía de Uso

### 1. Seleccionar Modo

- **📊 Comparación**: Compara datos entre SQL Server, Snowflake ERP y Snowflake Sellin
- **🔍 Verificación**: Verifica integridad entre SQL Server y Snowflake

### 2. Configurar Parámetros

- **Fecha Inicio/Fin**: Período de análisis
- **Países**: Selecciona uno o más países (Chile, Perú, Colombia, Ecuador)
- **Guardar log**: Habilita logging a archivo

### 3. Ejecutar

Click en **🚀 Ejecutar Comparación** o **🔍 Ejecutar Verificación**

### 4. Ver Resultados

- **Métricas**: Totales y estadísticas en tarjetas superiores
- **Tabla**: Datos detallados con filtros y búsqueda
- **Logs**: Panel desplegable con logs de ejecución
- **Exportar**: Descargar CSV o logs

## 🏗️ Arquitectura Reflex

```
Tu Código Python (reflex_app.py)
         ↓
   Reflex Compiler
         ↓
    ┌────┴────┐
    ↓         ↓
Frontend   Backend
(React)    (FastAPI)
    ↓         ↓
Port 3000  Port 8000
    └────┬────┘
         ↓
    WebSocket
    (Estado bidireccional)
```

### Componentes Clave

- **AppState**: Clase con estado reactivo (variables + métodos)
- **Componentes**: Funciones que retornan `rx.Component` (UI)
- **Eventos**: `on_click`, `on_change` → métodos de AppState
- **Reactivo**: Solo re-renderiza componentes afectados

## 🔧 Customización

### Cambiar Tema

En `reflex_app.py`:

```python
app = rx.App(
    theme=rx.theme(
        appearance="dark",  # "light" o "dark"
        accent_color="blue",  # color principal
    ),
)
```

### Agregar Nueva Métrica

```python
# En AppState
nueva_metrica: int = 0

# En main_content()
metric_card(
    "Nueva Métrica",
    f"{AppState.nueva_metrica:,}",
)
```

### Agregar Nueva Página

```python
def nueva_pagina() -> rx.Component:
    return rx.box(rx.heading("Nueva Página"))

app.add_page(nueva_pagina, route="/nueva")
```

## 🐳 Deployment con Docker

### Crear Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar Node.js
RUN apt-get update && apt-get install -y nodejs npm

# Copiar archivos
COPY requirements.txt .
COPY reflex_app.py .
COPY rxconfig.py .
COPY data_extractor.py .
COPY config.py .
COPY verificar_erp_snowflake.py .

# Instalar deps Python
RUN pip install --no-cache-dir -r requirements.txt

# Inicializar Reflex
RUN reflex init

# Exportar build
RUN reflex export

# Exponer puerto
EXPOSE 8000

# Ejecutar
CMD ["reflex", "run", "--env", "prod"]
```

### Build y Run

```powershell
docker build -t comparativa-reflex .
docker run -p 8000:8000 --env-file .env comparativa-reflex
```

## ☁️ Deployment a Reflex Cloud

```powershell
# Login
reflex login

# Deploy
reflex deploy
```

Sigue el wizard para configurar dominio y secrets.

## 📊 Diferencias con Streamlit

| Aspecto | Streamlit | Reflex |
|---------|-----------|--------|
| **Ejecución** | Re-ejecuta todo el script | Actualiza solo componentes cambiados |
| **Estado** | `st.session_state` (dict) | Clases con tipado fuerte |
| **UI** | Componentes limitados | Componentes React ilimitados |
| **Customización** | CSS limitado | Control total CSS/JS |
| **Performance** | Lenta en apps grandes | Rápida (actualización selectiva) |
| **Curva aprendizaje** | Baja | Media |
| **Deploy** | Simple (Cloud/Snowflake) | Requiere servidor |

## 🔒 Seguridad

- **Credenciales**: NUNCA commitear `.env` (agregado a `.gitignore`)
- **SQL Server**: Credenciales en `config.py` (cifrar en producción)
- **Snowflake**: Usar roles con privilegios mínimos
- **CORS**: En producción, configurar origins permitidos en `rxconfig.py`

## 🐛 Troubleshooting

### Error: `reflex: command not found`

```powershell
pip install --upgrade reflex
```

### Error: Node.js no encontrado

Instalar Node.js desde https://nodejs.org/

### Error de conexión Snowflake

Verificar `.env`:
```powershell
cat .env
```

Probar conexión:
```python
import snowflake.connector
conn = snowflake.connector.connect(
    account="tu_cuenta",
    user="tu_usuario",
    password="tu_password"
)
```

### Frontend no carga

Limpiar cache:
```powershell
reflex clean
reflex init
reflex run
```

## 📚 Recursos

- **Reflex Docs**: https://reflex.dev/docs
- **Reflex Examples**: https://github.com/reflex-dev/reflex-examples
- **Snowflake Python**: https://docs.snowflake.com/en/user-guide/python-connector
- **FastAPI Docs**: https://fastapi.tiangolo.com/

## 📞 Soporte

Para issues o preguntas:
1. Revisar logs en `logs/`
2. Verificar configuración en `.env` y `config.py`
3. Consultar documentación Reflex

---

**Versión:** 4.0.0-reflex  
**Última actualización:** 2025-01-XX  
**Autor:** Equipo de Datos
