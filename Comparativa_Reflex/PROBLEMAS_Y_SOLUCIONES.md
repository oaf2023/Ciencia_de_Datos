# PROBLEMAS ENCONTRADOS Y SOLUCIONES

## ❌ Problemas Durante Instalación

### 1. Error de Encoding en .gitignore
**Error:** `UnicodeDecodeError: 'charmap' codec can't decode byte 0x8d`

**Causa:** Archivo .gitignore con encoding incorrecto

**Solución:**
```powershell
# Recrear .gitignore simple en UTF-8
Remove-Item .gitignore -Force
# Crear nuevo archivo con contenido básico
```

### 2. Puerto 8000 Ocupado
**Error:** `Backend port: 8000 is already in use`

**Causa:** Servidor Apache (httpd) usando puerto 8000

**Solución:** Cambiar configuración en `rxconfig.py`:
```python
backend_port=8080  # En lugar de 8000
api_url="http://localhost:8080"
```

### 3. Estructura de Carpetas Incorrecta
**Error:** `ModuleNotFoundError: Module comparativa_reflex.comparativa_reflex not found`

**Causa:** Reflex requiere estructura `app_name/app_name.py`

**Solución:**
```powershell
# Crear carpeta comparativa_reflex/
# Mover reflex_app.py a comparativa_reflex/comparativa_reflex.py
# Copiar módulos de negocio dentro
# Crear __init__.py
```

### 4. Error en rx.radio_group
**Error:** `TypeError: The radio group component takes in a list, got <class 'str'> instead`

**Causa:** API de Reflex usa lista de valores, no componentes rx.radio()

**Solución:**
```python
# ANTES (incorrecto):
rx.radio_group(
    rx.hstack(
        rx.radio("📊 Comparación", value="comparacion"),
        ...
    )
)

# DESPUÉS (correcto):
rx.radio_group(
    ["comparacion", "verificacion"],
    value=AppState.modo,
    on_change=AppState.set_modo,
)
```

### 5. Iconos Inválidos
**Error:** `Invalid icon tag: alert-triangle`, `Invalid icon tag: check-circle`

**Causa:** Nombres de iconos de Lucide han cambiado

**Solución:**
```python
# Cambiar nombres:
icon="alert-triangle"  →  icon="triangle_alert"
icon="check-circle"    →  icon="circle_check"
```

### 6. Comparaciones Booleanas con Vars
**Error:** `Cannot convert Var to bool for use with if`

**Causa:** No se puede usar `if` Python directo con Reflex Vars

**Solución:**
```python
# ANTES (incorrecto):
delta_color="red" if (AppState.total_sql - AppState.total_erp) != 0 else "green"

# DESPUÉS (correcto):
delta_color="blue"  # Usar valor fijo o rx.cond()
```

### 7. Imports Relativos
**Error:** Módulos `data_extractor`, `config`, `verificar_erp_snowflake` no encontrados

**Causa:** Módulos estaban en carpeta padre

**Solución:**
```python
# ANTES:
import sys
sys.path.append('C:\\Ciencia de Datos\\Comparativa')
from data_extractor import ...

# DESPUÉS:
from .data_extractor import ...  # Import relativo
```

---

## ✅ Estado Actual

**Estructura de archivos:**
```
C:\Ciencia de Datos\Comparativa_Reflex\
├── comparativa_reflex/          # Carpeta módulo
│   ├── __init__.py
│   ├── comparativa_reflex.py    # App principal
│   ├── data_extractor.py
│   ├── config.py
│   └── verificar_erp_snowflake.py
├── logs/
├── .env
├── .env.example
├── .gitignore
├── rxconfig.py                  # Puerto 8080
├── requirements.txt
├── README.md
├── INSTALACION.md
├── DIFERENCIAS_REFLEX_VS_STREAMLIT.md
├── ENTREGA.md
└── run_reflex.ps1
```

**Configuración:**
- ✅ Puerto backend: 8080 (evita conflicto con Apache)
- ✅ Estructura carpetas: `comparativa_reflex/comparativa_reflex.py`
- ✅ Imports relativos funcionando
- ✅ .gitignore UTF-8

**Pendiente de resolver:**
- ⚠️ Prompt de ejecución PowerShell (requiere responder "E")
- ⚠️ Verificar que no haya más comparaciones booleanas con Vars
- ⚠️ Testing completo de la aplicación

---

## 🔧 Próximos Pasos

1. **Responder prompt de PowerShell:**
   ```
   [E] Ejecutar siempre
   ```

2. **Verificar compilación exitosa:**
   ```powershell
   reflex run
   # Esperar mensaje: "App running at http://localhost:3000"
   ```

3. **Probar en navegador:**
   - Abrir http://localhost:3000
   - Verificar que carga la interfaz
   - Probar selección de modo, fechas, países

4. **Testing funcional:**
   - Configurar .env con credenciales reales
   - Ejecutar comparación con 1 país y período corto
   - Verificar logs y resultados

---

## 📝 Notas Importantes

- **Reflex en Windows:** Se recomienda WSL para mejor performance
- **Cache de compilación:** A veces es necesario limpiar `.web/` y `reflex.db`
- **Hot reload:** Reflex recarga automáticamente al guardar cambios
- **Puerto 8080:** Si también está ocupado, cambiar en `rxconfig.py`

---

**Fecha:** 8 de diciembre de 2025  
**Estado:** Aplicación configurada, pendiente de ejecución exitosa
