# PROYECTO EJECUTIVO - Sistema de Control de Integridad con Hashing

**Fecha:** 10 de diciembre de 2025  
**Proyecto:** Sistema de Detección de Modificaciones Históricas en Datos de Facturación  
**Owner:** Ciencia de Datos  
**Estado:** Propuesta - Pendiente Implementación

---

## 1. RESUMEN EJECUTIVO

### 1.1 Problema Identificado

El sistema actual de descarga de datos de facturación multi-país presenta una vulnerabilidad crítica:

- **Contexto:** Se mantiene una ventana de 90 días de datos históricos de facturación
- **Problema:** El sistema fuente realiza modificaciones retroactivas en datos históricos sin notificación
- **Impacto:** Controles y reportes basados en datos históricos pierden integridad y confiabilidad
- **Riesgo:** Decisiones de negocio basadas en datos modificados silenciosamente

### 1.2 Solución Propuesta

Implementar un **Sistema de Control de Integridad basado en Hashing Criptográfico** que:

1. Calcule una "huella digital" única (hash SHA-256) de los datos descargados
2. Almacene el hash junto con metadatos de descarga (fechas, país, tabla, versión)
3. Verifique automáticamente si los datos históricos han sido modificados antes de cada actualización
4. Genere alertas cuando se detecten modificaciones no autorizadas
5. Proporcione trazabilidad completa del historial de cambios

### 1.3 Beneficios Esperados

| Beneficio | Descripción | Impacto |
|-----------|-------------|---------|
| **Detección Automática** | Identificación inmediata de modificaciones históricas | ALTO |
| **Bajo Costo Computacional** | Hash O(n) vs comparación completa O(n²) | MEDIO |
| **Trazabilidad Completa** | Historial append-only de todas las versiones | ALTO |
| **Alertas Tempranas** | Notificación antes de contaminar reportes | CRÍTICO |
| **No Invasivo** | No requiere cambios en sistema fuente | ALTO |
| **Escalable** | Funciona con millones de registros | MEDIO |

### 1.4 Inversión Estimada

- **Desarrollo:** 2-3 días (implementación Python + integración)
- **Testing:** 1 día (validación con datos reales)
- **Documentación:** 0.5 días
- **Storage adicional:** ~10 MB/año para archivo de control (negligible)
- **Costo computacional:** +5-10% tiempo de descarga (hash calculation)

**ROI:** Detección de una sola modificación no autorizada que afecte decisiones de negocio justifica la inversión completa.

---

## 2. ALCANCE DEL PROYECTO

### 2.1 Alcance Incluido (In Scope)

**Funcionalidades Core:**
- ✅ Cálculo de hash SHA-256 de archivos de datos descargados
- ✅ Almacenamiento de hashes en archivo de control estructurado (JSON Lines)
- ✅ Verificación automática de integridad antes de actualizaciones
- ✅ Sistema de alertas cuando se detecten modificaciones
- ✅ Comparación detallada para identificar QUÉ cambió
- ✅ Historial completo de versiones con trazabilidad

**Tablas Cubiertas:**
```
Facturación Multi-País:
- facGC_VtClienteProducto
- movGC_vtDocumentoVtaCab
- movGC_VtDocumentoVtaPrecioDet
- ... (todas las tablas de facturación configuradas)

Países:
- Chile
- Perú
- Uruguay
- Argentina
```

**Ventana de Datos:**
- 90 días de datos históricos (ventana deslizante)
- Actualización diaria con verificación de integridad

**Integración:**
- Sistema existente: `app_reportes_sql.py`
- Módulo nuevo: `hash_control.py`
- Sin cambios en sistema fuente (SQL Server)

### 2.2 Alcance Excluido (Out of Scope)

**No Incluido en Versión 1.0:**
- ❌ Corrección automática de modificaciones detectadas
- ❌ Integración con sistema fuente para prevenir modificaciones
- ❌ Dashboard visual de alertas (solo logs estructurados)
- ❌ Notificaciones por email/Slack (solo logs locales)
- ❌ Versionado de datos históricos (solo detección)
- ❌ Backup automático de versiones previas

**Posibles Mejoras Futuras (v2.0):**
- Dashboard Streamlit para visualizar alertas
- Integración con sistema de notificaciones
- Análisis de tendencias de modificaciones
- Sugerencias de corrección automática

### 2.3 Supuestos y Dependencias

**Supuestos:**
- Sistema fuente (SQL Server) mantiene acceso de lectura constante
- Descarga diaria de datos se mantiene como proceso estable
- Estructura de datos (columnas) no cambia drásticamente
- Encoding UTF-8 consistente en todas las descargas

**Dependencias:**
- Python 3.8+ con librerías: `pandas`, `hashlib`, `json`, `pathlib`
- Sistema de archivos con suficiente espacio (mínimo 100 MB adicional)
- Acceso de escritura a directorio de control (`hash_control/`)

### 2.4 Restricciones

