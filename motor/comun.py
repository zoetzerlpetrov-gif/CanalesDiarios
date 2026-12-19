"""Piezas compartidas por todos los canales: números en palabras, paletas, historial, voz, efectos, música y montaje.

Adaptado del motor de Brújula Diaria (repositorio Geopolitica, tools/shorts y tools/noticiero_video).
"""
import glob
import json
import re
import os
import shutil
import subprocess
import sys
from datetime import date

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
TOPE_FFMPEG_S, TOPE_GRABAR_S = 300, 900
ADELANTO_VOZ = 0.35  # s: la voz entra justo después del efecto de entrada


# ---------------------------------------------------------------- configuración y catálogos

def leer_json(ruta):
    with open(os.path.join(RAIZ, ruta), encoding="utf-8") as f:
        return json.load(f)


def config():
    return leer_json("config/canales.json")


def canal(clave):
    c = config()["canales"].get(clave)
    if not c:
        raise SystemExit(f"Canal desconocido: {clave}")
    return {"clave": clave, **c}


def dia(fecha):
    return fecha if isinstance(fecha, date) else date.fromisoformat(str(fecha)[:10])


def paleta_del_dia(c, fecha):
    """Paleta por día (rota todas antes de repetir). Cada canal tiene las suyas, sacadas de los colores de su logo."""
    ps = c["paletas"]
    return ps[dia(fecha).toordinal() % len(ps)]


