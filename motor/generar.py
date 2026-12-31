#!/usr/bin/env python3
"""Genera el Short del día de un canal.

Uso:  python3 motor/generar.py CANAL SALIDA [--fecha AAAA-MM-DD] [--id ID] [--sin-video] [--forzar] [--solo-revisar]
  CANAL: sabiduria | reloj
  --id: forzar una entrada del catálogo (p. ej. «11:11» o «flp-4-13»).
  --forzar: genera aunque ya haya video de esa fecha en el historial.
Salida: SALIDA/short.mp4, miniatura.png, guion.json, descripcion.txt. Escribe «hay_video=1|0» en GITHUB_OUTPUT.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun  # noqa: E402
import adivina  # noqa: E402
import alchile  # noqa: E402
import delicias  # noqa: E402
import libro  # noqa: E402
import reloj  # noqa: E402
import sabiduria  # noqa: E402


def hoy_cdmx():
    return (datetime.now(timezone.utc) - timedelta(hours=6)).date().isoformat()  # Ciudad de México: UTC-6 todo el año


def armar_guion(clave, fecha, forzado=None):
    usados = [r["id"] for r in comun.leer_historial(clave) if r.get("video") or r.get("id")]
    if clave == "reloj":
        cat = comun.leer_json(reloj.CATALOGO)
        hora = forzado or reloj.elegir_hora(fecha, usados, cat, comun.siguiente)
        vuelta = usados.count(hora)
        g = reloj.guion(fecha, hora, vuelta, cat)
    elif clave == "sabiduria":
        cat = sabiduria.catalogo_completo()
        if forzado:
            e = next((x for x in cat["entradas"] if x["id"] == forzado), None)
            if not e:
                raise SystemExit(f"No existe la entrada «{forzado}» en el catálogo")
        else:
            e = sabiduria.elegir(fecha, usados, cat)
        g = sabiduria.guion(fecha, e)
    elif clave in ("alchile", "delicias"):
        mod = alchile if clave == "alchile" else delicias
        ids = mod.combinaciones()
        if forzado and forzado not in ids:
            raise SystemExit(f"No existe la receta «{forzado}»")
        g = mod.guion(fecha, forzado or comun.siguiente(ids, [u for u in usados if u in ids]))
    elif clave == "libro":
        libros = libro.disponibles()
        b = next((x for x in libros if x["id"] == forzado), None) if forzado else None
        if forzado and not b:
            raise SystemExit(f"No existe el libro «{forzado}»")
        if not b:
            ids = [x["id"] for x in libros]
            b = next(x for x in libros if x["id"] == comun.siguiente(ids, [u for u in usados if u in ids]))
        g = libro.guion(fecha, b)
    elif clave == "adivina" and (forzado or "").startswith("q|"):
        por_id = {q["id"]: q for q in adivina.preguntas_vivas()}
        faltan = [i for i in forzado[2:].split("+") if i not in por_id]
        if faltan:
            raise SystemExit(f"No existen las preguntas {faltan}")
        g = adivina.guion_cultura(fecha, [por_id[i] for i in forzado[2:].split("+")])
    elif clave == "adivina" and not forzado and adivina.tipo_del_dia(fecha) == "cultura":
        recientes = adivina.titulos_recientes(fecha, comun.leer_historial(clave))
        g = adivina.guion_cultura(fecha, adivina.elegir_preguntas(usados, evitar=recientes))
    elif clave == "adivina":
        if forzado:
            e = next((x for t in ("pelicula",) for x in adivina.disponibles(t) if x["id"] == forzado), None)
            if not e:
                raise SystemExit(f"No existe «{forzado}» en el catálogo de Adivina")
        else:
            lista = adivina.disponibles(adivina.tipo_del_dia(fecha))
            # Ninguna película que haya salido en los últimos 30 días (en el juego de película o en la trivia).
            recientes = adivina.titulos_recientes(fecha, comun.leer_historial(clave))
            lista = [x for x in lista if adivina._norm(x["titulo"]) not in recientes] or lista
            ids = [x["id"] for x in lista]
            e = next(x for x in lista if x["id"] == comun.siguiente(ids, [u for u in usados if u in ids]))
        g = adivina.guion(fecha, e)
    else:
        raise SystemExit(f"El canal «{clave}» todavía no tiene generador")
    return g


def salida_github(**kv):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            for k, v in kv.items():
                f.write(f"{k}={v}\n")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("canal")
    a.add_argument("salida")
    a.add_argument("--fecha", default=hoy_cdmx())
    a.add_argument("--id")
    a.add_argument("--sin-video", action="store_true")
    a.add_argument("--forzar", action="store_true")
    a.add_argument("--solo-revisar", action="store_true", help="solo dice si toca generar (seguir=1|0), sin hacer nada más")
    args = a.parse_args()
    c = comun.canal(args.canal)
    if args.solo_revisar:
        seguir = args.forzar or bool(args.id) or not comun.ya_hay_video(args.canal, args.fecha)
        print(f"{c['nombre']} {args.fecha}: {'toca generar' if seguir else 'ya hay video de hoy'}")
        salida_github(seguir=int(seguir))
        return
    if not args.forzar and not args.id and comun.ya_hay_video(args.canal, args.fecha):
        print(f"::notice::Ya hay video de {c['nombre']} del {args.fecha}: no se genera otro.")
        salida_github(hay_video=0)
        return
    os.makedirs(args.salida, exist_ok=True)
    g = armar_guion(args.canal, args.fecha, args.id)
    paleta = comun.paleta_del_dia(c, args.fecha)
    g["paleta"], g["variante"] = paleta["nombre"], comun.variante_del_dia(args.fecha)
    g["categoria"], g["hashtags"] = c.get("categoria", "22"), c.get("hashtags", [])
    if not args.sin_video:
        comun.armar_video(g, c, args.salida, paleta)
    with open(os.path.join(args.salida, "guion.json"), "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False, indent=1)
    with open(os.path.join(args.salida, "descripcion.txt"), "w", encoding="utf-8") as f:
        f.write(g["descripcion"])
    dur = sum(e.get("dur", 0) for e in g["escenas"])
    print(f"{c['nombre']}: «{g['titulo']}» · {g['id']} · paleta {paleta['nombre']} · variante {g['variante']} · {dur:.1f} s")
    salida_github(hay_video=0 if args.sin_video else 1, id=g["id"])


if __name__ == "__main__":
    main()
