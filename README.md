# CanalesDiarios

Un Short diario por canal de YouTube, generado y subido de forma automática como **privado**. Tú lo revisas en YouTube Studio y lo cambias a público.

| Canal | Estado | Hora (Ciudad de México) | Flujo |
|---|---|---|---|
| @fuentedelasabiduria | activo | 01:07 | `.github/workflows/sabiduria.yml` |
| @elrelojdelalma (La Hora del Alma) | activo | 01:37 | `.github/workflows/reloj.yml` |
| @AdivinaAdivinadorMx | activo | 02:07 | `.github/workflows/adivina.yml` |
| @cadadiaunlibro | activo | 02:37 | `.github/workflows/libro.yml` |
| @deliciasdemexico | activo | 03:07 | `.github/workflows/delicias.yml` |
| @alchilenipica8288 | activo | 03:37 | `.github/workflows/alchile.yml` |

GitHub a veces arranca los flujos programados con retraso, así que el video puede llegar más tarde de la hora indicada.

## Cómo funciona

1. **Tema del día.** Se toma del catálogo (`catalogos/`) la siguiente entrada que menos veces ha salido, empezando por lo aprobado. Lo rechazado nunca sale. El historial está en `historial/<canal>.json`.
2. **Guion.** Lo arma con reglas fijas (`motor/<canal>.py`). No se usa IA para inventar datos.
3. **Voz.** Kokoro-82M (licencia Apache-2.0), igual que Brújula Diaria. Sabiduría usa la voz `em_alex` y Reloj la voz `ef_dora`.
4. **Imagen.** Una plantilla HTML por canal (`plantillas/`) con el logo, una paleta distinta cada día y tres disposiciones que se alternan. Playwright la graba cuadro por cuadro.
5. **Montaje.** ffmpeg une la voz, los efectos y una música de fondo propia (sintetizada, sin licencias de terceros). Formato: 1080×1920, menos de 58 s (recetas: hasta 90 s). Si algún texto trae «null», «None» o «undefined», el video no se arma.
6. **Subida.** `motor/subir.py` comprueba que el token pertenezca al canal correcto y sube el video como privado. Declara voz sintética y que el video no es «hecho para niños».

## Cuántos días alcanza cada canal (meta: más de 10 años sin repetir)

| Canal | De dónde sale la variedad | Días distintos |
|---|---|---|
| Fuente de la Sabiduría | Versículos de la Reina-Valera 1909 y frases con fuente tomadas de Wikiquote, alternando un día cada tipo | ver `python3 -m pytest -q tests -k diez` |
| La Hora del Alma | 39 horas × 12 enfoques (amor, trabajo, dinero…) × 8 acciones, más 61 afirmaciones | 3,783 (10.4 años) |
| Adivina Adivinador | Un día «adivina la película» (3 pistas, Wikidata CC0, solo actores reales del reparto); al siguiente, 3 preguntas de cultura general con 3 opciones y 5 segundos cada una (`catalogos/trivia.json`, Wikidata + `catalogos/trivia_manual.json`). Las canciones quedaron fuera: en Wikidata el intérprete muchas veces es una versión o un invitado. | ver `catalogos/adivina.json` y `catalogos/trivia.json` |
| Al Chile, Ni Pica | 22 chiles (solos o en pareja) × 15 bases × método (cruda, tatemada, cocida, frita, picada) | 2,258 (6.2 años) |
| Delicias de México | 10 formatos × 12 proteínas × 12 verduras, más aguas frescas sin azúcar | 1,433 (3.9 años) |
| Cada Día Un Libro | Resúmenes escritos por el canal, por lotes que se aprueban | 46 (lote 1); crece por lotes |

Las pruebas `test_*_diez_años_sin_repetir` fallan si un cambio deja a un canal con menos de 3,653 días.

## Bocetos animados

Libro, Delicias y Al Chile muestran íconos de línea que se dibujan trazo a trazo, con una textura ligera de lápiz:
en la portada, junto a cada ingrediente, en cada paso y en las ideas del libro.

