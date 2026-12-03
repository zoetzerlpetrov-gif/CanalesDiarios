#!/usr/bin/env python3
"""Arma catalogos/trivia.json: preguntas de cultura general con 3 opciones para Adivina Adivinador.

Uso: python3 herramientas/construir_trivia.py trivia.json peliculas.json
Fuentes: Wikidata (CC0) y catalogos/trivia_manual.json. Las opciones falsas salen del mismo tipo de dato
(otras capitales, otros pintores...) y nunca son también correctas. Todo es determinista: el mismo insumo da el mismo catálogo.
"""
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from construir_adivina import limpio, revela  # noqa: E402

CONTINENTES_OK = {"América del Norte", "América del Sur", "Europa", "Asia", "África", "Oceanía"}
DEPORTES_OK = {"fútbol", "baloncesto", "tenis", "béisbol", "boxeo", "atletismo", "natación", "ciclismo", "golf",
               "fútbol americano", "Fórmula 1", "ajedrez", "voleibol", "hockey sobre hielo", "gimnasia artística",
               "lucha libre profesional", "artes marciales mixtas", "automovilismo", "rugby", "críquet", "esquí alpino", "patinaje artístico sobre hielo"}
LETRAS = {"a": "a", "b": "be", "c": "ce", "d": "de", "e": "e", "f": "efe", "g": "ge", "h": "hache", "i": "i", "j": "jota", "k": "ka",
          "l": "ele", "m": "eme", "n": "ene", "o": "o", "p": "pe", "q": "cu", "r": "erre", "s": "ese", "t": "te", "u": "u",
          "v": "uve", "w": "doble uve", "x": "equis", "y": "ye", "z": "zeta"}


def h(*partes):
    return int(hashlib.sha1("|".join(map(str, partes)).encode()).hexdigest(), 16)


def deletreo(sim):
    return ", ".join(LETRAS[c.lower()] for c in sim)


def falsas(clave, correcta, pool, prohibidas=(), n=2):
    """Dos opciones falsas del pool (lista ordenada por fama), cerca de la fama de la correcta y elegidas por hash."""
    malas = {x.lower() for x in prohibidas} | {correcta.lower()}
    cand = [x for x in pool if x.lower() not in malas and not (set(x.lower().split()) & set(correcta.lower().split()) and len(x.split()) == 1 == len(correcta.split()))]
    if len(cand) < n:
        return None
    i = pool.index(correcta) if correcta in pool else 0
    cand.sort(key=lambda x: abs((pool.index(x) if x in pool else 0) - i))
    vecinas = cand[:max(n * 6, 12)]
    elegidas = []
    for k in sorted(range(len(vecinas)), key=lambda k: h(clave, vecinas[k])):
        if vecinas[k] not in elegidas:
            elegidas.append(vecinas[k])
        if len(elegidas) == n:
            break
    return elegidas


COMPLETAR = {"Lilly Wachowski": "Lana y Lilly Wachowski", "Lana Wachowski": "Lana y Lilly Wachowski"}


def may(x):
    return x[:1].upper() + x[1:] if x else x


def pregunta(tema, texto, correcta, malas, links, voz=None, voz_opciones=None):
    if not malas or len({correcta, *malas}) < 3:
        return None
    voz_opciones = {may(k): v for k, v in voz_opciones.items()} if voz_opciones else None
    correcta, malas = may(correcta), [may(m) for m in malas]
    if len({correcta.lower(), *(m.lower() for m in malas)}) < 3:
        return None
    ops = sorted([correcta, *malas], key=lambda x: h(texto, x))
    q = {"id": "t-" + hashlib.sha1(texto.encode()).hexdigest()[:9], "tema": tema, "pregunta": texto, "correcta": correcta,
         "opciones": ops, "links": links}
    if voz:
        q["voz"] = voz
    if voz_opciones:
        q["voz_opciones"] = [voz_opciones.get(o, o) for o in ops]
    return q


def agrupa(filas, *campos):
    g = {}
    for f in filas:
        x = g.setdefault(f["x"], {"x": f["x"], "nombre": f["xl"], "links": int(f["links"]), **{c: set() for c in campos}})
        for c in campos:
            if f.get(c):
                x[c].add(f[c])
    return sorted(g.values(), key=lambda x: -x["links"])


