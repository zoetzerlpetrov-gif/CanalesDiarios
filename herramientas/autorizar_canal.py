"""Autoriza UN canal de YouTube para que GitHub pueda subirle videos. Se corre en TU computadora, una vez por canal.

Qué hace:
  1. Te pide el ID de cliente y el secreto del proyecto «canales-diarios» (el secreto no se ve al escribirlo).
  2. Abre el navegador. Eliges tu Gmail y después EL CANAL (cuenta de marca) que quieres autorizar.
  3. Muestra el nombre del canal que quedó autorizado, para que confirmes que es el correcto.
  4. Imprime el refresh token y el nombre del secreto de GitHub donde debe ir.

Permisos que pide:
  - youtube.upload: subir videos (el proceso los sube siempre como privados).
  - youtube.readonly: leer el nombre del canal, solo para confirmar en el paso 3 que es el correcto.

Sin dependencias: usa solo la biblioteca estándar de Python 3.
Uso:  python autorizar_canal.py     (en Mac/Linux puede ser: python3 autorizar_canal.py)
"""
import getpass
import http.server
import json
import secrets
import urllib.parse
import urllib.request
import webbrowser

AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
CANAL = "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true"
SCOPE = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"

SECRETOS = {
    "@adivinaadivinadormx": "YT_TOKEN_ADIVINA",
    "@cadadiaunlibro": "YT_TOKEN_LIBRO",
    "@fuentedelasabiduria": "YT_TOKEN_SABIDURIA",
    "@elrelojdelalma": "YT_TOKEN_RELOJ",
    "@deliciasdemexico": "YT_TOKEN_DELICIAS",
    "@alchilenipica8288": "YT_TOKEN_ALCHILE",
}


def pedir_autorizacion(cid):
    estado = secrets.token_urlsafe(16)
    recibido = {}

    class Manejador(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            recibido.update(dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query)))
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("Listo. Cierra esta pestaña y vuelve a la terminal.".encode("utf-8"))

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Manejador)
    redir = f"http://127.0.0.1:{srv.server_port}/"
    url = AUTH + "?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redir, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "select_account consent", "state": estado})
    print("\nSe abrirá el navegador. Si no se abre, copia y pega esta dirección:\n" + url + "\n")
    print("IMPORTANTE: después de elegir tu Gmail, elige el CANAL que quieres autorizar.\n")
    webbrowser.open(url)
    srv.handle_request()
    if recibido.get("state") != estado or "code" not in recibido:
        raise SystemExit(f"No se recibió la autorización ({recibido.get('error', 'sin código')}). Vuelve a intentarlo.")
    return recibido["code"], redir


def main():
    print("== Autorizar un canal de YouTube ==")
    cid = input("ID de cliente OAuth: ").strip()
    secreto = getpass.getpass("Secreto del cliente (no se muestra al escribir): ").strip()
    code, redir = pedir_autorizacion(cid)
    datos = urllib.parse.urlencode({"code": code, "client_id": cid, "client_secret": secreto,
                                     "redirect_uri": redir, "grant_type": "authorization_code"}).encode()
    with urllib.request.urlopen(urllib.request.Request(TOKEN, data=datos), timeout=60) as r:
        tok = json.load(r)
    if "refresh_token" not in tok:
        raise SystemExit("Google no entregó refresh token. Quita el acceso en myaccount.google.com/permissions "
                         "(desde la cuenta del canal) y vuelve a correr este script.")

    req = urllib.request.Request(CANAL, headers={"Authorization": "Bearer " + tok["access_token"]})
    with urllib.request.urlopen(req, timeout=60) as r:
        items = json.load(r).get("items", [])
    if not items:
        raise SystemExit("La cuenta elegida no tiene canal de YouTube. Repite y elige el canal (cuenta de marca).")
    sn = items[0]["snippet"]
    handle = (sn.get("customUrl") or "").lower()
    nombre_secreto = SECRETOS.get(handle, "YT_TOKEN_<CANAL>")

    print("\n" + "=" * 60)
    print(f"Canal autorizado: {sn.get('title')}  ({handle or 'sin @'})")
    print(f"Nombre del secreto en GitHub: {nombre_secreto}")
    print("Refresh token (cópialo completo, sin espacios):\n")
    print(tok["refresh_token"])
    print("\n" + "=" * 60)
    print("Si el canal NO es el que querías, no guardes este token y vuelve a correr el script.")


if __name__ == "__main__":
    main()
