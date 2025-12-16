# =============================================================================
# Nombre: descargar_criptos_con_valor_ars.py
# Fecha: 20/11/2025
# Utilidad:
#   Obtener la lista de criptomonedas soportadas por APILayer (exchangerates_data),
#   consultar el valor de cada una expresado en ARS (Peso Argentino) y generar
#   un archivo CSV con:
#       - Código de cripto (ej: BTC, ETH, USDT, USDC, SOL...)
#       - Descripción
#       - Valor 1 unidad → ARS
#
# API / Función:
#   - Endpoint: /symbols     → devuelve todas las monedas (fiat + cripto)
#   - Endpoint: /convert     → permite convertir 1 unidad de cada cripto a ARS
#   - Autenticación: header HTTP “apikey: TU_API_KEY”
#
# Ejemplo de resultado (CSV):
#   codigo;descripcion;valor_ARS
#   BTC;Bitcoin;12345650,35
#   ETH;Ethereum;635950,22
#   USDT;Tether USD;1400,00
#   USDC;USD Coin;1400,00
#
# Notas:
#   - Script preparado con control de concurrencia para futuras versiones de
#     Python superiores a 3.13.
#   - Codificación UTF-8 y decimal latino con coma.
# =============================================================================

from __future__ import annotations

import csv
import sys
from typing import Dict, List
import requests


# ======================== CONFIGURACIÓN =======================================

API_KEY = "DA8P9ClF5CdxKlJyOOF9ziFvJuKUbccq"   # <<< reemplazar por API Key real

BASE_URL = "https://api.apilayer.com/exchangerates_data"
BASE_CURRENCY = "ARS"  # queremos el valor en pesos argentinos

CSV_SALIDA = "criptomonedas_valor_ars.csv"

# Activación futura de concurrencia (solo si Python > 3.13)
USE_CONCURRENCY = (sys.version_info.major == 3 and sys.version_info.minor > 13)


# ======================== FUNCIONALIDAD DE NEGOCIO ============================

def obtener_symbols() -> Dict[str, str]:
    """
    Llama al endpoint /symbols y devuelve todas las monedas (fiat + cripto).
    """
    headers = {"apikey": API_KEY}

    resp = requests.get(f"{BASE_URL}/symbols", headers=headers, timeout=30)
    if resp.status_code != 200:
        raise RuntimeError(f"Error HTTP {resp.status_code}: {resp.text[:200]}")

    try:
        data = resp.json()
    except ValueError:
        raise RuntimeError(f"No se pudo decodificar JSON: {resp.text[:200]}")

    if not data.get("success", False):
        raise RuntimeError(f"Respuesta no exitosa: {data}")

    return data["symbols"]  # dict: {"BTC": "Bitcoin", ... }


def filtrar_solo_criptos(symbols: Dict[str, str]) -> Dict[str, str]:
    """
    APILayer mezcla fiat + cripto.  
    Identificamos criptomonedas por reglas:  
    - No son divisas estandar (USD, EUR, ARS, MXN, etc.)
    - Contienen nombres típicos de cripto (Bitcoin, Ethereum, USDT, etc.)
    - El usuario puede ampliar este filtro según negocio.
    """

    # Lista de palabras clave que suelen aparecer en descripciones de criptos
    claves = ["bitcoin", "ether", "ethereum", "tether", "usd coin", "solana",
              "bnb", "ripple", "doge", "polkadot", "cardano", "tron"]

    criptos = {}

    for codigo, descripcion in symbols.items():
        desc_lower = descripcion.lower()

        if any(k in desc_lower for k in claves):
            criptos[codigo] = descripcion

    return criptos


def convertir_un_valor(codigo: str) -> float:
    """
    Convierte 1 unidad de la cripto a ARS usando /convert.
    GET /convert?from=BTC&to=ARS&amount=1
    """
    headers = {"apikey": API_KEY}
    params = {
        "from": codigo,
        "to": BASE_CURRENCY,
        "amount": 1
    }

    resp = requests.get(f"{BASE_URL}/convert", headers=headers, params=params, timeout=30)

    if resp.status_code != 200:
        raise RuntimeError(
            f"Error HTTP {resp.status_code} en conversión {codigo}: {resp.text[:200]}"
        )

    try:
        data = resp.json()
    except ValueError:
        raise RuntimeError(f"No se puede decodificar JSON de {codigo}: {resp.text[:200]}")

    if not data.get("success", False):
        raise RuntimeError(f"Conversión fallida para {codigo}: {data}")

    return float(data["result"])  # valor en ARS


def exportar_csv(criptos: Dict[str, str], valores: Dict[str, float], archivo: str):
    """
    Genera CSV con formato ejecutivo:
    - Separador decimal: coma
    - Separador de columnas: punto y coma
    - UTF-8
    """
    with open(archivo, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")

        writer.writerow(["codigo", "descripcion", "valor_ARS"])

        for codigo in sorted(criptos.keys()):
            descripcion = criptos[codigo]
            valor = valores.get(codigo)

            valor_fmt = f"{valor:.6f}".replace(".", ",") if valor is not None else ""

            writer.writerow([codigo, descripcion, valor_fmt])


# ======================== MAIN =================================================

def main():
    print("=== Extracción corporativa de criptomonedas y valor en ARS ===\n")

    if not API_KEY or API_KEY == "TU_API_KEY_AQUI":
        print("⚠️  Debés configurar tu API_KEY antes de ejecutar.")
        sys.exit(1)

    # 1) Obtener todos los symbols
    try:
        symbols = obtener_symbols()
    except Exception as e:
        print(f"❌ Error obteniendo symbols: {e}")
        sys.exit(1)

    # 2) Filtrar criptos
    criptos = filtrar_solo_criptos(symbols)

    if not criptos:
        print("⚠️ No se identificaron criptomonedas en /symbols.")
        sys.exit(0)

    print(f"✔ Criptomonedas detectadas: {len(criptos)}")

    # 3) Convertir valores 1 → ARS (modo secuencial o concurrente futuro)
    valores = {}

    if USE_CONCURRENCY:
        from concurrent.futures import ThreadPoolExecutor, as_completed

        with ThreadPoolExecutor(max_workers=10) as executor:
            futuros = {executor.submit(convertir_un_valor, c): c for c in criptos.keys()}
            for fut in as_completed(futuros):
                codigo = futuros[fut]
                valores[codigo] = fut.result()
    else:
        for codigo in criptos.keys():
            valores[codigo] = convertir_un_valor(codigo)

    # 4) Exportar CSV
    try:
        exportar_csv(criptos, valores, CSV_SALIDA)
    except Exception as e:
        print(f"❌ Error exportando CSV: {e}")
        sys.exit(1)

    print(f"\n📄 CSV generado: {CSV_SALIDA}")
    print("Listo para reporting, dashboards financieros y pipelines ETL.\n")


if __name__ == "__main__":
    main()
