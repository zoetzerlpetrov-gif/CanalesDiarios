#!/usr/bin/env python3
"""¿Salieron hoy los Shorts de todos los canales activos?

Uso: python3 motor/revisar_dia.py [--fecha AAAA-MM-DD]
Lee historial/<canal>.json (lo escribe subir.py solo cuando YouTube confirmó la subida) y deja:
  - una tabla en GITHUB_STEP_SUMMARY (o en pantalla),
  - «faltan=canal1 canal2» y «total=N» en GITHUB_OUTPUT.
Sale con código 0 aunque falten videos: decidir qué hacer es trabajo del flujo de revisión.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun  # noqa: E402
from generar import hoy_cdmx  # noqa: E402

def estado(fecha):
    filas = []
    for clave, c in comun.config()["canales"].items():
        if not c.get("activo"):
            continue
        hoy = [r for r in comun.leer_historial(clave) if r.get("fecha") == fecha and r.get("video")]
        filas.append({"canal": clave, "nombre": c["nombre"], "ok": bool(hoy),
                      "video": hoy[-1]["video"] if hoy else "", "titulo": hoy[-1].get("titulo", "") if hoy else ""})
    return filas


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--fecha", default=hoy_cdmx())
    fecha = a.parse_args().fecha
    filas = estado(fecha)
    faltan = [f["canal"] for f in filas if not f["ok"]]
    tabla = [f"## Revisión del {fecha}: {len(filas) - len(faltan)} de {len(filas)} Shorts subidos", "",
             "| Canal | Estado | Video |", "|---|---|---|"]
    for f in filas:
        enlace = f"[{f['video']}](https://studio.youtube.com/video/{f['video']}/edit)" if f["video"] else "—"
        tabla.append(f"| {f['nombre']} | {'✅ subido (privado)' if f['ok'] else '❌ falta'} | {enlace} |")
    texto = "\n".join(tabla) + "\n"
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as s:
            s.write(texto)
    print(texto)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as o:
            o.write(f"faltan={' '.join(faltan)}\ntotal={len(filas)}\nfecha={fecha}\n")
    json.dump({"fecha": fecha, "canales": filas, "faltan": faltan}, open(os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "revision.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