def variante_del_dia(fecha, n=3, desfase=0):
    """Disposición de la plantilla (0..n-1). Cambia con un ritmo distinto al de la paleta para que no se repitan juntas."""
    return (dia(fecha).toordinal() // 2 + desfase) % n


def luminancia(hexa):
    c = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contraste(a, b):
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ---------------------------------------------------------------- historial (no repetir temas; un video por día)

def ruta_historial(clave):
    return os.path.join(RAIZ, "historial", f"{clave}.json")


def leer_historial(clave):
    try:
        with open(ruta_historial(clave), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def guardar_historial(clave, registro):
    h = leer_historial(clave)
    h.append(registro)
    os.makedirs(os.path.dirname(ruta_historial(clave)), exist_ok=True)
    with open(ruta_historial(clave), "w", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False, indent=1)
        f.write("\n")


def ya_hay_video(clave, fecha):
    return any(r.get("fecha") == str(fecha)[:10] and r.get("video") for r in leer_historial(clave))


def siguiente(ids, usados):
    """Primer id del catálogo con menos salidas. Así nada se repite hasta que salieron todos, aunque el catálogo
    crezca, se reordene por aprobaciones o pierda entradas rechazadas."""
    if not ids:
        raise ValueError("catálogo vacío")
    veces = {}
    for u in usados:
        veces[u] = veces.get(u, 0) + 1
    minimo = min(veces.get(i, 0) for i in ids)
    return next(i for i in ids if veces.get(i, 0) == minimo)


class _AprobadoPorOmision(dict):
    """Con "_automatica": true, todo lo que no tiene decisión cuenta como aprobado; lo rechazado sigue fuera."""

    def get(self, k, default=None):
        return super().get(k, "aprobado")


def aprobaciones(clave):
    """Decisiones de la página de aprobación: {id: "aprobado" | "rechazado"} (catalogos/aprobaciones.json)."""
    try:
        todo = leer_json("catalogos/aprobaciones.json")
    except FileNotFoundError:
        return {}
    dec = todo.get(clave, {})
    return _AprobadoPorOmision(dec) if todo.get("_automatica") else dec


# ---------------------------------------------------------------- números en palabras (para la voz)

_UNIDADES = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "trece",
             "catorce", "quince", "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós",
             "veintitrés", "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
_DECENAS = {30: "treinta", 40: "cuarenta", 50: "cincuenta", 60: "sesenta", 70: "setenta", 80: "ochenta", 90: "noventa"}
_CENTENAS = {100: "ciento", 200: "doscientos", 300: "trescientos", 400: "cuatrocientos", 500: "quinientos"}


def en_palabras(n):
    """0..599 en palabras, como se dice en México («treinta y cuatro», «ciento veintiuno»)."""
    n = int(n)
    if n < 0 or n > 599:
        raise ValueError(n)
    if n < 30:
        return _UNIDADES[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DECENAS[d * 10] + (f" y {_UNIDADES[u]}" if u else "")
    if n == 100:
        return "cien"
    c, r = divmod(n, 100)
    return _CENTENAS[c * 100] + (f" {en_palabras(r)}" if r else "")


_CENTENAS_EXTRA = {600: "seiscientos", 700: "setecientos", 800: "ochocientos", 900: "novecientos"}


def numero_en_palabras(n):
    """0..9999 en palabras: 1997 → «mil novecientos noventa y siete»."""
    n = int(n)
    if n < 600:
        return en_palabras(n)
    if n < 1000:
        c, r = divmod(n, 100)
        return _CENTENAS_EXTRA[c * 100] + (f" {numero_en_palabras(r)}" if r else "")
    m, r = divmod(n, 1000)
    miles = "mil" if m == 1 else f"{en_palabras(m)} mil"
    return miles + (f" {numero_en_palabras(r)}" if r else "")


_FRACCIONES = {"1/2": "media", "1/3": "un tercio de", "1/4": "un cuarto de", "3/4": "tres cuartos de", "2/3": "dos tercios de"}


def numeros_para_voz(texto):
    """Cambia cifras por palabras para que la voz sintética no las lea mal: «1/4 de taza» → «un cuarto de taza»,
    «1 cucharada» → «una cucharada», «2 jitomates» → «dos jitomates», «1997» → «mil novecientos noventa y siete»."""
    t = re.sub(r"\b(1/2) taza\b", "media taza", texto)
    t = re.sub(r"\b(\d)/(\d) de\b", lambda m: _FRACCIONES.get(f"{m.group(1)}/{m.group(2)}", m.group(0)).removesuffix(" de") + " de", t)
    t = re.sub(r"\b(\d)/(\d)\b", lambda m: _FRACCIONES.get(f"{m.group(1)}/{m.group(2)}", m.group(0)).removesuffix(" de"), t)

    def entero(m):
        n, sig = int(m.group(1)), m.group(2) or ""
        if n == 1:
            palabra = sig.strip().split(" ")[0] if sig.strip() else ""
            return ("una" if palabra.endswith("a") or palabra.endswith("as") else "un") + sig if palabra else "uno"
        return numero_en_palabras(n) + sig
    return re.sub(r"\b(\d{1,4})\b( [a-záéíóúñ]+)?", entero, t)


def hora_en_palabras(hhmm):
    """«15:15» → «las quince quince»; «01:10» → «la una diez»; «20:02» → «las veinte cero dos»; «00:00» → «las doce de la noche en punto»."""
    h, m = (int(x) for x in hhmm.split(":"))
    if h == 0 and m == 0:
        return "las doce de la noche en punto"
    art = "la" if h == 1 else "las"
    hs = "una" if h == 1 else en_palabras(h)
    if m == 0:
        ms = "cero cero"
    elif m < 10:
        ms = "cero " + ("uno" if m == 1 else en_palabras(m))
    else:
        ms = en_palabras(m)
    return f"{art} {hs} {ms}"


# ---------------------------------------------------------------- voz, efectos y música

_KOKORO = {}


def voz_kokoro(texto, wav, voz_id):
    try:
        import numpy as np
        import soundfile as sf
        from kokoro import KPipeline
    except ImportError:
        return False
    if "es" not in _KOKORO:
        _KOKORO["es"] = KPipeline(lang_code="e")
    pausa = np.zeros(int(24000 * 0.45), dtype="float32")
    trozos = []
    for i, parte in enumerate(p for p in texto.split("‖") if p.strip()):
        if i:
            trozos.append(pausa)
        trozos += [a for _, _, a in _KOKORO["es"](parte.strip(), voice=voz_id, speed=1.0)]
    if not trozos:
        return False
    trozos.append(np.zeros(int(24000 * 0.25), dtype="float32"))
    sf.write(wav, np.concatenate(trozos), 24000)
    return os.path.exists(wav)


def voz(texto, wav, motor):
    """motor «kokoro:<voz>». Si Kokoro no está o falla, Piper con PIPER_MODELO. Devuelve False si no hubo voz."""
    if motor.startswith("kokoro:"):
        try:
            if voz_kokoro(texto, wav, motor.split(":", 1)[1]):
                return True
        except Exception as e:  # noqa: BLE001
            print(f"aviso: Kokoro falló ({type(e).__name__}: {e}); se intenta Piper", file=sys.stderr)
    piper, modelo = shutil.which("piper"), os.environ.get("PIPER_MODELO", "")
    if not (piper and modelo and os.path.exists(modelo)):
        return False
    r = subprocess.run([piper, "-m", modelo, "-f", wav, "--sentence-silence", "0.45"], input=texto.replace("‖", ". ").encode("utf-8"),
                       capture_output=True, timeout=TOPE_FFMPEG_S)
    return r.returncode == 0 and os.path.exists(wav)


def duracion(ruta):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ruta],
                       capture_output=True, text=True, timeout=60)
    return float(r.stdout.strip() or 0)


def duracion_estimada(texto):
    return max(2.5, len(texto.split()) / 2.6 + 0.8)


# Efectos propios sintetizados con ffmpeg (sin licencias de terceros), suaves.
EFECTOS = {
    "intro": "aevalsrc='0.22*(sin(2*PI*293.66*t)+sin(2*PI*440*t)+0.6*sin(2*PI*587.33*t))*min(t/0.8,1)*exp(-max(t-1.4,0)*2)"
             "+0.3*sin(2*PI*1174.7*t)*exp(-3*max(t-1.0,0))*gte(t,1.0)':s=44100:d=2.6",
    "paso": "aevalsrc='0.25*sin(2*PI*659.25*t)*exp(-6*t)+0.25*sin(2*PI*880*t)*exp(-6*max(t-0.12,0))*gte(t,0.12)':s=44100:d=0.9",
    "cierre": "aevalsrc='0.25*sin(2*PI*880*t)*exp(-4*t)+0.25*sin(2*PI*587.33*t)*exp(-4*max(t-0.2,0))*gte(t,0.2)':s=44100:d=1.6",
}


def efectos(tmp):
    out = {}
    for nombre, fuente in EFECTOS.items():
        ruta = os.path.join(tmp, f"efecto_{nombre}.wav")
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", fuente, "-ac", "1", ruta], timeout=TOPE_FFMPEG_S)
        if r.returncode == 0:
            out[nombre] = ruta
    return out


def musica(segundos, destino, acorde):
    """Fondo propio: acorde de senoidales con trémolo lento, muy bajo. Cada canal tiene su acorde."""
    notas = "+".join(f"0.18*sin(2*PI*{f}*t)" for f in acorde)
    expr = f"({notas})*(0.6+0.4*sin(2*PI*0.08*t))"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"aevalsrc={expr}:s=44100:d={segundos:.1f}",
                    "-af", "lowpass=f=900,afade=t=in:d=3,volume=0.12", "-ac", "1", destino], check=True, timeout=TOPE_FFMPEG_S)


