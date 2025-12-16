# Comparador de Esquemas SQL Server

Herramienta para comparar estructuras de tablas (esquemas) entre múltiples servidores SQL Server contra una referencia baseline.

## Propósito

- **Baseline**: lee el esquema desde un servidor de referencia (`REFERENCIA`) y lo exporta a `estructura_referencia.csv`.
- **Comparación**: valida que los servidores destino (`Colombia`, `Ecuador`, `Perú`, etc.) tengan los mismos esquemas.
- **Reporte**: genera `no_coincide.csv` con todas las diferencias detectadas (columnas faltantes, tipos incompatibles, longitudes/precisión/escala distintas, nullable).

## Requisitos

- Python 3.7+
- SQL Server ODBC Driver 17 (o 18 en sistemas modernos)
- Acceso de lectura a las tablas en `INFORMATION_SCHEMA.COLUMNS` en todos los servidores

## Instalación

1. **Crear entorno virtual** (recomendado):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. **Instalar dependencias**:
```powershell
pip install -r requirements.txt
```

## Configuración

Las credenciales de los servidores se cargan **únicamente desde variables de entorno**. No incluyas credenciales en el código.

### Paso 1: Crear archivo `.env` (desarrollo local)

Copia ``.env.example`` a ``.env`` y completa con tus valores:

```powershell
Copy-Item .env.example .env
# Edita .env con tus credenciales
```

Contenido esperado en `.env`:
```
REF_SERVER=IBMSQLN1\DynamicsChile
REF_DATABASE=GPCPR
REF_USER=tu_usuario
REF_PASSWORD=tu_password

TARGET_COLOMBIA_SERVER=IBMSQLN1\DynamicsColombia
TARGET_COLOMBIA_DATABASE=GPCOP
TARGET_COLOMBIA_USER=tu_usuario
TARGET_COLOMBIA_PASSWORD=tu_password

TARGET_ECUADOR_SERVER=IBMSQLN1\DynamicsEcuador
TARGET_ECUADOR_DATABASE=GPECP
TARGET_ECUADOR_USER=tu_usuario
TARGET_ECUADOR_PASSWORD=tu_password

TARGET_PERU_SERVER=IBMSQLN1\DynamicsPeru
TARGET_PERU_DATABASE=GPPER
TARGET_PERU_USER=tu_usuario
TARGET_PERU_PASSWORD=tu_password
```

**Nota**: `.env` está excluido de git (`.gitignore`); no se subirá al repositorio.

### Paso 2: Cargar variables de entorno (con `python-dotenv`)

```powershell
# (Automático si tienes python-dotenv instalado y el script lo carga)
# Si no, puedes cargar manualmente:
$env_file = ".env"
if (Test-Path $env_file) {
    Get-Content $env_file | ForEach-Object {
        if ($_ -match "^\s*([^=]+)=(.*)$") {
            $key = $matches[1].Trim()
            $value = $matches[2].Trim()
            [Environment]::SetEnvironmentVariable($key, $value)
        }
    }
}
```

O en **Linux/Mac**:
```bash
export $(cat .env | xargs)
```

### Paso 3: Crear archivo `tablas_a_comparar.csv`

El script lee tablas desde `comparacion/tablas_a_comparar.csv`. Formato esperado:

```csv
nombre_tabla
tabla1
tabla2
tabla3
```

## Ejecución

### Modo normal (secuencial si Python < 3.7, concurrente si >= 3.7)

```powershell
python .\comparacion\comparar_esquema_sqlserver.py
```

### Modo sin concurrencia (fuerza secuencial)

Edita `comparar_esquema_sqlserver.py` y asigna `IS_CONCURRENT = False` al inicio, o futura versión con CLI.

## Salidas

Después de ejecutar, se generan dos archivos CSV en `c:\Ciencia de Datos\comparacion\`:

1. **`estructura_referencia.csv`**
   - Esquema completo del servidor de referencia.
   - Columnas: `server`, `table_schema`, `table_name`, `column_name`, `data_type`, `char_max_length`, `numeric_precision`, `numeric_scale`, `is_nullable`.

2. **`no_coincide.csv`**
   - Diferencias detectadas entre servidores.
   - Columnas: `server_target`, `table_schema`, `table_name`, `column_name`, `issue_type`, `baseline_value`, `target_value`.
   - Tipos de problemas: `COLUMN_MISSING`, `COLUMN_EXTRA`, `TYPE_MISMATCH`, `LENGTH_MISMATCH`, `PRECISION_MISMATCH`, `SCALE_MISMATCH`, `NULLABLE_MISMATCH`.

## Logging

El script usa `logging` con nivel `INFO` por defecto. Mensajes:
- `INFO`: operaciones normales (lectura, comparación).
- `WARNING`: diferencias detectadas.
- `ERROR`: fallos de conexión o credenciales.

Ejemplo de salida:
```
2025-11-27 14:23:45,123 INFO comparar_esquema_sqlserver: 🔍 Leyendo estructura desde servidor de referencia: REFERENCIA
2025-11-27 14:23:46,456 INFO comparar_esquema_sqlserver: Tablas a comparar (desde CSV): ['tabla1', 'tabla2']
2025-11-27 14:23:47,789 INFO comparar_esquema_sqlserver: ✅ Estructura de referencia exportada a: C:\Ciencia de Datos\comparacion\estructura_referencia.csv
2025-11-27 14:23:48,012 INFO comparar_esquema_sqlserver: 🧵 Modo concurrente activado. workers=3
2025-11-27 14:23:50,234 INFO comparar_esquema_sqlserver: 🔄 Comparando servidor: Colombia
...
```

## Seguridad

- **Credenciales**: NUNCA incluyas credenciales en el repo; úsalas desde env vars o `.env` (local).
- **.gitignore**: asegúrate de que `.env` y cualquier archivo con secretos esté excluido.
- **Roles de BD**: usa cuentas con permisos mínimos (solo SELECT en `INFORMATION_SCHEMA.COLUMNS`).

## Troubleshooting

### "❌ Credenciales de referencia no configuradas"
- Verifica que `.env` exista y esté cargado.
- Comprueba que `REF_SERVER`, `REF_DATABASE`, `REF_USER`, `REF_PASSWORD` no sean `<undefined>`.

### "Error creando engine para server REFERENCIA"
- Verifica conectividad a SQL Server desde tu máquina.
- Comprueba que ODBC Driver 17 esté instalado: `odbcconf.exe /l` (Windows).
- Valida que el usuario/contraseña sea correcto.

### "No se encontró el archivo de tablas a comparar"
- Crea `comparacion/tablas_a_comparar.csv` con la lista de tablas.

## Próximos pasos

- [ ] Agregar CLI con flags (`--no-concurrent`, `--output-dir`, `--dry-run`).
- [ ] Agregar tests unitarios (`pytest`) para `compare_server_schema`.
- [ ] Exportar resultados a JSON además de CSV.
- [ ] Integración con SIEM o alertas (email/Slack).

## Licencia

Interno. No distribuir fuera de la organización.

---

**Última actualización**: 27 de noviembre de 2025  
**Autor**: Equipo de Datos  
**Contacto**: [tus datos de contacto]
