#!/usr/bin/env python3
"""Pasa a catalogos/aprobaciones.json lo que marcaste en la Mesa de aprobación.

Uso: python3 herramientas/sincronizar_aprobaciones.py decisiones.json
decisiones.json es la colección «decisiones» de la página (lista de documentos {id, data:{d:{id:{e,n}}}}),
tal como la exporta Claude. Las notas de rechazo se guardan aparte en catalogos/notas_revision.json.
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESTADOS = {"a": "aprobado", "r": "rechazado"}


def main(origen):
    docs = json.load(open(origen, encoding="utf-8"))
    ruta = os.path.join(RAIZ, "catalogos", "aprobaciones.json")
    apr = json.load(open(ruta, encoding="utf-8"))
    notas = {}
    for doc in docs:
        canal = doc["id"].rsplit("-", 1)[0]
        apr.setdefault(canal, {})
        for item, dec in (doc.get("data", {}).get("d") or {}).items():
            if dec.get("e") in ESTADOS:
                apr[canal][item] = ESTADOS[dec["e"]]
            else:
                apr[canal].pop(item, None)
            if dec.get("n"):
                notas[item] = dec["n"]
    canales = [k for k in apr if not k.startswith("_")]
    for canal in canales:
        apr[canal] = dict(sorted(apr.get(canal, {}).items()))
    json.dump(apr, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(notas, open(os.path.join(RAIZ, "catalogos", "notas_revision.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for canal in canales:
        v = list(apr[canal].values())
        print(f"{canal}: {v.count('aprobado')} aprobadas, {v.count('rechazado')} rechazadas · {len(notas)} notas")


if __name__ == "__main__":
    main(sys.argv[1])
