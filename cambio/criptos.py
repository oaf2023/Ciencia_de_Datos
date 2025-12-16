# =============================================================================
# Nombre: criptomonedas_valor_usd_coingecko.py
# Fecha: 20/11/2025
# Utilidad:
#   Consultar el valor en USD de un conjunto de criptomonedas relevantes
#   (BTC, ETH, USDT, USDC, etc.) y generar un archivo CSV para análisis
#   financiero y reporting.
#
# API / Función:
#   - Servicio: CoinGecko API pública (sin API Key)
#   - Endpoint precios:
#       GET https://api.coingecko.com/api/v3/simple/price
#         ?ids=<lista_ids>&vs_currencies=usd
#
# Ejemplo de salida (CSV):
#   symbol;name;price_usd
#   btc;Bitcoin;132450.532100
#   eth;Ethereum;3745.342100
#   usdt;Tether;1.000000
#   usdc;USD Coin;1.000000
#
# Nota concurrencia:
#   - Se define bandera USE_CONCURRENCY para futuras versiones > 3.13,
#     pero para este set reducido de criptos no es necesario multi-hilo.
# =============================================================================

from __future__ import annotations

import csv
import sys
from dataclasses import dataclass
from typing import Dict, List

import requests

# ======================= CONFIGURACIÓN GENERAL ===============================

COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"
VS_CURRENCY = "usd"   # ahora trabajamos en dólares

CSV_SALIDA = "criptomonedas_valor_usd_coingecko.csv"

# Bandera preparada para versiones futuras > 3.13
USE_CONCURRENCY: bool = (sys.version_info.major == 3 and sys.version_info.minor > 13)

# Conjunto curado de criptomonedas de interés
# (podés ampliar este listado sin problema)
CRYPTO_CONFIG: List[Dict[str, str]] = [
    {"id": "bitcoin",        "symbol": "btc",  "name": "Bitcoin"},
    {"id": "ethereum",       "symbol": "eth",  "name": "Ethereum"},
    {"id": "tether",         "symbol": "usdt", "name": "Tether USD"},
    {"id": "usd-coin",       "symbol": "usdc", "name": "USD Coin"},
    {"id": "binancecoin",    "symbol": "bnb",  "name": "BNB"},
    {"id": "solana",         "symbol": "sol",  "name": "Solana"},
    {"id": "ripple",         "symbol": "xrp",  "name": "XRP"},
    {"id": "cardano",        "symbol": "ada",  "name": "Cardano"},
    {"id": "tron",           "symbol": "trx",  "name": "Tron"},
    {"id": "dogecoin",       "symbol": "doge", "name": "Dogecoin"},
    {"id": "litecoin",       "symbol": "ltc",  "name": "Litecoin"},
    {"id": "polkadot",       "symbol": "dot",  "name": "Polkadot"},
]


# ======================= MODELO DE DATOS =====================================

@dataclass
class CryptoInfo:
    coin_id: str
    symbol: str
    name: str
    price_usd: float | None = None


# ======================= LLAMADA A COINGECKO =================================

def obtener_precios_usd(cryptos: List[CryptoInfo]) -> Dict[str, float]:
    """
    Consulta a CoinGecko el precio en USD de todas las criptos configuradas
    en una sola llamada:
      GET /simple/price?ids=...&vs_currencies=usd
    Devuelve: { "bitcoin": 132450.53, "ethereum": 3745.34, ... }
    """
    ids = ",".join(c.coin_id for c in cryptos)
    url = f"{COINGECKO_BASE_URL}/simple/price"
    params = {
        "ids": ids,
        "vs_currencies": VS_CURRENCY,
    }

    resp = requests.get(url, params=params, timeout=30)

    if resp.status_code != 200:
        raise RuntimeError(
            f"Error HTTP {resp.status_code} al consultar precios: "
            f"{resp.text[:200]}"
        )

    try:
        data = resp.json()
    except ValueError:
        raise RuntimeError(
            f"No se pudo decodificar JSON de respuesta: {resp.text[:200]}"
        )

    resultados: Dict[str, float] = {}
    for coin_id, valores in data.items():
        precio = valores.get(VS_CURRENCY)
        if isinstance(precio, (int, float)):
            resultados[coin_id] = float(precio)

    return resultados


# ======================= EXPORTACIÓN CSV =====================================

def exportar_csv(cryptos: List[CryptoInfo], ruta: str) -> None:
    """
    Exporta CSV con:
      - Columns: symbol;name;price_usd
      - Separador columnas: ';'
      - Decimales con coma (',')
      - UTF-8
    """
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")

        writer.writerow(["symbol", "name", "price_usd"])

        for c in cryptos:
            if c.price_usd is None:
                price_str = ""
            else:
                # 6 decimales, y cambio de punto por coma
                price_str = f"{c.price_usd:.6f}".replace(".", ",")

            writer.writerow([c.symbol, c.name, price_str])


# ======================= MAIN ================================================

def main() -> None:
    print("=== Criptomonedas: precio en USD (CoinGecko) ===")
    print(f"Python: {sys.version.split()[0]}")
    print("Modo ejecución:", "CONCURRENTE (preparado)" if USE_CONCURRENCY else "SECUENCIAL")
    print()

    # Armamos objetos de trabajo
    cryptos: List[CryptoInfo] = [
        CryptoInfo(coin_id=c["id"], symbol=c["symbol"], name=c["name"])
        for c in CRYPTO_CONFIG
    ]

    # 1) Obtener precios en USD
    try:
        precios = obtener_precios_usd(cryptos)
    except Exception as e:
        print(f"❌ Error al obtener precios en USD: {e}")
        sys.exit(1)

    # Asignar precios a los objetos
    for c in cryptos:
        c.price_usd = precios.get(c.coin_id)

    # 2) Exportar CSV
    try:
        exportar_csv(cryptos, CSV_SALIDA)
    except Exception as e:
        print(f"❌ Error al exportar CSV: {e}")
        sys.exit(1)

    print(f"📄 Archivo generado: {CSV_SALIDA}")
    print("   Contiene BTC, ETH, USDT, USDC y resto del set curado, en USD.")


if __name__ == "__main__":
    main()
