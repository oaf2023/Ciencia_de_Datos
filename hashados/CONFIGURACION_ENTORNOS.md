# Guía de Configuración por Entorno - Sistema de Hashing
**Versión 2.1.0**  
**Fecha:** 16 de diciembre de 2025

---

## 📋 Tabla de Contenidos

1. [Introducción](#introducción)
2. [Configuración Local](#configuración-local)
3. [Configuración Docker](#configuración-docker)
4. [Configuración Azure](#configuración-azure)
5. [Configuración AWS](#configuración-aws)
6. [Configuración GCP](#configuración-gcp)
7. [Variables de Entorno](#variables-de-entorno)
8. [Troubleshooting](#troubleshooting)

---

## 🎯 Introducción

El sistema de hashing soporta configuración flexible mediante:

**Prioridad de configuración (de mayor a menor):**
1. ✅ **Variables de entorno** (.env o sistema)
2. ✅ **Parámetros de código** (constructor)
3. ✅ **config_tablas.json** (archivo)
4. ✅ **Valores por defecto** (hardcoded)

**Ventajas:**
- ✅ Mismo código funciona en cualquier entorno
- ✅ No requiere cambios de código entre dev/prod
- ✅ Soporta secretos seguros (no versionados)
- ✅ Compatible con Docker, Kubernetes, Cloud

---

## 💻 Configuración Local

### **Windows Local**

**Opción A: Usar valores por defecto**
```python
from hashados.hash_control import HashControlador

# Usa C:/Ciencia de Datos/hashados por defecto
controlador = HashControlador()
```

**Opción B: Variables de entorno (.env)**
```bash
# Crear archivo .env
HASH_BASE_DIR=C:/MisProyectos/hashados
HASH_BACKUP_AUTO=true
HASH_EMAIL_ENABLED=false
```

```python
# Python carga .env automáticamente
from hashados.hash_control import HashControlador

controlador = HashControlador()  # Lee .env
```

**Opción C: Configuración por código**
```python
from hashados.hash_control import HashControlador

controlador = HashControlador(
    base_dir="D:/Datos/hashados",
    backup_automatico=True,
    notificaciones_email=False
)
```

### **Linux/Mac Local**

**.env**
```bash
HASH_BASE_DIR=/home/user/hashados
HASH_BACKUP_AUTO=true
HASH_EMAIL_ENABLED=false
```

```python
from hashados.hash_control import HashControlador

controlador = HashControlador()
```

---

## 🐳 Configuración Docker

### **Dockerfile**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Copiar archivos
COPY hashados/ /app/hashados/
COPY requirements.txt /app/

# Instalar dependencias
RUN pip install -r requirements.txt

# Crear directorios de volumen
RUN mkdir -p /app/hashados/control /mnt/backups /var/log/hashados

# Variables de entorno por defecto
ENV HASH_BASE_DIR=/app/hashados
ENV HASH_CONTROL_DIR=/app/hashados/control
ENV HASH_BACKUP_DIR=/mnt/backups
ENV HASH_LOGS_DIR=/var/log/hashados
ENV HASH_BACKUP_AUTO=true

CMD ["python", "main.py"]
```

### **docker-compose.yml**
```yaml
version: '3.8'

services:
  hashing:
    build: .
    environment:
      # Configuración de directorios
      HASH_BASE_DIR: /app/hashados
      HASH_BACKUP_DIR: /mnt/backups
      HASH_LOGS_DIR: /var/log/hashados
      
      # Opciones
      HASH_BACKUP_AUTO: "true"
      HASH_EMAIL_ENABLED: "true"
      
      # SMTP (desde secrets)
      HASH_SMTP_SERVER: smtp.gmail.com
      HASH_SMTP_PORT: 587
      HASH_SMTP_USER: ${SMTP_USER}
      HASH_SMTP_PASSWORD: ${SMTP_PASSWORD}
      HASH_EMAIL_DESTINATARIOS: admin@empresa.com,ops@empresa.com
    
    volumes:
      # Persistencia de control
      - ./data/control:/app/hashados/control
      # Backups en volumen separado
      - ./data/backups:/mnt/backups
      # Logs
      - ./data/logs:/var/log/hashados
    
    restart: unless-stopped
```

### **Ejecutar Docker**
```powershell
# Crear archivo .env para secrets
echo "SMTP_USER=user@gmail.com" > .env
echo "SMTP_PASSWORD=app_password" >> .env

# Ejecutar
docker-compose up -d

# Ver logs
docker-compose logs -f hashing
```

---

## ☁️ Configuración Azure

### **Azure Container Instances (ACI)**

**Variables de entorno en portal Azure:**
```
HASH_BASE_DIR=/mnt/storage/hashados
HASH_BACKUP_DIR=/mnt/backups
HASH_LOGS_DIR=/var/log/hashados
HASH_BACKUP_AUTO=true
HASH_EMAIL_ENABLED=true
HASH_SMTP_SERVER=smtp.office365.com
HASH_SMTP_PORT=587
```

**Montar Azure Blob Storage:**
```yaml
# azure-deploy.yaml
apiVersion: 2019-12-01
location: eastus
name: hashing-container
properties:
  containers:
  - name: hashing
    properties:
      image: myregistry.azurecr.io/hashing:latest
      resources:
        requests:
          cpu: 1.0
          memoryInGB: 2.0
      environmentVariables:
      - name: HASH_BASE_DIR
        value: /mnt/storage/hashados
      - name: HASH_BACKUP_AUTO
        value: true
      - name: HASH_SMTP_PASSWORD
        secureValue: <from-keyvault>
      volumeMounts:
      - name: storage
        mountPath: /mnt/storage
      - name: backups
        mountPath: /mnt/backups
  
  volumes:
  - name: storage
    azureFile:
      shareName: hashados-data
      storageAccountName: mystorageaccount
      storageAccountKey: <key>
  - name: backups
    azureFile:
      shareName: hashados-backups
      storageAccountName: mystorageaccount
      storageAccountKey: <key>
```

**Usar Azure Key Vault:**
```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
import os

# Obtener secretos
credential = DefaultAzureCredential()
client = SecretClient(vault_url="https://myvault.vault.azure.net/", credential=credential)

# Configurar variables de entorno desde Key Vault
os.environ['HASH_SMTP_PASSWORD'] = client.get_secret("smtp-password").value
os.environ['HASH_SMTP_USER'] = client.get_secret("smtp-user").value

# Inicializar (usa env vars)
from hashados.hash_control import HashControlador
controlador = HashControlador()
```

---

## 🚀 Configuración AWS

### **AWS ECS (Fargate)**

**Task Definition JSON:**
```json
{
  "family": "hashing-task",
  "containerDefinitions": [
    {
      "name": "hashing",
      "image": "myaccount.dkr.ecr.us-east-1.amazonaws.com/hashing:latest",
      "environment": [
        {"name": "HASH_BASE_DIR", "value": "/efs/hashados"},
        {"name": "HASH_BACKUP_DIR", "value": "/efs/backups"},
        {"name": "HASH_LOGS_DIR", "value": "/var/log/hashados"},
        {"name": "HASH_BACKUP_AUTO", "value": "true"},
        {"name": "HASH_EMAIL_ENABLED", "value": "true"}
      ],
      "secrets": [
        {
          "name": "HASH_SMTP_PASSWORD",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456:secret:smtp-password"
        }
      ],
      "mountPoints": [
        {
          "sourceVolume": "efs-storage",
          "containerPath": "/efs"
        }
      ]
    }
  ],
  "volumes": [
    {
      "name": "efs-storage",
      "efsVolumeConfiguration": {
        "fileSystemId": "fs-1234567",
        "transitEncryption": "ENABLED"
      }
    }
  ]
}
```

**Usar AWS Secrets Manager:**
```python
import boto3
import json
import os

# Cliente de Secrets Manager
client = boto3.client('secretsmanager', region_name='us-east-1')

# Obtener secreto
response = client.get_secret_value(SecretId='hashados/smtp')
secrets = json.loads(response['SecretString'])

# Configurar env vars
os.environ['HASH_SMTP_USER'] = secrets['user']
os.environ['HASH_SMTP_PASSWORD'] = secrets['password']

# Inicializar
from hashados.hash_control import HashControlador
controlador = HashControlador()
```

---

## 🌐 Configuración GCP

### **Google Cloud Run**

**deploy.yaml:**
```yaml
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: hashing-service
spec:
  template:
    spec:
      containers:
      - image: gcr.io/my-project/hashing:latest
        env:
        - name: HASH_BASE_DIR
          value: /mnt/gcs/hashados
        - name: HASH_BACKUP_DIR
          value: /mnt/gcs/backups
        - name: HASH_BACKUP_AUTO
          value: "true"
        - name: HASH_SMTP_PASSWORD
          valueFrom:
            secretKeyRef:
              name: smtp-credentials
              key: password
        volumeMounts:
        - name: gcs
          mountPath: /mnt/gcs
      
      volumes:
      - name: gcs
        csi:
          driver: gcsfuse.csi.storage.gke.io
          volumeAttributes:
            bucketName: my-hashados-bucket
```

**Usar Secret Manager:**
```python
from google.cloud import secretmanager
import os

# Cliente de Secret Manager
client = secretmanager.SecretManagerServiceClient()

# Obtener secreto
name = "projects/my-project/secrets/smtp-password/versions/latest"
response = client.access_secret_version(request={"name": name})
password = response.payload.data.decode('UTF-8')

# Configurar
os.environ['HASH_SMTP_PASSWORD'] = password

# Inicializar
from hashados.hash_control import HashControlador
controlador = HashControlador()
```

---

## 📝 Variables de Entorno

### **Todas las Variables Soportadas**

| Variable | Descripción | Ejemplo | Default |
|----------|-------------|---------|---------|
| `HASH_BASE_DIR` | Directorio base | `/app/hashados` | `C:/Ciencia de Datos/hashados` |
| `HASH_CONTROL_DIR` | Dir de control.jsonl | `/mnt/control` | `{BASE_DIR}/control` |
| `HASH_BACKUP_DIR` | Dir de backups | `/mnt/backups` | `{CONTROL_DIR}/backups` |
| `HASH_DIFERENCIAS_DIR` | Dir de diferencias | `/mnt/diffs` | `{CONTROL_DIR}/diferencias` |
| `HASH_LOGS_DIR` | Dir de logs | `/var/log/hash` | `{CONTROL_DIR}` |
| `HASH_CONFIG_FILE` | config_tablas.json | `/app/config.json` | `{BASE_DIR}/config_tablas.json` |
| `HASH_BACKUP_AUTO` | Backup automático | `true` / `false` | `false` |
| `HASH_EMAIL_ENABLED` | Notificaciones email | `true` / `false` | `false` |
| `HASH_SMTP_SERVER` | Servidor SMTP | `smtp.gmail.com` | - |
| `HASH_SMTP_PORT` | Puerto SMTP | `587` | `587` |
| `HASH_SMTP_USER` | Usuario SMTP | `user@gmail.com` | - |
| `HASH_SMTP_PASSWORD` | Password SMTP | `app_password` | - |
| `HASH_EMAIL_DESTINATARIOS` | Emails (separados por coma) | `a@x.com,b@x.com` | - |

### **Formato de Valores Booleanos**

Valores aceptados para `true`:
- `true`, `True`, `TRUE`
- `1`
- `yes`, `Yes`, `YES`

Valores aceptados para `false`:
- `false`, `False`, `FALSE`
- `0`
- `no`, `No`, `NO`

---

## 🔧 Troubleshooting

### **Error: No encuentra directorios**
```python
# Verificar configuración cargada
from hashados.config import obtener_configuracion

config = obtener_configuracion()
print(config.to_dict())
```

### **Error: Variables de entorno no se aplican**
```python
import os

# Verificar que las variables estén cargadas
print("HASH_BASE_DIR:", os.getenv('HASH_BASE_DIR'))
print("HASH_BACKUP_AUTO:", os.getenv('HASH_BACKUP_AUTO'))

# Forzar recarga de configuración
from hashados.config import obtener_configuracion, limpiar_configuracion

limpiar_configuracion()
config = obtener_configuracion(forzar_recarga=True)
```

### **Error: .env no se carga**
```powershell
# Instalar python-dotenv
pip install python-dotenv

# Verificar que .env existe en el directorio correcto
ls .env

# Cargar manualmente
python -c "from dotenv import load_dotenv; load_dotenv(); import os; print(os.getenv('HASH_BASE_DIR'))"
```

### **Error: Permisos en Docker/Cloud**
```dockerfile
# En Dockerfile, dar permisos correctos
RUN chmod -R 755 /app/hashados
RUN chown -R appuser:appuser /app/hashados
USER appuser
```

### **Test de Configuración**
```python
from hashados.hash_control import HashControlador

# Inicializar
controlador = HashControlador()

# Verificar configuración cargada
print("Base dir:", controlador.base_dir)
print("Control dir:", controlador.control_dir)
print("Backup dir:", controlador.backup_dir)
print("Backup auto:", controlador.backup_automatico)
print("Email enabled:", controlador.notificaciones_email)

# Verificar acceso a directorios
print("Control dir exists:", controlador.control_dir.exists())
print("Can write:", os.access(controlador.control_dir, os.W_OK))
```

---

## 📚 Recursos Adicionales

- **Configuración centralizada:** [config.py](config.py)
- **Ejemplo de .env:** [.env.example](.env.example)
- **Documentación v2.1:** [README_V2.1.md](README_V2.1.md)
- **Ejemplos de uso:** [ejemplo_v2.1.py](ejemplo_v2.1.py)

---

**🌍 Sistema de Hashing v2.1.0 - Multi-Entorno Ready**
