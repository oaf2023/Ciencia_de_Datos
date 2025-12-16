# Prueba: Hash con nombre de archivo incluido

**Fecha:** 16/12/2025

## Archivos probados
- C:/Ciencia de Datos/Facturacion_por_paises/Base Sellin Fcst Chile.csv
- C:/Ciencia de Datos/otros_datos/CHILE/📈_Reporte_Único_de_Ventas_Sellin_20251210_161619.csv

## Configuración utilizada
- `incluir_nombre_en_hash: true` en ambos archivos

## Objetivo
Verificar que el hash cambia si el nombre/ruta del archivo cambia, aunque el contenido sea igual.

## Resultados
(Se completará tras la ejecución del script de prueba)

## Ejecución: 2025-12-16T14:25:15.211971
- Base_Sellin_Fcst_Chile (C:/Ciencia de Datos/Facturacion_por_paises/Base Sellin Fcst Chile.csv)
    - ERROR: 'Fecha'
- Reporte_Unico_Ventas_Sellin_20251210 (C:/Ciencia de Datos/otros_datos/CHILE/📈_Reporte_Único_de_Ventas_Sellin_20251210_161619.csv)
    - ERROR: 'Fecha'

## Ejecución: 2025-12-16T14:36:41.382749
- Base_Sellin_Fcst_Chile (C:/Ciencia de Datos/Facturacion_por_paises/Base Sellin Fcst Chile.csv)
    - Hash: `95926a8caaa0fd99d80034e9fd0405ff66d0310cc36d0e0cc01b7ff026bf6efa`
    - Filas: 13923
- Reporte_Unico_Ventas_Sellin_20251210 (C:/Ciencia de Datos/otros_datos/CHILE/📈_Reporte_Único_de_Ventas_Sellin_20251210_161619.csv)
    - Hash: `4074e451e4f1345d8fccb5ce6dcb2360bed4affa67e08d5bcccfcc7ccca96c39`
    - Filas: 77772
