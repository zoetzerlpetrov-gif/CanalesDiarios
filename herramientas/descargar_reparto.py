#!/usr/bin/env python3
"""Reparto «limpio» de las películas más conocidas (Wikidata, CC0).

Uso: python3 herramientas/descargar_reparto.py peliculas.json SALIDA.json [N]
El reparto general de Wikidata incluye a quien sale en imágenes de archivo (en «Forrest Gump» aparecen John Lennon
y Gerald Ford). Aquí solo entran personas con ocupación de actor o actriz, sin el calificativo «papel: archivo/cameo»
y vivas un año antes del estreno.
"""
import json
import sys
import time

from descargar_wikidata import consulta, qid

ACTOR = "wd:Q33999 wd:Q10800557 wd:Q10798782 wd:Q2405480 wd:Q2259451 wd:Q4610556"


def main(entrada, salida, n=3000):
    pelis = json.load(open(entrada, encoding="utf-8"))[:int(n)]
    reparto = {}
    for i in range(0, len(pelis), 1000):
        lote = " ".join("wd:" + p["id"] for p in pelis[i:i + 1000])
        filas = consulta(f"""SELECT DISTINCT ?x ?al ?alinks WHERE {{ VALUES ?x {{ {lote} }}
            ?x p:P161 ?st. ?st ps:P161 ?a. FILTER NOT EXISTS {{ ?st pq:P3831 [] }}
            ?a wdt:P106 ?oc. VALUES ?oc {{ {ACTOR} }} ?a wikibase:sitelinks ?alinks.
            ?a rdfs:label ?al. FILTER(LANG(?al) = "es")
            OPTIONAL {{ ?a wdt:P570 ?m. }} OPTIONAL {{ ?x wdt:P577 ?f. }}
            FILTER(!BOUND(?m) || !BOUND(?f) || YEAR(?m) >= YEAR(?f) - 1) }}""")
        for f in filas:
            reparto.setdefault(qid(f["x"]["value"]), {})[f["al"]["value"]] = int(f["alinks"]["value"])
        print("lote", i, len(filas), "filas", file=sys.stderr, flush=True)
        time.sleep(61)
    json.dump({q: [a for a, _ in sorted(d.items(), key=lambda x: -x[1])] for q, d in reparto.items()},
              open(salida, "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main(*sys.argv[1:4])
