#!/usr/bin/env python3
"""Saca frases con fuente del volcado de Wikiquote en español (CC BY-SA 4.0).

Solo toma: páginas de autor, la sección «Citas» (no «Atribuidas», «Dudosas», «Citas sobre…»),
viñetas entre comillas «» que traen <ref> y autores fallecidos antes de AÑO_LIMITE.
Uso: python3 herramientas/extraer_wikiquote.py eswikiquote-latest-pages-articles.xml salida.json
"""
import json
import re
import sys
import xml.etree.ElementTree as ET

AÑO_LIMITE = 1926          # autores con 100 años o más de fallecidos (plazo de la ley mexicana)
MIN, MAX = 30, 170         # caracteres: cabe en pantalla y se lee en ~12 s
EXCLUIR_SECC = re.compile(r"atribuid|dudos|err[oó]ne|sobre|v[eé]ase|referencia|bibliograf|enlaces|obras|citas de (sus )?personajes", re.I)
PALABRAS_FUERA = re.compile(r"\b(mujer(es)?|fea|negr[oa]s?|jud[ií]os?|moros?|indios?|esclav|suicid|mat(ar|a) a|sexo|puta|dios(es)? (castiga|odia))\b", re.I)


def plantillas(t):
    t = re.sub(r"\{\{\s*versalita\s*\|([^}|]*)\}\}", r"\1", t, flags=re.I)
    t = re.sub(r"\{\{\s*cita[^}]*?t[ií]tulo\s*=\s*([^|}]*)[^}]*\}\}", r"\1", t, flags=re.I)
    return t


def limpiar(t):
    t = plantillas(t)
    t = re.sub(r"<ref[^>]*/>", "", t)
    t = re.sub(r"<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"<br\s*/?>.*", "", t)                         # lo que sigue suele ser el original latino
    t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)   # [[enlace|texto]] → texto
    t = re.sub(r"\{\{[^}]*\}\}", "", t)
    t = re.sub(r"'{2,}", "", t)
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", t).strip()


def muerte(txt):
    """Año de fallecimiento de la primera línea: «(Corduba, 4 a. C. – Roma, 65 d. C.)»."""
    m = re.search(r"\(([^()]*?)[–-]\s*([^()]*?)\)", txt[:800])
    if not m:
        return None
    lado = m.group(2)
    a = re.findall(r"(\d{1,4})\s*(a\.\s*C\.|d\.\s*C\.)?", lado)
    if not a:
        return None
    n, era = a[-1]
    return -int(n) if era and era.startswith("a") else int(n)


def biografia(txt):
    """Primera oración de la entrada: «Séneca fue un filósofo estoico…» (sin el paréntesis de fechas)."""
    for linea in txt.splitlines():
        if linea.startswith("'''") or linea.startswith("[[w:"):
            b = limpiar(linea)
            b = re.sub(r"\s*\([^()]*\)", "", b, count=1).strip()
            m = re.match(r"(.+?\.)(\s|$)", b)
            return (m.group(1) if m else b)[:220]
    return ""


def nombre_corto(titulo):
    return re.sub(r"\s*\(.*\)$", "", titulo)


def main(xml, salida):
    ns = None
    frases, autores, bios = [], 0, {}
    for _, el in ET.iterparse(xml):
        if not el.tag.endswith("page"):
            continue
        ns = ns or el.tag[: el.tag.index("}") + 1]
        titulo = el.findtext(f"{ns}title") or ""
        texto = el.findtext(f".//{ns}text") or ""
        espacio = el.findtext(f"{ns}ns")
        el.clear()
        if espacio != "0" or "{{Ficha de autor" not in texto:
            continue
        año = muerte(texto)
        if año is None or año >= AÑO_LIMITE:
            continue
        autores += 1
        bios[nombre_corto(titulo)] = {"bio": biografia(texto), "murio": año}
        seccion, nivel_citas = "", False
        for linea in texto.splitlines():
            h = re.match(r"^(=+)\s*(.*?)\s*=+\s*$", linea)
            if h:
                nivel, nombre = len(h.group(1)), h.group(2)
                if nivel == 2:
                    nivel_citas = nombre.lower().startswith("citas") and not EXCLUIR_SECC.search(nombre)
                    seccion = nombre
                elif EXCLUIR_SECC.search(nombre):
                    nivel_citas = False
                continue
            if not nivel_citas or not linea.startswith("* ") or "<ref" not in linea:
                continue
            m = re.match(r"^\*\s*«(.+?)»", linea)
            if not m:
                continue
            refs = re.findall(r"<ref[^>]*>(.*?)</ref>", linea, flags=re.S)
            fuente = limpiar(refs[0]) if refs else ""
            cita = limpiar(m.group(1))
            if not (MIN <= len(cita) <= MAX) or PALABRAS_FUERA.search(cita) or not fuente:
                continue
            fuente = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", fuente).strip(" .")
            frases.append({"autor": nombre_corto(titulo), "murio": año, "texto": cita.rstrip(" ."), "fuente": fuente[:200],
                           "origen": f"https://es.wikiquote.org/wiki/{titulo.replace(' ', '_')}"})
    with open(salida, "w", encoding="utf-8") as f:
        json.dump({"autores": bios, "frases": frases}, f, ensure_ascii=False, indent=0)
    print(f"{autores} autores, {len(frases)} frases")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