**Técnicas:**
- Hash sensible al orden de filas → Solución: ordenar DataFrame antes de hashear
- Hash sensible a precisión de floats → Solución: redondear a 2 decimales
- Espacios en blanco pueden variar → Solución: strip valores

**Operacionales:**
- Proceso debe completarse dentro de ventana de tiempo de descarga diaria
- No puede interferir con procesos de reporting existentes
- Alertas deben ser revisadas manualmente (no hay acción automática)

---

## 3. OBJETIVOS Y MÉTRICAS

### 3.1 Objetivos SMART

| Objetivo | Métrica | Meta | Plazo |
|----------|---------|------|-------|
| **Detección de Modificaciones** | % de modificaciones detectadas | 100% | Inmediato |
| **Tiempo de Verificación** | Segundos adicionales por descarga | < 30 seg | v1.0 |
| **Falsos Positivos** | Alertas incorrectas por mes | < 1 | 3 meses |
| **Cobertura de Tablas** | Tablas con control de integridad | 100% facturación | v1.0 |
| **Trazabilidad** | Historial completo de versiones | 100% | Permanente |

### 3.2 KPIs de Operación

**Diarios:**
- Número de verificaciones ejecutadas
- Número de alertas generadas
- Tiempo promedio de verificación por tabla
- Tamaño de archivo de control

**Semanales:**
- Tendencia de modificaciones detectadas
- Tablas con mayor frecuencia de cambios
- Análisis de tipos de modificaciones (inserts, updates, deletes)

**Mensuales:**
- ROI del sistema (modificaciones críticas detectadas)
- Falsos positivos vs verdaderos positivos
- Evolución del tamaño de datos históricos

---

## 4. ARQUITECTURA DE SOLUCIÓN

### 4.1 Componentes del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│                  SISTEMA DE CONTROL DE INTEGRIDAD            │
└─────────────────────────────────────────────────────────────┘
                              │
           ┌──────────────────┼──────────────────┐
           │                  │                  │
      ┌────▼────┐      ┌──────▼──────┐    ┌─────▼─────┐
      │ MÓDULO  │      │   ARCHIVO   │    │  SISTEMA  │
      │ HASHING │      │  DE CONTROL │    │  ALERTAS  │
      └─────────┘      └─────────────┘    └───────────┘
           │                  │                  │
           │                  │                  │
      ┌────▼─────────────────▼──────────────────▼────┐
      │         app_reportes_sql.py (INTEGRACIÓN)     │
      └───────────────────────────────────────────────┘
                              │
                   ┌──────────┼──────────┐
                   │                     │
            ┌──────▼──────┐      ┌──────▼──────┐
            │  SQL SERVER │      │  CSV FILES  │
            │   (FUENTE)  │      │  (DESTINO)  │
            └─────────────┘      └─────────────┘
```

### 4.2 Flujo de Datos

**Descarga Inicial (Día 1):**
```
SQL Server → pandas DataFrame → CSV temporal → SHA-256 Hash
                                                      │
                                           ┌──────────▼──────────┐
                                           │  hash_control.jsonl │
                                           │  {pais, tabla,      │
                                           │   fecha_desde,      │
                                           │   fecha_hasta,      │
                                           │   hash, version}    │
                                           └─────────────────────┘
```

**Actualización Diaria (Día 2+):**
```
SQL Server → DataFrame (90 días) → Hash Nuevo
                                       │
                          ┌────────────▼────────────┐
                          │ Comparar con Hash Prev  │
                          └────────────┬────────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    │                                     │
              ✅ COINCIDE                           ❌ DIFERENTE
                    │                                     │
         ┌──────────▼──────────┐              ┌──────────▼──────────┐
         │ Actualizar           │              │ ALERTA              │
         │ Incremental          │              │ "Modificación       │
         │ (solo día nuevo)     │              │  detectada"         │
         └──────────────────────┘              └─────────────────────┘
                    │                                     │
         ┌──────────▼──────────┐              ┌──────────▼──────────┐
         │ Guardar hash nuevo  │              │ Comparar diferencias│
         │ version += 1        │              │ Mostrar cambios     │
         └─────────────────────┘              └─────────────────────┘
```

### 4.3 Estructura de Archivos

```
C:\Ciencia de Datos\
│
├── otros_datos/
│   ├── app_reportes_sql.py         (existente - SE MODIFICA)
│   ├── hash_control.py              (NUEVO - módulo core)
│   └── requirements.txt             (actualizar con hashlib)
│
├── hash_control/                    (NUEVO - directorio)
│   ├── control.jsonl                (archivo de control)
│   ├── alertas.log                  (log de alertas)
│   └── diferencias/                 (detalles de cambios)
│       ├── 20251210_Chile_facGC.csv
│       └── ...
│
└── docs/
    ├── HASH_PROYECTO_EJECUTIVO.md   (este documento)
    ├── HASH_PROCESO_TECNICO.md      (flujo técnico detallado)
    └── HASH_IMPLEMENTACION.md       (código y ejemplos)
