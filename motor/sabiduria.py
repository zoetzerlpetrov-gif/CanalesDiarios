"""Guion de @fuentedelasabiduria: un día versículo y otro día frase célebre, de catalogos/sabiduria.json (escrito a mano) y catalogos/sabiduria_auto.json (miles de entradas con fuente)."""
import re

from comun import aprobaciones, dia, en_palabras, leer_json, siguiente

CATALOGO = "catalogos/sabiduria.json"
CATALOGO_AUTO = "catalogos/sabiduria_auto.json"


def tipo_del_dia(fecha):
    return "versiculo" if dia(fecha).toordinal() % 2 == 0 else "frase"


def catalogo_completo():
    """Catálogo escrito a mano + catálogo automático (miles de entradas), sin las rechazadas en la página de aprobación.
    Orden: primero lo aprobado, luego lo pendiente; dentro de cada grupo, el orden de los catálogos."""
    entradas = leer_json(CATALOGO)["entradas"]
    try:
        vistos = {e["id"] for e in entradas} | {e["texto"].lower() for e in entradas} | {e.get("ref") for e in entradas if e.get("ref")}
        entradas = entradas + [e for e in leer_json(CATALOGO_AUTO)["entradas"] if not {e["id"], e["texto"].lower(), e.get("ref")} & vistos]
    except FileNotFoundError:
        pass
    decisiones = aprobaciones("sabiduria")
    vivas = [e for e in entradas if decisiones.get(e["id"]) != "rechazado"]
    return {"entradas": [e for e in vivas if decisiones.get(e["id"]) == "aprobado"] + [e for e in vivas if decisiones.get(e["id"]) != "aprobado"]}


def elegir(fecha, usados, cat=None):
    """Entrada del día: el tipo que toca y, dentro de él, la primera que no ha salido en esta vuelta."""
    cat = cat or catalogo_completo()
    tipo = tipo_del_dia(fecha)
    entradas = [e for e in cat["entradas"] if e["tipo"] == tipo]
    ids = [e["id"] for e in entradas]
    elegido = siguiente(ids, [u for u in usados if u in ids])
    return next(e for e in entradas if e["id"] == elegido)


def ref_para_voz(ref):
    """«1 Corintios 13:4» → «Primera de Corintios, capítulo trece, versículo cuatro»; «Salmos 121:1-2» → «… versículos uno y dos»."""
    m = re.match(r"^(\d)?\s*([^\d]+?)\s+(\d+):(\d+)(?:-(\d+))?$", ref)
    if not m:
        return ref
    ordinal, libro, cap, v1, v2 = m.groups()
    libro = libro.strip()
    if ordinal:
        libro = {"1": "Primera de", "2": "Segunda de", "3": "Tercera de"}[ordinal] + " " + libro
    if libro == "Salmos":
        return f"Salmo {en_palabras(int(cap))}, " + (f"versículos {en_palabras(int(v1))} y {en_palabras(int(v2))}" if v2 else f"versículo {en_palabras(int(v1))}")
    vers = f"versículos {en_palabras(int(v1))} y {en_palabras(int(v2))}" if v2 else f"versículo {en_palabras(int(v1))}"
    return f"{libro}, capítulo {en_palabras(int(cap))}, {vers}"


def para_voz(texto):
    """Quita comillas, que la voz sintética a veces lee como pausas raras."""
    return texto.replace("«", "").replace("»", "").replace("“", "").replace("”", "")


GANCHOS = {
    "versiculo": ["Un versículo para empezar el día", "Palabra para hoy", "Un versículo que te va a acompañar hoy"],
    "frase": ["Una frase para pensar hoy", "Sabiduría para tu día", "Una frase que vale la pena recordar"],
}


def guion(fecha, e):
    d = dia(fecha)
    tipo = e["tipo"]
    gancho = GANCHOS[tipo][d.toordinal() // 2 % len(GANCHOS[tipo])]
    if tipo == "versiculo":
        quien, de_donde = e["ref"], e.get("de_donde", "Reina-Valera 1909")
        voz_fuente = f"{ref_para_voz(e['ref'])}. ‖ {e['contexto']}"
    else:
        quien, de_donde = e["autor"], e.get("rol") or e["fuente"]
        rol = f", {e['rol'][:1].lower()}{e['rol'][1:]}" if e.get("rol") else ""
        voz_fuente = f"Lo dijo {e['autor']}{rol}. ‖ {e['contexto']}"
    escenas = [
        {"tipo": "portada", "titulo": gancho, "etiqueta": "Versículo del día" if tipo == "versiculo" else "Frase del día",
         "voz": f"{gancho}. ‖ Quédate hasta el final."},
        {"tipo": "texto", "texto": e["texto"], "quien": quien, "voz": para_voz(e["texto"]), "respiro": 1.0},
        {"tipo": "fuente", "quien": quien, "de_donde": de_donde, "contexto": e["contexto"], "voz": para_voz(voz_fuente)},
        {"tipo": "aplicacion", "texto": e["aplicacion"], "voz": f"Para hoy: ‖ {e['aplicacion']}"},
        {"tipo": "cierre", "titulo": "Cada día, una frase nueva", "cta": ["🔁 Compártela", "🔔 Suscríbete"],
         "voz": "Compártela con alguien que la necesite hoy. Mañana te traemos otra.", "respiro": 1.2},
    ]
    if e.get("titulo"):
        titulo = f"{e['titulo']} #Shorts"
    elif len(e["texto"]) <= 62:
        titulo = f"«{e['texto'].rstrip('.')}» · {quien} #Shorts"
    elif tipo == "versiculo":
        titulo = f"{e['ref']} · Un versículo para hoy #Shorts"
    else:
        titulo = f"La frase de {quien} que vale la pena recordar #Shorts"
    if tipo == "versiculo":
        cierre_desc = "Texto bíblico: Reina-Valera 1909 (dominio público), con la ortografía actualizada."
    else:
        cierre_desc = f"Fuente: {e['fuente']}." + (f"\nCita tomada de Wikiquote (CC BY-SA 4.0): {e['origen']}" if e.get("origen") else "")
    descripcion = (f"«{e['texto']}»\n— {quien}\n\n{e['contexto']}\n\n💡 Para hoy: {e['aplicacion']}\n\n{cierre_desc}\nVoz sintética.\n\n"
                   + ("#VersículoDelDía #Biblia #Fe #Reflexión #Shorts" if tipo == "versiculo" else "#FraseDelDía #Sabiduría #Reflexión #Motivación #Shorts"))
    return {"fecha": d.isoformat(), "canal": "sabiduria", "id": e["id"], "titulo": titulo[:100], "descripcion": descripcion[:4900], "escenas": escenas}