def acelerar(voz_s, disponible_s, maximo=1.25):
    if disponible_s <= 0 or voz_s <= disponible_s:
        return None
    f = voz_s / disponible_s * 1.01
    return round(f, 3) if f <= maximo else None


# ---------------------------------------------------------------- montaje

VACIOS = re.compile(r"\b(null|None|undefined|NaN)\b")


def revisar_vacios(g):
    """Ningún dato vacío llega al video: si un texto en pantalla o en la voz dice «null», «None» o «undefined», se detiene."""
    malos = []

    def ver(v, donde):
        if isinstance(v, str):
            if VACIOS.search(v):
                malos.append(f"{donde}: {v[:80]}")
        elif isinstance(v, list):
            for k, x in enumerate(v):
                ver(x, f"{donde}[{k}]")
        elif isinstance(v, dict):
            for k, x in v.items():
                ver(x, f"{donde}.{k}")
        elif v is None and not donde.endswith(".dur"):
            malos.append(f"{donde}: vacío")
    for i, e in enumerate(g["escenas"]):
        ver(e, f"escena {i + 1}")
    ver(g.get("titulo"), "título")
    ver(g.get("descripcion"), "descripción")
    if malos:
        raise SystemExit("::error::El guion trae datos vacíos; no se arma el video:\n" + "\n".join(malos))


FPS = 25