def de_paises(filas):
    ps = [p for p in agrupa(filas, "capl", "monl", "contl") if p["links"] >= 120]
    cont_de = {p["nombre"]: next(iter(p["contl"])) for p in ps if len(p["contl"]) == 1}
    caps = [next(iter(p["capl"])) for p in ps if len(p["capl"]) == 1]
    monedas = [m for m in dict.fromkeys(next(iter(p["monl"])) for p in ps if len(p["monl"]) == 1) if len(m.split()) > 1]
    nombres = [p["nombre"] for p in ps]
    salida = []
    for p in ps:
        mismo = lambda lista, f: [x for x in lista if cont_de.get(f(x)) == cont_de.get(p["nombre"])] or lista  # noqa: E731
        if len(p["capl"]) == 1:
            cap = next(iter(p["capl"]))
            if not revela(cap, p["nombre"]):
                cap_pais = {next(iter(q["capl"])): q["nombre"] for q in ps if len(q["capl"]) == 1}
                pool = mismo(caps, lambda c: cap_pais.get(c))
                salida.append(pregunta("Capitales", f"¿Cuál es la capital de {p['nombre']}?", cap, falsas(p["x"] + "c", cap, pool), p["links"]))
                pool = mismo(nombres, lambda n: n)
                salida.append(pregunta("Capitales", f"{cap} es la capital de… ¿qué país?", p["nombre"], falsas(p["x"] + "r", p["nombre"], pool), p["links"] - 40))
        if len(p["monl"]) == 1:
            mon = next(iter(p["monl"]))
            if not revela(p["nombre"], mon) and mon.lower() != "euro" and len(mon.split()) > 1:
                salida.append(pregunta("Monedas", f"¿Cuál es la moneda oficial de {p['nombre']}?", mon,
                                       falsas(p["x"] + "m", mon, [m for m in monedas if not revela(p["nombre"], m)]), p["links"] - 60))
        if len(p["contl"]) == 1 and next(iter(p["contl"])) in CONTINENTES_OK and p["links"] < 200:
            c = next(iter(p["contl"]))
            salida.append(pregunta("Geografía", f"¿En qué continente está {p['nombre']}?", c, falsas(p["x"] + "k", c, sorted(CONTINENTES_OK)), p["links"] - 80))
    return salida, nombres, cont_de


CAPITAL_CORTA = {"Xalapa-Enríquez": "Xalapa", "Toluca de Lerdo": "Toluca", "Chilpancingo de los Bravo": "Chilpancingo",
                 "Tuxtla Gutiérrez": "Tuxtla Gutiérrez", "Heroica Puebla de Zaragoza": "Puebla", "Santiago de Querétaro": "Querétaro",
                 "Oaxaca de Juárez": "Oaxaca", "Victoria de Durango": "Durango", "Ciudad Victoria": "Ciudad Victoria"}


def de_estados(filas):
    es = agrupa(filas, "capl")
    for e in es:
        e["nombre"] = re.sub(r"^Estado de (?!México)", "", e["nombre"])
        e["capl"] = {CAPITAL_CORTA.get(c, c) for c in e["capl"]}
    caps = [next(iter(e["capl"])) for e in es if len(e["capl"]) == 1]
    nombres = [e["nombre"] for e in es]
    salida = []
    for e in es:
        if len(e["capl"]) != 1:
            continue
        cap = next(iter(e["capl"]))
        if revela(cap, e["nombre"]):
            continue
        salida.append(pregunta("México", f"¿Cuál es la capital del estado de {e['nombre']}?", cap, falsas(e["x"], cap, caps), 300))
        salida.append(pregunta("México", f"{cap} es la capital de… ¿qué estado de México?", e["nombre"], falsas(e["x"] + "r", e["nombre"], nombres), 250))
    return salida


