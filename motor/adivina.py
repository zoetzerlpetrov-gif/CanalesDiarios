"""Guion de @AdivinaAdivinadorMx. Se alternan dos juegos, un día cada uno:

- «pelicula»: adivina la película con tres pistas, de la más difícil a la más fácil (año, género, dirección, reparto).
- «cultura»: cuatro preguntas de cultura general de temas distintos, con 3 opciones y 5 segundos para contestar.

Datos de Wikidata (CC0) y preguntas escritas a mano. Nunca se muestra el póster ni se usa audio con derechos.
Las canciones no entran: en Wikidata el intérprete muchas veces es una versión o un invitado, y la pista saldría mal.
"""
import re
import unicodedata

from comun import aprobaciones, dia, leer_json, numeros_para_voz
from dibujos import de_tema

CATALOGO = "catalogos/adivina.json"
TRIVIA = "catalogos/trivia.json"
POR_VIDEO = 3


DIAS_SIN_REPETIR_TITULO = 30


def _norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


def titulos_de_pregunta(q):
    """Títulos entre comillas latinas en el texto de una pregunta: «Casablanca» → {"casablanca"}."""
    return {_norm(t) for t in re.findall(r"«([^»]+)»", q["pregunta"])}


def titulos_recientes(fecha, historial, dias=DIAS_SIN_REPETIR_TITULO, trivia=None, cat=None):
    """Películas que ya salieron (en el juego de película o mencionadas en la trivia) en los últimos `dias` días."""
    d = dia(fecha)
    trivia = trivia or leer_json(TRIVIA)
    cat = cat or leer_json(CATALOGO)
    por_q = {q["id"]: q for q in trivia["preguntas"]}
    por_e = {e["id"]: e for e in cat["entradas"]}
    vistos = set()
    for r in historial:
        try:
            antes = (d - dia(r["fecha"])).days
        except (KeyError, ValueError):
            continue
        if not 0 <= antes <= dias:
            continue
        i = r.get("id", "")
        if i.startswith("q|"):
            for qid in i[2:].split("+"):
                if qid in por_q:
                    vistos |= titulos_de_pregunta(por_q[qid])
        elif i in por_e:
            vistos.add(_norm(por_e[i]["titulo"]))
    return vistos


def tipo_del_dia(fecha):
    return "pelicula" if dia(fecha).toordinal() % 2 == 0 else "cultura"


def preguntas_vivas(cat=None):
    cat = cat or leer_json(TRIVIA)
    dec = aprobaciones("adivina")
    vivas = [q for q in cat["preguntas"] if dec.get(q["id"]) != "rechazado"]
    return [q for q in vivas if dec.get(q["id"]) == "aprobado"] + [q for q in vivas if dec.get(q["id"]) != "aprobado"]


def nombres_propios(q):
    """Palabras con mayúscula fuera del inicio: sirve para no poner dos preguntas sobre Turquía en el mismo video."""
    return set(re.findall(r"\b[A-ZÁÉÍÓÚÑ][\wáéíóúñ]{3,}", q["pregunta"])) - {"Cuál", "Quién", "Cuántos", "Cuántas", "Cuánto", "Cómo", "Dónde"}


def elegir_preguntas(usados, cat=None, n=POR_VIDEO, evitar=frozenset()):
    """Las n preguntas con menos salidas, en el orden del catálogo, sin repetir tema dentro del mismo video."""
    veces = {}
    for u in usados:
        if u.startswith("q|"):
            for i in u[2:].split("+"):
                veces[i] = veces.get(i, 0) + 1
    qs = preguntas_vivas(cat)
    elegidas, temas, nombres = [], set(), set()
    for ronda in range(0, max(veces.values(), default=0) + 2):
        for q in qs:
            if len(elegidas) == n:
                return elegidas
            propios = nombres_propios(q)
            if (veces.get(q["id"], 0) == ronda and q["tema"] not in temas and q not in elegidas and not propios & nombres
                    and not titulos_de_pregunta(q) & evitar):
                elegidas.append(q)
                temas.add(q["tema"])
                nombres |= propios
    return elegidas


def id_cultura(qs):
    return "q|" + "+".join(q["id"] for q in qs)


def guion_cultura(fecha, qs):
    d = dia(fecha)
    n = len(qs)
    escenas = [{"tipo": "portada", "etiqueta": "Cultura general", "titulo": "¿Cuánto sabes?", "sub": f"{n} preguntas · 5 segundos cada una",
                "voz": f"¿Cuánto sabes? {numeros_para_voz(str(n))} preguntas, cinco segundos cada una. ¡Cuenta tus aciertos!",
                "respiro": 0.4}]
    for k, q in enumerate(qs, 1):
        letras = "ABC"
        dichas = q.get("voz_opciones") or q["opciones"]
        ops_voz = " ".join(f"{letras[i]}: {numeros_para_voz(o)}." for i, o in enumerate(dichas))
        bien = q["opciones"].index(q["correcta"])
        escenas.append({"tipo": "pregunta", "etiqueta": f"Pregunta {k} de {n} · {q['tema']}", "numero": k, "total": n,
                        "texto": q["pregunta"], "opciones": q["opciones"], "cuenta": 5, "tras": 0.3, "dibujo": de_tema(q["tema"]),
                        "voz": f"Pregunta {numeros_para_voz(str(k))}. {numeros_para_voz(q.get('voz') or q['pregunta'])} ‖ {ops_voz}", "respiro": 5.3})
        escenas.append({"tipo": "respuesta", "etiqueta": "¡Respuesta!", "numero": k, "total": n, "texto": q["pregunta"],
                        "opciones": q["opciones"], "correcta": q["correcta"], "dibujo": de_tema(q["tema"]),
                        "voz": f"¡Es la {letras[bien]}! {numeros_para_voz(dichas[bien])}.", "respiro": 0.7})
    escenas.append({"tipo": "cierre", "titulo": f"¿Cuántas acertaste de {n}?", "cta": ["💬 Dinos tu marcador", "🔔 Un reto diario"],
                    "voz": "¿Cuántas acertaste? Déjalo en los comentarios.", "respiro": 1.0})
    temas = " · ".join(dict.fromkeys(q["tema"] for q in qs))
    titulo = f"¿Cuánto sabes? {n} preguntas de cultura general 🧠 #Shorts"
    descripcion = (f"{n} preguntas, 3 opciones y 5 segundos para cada una. ¿Cuántas acertaste?\nTemas: {temas}\n\n"
                   + "\n".join(f"{k}. {q['pregunta']} → {q['correcta']}" for k, q in enumerate(qs, 1))
                   + "\n\nDatos: Wikidata (CC0) y preguntas propias. Voz sintética.\n\n#Trivia #CulturaGeneral #Preguntas #Reto #Shorts")
    return {"fecha": d.isoformat(), "canal": "adivina", "id": id_cultura(qs), "titulo": titulo[:100], "descripcion": descripcion[:4900],
            "escenas": escenas}


