# =============================================================================
# Nombre: tipos_cambio_ars_apilayer.py
# Fecha: 20/11/2025
# Utilidad:
#   Consultar tipos de cambio históricos USD, CLP y MXN → ARS entre dos fechas,
#   usando la API de APILayer (exchangerates_data) y generar un CSV.
#
# API / Función:
#   API de Tipos de Cambio de APILayer (https, REST, JSON, header "apikey").
#   Endpoint principal usado: /timeseries
#
# Descripción de uso:
#   - El script solicita por consola fecha inicial y fecha final (YYYY-MM-DD).
#   - Consulta /timeseries con base=ARS y symbols=USD,CLP,MXN.
#   - Convierte las tasas ARS→moneda a moneda→ARS (1 USD, 1 CLP, 1 MXN en ARS).
#   - Genera un archivo CSV: tipos_cambio_ARS_<inicio>_a_<fin>.csv
#
# Ejemplo de resultado (primeras filas del CSV):
#   Fecha,USD_ARS,CLP_ARS,MXN_ARS
#   2025-11-10,1408.230000,1.495000,76.900000
#   2025-11-11,1410.100000,1.497000,77.250000
#
# Concurrencia:
#   - Si Python <= 3.13 → modo secuencial (usa /timeseries en una sola llamada).
#   - Si en el futuro se ejecuta con Python > 3.13 → preparado para modo
#     concurrente (1 request por día usando el endpoint /{date}).
# =============================================================================

from __future__ import annotations

import csv
import sys
import datetime as dt
from dataclasses import dataclass
from typing import Dict, List, Optional

import requests


# ======================== CONFIGURACIÓN ======================================

# IMPORTANTE: reemplazar por tu API Key de APILayer (exchangerates_data)
API_KEY = "DA8P9ClF5CdxKlJyOOF9ziFvJuKUbccq"   # <--- CAMBIAR

BASE_URL = "https://api.apilayer.com/exchangerates_data"
BASE_CURRENCY = "ARS"
CURRENCIES = ["USD", "CLP", "MXN"]

# Bandera de concurrencia: solo se activará en Python > 3.13
USE_CONCURRENCY: bool = (sys.version_info.major == 3 and sys.version_info.minor > 13)


# ======================== MODELO DE NEGOCIO ==================================

@dataclass
class FxRow:
    fecha: dt.date
    usd_ars: Optional[float]
    clp_ars: Optional[float]
    mxn_ars: Optional[float]


# ======================== UTILIDADES DE FECHA =================================

def parse_fecha(fecha_str: str) -> dt.date:
    """Parsea una fecha en formato YYYY-MM-DD y valida."""
    try:
        return dt.datetime.strptime(fecha_str, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"Fecha inválida: {fecha_str}. Formato esperado: YYYY-MM-DD")


def generar_rango_fechas(inicio: dt.date, fin: dt.date) -> List[dt.date]:
    """Genera lista de fechas entre inicio y fin (inclusive)."""
    if fin < inicio:
        raise ValueError("La fecha final no puede ser anterior a la fecha inicial.")
    dias = (fin - inicio).days
    return [inicio + dt.timedelta(days=i) for i in range(dias + 1)]


def _invert_rate(rate: Optional[float]) -> Optional[float]:
    """
    La API devuelve rates con base=ARS.
    Es decir, rate["USD"] ~ cuántos USD vale 1 ARS.
    Para obtener cuántos ARS vale 1 USD, invertimos:
        1 / rate["USD"]
    """
    if rate is None or rate == 0:
        return None
    return 1.0 / rate


# ======================== LLAMADAS A LA API ==================================

