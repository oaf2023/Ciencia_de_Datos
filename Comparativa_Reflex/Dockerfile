# Dockerfile para deployment de Comparativa Reflex

FROM python:3.11-slim

# Metadata
LABEL maintainer="Equipo de Datos"
LABEL version="4.0.0-reflex"
LABEL description="Sistema de Comparación de Facturación - Reflex"

# Variables de entorno
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    DEBIAN_FRONTEND=noninteractive

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    nodejs \
    npm \
    curl \
    unixodbc \
    unixodbc-dev \
    freetds-dev \
    freetds-bin \
    tdsodbc \
    && rm -rf /var/lib/apt/lists/*

# Instalar ODBC Driver 17 para SQL Server
RUN curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add - \
    && curl https://packages.microsoft.com/config/debian/11/prod.list > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql17 \
    && rm -rf /var/lib/apt/lists/*

# Crear directorio de trabajo
WORKDIR /app

# Copiar requirements primero (cache layer)
COPY requirements.txt .

# Instalar dependencias Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar archivos de la aplicación
COPY reflex_app.py .
COPY rxconfig.py .
COPY data_extractor.py .
COPY config.py .
COPY verificar_erp_snowflake.py .

# Crear carpeta de logs
RUN mkdir -p logs

# Inicializar Reflex (descarga deps Node.js y genera build)
RUN reflex init

# Exportar build optimizado para producción
RUN reflex export

# Exponer puertos
EXPOSE 3000 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:3000 || exit 1

# Comando por defecto
CMD ["reflex", "run", "--env", "prod", "--backend-only"]

# Notas de uso:
# 1. Build: docker build -t comparativa-reflex .
# 2. Run:   docker run -p 3000:3000 -p 8000:8000 --env-file .env comparativa-reflex
# 3. Con volumen de logs: docker run -v $(pwd)/logs:/app/logs -p 3000:3000 --env-file .env comparativa-reflex
