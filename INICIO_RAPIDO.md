# 🚀 Inicio Rápido - Sistema de Hashing v2.1.0

**¿Primera vez usando el sistema? Sigue esta guía.**

---

## ⚡ Setup en 3 Pasos

### **1. Instalar Dependencias**
```powershell
pip install pandas python-dotenv
```

**Opcional (para dashboard):**
```powershell
pip install streamlit plotly
```

### **2. Configurar Entorno**

**Opción A: Usar valores por defecto (Windows)**
```python
# No requiere configuración - usa C:/Ciencia de Datos/hashados
from hashados.hash_control import HashControlador
controlador = HashControlador()
```

**Opción B: Configurar con .env**
```powershell
# Copiar template
copy .env.example .env

# Editar .env y configurar rutas
notepad .env
```

```bash
# En .env
HASH_BASE_DIR=D:/MiProyecto/hashados
HASH_BACKUP_AUTO=true
HASH_EMAIL_ENABLED=false
```

### **3. Usar el Sistema**
```python
import pandas as pd
from hashados.hash_control import HashControlador

# Inicializar
controlador = HashControlador()

# Cargar datos
df = pd.read_csv("ventas.csv")

# Verificar integridad
resultado = controlador.procesar_tabla(
    df=df,
    pais="Chile",
    tabla="Ventas",
    columnas_clave=['Fecha', 'ID'],
    columnas_float=['Monto']
)

# Resultado
print(resultado['verificacion']['mensaje'])
```

---

## 📊 Dashboard (Opcional)

```powershell
streamlit run dashboard_alertas.py
```

Abre: http://localhost:8501

---

## 🔧 Configuración Avanzada

### **Entornos Soportados**

| Entorno | Configuración |
|---------|---------------|
| **Local** | `.env` o valores por defecto |
| **Docker** | Variables de entorno en `docker-compose.yml` |
| **Azure** | Variables en Container Instance / App Service |
| **AWS** | Variables en ECS Task Definition |
| **GCP** | Variables en Cloud Run |

### **Ejemplos por Entorno**

```python
# LOCAL
controlador = HashControlador()

# DOCKER (lee env vars del contenedor)
controlador = HashControlador()

# CLOUD (lee env vars de la plataforma)
controlador = HashControlador()
```

**Mismo código funciona en todos los entornos!** ✨

---

## 📖 Documentación Completa

| Documento | Contenido |
|-----------|-----------|
| [README_V2.1.md](README_V2.1.md) | Documentación completa de funcionalidades |
| [CONFIGURACION_ENTORNOS.md](CONFIGURACION_ENTORNOS.md) | Guía detallada por entorno (Docker, Azure, AWS, GCP) |
| [.env.example](.env.example) | Template de variables de entorno |
| [ejemplo_configuracion.py](ejemplo_configuracion.py) | Ejemplos de configuración |
| [ejemplo_v2.1.py](ejemplo_v2.1.py) | Ejemplos de funcionalidades v2.1 |

---

## ❓ Troubleshooting

### **Error: No encuentra directorios**
```python
# Ver configuración cargada
from hashados.config import obtener_configuracion
config = obtener_configuracion()
print(config.to_dict())
```

### **Error: Variables .env no se cargan**
```powershell
# Instalar python-dotenv
pip install python-dotenv

# Verificar ubicación de .env (debe estar en directorio base)
```

### **Test de configuración**
```powershell
python ejemplo_configuracion.py
```

---

## 🎯 Características Principales v2.1.0

- ✅ **Configuración multi-entorno** (local, Docker, Cloud)
- ✅ **Backup automático** (configurable)
- ✅ **Notificaciones email** (opcional)
- ✅ **Dashboard web** (Streamlit)
- ✅ **Variables de entorno** (.env o sistema)
- ✅ **Sin cambios de código** entre entornos

---

## 🆘 Soporte

**Errores comunes:**
- Revisar logs en `control/alertas.log`
- Verificar configuración en `config_tablas.json`
- Ver variables de entorno cargadas

**Recursos:**
- Documentación completa: README_V2.1.md
- Ejemplos: ejemplo_v2.1.py, ejemplo_configuracion.py
- Setup automático: `python setup_config.py`

---

**Sistema de Hashing v2.1.0 - Listo para Producción** 🚀
