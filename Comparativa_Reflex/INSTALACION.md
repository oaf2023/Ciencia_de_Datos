# 🚀 Guía de Instalación Detallada - Comparativa Reflex

## 📋 Prerrequisitos

### Windows

1. **Python 3.10 o superior**
   ```powershell
   python --version
   # Debe mostrar Python 3.10.x o superior
   ```

2. **Node.js 16 o superior**
   ```powershell
   node --version
   # Debe mostrar v16.x.x o superior
   ```
   
   Si no está instalado:
   - Descargar desde: https://nodejs.org/
   - Instalar versión LTS

3. **Git** (opcional, para clonar)
   ```powershell
   git --version
   ```

4. **ODBC Driver para SQL Server**
   - Descargar desde: https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server
   - Instalar "ODBC Driver 17 for SQL Server" o superior

## 🔧 Instalación Paso a Paso

### Paso 1: Crear carpeta de proyecto (si no existe)

```powershell
# Si no estás en la carpeta correcta
cd "C:\Ciencia de Datos\Comparativa_Reflex"
```

### Paso 2: Crear entorno virtual

```powershell
# Crear entorno
python -m venv .venv

# Activar (PowerShell)
.\.venv\Scripts\Activate.ps1

# Si hay error de políticas de ejecución
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Verificar activación (debe aparecer (.venv) en el prompt)
```

### Paso 3: Actualizar pip

```powershell
python -m pip install --upgrade pip
```

### Paso 4: Instalar dependencias Python

```powershell
pip install -r requirements.txt
```

Esto instalará:
- `reflex` - Framework principal
- `pandas`, `numpy`, `polars`, `pyarrow` - Procesamiento de datos
- `snowflake-connector-python` - Conector Snowflake
- `sqlalchemy`, `pyodbc` - Conectores SQL Server
- `python-dotenv` - Manejo de variables de entorno
- `colorlog` - Logging con colores

**Tiempo estimado:** 2-5 minutos

### Paso 5: Copiar módulos de negocio

```powershell
# Copiar archivos desde la versión tradicional
Copy-Item "C:\Ciencia de Datos\Comparativa\data_extractor.py" .
Copy-Item "C:\Ciencia de Datos\Comparativa\config.py" .
Copy-Item "C:\Ciencia de Datos\Comparativa\verificar_erp_snowflake.py" .

# Verificar que se copiaron
ls *.py
```

Deberías ver:
- `reflex_app.py` ✅
- `rxconfig.py` ✅
- `data_extractor.py` ✅
- `config.py` ✅
- `verificar_erp_snowflake.py` ✅

### Paso 6: Configurar credenciales Snowflake

```powershell
# Copiar template
Copy-Item .env.example .env

# Editar con notepad
notepad .env

# O con VS Code
code .env
```

**Llenar con tus credenciales:**

```env
SNOWFLAKE_ACCOUNT=abc12345.us-east-1
SNOWFLAKE_USER=tu_usuario
SNOWFLAKE_PASSWORD=tu_password_seguro
SNOWFLAKE_WAREHOUSE=WH_DATOS
SNOWFLAKE_DATABASE=DB_ANALYTICS
SNOWFLAKE_ROLE=ROLE_ANALYTICS
```

**⚠️ IMPORTANTE:**
- Reemplazar TODOS los valores con tus credenciales reales
- NO commitear `.env` a git (ya está en `.gitignore`)

### Paso 7: Crear carpeta de logs

```powershell
New-Item -ItemType Directory -Force -Path "logs"
```

### Paso 8: Inicializar Reflex

```powershell
reflex init
```

Esto:
1. Descarga dependencias Node.js
2. Crea estructura de carpetas (`.web/`, `assets/`)
3. Genera configuración inicial

**Tiempo estimado:** 1-3 minutos

**Salida esperada:**
```
Initializing the web directory.
...
Installing frontend packages...
...
Initialized Reflex app successfully!
```

## ✅ Verificación de Instalación

### Test 1: Verificar imports Python

```powershell
python -c "import reflex; import pandas; import snowflake.connector; print('✓ Imports OK')"
```

Debe mostrar: `✓ Imports OK`

### Test 2: Verificar estructura de proyecto

```powershell
ls
```

Debe incluir:
- `.venv/` - Entorno virtual
- `.web/` - Build de Reflex
- `assets/` - Assets estáticos (opcional)
- `logs/` - Carpeta de logs
- `.env` - Credenciales (⚠️ no commitear)
- `reflex_app.py` - Aplicación principal
- `rxconfig.py` - Config Reflex
- `requirements.txt` - Dependencias

