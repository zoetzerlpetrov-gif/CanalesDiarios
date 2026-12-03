#!/usr/bin/env python3
"""Arma el datos.json de la página «Mesa de aprobación»: un objeto JSON por línea.

Uso: python3 herramientas/datos_aprobacion.py SALIDA/datos.json
Campos cortos para que el archivo pese poco: g grupo, t texto, q quién, d de dónde, c contexto, a aplicación,
s fuente, o enlace de origen, tm tema.
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import comun  # noqa: E402
import reloj  # noqa: E402


def main(salida):
    filas = []
    manual = comun.leer_json("catalogos/sabiduria.json")["entradas"]
    auto = comun.leer_json("catalogos/sabiduria_auto.json")["entradas"]
    for grupo, entradas in (("m", manual), ("v", [e for e in auto if e["tipo"] == "versiculo"]), ("f", [e for e in auto if e["tipo"] == "frase"])):
        for e in entradas:
            filas.append({"g": grupo, "id": e["id"], "t": e["texto"], "q": e.get("ref") or e.get("autor"),
                          "d": e.get("de_donde") or e.get("rol") or ("Reina-Valera 1909" if e["tipo"] == "versiculo" else ""),
                          "c": e["contexto"], "a": e["aplicacion"], "s": e.get("fuente", ""), "o": e.get("origen", ""), "tm": e.get("tema", "")})
    for b in comun.leer_json("catalogos/libro.json")["libros"]:
        filas.append({"g": "lb", "id": b["id"], "t": b["resumen"], "q": f"{b['titulo']} · {b['autor']}",
                      "d": f"{b.get('fecha') or b['anio']} · {b['pais']} · {b['genero']}", "c": " / ".join(b["ideas"]), "a": b["pregunta"]})
    r = comun.leer_json(reloj.CATALOGO)
    for a in r["afirmaciones"]:
        filas.append({"g": "ha", "id": reloj.id_texto("afirmacion", a), "t": a})
    for enf in r["enfoques"]:
        for a in enf["acciones"]:
            filas.append({"g": "hc", "id": reloj.id_texto("accion", a), "t": a[:1].upper() + a[1:], "d": f"Enfoque: {enf['nombre']}"})
    for n, v in r["numeros"].items():
        filas.append({"g": "hn", "id": f"num-{n}", "t": f"El {n} se asocia con {v['tema']}", "c": v["detalle"], "a": r["consejos"][n]})
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    with open(salida, "w", encoding="utf-8") as f:
        for x in filas:
            f.write(json.dumps({k: v for k, v in x.items() if v}, ensure_ascii=False) + "\n")
    print(len(filas), "elementos")


if __name__ == "__main__":
    main(sys.argv[1])
