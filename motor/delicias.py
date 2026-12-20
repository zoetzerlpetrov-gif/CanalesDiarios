"""Guion de @deliciasdemexico: una receta mexicana saludable por día.

Las recetas se arman con reglas fijas a partir de catalogos/delicias.json: formato (tacos, tostadas, tazón…) ×
proteína × verdura, y cada tantos días un agua fresca sin azúcar añadida. No se dan calorías ni promesas de salud.
"""
import hashlib

from comun import aprobaciones, dia, leer_json, numeros_para_voz
from dibujos import COCINA, uno

CATALOGO = "catalogos/delicias.json"


def _h(s):
    return int(hashlib.sha1(s.encode()).hexdigest(), 16)


NO_COMBINAN = {("enfrijoladas", "frijol"), ("sopa", "atun"), ("sopa", "panela"), ("sopa", "jicama"), ("sopa", "col"), ("sopa", "zanahoria"),
               ("quesadillas", "atun"), ("tostadas", "huevo"), ("lechuga", "huevo")}


def combinaciones(cat=None):
    cat = cat or leer_json(CATALOGO)
    platos = [f"{f['id']}|{p['id']}|{v['id']}" for f in cat["formatos"] for p in cat["proteinas"] for v in cat["verduras"]
              if (f["id"], p["id"]) not in NO_COMBINAN and (f["id"], v["id"]) not in NO_COMBINAN]
    aguas = [f"agua|{i}|{j}" for i, (fruta, _) in enumerate(cat["aguas"]["frutas"]) for j, (extra, _) in enumerate(cat["aguas"]["extras"])
             if extra not in fruta]
    platos.sort(key=_h)
    aguas.sort(key=_h)
    orden, a = [], 0
    for k, p in enumerate(platos):          # un agua fresca cada nueve días, más o menos
        orden.append(p)
        if k % 8 == 7 and a < len(aguas):
            orden.append(aguas[a])
            a += 1
    orden += aguas[a:]
    no = {k for k, v in aprobaciones("delicias").items() if v == "rechazado"}
    return [i for i in orden if i not in no]


ARTICULO = {"frijol": "los", "champinon": "los", "lenteja": "las", "garbanzo": "los", "calabacita": "la", "nopal": "los", "rajas": "las",
            "espinaca": "la", "col": "la", "pimiento": "los", "zanahoria": "la", "ejote": "los", "jicama": "la"}


def _plato(id_, cat):
    f_id, p_id, v_id = id_.split("|")
    f = next(x for x in cat["formatos"] if x["id"] == f_id)
    p = next(x for x in cat["proteinas"] if x["id"] == p_id)
    v = next(x for x in cat["verduras"] if x["id"] == v_id)
    nombre = f["nombre"].format(p=p["nombre"], v=v["nombre"])
    ingredientes = [f["base"], p["ing"], v["ing"], "1/4 de cebolla", "salsa al gusto", "limón y sal"]
    pasos = [p["prep"], v["prep"], f["armado"].format(p=f"{ARTICULO.get(p['id'], 'el')} {p['nombre']}", v=f"{ARTICULO.get(v['id'], 'el')} {v['nombre']}"),
             f["final"]]
    return nombre, "Receta del día", ingredientes, pasos, "4 porciones"


def _agua(id_, cat):
    _, i, j = id_.split("|")
    fruta, ing_f = cat["aguas"]["frutas"][int(i)]
    extra, ing_e = cat["aguas"]["extras"][int(j)]
    nombre = f"Agua de {fruta} con {extra}"
    ingredientes = [ing_f, ing_e, "1.5 litros de agua fría", "hielo"]
    pasos = [f"Prepara la base: {ing_f}.",
             f"Licúa la base con {ing_e} y un litro de agua.",
             "Si quieres una textura más ligera, cuela; si no, déjala con su fibra.",
             "Agrega el resto del agua y el hielo. No le pongas azúcar: prueba primero, la fruta madura ya es dulce."]
    return nombre, "Agua fresca sin azúcar añadida", ingredientes, pasos, "1.5 litros"