### Test 3: Verificar configuración Snowflake

```powershell
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('Account:', os.getenv('SNOWFLAKE_ACCOUNT'))"
```

Debe mostrar tu cuenta Snowflake (NO `tu_cuenta.region`).

## ▶️ Primera Ejecución

### Ejecutar en modo desarrollo

```powershell
reflex run
```

**Salida esperada:**
```
─────────────────────────────────────────────────────────────
App running at:
│ http://localhost:3000
│ http://0.0.0.0:8000 (Backend API)
─────────────────────────────────────────────────────────────
```

**⏱️ Tiempo de inicio:** 30-60 segundos (primera vez más lento)

### Acceder a la aplicación

1. Abrir navegador
2. Ir a: **http://localhost:3000**
3. Debe cargar la interfaz de la aplicación

## 🐛 Solución de Problemas Comunes

### Error: `reflex: command not found`

**Causa:** Reflex no instalado correctamente

**Solución:**
```powershell
pip install --upgrade reflex
reflex --version
```

### Error: `No module named 'snowflake'`

**Causa:** Paquete Snowflake no instalado

**Solución:**
```powershell
pip install snowflake-connector-python
```

### Error: `pyodbc.InterfaceError: [IM002]`

**Causa:** Driver ODBC SQL Server no instalado

**Solución:**
1. Descargar: https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server
2. Instalar "ODBC Driver 17 for SQL Server"
3. Reiniciar terminal

### Error: Node.js no encontrado

**Causa:** Node.js no instalado

**Solución:**
1. Descargar desde: https://nodejs.org/
2. Instalar versión LTS (18.x o superior)
3. Reiniciar terminal
4. Verificar: `node --version`

### Error: Puerto 3000 ya en uso

**Causa:** Otro proceso usa el puerto

**Solución opción 1 (cambiar puerto):**
```powershell
reflex run --frontend-port 3001
```

**Solución opción 2 (matar proceso):**
```powershell
# Encontrar proceso
Get-Process -Name node

# Matar proceso
Stop-Process -Name node -Force
```

### Error: `PermissionError` al crear `.venv`

**Causa:** Políticas de ejecución Windows

**Solución:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Frontend no carga (pantalla en blanco)

**Causa:** Build corrupto

**Solución:**
```powershell
# Limpiar todo
reflex clean

# Reinicializar
reflex init

# Ejecutar
reflex run
```

### Error de conexión Snowflake

**Verificar credenciales:**
```powershell
# Ver cuenta configurada
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print(os.getenv('SNOWFLAKE_ACCOUNT'))"

# Test de conexión
python -c "
from dotenv import load_dotenv
import os
import snowflake.connector

load_dotenv()

conn = snowflake.connector.connect(
    account=os.getenv('SNOWFLAKE_ACCOUNT'),
    user=os.getenv('SNOWFLAKE_USER'),
    password=os.getenv('SNOWFLAKE_PASSWORD')
)
print('✓ Conexión exitosa')
conn.close()
"
```

## 📦 Instalación en Producción

### Opción 1: Deploy en servidor Linux

```bash
# Instalar deps sistema
sudo apt-get update
sudo apt-get install -y python3.11 python3-pip nodejs npm

# Clonar/copiar proyecto
cd /var/www/comparativa-reflex

# Crear venv
python3 -m venv .venv
source .venv/bin/activate

# Instalar deps
pip install -r requirements.txt

# Configurar .env
cp .env.example .env
nano .env

# Build producción
reflex init
reflex export

# Servir con gunicorn
pip install gunicorn
gunicorn --bind 0.0.0.0:8000 --workers 4 reflex_app:app
```

### Opción 2: Docker (ver README.md)

### Opción 3: Reflex Cloud

```powershell
# Login
reflex login

# Deploy
reflex deploy
```

## 🔄 Actualización de Dependencias

```powershell
# Actualizar pip
python -m pip install --upgrade pip

# Actualizar Reflex
pip install --upgrade reflex

# Actualizar todas las deps
pip install --upgrade -r requirements.txt

# Reinicializar
reflex clean
reflex init
```

## 📚 Siguiente Paso

Una vez instalado correctamente:

1. ✅ Leer `README.md` para guía de uso
2. ✅ Probar con un país y período pequeño
3. ✅ Revisar logs en `logs/` si hay errores
4. ✅ Explorar customización de UI

---

**¿Problemas?** Revisar:
- Logs en `logs/`
- Console de navegador (F12)
- Terminal donde corre `reflex run`
