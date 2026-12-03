#!/usr/bin/env python3
"""Descarga capítulos de la Reina-Valera 1909 (dominio público) desde bible-api.com.

Uso: python3 herramientas/descargar_rv1909.py salida.json
Respeta el límite del servicio (unas 15 consultas cada 30 s) con una pausa entre capítulos.
"""
import json
import sys
import time
import urllib.request

CAPITULOS = {
    "PRO": range(1, 32), "ECC": range(1, 13), "PSA": range(1, 151),
    "MAT": [5, 6, 7, 11], "LUK": [6, 12], "JHN": [13, 14, 15], "ROM": [8, 12, 13], "1CO": [13, 16],
    "2CO": [4, 5, 9, 12], "GAL": [5, 6], "EPH": [4, 5, 6], "PHP": [2, 3, 4], "COL": [3], "1TH": [5],
    "1TI": [6], "2TI": [1], "HEB": [4, 10, 11, 12, 13], "JAS": range(1, 6), "1PE": range(1, 6),
    "1JN": range(1, 5), "ISA": [26, 40, 41, 43, 55], "JER": [29], "LAM": [3], "MIC": [6], "DEU": [31], "JOS": [1],
}


def main(salida):
    try:
        datos = json.load(open(salida, encoding="utf-8"))
    except (OSError, ValueError):
        datos = {}
    for libro, caps in CAPITULOS.items():
        for c in caps:
            clave = f"{libro}/{c}"
            if clave in datos:
                continue
            for intento in range(5):
                try:
                    with urllib.request.urlopen(f"https://bible-api.com/data/rv1909/{clave}", timeout=30) as r:
                        datos[clave] = json.load(r)["verses"]
                    break
                except Exception as e:  # noqa: BLE001
                    print(clave, "reintento", intento, e, flush=True)
                    time.sleep(10 * (intento + 1))
            json.dump(datos, open(salida, "w", encoding="utf-8"), ensure_ascii=False)
            time.sleep(2.2)
    print(len(datos), "capítulos")


if __name__ == "__main__":
    main(sys.argv[1])
