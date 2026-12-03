import json
import os
import re
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "motor"))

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