def fetch_timeseries(fecha_ini: dt.date, fecha_fin: dt.date) -> Dict[str, Dict[str, float]]:
    """
    Consume el endpoint /timeseries:

      GET https://api.apilayer.com/exchangerates_data/timeseries
          ? start_date=YYYY-MM-DD
          & end_date=YYYY-MM-DD
          & base=ARS
          & symbols=USD,CLP,MXN

    Autenticación vía header: apikey: <API_KEY>
    """
    headers = {
        "apikey": API_KEY,
    }
    params = {
        "start_date": fecha_ini.isoformat(),
        "end_date": fecha_fin.isoformat(),
        "base": BASE_CURRENCY,
        "symbols": ",".join(CURRENCIES),
    }

    resp = requests.get(f"{BASE_URL}/timeseries", headers=headers, params=params, timeout=30)

    if resp.status_code != 200:
        preview = resp.text[:200].replace("\n", " ")
        raise RuntimeError(
            f"Error HTTP {resp.status_code} al llamar /timeseries. "
            f"Respuesta (primeros 200 chars): {preview}"
        )

    try:
        data = resp.json()
    except ValueError:
        preview = resp.text[:200].replace("\n", " ")
        raise RuntimeError(
            "No se pudo decodificar JSON desde la API. "
            f"Respuesta (primeros 200 chars): {preview}"
        )

    # Estructura típica:
    # {
    #   "success": true,
    #   "timeseries": true,
    #   "base": "ARS",
    #   "start_date": "...",
    #   "end_date": "...",
    #   "rates": {
    #       "2025-11-10": {"USD": 0.00071, "CLP": 0.667, "MXN": 0.0131},
    #       ...
    #   }
    # }
    if not data.get("success", False):
        # La API suele devolver un campo "message" explicando el motivo.
        mensaje = data.get("message") or str(data)
        raise RuntimeError(f"Respuesta de API sin éxito: {mensaje}")

    rates = data.get("rates")
    if not isinstance(rates, dict):
        raise RuntimeError(f"Estructura de 'rates' inesperada en respuesta: {data}")

    return rates


def fetch_historical_day(fecha: dt.date) -> Dict[str, float]:
    """
    Endpoint histórico por día (preparado para modo concurrente):

      GET https://api.apilayer.com/exchangerates_data/{date}
          ? base=ARS
          & symbols=USD,CLP,MXN

    Autenticación vía header: apikey: <API_KEY>
    """
    headers = {
        "apikey": API_KEY,
    }
    params = {
        "base": BASE_CURRENCY,
        "symbols": ",".join(CURRENCIES),
    }
    url = f"{BASE_URL}/{fecha.isoformat()}"

    resp = requests.get(url, headers=headers, params=params, timeout=30)

    if resp.status_code != 200:
        preview = resp.text[:200].replace("\n", " ")
        raise RuntimeError(
            f"Error HTTP {resp.status_code} en histórico {fecha.isoformat()}. "
            f"Respuesta (primeros 200 chars): {preview}"
        )

    try:
        data = resp.json()
    except ValueError:
        preview = resp.text[:200].replace("\n", " ")
        raise RuntimeError(
            f"No se pudo decodificar JSON en histórico {fecha.isoformat()}. "
            f"Respuesta (primeros 200 chars): {preview}"
        )

    if not data.get("success", False):
        mensaje = data.get("message") or str(data)
        raise RuntimeError(f"Histórico sin éxito para {fecha}: {mensaje}")

    rates = data.get("rates")
    if not isinstance(rates, dict):
        raise RuntimeError(f"Estructura inesperada en 'rates' para {fecha}: {data}")

    return rates


# ======================== LÓGICA DE NEGOCIO ==================================

def obtener_series_secuencial(fecha_ini: dt.date, fecha_fin: dt.date) -> List[FxRow]:
    """
    Modo actual para Python 3.13 o menor:
      - 1 sola llamada a /timeseries para todo el rango.
    """
    rates_por_fecha = fetch_timeseries(fecha_ini, fecha_fin)

    filas: List[FxRow] = []
    for fecha_str, valores in sorted(rates_por_fecha.items()):
        fecha = parse_fecha(fecha_str)

        ars_usd = valores.get("USD")  # cuántos USD vale 1 ARS
        ars_clp = valores.get("CLP")
        ars_mxn = valores.get("MXN")

        filas.append(
            FxRow(
                fecha=fecha,
                usd_ars=_invert_rate(ars_usd),  # 1 USD en ARS
                clp_ars=_invert_rate(ars_clp),  # 1 CLP en ARS
                mxn_ars=_invert_rate(ars_mxn),  # 1 MXN en ARS
            )
        )
    return filas


