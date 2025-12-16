# 📚 ÍNDICE DE DOCUMENTACIÓN
## Gobierno de Datos, Seguridad y Optimización

**Fecha de creación:** 12 de diciembre de 2025  
**Versión:** 1.0  
**Autor:** Sistema de Gobierno de Datos - Ciencia de Datos

---

## 🎯 PROPÓSITO

Este conjunto de documentos describe la implementación completa de:
- **Gobierno de Datos** - Trazabilidad, metadata, lineage
- **Seguridad** - Gestión centralizada de credenciales
- **Optimización** - Estándares de performance SQL/Python
- **Observabilidad** - Logging centralizado y monitoreo

---

## 📖 ESTRUCTURA DE DOCUMENTACIÓN

### **Documentos Principales**

1. **[01_INDICE.md](01_INDICE.md)** ← *Estás aquí*
   - Índice general de toda la documentación

2. **[02_SECRET_MANAGER.md](02_SECRET_MANAGER.md)**
   - Gestión centralizada de credenciales
   - Uso de .env (dev) y Azure Key Vault (prod)
   - Ejemplos de uso con Snowflake y SQL Server

3. **[03_METADATA_TRACKER.md](03_METADATA_TRACKER.md)**
   - Sistema de tracking de ejecuciones ETL
   - Tablas de metadata en Snowflake
   - Registro de calidad de datos y lineage

4. **[04_LOGGING_CENTRALIZADO.md](04_LOGGING_CENTRALIZADO.md)**
   - Logger centralizado con múltiples handlers
   - Configuración para consola, archivos y Azure
   - Formateo JSON estructurado

5. **[05_ESTANDAR_AGENTS.md](05_ESTANDAR_AGENTS.md)**
   - Estándar de optimización SQL/Python
   - Uso de fetchmany(), SET NOCOUNT ON, etc.
   - Scripts donde aplicar el estándar

6. **[06_GUIA_IMPLEMENTACION.md](06_GUIA_IMPLEMENTACION.md)**
   - Guía paso a paso de implementación
   - Fase 1: Secret Manager + Metadata
   - Fase 2: Logging + Estándar AGENTS
   - Fase 3: CI/CD

7. **[07_EJEMPLOS_USO.md](07_EJEMPLOS_USO.md)**
   - Ejemplos prácticos completos
   - Scripts de ejemplo
   - Casos de uso reales

---

## 🚀 GUÍA RÁPIDA DE USO

### **Para empezar:**
1. Lee [06_GUIA_IMPLEMENTACION.md](06_GUIA_IMPLEMENTACION.md) - Implementación completa
2. Revisa [07_EJEMPLOS_USO.md](07_EJEMPLOS_USO.md) - Ver ejemplos prácticos

### **Por componente:**
- **Credenciales:** [02_SECRET_MANAGER.md](02_SECRET_MANAGER.md)
- **Tracking ETL:** [03_METADATA_TRACKER.md](03_METADATA_TRACKER.md)
- **Logs:** [04_LOGGING_CENTRALIZADO.md](04_LOGGING_CENTRALIZADO.md)
- **Optimización:** [05_ESTANDAR_AGENTS.md](05_ESTANDAR_AGENTS.md)

---

## 📊 ESTADO DE IMPLEMENTACIÓN

| Componente | Estado | Fase | Costo |
|------------|--------|------|-------|
| Secret Manager | ✅ Implementado | Fase 1 | $0 |
| Metadata Tracker | ✅ Implementado | Fase 1 | $0 |
| Tablas Metadata Snowflake | ✅ Creadas | Fase 1 | $0 |
| Logging Centralizado | ✅ Implementado | Fase 2 | $0 |
| Estándar AGENTS.MD | ✅ Implementado | Fase 2 | $0 |
| CI/CD Pipeline | ⏳ Pendiente | Fase 3 | $0 |

---

## 🗂️ ARCHIVOS CLAVE DEL PROYECTO

### **Utilities (utils/)**
```
utils/
├── __init__.py
├── secret_manager.py          - Gestión de credenciales
├── metadata_tracker.py        - Tracking de ejecuciones
└── centralized_logger.py      - Logging centralizado
```

### **Scripts SQL (pasajesnowflake/)**
```
pasajesnowflake/
├── create_metadata_tables.sql - Tablas de governance
└── paso.py                    - Pipeline principal
```

### **Scripts Actualizados**
- `Procedimientos/consulta_snowflake.py` - Usa Secret Manager
- `otros_datos/app_reportes_sql.py` - Usa Logging + Estándar
- `Procedimientos/rpt_ventas_unico_query.py` - Usa Estándar AGENTS

---

## 🎓 CONCEPTOS CLAVE

### **Gobierno de Datos**
- **Metadata:** Información sobre las ejecuciones (quién, cuándo, qué)
- **Lineage:** Trazabilidad de datos desde origen a destino
- **Data Quality:** Validaciones automáticas de calidad

### **Seguridad**
- **Secret Store:** Almacenamiento centralizado de credenciales
- **Least Privilege:** Permisos mínimos necesarios
- **Encriptación:** Datos cifrados en tránsito y reposo

### **Optimización**
- **fetchmany():** Reduce memoria 70-80% vs fetchall()
- **SET NOCOUNT ON:** Reduce tráfico de red SQL Server
- **READ UNCOMMITTED:** Evita locks en queries de reporte

---

## 📞 SOPORTE Y PREGUNTAS

### **Problemas comunes:**
1. **Error de importación utils.secret_manager:**
   - Verificar que carpeta `utils/` existe
   - Verificar que `__init__.py` está presente

2. **Conexión Snowflake falla:**
   - Revisar `.env` tiene todas las variables
   - Ejecutar test: `python -c "from utils.secret_manager import SecretManager; SecretManager().test_connection('snowflake', 'CHI')"`

3. **Tablas metadata no existen:**
   - Ejecutar `pasajesnowflake/create_metadata_tables.sql` en Snowflake

### **Testing:**
```powershell
# Test Secret Manager
python -c "from utils.secret_manager import SecretManager; print(SecretManager().env)"

# Test Logging
python -c "from utils.centralized_logger import CentralizedLogger; l = CentralizedLogger('test'); l.info('Test OK')"

# Test Metadata Tracker (requiere conexión Snowflake)
python -c "from utils.secret_manager import get_snowflake_connection; from utils.metadata_tracker import MetadataTracker; conn = get_snowflake_connection('CHI'); t = MetadataTracker(conn, 'CHI'); print('OK')"
```

---

## 📅 HISTORIAL DE VERSIONES

| Versión | Fecha | Cambios |
|---------|-------|---------|
| 1.0 | 2025-12-12 | Versión inicial - Fase 1 y 2 implementadas |

---

## 🔗 REFERENCIAS

- **AGENTS.MD** - Documento maestro de gobierno y seguridad
- **INDICE_DOCUMENTACION.MD** - Índice de documentación Markov
- **Revision_001.docx** - Análisis completo del workspace

---

**Próximo documento:** [02_SECRET_MANAGER.md](02_SECRET_MANAGER.md) →