- Los íconos son de [Tabler Icons](https://tabler.io/icons) (licencia MIT, `plantillas/LICENCIA-tabler-icons.txt`) y están en `plantillas/iconos.js`.
- `motor/dibujos.py` elige el ícono con reglas fijas de palabras clave (por ejemplo «licúa» → licuadora, «chile» → chile). No se usa IA.
- Para agregar íconos: añade la regla en `motor/dibujos.py` y vuelve a correr `herramientas/construir_iconos.py` con la carpeta `icons/outline` del paquete `@tabler/icons`.

## Pinturas de fondo y dibujos de Adivina

- **Fuente de la Sabiduría** y **La Hora del Alma** ponen de fondo una pintura de dominio público (paisajes, ríos, cielos, flores, bodegones; sin personas) que se acerca despacio durante todo el video. Debajo hay un velo del color de la paleta para que el texto se lea.
  - Catálogo: `catalogos/pinturas.json`, armado con `herramientas/descargar_pinturas.py` desde la API abierta del Art Institute of Chicago (datos CC0, obras marcadas como dominio público).
  - La imagen se descarga al generar el video (`motor/pinturas.py`). Si falla la descarga, el video sale con el fondo de siempre.
  - El crédito («Imagen de fondo: título, autor, año…») se agrega solo a la descripción y aparece pequeño en la portada.
  - Cada canal recorre todo el catálogo antes de repetir una pintura (hoy 212, unos 7 meses). Para ampliar, vuelve a correr el script con más temas.
- **Adivina Adivinador** (cultura general) muestra un boceto según el tema de cada pregunta: película para Cine, matraz para Ciencia, moneda para Monedas… Sale del tema y nunca del texto de la pregunta, para no soplar la respuesta.

## Ficha del ángel (La Hora del Alma)

Después de la escena del ángel hay una pantalla «¿Quién es?» con su coro, lo que la tradición le atribuye y un dato curioso que se alterna (origen hebreo del nombre en Éxodo 14:19–21, versículo asociado o grados del zodiaco).
- Datos en `catalogos/reloj.json` → `angeles_info`. Coro y versículo vienen de la tabla de Wikipedia «Shem HaMephorash» (fuentes Rudd 2007 y Skinner 2006). El atributo es de la angelología popular moderna y varía entre autores.
- Por esta escena, La Hora del Alma puede durar hasta 70 s (`duracion_max_s` en `config/canales.json`).

## Verificación de sincronía (antes de subir)

`comun.verificar_sincronia` revisa cada video ya armado y, si algo falla, el flujo se detiene **sin subirlo** (queda en `SALIDA/verificacion.txt` y en el registro de Actions):
- imagen, voz y video final miden lo mismo que la suma de escenas (±0.06 s);
- ninguna voz queda recortada por el final de su escena;
- en escenas con cuenta regresiva (Adivina) no se oye voz mientras corre el conteo; el conteo empieza 0.4 s después de la voz y el 0 se queda 0.8 s antes de la respuesta.

## Tips de recetas y salsas

El tip de Delicias y Al Chile siempre corresponde a la receta del día. Cada tip está ligado a un componente en el catálogo (`tips`):
- Delicias: formato (tacos, sopa…), proteína, verdura, o fruta y extra si es agua fresca.
- Al Chile: método (cruda, asada…), base (jitomate, aguacate…), chile fresco o seco y nivel de picor. Las salsas crudas, picadas y la de aceite no reciben el tip de «3 a 4 días en el refrigerador».

## Aprobar el contenido

1. Abre la página **Mesa de aprobación** (enlace en la conversación con Claude). Aprueba con **A**, rechaza con **R**, salta con **→**.
2. Cuando quieras, pide a Claude «pasa mis aprobaciones». Claude lee tus decisiones y actualiza `catalogos/aprobaciones.json` con `herramientas/sincronizar_aprobaciones.py`.
3. **Aprobación automática** (activa desde el 2026-12-09): con `"_automatica": true` en `catalogos/aprobaciones.json`, todo lo que no tenga decisión cuenta como aprobado. Lo que rechaces en la Mesa sigue sin salir nunca. Para volver a la revisión manual, cambia ese valor a `false`.

Para regenerar los catálogos grandes:

```bash
python3 herramientas/descargar_rv1909.py /tmp/rv1909.json
python3 herramientas/extraer_wikiquote.py eswikiquote-latest-pages-articles.xml /tmp/frases.json
python3 herramientas/construir_sabiduria.py /tmp/rv1909.json /tmp/frases.json
```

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
- **Frases célebres:** citas breves con su obra de origen. Las del catálogo automático vienen de es.wikiquote.org (CC BY-SA 4.0), solo de autores fallecidos antes de 1926, y cada descripción enlaza a su página.
- **Textos de contexto y aplicación:** propios.

## Revisión diaria

`.github/workflows/revision.yml` revisa con `motor/revisar_dia.py` si los Shorts del día quedaron en `historial/` (solo se anotan cuando YouTube confirmó la subida).

| Hora (CDMX) | Qué hace |
|---|---|
| 04:53 | Si falta un canal y su flujo no está en cola ni corriendo, lo relanza una vez. |
| 06:23 | Si sigue faltando, abre un aviso (issue) con la etiqueta `revision-diaria` y el error de cada flujo. Si ya están todos, cierra los avisos abiertos. |
| 06:47 | Una tarea programada de Claude lee el aviso, diagnostica, relanza lo que sea pasajero y arregla el código con un PR que une sola si pasan las pruebas y no toca `.github/` ni secretos. Ningún video se hace público sin ti. |

Para revisar otro día a mano: Actions → «Revisión diaria» → Run workflow → modo `final` y la fecha.
