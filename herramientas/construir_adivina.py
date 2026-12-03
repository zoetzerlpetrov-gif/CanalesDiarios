#!/usr/bin/env python3
"""Arma catalogos/adivina.json con películas y canciones conocidas (datos de Wikidata, CC0).

Uso: python3 herramientas/construir_adivina.py peliculas.json reparto.json
reparto.json sale de descargar_reparto.py: solo actores reales (sin imágenes de archivo ni cameos).
Las canciones no se usan: el intérprete en Wikidata a menudo es una versión o un invitado.
Solo entran las que tienen datos suficientes para tres pistas que no revelen el título.
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def limpio(t):
    return re.sub(r"\s*\((película|canción|sencillo|single|serie|filme|tema)[^)]*\)\s*$", "", t, flags=re.I).strip()


def palabras(t):
    return {w for w in re.findall(r"\w{4,}", t.lower())}


def revela(titulo, texto):
    """True si la pista contiene una palabra significativa del título."""
    return bool(palabras(titulo) & palabras(texto or ""))


def peliculas(datos, reparto_limpio=None):
    salida = []
    for x in datos:
        if reparto_limpio is not None:
            if x["id"] not in reparto_limpio:
                continue
            x = {**x, "reparto": reparto_limpio[x["id"]]}
        t = limpio(x["titulo"])
        if re.search(r"\d[^\W\d_]|[^\W\d_]\d", t):  # «8mm», «Se7en»: la voz no los lee bien
            continue
        if not x.get("anio") or not x.get("director") or len(x.get("reparto", [])) < 2 or x["anio"] < 1920:
            continue
        if re.search(r"\d{4}|:|\bparte\b", t, re.I) and len(t) > 40:
            continue
        reparto = [a for a in x["reparto"] if not revela(t, a)][:3]
        director = [d for d in x["director"] if not revela(t, d)][:2]
        if len(reparto) < 2 or not director:
            continue
        salida.append({"id": "p-" + x["id"], "tipo": "pelicula", "titulo": t, "anio": x["anio"], "director": director,
                       "reparto": reparto, "genero": [g for g in x.get("genero", []) if not revela(t, g)][:2],
                       "pais": x.get("pais", [])[:2], "links": x["links"]})
    return salida


def canciones(datos):
    salida = []
    for x in datos:
        t = limpio(x["titulo"])
        if not x.get("anio") or not x.get("interprete") or x["anio"] < 1930:
            continue
        interprete = [i for i in x["interprete"] if not revela(t, i)][:2]
        if not interprete:
            continue
        album = [a for a in x.get("album", []) if not revela(t, a) and not a.lower().startswith(("anexo", "lista"))][:1]
        salida.append({"id": "c-" + x["id"], "tipo": "cancion", "titulo": t, "anio": x["anio"], "interprete": interprete,
                       "album": album, "genero": [g for g in x.get("genero", []) if not revela(t, g)][:2],
                       "idioma": x.get("idioma", [])[:1], "links": x["links"]})
    return salida


def main(p_json, reparto_json):
    ps = peliculas(json.load(open(p_json, encoding="utf-8")), json.load(open(reparto_json, encoding="utf-8")))
    cs = []
    json.dump({"_nota": "Datos de Wikidata (CC0). Generado con herramientas/construir_adivina.py; no editar a mano.",
               "entradas": ps + cs}, open(os.path.join(RAIZ, "catalogos", "adivina.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"{len(ps)} películas · {len(cs)} canciones")


if __name__ == "__main__":
    main(*sys.argv[1:3])