def obtener_series_concurrente(fecha_ini: dt.date, fecha_fin: dt.date) -> List[FxRow]:
    """
    Modo preparado para Python > 3.13:
      - 1 request /{date} por día usando ThreadPoolExecutor.
      - No se ejecuta hoy en 3.13, pero queda listo para futuras versiones.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    fechas = generar_rango_fechas(fecha_ini, fecha_fin)
    filas: List[FxRow] = []

    with ThreadPoolExecutor(max_workers=min(10, len(fechas))) as executor:
        futuros = {executor.submit(fetch_historical_day, f): f for f in fechas}

        for futuro in as_completed(futuros):
            fecha = futuros[futuro]
            valores = futuro.result()

            ars_usd = valores.get("USD")
            ars_clp = valores.get("CLP")
            ars_mxn = valores.get("MXN")

            filas.append(
                FxRow(
                    fecha=fecha,
                    usd_ars=_invert_rate(ars_usd),
                    clp_ars=_invert_rate(ars_clp),
                    mxn_ars=_invert_rate(ars_mxn),
                )
            )

    filas.sort(key=lambda r: r.fecha)
    return filas


# ======================== EXPORTACIÓN ========================================

def exportar_csv(filas: List[FxRow], ruta: str) -> None:
    """
    Exporta las filas a CSV con:
      - Separador decimal: coma (",")
      - Codificación: UTF-8
      - Separador de columnas: punto y coma (";") para evitar confusión con decimales
    """
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=';')

        # Encabezados
        writer.writerow(["Fecha", "USD_ARS", "CLP_ARS", "MXN_ARS"])

        for r in filas:
            # Convertimos los decimales al formato regional (coma)
            usd = f"{r.usd_ars:.6f}".replace(".", ",") if r.usd_ars is not None else ""
            clp = f"{r.clp_ars:.6f}".replace(".", ",") if r.clp_ars is not None else ""
            mxn = f"{r.mxn_ars:.6f}".replace(".", ",") if r.mxn_ars is not None else ""

            writer.writerow([
                r.fecha.isoformat(),
                usd,
                clp,
                mxn
            ])


# ======================== ENTRADA PRINCIPAL ==================================

def main() -> None:
    print("=== FX histórico: USD / CLP / MXN → ARS (APILayer) ===")
    print(f"Python: {sys.version.split()[0]}")
    print("Modo ejecución:", "CONCURRENTE" if USE_CONCURRENCY else "SECUENCIAL (/timeseries)")
    print()

    if not API_KEY or API_KEY == "TU_API_KEY_AQUI":
        print("⚠️  Falta configurar API_KEY con tu clave de APILayer (header 'apikey').")
        sys.exit(1)

    fi_str = input("Fecha inicial (YYYY-MM-DD): ").strip()
    ff_str = input("Fecha final   (YYYY-MM-DD): ").strip()

    try:
        fi = parse_fecha(fi_str)
        ff = parse_fecha(ff_str)
    except ValueError as e:
        print(f"Error en fechas: {e}")
        sys.exit(1)

    try:
        if USE_CONCURRENCY:
            filas = obtener_series_concurrente(fi, ff)
        else:
            filas = obtener_series_secuencial(fi, ff)
    except Exception as e:
        print("Error consultando la API de tipos de cambio:")
        print(f"  → {e}")
        print("Revisar: API Key, límites de tasa (HTTP 429), red, o parámetros.")
        sys.exit(1)

    if not filas:
        print("La API no devolvió datos para el rango solicitado.")
        sys.exit(0)

    nombre_archivo = f"tipos_cambio_ARS_{fi.isoformat()}_a_{ff.isoformat()}.csv"
    exportar_csv(filas, nombre_archivo)

    print()
    print(f"Archivo generado: {nombre_archivo}")
    print("Listo para integrarlo a tus procesos de reporting, ETL o dashboards.")


if __name__ == "__main__":
    main()
