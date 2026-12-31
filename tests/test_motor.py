import json
import os
import re
import shutil
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "motor"))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))

import comun  # noqa: E402
import reloj  # noqa: E402
import sabiduria  # noqa: E402


def cat(nombre):
    with open(os.path.join(RAIZ, "catalogos", f"{nombre}.json"), encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------ números y horas en palabras

@pytest.mark.parametrize("n,txt", [(0, "cero"), (16, "dieciséis"), (21, "veintiuno"), (34, "treinta y cuatro"), (72, "setenta y dos"),
                                   (100, "cien"), (121, "ciento veintiuno"), (150, "ciento cincuenta")])
def test_en_palabras(n, txt):
    assert comun.en_palabras(n) == txt


@pytest.mark.parametrize("h,txt", [("15:15", "las quince quince"), ("01:10", "la una diez"), ("20:02", "las veinte cero dos"),
                                   ("01:01", "la una cero uno"), ("00:00", "las doce de la noche en punto"), ("12:34", "las doce treinta y cuatro")])
def test_hora_en_palabras(h, txt):
    assert comun.hora_en_palabras(h) == txt


# ------------------------------------------------------------ reloj

@pytest.mark.parametrize("hora,n,nombre,franja", [("00:00", 1, "Vehuiah", "00:00 a 00:19"), ("11:11", 34, "Lehahiah", "11:00 a 11:19"),
                                                  ("15:15", 46, "Ariel", "15:00 a 15:19"), ("23:59", 72, "Mumiah", "23:40 a 23:59")])
def test_angel_de(hora, n, nombre, franja):
    assert reloj.angel_de(hora, cat("reloj")["angeles"]) == (n, nombre, franja)


def test_72_angeles():
    assert len(cat("reloj")["angeles"]) == 72


@pytest.mark.parametrize("hora,pasos", [("15:15", [12, 3]), ("11:11", [4]), ("05:55", [15, 6]), ("12:34", [10, 1]), ("00:00", [0])])
def test_reduccion(hora, pasos):
    assert reloj.reduccion(hora)[1] == pasos


def test_horas_del_catalogo_validas_y_con_significado():
    c = cat("reloj")
    assert len(set(c["horas"])) == len(c["horas"])
    for h in c["horas"]:
        assert re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", h), h
        final = reloj.reduccion(h)[1][-1]
        assert str(final) in c["numeros"] and str(final) in c["consejos"], h


def test_guion_reloj_sin_cifras_en_la_voz():
    """La voz sintética lee mal las cifras: todo número va en palabras."""
    for h in cat("reloj")["horas"]:
        g = reloj.guion("2026-12-03", h)
        for e in g["escenas"]:
            assert not re.search(r"\d", e["voz"]), (h, e["voz"])
        assert len(g["titulo"]) <= 100


# ------------------------------------------------------------ sabiduría

def test_catalogo_sabiduria_completo():
    c = cat("sabiduria")
    ids = [e["id"] for e in c["entradas"]]
    assert len(ids) == len(set(ids))
    for e in c["entradas"]:
        assert e["tipo"] in ("versiculo", "frase")
        assert e["texto"] and e["contexto"] and e["aplicacion"]
        assert (e.get("ref") if e["tipo"] == "versiculo" else e.get("autor") and e.get("fuente")), e["id"]
        assert " á " not in f" {e['texto']} ", "ortografía de 1909 sin actualizar"
    assert sum(e["tipo"] == "versiculo" for e in c["entradas"]) >= 20
    assert sum(e["tipo"] == "frase" for e in c["entradas"]) >= 20


@pytest.mark.parametrize("ref,voz", [("Filipenses 4:13", "Filipenses, capítulo cuatro, versículo trece"),
                                     ("1 Corintios 13:4", "Primera de Corintios, capítulo trece, versículo cuatro"),
                                     ("Salmos 121:1-2", "Salmo ciento veintiuno, versículos uno y dos")])
def test_ref_para_voz(ref, voz):
    assert sabiduria.ref_para_voz(ref) == voz


def test_alterna_versiculo_y_frase():
    assert sabiduria.tipo_del_dia("2026-12-03") != sabiduria.tipo_del_dia("2026-12-04")


def test_guion_sabiduria_titulos():
    for e in cat("sabiduria")["entradas"]:
        g = sabiduria.guion("2026-12-03", e)
        assert len(g["titulo"]) <= 100 and g["titulo"].endswith("#Shorts")
        assert len(g["escenas"]) == 5


# ------------------------------------------------------------ rotación, paletas y configuración

def test_siguiente_no_repite_hasta_agotar():
    ids = ["a", "b", "c"]
    usados = []
    for _ in range(3):
        usados.append(comun.siguiente(ids, usados))
    assert sorted(usados) == ids
    assert comun.siguiente(ids, usados) == "a"  # empieza otra vuelta


def test_paletas_con_contraste():
    """Tinta ≥ 7:1, gris ≥ 4.5:1 y acento ≥ 3:1 sobre los dos fondos (WCAG)."""
    for clave, c in comun.config()["canales"].items():
        for p in c.get("paletas", []):
            for fondo in (p["fondo"], p["fondo2"]):
                assert comun.contraste(p["tinta"], fondo) >= 7, (clave, p["nombre"])
                assert comun.contraste(p["gris"], fondo) >= 4.5, (clave, p["nombre"])
                assert comun.contraste(p["acento"], fondo) >= 3, (clave, p["nombre"])


def test_canales_activos_completos():
    for clave, c in comun.config()["canales"].items():
        assert os.path.exists(os.path.join(RAIZ, c["logo"])), clave
        assert c["secreto"].startswith("YT_TOKEN_")
        if c["activo"]:
            assert os.path.exists(os.path.join(RAIZ, "plantillas", c["plantilla"]))
            assert c["voz"].startswith("kokoro:")
            assert os.path.exists(os.path.join(RAIZ, ".github", "workflows", f"{clave}.yml"))


# ------------------------------------------------------------ capacidad: más de 10 años sin repetir

DIEZ_AÑOS = 3653


def test_reloj_diez_años_sin_repetir():
    c = cat("reloj")
    vistos = set()
    for k in range(DIEZ_AÑOS):
        g = reloj.guion("2026-12-03", c["horas"][k % len(c["horas"])], k // len(c["horas"]), c)
        clave = (g["titulo"], next(e["consejo"] for e in g["escenas"] if e["tipo"] == "afirmacion"))
        assert clave not in vistos, f"se repite el día {k}"
        vistos.add(clave)


def test_sabiduria_diez_años_sin_repetir():
    """Un día versículo y otro frase: hacen falta al menos 1827 de cada tipo."""
    entradas = sabiduria.catalogo_completo()["entradas"]
    ids = [e["id"] for e in entradas]
    assert len(ids) == len(set(ids))
    for tipo in ("versiculo", "frase"):
        assert sum(e["tipo"] == tipo for e in entradas) >= DIEZ_AÑOS // 2 + 1, tipo


def test_sabiduria_auto_completa():
    for e in cat("sabiduria_auto")["entradas"]:
        assert e["texto"] and e["contexto"] and e["aplicacion"], e["id"]
        assert " á " not in f" {e['texto']} ", e["id"]
        g = sabiduria.guion("2026-12-03", e)
        assert len(g["titulo"]) <= 100 and len(g["escenas"]) == 5


def test_siguiente_aguanta_cambios_de_catalogo():
    """Si el catálogo se reordena o crece, no se repite nada mientras queden entradas sin salir."""
    usados = ["a", "b"]
    assert comun.siguiente(["c", "b", "a", "d"], usados) == "c"
    assert comun.siguiente(["b", "a"], usados + ["a"]) == "b"


# ------------------------------------------------------------ canales nuevos

import adivina  # noqa: E402
import alchile  # noqa: E402
import delicias  # noqa: E402
import libro  # noqa: E402


def _revisar(g):
    comun.revisar_vacios(g)
    assert len(g["titulo"]) <= 100 and g["titulo"].endswith("#Shorts"), g["titulo"]
    for e in g["escenas"]:
        assert not re.search(r"\d", e["voz"]), (g["id"], e["voz"])


def test_alchile_recetas_validas():
    ids = alchile.combinaciones()
    assert len(ids) == len(set(ids)) and len(ids) >= 2000
    for i in ids[::7]:
        _revisar(alchile.guion("2026-12-04", i))


def test_delicias_recetas_validas():
    ids = delicias.combinaciones()
    assert len(ids) == len(set(ids)) and len(ids) >= 900
    for i in ids[::5]:
        _revisar(delicias.guion("2026-12-04", i))


def test_libros_completos():
    libros = cat("libro")["libros"]
    assert len({b["id"] for b in libros}) == len(libros)
    for b in libros:
        assert b["resumen"] and len(b["ideas"]) == 3 and b["pregunta"], b["id"]
        _revisar(libro.guion("2026-12-04", b))


def test_adivina_pistas_no_revelan_el_titulo():
    if not os.path.exists(os.path.join(RAIZ, "catalogos", "adivina.json")):
        pytest.skip("sin catálogo de Adivina")
    from construir_adivina import revela
    lista = adivina.disponibles("pelicula")
    assert len(lista) >= DIEZ_AÑOS // 2 + 1  # un día película, otro cultura general
    for e in lista[::9]:
        for p in adivina.pistas(e):
            assert not revela(e["titulo"], p), (e["titulo"], p)
        _revisar(adivina.guion("2026-12-04", e))


def test_adivina_alterna_pelicula_y_cultura():
    tipos = {adivina.tipo_del_dia(f"2026-12-{d:02d}") for d in range(4, 8)}
    assert tipos == {"pelicula", "cultura"}


def test_trivia_preguntas_validas():
    if not os.path.exists(os.path.join(RAIZ, "catalogos", "trivia.json")):
        pytest.skip("sin catálogo de trivia")
    qs = adivina.preguntas_vivas()
    assert len({q["id"] for q in qs}) == len(qs)
    for q in qs:
        assert len(q["opciones"]) == 3 and len(set(o.lower() for o in q["opciones"])) == 3, q
        assert q["correcta"] in q["opciones"], q
        assert all(str(o).strip() and "null" not in str(o).lower() for o in q["opciones"]), q
    usados = []
    for _ in range(30):  # un mes de videos de cultura: sin preguntas repetidas ni dos del mismo tema en un video
        elegidas = adivina.elegir_preguntas(usados)
        assert len(elegidas) == adivina.POR_VIDEO and len({q["tema"] for q in elegidas}) == adivina.POR_VIDEO
        g = adivina.guion_cultura("2026-12-05", elegidas)
        _revisar(g)
        usados.append(g["id"])
    todas = [i for u in usados for i in u[2:].split("+")]
    assert len(todas) == len(set(todas))


def test_revisar_vacios_detiene_null():
    with pytest.raises(SystemExit):
        comun.revisar_vacios({"escenas": [{"voz": "Lo dijo null"}], "titulo": "x", "descripcion": "y"})
    for h in cat("reloj")["horas"][:5]:
        comun.revisar_vacios(reloj.guion("2026-12-03", h))
    for e in cat("sabiduria")["entradas"]:
        comun.revisar_vacios(sabiduria.guion("2026-12-03", e))


def test_revision_diaria_lee_el_historial():
    import revisar_dia
    filas = {f["canal"]: f for f in revisar_dia.estado("2026-12-02")}
    assert set(filas) == {k for k, c in comun.config()["canales"].items() if c.get("activo")}
    assert filas["reloj"]["ok"] and filas["reloj"]["video"] == "DK0OilwJqWU"
    assert not revisar_dia.estado("1999-01-01")[0]["ok"]


def test_aprobacion_automatica():
    import comun
    dec = comun.aprobaciones("libro")
    assert dec.get("id-que-no-existe") == "aprobado"
    assert len(libro.disponibles()) == len(cat("libro")["libros"])


def test_bocetos_existen_en_iconos_js():
    import json as _j
    import re as _re
    import alchile
    import delicias
    import dibujos
    js = open(os.path.join(RAIZ, "plantillas", "iconos.js"), encoding="utf-8").read()
    disponibles = set(_j.loads(_re.search(r"window\.ICONOS = (\{.*\});", js, _re.S).group(1)))
    assert set(dibujos.todos_los_nombres()) <= disponibles
    guiones = [libro.guion("2026-12-10", b) for b in cat("libro")["libros"]]
    guiones += [delicias.guion("2026-12-10", i) for i in delicias.combinaciones()[:40]]
    guiones += [alchile.guion("2026-12-10", i) for i in alchile.combinaciones()[:40]]
    import adivina
    trivia = cat("trivia")["preguntas"]
    temas = {}
    for q in trivia:
        temas.setdefault(q["tema"], q)
    guiones.append(adivina.guion_cultura("2026-12-11", list(temas.values())))
    for g in guiones:
        for e in g["escenas"]:
            usados = list(e.get("dibujos") or []) + ([e["dibujo"]] if e.get("dibujo") else [])
            assert all(u in disponibles for u in usados), (g["id"], usados)
            if e["tipo"] in ("lista", "pasos") and e.get("dibujos"):
                assert len(e["dibujos"]) == len(e["items"]), g["id"]


def test_dibujo_de_adivina_sale_del_tema_no_de_la_pregunta():
    import adivina
    import dibujos
    for q in cat("trivia")["preguntas"]:
        assert q["tema"] in dibujos.TEMAS, q["tema"]
    qs = cat("trivia")["preguntas"][:3]
    g = adivina.guion_cultura("2026-12-11", qs)
    for e in g["escenas"]:
        if e["tipo"] in ("pregunta", "respuesta"):
            assert e["dibujo"] == dibujos.de_tema(qs[e["numero"] - 1]["tema"])


def test_pinturas_catalogo_y_eleccion():
    import pinturas
    lista = cat("pinturas")["pinturas"]
    assert len(lista) >= 150
    ids = [p["id"] for p in lista]
    assert len(ids) == len(set(ids))
    for p in lista:
        assert p["titulo"] and p["autor"] and re.fullmatch(r"[0-9a-f-]{36}", p["imagen"]), p
        assert "null" not in pinturas.credito(p).lower()
    # Mismo día → misma pintura; días seguidos recorren todo el catálogo antes de repetir.
    assert pinturas.elegir("reloj", "2026-12-10") == pinturas.elegir("reloj", "2026-12-10")
    from datetime import date, timedelta
    d0 = date(2027, 1, 1)
    vistas = {pinturas.elegir("sabiduria", (d0 + timedelta(days=k)).isoformat())["id"] for k in range(len(lista))}
    assert len(vistas) == len(lista)
    assert pinturas.elegir("sabiduria", "2026-12-10", []) is None


def test_pinturas_solo_en_sabiduria_y_reloj():
    canales = comun.config()["canales"]
    assert {k for k, c in canales.items() if c.get("pinturas")} == {"sabiduria", "reloj"}


def test_duraciones_en_cuadros_exactos():
    # El video se graba en cuadros (25 por segundo); si una escena dura 5.78 s y la otra 13.97 s, el audio y el video deben medir igual.
    for s in (0.01, 2.75, 5.78, 13.97, 12.9, 11.651, 4.659):
        d = comun.cuadros_exactos(s)
        assert abs(d * comun.FPS - round(d * comun.FPS)) < 1e-6
        assert abs(d - s) <= 0.5 / comun.FPS + 1e-9 or s < 1 / comun.FPS


def test_perfil_de_los_72_angeles():
    c = cat("reloj")
    info = c["angeles_info"]
    assert len(info) == 72
    for n in range(1, 73):
        p = reloj.perfil_angel(n, c["angeles"][n - 1], c)
        assert p["coro"] and p["atributo"] and p["dato"], n
        assert "null" not in p["voz"].lower() and "none" not in p["voz"].lower(), n
        assert not re.search(r"\d", p["voz"]), p["voz"]  # la voz dice los números en palabras
    assert reloj.perfil_angel(1, "Vehuiah", c)["coro"] == "Serafines"
    assert reloj.perfil_angel(72, "Mumiah", c)["coro"] == "Ángeles"
    g = reloj.guion("2026-12-14", "22:22")
    assert [e["tipo"] for e in g["escenas"]] == ["portada", "numerologia", "angel", "perfil", "afirmacion", "cierre"]


def test_tipo_de_hora_libre():
    c = cat("reloj")
    assert {reloj.tipo_de(h) for h in c["horas"]} <= {"repetida", "espejo", "escalera", "triple"}
    assert reloj.tipo_de("03:24") == "especial"
    g = reloj.guion("2026-12-14", "03:24")
    assert "hora triple" not in g["titulo"] and "triple" not in g["escenas"][1]["voz"]


def test_conteo_nunca_encima_de_la_voz():
    e = {"tipo": "pista", "cuenta": 5, "dur": 9.0}
    comun.ajustar_conteo(e, voz_s=6.0)
    # la voz termina en 6.35 s; el conteo (5 s) empieza después del margen y el 0 se queda visible
    assert e["tras"] >= comun.CERO_VISIBLE
    assert e["dur"] - e["cuenta"] - e["tras"] >= 6.0 + comun.ADELANTO_VOZ + comun.MARGEN_CONTEO - 1e-9
    sin = {"tipo": "texto", "dur": 4.0}
    comun.ajustar_conteo(sin, voz_s=3.0)
    assert sin == {"tipo": "texto", "dur": 4.0}


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="sin ffmpeg")
def test_verificacion_detecta_voz_durante_el_conteo(tmp_path):
    import subprocess as sp
    # 6 s de audio: voz (tono) de 0 a 5 s; el conteo de la escena empieza en 1 s → debe fallar.
    a = str(tmp_path / "a.wav")
    sp.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=5", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=1",
            "-filter_complex", "[0][1]concat=n=2:v=0:a=1", a], check=True)
    e = [{"tipo": "pista", "cuenta": 4, "tras": 0.8, "dur": 6.0}]
    problemas = comun.verificar_sincronia(e, [str(tmp_path / "no.wav")], a, a, a)
    assert any("conteo" in p for p in problemas)
    e2 = [{"tipo": "pista", "cuenta": 0.5, "tras": 0.4, "dur": 6.0}]
    assert comun.verificar_sincronia(e2, [str(tmp_path / "no.wav")], a, a, a) == []


