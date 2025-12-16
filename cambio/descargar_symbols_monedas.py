# =============================================================================
# Nombre: descargar_symbols_monedas.py
# Fecha: 20/11/2025
# Utilidad:
#   Consultar el endpoint /symbols de la API de Tipos de Cambio (APILayer) y
#   generar un archivo CSV con todos los códigos de moneda disponibles y su
#   descripción.
#
# API / Función:
#   - Servicio: APILayer Exchange Rates Data
#   - Endpoint: GET https://api.apilayer.com/exchangerates_data/symbols
#   - Autenticación: header HTTP "apikey: TU_API_KEY"
#
# Descripción de uso:
#   1) Configurar la variable API_KEY con tu clave de APILayer.
#   2) Ejecutar:
#        python descargar_symbols_monedas.py
#   3) El script genera el archivo:
#        symbols_monedas.csv
#
# Ejemplo de salida (primeras filas del CSV):
#   codigo_moneda;descripcion_moneda
#   AED;United Arab Emirates Dirham
#   AFN;Afghan Afghani
#   ARS;Argentine Peso
#   ...
#
# Concurrencia:
#   - Se define una bandera USE_CONCURRENCY para futuras ampliaciones (Python > 3.13).
#   - En este script se realiza una única llamada al endpoint /symbols, por lo que
#     no es necesario usar multi-hilo, pero el código queda preparado.
# =============================================================================

from __future__ import annotations

import csv
import sys
from typing import Dict

import requests

# ======================= CONFIGURACIÓN GENERAL ===============================

# 👉 Reemplazar por tu API Key real de APILayer (exchangerates_data)
API_KEY: str = "DA8P9ClF5CdxKlJyOOF9ziFvJuKUbccq"  # *** CAMBIAR ***

BASE_URL: str = "https://api.apilayer.com/exchangerates_data"

# Bandera pensada para futuras versiones > 3.13 (no se usa activamente aquí)
USE_CONCURRENCY: bool = (sys.version_info.major == 3 and sys.version_info.minor > 13)

# Archivo de salida
CSV_SALIDA: str = "symbols_monedas.csv"


# ======================= FUNCIÓN PRINCIPAL DE NEGOCIO ========================

def obtener_symbols() -> Dict[str, str]:
    """
    Llama al endpoint /symbols y devuelve un diccionario:
        { "AED": "United Arab Emirates Dirham", ... }
    """
    if not API_KEY or API_KEY == "TU_API_KEY_AQUI":
        raise RuntimeError("API_KEY no configurada. Actualizá la variable API_KEY con tu clave de APILayer.")

    url = f"{BASE_URL}/symbols"
    headers = {
        "apikey": API_KEY,
    }

    resp = requests.get(url, headers=headers, timeout=30)

    # Validación HTTP
    if resp.status_code != 200:
        preview = resp.text[:200].replace("\n", " ")
        raise RuntimeError(
            f"Error HTTP {resp.status_code} al llamar /symbols. "
            f"Respuesta (primeros 200 chars): {preview}"
        )

    # Decodificación JSON
    try:
        data = resp.json()
    except ValueError:
        preview = resp.text[:200].replace("\n", " ")
        raise RuntimeError(
            "No se pudo decodificar JSON desde la API /symbols. "
            f"Respuesta (primeros 200 chars): {preview}"
        )

    # Validación de estructura de negocio
    # Estructura esperada:
    # {
    #   "success": true,
    #   "symbols": {
    #       "AED": "United Arab Emirates Dirham",
    #       "AFN": "Afghan Afghani",
    #       ...
    #   }
    # }
    success = data.get("success", False)
    if not success:
        mensaje = data.get("message") or str(data)
        raise RuntimeError(f"Respuesta de API sin éxito en /symbols: {mensaje}")

    symbols = data.get("symbols")
    if not isinstance(symbols, dict):
        raise RuntimeError(f"Estructura inesperada de 'symbols': {data}")

    return symbols


def exportar_symbols_a_csv(symbols: Dict[str, str], ruta_salida: str) -> None:
    """
    Genera un CSV UTF-8 con:
      - Separador de columnas: ';'
      - Columnas: codigo_moneda;descripcion_moneda
    """
    with open(ruta_salida, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")

        # Encabezados
        writer.writerow(["codigo_moneda", "descripcion_moneda"])

        # Ordenamos por código para una salida más prolija
        for codigo in sorted(symbols.keys()):
            descripcion = symbols[codigo]
            writer.writerow([codigo, descripcion])


# ======================= PUNTO DE ENTRADA ====================================

def main() -> None:
    print("=== Descarga de símbolos de monedas (APILayer /symbols) ===")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Concurrencia preparada: {'SÍ' if USE_CONCURRENCY else 'NO (modo secuencial)'}")
    print()

    try:
        symbols = obtener_symbols()
    except Exception as e:
        print("❌ Error recuperando símbolos desde la API:")
        print(f"   → {e}")
        sys.exit(1)

    if not symbols:
        print("⚠️ La API devolvió un conjunto vacío de símbolos.")
        sys.exit(0)

    try:
        exportar_symbols_a_csv(symbols, CSV_SALIDA)
    except Exception as e:
        print("❌ Error generando el archivo CSV:")
        print(f"   → {e}")
        sys.exit(1)

    print(f"✅ Proceso finalizado.")
    print(f"   Archivo generado: {CSV_SALIDA}")
    print("   Contiene todos los códigos de moneda soportados y su descripción.")


if __name__ == "__main__":
    main()
