# Sistema de Control de Integridad - Versión 2.1.0

**Fecha:** 16 de diciembre de 2025  
**Autor:** Ciencia de Datos

---

## 🎯 Nuevas Funcionalidades Implementadas

Versión 2.1.0 agrega **4 mejoras críticas** con **configuración opcional** para máxima flexibilidad:

### ✅ 1. Configuración Centralizada Multi-Entorno
### ✅ 2. Backup Automático de Control
### ✅ 3. Notificaciones por Email
### ✅ 4. Dashboard Streamlit Interactivo

---

## 🌍 **NUEVO: Configuración Centralizada**

### **Descripción**
Sistema de configuración flexible que permite ejecutar el mismo código en **cualquier entorno** sin modificaciones:
- ✅ Local (Windows/Linux/Mac)
- ✅ Docker / Kubernetes
- ✅ Azure Cloud (ACI, AKS, Functions)
- ✅ AWS (ECS, Lambda, EC2)
- ✅ GCP (Cloud Run, GKE, Compute)

### **Prioridad de Configuración**
```
1. Variables de entorno (.env o sistema)  ← MAYOR PRIORIDAD
2. Parámetros del constructor (código)
3. config_tablas.json (archivo)
4. Valores por defecto                    ← MENOR PRIORIDAD
```

### **Uso Básico**

**Local - Valores por defecto:**
```python
from hashados.hash_control import HashControlador

# Usa C:/Ciencia de Datos/hashados
controlador = HashControlador()
```

**Local - Variables de entorno (.env):**
```bash
# Crear archivo .env
HASH_BASE_DIR=D:/MiProyecto/hashados
HASH_BACKUP_AUTO=true
HASH_EMAIL_ENABLED=false
```
```python
# Python carga .env automáticamente (si tienes python-dotenv)
controlador = HashControlador()  # Lee .env
```

**Docker - Variables de entorno:**
```yaml
# docker-compose.yml
environment:
  HASH_BASE_DIR: /app/hashados
  HASH_BACKUP_DIR: /mnt/backups
  HASH_BACKUP_AUTO: "true"
```
```python
# Mismo código, diferentes rutas
controlador = HashControlador()  # Lee env vars
```

**Cloud (Azure/AWS/GCP):**
```bash
# Variables de entorno del contenedor
HASH_BASE_DIR=/mnt/storage/hashados
HASH_BACKUP_DIR=/mnt/backups
HASH_LOGS_DIR=/var/log/hashados
```
```python
# Sin cambios de código
controlador = HashControlador()
```

### **Variables de Entorno Soportadas**

| Variable | Descripción | Ejemplo |
|----------|-------------|---------|
| `HASH_BASE_DIR` | Directorio base | `/app/hashados` |
| `HASH_CONTROL_DIR` | Directorio de control | `/app/control` |
| `HASH_BACKUP_DIR` | Directorio de backups | `/mnt/backups` |
| `HASH_LOGS_DIR` | Directorio de logs | `/var/log/hash` |
| `HASH_BACKUP_AUTO` | Backup automático | `true` / `false` |
| `HASH_EMAIL_ENABLED` | Emails activados | `true` / `false` |
| `HASH_SMTP_SERVER` | Servidor SMTP | `smtp.gmail.com` |
| `HASH_SMTP_PASSWORD` | Password SMTP | `app_password` |

**Ver lista completa:** [CONFIGURACION_ENTORNOS.md](CONFIGURACION_ENTORNOS.md)

### **Archivos de Configuración**

| Archivo | Descripción |
|---------|-------------|
| [config.py](config.py) | Módulo de configuración centralizada |
| [.env.example](.env.example) | Template de variables de entorno |
| [.gitignore](.gitignore) | Archivos a ignorar (incluye .env) |
| [CONFIGURACION_ENTORNOS.md](CONFIGURACION_ENTORNOS.md) | Guía completa por entorno |

---

## 📦 1. Backup Automático de Control