def test_cuenta_de_texto_no_es_conteo():
    e = {"tipo": "numerologia", "cuenta": "0 + 3 + 2 + 4 = 9", "dur": 10.0}
    comun.ajustar_conteo(e, voz_s=8.0)
    assert e == {"tipo": "numerologia", "cuenta": "0 + 3 + 2 + 4 = 9", "dur": 10.0}
    assert comun.segundos_de_conteo({"cuenta": 5}) == 5 and comun.segundos_de_conteo({"cuenta": 0}) == 0


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="sin ffmpeg")
def test_unir_audio_no_adelanta_si_un_trozo_sale_corto(tmp_path):
    import subprocess as sp
    # Escena 1 debería durar 2 s pero su trozo mide 1 s; la escena 2 (tono) debe empezar en el segundo 2, no en el 1.
    a, b = str(tmp_path / "a.wav"), str(tmp_path / "b.wav")
    sp.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=1", a], check=True)
    sp.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=1.5:sample_rate=44100", b], check=True)
    escenas = [{"dur": 2.0}, {"dur": 1.5}]
    destino = str(tmp_path / "voz.wav")
    comun.unir_audio([a, b], escenas, destino)
    assert abs(comun.duracion(destino) - 3.5) < 0.01
    assert comun.volumen_max_db(destino, 0.1, 1.9) < -60      # silencio donde iba la escena 1
    assert comun.volumen_max_db(destino, 2.1, 3.4) > -20      # el tono está en su lugar


