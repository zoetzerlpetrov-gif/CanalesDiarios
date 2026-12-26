"""Guion de @alchilenipica8288: una salsa mexicana por día.

Cada receta se arma con reglas fijas a partir de catalogos/alchile.json: uno o dos chiles × una base × un método
(cruda, tatemada, cocida o frita). No se usa IA para inventar ingredientes ni cantidades.
"""
import hashlib

from comun import aprobaciones, dia, leer_json, numeros_para_voz
from dibujos import COCINA, uno

CATALOGO = "catalogos/alchile.json"
PICOR = ["", "suave", "bajo", "medio", "alto", "muy alto"]


def _h(s):
    return int(hashlib.sha1(s.encode()).hexdigest(), 16)


def combinaciones(cat=None):
    """Todas las salsas válidas, en un orden fijo que alterna chiles, bases y métodos."""
    cat = cat or leer_json(CATALOGO)
    chiles = cat["chiles"]
    grupos = [[c] for c in chiles]
    for i, a in enumerate(chiles):        # parejas clásicas: dos chiles de la misma forma (secos con secos, frescos con frescos)
        for b in chiles[i + 1:]:
            if a["forma"] == b["forma"] and a["picor"] + b["picor"] <= 7:
                grupos.append([a, b])
    ids = []
    for g in grupos:
        forma = g[0]["forma"]
        for base in cat["bases"]:
            if forma not in base.get("formas", ["fresco", "seco"]):
                continue
            for m in base["metodos"]:
                if forma == "seco" and m in ("cruda", "picada") and base["id"] not in ("pina",):
                    continue                  # los chiles secos necesitan tostarse e hidratarse; en crudo solo con fruta
                ids.append("+".join(c["id"] for c in g) + f"|{base['id']}|{m}")
    no = {k for k, v in aprobaciones("alchile").items() if v == "rechazado"}
    ids = [i for i in ids if i not in no]
    return sorted(ids, key=lambda i: _h(i))