```

---

## 5. CRONOGRAMA

### 5.1 Fases del Proyecto

**Fase 1: Desarrollo (2-3 días)**
- Día 1: Crear módulo `hash_control.py` con funciones core
- Día 2: Integrar en `app_reportes_sql.py`
- Día 3: Testing inicial con datos de prueba

**Fase 2: Testing (1 día)**
- Testing con datos reales de producción
- Validación de alertas con modificaciones simuladas
- Ajuste de thresholds y configuraciones

**Fase 3: Documentación (0.5 días)**
- Documentar API del módulo
- Crear runbook de operaciones
- Guía de interpretación de alertas

**Fase 4: Despliegue (0.5 días)**
- Activar en producción con modo monitoreo
- Validar primera semana de operación
- Ajustes finos según feedback

### 5.2 Hitos Clave

| Hito | Fecha | Entregable |
|------|-------|------------|
| Módulo hash_control.py completo | Día 3 | Código funcional |
| Integración en app_reportes | Día 4 | Sistema integrado |
| Testing completado | Día 5 | Reporte de tests |
| Documentación finalizada | Día 5.5 | Docs + runbook |
| Producción activa | Día 6 | Sistema operativo |

---

## 6. RIESGOS Y MITIGACIONES

### 6.1 Riesgos Técnicos

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| **Hash diferente por orden de filas** | ALTA | CRÍTICO | Ordenar DataFrame por columnas clave antes de hashear |
| **Falsos positivos por encoding** | MEDIA | ALTO | Forzar UTF-8 en todas las operaciones |
| **Performance degradada** | BAJA | MEDIO | Optimizar hash solo de columnas críticas |
| **Archivo de control corrupto** | BAJA | ALTO | Backup automático del control.jsonl |
| **Storage insuficiente** | BAJA | BAJO | Monitoring de espacio en disco |

### 6.2 Riesgos Operacionales

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| **Alertas ignoradas** | MEDIA | CRÍTICO | Dashboard visible + notificaciones |
| **Pérdida de historial** | BAJA | ALTO | Backup diario de hash_control/ |
| **Cambios en esquema de datos** | MEDIA | MEDIO | Validación de schema antes de hash |
| **Usuario rechaza alertas válidas** | MEDIA | ALTO | Documentar proceso de investigación |

---

## 7. STAKEHOLDERS

### 7.1 Roles y Responsabilidades

| Rol | Responsabilidad | Contacto |
|-----|-----------------|----------|
| **Owner del Proyecto** | Decisiones de alcance y priorización | Ciencia de Datos |
| **Desarrollador** | Implementación y testing | Equipo Dev |
| **Analista de Datos** | Validación de alertas | Equipo Análisis |
| **DBA** | Acceso a SQL Server | TI |
| **Usuario Final** | Interpretación de alertas | Finanzas |

### 7.2 Comunicación

**Frecuencia de Updates:**
- Diario: Estado de implementación (durante desarrollo)
- Semanal: Reporte de alertas (post-despliegue)
- Mensual: Análisis de tendencias y ROI

**Canales:**
- Logs estructurados en `hash_control/alertas.log`
- Reportes semanales por email (futuro)
- Dashboard Streamlit (v2.0)

---

## 8. CRITERIOS DE ÉXITO

### 8.1 Criterios de Aceptación

**Funcionales:**
- ✅ Sistema detecta 100% de modificaciones históricas simuladas
- ✅ Tiempo de verificación < 30 segundos por tabla
- ✅ Falsos positivos < 5% en primera semana
- ✅ Historial completo de versiones disponible

**No Funcionales:**
- ✅ Código documentado con docstrings
- ✅ Tests unitarios con cobertura > 80%
- ✅ Runbook de operaciones completo
- ✅ Zero downtime en despliegue

### 8.2 Indicadores de Éxito Post-Despliegue

**Mes 1:**
- Al menos 1 modificación histórica detectada y validada
- Zero incidentes por performance
- < 3 falsos positivos

**Trimestre 1:**
- ROI positivo (valor de modificaciones detectadas > costo desarrollo)
- Satisfacción de usuarios > 80%
- Cobertura 100% de tablas de facturación

---

## 9. PRÓXIMOS PASOS

### 9.1 Acciones Inmediatas

1. **Aprobar Proyecto Ejecutivo** - Validar alcance y objetivos
2. **Crear `hash_control.py`** - Implementar funciones core
3. **Integrar en `app_reportes_sql.py`** - Modificar flujo de descarga
4. **Testing Inicial** - Validar con datos de Chile

### 9.2 Decisiones Pendientes

- [ ] Definir umbral de sensibilidad para alertas (¿cuántos registros modificados disparan alerta?)
- [ ] Establecer proceso de escalamiento cuando se detecta modificación
- [ ] Confirmar responsable de revisar alertas diarias
- [ ] Decidir si archivar versiones previas de datos o solo hashes

---

**Documento preparado por:** GitHub Copilot (Claude Sonnet 4.5)  
**Fecha de creación:** 10 de diciembre de 2025  
**Versión:** 1.0 - Propuesta Inicial  
**Estado:** Pendiente Aprobación
