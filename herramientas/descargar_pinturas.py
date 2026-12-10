#!/usr/bin/env python3
"""Arma catalogos/pinturas.json: pinturas de dominio público del Art Institute of Chicago (API abierta, datos CC0).

Uso: python3 herramientas/descargar_pinturas.py
Solo entran pinturas de naturaleza (paisajes, cielo, agua, árboles, flores…) marcadas como dominio público y con imagen.
Se excluyen desnudos, violencia, muerte y armas, para que sirvan de fondo a frases y afirmaciones.
La imagen se descarga al generar cada video (IIIF de artic.edu); aquí solo se guardan los datos y el crédito.
"""
import json
import os
import re
import time
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.artic.edu/api/v1/artworks/search"
AGENTE = "CanalesDiarios/1.0 (videos educativos; github.com/zoetzerlpetrov-gif/CanalesDiarios)"
NATURALEZA = ["landscape", "landscapes", "trees", "water", "clouds", "sky", "nature", "weather/seasons", "foliage", "flowers",
              "rocks", "river", "mountain", "hills", "bushes", "boats", "seascapes", "gardens", "still life", "sunset", "snow",
              "lake", "ocean", "sea", "coast", "forest", "fields", "birds"]
FUERA_TEMAS_EXTRA = ["men", "women", "children", "families", "couples", "girls", "boys", "figures", "people", "leisure", "genre subjects",
                     "mothers", "fathers", "babies", "dancing", "music", "drinking", "cities", "urban life", "portraits", "religion and mythology", "christianity", "saints", "Virgin Mary", "Jesus", "abstract"]
FUERA_TEMAS = ["nudes", "nude", "death", "violence", "swords", "weapons", "soldiers", "war", "battles", "hunting", "blood",
               "crucifixion", "martyrdom", "skulls", "corpses", "execution"]
FUERA_TITULO = re.compile(r"nude|bath|crucif|martyr|death|dead|battle|war\b|massacre|execution|skull|hunt|kill|murder|tomb|grave|"
                          r"judith|salome|lucretia|suicide|venus|leda|susanna|untitled|portrait|family|group|sir |lady|mr\.|mrs\.|woman|women|\bman\b|\bmen\b|girl|boy|child|couple|wife|son\b|daughter|self|peasant|shepherd|bather|figure|people|party|dance|market|street|city|town|village|saint|christ|madonna|virgin|vanitas|baptism|holy|annunciation|adoration|egypt|mary|god|angel|bible|biblical", re.I)


def pedir(desde):
    cuerpo = {"query": {"bool": {
        "must": [{"term": {"is_public_domain": True}}, {"term": {"artwork_type_title.keyword": "Painting"}},
                 {"exists": {"field": "image_id"}}, {"terms": {"subject_titles.keyword": NATURALEZA}}],
        "must_not": [{"terms": {"subject_titles.keyword": FUERA_TEMAS + FUERA_TEMAS_EXTRA}}]}},
        "fields": ["id", "title", "artist_title", "date_display", "image_id", "thumbnail", "subject_titles", "place_of_origin"],
        "from": desde, "limit": 100}
    req = urllib.request.Request(API, data=json.dumps(cuerpo).encode(), headers={"Content-Type": "application/json", "User-Agent": AGENTE})
    return json.load(urllib.request.urlopen(req, timeout=60))


def main():
    filas, desde = [], 0
    while True:
        d = pedir(desde)
        filas += d["data"]
        desde += 100
        if desde >= min(d["pagination"]["total"], 1000):
            break
        time.sleep(1)
    salida = []
    for x in filas:
        th = x.get("thumbnail") or {}
        w, h = th.get("width") or 0, th.get("height") or 0
        if not x.get("image_id") or w < 900 or h < 900 or FUERA_TITULO.search(x.get("title") or ""):
            continue
        salida.append({"id": f"aic-{x['id']}", "titulo": x["title"].strip(), "autor": (x.get("artist_title") or "Autor desconocido").strip(),
                       "fecha": (x.get("date_display") or "").strip(), "imagen": x["image_id"], "ancho": w, "alto": h,
                       "origen": f"https://www.artic.edu/artworks/{x['id']}"})
    salida.sort(key=lambda p: p["id"])
    datos = {"_nota": "Generado con herramientas/descargar_pinturas.py. Pinturas de dominio público del Art Institute of Chicago "
                      "(datos CC0). Imagen: https://www.artic.edu/iiif/2/<imagen>/full/843,/0/default.jpg",
             "pinturas": salida}
    with open(os.path.join(RAIZ, "catalogos", "pinturas.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print(len(filas), "encontradas,", len(salida), "en el catálogo")


if __name__ == "__main__":
    main()
