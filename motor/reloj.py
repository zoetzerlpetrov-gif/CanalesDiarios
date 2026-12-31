"""Guion de @elrelojdelalma: una hora espejo por día, su numerología popular y el ángel de su franja de 20 minutos.

Todo se calcula con reglas fijas y el catálogo revisado (catalogos/reloj.json); no se usa IA para los datos.
"""
import hashlib

from comun import aprobaciones, dia, en_palabras, hora_en_palabras, leer_json, numeros_para_voz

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


SIGNOS = ["Aries", "Tauro", "Géminis", "Cáncer", "Leo", "Virgo", "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"]


def perfil_angel(n, angel, cat, vuelta=0):
    """Ficha del ángel nº n: coro, atributo y un dato curioso que cambia según la vuelta (para no repetir el mismo dato)."""
    info = (cat.get("angeles_info") or [None] * 72)[n - 1]
    if not info:
        return None
    signo, desde = SIGNOS[(n - 1) // 6], ((n - 1) % 6) * 5
    cita_voz = info["cita"].replace("Salmo", "el salmo").replace(":", ", versículo ")
    datos = [
        ("Su nombre se forma con tres letras hebreas tomadas de Éxodo 14, versículos 19 a 21.",
         "Su nombre se forma con tres letras hebreas tomadas del libro del Éxodo, capítulo catorce."),
        (f"La tradición le asocia el versículo {info['cita']}.", f"La tradición le asocia {numeros_para_voz(cita_voz)}."),
        (f"En la astrología tradicional rige entre {desde}° y {desde + 5}° de {signo}.",
         f"En la astrología tradicional rige entre los {numeros_para_voz(str(desde))} y los {numeros_para_voz(str(desde + 5))} grados de {signo}."),
    ]
    dato, dato_voz = datos[(n + vuelta) % len(datos)]
    return {"tipo": "perfil", "angel": angel, "numero": n, "coro": info["coro"], "atributo": info["atributo"], "dato": dato,
            "voz": f"¿Quién es {angel}? ‖ Pertenece al coro de los {info['coro']}, y la tradición lo asocia con {info['atributo']}. ‖ "
                   f"Dato curioso: {dato_voz}"}


def horas_normales(cat):
    """Todas las horas del día que no son repetidas, espejo, triples ni escalera (p. ej. 03:24, 16:07), en un orden
    fijo pero mezclado para que días seguidos no den horas parecidas."""
    especiales = set(cat["horas"])
    todas = [f"{h:02d}:{m:02d}" for h in range(24) for m in range(60)]
    normales = [x for x in todas if x not in especiales and tipo_de(x) == "especial"]
    return sorted(normales, key=lambda x: hashlib.sha1(f"normal:{x}".encode()).hexdigest())


def toca_normal(fecha):
    """Un día hora especial (repetida, espejo…), el siguiente una hora normal."""
    return dia(fecha).toordinal() % 2 == 1


def elegir_hora(fecha, usados, cat, siguiente):
    lista = horas_normales(cat) if toca_normal(fecha) else cat["horas"]
    return siguiente(lista, [u for u in usados if u in set(lista)])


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
    cifras = h + m
    if max(cifras.count(c) for c in cifras) >= 3:
        return "triple"
    return "especial"  # cualquier otra hora pedida a mano (p. ej. 03:24)


TIPOS = {
    "repetida": "Se llama hora repetida porque los dos números son iguales",
    "espejo": "Se llama hora espejo porque los minutos son la hora al revés",
    "escalera": "Se le dice hora escalera porque los números van en orden: uno, dos, tres, cuatro",
    "triple": "Se le dice hora triple porque un mismo número aparece tres veces o más",
    "especial": "No es una hora repetida ni espejo, pero si te aparece seguido, la numerología también le busca un sentido",
}

TITULOS_ENFOQUE = [
    "{h} {t}: qué significa y ángel {a} 🕰️ #Shorts",
    "Qué significa ver las {h} si piensas en {n} 🕰️ #Shorts",
    "{h} y {n}: mensaje y ángel {a} 🕰️ #Shorts",
    "Si ves las {h} pensando en {n}, haz esto 🕰️ #Shorts",
    "Hora {h}: lo que dice la tradición sobre {n} 🕰️ #Shorts",
    "{h}: su número, su ángel {a} y {n} 🕰️ #Shorts",
    "Ver las {h} y pensar en {n}: esto dice la tradición 🕰️ #Shorts",
    "{h} {t}: un consejo y el ángel {a} 🕰️ #Shorts",
]

GANCHOS = ["¿Viste las {h}?", "¿Te salió las {h}?", "¿Otra vez las {h}?"]
GANCHOS_VOZ = ["¿Viste el reloj a {hv}?", "¿Miraste la hora y eran {hv}?", "¿Te ha pasado ver {hv} varias veces?"]


def id_texto(prefijo, texto):
    """Id estable de un texto del catálogo para la página de aprobación (p. ej. «afirmacion-1a2b3c4d»)."""
    return f"{prefijo}-{hashlib.sha1(texto.encode()).hexdigest()[:8]}"


def sin_rechazados(cat):
    """Quita afirmaciones y acciones rechazadas en la página de aprobación (catalogos/aprobaciones.json)."""
    no = {k for k, v in aprobaciones("reloj").items() if v == "rechazado"}
    if not no:
        return cat
    cat = dict(cat)
    cat["afirmaciones"] = [a for a in cat["afirmaciones"] if id_texto("afirmacion", a) not in no] or cat["afirmaciones"]
    cat["enfoques"] = [dict(e, acciones=[a for a in e["acciones"] if id_texto("accion", a) not in no] or e["acciones"]) for e in cat.get("enfoques", [])]
    return cat


def guion(fecha, hhmm, vuelta=0, cat=None):
    cat = sin_rechazados(cat or leer_json(CATALOGO))
    d = dia(fecha)
    hv = hora_en_palabras(hhmm)
    digitos, pasos = reduccion(hhmm)
    final = pasos[-1]
    num = cat["numeros"][str(final)]
    n, angel, franja = angel_de(hhmm, cat["angeles"])
    afirmacion = cat["afirmaciones"][(d.toordinal() + vuelta) % len(cat["afirmaciones"])]
    enfoques = cat.get("enfoques") or [{"id": "dia", "nombre": "tu día", "titulo": "significado", "acciones": []}]
    # Vuelta 0: significado general. Después, cada vuelta completa de las 39 horas cambia de enfoque (amor, trabajo…)
    # y, al terminar los 12 enfoques, cambia la acción sugerida y la forma del título: 39 × 12 × 8 videos distintos.
    con_accion = [e for e in enfoques if e["acciones"]]
    enf = enfoques[0] if vuelta == 0 or not con_accion else con_accion[(vuelta - 1) % len(con_accion)]
    ronda = 0 if vuelta == 0 else (vuelta - 1) // max(1, len(con_accion))
    if enf["acciones"]:
        consejo = enf["acciones"][(final + ronda) % len(enf["acciones"])]
        consejo = consejo[:1].upper() + consejo[1:]
        etiqueta_consejo, consejo_voz = f"Para {enf['nombre']}", f"Y si la miras pensando en {enf['nombre']}: {consejo}"
    else:
        consejo = cat["consejos"][str(final)]
        etiqueta_consejo, consejo_voz = "Consejo", f"Y un consejo: {consejo}"
    g = (d.toordinal() + vuelta) % len(GANCHOS)
    cuenta = " + ".join(str(x) for x in digitos) + f" = {pasos[0]}" + "".join(f" → {x}" for x in pasos[1:])
    cuenta_voz = " más ".join(en_palabras(x) for x in digitos) + f" da {en_palabras(pasos[0])}"
    if len(pasos) > 1:
        cuenta_voz += f", y {' más '.join(en_palabras(int(c)) for c in str(pasos[0]))} da {en_palabras(pasos[1])}"
    if len(pasos) > 2:
        cuenta_voz += f", y luego {en_palabras(pasos[2])}"
    maestro = final in MAESTROS
    perfil = perfil_angel(n, angel, cat, vuelta)
    escenas = [
        {"tipo": "portada", "hora": hhmm, "titulo": GANCHOS[g].format(h=hhmm), "sub": "Lo que dice la tradición de esta hora" if not enf["acciones"] else f"Lo que dice la tradición · {enf['nombre']}",
         "voz": f"{GANCHOS_VOZ[g].format(hv=hv)} ‖ Esto es lo que dice la tradición."},
        {"tipo": "numerologia", "hora": hhmm, "cuenta": cuenta, "numero": final, "tema": num["tema"], "detalle": num["detalle"][:1].upper() + num["detalle"][1:],
         "nota_tipo": TIPOS[tipo_de(hhmm)],
         "voz": f"{TIPOS[tipo_de(hhmm)]}. ‖ En numerología se suman sus cifras: {cuenta_voz}. ‖ "
                f"{'El ' + en_palabras(final) + ' es un número maestro y' if maestro else 'El ' + en_palabras(final)} se asocia con {num['tema']}: {num['detalle']}."},
        {"tipo": "angel", "hora": hhmm, "numero": n, "angel": angel, "franja": franja,
         "voz": f"En la tradición de los setenta y dos ángeles, cada uno acompaña veinte minutos del día. ‖ "
                f"Esta franja corresponde al ángel número {en_palabras(n)}: ‖ {angel}."},
        *([perfil] if perfil else []),
        {"tipo": "afirmacion", "texto": afirmacion, "consejo": consejo, "etiqueta_consejo": etiqueta_consejo,
         "voz": f"Tu afirmación para hoy: ‖ {afirmacion} ‖ {consejo_voz}"},
        {"tipo": "cierre", "titulo": "¿Qué hora te aparece a ti?", "cta": ["💬 Comenta tu hora", "🔔 Suscríbete"],
         "voz": "¿Qué hora te aparece seguido a ti? Escríbela en los comentarios y mañana te traemos otra.", "respiro": 1.2},
    ]
    if enf["acciones"]:
        titulo = TITULOS_ENFOQUE[ronda % len(TITULOS_ENFOQUE)].format(h=hhmm, t=enf["titulo"], n=enf["nombre"], a=angel)
    else:
        titulo = f"{hhmm} hora {tipo_de(hhmm)}: significado y ángel {angel} 🕰️ #Shorts"
    descripcion = (f"¿Te aparece seguido la hora {hhmm}? En la numerología popular, {cuenta} y el {final} se asocia con {num['tema']} "
                   f"({num['detalle']}).\n\nEn la tradición de los 72 ángeles, la franja de {franja} corresponde al ángel número {n}, {angel}."
                   + (f" Pertenece al coro de los {perfil['coro']} y la tradición lo asocia con {perfil['atributo']}. {perfil['dato']}" if perfil else "")
                   + "\n\n"
                   f"✨ Afirmación: {afirmacion}\n💡 {etiqueta_consejo}: {consejo}\n\n"
                   f"{cat['aviso']} La escritura de los nombres de los ángeles varía entre autores.\nVoz sintética.\n\n"
                   "#HorasEspejo #Numerología #Ángeles #Espiritualidad #Shorts")
    return {"fecha": d.isoformat(), "canal": "reloj", "id": hhmm, "enfoque": enf["id"], "titulo": titulo[:100], "descripcion": descripcion[:4900], "escenas": escenas}