def cuadros_exactos(segundos, fps=FPS):
    """Redondea una duración al cuadro más cercano (múltiplo de 1/fps), mínimo un cuadro."""
    return round(max(1, round(segundos * fps)) / fps, 4)


MARGEN_CONTEO = 0.4   # s de silencio entre el fin de la voz y el primer número del conteo
CERO_VISIBLE = 0.8    # s que el conteo se queda en 0 antes de pasar a la respuesta


def segundos_de_conteo(e):
    """Segundos de cuenta regresiva de la escena (0 si no tiene). En La Hora del Alma «cuenta» es el texto de la suma."""
    c = e.get("cuenta")
    return c if isinstance(c, (int, float)) and not isinstance(c, bool) and c > 0 else 0


def ajustar_conteo(e, voz_s):
    """Escenas con cuenta regresiva: la voz termina antes de que empiece el conteo y el 0 se ve un momento."""
    if not segundos_de_conteo(e):
        return
    e["tras"] = max(float(e.get("tras") or 0), CERO_VISIBLE)
    minimo = voz_s + ADELANTO_VOZ + MARGEN_CONTEO + e["cuenta"] + e["tras"]
    e["dur"] = round(max(e["dur"], minimo), 2)


def volumen_max_db(wav, desde, hasta):
    """Pico de volumen (dB) de un tramo de audio; -91 si es silencio puro."""
    if hasta - desde <= 0.05:
        return -91.0
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", f"{desde:.3f}", "-t", f"{hasta - desde:.3f}", "-i", wav,
                        "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True, timeout=TOPE_FFMPEG_S)
    m = re.search(r"max_volume: (-?[\d.]+|-inf) dB", r.stderr)
    return -91.0 if not m or m.group(1) == "-inf" else float(m.group(1))


def verificar_sincronia(escenas, voces, video, audio, final):
    """Revisa el resultado ya armado (no el plan). Devuelve una lista de problemas; vacía = todo en orden.

    - imagen y sonido del video final miden lo mismo que la suma de escenas (±0.06 s);
    - ninguna voz quedó recortada por el final de su escena;
    - en las escenas con cuenta regresiva no se oye ninguna voz mientras corre el conteo (medido en la pista de voz)."""
    problemas = []
    total = sum(e["dur"] for e in escenas)
    for nombre, ruta in (("imagen", video), ("voz", audio), ("video final", final)):
        d = duracion(ruta)
        if abs(d - total) > 0.06:
            problemas.append(f"{nombre} mide {d:.2f} s y las escenas suman {total:.2f} s")
            if nombre == "voz":
                partes = sorted(glob.glob(os.path.join(os.path.dirname(audio), "*.audio.wav")))
                problemas.append("  trozos: " + ", ".join(f"{os.path.basename(p)[:2]}={duracion(p):.2f}/{e['dur']:.2f}"
                                                        for p, e in zip(partes, escenas)))
    inicio = 0.0
    for i, (e, wav) in enumerate(zip(escenas, voces)):
        fin = inicio + e["dur"]
        if os.path.exists(wav):
            v = duracion(wav)
            if v + ADELANTO_VOZ > e["dur"] + 0.02:
                problemas.append(f"escena {i + 1} ({e['tipo']}): la voz dura {v:.2f} s y no cabe en {e['dur']:.2f} s")
        if segundos_de_conteo(e):
            cd_ini = fin - e["cuenta"] - float(e.get("tras") or 0)
            pico = volumen_max_db(audio, cd_ini + 0.05, fin - 0.05)
            if pico > -38:
                problemas.append(f"escena {i + 1} ({e['tipo']}): se oye voz durante el conteo ({pico:.0f} dB entre {cd_ini:.2f} y {fin:.2f} s)")
        inicio = fin
    return problemas


