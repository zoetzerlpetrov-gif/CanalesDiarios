# CanalesDiarios

Un Short diario por canal de YouTube, generado y subido de forma automática como **privado**. Tú lo revisas en YouTube Studio y lo cambias a público.

| Canal | Estado | Hora (Ciudad de México) | Flujo |
|---|---|---|---|
| @fuentedelasabiduria | activo (piloto) | 06:07 | `.github/workflows/sabiduria.yml` |
| @elrelojdelalma | activo (piloto) | 06:37 | `.github/workflows/reloj.yml` |
| @alchilenipica8288 | pendiente | — | — |
| @deliciasdemexico | pendiente | — | — |
| @cadadiaunlibro | pendiente | — | — |
| @AdivinaAdivinadorMx | pendiente | — | — |

GitHub a veces arranca los flujos programados con retraso, así que el video puede llegar más tarde de la hora indicada.

## Cómo funciona

1. **Tema del día.** Se toma del catálogo revisado (`catalogos/<canal>.json`) el siguiente tema que no ha salido en la vuelta actual. El historial está en `historial/<canal>.json`.
2. **Guion.** Lo arma con reglas fijas (`motor/<canal>.py`). No se usa IA para inventar datos.
3. **Voz.** Kokoro-82M (licencia Apache-2.0), igual que Brújula Diaria. Sabiduría usa la voz `em_alex` y Reloj la voz `ef_dora`.
4. **Imagen.** Una plantilla HTML por canal (`plantillas/`) con el logo, una paleta distinta cada día y tres disposiciones que se alternan. Playwright la graba cuadro por cuadro.
5. **Montaje.** ffmpeg une la voz, los efectos y una música de fondo propia (sintetizada, sin licencias de terceros). Formato: 1080×1920, menos de 58 s.
6. **Subida.** `motor/subir.py` comprueba que el token pertenezca al canal correcto y sube el video como privado. Declara voz sintética y que el video no es «hecho para niños».

## Secretos (Settings → Secrets and variables → Actions)

`YT_CLIENT_ID`, `YT_CLIENT_SECRET` y un token por canal: `YT_TOKEN_SABIDURIA`, `YT_TOKEN_RELOJ`, `YT_TOKEN_ALCHILE`, `YT_TOKEN_DELICIAS`, `YT_TOKEN_LIBRO`, `YT_TOKEN_ADIVINA`.

Cada token se obtiene con `herramientas/autorizar_canal.py`, que se corre en tu computadora una vez por canal.

## Generar un video a mano

GitHub → **Actions** → elige el canal → **Run workflow**. Opciones:
- **id:** fuerza un tema del catálogo (p. ej. `11:11` o `flp-4-13`).
- **forzar:** genera aunque ya haya video de hoy.

En local (con ffmpeg, Node con Playwright y Kokoro instalados):

```bash
python3 motor/generar.py reloj salida --id 11:11
```

## Pruebas

```bash
python3 -m pytest -q tests
```

## Licencias del contenido

- **Fuentes tipográficas:** Cormorant Garamond, Inter y Outfit, con licencia SIL Open Font License.
- **Versículos:** Reina-Valera 1909, de dominio público, con la ortografía actualizada.
- **Frases célebres:** citas breves con su obra de origen.
- **Textos de contexto y aplicación:** propios.
