import requests
import argparse

WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
UA = {"User-Agent": "CD-Mapa/1.0 (contacto: ejemplo@correo)"}


def get_city_info(city: str, country: str | None = None, lang: str = "es"):
    # SPARQL: ciudad (Q515), población (P1082), coordenadas (P625)
    country_filter = (
        f"OPTIONAL {{ ?item wdt:P17 ?c. ?c rdfs:label \"{country}\"@{lang}. }}"
        if country else ""
    )
    query = f"""
    SELECT ?item ?itemLabel ?pop ?coord WHERE {{
      ?item wdt:P31/wdt:P279* wd:Q515; rdfs:label \"{city}\"@{lang}.
      {country_filter}
      OPTIONAL {{ ?item wdt:P1082 ?pop. }}
      OPTIONAL {{ ?item wdt:P625 ?coord. }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language \"{lang},en\". }}
    }} LIMIT 5
    """
    r = requests.get(WIKIDATA_SPARQL, params={"query": query, "format": "json"}, headers=UA, timeout=20)
    r.raise_for_status()
    data = r.json().get("results", {}).get("bindings", [])
    if not data:
        return None
    row = data[0]
    pop = None
    if "pop" in row:
        try:
            pop = int(float(row["pop"]["value"]))
        except Exception:
            pop = None
    lat = lon = None
    coord = row.get("coord", {}).get("value")
    if coord and coord.startswith("Point("):
        try:
            vals = coord.replace("Point(", "").replace(")", "").split()
            lon, lat = float(vals[0]), float(vals[1])
        except Exception:
            lat = lon = None
    return {
        "label": row.get("itemLabel", {}).get("value"),
        "population": pop,
        "lat": lat,
        "lon": lon,
    }


def main():
    ap = argparse.ArgumentParser(description="Consulta Wikidata: población y coordenadas de una ciudad")
    ap.add_argument("--ciudad", required=True, help="Nombre de la ciudad (idioma español)")
    ap.add_argument("--pais", help="Nombre del país (opcional)")
    ap.add_argument("--lang", default="es", help="Idioma de etiqueta (por defecto 'es')")
    args = ap.parse_args()

    info = get_city_info(args.ciudad, args.pais, args.lang)
    if not info:
        print("No se encontró información en Wikidata.")
        return
    print(f"Ciudad: {info['label']}")
    print(f"Población: {info['population']}")
    print(f"Coordenadas: lat={info['lat']}, lon={info['lon']}")


if __name__ == "__main__":
    main()