def de_elementos(filas):
    els = sorted({f["x"]: f for f in filas}.values(), key=lambda f: -int(f["links"]))[:60]
    sims = [f["sim"] for f in els]
    nombres = [f["xl"] for f in els]
    salida = []
    for f in els:
        n, s, links = f["xl"], f["sim"], int(f["links"])
        mismas = [x for x in sims if x[0] == s[0]] + sims
        m = falsas(f["x"], s, list(dict.fromkeys(mismas)))
        if m:
            salida.append(pregunta("Ciencia", f"¿Cuál es el símbolo químico del elemento «{n}»?", s, m, links - 100,
                                   voz=f"¿Cuál es el símbolo químico del elemento {n}?", voz_opciones={x: deletreo(x) for x in [s, *m]}))
        salida.append(pregunta("Ciencia", f"¿Qué elemento químico tiene el símbolo {s}?", n, falsas(f["x"] + "r", n, nombres), links - 120,
                               voz=f"¿Qué elemento químico tiene el símbolo {deletreo(s)}?"))
    return salida


def de_obras(filas, tema, plantilla, minimo):
    obras = [o for o in agrupa(filas, "al") if len(o["al"]) == 1 and o["links"] >= minimo]
    fama = defaultdict(int)
    for f in filas:
        fama[f["al"]] = max(fama[f["al"]], int(f.get("alinks", 0)))
    autores = sorted({next(iter(o["al"])) for o in obras}, key=lambda a: -fama[a])
    salida = []
    for o in obras:
        t, a = limpio(o["nombre"]), next(iter(o["al"]))
        if revela(t, a) or revela(a, t) or re.match(r"^Q\d+$", t):
            continue
        salida.append(pregunta(tema, plantilla.format(t=t), a, falsas(o["x"], a, autores), o["links"]))
    return salida


ISLAS = set()  # se llena en de_lugares: islas fuera (territorios como Guam confunden «país»)


def de_lugares(filas, paises, cont_de):
    # Islas, cordilleras, desiertos, ríos y lagos fuera: suelen cruzar fronteras aunque Wikidata anote un solo país
    # («Cordillera del Cáucaso» → Rusia) o ser territorios (Guam).
    ISLAS.update(f["x"] for f in filas if f.get("c") in {"Q23442", "Q46831", "Q8514", "Q4022", "Q23397"})
    ls = [x for x in agrupa(filas, "pl") if len(x["pl"]) == 1]
    salida = []
    for x in ls:
        p = next(iter(x["pl"]))
        t = may(limpio(x["nombre"]))
        if re.search(r"concentración|exterminio|masacre|genocidio|memorial", t, re.I):  # no van en un juego
            continue
        if x["x"] in ISLAS or p not in paises or revela(t, p) or revela(p, t):
            continue
        pool = [n for n in paises if cont_de.get(n) == cont_de.get(p)] or paises
        salida.append(pregunta("Lugares del mundo", f"¿En qué país se encuentra «{t}»?", p, falsas(x["x"], p, pool), x["links"]))
    return salida


def de_personas(filas, paises, cont_de):
    ps = agrupa(filas, "pl", "dl", "nac")
    salida = []
    deportes = [d for d in sorted(DEPORTES_OK)]
    for x in ps:
        nombre = x["nombre"]
        if re.match(r"^Q\d+$", nombre):
            continue
        nac = min((int(n) for n in x["nac"] if str(n).lstrip("-").isdigit()), default=None)
        if len(x["pl"]) == 1 and x["links"] >= 110 and nac and nac >= 1800:
            p = next(iter(x["pl"]))
            if p in paises and not revela(nombre, p):
                pool = [n for n in paises if cont_de.get(n) == cont_de.get(p)] or paises
                salida.append(pregunta("Personajes", f"{nombre}: ¿de qué país es?", p, falsas(x["x"], p, pool), x["links"]))
        if len(x["dl"]) == 1 and next(iter(x["dl"])) in DEPORTES_OK:
            d = next(iter(x["dl"]))
            salida.append(pregunta("Deportes", f"¿Qué deporte practica o practicó {nombre}?", d, falsas(x["x"] + "d", d, deportes), x["links"]))
    return salida