def unir_audio(pistas, escenas, destino, sr=44100):
    """Pista de voz completa: cada escena se coloca en su segundo exacto (t0), no pegada detrás de la anterior.

    Si un trozo saliera más corto de lo previsto, queda un silencio en su lugar, pero lo que sigue no se adelanta.
    (En los servidores de GitHub la unión con «concat» perdía hasta 1.2 s y la voz se adelantaba a la imagen.)"""
    total = sum(e["dur"] for e in escenas)
    entradas, partes, inicio = [], [], 0.0
    for i, (p, e) in enumerate(zip(pistas, escenas)):
        entradas += ["-i", p]
        retraso = round(inicio * sr)
        partes.append(f"[{i}:a]aresample={sr},aformat=sample_fmts=fltp:channel_layouts=mono,atrim=end_sample={round(e['dur'] * sr)},"
                      f"adelay=delays={retraso}S:all=1[a{i}]")
        inicio += e["dur"]
    n = len(pistas)
    grafo = ";".join(partes) + ";" + "".join(f"[a{i}]" for i in range(n)) + \
        f"amix=inputs={n}:normalize=0:duration=longest,apad=whole_len={round(total * sr)},atrim=end_sample={round(total * sr)}[v]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *entradas, "-filter_complex", grafo, "-map", "[v]", "-ar", str(sr), "-ac", "1",
                    "-c:a", "pcm_s16le", destino], check=True, timeout=TOPE_FFMPEG_S, stdin=subprocess.DEVNULL)