def disponibles(tipo, cat=None):
    cat = cat or leer_json(CATALOGO)
    dec = aprobaciones("adivina")
    vivos = sorted((e for e in cat["entradas"] if e["tipo"] == tipo and dec.get(e["id"]) != "rechazado"), key=lambda e: -e["links"])
    return [e for e in vivos if dec.get(e["id"]) == "aprobado"] + [e for e in vivos if dec.get(e["id"]) != "aprobado"]


def _y(lista):
    lista = [x for x in lista if x]
    return " y ".join(lista) if len(lista) <= 2 else ", ".join(lista[:-1]) + " y " + lista[-1]


def pistas(e):
    año = str(e["anio"])
    if e["tipo"] == "pelicula":
        p1 = f"Se estrenó en {año}" + (f". Género: {e['genero'][0]}" if e["genero"] else "")
        p2 = "La dirigió " + _y(e["director"]) + (f". Es de {_y(e['pais'])}" if e["pais"] else "")
        p3 = "Actúan " + _y(e["reparto"][:3])
    else:
        p1 = f"Salió en {año}" + (f". Género: {e['genero'][0]}" if e["genero"] else "") + (f". Idioma: {e['idioma'][0]}" if e["idioma"] else "")
        p2 = f"Viene del álbum «{e['album'][0]}»" if e["album"] else ("Género: " + _y(e["genero"]) if len(e["genero"]) > 1 else f"Tiene más de {2026 - e['anio'] if e['anio'] < 2016 else 'unos cuantos'} años")
        p3 = "La canta " + _y(e["interprete"])
    return [p1, p2, p3]


def guion(fecha, e):
    d = dia(fecha)
    peli = e["tipo"] == "pelicula"
    cosa = "la película" if peli else "la canción"
    ps = pistas(e)
    escenas = [{"tipo": "portada", "etiqueta": "Adivina " + cosa, "titulo": f"¿Adivinas {cosa}?", "sub": "3 pistas · comenta antes de la respuesta",
                "voz": f"¿Adivinas {cosa}? Te doy tres pistas, de la más difícil a la más fácil. ‖ Escribe tu respuesta antes de que acabe el tiempo."}]
    for k, p in enumerate(ps, 1):
        ultima = k == 3
        escenas.append({"tipo": "pista", "etiqueta": f"Pista {k} de 3", "numero": k, "total": 3, "texto": p, "cuenta": 5 if ultima else 0,
                        "voz": numeros_para_voz(f"Pista {k}: {p}.") + (" ‖ Tienes cinco segundos." if ultima else ""),
                        "respiro": 5.0 if ultima else 1.4})
    datos = ([["Año", str(e["anio"])], ["Dirección", _y(e["director"])], ["Reparto", _y(e["reparto"][:2])]] if peli else
             [["Año", str(e["anio"])], ["Intérprete", _y(e["interprete"])], ["Álbum", e["album"][0] if e["album"] else ""]])
    escenas.append({"tipo": "revelacion", "etiqueta": "¡La respuesta!", "titulo": e["titulo"], "sub": "", "datos": [x for x in datos if x[1]],
                    "voz": numeros_para_voz(f"¡Es {e['titulo']}! ‖ De {e['anio']}."), "respiro": 1.0})
    escenas.append({"tipo": "cierre", "titulo": "¿Cuántas pistas necesitaste?", "cta": ["💬 Dinos en cuál le atinaste", "🔔 Suscríbete"],
                    "voz": "¿En qué pista le atinaste? Dinos en los comentarios. Mañana, otro reto.", "respiro": 1.2})
    titulo = (f"¿Adivinas esta película de {e['anio']}? 3 pistas 🎬 #Shorts" if peli
              else f"¿Adivinas esta canción de {e['anio']}? 3 pistas 🎵 #Shorts")
    descripcion = ("Tres pistas, de la más difícil a la más fácil. ¿En cuál le atinaste?\n\n"
                   + "\n".join(f"Pista {k}: {p}." for k, p in enumerate(ps, 1)) +
                   f"\n\nRespuesta: {e['titulo']} ({e['anio']}).\n\nDatos: Wikidata (CC0). Voz sintética.\n\n"
                   + ("#AdivinaLaPelícula #Cine #Trivia #Reto #Shorts" if peli else "#AdivinaLaCanción #Música #Trivia #Reto #Shorts"))
    return {"fecha": d.isoformat(), "canal": "adivina", "id": e["id"], "titulo": titulo[:100], "descripcion": descripcion[:4900], "escenas": escenas}