def test_tip_de_delicias_corresponde_a_la_receta():
    import delicias
    cat = cat_ = __import__("comun").leer_json(delicias.CATALOGO)
    t = cat["tips"]
    for id_ in delicias.combinaciones(cat):
        g = delicias.guion("2026-12-21", id_, cat)
        tip = next(e["texto"] for e in g["escenas"] if e.get("etiqueta") == "Tip")
        assert tip in delicias.tips_de(id_, cat), id_
        if id_.startswith("agua|"):
            assert not re.search(r"tortilla|salsa|aguacate|proteína|comal", tip, re.I), (id_, tip)
        else:
            f, p, v = id_.split("|")
            assert tip in t["formatos"][f] + t["proteinas"][p] + t["verduras"][v] + t["plato"], (id_, tip)


def test_tip_de_alchile_corresponde_a_la_salsa():
    import alchile
    cat = comun.leer_json(alchile.CATALOGO)
    vistos = set()
    for id_ in alchile.combinaciones(cat):
        g = alchile.guion("2026-12-21", id_, cat)
        tip = next(e["texto"] for e in g["escenas"] if e.get("etiqueta") == "Tip")
        _, picor, _, _, base, chiles = alchile.receta(id_, cat)
        assert tip in alchile.tips_de(id_, cat, picor, base, chiles), id_
        assert "{" not in tip and "null" not in tip.lower()
        assert not (base["id"] == "aceite" and "agrega más aceite" in tip), id_
        if id_.split("|")[2] in ("cruda", "picada"):
            for x in alchile.tips_de(id_, cat, picor, base, chiles):
                assert not re.search(r"cocin|hierv|fr[ií]e|tatem|\b[Aa]sa\b|\b[Dd]ora\b", x, re.I), (id_, x)
        if id_.split("|")[2] in ("cruda", "picada") or base["id"] == "aceite":
            assert "3 a 4 días" not in tip, (id_, tip)
        vistos.add(tip)
    assert len(vistos) >= 30   # variedad real, no siempre los mismos 6