def de_peliculas(datos):
    pelis = [p for p in datos if p["links"] >= 40 and p.get("director") and len(p["director"]) <= 2]
    for p in pelis:
        p["director"] = list(dict.fromkeys(COMPLETAR.get(d, d) for d in p["director"]))
    directores = list(dict.fromkeys(" y ".join(p["director"]) for p in pelis))
    salida = []
    for p in pelis:
        t, d = limpio(p["titulo"]), " y ".join(p["director"])
        if revela(t, d) or re.match(r"^Q\d+$", t) or "Hermanas" in d or re.search(r"\d[^\W\d_]|[^\W\d_]\d", t):
            continue
        salida.append(pregunta("Cine", f"¿Quién dirigió la película «{t}»?", d, falsas("p" + p["id"], d, [x for x in directores if x.count(" y ") == d.count(" y ")]), p["links"]))
    return salida


def de_canciones(datos):
    cs = [c for c in datos if c["links"] >= 18 and c.get("interprete") and len(c["interprete"]) <= 2]
    artistas = list(dict.fromkeys(" y ".join(c["interprete"]) for c in cs))
    salida = []
    for c in cs:
        t, a = limpio(c["titulo"]), " y ".join(c["interprete"])
        if revela(t, a) or re.match(r"^Q\d+$", t):
            continue
        salida.append(pregunta("Música", f"¿Quién canta «{t}»?", a, falsas("c" + c["id"], a, [x for x in artistas if x.count(" y ") == a.count(" y ")]), c["links"] * 3))
    return salida


def de_manual():
    datos = json.load(open(os.path.join(RAIZ, "catalogos", "trivia_manual.json"), encoding="utf-8"))
    return [pregunta(t, p, c, [f1, f2], 400) for p, c, f1, f2, t in datos["preguntas"]]


def intercalar(preguntas):
    """Orden de salida: cada tema avanza a su propio ritmo (proporcional a su tamaño) y dentro del tema van primero las más conocidas."""
    por_tema = defaultdict(list)
    for q in preguntas:
        por_tema[q["tema"]].append(q)
    total = len(preguntas)
    marcas = []
    for tema, qs in por_tema.items():
        qs.sort(key=lambda q: (-q["links"], q["id"]))
        paso = total / len(qs)
        marcas += [((k + 0.5) * paso + (h(tema) % 1000) / 1000, q) for k, q in enumerate(qs)]
    return [q for _, q in sorted(marcas, key=lambda m: (m[0], m[1]["id"]))]


def main(trivia_json, p_json):
    raw = json.load(open(trivia_json, encoding="utf-8"))
    qs, paises, cont_de = de_paises(raw["paises"])
    if "estados_mx" in raw:
        qs += de_estados(raw["estados_mx"])
    if "elementos" in raw:
        qs += de_elementos(raw["elementos"])
    if "pinturas" in raw:
        qs += de_obras(raw["pinturas"], "Arte", "¿Quién pintó «{t}»?", 30)
    if "libros" in raw:
        qs += de_obras(raw["libros"], "Literatura", "¿Quién escribió «{t}»?", 55)
    if "lugares" in raw:
        qs += de_lugares(raw["lugares"], paises, cont_de)
    from descargar_trivia import OFICIOS
    filas = []
    for oc, dep in OFICIOS.items():
        for f in raw.get("personas_" + oc, []):
            filas.append({**f, "dl": dep} if dep else f)
    if filas:
        qs += de_personas(filas, paises, cont_de)
    qs += de_peliculas(json.load(open(p_json, encoding="utf-8")))
    # Canciones fuera: en Wikidata el intérprete a menudo es una versión o un invitado («God Save the King» → Sarah Brightman).
    qs += de_manual()
    vistos, unicas = set(), []
    for q in qs:
        if q and q["id"] not in vistos and all(str(o).strip() for o in q["opciones"]):
            vistos.add(q["id"])
            unicas.append(q)
    orden = intercalar(unicas)
    json.dump({"_nota": "Generado con herramientas/construir_trivia.py (Wikidata CC0 + trivia_manual.json); no editar a mano.",
               "preguntas": orden}, open(os.path.join(RAIZ, "catalogos", "trivia.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    temas = defaultdict(int)
    for q in orden:
        temas[q["tema"]] += 1
    print(len(orden), "preguntas ·", dict(sorted(temas.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main(*sys.argv[1:3])
