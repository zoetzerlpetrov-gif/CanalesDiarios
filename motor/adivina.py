"""Guion de @AdivinaAdivinadorMx: adivina la película o la canción con tres pistas, de la más difícil a la más fácil.

Las pistas salen de datos de Wikidata (CC0): año, género, país, dirección, reparto, intérprete y álbum.
Un día película y otro canción. Nunca se muestra el póster ni se usa audio de la canción (derechos de autor).
"""
from comun import aprobaciones, dia, leer_json, numeros_para_voz

CATALOGO = "catalogos/adivina.json"


def tipo_del_dia(fecha):
    return "pelicula" if dia(fecha).toordinal() % 2 == 0 else "cancion"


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
                    "voz": f"¡Es {e['titulo']}! ‖ " + numeros_para_voz(f"De {e['anio']}."), "respiro": 1.0})
    escenas.append({"tipo": "cierre", "titulo": "¿Cuántas pistas necesitaste?", "cta": ["💬 Dinos en cuál le atinaste", "🔔 Suscríbete"],
                    "voz": "¿En qué pista le atinaste? Dinos en los comentarios. Mañana, otro reto.", "respiro": 1.2})
    titulo = (f"¿Adivinas esta película de {e['anio']}? 3 pistas 🎬 #Shorts" if peli
              else f"¿Adivinas esta canción de {e['anio']}? 3 pistas 🎵 #Shorts")
    descripcion = ("Tres pistas, de la más difícil a la más fácil. ¿En cuál le atinaste?\n\n"
                   + "\n".join(f"Pista {k}: {p}." for k, p in enumerate(ps, 1)) +
                   f"\n\nRespuesta: {e['titulo']} ({e['anio']}).\n\nDatos: Wikidata (CC0). Voz sintética.\n\n"
                   + ("#AdivinaLaPelícula #Cine #Trivia #Reto #Shorts" if peli else "#AdivinaLaCanción #Música #Trivia #Reto #Shorts"))
    return {"fecha": d.isoformat(), "canal": "adivina", "id": e["id"], "titulo": titulo[:100], "descripcion": descripcion[:4900], "escenas": escenas}
