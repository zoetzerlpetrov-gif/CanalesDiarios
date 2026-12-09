"""Guion de @cadadiaunlibro: un libro por día, con un resumen propio (sin revelar el final), tres ideas y su ficha.

Los resúmenes están escritos a mano en catalogos/libro.json y se aprueban en la Mesa de aprobación.
"""
from comun import aprobaciones, dia, leer_json, numeros_para_voz
from dibujos import GENERO, LIBRO, iconos, uno

CATALOGO = "catalogos/libro.json"
GANCHOS = ["Este libro en menos de un minuto", "Si solo vas a leer un resumen hoy, que sea este", "Un libro que vale la pena conocer"]


def disponibles(cat=None):
    cat = cat or leer_json(CATALOGO)
    dec = aprobaciones("libro")
    vivos = [b for b in cat["libros"] if dec.get(b["id"]) != "rechazado"]
    return [b for b in vivos if dec.get(b["id"]) == "aprobado"] + [b for b in vivos if dec.get(b["id"]) != "aprobado"]


def dibujos_ideas(ideas):
    """Un boceto distinto por idea: el que sugiera su texto o, si no hay, uno genérico que no se repita."""
    salida = []
    for i in ideas:
        opciones = iconos(i, LIBRO, 6) + ["bulb", "star", "feather", "heart", "compass"]
        salida.append(next(x for x in opciones if x not in salida))
    return salida


def fecha_de(b):
    return b.get("fecha") or str(b["anio"]), b.get("fecha_voz") or numeros_para_voz(str(b["anio"]))


def guion(fecha, b):
    d = dia(fecha)
    f_txt, f_voz = fecha_de(b)
    gancho = GANCHOS[d.toordinal() % len(GANCHOS)]
    de = "de autor anónimo" if b["autor"] == "Anónimo" else f"de {b['autor']}"
    hallados = iconos(b["resumen"], LIBRO, 6)
    portada = hallados[:3]
    if len(portada) < 3:
        portada += [i for i in [uno(b["genero"], GENERO, "book"), "books", "feather"] if i not in portada][:3 - len(portada)]
    resumen = hallados[3:6] or portada
    escenas = [
        {"tipo": "portada", "etiqueta": "Libro del día", "titulo": b["titulo"], "sub": f"{b['autor']} · {f_txt}", "dibujos": portada,
         "voz": numeros_para_voz(f"{gancho}: ‖ {b['titulo']}, {de}.")},
        {"tipo": "texto", "etiqueta": "De qué trata", "texto": b["resumen"], "dibujos": resumen, "voz": numeros_para_voz(b["resumen"]), "respiro": 0.8},
        {"tipo": "lista", "titulo": "3 ideas para llevarte", "items": b["ideas"], "dibujos": dibujos_ideas(b["ideas"]),
         "voz": numeros_para_voz("Tres ideas para llevarte: ‖ " + " ‖ ".join(b["ideas"])), "respiro": 0.8},
        {"tipo": "ficha", "titulo": "Ficha", "datos": [["Autor", b["autor"]], ["Publicado", f_txt], ["País", b["pais"]], ["Género", b["genero"]]],
         "voz": (f"Es de {f_voz}." if b.get("fecha_voz") else f"Se publicó en {f_voz}.") + (f" Origen: {b['pais']}." if b["pais"] else "")},
        {"tipo": "cierre", "titulo": b["pregunta"], "cta": ["💬 Respóndenos", "🔔 Un libro diario"],
         "voz": numeros_para_voz(f"{b['pregunta']} ‖ Déjalo en los comentarios. Mañana, otro libro."), "respiro": 1.2},
    ]
    titulo = f"{b['titulo']} ({b['autor']}) · resumen en 1 minuto 📚 #Shorts"
    if len(titulo) > 100:
        titulo = f"{b['titulo']} · resumen en 1 minuto 📚 #Shorts"
    descripcion = (f"📚 {b['titulo']} — {b['autor']} ({f_txt}, {b['pais']})\nGénero: {b['genero']}\n\nDe qué trata: {b['resumen']}\n\n"
                   "Tres ideas para llevarte:\n" + "\n".join(f"• {i}" for i in b["ideas"]) +
                   f"\n\n💬 {b['pregunta']}\n\nResumen escrito por el canal, sin revelar el final. Voz sintética.\n\n#Libros #Lectura #ResumenDeLibros #Shorts")
    return {"fecha": d.isoformat(), "canal": "libro", "id": b["id"], "titulo": titulo[:100], "descripcion": descripcion[:4900], "escenas": escenas}