def armar_video(g, c, salida, paleta):
    """Voz por escena, video por escena (plantilla + grabar.mjs), efectos y música. Deja SALIDA/short.mp4 y miniatura.png."""
    tmp = os.path.join(salida, "tmp")
    os.makedirs(tmp, exist_ok=True)
    revisar_vacios(g)
    escenas = g["escenas"]
    wavs = [os.path.join(tmp, f"{i:02d}.voz.wav") for i in range(len(escenas))]
    hay = []
    for e, wav in zip(escenas, wavs):
        hay.append(voz(e["voz"], wav, c["voz"]))
        e["dur"] = round(duracion(wav) + ADELANTO_VOZ + e.get("respiro", 0.6), 2) if hay[-1] else round(duracion_estimada(e["voz"]), 2)
    tope = c.get("duracion_max_s") or config().get("duracion_max_s", 58)
    total = sum(e["dur"] for e in escenas)
    if total > tope and all(hay):
        relleno = total - sum(duracion(w) for w in wavs)
        factor = acelerar(total - relleno, tope - relleno)
        if factor:
            for e, wav in zip(escenas, wavs):
                rapido = wav + ".r.wav"
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-filter:a", f"atempo={factor:.3f}", rapido],
                               check=True, timeout=TOPE_FFMPEG_S, stdin=subprocess.DEVNULL)
                os.replace(rapido, wav)
                e["dur"] = round(duracion(wav) + ADELANTO_VOZ + e.get("respiro", 0.6), 2)
            total = sum(e["dur"] for e in escenas)
    if total > tope:
        # Último recurso: recortar solo el respiro, nunca la voz ni el conteo (antes se recortaba todo parejo y la voz
        # podía quedar encima del conteo de 5 segundos).
        k = tope / total
        for e, wav in zip(escenas, wavs):
            minimo = (duracion(wav) + ADELANTO_VOZ + 0.3) if os.path.exists(wav) else 0
            e["dur"] = round(max(e["dur"] * k, minimo), 2)
    for e, wav in zip(escenas, wavs):
        ajustar_conteo(e, duracion(wav) if os.path.exists(wav) else 0)
    # Cada escena dura un número exacto de cuadros: así el video (cuadros) y el audio (segundos) miden lo mismo
    # y el desfase no se acumula de escena en escena (antes podía sumar hasta 20 ms por escena).
    for e in escenas:
        e["dur"] = cuadros_exactos(e["dur"])
    if not all(hay):
        print("aviso: sin voz sintética en alguna escena; el video sale sin locución en esas escenas", file=sys.stderr)
    datos = os.path.join(tmp, "escenas.json")
    logo = os.path.join(RAIZ, c["logo"])
    pintura = None
    if c.get("pinturas"):
        import pinturas
        pintura = pinturas.preparar(c.get("clave", c["nombre"]), g["fecha"], tmp)
        if pintura:
            g["descripcion"] = g["descripcion"].rstrip() + "\n\nImagen de fondo: " + pintura["credito"]
        else:
            print("aviso: no se pudo descargar la pintura del día; se usa el fondo de siempre", file=sys.stderr)
    inicio = 0.0
    for e in escenas:
        e["t0"] = round(inicio, 2)
        inicio += e["dur"]
    with open(datos, "w", encoding="utf-8") as f:
        json.dump({"meta": {"paleta": paleta, "fecha": g["fecha"], "canal": c["nombre"], "handle": c["handle"],
                            "logo": "file://" + logo, "variante": g.get("variante", 0), "estilo": c.get("estilo", ""), "fuentes": "file://" + os.path.join(RAIZ, "fuentes"),
                            "pintura": pintura, "total": round(inicio, 2)},
                   "escenas": escenas}, f, ensure_ascii=False)
    plantilla = os.path.join(RAIZ, "plantillas", c["plantilla"])
    subprocess.run(["node", os.path.join(AQUI, "grabar.mjs"), datos, tmp, plantilla], check=True, timeout=TOPE_GRABAR_S)
    fx = efectos(tmp)
    pistas = []
    for i, e in enumerate(escenas):
        wav, out = wavs[i], os.path.join(tmp, f"{i:02d}.audio.wav")
        efecto = fx.get("intro" if i == 0 else "cierre" if i == len(escenas) - 1 else "paso")
        entradas, filtro = [], []
        if efecto:
            entradas += ["-i", efecto]
            filtro.append(f"[{len(entradas) // 2 - 1}:a]volume=0.55[e]")
        if os.path.exists(wav):
            entradas += ["-i", wav]
            ms = int(ADELANTO_VOZ * 1000)
            filtro.append(f"[{len(entradas) // 2 - 1}:a]adelay={ms}|{ms}[v]")
        etiquetas = ("[e]" if efecto else "") + ("[v]" if os.path.exists(wav) else "")
        n = etiquetas.count("[")
        if n:
            mezcla = (";".join(filtro) + f";{etiquetas}amix=inputs={n}:normalize=0,apad=whole_dur={e['dur']},atrim=0:{e['dur']},"
                      "aresample=44100,aformat=channel_layouts=mono[a]")
            subprocess.run(["ffmpeg", "-y", "-v", "error", *entradas, "-filter_complex", mezcla, "-map", "[a]", "-t", str(e["dur"]), out],
                           check=True, timeout=TOPE_FFMPEG_S, stdin=subprocess.DEVNULL)
        else:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(e["dur"]), out],
                           check=True, timeout=TOPE_FFMPEG_S, stdin=subprocess.DEVNULL)
        pistas.append(out)
    lista_a, lista_v = os.path.join(tmp, "audio.txt"), os.path.join(tmp, "video.txt")
    with open(lista_a, "w") as f:
        f.writelines(f"file '{os.path.abspath(p)}'\n" for p in pistas)
    with open(lista_v, "w") as f:
        f.writelines(f"file '{os.path.abspath(os.path.join(tmp, f'{i + 1:02d}.video.mp4'))}'\n" for i in range(len(escenas)))
    voz_total, video_total, fondo = (os.path.join(tmp, x) for x in ("voz.wav", "video.mp4", "musica.wav"))
    unir_audio(pistas, escenas, voz_total)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista_v, "-c", "copy", video_total],
                   check=True, timeout=TOPE_FFMPEG_S, stdin=subprocess.DEVNULL)
    total = sum(e["dur"] for e in escenas)
    musica(total, fondo, c.get("acorde", [110, 164.81, 220, 277.18]))
    destino = os.path.join(salida, "short.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video_total, "-i", voz_total, "-i", fondo, "-filter_complex",
                    f"[2:a]volume=1.5,afade=t=out:st={max(total - 2, 0):.1f}:d=2[m];[1:a][m]amix=inputs=2:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.3f}", "-movflags", "+faststart", destino],
                   check=True, timeout=TOPE_FFMPEG_S, stdin=subprocess.DEVNULL)
    problemas = verificar_sincronia(escenas, wavs, video_total, voz_total, destino)
    with open(os.path.join(salida, "verificacion.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(problemas) if problemas else "sincronía OK\n")
    if problemas:
        raise SystemExit("Verificación de sincronía falló; no se sube el video:\n- " + "\n- ".join(problemas))
    print(f"Verificación de sincronía: OK ({len(escenas)} escenas, {sum(e['dur'] for e in escenas):.2f} s)")
    mini = os.path.join(tmp, "miniatura.png")
    if os.path.exists(mini):
        shutil.copy(mini, os.path.join(salida, "miniatura.png"))
    return destino
