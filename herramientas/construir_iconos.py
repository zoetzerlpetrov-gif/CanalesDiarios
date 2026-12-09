#!/usr/bin/env python3
"""Arma plantillas/iconos.js con los íconos de línea que usa motor/dibujos.py.

Uso: python3 herramientas/construir_iconos.py RUTA/@tabler/icons/icons/outline
Los íconos son de Tabler Icons (https://tabler.io/icons), licencia MIT: ver plantillas/LICENCIA-tabler-icons.txt.
Para obtenerlos: `npm pack @tabler/icons@3.31.0` y descomprimir el .tgz.
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import dibujos  # noqa: E402


def main(carpeta):
    salida = {}
    for nombre in dibujos.todos_los_nombres():
        svg = open(os.path.join(carpeta, f"{nombre}.svg"), encoding="utf-8").read()
        cuerpo = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)
        cuerpo = re.sub(r'<path stroke="none" d="M0 0h24v24H0z" fill="none"\s*/>', "", cuerpo)
        salida[nombre] = re.sub(r"\s+", " ", cuerpo).strip()
    with open(os.path.join(RAIZ, "plantillas", "iconos.js"), "w", encoding="utf-8") as f:
        f.write("// Generado por herramientas/construir_iconos.py. Tabler Icons, licencia MIT (plantillas/LICENCIA-tabler-icons.txt).\n")
        f.write("window.ICONOS = " + json.dumps(salida, ensure_ascii=False, indent=0, sort_keys=True) + ";\n")
    print(len(salida), "íconos")


if __name__ == "__main__":
    main(sys.argv[1])
