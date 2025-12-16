# Prueba: Hash con nombre de archivo incluido

**Fecha:** 2025-12-16
**Responsable:** GitHub Copilot

## Objetivo
Verificar que el sistema de control de integridad calcula el hash incluyendo el nombre de archivo, usando la configuración por tabla y las columnas clave correctas.

## Archivos probados
- Base Sellin Fcst Chile.csv
- 📈_Reporte_Único_de_Ventas_Sellin_20251210_161619.csv

## Configuración utilizada
- `incluir_nombre_en_hash: true` para ambos archivos
- Columnas clave y float según encabezado de cada archivo

## Resultados

| Archivo | Hash calculado | Filas |
|---------|----------------|-------|
| Base Sellin Fcst Chile.csv | 95926a8caaa0fd99d80034e9fd0405ff66d0310cc36d0e0cc01b7ff026bf6efa | 13923 |
| 📈_Reporte_Único_de_Ventas_Sellin_20251210_161619.csv | 4074e451e4f1345d8fccb5ce6dcb2360bed4affa67e08d5bcccfcc7ccca96c39 | 77772 |

## Log relevante
- Ambos archivos procesados correctamente.
- Se generó backup automático y control inicial para cada archivo.
- No se detectaron errores críticos (solo advertencia de tipos mixtos en columnas, sin impacto en el hash).

## Conclusión
El sistema calcula correctamente el hash incluyendo el nombre de archivo, usando la configuración específica de columnas clave y float para cada archivo. El proceso es auditable y los resultados quedan documentados para futuras comparaciones.
