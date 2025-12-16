import pandas as pd
from hash_control import HashControlador
from datetime import datetime


archivos = [
    {
        "nombre": "Base_Sellin_Fcst_Chile",
        "ruta": r"C:/Ciencia de Datos/Facturacion_por_paises/Base Sellin Fcst Chile.csv",
        "columnas_clave": ["DESTINO", "REGION", "PAIS", "BU", "MARCA", "AGRUPACION_PAUTA", "EAN", "MES", "ANIO"],
        "columnas_float": ["CANTIDAD"]
    },
    {
        "nombre": "Reporte_Unico_Ventas_Sellin_20251210",
        "ruta": r"C:/Ciencia de Datos/otros_datos/CHILE/📈_Reporte_Único_de_Ventas_Sellin_20251210_161619.csv",
        "columnas_clave": ["Rebate", "Estado del documento", "Tipo", "Concepto", "Codigo", "Marca", "EAN", "Código de producto", "Nombre de producto", "Fecha del documento", "Número de cliente"],
        "columnas_float": ["Cantidad", "Precio Total Orig", "Precio Total Func", "Costo Total"]
    }
]

resultados = []
controlador = HashControlador()


for archivo in archivos:
    try:
        df = pd.read_csv(archivo["ruta"])
        resultado = controlador.procesar_tabla(
            df=df,
            pais="Chile",
            tabla=archivo["nombre"],
            columnas_clave=archivo["columnas_clave"],
            columnas_float=archivo["columnas_float"],
            archivo_csv=archivo["ruta"],
            incluir_nombre_en_hash=True
        )
        hash_val = resultado.get("hash_nuevo")
        resultados.append({
            "nombre": archivo["nombre"],
            "ruta": archivo["ruta"],
            "hash": hash_val,
            "filas": len(df)
        })
        print(f"{archivo['nombre']} | Hash: {hash_val} | Filas: {len(df)}")
    except Exception as e:
        resultados.append({
            "nombre": archivo["nombre"],
            "ruta": archivo["ruta"],
            "hash": None,
            "error": str(e)
        })
        print(f"Error con {archivo['nombre']}: {e}")

# Guardar resultados en markdown
with open("c:/Ciencia de Datos/hashados/prueba_hash_nombre_archivo.md", "a", encoding="utf-8") as f:
    f.write(f"\n## Ejecución: {datetime.now().isoformat()}\n")
    for r in resultados:
        if r.get("hash"):
            f.write(f"- {r['nombre']} ({r['ruta']})\n    - Hash: `{r['hash']}`\n    - Filas: {r['filas']}\n")
        else:
            f.write(f"- {r['nombre']} ({r['ruta']})\n    - ERROR: {r['error']}\n")