def receta(id_, cat=None):
    cat = cat or leer_json(CATALOGO)
    ch_ids, base_id, met_id = id_.split("|")
    chiles = [next(c for c in cat["chiles"] if c["id"] == x) for x in ch_ids.split("+")]
    base = next(b for b in cat["bases"] if b["id"] == base_id)
    met = cat["metodos"][met_id]
    forma = chiles[0]["forma"]
    nombres = " y ".join(f"chile {c['nombre']}" for c in chiles) if len(chiles) == 2 else f"chile {chiles[0]['nombre']}"
    picor = max(c["picor"] for c in chiles) if len(chiles) == 1 else min(5, round(sum(c["picor"] for c in chiles) / 2 + 0.5))
    titulo_base = base["titulo"]
    if base["id"] == "pico":
        nombre = f"Pico de gallo con {nombres}"
    elif base["id"] in ("roja", "verde"):
        nombre = f"Salsa {titulo_base} {met['adjetivo']} de {nombres}"
    elif base["id"] == "aceite":
        nombre = f"Salsa macha de {nombres}"
    else:
        nombre = f"Salsa {titulo_base} {met['adjetivo']} con {nombres}"
    cant = [c["piezas"] if len(chiles) == 1 else max(1, c["piezas"] // 2) for c in chiles]
    ingredientes = [f"{n} chile{'s ' + c['plural'] if n > 1 else ' ' + c['nombre']}" for n, c in zip(cant, chiles)] + base["ingredientes"]
    if "sal al gusto" not in ingredientes:
        ingredientes.append("sal al gusto")
    lista_chiles = " y ".join(c["plural"] for c in chiles)
    pasos = []
    if forma == "seco":
        pasos.append(cat["preparacion_chile"]["seco"]["todos"].format(chiles=lista_chiles))
        if base["id"] == "aceite":
            pasos.append("Calienta el aceite a fuego bajo, dora el ajo, el ajonjolí y el cacahuate, y al final agrega los chiles solo unos segundos.")
            pasos.append("Deja entibiar y licúa o machaca todo junto con el aceite: debe quedar en trocitos, no en puré.")
            pasos.append("Sazona con sal y guárdala en frasco de vidrio; se conserva bien varias semanas en refrigeración.")
            return nombre, picor, ingredientes, pasos, base, chiles
        if met_id in ("asada", "frita", "cruda", "picada"):
            pasos.append("Remójalos 15 minutos en agua caliente para que se suavicen.")
        pasos.append(met["pasos_base"].format(base=base["articulo"]) + (" Agrega los chiles en los últimos 5 minutos." if met_id == "hervida" else ""))
    else:
        pasos.append(cat["preparacion_chile"]["fresco"][met_id].format(chiles=lista_chiles))
        pasos.append(met["pasos_base"].format(base=base["articulo"]))
    pasos.append(met["molido"])
    pasos.append(met["final"])
    return nombre, picor, ingredientes, pasos, base, chiles


def tips_de(id_, cat, picor, base, chiles):
    """Tips que corresponden a esta salsa: método, base, tipo de chile y picor."""
    t = cat["tips"]
    met_id = id_.split("|")[2]
    posibles = (t["metodos"].get(met_id, []) + t["bases"].get(base["id"], [])
                + t.get("metodo_base", {}).get(f"{base['id']}|{met_id}", []))
    for forma in dict.fromkeys(c["forma"] for c in chiles):
        posibles += t.get(forma, [])
    if picor >= 3:
        posibles += [x for x in t["picante"] if "{base}" not in x or base["id"] not in ("aceite",)]
    elif picor <= 1:
        posibles += t["suave"]
    if met_id not in ("cruda", "picada"):                              # solo salsas que pasan por el fuego
        posibles += t["cocida"]
    if met_id not in ("cruda", "picada") and base["id"] != "aceite":   # crudas: mejor el mismo día; la de aceite dura semanas
        posibles += t["conservar"]
    return [x.format(base=base["nombre"]) for x in posibles + t["general"]]


def guion(fecha, id_, cat=None):
    cat = cat or leer_json(CATALOGO)
    d = dia(fecha)
    nombre, picor, ingredientes, pasos, base, chiles = receta(id_, cat)
    k = _h(id_)
    posibles = tips_de(id_, cat, picor, base, chiles)
    consejo = posibles[(d.toordinal() + k) % len(posibles)]
    acompana = base["acompana"][k % len(base["acompana"])]
    sabor = chiles[0]["sabor"] if len(chiles) == 1 else f"el {chiles[0]['nombre']} da un sabor {chiles[0]['sabor']} y el {chiles[1]['nombre']}, {chiles[1]['sabor']}"
    mitad = (len(pasos) + 1) // 2
    dib_ing = [uno(i, COCINA, "leaf") for i in ingredientes]
    dib_pasos = [uno(p, COCINA, "bowl-spoon") for p in pasos]
    portada = ["pepper", uno(" ".join(base["ingredientes"]), COCINA, "leaf"), "flame" if "flame" in dib_pasos else "blender"]
    voz = numeros_para_voz
    escenas = [
        {"tipo": "portada", "etiqueta": "Salsa del día", "titulo": nombre, "sub": f"Picor {picor} de 5 · {PICOR[picor]}", "nivel": picor, "dibujos": portada,
         "voz": voz(f"Hoy hacemos {nombre[:1].lower() + nombre[1:]}. ‖ Picor {PICOR[picor]}: " + (f"un sabor {sabor}." if len(chiles) == 1 else f"{sabor}."))},
        {"tipo": "lista", "titulo": "Necesitas", "items": ingredientes, "dibujos": dib_ing,
         "voz": voz("Necesitas: " + ", ".join(i for i in ingredientes if i != "sal al gusto") + " y sal al gusto."), "respiro": 0.8},
        {"tipo": "pasos", "titulo": "Preparación", "inicio": 1, "items": pasos[:mitad], "dibujos": dib_pasos[:mitad],
         "voz": voz(" ‖ ".join(pasos[:mitad])), "respiro": 0.6},
        {"tipo": "pasos", "titulo": "Preparación", "inicio": mitad + 1, "items": pasos[mitad:], "dibujos": dib_pasos[mitad:],
         "voz": voz(" ‖ ".join(pasos[mitad:])), "respiro": 0.6},
        {"tipo": "texto", "etiqueta": "Tip", "texto": consejo, "pie": f"Va muy bien con {acompana}", "dibujo": "bulb",
         "voz": voz(f"Un tip: {consejo} ‖ Y va muy bien con {acompana}.")},
        {"tipo": "cierre", "titulo": "¿Ya la probaste?", "cta": ["🌶️ Dinos qué tanto picó", "🔔 Suscríbete"],
         "voz": "Si la haces, cuéntanos en los comentarios qué tanto te picó. Mañana, otra salsa.", "respiro": 1.2},
    ]
    titulo = f"{nombre} 🌶️ receta fácil #Shorts"
    descripcion = (f"{nombre}\nPicor aproximado: {picor} de 5 ({PICOR[picor]}). Cada chile varía, así que prueba antes de servir.\n\n"
                   "INGREDIENTES (unas 6 porciones)\n" + "\n".join(f"• {i}" for i in ingredientes) +
                   "\n\nPREPARACIÓN\n" + "\n".join(f"{n}. {p}" for n, p in enumerate(pasos, 1)) +
                   f"\n\n💡 {consejo}\n🌮 Va muy bien con {acompana}.\n\nVoz sintética.\n\n#Salsa #SalsaMexicana #Chile #RecetasMexicanas #Shorts")
    return {"fecha": d.isoformat(), "canal": "alchile", "id": id_, "titulo": titulo[:100], "descripcion": descripcion[:4900], "escenas": escenas}