### **Descripción**
Crea backup del archivo `control.jsonl` automáticamente **antes de cada guardado** para prevenir pérdida de datos.

### **Configuración**

#### **Opción A: Mediante `config_tablas.json` (Recomendado)**
```json
{
  "configuracion_global": {
    "backup_automatico": true  // true = ACTIVADO, false = DESACTIVADO
  }
}
```

#### **Opción B: Por código**
```python
from hashados.hash_control import HashControlador

# Activar backup automático
controlador = HashControlador(backup_automatico=True)

# Desactivar backup automático
controlador = HashControlador(backup_automatico=False)
```

### **Comportamiento**
- **Activado (`true`):** Crea backup en `control/backups/control_backup_YYYYMMDD_HHMMSS.jsonl` antes de cada `guardar_control()`
- **Desactivado (`false`):** No crea backups (comportamiento v2.0)

### **Ubicación de Backups**
```
hashados/
└── control/
    └── backups/
        ├── control_backup_20251216_083015.jsonl
        ├── control_backup_20251216_143522.jsonl
        └── control_backup_20251216_200145.jsonl
```

### **Ventajas**
- ✅ Recuperación ante errores humanos
- ✅ Historial completo de estados previos
- ✅ Sin impacto en performance (operación rápida)
- ✅ Completamente automático y transparente

### **Ejemplo de Uso**
```python
# config_tablas.json con backup_automatico: true

from hashados.hash_control import HashControlador
import pandas as pd

# Inicializar (lee config automáticamente)
controlador = HashControlador()

# Procesar datos
df = pd.read_csv("ventas.csv")
resultado = controlador.procesar_tabla(
    df=df,
    pais="Chile",
    tabla="Ventas",
    columnas_clave=['Fecha', 'ID']
)

# Backup automático creado en:
# control/backups/control_backup_20251216_143522.jsonl
```

---

## 📧 2. Notificaciones por Email

### **Descripción**
Envía emails automáticos cuando se detectan **modificaciones en datos históricos**.

### **Configuración**

#### **Paso 1: Configurar `config_tablas.json`**
```json
{
  "notificaciones": {
    "email_enabled": true,              // ACTIVAR/DESACTIVAR
    "smtp_server": "smtp.gmail.com",    // Servidor SMTP
    "smtp_port": 587,                   // Puerto (587 para TLS)
    "smtp_user": "alertas@empresa.com", // Email origen
    "smtp_password": "app_password_123",// Password de aplicación
    "destinatarios": [                  // Lista de destinatarios
      "admin@empresa.com",
      "dataops@empresa.com",
      "cienciadatos@empresa.com"
    ],
    "asunto_plantilla": "[ALERTA HASH] Modificación detectada: {tabla} - {pais}"
  }
}
```

#### **Paso 2: Configurar Email de Origen (Gmail)**

