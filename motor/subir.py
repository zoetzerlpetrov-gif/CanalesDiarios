#!/usr/bin/env python3
"""Sube el Short a YouTube como PRIVADO, en el canal que corresponde, y lo anota en el historial.

Uso:  python3 motor/subir.py CANAL DIR
Variables de entorno (secretos de GitHub, nunca en el código): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
(el workflow pone en YT_REFRESH_TOKEN el secreto del canal, p. ej. YT_TOKEN_RELOJ).
Antes de subir revisa que el token sea del canal correcto: si no coincide, no sube.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun  # noqa: E402

TOKEN_URL = "https://oauth2.googleapis.com/token"
SUBIDA_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
CANAL_URL = "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true"

MOTIVOS = {
    "youtubeSignupRequired": "El token es de una cuenta sin canal. Repite autorizar_canal.py y elige el canal de marca.",
    "accessNotConfigured": "La API «YouTube Data API v3» no está habilitada en el proyecto canales-diarios.",
    "SERVICE_DISABLED": "La API «YouTube Data API v3» no está habilitada en el proyecto canales-diarios.",
    "quotaExceeded": "Se agotó la cuota diaria del proyecto. Se reinicia a medianoche, hora del Pacífico.",
    "uploadLimitExceeded": "El canal llegó a su límite de subidas del día.",
    "insufficientPermissions": "El token no tiene permiso de subida. Repite autorizar_canal.py y acepta los dos permisos.",
    "forbidden": "YouTube no permite subir con este canal (sin verificar por teléfono, suspendido o con límite). Revisa youtube.com/verify.",
}


def explicar(cuerpo):
    try:
        err = json.loads(cuerpo).get("error", {})
    except (ValueError, AttributeError):
        return "", cuerpo[:300]
    motivos = [x.get("reason", "") for x in err.get("errors") or []] + [x.get("reason", "") for x in err.get("details") or []]
    for m in motivos:
        if m in MOTIVOS:
            return m, MOTIVOS[m]
    return (motivos[0] if motivos else ""), str(err.get("message", ""))[:300]


def token_de_acceso(cid, secreto, refresco):
    datos = urllib.parse.urlencode({"client_id": cid, "client_secret": secreto, "refresh_token": refresco, "grant_type": "refresh_token"}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=datos), timeout=60) as r:
            return json.load(r)["access_token"]
    except urllib.error.HTTPError as e:
        cuerpo = e.read()[:400].decode("utf-8", "replace")
        print(f"::error title=Permiso de YouTube no válido::Google rechazó el refresh token ({cuerpo.strip()}). "
              "Repite autorizar_canal.py para este canal y reemplaza su secreto en GitHub.")
        sys.exit(1)


def handle_del_token(acceso):
    """@ del canal dueño del token, «» si la cuenta no tiene canal, None si no se pudo consultar (permiso de lectura ausente)."""
    req = urllib.request.Request(CANAL_URL, headers={"Authorization": f"Bearer {acceso}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            items = json.load(r).get("items", [])
    except urllib.error.HTTPError as e:
        print(f"::warning title=No se pudo comprobar el canal::HTTP {e.code}. Se sube sin comprobar a qué canal pertenece el token.")
        return None
    return (items[0]["snippet"].get("customUrl") or "").lower() if items else ""


def metadatos(g):
    return {"snippet": {"title": g["titulo"][:100], "description": g["descripcion"][:4900], "categoryId": g.get("categoria", "22"),
                        "tags": [*g.get("hashtags", []), "Shorts"][:15], "defaultLanguage": "es-419", "defaultAudioLanguage": "es-419"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}


def subir(clave, directorio):
    c = comun.canal(clave)
    cid, secreto, refresco = (os.environ.get(k, "").strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    if not (cid and secreto and refresco):
        print(f"::warning title=Sin llaves de YouTube::Falta YT_CLIENT_ID, YT_CLIENT_SECRET o {c['secreto']}. El video quedó como artefacto.")
        return None
    with open(os.path.join(directorio, "guion.json"), encoding="utf-8") as f:
        g = json.load(f)
    video = os.path.join(directorio, "short.mp4")
    acceso = token_de_acceso(cid, secreto, refresco)
    handle = handle_del_token(acceso)
    if handle is not None and handle != c["handle"].lower():
        print(f"::error title=Token de otro canal::El secreto {c['secreto']} es del canal «{handle or 'sin canal'}», no de {c['handle']}. "
              "No se subió nada. Repite autorizar_canal.py eligiendo el canal correcto.")
        sys.exit(1)
    ini = urllib.request.Request(SUBIDA_URL, data=json.dumps(metadatos(g)).encode("utf-8"), method="POST", headers={
        "Authorization": f"Bearer {acceso}", "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(os.path.getsize(video))})
    try:
        with urllib.request.urlopen(ini, timeout=60) as r:
            destino = r.headers["Location"]
    except urllib.error.HTTPError as e:
        motivo, texto = explicar(e.read().decode("utf-8", "replace"))
        print(f"::error title=YouTube rechazó la subida (HTTP {e.code} {motivo})::{texto} El video quedó como artefacto.")
        sys.exit(1)
    with open(video, "rb") as f:
        put = urllib.request.Request(destino, data=f.read(), method="PUT", headers={"Authorization": f"Bearer {acceso}", "Content-Type": "video/mp4"})
    with urllib.request.urlopen(put, timeout=600) as r:
        res = json.load(r)
    vid = res.get("id")
    print(f"::notice title={c['nombre']}::Subido como privado: https://youtu.be/{vid} — revísalo en YouTube Studio y cámbialo a público.")
    comun.guardar_historial(clave, {"fecha": g["fecha"], "id": g["id"], "video": vid, "titulo": g["titulo"], "paleta": g.get("paleta")})
    return vid


if __name__ == "__main__":
    subir(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "salida")
