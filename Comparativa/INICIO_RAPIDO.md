# Guía Rápida de Inicio

## 1. Instalación

Abre PowerShell en `C:\Ciencia de Datos\Comparativa` y ejecuta:

```powershell
.\install.ps1
```

Esto instalará todas las dependencias necesarias.

## 2. Configuración

El archivo `.env` ya está configurado con las credenciales de Snowflake. 

Las credenciales de SQL Server están en `config.py` (no requieren modificación).

## 3. Ejecutar Aplicación

```powershell
.\run_app.ps1
```

O directamente:

```powershell
streamlit run app.py
```

## 4. Usar la Aplicación

1. La aplicación se abrirá en tu navegador (http://localhost:8501)
2. En el panel izquierdo:
   - Selecciona **Fecha Inicio** y **Fecha Fin**
   - Marca los **países** que deseas comparar
3. Haz clic en **🚀 Ejecutar Comparación**
4. Revisa los resultados en las pestañas por país
5. Descarga los reportes CSV usando el botón **⬇️ Descargar CSV**

## 5. Resultados

Todos los archivos se guardan automáticamente en:
```
C:\Ciencia de Datos\Comparativa\resultados\
```

Archivos generados:
- `comparacion_CHILE_[timestamp].csv`
- `comparacion_PERU_[timestamp].csv`
- `comparacion_COLOMBIA_[timestamp].csv`
- `comparacion_ECUADOR_[timestamp].csv`
- `resumen_consolidado_[timestamp].csv`

## 6. Interpretación de Resultados

### Métricas por País
- **Total SQL Server**: Cantidades en los servidores SQL (fuente origen)
- **Total Snowflake ERP**: Cantidades en tablas procesadas de Snowflake
- **Total Snowflake Sellin**: Cantidades reportadas por sucursales

### Columnas de Diferencia
- **Dif SQL-ERP**: Diferencia entre SQL y ERP Snowflake
  - Valor positivo: SQL tiene más que ERP
  - Valor negativo: ERP tiene más que SQL
- **Dif SQL-Sellin**: Diferencia entre SQL y Sellin
- **Dif ERP-Sellin**: Diferencia entre ERP y Sellin

### Filtros Disponibles
- **Buscar**: Filtra por EAN o Descripción del producto
- **Solo con diferencias**: Muestra solo productos donde hay discrepancias

## 7. Solución de Problemas

### Error de conexión a SQL Server
- Verifica que estés conectado a la red corporativa
- Confirma que el driver ODBC 18 está instalado

### Error de conexión a Snowflake
- Revisa las credenciales en el archivo `.env`
- Verifica que tienes permisos en las tablas

### Sin datos en el periodo
- Amplía el rango de fechas
- Verifica que existan registros para ese país/periodo

## 8. Estructura de Archivos

```
Comparativa/
├── app.py                    # Aplicación Streamlit
├── config.py                 # Configuración de conexiones
├── data_extractor.py         # Extracción de datos
├── requirements.txt          # Dependencias Python
├── .env                      # Credenciales Snowflake
├── install.ps1              # Script de instalación
├── run_app.ps1              # Script de ejecución
├── README.md                # Documentación completa
├── INICIO_RAPIDO.md         # Esta guía
└── resultados/              # Carpeta de salida
```

## 9. Notas Importantes

- Los datos de SQL Server se mapean a EAN usando `CATALOGO_PRODUCTO`
- Solo se comparan productos con EAN válido
- Los datos se agrupan por: EAN, MES, AÑO
- SQL Server filtra solo documentos tipo "FT" (Facturas)

## ¿Necesitas ayuda?

Consulta el archivo `README.md` para documentación completa.