**Para Gmail:**
1. Ir a [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. Generar password de aplicación
3. Usar password generado en `smtp_password`

**Para Office 365:**
```json
{
  "smtp_server": "smtp.office365.com",
  "smtp_port": 587
}
```

**Para otros SMTP:**
Consultar documentación del proveedor para `smtp_server` y `smtp_port`.

### **Uso Automático**
```python
from hashados.hash_control import HashControlador

# Inicializar (lee config automáticamente)
controlador = HashControlador()

# Procesar datos
resultado = controlador.procesar_tabla(...)

# Si se detecta modificación Y email_enabled=true:
# → Email enviado automáticamente a todos los destinatarios
```

### **Uso Manual (Avanzado)**
```python
from hashados.notificaciones import NotificadorEmail

# Inicializar notificador
notificador = NotificadorEmail()

# Test de configuración (sin enviar email)
status = notificador.test_configuracion()
print(status)
# {
#   'enabled': True,
#   'smtp_server': 'smtp.gmail.com',
#   'num_destinatarios': 3,
#   'config_completa': True
# }

# Enviar alerta manual
notificador.enviar_alerta_modificacion(
    pais="Chile",
    tabla="Ventas",
    resultado=resultado,
    diferencias_path=Path("control/diferencias/diff_20251216.csv")
)
```

### **Contenido del Email**
El email HTML incluye:
- ⚠️ **Alerta visual** con país y tabla afectada
- 📊 **Métricas:** Total registros, versión, hash
- 🔍 **Mensaje:** Descripción del problema
- ✅ **Acción recomendada:** Qué hacer
- 📄 **Ruta al reporte** de diferencias (si existe)

### **Ventajas**
- ✅ Alertas inmediatas en tiempo real
- ✅ Múltiples destinatarios
- ✅ Email HTML profesional
- ✅ Completamente configurable
- ✅ Fácil integración con sistemas de alertas

### **Desactivar Temporalmente**
```json
{
  "notificaciones": {
    "email_enabled": false  // Desactiva emails sin borrar config
  }
}
```

---

## 📊 3. Dashboard Streamlit Interactivo

### **Descripción**
Dashboard web interactivo para visualizar alertas, historial y estadísticas del sistema de hashing.

### **Ejecutar Dashboard**
```powershell
# Navegar a carpeta
cd "C:\Ciencia de Datos\hashados"

# Ejecutar dashboard
streamlit run dashboard_alertas.py
```

El dashboard se abrirá automáticamente en: `http://localhost:8501`

### **Funcionalidades del Dashboard**

#### **Pantalla Principal**
- 📊 **Métricas Globales:**
  - Total de controles ejecutados
  - Número de tablas monitoreadas
  - Países cubiertos
  - Modificaciones detectadas

#### **🚨 Alertas Recientes**
- Lista de modificaciones detectadas en últimos N días (configurable)
- Expandibles para ver detalles: versión, registros, hash, período

#### **📈 Tab: Timeline**
- Gráfico de línea temporal mostrando controles por día
- Diferenciado por estado (inicial, actualizado, modificado)
- Interactivo con zoom y hover

#### **📊 Tab: Análisis**
- Gráfico de barras: modificaciones por tabla
- Identifica tablas problemáticas
- Escala de colores por frecuencia

#### **🔍 Tab: Detalle por Tabla**
- Selector de tabla
- Estadísticas específicas
- Historial completo de la tabla seleccionada

#### **📄 Tab: Logs**
- Visor de `alertas.log` en tiempo real
- Últimas 50 líneas
- Útil para debugging

### **Configuración del Dashboard**

#### **Sidebar - Filtros**
- 🔄 **Recargar Datos:** Actualiza vista con datos más recientes
- 📅 **Días para alertas:** Ajusta ventana temporal (1-30 días)

#### **Auto-Refresh (Opcional)**
Agregar a `config_tablas.json`:
```json
{
  "dashboard": {
    "enabled": true,
    "puerto": 8501,
    "dias_alertas_default": 7,
    "auto_refresh_segundos": 300  // Recargar cada 5 min
  }
}
```

### **Capturas de Pantalla (Ejemplo)**

**Métricas Principales:**
```
┌──────────────────┬──────────────────┬──────────────────┬──────────────────┐
│ 📊 Total Controles│ 📋 Tablas       │ 🌍 Países        │ ⚠️ Modificaciones│
│      1,247        │       11         │       4          │        3         │
└──────────────────┴──────────────────┴──────────────────┴──────────────────┘
```

**Alertas Recientes:**
```
⚠️ 3 modificación(es) detectada(s)

🔴 Chile - facGC_VtClienteProducto | 2025-12-16 08:30
  Versión: 45          Hash: a3f5b82c1d4e...
  Registros: 125,340   Período: 2025-09-17 a 2025-12-16

🔴 Peru - movGC_vtDocumentoVtaCab | 2025-12-15 14:22
  Versión: 32          Hash: def45678abcd...
  Registros: 89,521    Período: 2025-09-16 a 2025-12-15
```

### **Ventajas del Dashboard**
- ✅ Visualización clara y profesional
- ✅ Interactividad (zoom, filtros, drill-down)
- ✅ No requiere conocimientos técnicos
- ✅ Ideal para presentaciones a management
- ✅ Actualización en tiempo real

### **Requisitos**
```powershell
pip install streamlit plotly
```

---

## 🔧 Configuración Completa (`config_tablas.json`)

### **Template Completo**
```json
{
  "tablas": [
    {
      "nombre": "facGC_VtClienteProducto",
      "descripcion": "Facturación de ventas por cliente y producto",
      "paises": ["Chile", "Peru", "Uruguay", "Argentina"],
      "columnas_clave": ["Fecha", "Cliente", "Producto"],
      "columnas_float": ["Monto", "Cantidad", "Precio"],
      "ventana_dias": 90,
      "campo_fecha": "Fecha",
      "campo_pais": "Pais",
      "buscar_diferencias": 1
    }
  ],
  "configuracion_global": {
    "base_dir": "C:/Ciencia de Datos/hashados",
    "decimales_float": 2,
    "encoding": "utf-8",
    "backup_automatico": true,
    "dias_retencion_diferencias": 30,
    "buscar_diferencias_default": 1
  },
  "notificaciones": {
    "email_enabled": false,
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "smtp_user": "tu_email@gmail.com",
    "smtp_password": "tu_password_app",
    "destinatarios": [
      "admin@empresa.com",
      "dataops@empresa.com"
    ],
    "asunto_plantilla": "[ALERTA HASH] Modificación detectada: {tabla} - {pais}"
  },
  "dashboard": {
    "enabled": false,
    "puerto": 8501,
    "dias_alertas_default": 7,
    "auto_refresh_segundos": 300
  }
}
```

---

## 🚀 Workflow Completo v2.1.0

### **Escenario: Detección con Todas las Mejoras Activadas**

```python
from hashados.hash_control import HashControlador
import pandas as pd
import pyodbc

# 1. Configurar conexión SQL Server
conn = pyodbc.connect(
    'DRIVER={SQL Server};'
    'SERVER=mi_servidor;'
    'DATABASE=mi_db;'
    'Trusted_Connection=yes;'
)

# 2. Descargar datos
query = """
SELECT * 
FROM facGC_VtClienteProducto
WHERE Fecha >= DATEADD(DAY, -90, GETDATE())
  AND Pais = 'Chile'
"""
df = pd.read_sql(query, conn)

# 3. Inicializar controlador (lee config_tablas.json)
# backup_automatico: true → Activa backups
# email_enabled: true → Activa notificaciones
controlador = HashControlador()

# 4. Procesar datos
resultado = controlador.procesar_tabla(
    df=df,
    pais="Chile",
    tabla="facGC_VtClienteProducto",
    columnas_clave=['Fecha', 'Cliente', 'Producto'],
    columnas_float=['Monto', 'Cantidad', 'Precio']
)

# 5. Resultados automáticos según detección:
# 
# ✅ SIN MODIFICACIÓN:
#    - Guarda control nuevo
#    - Backup automático creado
#    - No envía email
#
# ⚠️ CON MODIFICACIÓN:
#    - Guarda control con estado "modificacion_detectada"
#    - Backup automático creado
#    - Email enviado a destinatarios
#    - Reporte de diferencias generado (si df_anterior disponible)
#    - Alerta guardada en alertas.log

# 6. Revisar resultado
print(resultado['verificacion']['mensaje'])

# 7. Monitorear en Dashboard
# streamlit run dashboard_alertas.py
```

---

## 📝 Ejemplos de Uso por Funcionalidad

### **Ejemplo 1: Solo Backup Automático**
```json
// config_tablas.json
{
  "configuracion_global": {
    "backup_automatico": true
  },
  "notificaciones": {
    "email_enabled": false
  }
}
```
```python
# Resultado: Backups creados, sin emails
controlador = HashControlador()
resultado = controlador.procesar_tabla(...)
```

### **Ejemplo 2: Solo Notificaciones Email**
```json
{
  "configuracion_global": {
    "backup_automatico": false
  },
  "notificaciones": {
    "email_enabled": true,
    "smtp_server": "smtp.gmail.com",
    ...
  }
}
```
```python
# Resultado: Emails enviados, sin backups
controlador = HashControlador()
resultado = controlador.procesar_tabla(...)
```

### **Ejemplo 3: Todo Activado**
```json
{
  "configuracion_global": {
    "backup_automatico": true
  },
  "notificaciones": {
    "email_enabled": true,
    ...
  }
}
```
```python
# Resultado: Backups + Emails + Dashboard disponible
controlador = HashControlador()
resultado = controlador.procesar_tabla(...)
```

### **Ejemplo 4: Configuración por Código (Override)**
```python
# Forzar opciones sin modificar config_tablas.json
controlador = HashControlador(
    backup_automatico=True,       # Activar backups
    notificaciones_email=False    # Desactivar emails
)
```

---

## 🔍 Testing de Funcionalidades

### **Test 1: Backup Automático**
```python
from hashados.hash_control import HashControlador
from pathlib import Path
import pandas as pd

# Activar backup
controlador = HashControlador(backup_automatico=True)

# Procesar datos
df = pd.DataFrame({'A': [1, 2, 3], 'B': [10, 20, 30]})
resultado = controlador.procesar_tabla(
    df=df,
    pais="Test",
    tabla="TestBackup",
    columnas_clave=['A']
)

# Verificar backup creado
backup_dir = Path("C:/Ciencia de Datos/hashados/control/backups")
backups = list(backup_dir.glob("control_backup_*.jsonl"))
print(f"✅ Backups creados: {len(backups)}")
```

### **Test 2: Notificaciones Email**
```python
from hashados.notificaciones import NotificadorEmail

# Test de configuración (sin enviar)
notificador = NotificadorEmail()
status = notificador.test_configuracion()

print(f"Email habilitado: {status['enabled']}")
print(f"SMTP Server: {status['smtp_server']}")
print(f"Destinatarios: {status['num_destinatarios']}")
print(f"Config completa: {status['config_completa']}")

# Enviar email de prueba (solo si config completa)
if status['config_completa']:
    resultado_test = {
        'verificacion': {
            'resultado': 'MODIFICADO',
            'mensaje': '⚠️ Test de email',
            'accion_recomendada': 'Revisar configuración'
        },
        'hash_nuevo': 'test123abc',
        'total_registros': 1000,
        'version': 1
    }
    notificador.enviar_alerta_modificacion(
        pais="Test",
        tabla="TestEmail",
        resultado=resultado_test
    )
```

### **Test 3: Dashboard**
```powershell
# Abrir terminal en hashados/
cd "C:\Ciencia de Datos\hashados"

# Ejecutar dashboard
streamlit run dashboard_alertas.py

# Abrir navegador:
# http://localhost:8501

# Verificar que se muestran:
# - Métricas correctas
# - Alertas recientes
# - Gráficos interactivos
```

---

## 📂 Estructura de Archivos v2.1.0

```
hashados/
├── hash_control.py              # ⚙️ Módulo principal (actualizado)
├── utils.py                     # 🔧 Funciones auxiliares
├── notificaciones.py            # ✉️ NUEVO: Módulo de emails
├── dashboard_alertas.py         # 📊 NUEVO: Dashboard Streamlit
├── config_tablas.json           # ⚙️ Configuración (actualizado)
├── README.md                    # 📖 Documentación v2.0
├── README_V2.1.md               # 📖 NUEVO: Documentación v2.1
├── CHANGELOG_v2.1.0.md          # 📝 Changelog detallado
├── ejemplo_uso.py               # 💡 Ejemplos básicos
├── ejemplo_optimizaciones.py   # ⚡ Ejemplos performance
├── control/                     # 📁 Archivos de control
│   ├── control.jsonl            # 📄 Historial de hashes
│   ├── alertas.log              # 🚨 Log de alertas
│   ├── diferencias/             # 📊 Reportes de diferencias
│   │   ├── diff_Chile_Ventas_20251216.csv
│   │   └── ...
│   └── backups/                 # 📦 NUEVO: Backups automáticos
│       ├── control_backup_20251216_083015.jsonl
│       ├── control_backup_20251216_143522.jsonl
│       └── ...
└── __pycache__/
```

---

## ⚠️ Consideraciones de Seguridad

### **Passwords en config_tablas.json**
```json
{
  "notificaciones": {
    "smtp_password": "NO_GUARDAR_PASSWORD_REAL_AQUI"
  }
}
```

**Recomendaciones:**
1. **Producción:** Usar variables de entorno
   ```python
   import os
   config['smtp_password'] = os.getenv('SMTP_PASSWORD')
   ```

2. **Desarrollo:** Usar `.gitignore`
   ```
   config_tablas.json
   *.jsonl
   ```

3. **Alternativa:** Archivo separado `secrets.json` (no versionado)

### **Permisos de Archivos**
- Backups contienen historial completo → Restringir acceso
- Logs pueden contener info sensible → Auditar acceso

---

## 🎯 Resumen de Cambios v2.0 → v2.1.0

| Característica | v2.0 | v2.1.0 |
|----------------|------|---------|
| **Detección de modificaciones** | ✅ | ✅ |
| **Logs estructurados** | ✅ | ✅ |
| **Reportes de diferencias** | ✅ | ✅ |
| **Procesamiento paralelo** | ✅ | ✅ |
| **Caché de hashes** | ✅ | ✅ |
| **Sampling rápido** | ✅ | ✅ |
| **Backup automático** | ❌ Manual | ✅ **Automático configurable** |
| **Notificaciones email** | ❌ | ✅ **SMTP automático** |
| **Dashboard visual** | ❌ | ✅ **Streamlit interactivo** |
| **Configuración flexible** | Parcial | ✅ **Completa en JSON** |

---

## 📚 Recursos Adicionales

- **Documentación v2.0:** [README.md](README.md)
- **Changelog detallado:** [CHANGELOG_v2.1.0.md](CHANGELOG_v2.1.0.md)
- **Ejemplos básicos:** [ejemplo_uso.py](ejemplo_uso.py)
- **Ejemplos performance:** [ejemplo_optimizaciones.py](ejemplo_optimizaciones.py)
- **Guía de Gobierno de Datos:** [AGENTS.MD](../AGENTS.MD)

---

## 🐛 Troubleshooting

### **Email no se envía**
```python
# Verificar configuración
from hashados.notificaciones import NotificadorEmail
notificador = NotificadorEmail()
status = notificador.test_configuracion()
print(status)

# Si config_completa = False:
# → Revisar smtp_server, smtp_user, smtp_password, destinatarios
```

### **Dashboard no inicia**
```powershell
# Instalar dependencias
pip install streamlit plotly

# Verificar puerto disponible
netstat -an | findstr 8501

# Cambiar puerto si necesario
streamlit run dashboard_alertas.py --server.port 8502
```

### **Backups no se crean**
```python
# Verificar configuración
controlador = HashControlador()
print(f"Backup automático: {controlador.backup_automatico}")

# Si False:
# → Activar en config_tablas.json: "backup_automatico": true
# → O forzar por código: HashControlador(backup_automatico=True)
```

---

## 👤 Autor y Soporte

**Ciencia de Datos**  
Fecha: 16 de diciembre de 2025  
Versión: 2.1.0

Para consultas o mejoras, revisar logs en `control/alertas.log` y verificar configuración en `config_tablas.json`.

---

**🎉 Sistema de Control de Integridad v2.1.0 - Producción Ready**
