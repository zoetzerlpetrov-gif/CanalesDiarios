#!/usr/bin/env python3
"""Descarga de Wikidata (CC0) los datos para las preguntas de cultura general de Adivina Adivinador.

Uso: python3 herramientas/descargar_trivia.py SALIDA.json
Hace pocas consultas grandes (Wikidata a veces limita a 1 por minuto) y guarda las filas tal cual.
Solo entran cosas conocidas: se usa el número de idiomas en Wikipedia (sitelinks) como medida aproximada.
"""
import json
import sys
import time

from descargar_wikidata import consulta, qid

ES = 'FILTER(LANG({v}) = "es")'


def lab(var, prop_var):
    return f"?{prop_var} rdfs:label ?{var}. " + ES.format(v="?" + var)


CONSULTAS = {
    "paises": f"""SELECT ?x ?xl ?links ?capl ?monl ?contl WHERE {{
        ?x wdt:P31 wd:Q3624078; wikibase:sitelinks ?links. FILTER NOT EXISTS {{ ?x wdt:P576 [] }}
        ?x rdfs:label ?xl. {ES.format(v='?xl')}
        OPTIONAL {{ ?x wdt:P36 ?cap. {lab('capl', 'cap')} }}
        OPTIONAL {{ ?x wdt:P38 ?mon. {lab('monl', 'mon')} }}
        OPTIONAL {{ ?x wdt:P30 ?cont. {lab('contl', 'cont')} }} }}""",
    "estados_mx": f"""SELECT ?x ?xl ?links ?capl WHERE {{
        ?x wdt:P31 wd:Q15149663; wikibase:sitelinks ?links; wdt:P36 ?cap.
        ?x rdfs:label ?xl. {ES.format(v='?xl')} {lab('capl', 'cap')} }}""",
    "elementos": f"""SELECT ?x ?xl ?links ?sim ?num WHERE {{
        ?x wdt:P31 wd:Q11344; wikibase:sitelinks ?links; wdt:P246 ?sim; wdt:P1086 ?num. FILTER(?num <= 92)
        ?x rdfs:label ?xl. {ES.format(v='?xl')} }}""",
    "pinturas": f"""SELECT ?x ?xl ?links ?al ?alinks WHERE {{
        ?x wdt:P31 wd:Q3305213; wikibase:sitelinks ?links. FILTER(?links >= 25) ?x wdt:P170 ?a.
        ?a wikibase:sitelinks ?alinks.
        ?x rdfs:label ?xl. {ES.format(v='?xl')} {lab('al', 'a')} }}""",
    "libros": f"""SELECT ?x ?xl ?links ?al ?alinks WHERE {{
        VALUES ?c {{ wd:Q7725634 wd:Q8261 }}
        ?x wdt:P31 ?c; wikibase:sitelinks ?links. FILTER(?links >= 35) ?x wdt:P50 ?a.
        ?a wikibase:sitelinks ?alinks.
        ?x rdfs:label ?xl. {ES.format(v='?xl')} {lab('al', 'a')} }}""",
    "lugares": f"""SELECT ?x ?xl ?links ?c ?pl ?plinks WHERE {{
        VALUES ?c {{ wd:Q8502 wd:Q4022 wd:Q23397 wd:Q570116 wd:Q4989906 wd:Q12518 wd:Q839954 wd:Q2977 wd:Q23413
                     wd:Q33506 wd:Q12280 wd:Q483110 wd:Q46831 wd:Q8514 wd:Q23442 wd:Q34038 wd:Q8072 wd:Q16560 wd:Q44539 wd:Q1107656 }}
        ?x wdt:P31 ?c; wikibase:sitelinks ?links. FILTER(?links >= 45) ?x wdt:P17 ?p. ?p wikibase:sitelinks ?plinks.
        ?x rdfs:label ?xl. {ES.format(v='?xl')} {lab('pl', 'p')} }}""",
}


# Personas por oficio (una consulta por oficio: buscar en todos los humanos a la vez excede el tiempo de Wikidata).
OFICIOS = {"Q937857": "fútbol", "Q10833314": "tenis", "Q3665646": "baloncesto", "Q11338576": "boxeo", "Q10841764": "Fórmula 1",
           "Q10871364": "béisbol", "Q11513337": "atletismo", "Q10843402": "natación", "Q2309784": "ciclismo",
           "Q177220": None, "Q33999": None, "Q1028181": None, "Q36180": None, "Q901": None, "Q36834": None, "Q82955": None}
for _oc, _dep in OFICIOS.items():
    _min = 60 if _dep else 110
    CONSULTAS["personas_" + _oc] = f"""SELECT ?x ?xl ?links ?nac ?pl WHERE {{
        ?x wdt:P106 wd:{_oc}; wikibase:sitelinks ?links. FILTER(?links >= {_min}) ?x wdt:P31 wd:Q5.
        OPTIONAL {{ ?x wdt:P569 ?n. BIND(YEAR(?n) AS ?nac) }}
        OPTIONAL {{ ?x wdt:P27 ?p. ?p wdt:P31 wd:Q3624078. {lab('pl', 'p')} }}
        ?x rdfs:label ?xl. {ES.format(v='?xl')} }}"""


def main(salida):
    datos = {}
    try:
        datos = json.load(open(salida, encoding="utf-8"))
    except (OSError, ValueError):
        pass
    for clave, sparql in CONSULTAS.items():
        if clave in datos:
            continue
        filas = consulta(sparql)
        datos[clave] = [{k: (qid(v["value"]) if v["type"] == "uri" else v["value"]) for k, v in f.items()} for f in filas]
        print(clave, len(datos[clave]), "filas", file=sys.stderr, flush=True)
        json.dump(datos, open(salida, "w", encoding="utf-8"), ensure_ascii=False)
        time.sleep(61)


if __name__ == "__main__":
    main(sys.argv[1])
