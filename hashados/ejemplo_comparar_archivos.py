
import sys
import json
from hash_control import HashControlador
import pandas as pd
from pathlib import Path

def cargar_config_tabla(nombre_logico, config_path=None):
    if config_path is None:
        config_path = Path(__file__).parent / "config_tablas.json"
    with open(config_path, encoding="utf-8") as f:
        config = json.load(f)
    for tabla in config["tablas"]:
        if tabla["nombre"] == nombre_logico:
            return tabla
    raise ValueError(f"No se encontró configuración para la tabla '{nombre_logico}' en {config_path}")

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Uso: python ejemplo_comparar_archivos.py <nombre_logico_tabla> <archivo1.csv> <archivo2.csv>")
        print("Ejemplo:")
        print("  python ejemplo_comparar_archivos.py Reporte_Unico_Ventas_Sellin_20251210 \"C:/Ciencia de Datos/otros_datos/CHILE/📊_Reporte_Único_de_Ventas_20251216_154419.csv\" \"C:/Ciencia de Datos/otros_datos/CHILE/📊_Reporte_Único_de_Ventas_20251210_155145.csv\"")
        sys.exit(1)

    nombre_logico = sys.argv[1]
    ruta_archivo_1 = sys.argv[2]
    ruta_archivo_2 = sys.argv[3]

    # Cargar configuración de la tabla
    tabla_cfg = cargar_config_tabla(nombre_logico)
    columnas_clave = tabla_cfg["columnas_clave"]
    columnas_float = tabla_cfg.get("columnas_float", [])
    pais = tabla_cfg["paises"][0] if "paises" in tabla_cfg and tabla_cfg["paises"] else "Chile"

    print(f"\nComparando archivos para la tabla lógica: {nombre_logico}")
    print(f"Columnas clave: {columnas_clave}")
    print(f"Columnas float: {columnas_float}\n")

    controlador = HashControlador()

    def obtener_hashes_y_df(ruta):
        df = pd.read_csv(ruta)
        # Hash sin nombre de archivo
        resultado_sin = controlador.procesar_tabla(
            df=df,
            pais=pais,
            tabla=nombre_logico,
            columnas_clave=columnas_clave,
            columnas_float=columnas_float,
            archivo_csv=ruta,
            incluir_nombre_en_hash=False
        )
        # Hash con nombre de archivo
        resultado_con = controlador.procesar_tabla(
            df=df,
            pais=pais,
            tabla=nombre_logico,
            columnas_clave=columnas_clave,
            columnas_float=columnas_float,
            archivo_csv=ruta,
            incluir_nombre_en_hash=True
        )
        return resultado_sin.get("hash_nuevo"), resultado_con.get("hash_nuevo"), df

    hash1_sin, hash1_con, df1 = obtener_hashes_y_df(ruta_archivo_1)
    hash2_sin, hash2_con, df2 = obtener_hashes_y_df(ruta_archivo_2)

    print(f"Hash archivo 1 (sin nombre): {hash1_sin}")
    print(f"Hash archivo 2 (sin nombre): {hash2_sin}")
    print(f"Hash archivo 1 (con nombre): {hash1_con}")
    print(f"Hash archivo 2 (con nombre): {hash2_con}")

    if hash1_sin == hash2_sin:
        print("✅ Los archivos son equivalentes (ignorando el nombre de archivo)")
    else:
        print("⚠️ Los archivos son diferentes (ignorando el nombre de archivo)")

    if hash1_con == hash2_con:
        print("✅ Los archivos son equivalentes (incluyendo el nombre de archivo)")
    else:
        print("⚠️ Los archivos son diferentes (incluyendo el nombre de archivo)")

    # Si los datos son iguales pero el nombre no, dejarlo claro
    if hash1_sin == hash2_sin and hash1_con != hash2_con:
        print("ℹ️ Los datos son iguales, pero el nombre de archivo es diferente.")

    # Si los datos son diferentes, mostrar diferencias
    if hash1_sin != hash2_sin:
        print("\nResumen de diferencias:")
        merge = df1.merge(df2, on=columnas_clave, how='outer', indicator=True, suffixes=('_1', '_2'))
        filas_solo_1 = merge[merge['_merge'] == 'left_only']
        filas_solo_2 = merge[merge['_merge'] == 'right_only']
        filas_comunes = merge[merge['_merge'] == 'both']
        print(f"- Filas solo en archivo 1: {len(filas_solo_1)}")
        print(f"- Filas solo en archivo 2: {len(filas_solo_2)}")
        modificadas = 0
        for col in columnas_float:
            col1 = f"{col}_1"
            col2 = f"{col}_2"
            if col1 in filas_comunes.columns and col2 in filas_comunes.columns:
                dif = filas_comunes[(filas_comunes[col1] != filas_comunes[col2]) & ~(filas_comunes[col1].isna() & filas_comunes[col2].isna())]
                modificadas += len(dif)
        print(f"- Filas con valores modificados: {modificadas}")
