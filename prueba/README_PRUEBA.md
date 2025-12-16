# Prueba Local de paso_por_normas.py

## Estructura creada

```
prueba/
├── .env.ejemplo              # Plantilla de configuración
├── facGC_VtClienteProducto.csv   # Datos de ejemplo 1
├── movGC_vtDocumentoVtaCab.csv   # Datos de ejemplo 2
└── README_PRUEBA.md          # Este archivo
```

## Pasos para ejecutar prueba

### 1. Preparar entorno

```powershell
# Copiar plantilla .env
Copy-Item .\prueba\.env.ejemplo .\prueba\.env

# Editar .env si quieres conectar a Snowflake real
# Para prueba local, dejar DRY_RUN=true
```

### 2. Ejecutar en modo DRY-RUN (sin Snowflake)

```powershell
# Activar entorno virtual
.\.venv\Scripts\Activate.ps1

# Configurar variables de entorno desde prueba/.env
$env:CSV_SOURCE_DIR = "C:\Ciencia de Datos\prueba"
$env:DRY_RUN = "true"
$env:TABLA_PREFIJO = "STG"
$env:APPLY_UPPERCASE = "true"

# Ejecutar script
python .\pasajesnowflake\paso_por_normas.py
```

### 3. Verificar salida esperada

El script debe mostrar:

```
=== INICIO REPLICACIÓN CSV → SNOWFLAKE CON NOMENCLATURA ===
Modo: DRY-RUN
Nomenclatura: Prefijo=STG Sufijo= Mayúsculas=True

Descubiertos 2 archivos CSV en C:\Ciencia de Datos\prueba
  facGC_VtClienteProducto → STG_FACGC_VTCLIENTEPRODUCTO
  movGC_vtDocumentoVtaCab → STG_MOVGC_VTDOCUMENTOVENTACAB

=== MAPEO DE NOMENCLATURA ===
  facGC_VtClienteProducto → STG_FACGC_VTCLIENTEPRODUCTO
  movGC_vtDocumentoVtaCab → STG_MOVGC_VTDOCUMENTOVENTACAB

[DRY-RUN] Se crearía tabla RAW_VENTAS.STG_FACGC_VTCLIENTEPRODUCTO con 6 columnas
[DRY-RUN] Se copiarían 1 archivos Parquet a RAW_VENTAS.STG_FACGC_VTCLIENTEPRODUCTO

=== REPLICACIÓN FINALIZADA ===
```

### 4. Validaciones esperadas

**Nomenclatura de tablas:**
- `facGC_VtClienteProducto` → `STG_FACGC_VTCLIENTEPRODUCTO`
- `movGC_vtDocumentoVtaCab` → `STG_MOVGC_VTDOCUMENTOVENTACAB`

**Nomenclatura de columnas (ejemplos):**
- `codigo` → `ID_CODIGO`
- `nombre` → `DESC_NOMBRE`
- `fecha` → `FEC_FECHA`
- `precio` → `MONTO_PRECIO`
- `cantidad` → `NUM_CANTIDAD`
- `activo` → `IND_ACTIVO`
- `NumeroCliente` → `ID_NUMEROCLIENTE`
- `RazonSocial` → `DESC_RAZONSOCIAL`

**Columnas de metadata añadidas:**
- `ID_LOAD_EXECUTION`
- `FEC_LOAD_TIMESTAMP`
- `DESC_SOURCE_FILE`

### 5. Ejecutar con Snowflake real (opcional)

```powershell
# Editar prueba/.env y configurar credenciales Snowflake
# Cambiar DRY_RUN=false

# Ejecutar
python .\pasajesnowflake\paso_por_normas.py
```

## Diferencias clave vs paso.py original

| Aspecto | paso.py | paso_por_normas.py |
|---------|---------|-------------------|
| Nomenclatura tablas | Nombres originales del CSV | Prefijo STG_ + normalizado |
| Nomenclatura columnas | Nombres originales | Prefijos según tipo (ID_, FEC_, MONTO_) |
| Metadata tracking | No | Sí (execution_id, timestamp, source) |
| Tabla de auditoría | No | TBL_INGESTION_LOG |
| Validación nomenclatura | No | Sí (caracteres, longitud, reservadas) |
| Dry-run mode | No | Sí (DRY_RUN=true) |

## Próximos pasos

1. Validar salida en modo DRY-RUN
2. Ajustar reglas de nomenclatura si es necesario
3. Crear CSVs de reglas específicas para prueba
4. Ejecutar contra Snowflake de desarrollo
5. Comparar performance vs paso.py original

## Configuración avanzada

### Prefijos de tabla disponibles
- `STG` - Staging (por defecto)
- `TBL` - Tabla general
- `DIM` - Dimensión
- `FACT` - Tabla de hechos
- `TMP` - Temporal

### Sufijos de tabla disponibles
- `_HIST` - Histórico
- `_DLY` - Diario
- `_MNTH` - Mensual
- `_YR` - Anual

### Prefijos de columna automáticos
- `ID_` - Identificadores, códigos, claves
- `FEC_` - Fechas y timestamps
- `IND_` - Indicadores booleanos
- `NUM_` - Números, cantidades
- `MONTO_` - Importes monetarios
- `DESC_` - Descripciones, textos

## Troubleshooting

**Error: "Directorio de CSV no encontrado"**
- Verificar ruta en `CSV_SOURCE_DIR`
- Asegurarse que existen archivos .csv en la carpeta

**Error: "Nomenclatura inválida"**
- Revisar logs para ver qué nombre causó el error
- Ajustar función `aplicar_nomenclatura_tabla` si es necesario

**Columnas no mapeadas correctamente**
- Verificar función `aplicar_nomenclatura_columna`
- Agregar palabras clave adicionales para detección de tipo
