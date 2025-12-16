# Análisis de Clientes SIN Ciudad NI Estado (Colombia)

Fecha de análisis: 2025-11-28T17:14:22.980974
Fuente: `catalogo_clientes_colombia_enriquecido_20251128T023127Z.csv` + `facturacion_colombia.csv`

---
## 1. ¿Alguna vez compraron?
- Total clientes sin ciudad/estado: **19**
- Compraron al menos una vez: **2** (10.53%)
- Nunca compraron: **17** (89.47%)

## 2. ¿Cuántas veces compraron?
- Total transacciones (positivas) de estos 2 clientes: **1,984**
- Distribución:
  - Cliente `1144032160`: 1,280 transacciones
  - Cliente `4192501`: 704 transacciones

## 3. ¿Compraron y devolvieron?
- Clientes con devoluciones: **0**
- Total devuelto: **$0.00**
- No existen montos negativos ni documentos que generen reversos asociados a estos 2 clientes.

## 4. ¿Cuándo fue la última vez que compraron?
- Ambos clientes activos sólo poseen actividad en **2024**.
- Año de primera compra: 2024 (ambos)
- Último año de compra: 2024 (ambos)
- No hay continuidad a otros años.

---
## Impacto Financiero
- Total facturado (positivos): **$74,706,880.00**
- Total devuelto (negativos): **$0.00**
- Neto: **$74,706,880.00**

---
## Top 2 Clientes (ordenados por monto comprado)
| # | Cliente | Nombre (Recortado) | Transacciones | Total Comprado | Devoluciones | Años Activos | Primera Compra | Última Compra |
|---|---------|--------------------|---------------|----------------|--------------|--------------|----------------|---------------|
| 1 | 1144032160 | QUIROGA CRISTY ANGELICA | 1280 | $58,262,464.00 | 0 | 1 | 2024 | 2024 |
| 2 | 4192501 | ALEXANDER ZANGUÑA HURTADO | 704 | $16,444,416.00 | 0 | 1 | 2024 | 2024 |

---
## Conclusiones
1. La gran mayoría de clientes sin dirección completa nunca ha generado facturación (89.47%).
2. Sólo 2 clientes aportan el 100% del monto facturado en este segmento.
3. No existen devoluciones ni transacciones negativas; el riesgo de reversos aquí es inexistente.
4. La actividad es totalmente concentrada en 2024; podría tratarse de altas recientes o carga puntual.
5. Estos registros, aunque incompletos en domicilio, representan un volumen económico relevante (≈75M). Conviene completar sus datos para mejorar geocodificación y segmentación.

---
## Recomendaciones
- Completar dirección de los 2 clientes activos (prioridad alta por monto). 
- Revisar por qué los otros 17 existen sin compras (depuración de catálogo / limpieza). 
- Agregar control preventivo: validar que nuevos clientes no entren sin ciudad/estado. 
- Si se expande el análisis a otros países, reutilizar este script y unificar reportes.

---
Generado automáticamente por `analizar_compras_sin_direccion.py`.
