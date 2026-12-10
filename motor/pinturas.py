"""Pintura de fondo del día (dominio público, Art Institute of Chicago) para los canales con «pinturas»: true.

La elección es fija para cada canal y fecha (el mismo día siempre da la misma pintura) y recorre todo el catálogo
antes de repetir. Si la descarga falla, el video sale con el fondo de siempre: la pintura nunca detiene el flujo.
"""
import hashlib
import os
import subprocess
from datetime import date

from comun import leer_json

AGENTE = "CanalesDiarios/1.0 (videos educativos; github.com/zoetzerlpetrov-gif/CanalesDiarios)"
IIIF = "https://www.artic.edu/iiif/2/{imagen}/full/{ancho},/0/default.jpg"


def catalogo():
    return leer_json("catalogos/pinturas.json")["pinturas"]


def elegir(canal, fecha, lista=None):
    lista = lista if lista is not None else catalogo()
    if not lista:
        return None
    orden = sorted(lista, key=lambda p: hashlib.sha1(f"{canal}:{p['id']}".encode()).hexdigest())
    return orden[date.fromisoformat(fecha).toordinal() % len(orden)]


def credito(p):
    fecha = f", {p['fecha']}" if p.get("fecha") else ""
    return f"«{p['titulo']}», {p['autor']}{fecha}. Art Institute of Chicago, dominio público (CC0)."


def descargar(p, destino):
    """Devuelve la ruta del JPG o None si no se pudo (sin red, 404, respuesta rara).

    Se usa curl: el servidor de imágenes del museo (detrás de Cloudflare) rechaza al cliente HTTP de Python.
    La cabecera AIC-User-Agent es la que el museo pide para identificar a quien usa su API. 843 px es el ancho
    máximo que entrega para obras de dominio público."""
    try:
        r = subprocess.run(["curl", "-sfL", "--max-time", "60", "--retry", "2", "-H", f"AIC-User-Agent: {AGENTE}",
                            "-o", destino, IIIF.format(imagen=p["imagen"], ancho=843)], timeout=150, stdin=subprocess.DEVNULL)
    except Exception:
        return None
    if r.returncode != 0 or not os.path.exists(destino):
        return None
    with open(destino, "rb") as f:
        datos = f.read()
    if datos[:3] == b"\xff\xd8\xff" and len(datos) > 20000:
        return destino
    os.remove(destino)
    return None


def preparar(canal, fecha, carpeta):
    """{"src": file://…, "credito": …} o None."""
    p = elegir(canal, fecha)
    if not p:
        return None
    ruta = descargar(p, os.path.join(carpeta, "pintura.jpg"))
    if not ruta:
        return None
    return {"src": "file://" + ruta, "credito": credito(p), "titulo": p["titulo"], "autor": p["autor"], "id": p["id"]}