def tips_de(id_, cat):
    """Tips que corresponden a esta receta: los de su formato, proteína y verdura (o de su fruta y extra si es agua)."""
    t = cat["tips"]
    if id_.startswith("agua|"):
        _, i, j = id_.split("|")
        return (t["frutas"].get(cat["aguas"]["frutas"][int(i)][0], []) + t["extras"].get(cat["aguas"]["extras"][int(j)][0], [])
                + t["agua"])
    f_id, p_id, v_id = id_.split("|")
    return t["formatos"].get(f_id, []) + t["proteinas"].get(p_id, []) + t["verduras"].get(v_id, []) + t["plato"]


def guion(fecha, id_, cat=None):
    cat = cat or leer_json(CATALOGO)
    d = dia(fecha)
    es_agua = id_.startswith("agua|")
    nombre, etiqueta, ingredientes, pasos, rinde = (_agua if es_agua else _plato)(id_, cat)
    posibles = tips_de(id_, cat)
    consejo = posibles[(d.toordinal() + _h(id_)) % len(posibles)]
    voz = numeros_para_voz
    ing_vista = [i.replace("1.5 litros", "1½ litros") for i in ingredientes]
    ing_voz = [i.replace("1.5 litros", "litro y medio") for i in ingredientes]
    dib_ing = [uno(i, COCINA, "leaf") for i in ingredientes]
    portada = list(dict.fromkeys(dib_ing[:3] + ["chef-hat", "bowl-spoon"]))[:3]
    dib_pasos = [uno(p, COCINA, "chef-hat") for p in pasos]
    escenas = [
        {"tipo": "portada", "etiqueta": etiqueta, "titulo": nombre, "sub": f"Rinde {rinde}", "dibujos": portada,
         "voz": voz(f"Hoy preparamos {nombre[:1].lower() + nombre[1:]}. ‖ Rinde {rinde.replace('1.5 litros', 'litro y medio')}.")},
        {"tipo": "lista", "titulo": "Ingredientes", "items": ing_vista, "dibujos": dib_ing, "voz": voz("Necesitas: " + ", ".join(ing_voz[:-1]) + " y " + ing_voz[-1] + "."), "respiro": 0.8},
        {"tipo": "pasos", "titulo": "Preparación", "inicio": 1, "items": pasos[:2], "dibujos": dib_pasos[:2], "voz": voz(" ‖ ".join(pasos[:2]))},
        {"tipo": "pasos", "titulo": "Preparación", "inicio": 3, "items": pasos[2:], "dibujos": dib_pasos[2:], "voz": voz(" ‖ ".join(pasos[2:]))},
        {"tipo": "texto", "etiqueta": "Tip", "texto": consejo, "dibujo": "bulb", "voz": voz(f"Un tip: {consejo}")},
        {"tipo": "cierre", "titulo": "¿Lo vas a preparar?", "cta": ["💬 Cuéntanos cómo te quedó", "🔔 Suscríbete"],
         "voz": "Si lo preparas, cuéntanos cómo te quedó. Mañana, otra receta.", "respiro": 1.2},
    ]
    titulo = f"{nombre} 🥑 receta saludable y fácil #Shorts"
    if len(titulo) > 100:
        titulo = f"{nombre} 🥑 #Shorts"
    descripcion = (f"{nombre} · rinde {rinde.replace('1.5', '1½')}\n\nINGREDIENTES\n" + "\n".join(f"• {i}" for i in ing_vista) +
                   "\n\nPREPARACIÓN\n" + "\n".join(f"{n}. {p}" for n, p in enumerate(pasos, 1)) +
                   f"\n\n💡 {consejo}\n\nReceta casera de referencia; ajusta porciones y sal a tus necesidades. Voz sintética.\n\n"
                   "#RecetasSaludables #ComidaMexicana #RecetasFáciles #Shorts")
    return {"fecha": d.isoformat(), "canal": "delicias", "id": id_, "titulo": titulo[:100], "descripcion": descripcion[:4900], "escenas": escenas}
