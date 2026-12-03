#!/usr/bin/env python3
"""Arma catalogos/sabiduria_auto.json: miles de versículos (RV1909) y frases con fuente (Wikiquote) listos para aprobar.

Uso: python3 herramientas/construir_sabiduria.py rv1909.json frases.json
  rv1909.json  → salida de herramientas/descargar_rv1909.py
  frases.json  → salida de herramientas/extraer_wikiquote.py
Cada entrada lleva ya su contexto y su aplicación para que la página de aprobación muestre lo mismo que saldrá en el video.
"""
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMAS = json.load(open(os.path.join(RAIZ, "catalogos", "sabiduria_temas.json"), encoding="utf-8"))
POR_AUTOR = 8                       # máximo de frases por autor, para que haya variedad

INICIOS_FUERA = re.compile(r"^(Y|E|Mas|Pero|Porque|Pues|Entonces|Así|Por tanto|Por lo cual|Por cuanto|Para que|Que|Como|Cuando|De manera|Ni|O|Sino|Este|Esto|Estos|Estas|Esta|Aquel|Aquellos|El cual|La cual|Los cuales|Las cuales|Lo cual|Antes|Después|Luego|También|Aun|Empero|Asimismo|Ellos|Él|Ella|Le|Les|Lo|Los|Las|Al Músico|Salmo|Masquil|Michtam|Oración|Cántico|Alelu)\b")
TEMAS_FUERA = re.compile(r"enemig|espada|sangre|degoll|matar|maldi|ramera|adúlter|fornic|sodom|extraña|rencillos|contencios|esclav|azote|vara|ídolo|gentil|incircunciso|holocausto|sacrific|carnero|becerro|leproso|Babilonia|Egipto|Moab|Edom|Asiria|filisteo|cananeo|vientre|ramer", re.I)
FUENTES_FUERA = re.compile(r"menciones en glibros|^\W*$|^\(?\d{4}\)?$", re.I)


def h(s):
    return int(hashlib.sha1(s.encode()).hexdigest(), 16)


def tema_de(texto):
    t = texto.lower()
    for tm in TEMAS["temas"]:
        if re.search(rf"\b({tm['claves']})\b", t):
            return tm
    return None


def contexto_y_aplicacion(id_, texto):
    tm = tema_de(texto)
    base = tm or TEMAS["general"]
    apl = base["aplicaciones"][h(id_) % len(base["aplicaciones"])]
    ctx = base["contexto"] if tm else base["contextos"][h(id_ + "c") % len(base["contextos"])]
    return (tm["id"] if tm else "general"), ctx, apl


def modernizar(t):
    t = re.sub(r"\s*Selah\.?\s*", " ", t)
    t = re.sub(r"\bá\b", "a", t)
    t = re.sub(r"\bé\b", "e", t)
    t = re.sub(r"\bó\b", "o", t)
    for viejo, nuevo in (("fué", "fue"), ("Fué", "Fue"), ("dió", "dio"), ("vió", "vio"), ("fuí", "fui"), ("dí ", "di "), ("Dió", "Dio")):
        t = t.replace(viejo, nuevo)
    t = re.sub(r"^([A-ZÁÉÍÓÚÑ]{2,})", lambda m: m.group(1).capitalize(), t)
    return re.sub(r"\s+", " ", t).strip()


def versiculos(rv):
    por_libro = defaultdict(list)
    for clave, vs in rv.items():
        libro = clave.split("/")[0]
        if libro not in TEMAS["libros"]:
            continue
        nombre, ctx_libro = TEMAS["libros"][libro]
        for v in vs:
            t = modernizar(v["text"])
            if not (40 <= len(t) <= 200) or t[-1] not in ".!?" or INICIOS_FUERA.match(t) or TEMAS_FUERA.search(t):
                continue
            if t.count(":") + t.count(";") > 3:
                continue
            ref = f"{v['book']} {v['chapter']}:{v['verse']}"
            id_ = f"{libro.lower()}-{v['chapter']}-{v['verse']}"
            tema, ctx, apl = contexto_y_aplicacion(id_, t)
            por_libro[libro].append({"id": id_, "tipo": "versiculo", "ref": ref, "texto": t, "de_donde": f"{nombre} · Reina-Valera 1909",
                                     "contexto": f"{ctx_libro} {ctx}", "aplicacion": apl, "tema": tema})
    return por_libro


def frases(wq):
    por_autor = defaultdict(list)
    vistos = set()
    for f in wq["frases"]:
        clave = re.sub(r"\W+", "", f["texto"].lower())
        if clave in vistos or FUENTES_FUERA.search(f["fuente"].strip()):
            continue
        vistos.add(clave)
        bio = wq["autores"].get(f["autor"], {}).get("bio", "")
        m = re.search(r"\bfue (?:un |una |el |la )?(.+?)\.?$", bio)
        rol = (m.group(1)[:1].upper() + m.group(1)[1:]) if m else ""
        if len(rol) > 90:
            rol = rol[:rol.rfind(",", 0, 90)] if "," in rol[:90] else ""
        f = dict(f, texto=modernizar(f["texto"]))
        id_ = "wq-" + hashlib.sha1(f"{f['autor']}|{f['texto']}".encode()).hexdigest()[:8]
        tema, ctx, apl = contexto_y_aplicacion(id_, f["texto"])
        por_autor[f["autor"]].append({"id": id_, "tipo": "frase", "autor": f["autor"], "texto": f["texto"] + ".", "rol": rol,
                                      "fuente": f"{f['fuente']} (recogida en Wikiquote)", "origen": f["origen"],
                                      "contexto": ctx, "aplicacion": apl, "tema": tema})
    # las más cortas primero (se leen mejor en un Short) y un máximo por autor
    return {a: sorted(v, key=lambda e: (len(e["texto"]), e["id"]))[:POR_AUTOR] for a, v in por_autor.items()}


def intercalar(grupos):
    """Reparte para que no salgan seguidas dos entradas del mismo libro o autor."""
    listas = [sorted(v, key=lambda e: h(e["id"])) for _, v in sorted(grupos.items(), key=lambda kv: h(kv[0]))]
    salida, i = [], 0
    while any(listas):
        for l in listas:
            if len(l) > i:
                salida.append(l[i])
        i += 1
        if all(len(l) <= i for l in listas):
            break
    return salida


def main(rv_json, wq_json):
    rv = json.load(open(rv_json, encoding="utf-8"))
    wq = json.load(open(wq_json, encoding="utf-8"))
    vs = intercalar(versiculos(rv))
    fs = intercalar(frases(wq))
    salida = {"_nota": "Generado con herramientas/construir_sabiduria.py. No editar a mano: las decisiones van en catalogos/aprobaciones.json.",
              "licencias": {"versiculos": "Reina-Valera 1909, dominio público (bible-api.com).",
                            "frases": "Selección de es.wikiquote.org (CC BY-SA 4.0); autores fallecidos antes de 1926."},
              "entradas": vs + fs}
    with open(os.path.join(RAIZ, "catalogos", "sabiduria_auto.json"), "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=0)
    print(f"{len(vs)} versículos · {len(fs)} frases")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