def test_reloj_alterna_horas_especiales_y_normales():
    from datetime import date, timedelta
    c = cat("reloj")
    normales = reloj.horas_normales(c)
    assert len(normales) > 1300 and not set(normales) & set(c["horas"])
    assert all(reloj.tipo_de(h) == "especial" for h in normales)
    usados, tipos = [], []
    d0 = date(2027, 1, 1)
    for k in range(60):
        f = (d0 + timedelta(days=k)).isoformat()
        h = reloj.elegir_hora(f, usados, c, comun.siguiente)
        tipos.append(h in c["horas"])
        usados.append(h)
    assert tipos.count(True) == 30 and tipos.count(False) == 30          # mitad y mitad
    assert all(tipos[i] != tipos[i + 1] for i in range(59))              # alternadas
    assert len(set(usados)) == 60                                         # sin repetir
    g = reloj.guion("2027-01-02", normales[0])
    assert "repetida" not in g["titulo"] and "espejo" not in g["titulo"]


def test_adivina_no_repite_peliculas_de_los_ultimos_30_dias():
    import adivina
    trivia = cat("trivia")
    q = next(x for x in trivia["preguntas"] if x["pregunta"] == "¿Quién dirigió la película «Casablanca»?")
    hist = [{"fecha": "2026-12-11", "id": f"q|{q['id']}"}, {"fecha": "2026-10-01", "id": "p-Q134773"}]
    recientes = adivina.titulos_recientes("2026-12-12", hist)
    assert "casablanca" in recientes            # salió en la trivia ayer
    assert "forrest gump" not in recientes      # hace más de 30 días: ya puede volver
    pelis = [e for e in adivina.disponibles("pelicula") if adivina._norm(e["titulo"]) not in recientes]
    assert all(e["titulo"] != "Casablanca" for e in pelis)
    # y al revés: la trivia no pregunta por una película que acaba de salir en el juego
    casa = next(e for e in adivina.disponibles("pelicula") if e["titulo"] == "Casablanca")
    rec2 = adivina.titulos_recientes("2026-12-13", [{"fecha": "2026-12-12", "id": casa["id"]}])
    elegidas = adivina.elegir_preguntas([], evitar=rec2, n=60)
    assert not any("casablanca" in adivina.titulos_de_pregunta(x) for x in elegidas)


def test_pregunta_del_bat_sin_ambiguedad():
    q = next(x for x in cat("trivia")["preguntas"] if x["id"] == "t-825c978d3")
    assert "Críquet" not in q["opciones"] and q["correcta"] in q["opciones"]
