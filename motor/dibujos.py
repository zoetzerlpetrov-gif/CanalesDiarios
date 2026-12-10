"""Elige bocetos (íconos de línea de Tabler Icons, licencia MIT) para las escenas a partir del texto.

Reglas fijas por palabras clave: no se usa IA. Cada regla es (expresión, ícono) y gana la primera que coincide.
Los nombres de ícono deben existir en plantillas/iconos.js (lo arma herramientas/construir_iconos.py).
"""
import re
import unicodedata


def _plano(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _reglas(pares):
    return [(re.compile(r"\b(?:" + patron + r")"), icono) for patron, icono in pares]


# ---------------------------------------------------------------- cocina (Delicias de México y Al Chile, Ni Pica)
COCINA = _reglas([
    (r"nopal", "cactus"),
    (r"chiles?\b|jalapen|serrano|poblano|habanero|guajillo|chipotle|morita|pasilla|mulato|pimiento|piquin|cascabel|de arbol|ancho\b|manzano", "pepper"),
    (r"zanahoria", "carrot"),
    (r"aguacate|guacamole", "avocado"),
    (r"champinon|hongo|seta", "mushroom"),
    (r"limon|naranja|mandarina|toronja|lima\b|guayaba", "lemon-2"),
    (r"huevo", "egg"),
    (r"queso|panela", "cheese"),
    (r"pollo|pechuga|res\b|carne|cerdo|chorizo|bistec|molida|picadillo", "meat"),
    (r"atun|pescado|camaron|salmon|sardina", "fish"),
    (r"frijol|lenteja|garbanzo|avena|ajonjoli|cacahuate|pepita|nuez|nueces|elote|maiz|arroz", "grain"),
    (r"tortilla|tostada|bolillo|pan\b|telera", "bread"),
    (r"pina|mango|sandia|melon|papaya", "melon"),
    (r"fresa|frutos rojos|zarzamora|cereza|tuna\b|jamaica", "cherry"),
    (r"manzana|pera\b", "apple"),
    (r"hielo", "snowflake"),
    (r"aceite", "droplets"),
    (r"agua|litro|caldo", "droplet"),
    (r"\bsal\b", "salt"),
    (r"cilantro|epazote|perejil|menta|hierbabuena|oregano|laurel", "seedling"),
    (r"cebolla|ajo\b|tomate|jitomate|tomatillo", "plant-2"),
    (r"espinaca|lechuga|col\b|calabacita|pepino|ejote|jicama|rajas|verdura", "leaf"),
    (r"licua|licuadora|muele|molcajete|machaca|tritura", "blender"),
    (r"asa\b|asad|tatem|comal|tuesta|tostad|dora\b|dorad|fri[ea]|frit|calienta|sartén|sarten|fuego", "flame"),
    (r"hierve|hervid|cuece|cocid|olla|vapor", "cooker"),
    (r"refrigera|frasco|guarda|conserva", "fridge"),
    (r"cuela|remoja|enjuaga", "droplets"),
    (r"pica\b|picad|corta|rebana|deshebra", "tools-kitchen-2"),
    (r"mezcla|revuelve|incorpora|bate\b|salsa", "bowl-spoon"),
    (r"sirve|arma\b|rellena|acompana|disfruta", "chef-hat"),
    (r"minuto", "clock"),
])

# ---------------------------------------------------------------- libros
LIBRO = _reglas([
    (r"molino", "windmill"),
    (r"caball|yegua|gaucho|rocinante", "horse"),
    (r"espada|guerra|batalla|soldad|militar|guerrill|mosquetero|lanza|cadete", "sword"),
    (r"\brey\b|reina|princip|emperad|imperio|poderos|gobernant|corona|aristocracia", "crown"),
    (r"castillo|abadia|palacio|catedral|torre", "building-castle"),
    (r"naufrag|barco|submarin|pirata|navega|nautilus|balsa", "sailboat"),
    (r"\bmar\b|oceano|isla\b|islas\b|playa|costa|pescador", "ripple"),
    (r"tesoro|mapa", "map-2"),
    (r"viaj|recorr|aventura|camino|huye|escapa", "compass"),
    (r"montana|alpes|paramo", "mountain"),
    (r"selva|bosque|arbol|llanos|campo\b|hacienda|granja", "trees"),
    (r"desierto|arrakis", "cactus"),
    (r"\brio\b|\brios\b|lago", "ripple"),
    (r"tornado|tormenta|lluvia|viento", "cloud-rain"),
    (r"nieve|invierno|helad", "snowflake"),
    (r"estrella|universo|cosmos|galact|planeta|marte|marcian|agujeros negros", "planet"),
    (r"cohete|nave espacial|futuro", "rocket"),
    (r"robot", "robot"),
    (r"fantasma|espiritu|vampir|demonio|bruja", "ghost"),
    (r"asesin|crimen|muerte|morir|muere|murio", "skull"),
    (r"misterio|detective|investig|secreto|coartada|pista", "search"),
    (r"carta|diario|escrib|notas\b|poema|verso|poeta", "feather"),
    (r"libro|leer|lee\b|lectura|biblioteca|lector", "books"),
    (r"amor|enamor|pasion|amada|amante|deseo|casan|casa con", "heart"),
    (r"amig|companer|escudero|bandada|grupo|comunidad|pueblo", "users"),
    (r"famili|herman|padre|madre|hija|hijo|abuel|tia\b|tio\b|esposa", "users"),
    (r"nino|nina|infancia|adolescen|joven|muchacho|huerfan", "mood-kid"),
    (r"escuela|colegio|universidad|estudi|maestro|internado|ensena|aprend", "school"),
    (r"ciudad|calle|londres|paris|barcelona|nueva york|madrid|lima\b|tokio|montevideo|buenos aires", "building"),
    (r"\btren\b", "train"),
    (r"avion", "plane"),
    (r"mundo|pais|paises|sociedad|historia\b", "world"),
    (r"dinero|riqueza|ahorr|invert|inversi|rico|pobre|pobreza|deuda|pension|mercado|caucho|perla", "coins"),
    (r"mente|pensa|piensa|psicolog|emocion|decisi|intuici|sesgo|hábito|habito", "brain"),
    (r"tiempo|reloj|hora\b|horas|espera|paciencia|decadas|anos\b", "hourglass"),
    (r"musica|jazz|cancion|canta|opera|cantante", "music"),
    (r"\bdios|dioses|sagrad|\bfe\b|oracion|monje|fraile|espiritual", "pray"),
    (r"\bley\b|leyes|justicia|juez|abogad|judicial|acusa|derecho", "scale"),
    (r"carcel|prision|preso|celda|encerrad|esclav|arrestad|prisioner", "lock"),
    (r"ciencia|cientific|matematic|profesor|doctor|medic|seleccion natural|especies|evoluci", "microscope"),
    (r"lobo|perro|raton|ratones|leon\b|tigre|pantera|oso\b|gaviota|golondrina|animal", "paw"),
    (r"\bgato", "cat"),
    (r"flor|jardin|primavera|naranja lima|planta", "flower"),
    (r"chocolate|cocina|comida|maiz|hambre|perfume|olfato", "chef-hat"),
    (r"fuego|quema|incendi|pesticida", "flame"),
    (r"teatro|mascara|finge|actor", "masks-theater"),
    (r"ciego|ceguera|\bojo|mirada|sombra", "eye"),
    (r"llave|puerta|armario", "key"),
    (r"exito|victoria|gana\b|ganar|meta\b|metas", "trophy"),
    (r"sueno|suena|imagina|fantasia|magia|mago|hada|anillo", "wand"),
    (r"idea|luz\b|sabio|sabiduria|filosof|razon", "bulb"),
])

GENERO = _reglas([
    (r"ciencia ficcion", "rocket"), (r"misterio", "search"), (r"terror|gotica", "ghost"), (r"poes|poema", "feather"),
    (r"teatro|tragedia|tragicomedia", "masks-theater"), (r"filosof|ensayo|tratado", "bulb"), (r"finanzas", "coins"),
    (r"psicolog", "brain"), (r"desarrollo personal", "trophy"), (r"aventuras", "compass"), (r"histori", "hourglass"),
    (r"infantil", "balloon"), (r"fantastica", "wand"), (r"divulgacion|ciencia", "planet"), (r"autobiograf|testimon|diario|epistolar", "feather"),
    (r"fabula", "paw"), (r"espiritual|sagrado", "pray"), (r"cuentos", "book"),
])


def iconos(texto, reglas, maximo=3, evitar=()):
    """Íconos distintos que aparecen en el texto, en el orden en que aparecen sus palabras clave."""
    plano = _plano(texto)
    hallados = []
    for regla, icono in reglas:
        m = regla.search(plano)
        if m and icono not in evitar:
            hallados.append((m.start(), icono))
    vistos, salida = set(), []
    for _, icono in sorted(hallados):
        if icono not in vistos:
            vistos.add(icono)
            salida.append(icono)
    return salida[:maximo]


def uno(texto, reglas, respaldo):
    """El primer ícono que encaje con el texto, o el de respaldo."""
    r = iconos(texto, reglas, 1)
    return r[0] if r else respaldo


# Adivina Adivinador: un dibujo por TEMA (el tema ya se ve en la etiqueta). Nunca se elige por el texto de la pregunta,
# para no soplar la respuesta (en «¿Qué deporte practicó…?» un balón la diría).
TEMAS = {"Cine": "movie", "Deportes": "trophy", "Lugares del mundo": "world-pin", "Personajes": "user-star", "Capitales": "building-monument",
         "Literatura": "book-2", "Ciencia": "flask", "Monedas": "coin", "Arte": "palette", "México": "pyramid", "Geografía": "map-2",
         "Matemáticas": "math-symbols", "Animales": "paw", "Historia": "hourglass", "Cuerpo humano": "heartbeat", "Curiosidades": "bulb",
         "Comida": "bowl-spoon", "Inventos": "bulb", "Música": "music"}


def de_tema(tema):
    return TEMAS.get(tema, "bulb")


def todos_los_nombres():
    return sorted({i for _, i in COCINA + LIBRO + GENERO} | {"book", "bulb", "chef-hat", "pepper", "flame", "bowl-spoon", "leaf", "star"} | set(TEMAS.values()))
