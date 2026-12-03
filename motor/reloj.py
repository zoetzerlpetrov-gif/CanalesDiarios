"""Guion de @elrelojdelalma: una hora espejo por día, su numerología popular y el ángel de su franja de 20 minutos.

Todo se calcula con reglas fijas y el catálogo revisado (catalogos/reloj.json); no se usa IA para los datos.
"""
from comun import dia, en_palabras, hora_en_palabras, leer_json

CATALOGO = "catalogos/reloj.json"
MAESTROS = {11, 22, 33}


def angel_de(hhmm, angeles):
    """Número (1..72), nombre y franja del ángel según la tradición: cada uno cubre 20 minutos desde las 00:00."""
    h, m = (int(x) for x in hhmm.split(":"))
    n = h * 3 + m // 20 + 1
    ini = (n - 1) * 20
    fin = ini + 19
    franja = f"{ini // 60:02d}:{ini % 60:02d} a {fin // 60:02d}:{fin % 60:02d}"
    return n, angeles[n - 1], franja


def reduccion(hhmm):
    """Suma de dígitos hasta un número de un dígito o maestro (11, 22, 33). Devuelve los pasos: [12, 3] para «15:15»."""
    digitos = [int(c) for c in hhmm if c.isdigit()]
    pasos = [sum(digitos)]
    while pasos[-1] > 9 and pasos[-1] not in MAESTROS:
        pasos.append(sum(int(c) for c in str(pasos[-1])))
    return digitos, pasos


def tipo_de(hhmm):
    h, m = hhmm.split(":")
    if h == m:
        return "repetida"
    if h == m[::-1]:
        return "espejo"
    if hhmm == "12:34":
        return "escalera"
    return "triple"


TIPOS = {
    "repetida": "Se llama hora repetida porque los dos números son iguales",
    "espejo": "Se llama hora espejo porque los minutos son la hora al revés",
    "escalera": "Se le dice hora escalera porque los números van en orden: uno, dos, tres, cuatro",
    "triple": "Se le dice hora triple porque un mismo número aparece tres veces o más",
}

GANCHOS = ["¿Viste las {h}?", "¿Te salió las {h}?", "¿Otra vez las {h}?"]
GANCHOS_VOZ = ["¿Viste el reloj a {hv}?", "¿Miraste la hora y eran {hv}?", "¿Te ha pasado ver {hv} varias veces?"]


def guion(fecha, hhmm, vuelta=0, cat=None):
    cat = cat or leer_json(CATALOGO)
    d = dia(fecha)
    hv = hora_en_palabras(hhmm)
    digitos, pasos = reduccion(hhmm)
    final = pasos[-1]
    num = cat["numeros"][str(final)]
    n, angel, franja = angel_de(hhmm, cat["angeles"])
    afirmacion = cat["afirmaciones"][(d.toordinal() + vuelta) % len(cat["afirmaciones"])]
    consejo = cat["consejos"][str(final)]
    g = (d.toordinal() + vuelta) % len(GANCHOS)
    cuenta = " + ".join(str(x) for x in digitos) + f" = {pasos[0]}" + "".join(f" → {x}" for x in pasos[1:])
    cuenta_voz = " más ".join(en_palabras(x) for x in digitos) + f" da {en_palabras(pasos[0])}"
    if len(pasos) > 1:
        cuenta_voz += f", y {' más '.join(en_palabras(int(c)) for c in str(pasos[0]))} da {en_palabras(pasos[1])}"
    if len(pasos) > 2:
        cuenta_voz += f", y luego {en_palabras(pasos[2])}"
    maestro = final in MAESTROS
    escenas = [
        {"tipo": "portada", "hora": hhmm, "titulo": GANCHOS[g].format(h=hhmm), "sub": "Lo que dice la tradición de esta hora",
         "voz": f"{GANCHOS_VOZ[g].format(hv=hv)} ‖ Esto es lo que dice la tradición."},
        {"tipo": "numerologia", "hora": hhmm, "cuenta": cuenta, "numero": final, "tema": num["tema"], "detalle": num["detalle"][:1].upper() + num["detalle"][1:],
         "nota_tipo": TIPOS[tipo_de(hhmm)],
         "voz": f"{TIPOS[tipo_de(hhmm)]}. ‖ En numerología se suman sus cifras: {cuenta_voz}. ‖ "
                f"{'El ' + en_palabras(final) + ' es un número maestro y' if maestro else 'El ' + en_palabras(final)} se asocia con {num['tema']}: {num['detalle']}."},
        {"tipo": "angel", "hora": hhmm, "numero": n, "angel": angel, "franja": franja,
         "voz": f"En la tradición de los setenta y dos ángeles, cada uno acompaña veinte minutos del día. ‖ "
                f"Esta franja corresponde al ángel número {en_palabras(n)}: ‖ {angel}."},
        {"tipo": "afirmacion", "texto": afirmacion, "consejo": consejo,
         "voz": f"Tu afirmación para hoy: ‖ {afirmacion} ‖ Y un consejo: {consejo}"},
        {"tipo": "cierre", "titulo": "¿Qué hora te aparece a ti?", "cta": ["💬 Comenta tu hora", "🔔 Suscríbete"],
         "voz": "¿Qué hora te aparece seguido a ti? Escríbela en los comentarios y mañana te traemos otra.", "respiro": 1.2},
    ]
    titulo = f"{hhmm} hora {'espejo' if tipo_de(hhmm) == 'espejo' else tipo_de(hhmm)}: significado y ángel {angel} 🕰️ #Shorts"
    descripcion = (f"¿Te aparece seguido la hora {hhmm}? En la numerología popular, {cuenta} y el {final} se asocia con {num['tema']} "
                   f"({num['detalle']}).\n\nEn la tradición de los 72 ángeles, la franja de {franja} corresponde al ángel número {n}, {angel}.\n\n"
                   f"✨ Afirmación: {afirmacion}\n💡 Consejo: {consejo}\n\n"
                   f"{cat['aviso']} La escritura de los nombres de los ángeles varía entre autores.\nVoz sintética.\n\n"
                   "#HorasEspejo #Numerología #Ángeles #Espiritualidad #Shorts")
    return {"fecha": d.isoformat(), "canal": "reloj", "id": hhmm, "titulo": titulo[:100], "descripcion": descripcion[:4900], "escenas": escenas}
