#!/usr/bin/env python3
"""Descarga de Wikidata (CC0) los datos de películas, canciones y libros conocidos en español.

Uso: python3 herramientas/descargar_wikidata.py peliculas|canciones|libros SALIDA.json
Solo toma elementos con artículo en la Wikipedia en español y los ordena por número de idiomas (sitelinks),
que sirve como medida aproximada de qué tan conocidos son.
"""
import json
import sys
import time
import urllib.parse
import urllib.request

UA = "CanalesDiarios/0.1 (catalog builder; contact via repository)"
CLASES = {
    "peliculas": ("wd:Q11424", 25),
    "canciones": ("wd:Q7366 wd:Q134556 wd:Q105543609", 12),
    "libros": ("wd:Q7725634 wd:Q8261 wd:Q571 wd:Q49084", 25),
}
CAMPOS = {
    "peliculas": {"director": "P57", "reparto": "P161", "genero": "P136", "pais": "P495"},
    "canciones": {"interprete": "P175", "genero": "P136", "album": "P361", "idioma": "P407"},
    "libros": {"autor": "P50", "genero": "P136", "pais": "P495", "lugar": "P840", "personaje": "P674"},
}


def consulta(sparql):
    """POST (las listas de ids no caben en una URL). Wikidata a veces limita a 1 consulta por minuto: se espera y se reintenta."""
    datos = urllib.parse.urlencode({"query": sparql, "format": "json"}).encode()
    req = urllib.request.Request("https://query.wikidata.org/sparql", data=datos,
                                 headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
    for intento in range(8):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)["results"]["bindings"]
        except Exception as e:  # noqa: BLE001
            print("reintento", intento, e, file=sys.stderr)
            time.sleep(65)
    raise SystemExit("Wikidata no respondió")


def qid(uri):
    return uri.rsplit("/", 1)[1]


def main(tipo, salida):
    clases, minimo = CLASES[tipo]
    filas = consulta(f"""SELECT ?x ?links ?es ?anio WHERE {{
      VALUES ?c {{ {clases} }} ?x wdt:P31 ?c; wikibase:sitelinks ?links. FILTER(?links >= {minimo})
      ?a schema:about ?x; schema:isPartOf <https://es.wikipedia.org/>; schema:name ?es.
      OPTIONAL {{ ?x wdt:P577 ?f. }} BIND(YEAR(?f) AS ?anio) }}""")
    base = {}
    for f in filas:
        q = qid(f["x"]["value"])
        b = base.setdefault(q, {"id": q, "titulo": f["es"]["value"], "links": int(f["links"]["value"]), "anio": None})
        if "anio" in f:
            a = int(f["anio"]["value"])
            b["anio"] = a if b["anio"] is None else min(b["anio"], a)
    print(tipo, len(base), "elementos", file=sys.stderr)
    ids = sorted(base, key=lambda q: -base[q]["links"])
    for i in range(0, len(ids), 3000):
        lote = " ".join(f"wd:{q}" for q in ids[i:i + 3000])
        for campo, prop in CAMPOS[tipo].items():
            for f in consulta(f"""SELECT ?x ?v ?vl ?vlinks WHERE {{ VALUES ?x {{ {lote} }} ?x wdt:{prop} ?v.
                ?v rdfs:label ?vl. FILTER(LANG(?vl) = "es") OPTIONAL {{ ?v wikibase:sitelinks ?vlinks. }} }}"""):
                b = base[qid(f["x"]["value"])]
                b.setdefault(campo, []).append([f["vl"]["value"], int(f.get("vlinks", {}).get("value", 0))])
            print(f"  {campo} listo", file=sys.stderr)
            time.sleep(61)
    for b in base.values():
        for campo in CAMPOS[tipo]:
            if campo in b:  # sin repetidos, los más conocidos primero
                vistos, orden = set(), []
                for nombre, links in sorted(b[campo], key=lambda x: -x[1]):
                    if nombre not in vistos and not nombre.startswith("Q"):
                        vistos.add(nombre)
                        orden.append(nombre)
                b[campo] = orden
    json.dump([base[q] for q in ids], open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
