# fulbito-game-website

Sitio de **Fulbito: The Game** — fútbol arcade 7v7, gratis.
En vivo: **https://game.fulbito.futbol**

Sitio estático, sin build step. Se sirve tal cual desde GitHub Pages (branch `main`, root).

```
index.html      la one-page entera
css/            variables.css (tokens) + site.css
js/             releases.js (descargas, contador y eventos GA) + main.js (motion)
                + pelota3d.js (la pelota) + roster.js (filtros del álbum, foil de los
                cromos y la ficha) + equipos.js (la pizarra del DT)
vendor/         three.js (sólo lo usa la pelota 3D, se carga diferido)
assets/ball/    teamgeist.glb
assets/img/     capturas del juego (WebP)
assets/sedes/   los ocho estadios (WebP) + sedes.json (aforo, dueños, dónde va la final)
assets/roster/  retratos del plantel, 480x480 (WebP) + roster.json (la ficha)
assets/firmas/  los tres retratos grandes de las jugadas firma, 720x720
assets/brand/   mark de la pelota, favicons, og-image, fulbito.ico
assets/audio/   cuatro clips del relator
assets/video/   los tres clips de gameplay (ver abajo)
tools/          build_assets.py — regenera TODO lo binario de assets/
                regen_listas.py — reescribe las TRES grillas del index desde los JSON
```

## Cómo publicar un build nuevo del juego

**Desde el 9-nov-2026 (M299) las descargas son de itch.io** (https://rodrigoestrellac.itch.io/fulbito):
Windows y Mac se suben con butler (`game-unity/tools/pack_release.ps1 -Itch rodrigoestrellac/fulbito`),
Android va por la prueba de Play (`probar/`) y el navegador es https://jugar.fulbito.futbol/.
Publicar una versión nueva en la web = cambiar `VERSION` en `js/releases.js` y las dos
`data-rel="version"` de `index.html` (`build_assets.py` → `auditar_release` lo controla).
**Desde el 15-nov-2026 Windows baja de Microsoft Store**
(https://apps.microsoft.com/detail/9PC10NTNB83G, constante `STORE` en `js/releases.js`): es un
link fijo, no sale de ninguna API. El paquete de la tienda no muestra el cartel de SmartScreen y
se actualiza solo. La web ya no ofrece instalador `.exe` **ni zip para Windows** (desde el
23-nov-2026, M319, pedido de Rodrigo: «no hable de zip para windows, que lo mande directamente a la
microsoft store»): se fueron la fila «Windows portable» y el paso del cartel de SmartScreen
(`#paso-zip`). itch.io queda sólo para Mac. **`VERSION` sigue a la tienda**: se sube a mano cuando
un envío nuevo queda PUBLICADO en Microsoft Store (23-nov: M317; el M318 estaba en certificación).
Los releases de GitHub quedaron como histórico (hasta M293) y sólo alimentan el contador
de descargas. Lo que sigue en esta sección es el proceso VIEJO, por si se vuelve a GitHub.

```powershell
# 1) empaquetar (en el repo del juego, game-unity)
pwsh tools/pack_release.ps1 -Version M79

# 2) publicar (los assets salen de game-unity/dist/)
gh release create M79 -R rodrigoestrellac/fulbito-game-website `
  --title "Fulbito M79" --notes-file notas.md `
  dist/FulbitoSetup-M79.exe dist/Fulbito-M79-windows.zip dist/Fulbito-M79-mac.zip dist/CHECKSUMS.txt
```

`releases.js` reconoce los assets por nombre: `*Setup*.exe` → Windows instalador,
`*windows*.zip` → Windows portable, `*mac*.zip` → macOS, `CHECKSUMS.txt` → checksums.
Si cambian esos patrones, actualizar `js/releases.js`.

**Fallback**: si la API de GitHub falla o llega al rate limit (60 req/h por IP), la web
usa los datos hardcodeados en `FALLBACK` dentro de `js/releases.js`. Conviene actualizar
ese bloque cuando se publica una versión nueva (es una constante, 4 líneas).
Y con él, la versión y el peso que `index.html` trae escritos (`data-rel="version"` dos
veces, `data-rel="cta-peso"` una): son lo que ven Google, la vista previa de un link y
quien entra sin JS. `build_assets.py` (`auditar_release`) falla si no coinciden con
`FALLBACK`. El «Disco» de la tabla de requisitos es el juego **descomprimido** y se mide
a mano (M238: 987 MB → «1 GB»; M283e: 1720 MB → «2 GB»).

## ⚠️ El copy habla del JUEGO, nunca del estado del sitio

Regla dura, porque ya se coló tres veces: **nada de lo que se lee en la página puede ser
una nota de producción**. El visitante vino a ver un juego, no el avance de la obra.

Lo que hubo que sacar el 30-jul-2026:

- «Acá va el clip de una firma en acción» — un recordatorio para nosotros, publicado.
- «Ya están los veintiocho. El último en entrar fue Rober» — a nadie le importa el orden
  en que se hicieron los retratos.
- «28 retratados · álbum completo» — contaba **assets del sitio**, no jugadores. Ahora
  dice «26 de campo · 2 arqueros», que es un dato del juego.

El caso difícil es cuando el estado SÍ le sirve al visitante: «Beta — se empaquetó desde
Windows y no lo probó nadie en un Mac de verdad» se queda, porque es una advertencia que
cambia lo que la persona va a hacer. La diferencia no es el tema, es a quién le habla.

## Clips de gameplay

Tres de los cuatro huecos declarados en el HTML tienen clip (`data-video`); el de cajas sigue
con la foto. El `<video>` se monta encima de la captura, en la misma caja y sin salto de
layout; la captura se queda debajo como respaldo.

| archivo | sección | qué muestra | dura | de dónde sale | crop |
|---|---|---|---|---|---|
| `assets/video/hero.mp4` | hero | TIKI-TAKA–LA CULEBRA en el CAMP CATALÀ, plano cerrado (`FULBITO_CAMARA=video`): de mitad de cancha al remate | 13 s | `limpio4`, cuadros 2250-2640 | `1600:900:160:175` |
| `assets/video/gol.mp4` | El gol | el remate de lejos de Dientón, hasta que entra | 5,8 s | `limpio2`, cuadros 234-408 | `1600:900:160:175` |
| `assets/video/firma.mp4` | firmas | El Martillazo de cerca: el Vikingo con las trenzas rubias levanta el martillo, lo baja entre los rayos y el martillo pasa por AFUERA de la cara | 1,4 s | `martillo_m286` (31-oct, M286: el brazo se abre para que el Mjolnir no atraviese la cabeza, `AgarreMjolnir.cs`; Rodrigo: *"el martillo se superpone con la cara, eso no debe pasar"*), cuadros 617-657 grabados a 2560×1600 (con `FULBITO_RAFAGA_SOLO=haaland FULBITO_RAFAGA_VICTIMA=1 FULBITO_VIDEO=1`; arranca después del corte de cámara y termina antes de que entren cabezas por los bordes). El póster `img/martillazo.webp` es el cuadro 637 con el mismo crop y `firmas/el-vikingo.webp` el 637 en `840:840:857:480` | `1600:900:480:480` |

**Regrabados el 27-oct-2026 desde el build**, no con la Game Bar: el juego tiene un modo
video (`game-unity`, `MatchDirectorRafaga272.cs`) que avanza 1/30 s por cuadro y guarda
TODOS los cuadros en JPG, más un `eventos.txt` con el cuadro de cada gol. En pantalla el
partido se ve más rápido o más lento según cuánto tarde en guardar; el video sale a
velocidad normal.

- `FULBITO_RAFAGA_LIMPIO=1`: CPU contra CPU sin tocar la cámara ni forzar firmas, con el
  marcador. De ahí salen el inicio y el gol. Rodrigo, viendo la versión con firmas forzadas:
  *"hay algunos cambios de cámara que no pasan cuando juego"*.
- `FULBITO_RAFAGA_SOLO=haaland`: la firma de uno solo, con la cámara de cerca.
- `FULBITO_CAMARA=video`: plano cerrado para el inicio (Rodrigo: *"el video del hero debe ser con
  cámara de cerca"*). El modo CERCA del juego cierra poco; este achica el lente a la mitad y baja
  la cámara, siguiendo la pelota igual (`BroadcastCamera.acercarVideo`). Sólo existe para grabar.
- El crop saca el marcador y los carteles de arriba enteros (cortados a la mitad parecen un
  error de la página), y el gol corta antes de la píldora del goleador, que aparece abajo a
  la izquierda y el crop la partía.
- Las cajas quedan con la foto: en la grabación con cajas la cámara salta de toma en toma y
  no hubo un tramo limpio que mostrara una caja cayendo.

Además del archivo hay que agregar su nombre al array `CLIPS` de `js/main.js` (una línea).
Es a propósito: sondear con `HEAD` dejaba errores 404 en la consola.

### Cómo se graba

Game Bar (`Win+Alt+R`) o OBS, **1080p60 como mínimo**. Un tiempo de 15 minutos alcanza
para sacar los tres. Grabar **con audio** aunque los clips van muteados: sirve para ubicar
los momentos escuchando al relator.

⚠️ **La Game Bar viene de fábrica en 30 fps y encima pierde frames.** La primera grabación
salió con **27,6 fps reales** y espaciado de 15 a 50 ms — se veía a los saltos contra los
165 Hz del monitor. Se arregla en Configuración → Juegos → Capturas (ya no está en el
overlay `Win+G`): **Velocidad de fotogramas → 60 fps** y **Calidad → Alta**. Con eso la
misma máquina dio 53,9 fps y 59 Mbps. Conviene medirlo antes de cortar nada:

```bash
ffprobe -v error -select_streams v:0 \
        -show_entries stream=avg_frame_rate,nb_frames \
        -show_entries format=duration -of default=noprint_wrappers=1 crudo.mp4
```

`avg_frame_rate` es el dato: el `r_frame_rate` del contenedor **miente** (declaraba 120).
La captura del 12-ago-2026 dio **52,6 fps reales** con `r_frame_rate=120`. Los clips salen
igual a `-r 60` como el resto, para no tener dos cadencias distintas en la misma página.

### Capturas de pantalla de menús (`.pantalla`)

`assets/img/selector-equipos.webp` — la pantalla ELEGIR EQUIPOS, en LOS EQUIPOS. **No** va
recortada a 16:9 como las bandas: es un menú, y recortarlo se come justo la fila de arriba
y la de abajo. Clase `.pantalla`, con el ancho natural y un epígrafe en tiza.

⚠️ **Desde el 25-ago-2026 entra por `SHOTS`** (`captures/web_selector_still.png` →
`selector-equipos`) y no como `.webp` suelto en `assets/img/`. Es la misma razón que el
still del hero: un binario que el build no regenera es un binario que nadie puede rehacer
sin adivinar de dónde salió. El recorte se hace ANTES de dejarlo en `captures/`.

Dos cosas que hubo que sacarle, y que van a volver a aparecer en cualquier captura de menú:

- **El sello de build** abajo a la derecha (decía `vM176`, y el sitio publica M174). Es una
  nota de producción publicada — mismo pecado que la sección de más arriba.
- **La barra de ayuda del menú principal**, que se filtra abajo de la del selector. Es del
  juego, pero se lee como un error de render.

Las dos se van con `crop=2304:1348:0:0`. Y conviene sacarla de la **grabación**, no de un
screenshot del reproductor: el JPG que llegó tenía la barra de controles encima.

**Las dos volvieron a aparecer en la captura de M210** (2478×1534, 25-ago), o sea que no
son una casualidad de aquella toma: son cómo se ve la pantalla. Ahí el corte fue
`2478×1476 desde 0,0` — la barra dorada del selector termina en `y = 1474` exacto, medido
recorriendo la columna del medio, no a ojo:

```python
im = Image.open("selector equipos.jpg").convert("RGB")
for y in range(1440, 1500): print(y, im.getpixel((1239, y)))   # el oro es (200,169,78)
im.crop((0, 0, 2478, 1476)).save("game-unity/captures/web_selector_still.png")
```

### ⚠️ Lo que hay que mirar ANTES de cortar (capturas del 12-ago-2026)

Los cuatro clips salen de **dos** grabaciones distintas del 12-ago: `16-44-43` (7:10) da el
hero, el gol y las cajas; `18-29-07` (3:54) da la firma. Cuando llega un timestamp hay que
preguntar de cuál, porque los dos archivos empiezan en 00:00 y los rangos se parecen.

Y los timestamps que llegan «del 5:12 al 5:20» casi nunca son la toma. En esas capturas:

- **La cámara se mueve adentro del rango.** El colectivo estaba pedido de 5:12 a 5:20 y
  recién entra en cuadro a los **5:14,2**. Sacar una tira de contacto del rango (un frame
  por segundo) antes de cortar cuesta diez segundos y ahorra rehacer el clip.
- **Los primeros segundos son la placa de formaciones.** El «gameplay desde 00:07»
  arrancaba con el cartel FULBITO / PARTIDO AMISTOSO: el juego empieza a los **09 s**.
- **Hay frames oscuros.** A los 14,5 s la pantalla se oscurece porque alguien carga una
  firma. En un loop de fondo eso es un parpadeo.
- **La cámara se abre.** De los 18 s en adelante entra media tribuna, que es justo lo que
  no queremos en el hero.
- **El póster no siempre conviene sacarlo del clip.** Para el hero sí (es la regla). Para
  el gol no: el frame 0 del clip nuevo es un plano lejano con media tribuna, y la foto que
  ya estaba — desde atrás del arco, con el arquero — cuenta mejor la sección. Lo mismo con
  la foto de la caja sorpresa: en esta grabación la caja siempre queda chica y lejos.
- **La firma cortada trae OTRA firma de fondo.** En el clip del Martillazo se ve una torre
  blanca a la derecha: es «La Cerca», que alguien tiró un segundo antes. Es gameplay real
  y el epígrafe habla del martillo, así que queda — pero conviene saberlo antes de que
  alguien pregunte qué es esa escalera.

### El crop del hero bajó a `1500:844:400:280`

El `1600:900:352:215` del hero viejo mete **público** arriba, y en un teléfono eso ocupa el
primer 15 % de la pantalla — `object-fit: cover` sobre un contenedor alto y angosto recorta
en HORIZONTAL, así que se ve el alto completo del cuadro y `object-position` en Y no
arregla nada. La ventana bajó hasta que arriba queda sólo la línea de carteles, que hace
de horizonte. El piso lo pone el **minimapa del HUD, que arranca en y≈1125**: 280+844=1124
pasa por un píxel. Si alguna vez se sube el alto del crop, mirar el borde de abajo.

### El cartel de la jugada y la píldora del jugador se pisan

El crop del gol (`y=155`) parte al medio la píldora del jugador que manejás, que en esta
captura cae en **y≈152-175**, justo abajo del marcador (que termina en y≈148) y encima del
cartel de la jugada (y≈165-190). No hay corte que deje el cartel y saque la píldora: se
pisan. Para el clip de cajas la ventana subió a **y=138**, que deja las dos enteras y el
marcador afuera.

### Cómo se cortan

```bash
ffmpeg -ss 00:02:16.8 -t 5.4 -i crudo.mp4 -an -c:v libx264 -preset slow -crf 26 \
       -pix_fmt yuv420p -vf "crop=1728:972:288:155,scale=1280:720" -r 60 \
       -movflags +faststart assets/video/gol.mp4
```

Dos cosas que no son obvias:

- **El `crop` saca el HUD.** El juego no tiene tecla para ocultarlo, y medio marcador
  cortado por el `object-fit: cover` se lee como un error de la página. `1728:972:288:155`
  deja afuera el marcador (termina en y=150), el minimapa y las barras de abajo, y
  **conserva los carteles** («¡¡GOLAAAZO!!», «¡EL MARTILLAZO!»), que empiezan justo
  debajo. El hero y la banda de firmas llevan recortes más cerrados —`1600:900:352:215` y
  `1400:788:452:250`— porque ahí no hay cartel que valga la pena preservar y sí está la
  píldora del jugador que manejás, que pegada al borde se lee como cortada. En la banda de
  firmas el epígrafe ya nombra la jugada, así que el cartel del juego sobraba.
- **El monitor es 16:10** (2560×1600), así que la grabación sale 16:10 y el `crop` la
  lleva a 16:9. No es que la captura esté mal encuadrada.

No hace falta generar un `.jpg` de póster: `montarVideos` usa como `poster` la `<img>` que
ya está en el HTML, que además ya está descargada. Un `.jpg` aparte sería una request de más.

⚠️ **El still del hero sale del mismo clip** (`captures/web_hero_still.png`, con el mismo
crop) para que no se vea el salto de encuadre cuando entra el video.

⚠️ **Y el still HAY QUE REGENERARLO EN `game-unity/captures/`, no en `assets/img/`.**
`assets/img/cancha-noche.webp` lo escribe `build_shots()` desde ese PNG en cada corrida
del build. El 12-ago-2026 se cambió el hero editando sólo el `.webp`, y el primer
`build_assets.py` que corrió después (13-ago) lo pisó con el encuadre viejo sin decir
nada. El comando es el que está arriba, y después el build:

```
ffmpeg -y -ss 9.5 -i "<grabacion>" -frames:v 1 -vf "crop=1500:844:400:280"        game-unity/captures/web_hero_still.png
```

## ⚠️ Chequeo de marcas — OBLIGATORIO antes de publicar cualquier imagen o video

Nada donde se lea una marca registrada puede publicarse. El caso testigo fue `rc3b`
(Rober): tenía **el escudo del Real Madrid y el logo de adidas horneados en la textura**,
y por eso estuvo fuera del álbum hasta que se re-texturizó el 30-jul-2026. Que un modelo
ya se haya revisado una vez no sirve de nada — las texturas cambian.

Antes de commitear una imagen o un video nuevo:

1. Abrirlo y **hacer zoom a las camisetas**, una por una.
2. Si aparece un escudo o logo real → descartar la toma (o rearmar los equipos sin ese
   modelo antes de capturar).
3. **Nunca** publicar `captures/kitroster.png` ni derivados.
4. En el copy, alt-texts y **nombres de archivo**: sólo los apodos in-game
   (EL VIKINGO, IL CAPITANO, EL MOTORCITO…), nunca los apellidos reales.
5. **Y tampoco decirlo sin nombrarlo.** No alcanza con no escribir el apellido: el copy
   no puede afirmar que los planteles son de jugadores reales. Los subtítulos de las
   ligas decían *"el nombre es inventado, el plantel es el de verdad"* y *"los países,
   armados con los que de verdad juegan ahí"* — dos renglones afirmando justo lo que
   los otros cuatro puntos evitan (Rodrigo, 26-ago-2026: *"no digas que el plantel es de
   verdad"*). Ahora las tres líneas van sobre el mismo eje —**de qué se trata cada
   grupo**, no quién lo integra— y por eso las TRES cambiaron y no sólo las dos que
   sobraban: si una dice "los inventados" y las otras callan, el contraste lo dice igual.

La textura de `rc3b` se limpió el 30-jul-2026 y Rober entró al álbum. Se verificó con
zoom sobre el render, no sobre la palabra de nadie: la limpieza de una textura no exime
del chequeo.

## Deploy

Push a `main` → GitHub Pages deploya solo. Custom domain `game.fulbito.futbol` (CNAME en
el repo) + Enforce HTTPS. DNS: `CNAME game → rodrigoestrellac.github.io` en `fulbito.futbol`.

## De dónde salen las capturas — y por qué las primeras estaban mal

Las tres capturas que estuvieron publicadas hasta el 30-jul-2026 (el fondo del hero,
"El gol" y la banda de jugadas firma) salían de `PocSetup.SimPostFxAB`, que es el
**A/B de post-proceso**: abre la escena en modo editor y renderiza. En modo editor no
corre el loop de Unity — ningún `Animator` tickea, el director no avanza y la física
está quieta. O sea que esas capturas mostraban la escena **congelada en su pose de
bind**, y por eso:

- todos los jugadores en T-pose,
- el arquero parado en vez de volando,
- nadie pateando,
- y la pelota en el punto del medio: la sección "El gol" no tenía ni un gol.

Encima eran de 720p (el resto ya estaba en 2560x1440), así que además se veían blandas
en pantalla retina. Las dos cosas se leían juntas como "está pixelado", pero eran dos
problemas distintos y el grave era el primero.

Ahora salen de **`PocSetup.SimWeb`**, que corre el partido de verdad — el mismo loop
que `SimMatch`: tickea el director, simula la física a mano y llama `Animator.Update`
uno por uno — y dispara **atado a lo que pasa** en vez de a un frame fijo:

```
Unity.exe -batchmode -quit -projectPath <FulbitoPenales> -executeMethod PocSetup.SimWeb
```

Deja unas 40 capturas en `captures/web_*` a 2560x1440 con MSAA 8; sirven tres. Los
grupos son `web_tiro_*` (remate en vuelo: el único instante donde el arquero está
estirado de verdad), `web_golazo_*` (la ráfaga alrededor del gol), `web_tv_*` (el plano
de transmisión, para el hero) y `web_cerca_*` (contrapicado).

⚠️ **`SimWeb` no es reproducible frame a frame.** Usa un seed fijo, pero la física
y la evaluación de animaciones no son deterministas entre corridas: dos ejecuciones
del mismo código dan el mismo partido a grandes rasgos y fotos distintas. O sea que
`web_tv_08.png` **no es un identificador estable** — el PNG elegido es la fuente de
verdad, no su nombre. Si hace falta rehacer el sitio tal cual está, no alcanza con
volver a correr el sim.

⚠️ **Al elegir, descartar los frames de saque.** Con el juego detenido el blend tree
queda en `Speed = 0` y los jugadores aparecen con los brazos en cruz. Hay que quedarse
con frames de **pelota en movimiento** — se chequea con zoom, igual que las marcas.

Las que se eligieron están en `SHOTS`, en `tools/build_assets.py`. Las `m15_menu_bg`,
`m3_save_5` y `m7_match_mid` vienen de otros sims que ya corrían el juego y están bien.

## Los retratos del álbum

Salen de `captures/<tag>_check_front.png`, que hasta julio de 2026 se hacían **a mano**
en Blender durante el riggeo de cada modelo. Los cinco modelos que se integraron después
(Dinho, El Motorcito, Samu, Zlatan, El Pupi) nunca tuvieron el suyo, y en la web eso se
veía como huecos en el álbum. Ahora los genera un script:

```
blender -b --factory-startup -P assets-src/render_check_front.py        # los que faltan
blender -b --factory-startup -P assets-src/render_check_front.py -- zizou   # uno puntual
```

El recorte del busto **se mide** sobre cada render (`ventana_del_busto`) en vez de usar
una ventana fija en píxeles, así conviven los renders viejos y los nuevos en la misma
grilla sin descuadrarse.

Rober fue el último de los 28 originales: su modelo (`chibi_rc3b`) era el único con el
escudo y el logo horneados, y entró cuando se re-texturizó.

### ⚠️ El álbum se DERIVA del juego (3-ago-2026) — antes era una lista a mano

**El álbum se había quedado en 28 jugadores mientras el juego tenía 50, y nadie lo
notó.** Faltaban los DOCE de M92 (desde el 1-ago) y los DIEZ de M94. La causa era que
`ROSTER` en `tools/build_assets.py` se escribía a mano: una lista que tiene que decir lo
mismo que otra y que nada comparaba. Es el mismo bug que en el repo del juego costó a La
Tortuga (`BluePoolIds` vs. los cuerpos de la escena, M92g), y falla igual de mal — **en
silencio**, porque un álbum incompleto se ve tan bien como uno completo.

Ahora los candidatos **salen del juego** (`MatchTuning.BluePoolIds` + `GkPoolIds`) y el
slug se **deriva de `NombreDe`**. Sumar un jugador al juego lo mete en la lista solo.

**Pero no se publica solo, y eso es deliberado.** El chequeo de marcas de más arriba es
manual a propósito: si el álbum fuera 100% automático, un modelo nuevo con el escudo de
un club se publicaría sin que nadie lo haya mirado — cambiaríamos un bug silencioso
(falta gente) por uno peor (se publica lo que no se revisó). Por eso son **dos piezas**:

1. la lista se deriva del juego;
2. cada id tiene que estar en **`APROBADOS`**, que es la firma de *"yo miré este retrato
   con zoom"*.

Un id sin aprobar **no se publica** y el script **avisa fuerte y termina con error**, en
vez de faltar calladito. Lo mismo si a alguien le falta el `<li>` en `index.html`:
generar el `.webp` no alcanza — sin la figurita en el HTML, en el sitio no se ve.
`auditar_album()` compara **las tres listas** (plantel del juego · `APROBADOS` · grilla
del `index.html`) al final de cada corrida.

⚠️ **`SLUGS_CONGELADOS`**: los slugs ya publicados son URLs vivas. Como el slug ahora
sale de `NombreDe`, cambiarle el apodo a un jugador en el juego renombraría su archivo y
rompería enlaces y SEO sin que nadie lo pida. Los 28 publicados quedan congelados: si la
derivación deja de coincidir, el script lo dice y sigue publicando el viejo. Renombrar
una URL tiene que ser una decisión, no un efecto secundario.

**Estado: los 91** (77 de campo + 14 arqueros), al 25-ago-2026 (M210). El último en
entrar fue **EL GUAJE** (M206), que llegó porque LA FURIA necesitaba un sexto español.
Mismo chequeo sobre su `_check_front.png` recién rendereado, con zoom al torso a 900 px:
camiseta bordó LISA —kit pintado, como el de `trencinho`, no el magenta de Meshy—, short
blanco, sin escudo ni sponsor.

⚠️ **Y su alta cazó un bug del juego, por segunda vez con el mismo mecanismo.** El build
se plantó con «sin firma: guaje»: `guaje` comparte el `case` de `tommy` (los dos tienen
LA PISTOLA desde M206) pero le faltaba la entrada en el switch del HUD de
`MatchDirector.cs`, así que **en el juego salía con el genérico «SUPER (SHIFT+tiro)»**.
Es exactamente lo que pasó con `ashley` y `lili` el 18-ago. Al compartir un `case` hay
que agregar la línea del HUD igual — se arregló en el repo del juego.

Antes, al 19-ago-2026 (M196): los 90 (76 de campo + 14 arqueros). Los cinco
de M196 pasaron el mismo chequeo: kit magenta liso, short blanco, sin escudo ni
sponsor.

Antes, al 18-ago: los 85. Los DIECISÉIS de
M194/M194b/M195/M195b-c entraron con el mismo chequeo: kit magenta liso de Meshy,
short blanco, sin escudo ni sponsor. Los cuatro arqueros nuevos llevan el guante
rojo/negro de Meshy, con un garabato claro en el nudillo que no es una marca
legible — y que igual queda FUERA del recorte del busto, que corta arriba de los
hombros.

⚠️ **Los slugs ya no llevan apóstrofo** (18-ago, D'ARTAGNAN → `dartagnan`): el slug
es a la vez nombre de archivo y fragmento del deep-link `#cromo/<slug>`, y una
comilla obliga a escaparlo en los tres lugares. Ninguno de los 28 congelados tenía,
así que no renombró nada publicado.

Los 22 que entraron el 3-ago pasaron el chequeo de marcas con zoom al torso: todos con el kit magenta liso de Meshy, sin escudo
ni sponsor. El único que asustaba era **El Faraón** por las rayas azul/oro — pero es el
**nemes**, el tocado de faraón, no una camiseta. Iceman y El General (M111, 5-ago)
pasaron el mismo chequeo: kit magenta liso los dos.

### La grilla va EN EL ORDEN DEL JUEGO (5-ago-2026)

Cada cromo muestra su número (`figu__num`, lo pone roster.js) y el número es el índice
en `BluePoolIds` + `GkPoolIds` — el orden del juego, con los arqueros al final. La
grilla del HTML está en ESE orden: con números visibles, un álbum desordenado se lee
como un error. Si se agrega un jugador, su `<li>` va donde el juego lo ponga (o sea:
regenerá la grilla, no la agregues al final "para que quede cerca").

### roster.json — la ficha con los stats del juego (5-ago-2026)

Al tocar un cromo se abre una **ficha** (dialog nativo, roster.js) con la jugada firma,
una descripción y los ocho stats del jugador. Nada de eso está escrito a mano:

- **stats**: `build_assets.py` parsea los `P("id", …)` de `MatchTuning.cs` — con la
  compresión del techo de velocidad de M65 replicada, porque el multiplicador escrito no
  es el que juega — y los normaliza a 40–99 con min-max por atributo sobre el plantel.
- **firma por jugador**: sale del switch del HUD en `MatchDirector.cs`
  (`"id" => "LA FIRMA (F)"`), la única lista del juego que las nombra todas. (La web
  decía que El Kuni tenía "El Fenómeno"; su firma es "EL KUNI". Ese bug ya no puede
  volver.)
- Todo va a `assets/roster/roster.json`, que se regenera en cada corrida.

Lo único editorial son las **descripciones de las 39 firmas** (`FIRMAS_DESC` en
`js/roster.js`): el juego no las tiene escritas. Citan números de `MatchTuning.cs` —
si una firma cambia de duración o radio, esa línea se toca a mano.

⚠️ `roster.js` se carga con `type="module"` a propósito: aísla el scope (main.js ya
declara `menosMovimiento` y un segundo `const` global rompería TODO el JS de la página
con un SyntaxError).

Para agregar un jugador nuevo al álbum:

```
# 1) el retrato, en el repo del juego
blender -b --factory-startup -P assets-src/render_check_front.py -- <id>
# 2) MIRARLO CON ZOOM (escudos, sponsors) y recién ahí sumarlo a APROBADOS
# 3) el <li> en index.html   ·   4) correr build_assets.py: tiene que dar VERDE
python tools/build_assets.py
```

## Los equipos — el catálogo, la pizarra y los escudos (12-ago-2026)

Desde M153 el juego se juega POR EQUIPOS: un catálogo de 37 (27 hasta M195b, 31 hasta M196,
35 hasta M206) con nombre, concepto,
formación, arquero y barras VEL/FUE/PRE/DEF. La sección LOS EQUIPOS del sitio se deriva
entera del juego, con el mismo contrato que el álbum:

- **`assets/equipos/equipos.json`**: `build_assets.py` parsea `Equipos.Catalogo`,
  `EscudoId`, `AbrevId` y `MatchTuning.Formations` (con los SLOTS reales de cada
  esquema — de ahí sale la mini-cancha de la ficha, no de un dibujito).
- **Las barras se RECALCULAN** con la réplica exacta de `Equipos.Barra()`. Verificada
  contra la salida real de `PocEquipos.SimEquipos`; si dudás, corré
  `tools/verificar_barras.py` con un log fresco — un DIFF ahí significa que la réplica
  quedó vieja.
  ⚠️ **M213 cambió la fórmula entera y son CUATRO barras.** Entró DEFENSA (`marca` pura,
  el noveno atributo) porque las tres viejas eran tres formas de medir atacar, y se fue
  el z-score: ahora cada eje se mapea contra un rango FIJO (`AnclaLo`/`AnclaHi`, clamp
  5–99). Las anclas y los diales se **leen** de los `.cs`, nunca se copian.
  ⚠️⚠️ **Y la réplica va en `float32`.** El juego es C# con `float` de 32 bits de punta
  a punta; hacer la cuenta en `double` daba 35/37 — EL SCRATCH y LA CANTERA caían del
  otro lado del `.5` al redondear. Eso no se ve como un error, se ve como un punto de
  barra. Si algún día se toca `_eje` o `barras_del_catalogo`, cada constante va envuelta
  en `f32()`: numpy promueve a float64 en cuanto se mezcla con un float de Python.
- **Escudos**: `Resources/Escudos/*.png` → `assets/equipos/*.webp`. Mismo mecanismo de
  chequeo de marcas que el álbum: cada slug tiene que estar en `ESCUDOS_APROBADOS` o el
  build termina en error. Son las parodias de `gen_escudos.py`; la regla es que el
  escudo dibuja el CONCEPTO, nunca la marca de un club real.
- **La grilla va PARTIDA EN LAS TRES LIGAS del juego** (25-ago-2026): `LigaNombre` +
  `LigaDe` se parsean como un arreglo paralelo más —con el mismo chequeo de largo que
  `EscudoId`— y `equipos.json` guarda `liga` por equipo y `ligas` con los nombres. El
  orden de las ligas es el del juego (EQUIPOS · SELECCIONES · COMBINADOS FULBITO, que es
  el que cicla el selector), **no alfabético ni por tamaño**.
  ⚠️ **Adentro de cada liga manda el orden del catálogo, y `equipos.json` NO se reordena**:
  el número que muestra la pizarra es el índice en `Equipos.Catalogo` y `copa.json` guarda
  ESOS índices. Agrupar es una decisión de render, no del dato.
  ⚠️ Y son TRES `<ul class="equipos">`, no uno: `js/equipos.js` usa `querySelectorAll`
  desde entonces. Con `querySelector` se cableaban sólo las 15 de la primera liga y las
  otras 22 quedaban sin pizarra — sin un solo error en consola.
- **La línea de cada liga** (`LIGA_QUE` en `regen_listas.py`) es lo único editorial de la
  sección, y sale del comentario "EL CRITERIO ES DE ORIGEN, NO DE CALIDAD NI DE ESTILO"
  de `Equipos.cs`. Una liga nueva sin línea **termina el script con error**, en vez de
  publicar el título pelado.
- **La grilla es estática** (barras incluidas, con `--v` inline): sin JS se ve todo.
  `js/equipos.js` (module, como roster.js) sólo AGREGA la pizarra: el dialog con la
  formación real y los retratos del álbum parados en sus slots.
- `auditar_equipos()` grita si un equipo no tiene tarjeta en el HTML, si un id del
  catálogo no tiene retrato aprobado, o si hay escudos huérfanos.
- **Y grita si la tarjeta MIENTE** (`_tarjeta_desfasada`): compara nombre, concepto,
  formación, arquero y la barra VEL del `<li>` contra `equipos.json`. Esto no existía
  hasta el 13-ago-2026, y por eso el sitio publicó durante semanas **cuatro formaciones
  viejas** (POTRERO, MILLONETAS, LA VIEJA SEÑORA, LES PARISIENS), un equipo con el
  **nombre viejo** (BOKE JRS, que en el juego ya era ATLÉTICO XENEIZE) y LA CANTERA con
  *"Manuelito al arco"* cuando su arquero es PINOCHO. Ninguno de esos errores rompe
  nada: la página se ve perfecta, sólo dice cosas falsas. **El texto de una tarjeta
  envejece igual que un número, y a mano no se nota.**

⚠️ **M317 (22-nov-2026): los nombres y las firmas también viven en partials.** `NombreDe` delega en
`NombreDe317` (`Nombre317`, MatchTuning317.cs) y la firma de los que la comparten sale de
`PoderDe` → `PoderPrestado294`/`PoderPrestado317` (el id del dueño). El build lee ahora todos los
`static string Nombre*(string id) => id switch` y `PoderPrestado*` de los `MatchTuning*.cs`; sin
eso la pizarra publicaba «Arqrey al arco» y tres SAMURÁI quedaban «sin firma» en roster.json.

Para un equipo nuevo en el juego: correr `build_assets.py`, mirar el escudo nuevo con
zoom, sumarlo a `ESCUDOS_APROBADOS`, correr `tools/regen_listas.py` y volver a correr el
build hasta que dé verde (el build dice exactamente qué falta).

Los dos escudos de M206/M210 pasaron el chequeo, ninguno con texto: `furia` = un toro
dorado embistiendo sobre rojo con banda roja y oro (iconografía nacional, no el escudo de
la federación, que va con corona y siglas); `colchoneros` = rayas rojas y blancas con
banda azul y un CANDADO al medio — el colchón y el candado, que son los dos apodos, y no
el oso con el madroño del club real. Mismo criterio que `boke` y `millonetas`: los colores
de la camiseta sí, la marca no.

**Corrida del 25-ago-2026 (M210): 37/37 exactos** (35/35 el 19-ago, 31/31 el 18-ago)
contra `PocEquipos.SimEquipos`
(`tools/verificar_barras.py`). **Corrida del 26-ago-2026 (M213): 37/37 exactos en las
CUATRO barras.**

⚠️ Hasta M213 había que correrlo cada vez que entraba gente al pool, porque las barras
eran z-scores: al pasar de 55 a 71 jugadores se movieron **las 31**, incluidas las de
equipos que nadie tocó. Eso se terminó con la escala absoluta. Lo que sigue en pie es
correrlo cuando cambie la FÓRMULA —los pesos de un eje, las anclas, `ArcadeMul`,
`PaceTopMul`—, que es cuando la réplica de Python puede quedar vieja en silencio.

Los cuatro escudos de M195b/c pasaron el chequeo: `beatles` (cuatro siluetas
mop-top alrededor de una pelota — dibuja la BANDA, no el escudo del club de la
ciudad), `leones` (tres cabezas de león doradas, heráldica inglesa genérica, mismo
criterio que `culebra` con el biscione), `bleus` (el gallo galo con la banda
tricolor, emblema nacional, sin hexágono ni siglas) y `artilleros` (DOS cañones
cruzados con balas: el escudo real de los Gunners es UN cañón solo y lleva el
nombre escrito).

⚠️ **El `concepto` de un equipo también se re-escribe, y casi siempre para SACAR
una marca.** El 19-ago el juego cambió cuatro y la web venía publicando los
viejos: «el United de los 2000» → «los diablos de los 2000»; «la MNM: Messi, Ney
y Mbappé» → «la MNM: la Pulga, Ney y la Tortuga»; «Anfield: dos atrás…» → «dos
atrás…»; «Vieira y Thuram atrás» → «Patricio y Lili atrás». O sea: los nombres
reales que el juego se sacó de encima seguían **publicados en el sitio**. Por eso
las 35 tarjetas se REGENERAN desde `equipos.json` en cada pasada, en vez de tocar
sólo las que el build señala.

Los cuatro escudos de M196 (`mannschaft`, `naranja`, `bavaros`, `aristocratas`)
dibujan heráldica nacional o regional — águila federal, león rampante neerlandés,
rombos de Baviera — que es dominio público y no la marca de la federación. El más
al límite es `aristocratas`: toma el vocabulario (cetro, rosa blanca, azul y oro)
del club de Londres pero no su león ni el disco, y va sin nombre.

## Las tres grillas se REGENERAN, no se editan (`tools/regen_listas.py`)

El álbum, el catálogo de equipos y las sedes son HTML estático a propósito: sin JS la
página se ve entera. Pero eso las vuelve **tres listas que tienen que decir lo mismo que
el juego**, y a mano se desincronizan en silencio — ya pasó con cuatro formaciones, un
nombre de equipo, la firma de EL CEREBRO y cuatro conceptos de los que el juego se había
despegado justamente para sacar un nombre real.

```
python tools/build_assets.py     # 1) los JSON y los binarios, desde game-unity
python tools/regen_listas.py     # 2) los <li> de las tres grillas, desde los JSON
python tools/build_assets.py     # 3) tiene que dar VERDE
```

⚠️ **Se regeneran LAS TRES ENTERAS**, que es barato y no depende de acordarse de nada.
(Hasta M213 era además obligatorio: las barras eran z-scores y un jugador nuevo movía
las 37 tarjetas. Con la escala absoluta, una tarjeta sólo cambia si cambió ESE equipo.)
`regen_listas.py` reescribe sólo lo que hay
entre `<ul>` y `</ul>`; el copy editorial (bajadas, contadores, secciones) sigue siendo a
mano y hay que revisarlo aparte — es el que envejece sin que nada grite.

## Las sedes — los ocho estadios (25-ago-2026)

`Estadios.Todos` en el juego. Se deriva igual que el catálogo: `build_assets.py` parsea
nombre, concepto y aforo, resuelve el `sede = Estadios.X` de cada equipo para saber quién
juega de local en cada una, y escribe `assets/sedes/sedes.json` + los ocho WebP.

Tres números que a mano envejecen y que ya cambiaron una vez cada uno:

- **El aforo no es capacidad de folleto.** Es la gente que el sembrador pone de verdad y
  que `AuditarSedes` cuenta colgando de la sede (4 vértices = 1 persona). EL MONUMENTO
  pasó de 30 163 a 34 483 sin que se tocara el modelo: se sembró más denso.
- **Quién juega de local** sale de `Equipo.sede`, así que un equipo nuevo se reparte solo.
- **Dónde se juega LA FINAL no está escrito en ningún lado**: es `Estadios.MasGrande`, la
  sede jugable con más aforo. Ya se mudó dos veces (Catedral → delle Curve en M176 →
  MARACUYÁ en M207) y las dos por un número, no por una decisión. Lo mismo el POTRERO con
  `MasChica`. Por eso las dos chapas de la sección salen del JSON y no del HTML.

**Las tarjetas van ordenadas por aforo, de mayor a menor, y ese orden ES el contenido**:
puestas así, la primera y la última cuentan esas dos reglas sin escribirlas. La reglita
de abajo del número es el aforo contra el de la más grande, con la misma técnica que las
barras de los equipos (un `--v` inline, cero JS): sin ella los números se leen todos
parecidos, y el punto de tener ocho canchas es que EL MUNICIPAL entra **nueve veces**
adentro de MARACUYÁ.

⚠️ **El chequeo de marcas acá es distinto y peor que el de las camisetas.** Tres de los
ocho estadios llegaron con el nombre de un estadio REAL pintado en la fachada, en los
palcos, en seis murales y en la pantalla, y se despersonalizaron a mano en el repo del
juego (`assets-src/bodegon_fbx.py`, `monumento_fbx.py`). O sea que no alcanza con mirar
la ropa: hay que **leer el estadio** —fachada, cartel del acceso, pantalla y carteles
perimetrales— antes de publicar la foto, y recién ahí sumar el slug a `SEDES_APROBADAS`.
Lo que se lee en las ocho de hoy es todo del juego: `FULBITO STADIUM`, `STADIO DELLE
CURVE`, `BODEGÓN XENEIZE`, `EL MONUMENTO`, `PUERTA LA HINCHADA`, y trapos que dicen
FULBITO / LA BANDA / AGUANTE.

### La foto: `sede_<slug>_web.png`, y el ángulo se MIDE

Las `_tv` y `_aerea_cruce` están encuadradas sobre la cancha, que es igual en las ocho, y
ahí las sedes se vuelven indistinguibles. Pero la `_aerea` tampoco servía, y el motivo
vale la pena: **es el arranque del vuelo de la ceremonia, o sea el MISMO acimut para las
ocho**. Rodrigo, mirando la primera versión de la sección: *"la visual del Bodegón
Xeneize debería ser desde el otro lado"*, *"en Old Road no se ve la cancha"* — y las dos
cosas son la misma cosa: el Bodegón es una herradura y Old Road tiene UNA tribuna alta
con techo, así que un ángulo fijo entra por la pared en una y por el alero en la otra.

`PocEstadios.CapturarSedes` (M211) agrega la `_web`, que **no elige el ángulo: lo mide**.

- **El lado**: muestrea vértices de la sede en 24 sectores y entra por el más BAJO. Se
  muestrean vértices y no `renderer.bounds` porque un bowl procedural es UN mesh y su
  caja abarca los cuatro lados — con bounds, las tres sedes de `Bowl` habrían dado
  siempre el mismo acimut.
- **La altura**: por cada sector se guarda el máximo de `y/d` —la pendiente que ese
  sector le come a la visual desde el medio de la cancha— y la cámara se eleva 25 % por
  encima de eso. No es lo mismo que el punto más alto: *un alero de 10 m a 30 m tapa más
  que una torre de 40 m a 200 m*. Con piso de 20° (el Municipal es tan chato que pedía 7°
  y salía de perfil) y techo de 55° (más que eso es un cenital y se pierde la silueta).
- **La distancia**: del radio del bowl, que es la MEDIANA de las distancias a esos puntos
  empinados. No del bounds: los cinco FBX traen explanada, plaza o contenedores adentro
  del modelo y la primera corrida los dejó como maquetas a 290 m.

Los números de cada sede quedan en el log (`acimut · radio del bowl · borde bajo ·
pendiente · cámara`), así que si una foto sale mal se ve POR QUÉ salió mal.

⚠️ **M318 (23-nov-2026): RAPA FÚTBOL y LA PARED AMARILLA salen del VUELO, no de la órbita.** En el build
M318 la órbita de `FULBITO_FOTO_SEDE` de las dos sedes nuevas queda ADENTRO de la cancha (no tienen radio en
`Mundo268.radios`), así que las 16 `orbita_*` son pasto. Las fotos son `vuelo_10` (RAPA) y `vuelo_08` (LA PARED),
con `FULBITO_HORA=ATARDECER`, copiadas a `game-unity/captures/m318/web/` y cableadas en `SEDE_FOTO_DE`.
Y ojo con correr `build_assets.py` entero: **re-encodea los `.webp` de las otras 18 sedes** desde las `_web`
que dejó el editor, sin que nadie las haya mirado. Se revierten (`git checkout -- assets/sedes/<slug>.webp`)
hasta que Rodrigo las apruebe; MARACUYÁ con la costanera de M318 queda con su foto vieja por lo mismo.

### El entorno: que no floten (`PocEstadios.RehacerEntornos`)

Rodrigo, mismo día: *"A la Catedral, el Municipal y al Coliseo les falta armarle los
alrededores. Está flotando en la nada el estadio"*. Las cinco sedes de FBX traen su piso
adentro del modelo; las que arma `Bowl` no tienen nada debajo, y LA CATEDRAL —que es FBX,
pero de Sketchfab— tampoco: su modelo es el bowl y se acabó.

`Entorno` les agrega explanada octogonal, paredón perimetral, cuatro torres de luz en las
diagonales y arbolitos, todo bajo un hijo `Entorno`. **La regla es "la que no trae su
propio piso", no una lista de tres**: el día que entre otra sede procedural, flota y nadie
se entera. Dos cuidados que ya están resueltos y conviene no deshacer: el entorno NO puede
colgar de `Gradas` (`BuildCrowd` sembraría miles de personas paradas en el
estacionamiento) y las cámaras miden con `BoundsSinEntorno` (si no, encuadran el
estacionamiento y el estadio sale chiquito).

Se rehace sin rearmar la escena entera:

```
Unity.exe -batchmode -quit -projectPath <proj> -executeMethod PocEstadios.RehacerEntornos
Unity.exe -batchmode -quit -projectPath <proj> -executeMethod PocEstadios.CapturarSedes
```

`auditar_sedes()` grita si falta una tarjeta, si la tarjeta miente (nombre, concepto o
aforo), si se publicó una sede apagada (`lista = false`) o si una sede se quedó **sin
dueño** — eso último en el juego es contenido muerto: una sede que no es la cancha de
nadie no aparece nunca en un amistoso y se bakea igual en la escena.

## La pelota y el ícono

Son dos cosas distintas y salen de fuentes distintas.

### La pelota del hero — 3D, viva

Al lado de FULBITO **rebota y gira despacio la pelota Teamgeist en 3D**: el mismo
modelo (`assets/ball/teamgeist.glb`) y el mismo gesto que el hero de `fulbito.futbol`.
Lo monta `js/pelota3d.js` con three.js.

Es una **mejora progresiva**, no la base. `js/main.js` la importa recién después del
`load` y en idle, y sólo si conviene: sin `prefers-reduced-motion`, con WebGL de verdad
(chequeado en ese momento, no al evaluar el script — en un arranque en frío la GPU puede
no estar lista) y sin ahorro de datos ni conexión 2G. Si cualquiera de esas falla, queda
`assets/brand/pelota.webp` — un render estático del mismo modelo — y el hero se ve igual.
three.js + el modelo son ~1,4 MB: **eso no puede pesar en el primer paint**, y por eso no
está en el HTML.

**El pique va entre el baseline de FULBITO y el alto de las letras**: apoya en el baseline y
en el punto más alto su tope llega a la altura de las mayúsculas, sin pasarse. Eso no está
estimado —

- el piso: `.wordmark__caja` no lleva `align-self` ni `margin-bottom`, así que el contenedor
  la alinea por baseline y, siendo un bloque sin texto adentro, su borde inferior **es** el
  baseline del título;
- el techo: la altura de mayúscula se **mide** con `actualBoundingBoxAscent` de una «F» en la
  tipografía real, después de `document.fonts.ready`. Hace falta medirla porque el
  `font-size` es fluido (clamp) y porque con la tipografía de respaldo la métrica es otra.

De ahí sale todo el encuadre, en vez de constantes a ojo: la cámara se ubica en
`(H/d) / tan(fov/2)` y la pelota reposa a un radio del borde de abajo del lienzo. Un
`ResizeObserver` lo recalcula cuando cambia el tamaño, y la animación se detiene cuando
el hero sale de pantalla o la pestaña pasa a segundo plano.

Dos números que no son geometría sino ojo, y que hacen falta:

- **`AIRE` (7 % del diámetro)**. El lienzo NO puede medir `diámetro + recorrido` exacto.
  La primera versión lo hacía y la pelota **se cortaba en el pico**: la silueta de una
  esfera en perspectiva es más grande que su radio geométrico proyectado —el contorno
  visible abarca `asin(r/d)`, no `atan(r/d)`—. Son pocos píxeles, pero pasan justo donde
  se mira.
- **`BAJADA` (7 % del diámetro)**. El punto de apoyo va un poco por debajo del baseline:
  apoyada exactamente sobre la línea parece que flota, porque el ojo lee el contacto en
  la sombra y no en la tangente de la esfera. El mismo 7 % está en CSS sobre la `<img>`
  de respaldo, para que el fallback estático quede a la misma altura.

⚠️ El recorrido es **corto**: la pelota mide ~80 % del alto de las letras, así que entre las
dos líneas quedan unos **36 px en desktop y 14 en mobile**. Si se quisiera un pique más
grande, la palanca es el `width` de `.wordmark__caja` — una pelota más chica deja más
recorrido.

Para regenerar el PNG estático: servir el repo, abrir `http://localhost:8899/tools/render3d/`
y guardar `window.PELOTA_PNG` como `tools/pelota-fuente.png`; después `build_assets.py` lo
recorta al alfa y lo escala.

**Licencia**: el modelo es «Adidas Teamgeist Ball (Germany 2006)» de Armellino Raffaele
(Sketchfab), **CC BY 4.0** → atribución obligatoria, está en el footer. Las texturas ya
venían editadas: **verificado que los PNG del GLB traen sólo las formas de los paneles,
sin logos ni estrellas.**

### El favicon y el `.ico` del instalador — el logo de la app + «The Game»

`tools/build_icono.py` toma el **ícono de la app** (`fulbito/src/assets/icons/icon-512.webp`:
baldosa verde, anillo dorado, Teamgeist blanca), le recorta el interior con máscara circular
—si no, se arrastra un parche cuadrado del verde y queda un borde adentro de otro— y le
agrega **«The Game» manuscrito** en Caveat, la misma letra de la firma del footer.

⚠️ **Arte distinta por tamaño**: a 16 y 32 px un texto manuscrito es una mancha y encima le
roba lugar a la pelota, que es lo único que identifica algo a ese tamaño.

| tamaño | qué lleva |
|---|---|
| 16 / 32 / 48 px | el logo solo, sin texto |
| 180 / 256 px | el logo + «The Game» |

Por eso el `.ico` **se escribe a mano** (cabecera + directorio + PNG concatenados): PIL sólo
sabe reescalar *una* imagen a todos los tamaños, no meter arte distinta en cada uno.

Al cambiar el ícono hay que copiarlo al repo del juego:
`cp assets/brand/fulbito.ico ../game-unity/installer/`

<details>
<summary>Camino descartado: generar la pelota con Gemini</summary>

`tools/gen_logo.py` genera variantes de logo con `gemini-3-pro-image` (usa
`GOOGLE_AI_API_KEY` del `.env` de la app; **~USD 0.15 por imagen**, ~0.04 con
`--flash`). Salen a `tools/logo_candidatos/`, que está en `.gitignore`.

Se probaron siete. La mejor (`1-pelota-arcade`) estuvo un rato en el sitio y se cayó
por dos motivos: **no era la Teamgeist** y, con esos paneles curvos anchos, **leía como
pelota de vóley**. También se descartaron un lockup con el texto (el wordmark en CSS es
texto real: escala, se indexa y lo lee un lector de pantalla) y un escudo, que parecía
badge de club — justo lo que el sitio evita. El script queda por si sirve para otra cosa.
</details>

## Tipografías — self-hosteadas (5-ago-2026)

Oswald 500/700, DM Sans 400/500 y Caveat 600 se sirven desde `assets/fonts/` (woff2,
subset latin) vía `css/fonts.css`. Antes venían de fonts.googleapis.com: dos preconnect,
una request de terceros en el camino crítico y la IP de cada visitante contada a Google.
Para regenerar (p.ej. si se suma un peso): pedir
`https://fonts.googleapis.com/css2?family=…&display=swap` con un User-Agent de Chrome,
bajar los woff2 del bloque `/* latin */` de cada cara y reescribir `css/fonts.css` con
los mismos `unicode-range`.

## El contador de descargas

`releases.js` pide `/releases?per_page=100` (mismo costo de rate limit que
`/releases/latest`) y suma el `download_count` de todos los `.exe`/`.zip` de todas las
versiones — CHECKSUMS.txt no cuenta. Se muestra en dos lugares:

| hueco | dónde | condición |
|---|---|---|
| `[data-rel="descargas"]` | sección de descarga, frase completa | `total > 0` |
| `[data-rel="descargas-zoc"]` + `[data-rel="descargas-n"]` | zócalo del hero, sólo el número | `total >= UMBRAL_HERO` (100) |

**Sin dato de la API los dos quedan ocultos**: no hay número hardcodeado porque
envejecería mintiendo. El **umbral del hero** es aparte y es a propósito: ahí arriba el
número es prueba social, y «10 descargas» en la primera pantalla prueba lo contrario.
Abajo del umbral el dato igual se lee completo en la sección de descarga, donde es
información y no argumento.

## Eventos de descarga (GA)

GA estaba cargado desde el primer día pero **ningún click disparaba evento**: no había
forma de saber qué porcentaje baja el juego ni desde qué botón. `releases.js` engancha
**un solo listener en `document`, en fase de captura** — tiene que ser así porque el
propio `releases.js` reescribe la lista de descargas entera y los botones que había al
cargar dejan de existir.

| evento | cuándo | parámetros |
|---|---|---|
| `descarga` | click en cualquier `a[href*="/releases/"]` | `tipo` (`win-setup`/`win-zip`/`mac`/`checksums`/`generico`), `desde` (`hero`/`marcador`/`lista`/`otro`), `archivo` |
| `cta_inline` | click en cualquier `a[href="#descargar"]` | `desde` = el `<h2>` de la sección donde está el botón, o `pie` |

(Desde M299 el selector de `descarga` son los links a itch, a jugar.fulbito.futbol y a `probar/`, y
desde el 15-nov-2026 también a `apps.microsoft.com`; `tipo` vale `web`/`store`/`itch`/`android`.)

`cta_inline` es lo que dice **cuál de los dos tramos convence**: hay un botón al final de
LOS EQUIPOS y otro al final de MODOS.

## ⚠️ Las tipografías están SUBSETEADAS: ojo con los signos raros

`css/fonts.css` declara `unicode-range: … U+2000-206F …` pero el .woff2 **no trae todo
ese rango**. Y como el rango está declarado, el navegador no cae al fallback del sistema:
dibuja tofu (▯). Pasó el 12-ago-2026 con la comilla curva `“` (U+201C) de las citas.

Lo que SÍ anda y ya está usado en la página: `« »` (U+00AB/BB), `·`, `→`. La raya `—` (U+2014) también
renderiza, pero desde el 12-oct-2026 NO se usa en texto visible (pedido de Rodrigo): coma, dos puntos,
punto o paréntesis.
Antes de meter un signo nuevo, mirá el render — no alcanza con que exista en Unicode.

## ⚠️ El reveal: `.rev` va en los HIJOS de una grilla, nunca en la grilla

`main.js` observa los `.rev` con un `IntersectionObserver`. El **12-ago-2026** se
descubrió que LOS EQUIPOS **no se veía nunca en un teléfono**: la clase estaba sobre la
`<ul class="equipos">` entera, que en mobile medía 9.406 px. Con `threshold: 0.08` el
observer pedía 752 px visibles y el root recortado (`rootMargin: -12%`) dejaba como
máximo 743. **Nueve píxeles** — y en un iPhone SE moría también el álbum. Medido:
38 pantallas de scroll con una sección entera en negro.

Dos reglas, las dos:

1. `.rev` va en **cada tarjeta**, no en el contenedor de la grilla (así lo hacía el
   álbum desde siempre con su cascada `--i`).
2. `threshold: 0`, porque cualquier fracción de un bloque alto puede no entrar en la
   pantalla. La regla no puede depender del alto del bloque.

Cuidado al mover `.rev` a un elemento que ya declara su propio `transition` **más abajo
en site.css**: le gana al de `.rev` y la tarjeta aparece de golpe, sin opacidad. `.equipo`
lo resuelve con `.equipo.rev` / `.equipo.rev.dentro` (especificidad doble).

## Deep-link de la ficha

Cada cromo tiene URL: `#cromo/<slug>` (p.ej. `#cromo/el-vikingo`). Se escribe con
`replaceState` — no con `location.hash` — para que el historial no se llene con cada
flecha: volver atrás sale de la página, no repasa 52 cromos. Al cerrar la ficha el hash
se limpia. Llegar con el hash puesto abre la ficha sola sobre el álbum.

## El orden de las secciones no está numerado (y por eso se puede mover)

Hasta el 12-ago-2026 cada sección tenía un **chip de minuto** (`data-min="27'"`, pintado
por `.minuto[data-min]::before`). Se fueron todos menos el `90+` del pie, por dos razones:

- **Nunca coincidían con el reloj vivo del header.** Parado sobre CAJAS SORPRESA el header
  marcaba 16' y el sello 27'. Dos relojes en pantalla que se desmienten se leen como
  error, no como metáfora — y como los sellos eran estáticos no había forma de
  sincronizarlos.
- **Clavaban el orden**: mover una sección obligaba a renumerar todas.

El `90+` del pie se queda porque es el único que siempre acierta: el scroll efectivamente
llegó al final. El chip sólo se pinta si hay `data-min`, así que para sacar otro alcanza
con borrar el atributo.

Al mover una sección hay que **recalcular el `seccion--suave`**: los fondos alternan una
sí y una no, y dos gradientes pegados se ven como un error de render.

## ⚠️ La sección de modos TAMBIÉN es una lista que se desincroniza

El menú real vive en `MenuDirector.cs` (game-unity, el array de tuplas al principio).
El 5-ago-2026 la web decía "Seis modos" y el juego tenía SIETE — faltaba la COPA
FULBITO, que existe desde M85. Al tocar el menú del juego, actualizar la sección MODOS
**y** la meta description. (Es la misma clase de bug que el
álbum 28 vs 50; esta lista sigue siendo a mano porque son siete renglones con copy
propio, pero el chequeo es: contar los ítems del array y contar los `<li>` del menú.)

**Y no alcanza con contar los renglones: el TEXTO de cada uno también envejece.** El
13-ago-2026 la web decía *"Copa Fulbito · 8 equipos — cuartos, semifinal y final"* y hacía
rato que la COPA v2 son **16**, con fase de grupos antes del cuadro (`Copa.cs`:
`NEq = 16, NGrupos = 4, PorGrupo = 4, Fechas = 3`). Además se juega de a dos
(`MenuCopa.cs`, fila JUGADORES), y la web decía "1 mando o teclado". Cuando dudes de un
número del copy, el número está en una constante del juego — buscalo ahí, no en el
plan ni en el commit viejo que lo escribió.

**19-ago-2026 — reescrita entera, y hacía rato que mentía.** Seguían siete renglones,
así que el chequeo de CONTAR daba verde mientras cinco de los siete decían otra cosa
que el juego:

- **M155 fusionó los tres modos de partido en AMISTOSO** y la web todavía los listaba
  por separado («Partido 7v7», «2 jugadores · juntos vs CPU», «2 jugadores · uno contra
  otro»). Ahora el modo lo decide la pantalla ELEGIR LADOS, que es una fila sola.
- **Faltaba AMISTOSO ONLINE · 1v1** (PLAN_ONLINE F5, en el juego desde M186).
- **Faltaba PENALES · TANDA** (M189), y «Penales · potrero» ya no existe con ese nombre
  ni con esa mecánica: desde M187 el potrero corre en la escena `Match`, y desde M189 es
  **vos y el arquero** — `MatchDirector` deja `azules = 1, rojos = 0`. La web decía «vas
  cambiando de jugador para probarlos a todos», que era el potrero de M5; **no hay a
  quién cambiar**, hay un solo jugador de campo. La misma frase estaba en la bajada del
  ÁLBUM y también se corrigió.
- **Cuatro jugadores en la misma PC** desde M191 (`SlotsVivos`): la web decía dos, ahí y
  en la meta description.
- El gancho del CTA decía *«Los siete están desde el primer día»* — falso desde que
  entró el online, y además es una nota de producción de las que prohíbe la sección de
  arriba.

⚠️ **El chequeo bueno no es contar: es leer el array al lado de la lista.** Los labels de
la web salen de `Items` en `MenuDirector.cs`, en su orden; lo que hace cada modo sale del
despacho de abajo (`scene == "potrero"`, `"tanda"`, `"vs"`…) y de los `const` del juego,
no del nombre de la fila.

**25-ago-2026 — el pendiente de las ligas, cerrado.** M196/M197 agrupó el catálogo en
TRES LIGAS (`Equipos.LigaNombre` = EQUIPOS · SELECCIONES · COMBINADOS FULBITO) y el
selector elige en dos pasos —liga y después equipo—, en el amistoso y en la Copa. Ya
está en la bajada de LOS EQUIPOS, con el reparto real (quince · diez · doce, contado
sobre `LigaDe`), y la captura es nueva. La fila AMISTOSO también cuenta las dos filas
que aparecieron después: CANCHA (M177) y COPA AMISTOSA (M203, el partido que se juega
y se termina como una final).

## «Poderes», no «jugadas firma» (25-ago-2026)

Rodrigo: *"no me gusta cómo suena jugadas firma. Pongámosle otro nombre"*. El sitio les
dice **poderes** — volanta «Cincuenta poderes», título «Cada uno tiene su poder», filtro
del álbum «Por poder…».

⚠️ **Es un cambio de COPY, no de contrato.** El campo del JSON se sigue llamando `firma`
(sale del switch del HUD de `MatchDirector.cs`), y las clases y constantes también
(`.figu__firma`, `FIRMAS_DESC`). Renombrar el modelo de datos por un cambio de palabra
visible sería romper la derivación para nada.

⚠️ **Y el JUEGO todavía dice «JUGADAS FIRMA»** en su pantalla de ayuda (`Ayuda.cs`, y
«medidor de firma» en los controles). Mientras eso siga así, el sitio y el juego le dicen
distinto a la misma cosa — que es exactamente la clase de desfase que este README
persigue en todo lo demás. Está anotado a propósito: alinear el juego es una decisión de
Rodrigo, no un efecto secundario del copy de la web.

La sección además **subió**: es la segunda, entre EL GOL y LOS EQUIPOS (*"esa parte debe
estar bastante al principio de la web"*), y LAS SEDES va pegada abajo de LOS EQUIPOS
(*"los estadios deben estar después de los equipos"*). Al mover una sección hay que
recalcular el `seccion--suave`: alternan una sí y una no, y dos gradientes pegados se ven
como un error de render.

## Los contadores del copy también se auditan (`auditar_contadores`)

Las tres grillas tenían auditoría; **los números sueltos del copy no tenían ninguna**, y
el 25-ago se encontró el zócalo del hero diciendo «90 jugadores en 35 equipos» con el
juego en 91 y 37 — publicado, en la PRIMERA pantalla, y sobrevivió a tres pasadas de las
otras auditorías.

Ahora `build_assets.py` compara contra los JSON el zócalo, el contador del álbum, las
cuatro volantas, la frase de «los otros N poderes» y la meta description. **Y sabe
deletrear**: la mitad de esos números están escritos en letras («Treinta y siete
equipos»), que es justamente por qué se desfasan — un `35` al lado de una grilla de 37 se
ve raro, «treinta y cinco» no se ve raro nunca.

## Cuando el juego renombra a un jugador: `ALIAS_SLUG` (26-ago-2026)

El slug sale de `NombreDe`, así que un renombre en el juego **le cambia la URL al
cromo**. Hasta hoy la única defensa era `SLUGS_CONGELADOS`: publicar el slug viejo para
no romper el `#cromo/<slug>` que alguien compartió. Funciona, pero deja la URL diciendo
un nombre que ya no existe (`/dinho` para SONRISINHO) y esa lista sólo crece.

Con los 16 renombres de M215 Rodrigo eligió la otra salida, y ahora hay las dos:

| | URL | link viejo |
|---|---|---|
| `SLUGS_CONGELADOS` | se queda vieja | anda (es la misma) |
| **`ALIAS_SLUG`** (js/roster.js) | **sigue al nombre** | **anda, y se normaliza a la nueva** |

Se puede porque el deep-link es un **fragmento**: lo resuelve `roster.js`, no el
servidor, así que no hacen falta redirects — alcanza con traducir el slug viejo antes de
buscarlo. Probado punta a punta: entrar por `#cromo/lea` abre OJOS DE CIELO y la barra
de direcciones queda en `#cromo/ojos-de-cielo`.

⚠️ **Un alias no se saca nunca.** El día que se saque, el link que arreglaba se rompe.

⚠️ Al renombrar hay que **borrar los `.webp` huérfanos** de `assets/roster/` y
`assets/pizarra/` — el build escribe los nuevos y los viejos quedan sin que nadie los
nombre.

⚠️ **Los choques de slug ya no tumban el build**, y esto importa: estuvieron en
`problemas` hasta hoy, y como `SLUGS_CONGELADOS` existe *para* que la derivación no
coincida, cada congelado garantizaba un rojo en cada corrida. Un build siempre rojo deja
de ser una señal — el que lo mira aprende a ignorar la salida, y el día que hay un
problema de verdad queda enterrado. Ahora se imprimen como notas.

## ⚠️ Un chequeo que no encuentra nada NO está diciendo que todo está bien

El bug de `verificar_barras.py` en M213 vale como regla general, porque no es un
descuido: es una forma que se repite. El regex pedía `VEL/FUE/PRE` y, como `re.match` no
ancla el final, siguió matcheando cuando el juego agregó `DEF` — o sea que **habría dado
37/37 sin comparar la barra nueva ni una vez**. El chequeo que existe para cazar réplicas
viejas se apagó solo justo en el hito que lo necesitaba.

El patrón es *"cuento muestras, no encuentro ninguna, imprimo OK"*. Después de encontrarlo
se barrieron las auditorías de acá y aparecieron tres lugares más, los tres arreglados:

| dónde | qué pasaba |
|---|---|
| `_tarjeta_desfasada` | con la tarjeta ausente, `html[ini:-1]` es casi el documento entero y **todos** los `espera` aparecen (los pone otra tarjeta). Devolvía "sin fallas" sin haber mirado nada. |
| `auditar_sedes` | cero sedes parseadas = cero iteraciones = cero problemas = verde. Y no había chequeo de tarjetas **huérfanas**: el `for` recorre el juego, así que una sede sacada del catálogo se quedaba publicada para siempre. |
| `auditar_contadores` | si la lista de esperados o el HTML venían vacíos, `faltan` daba vacío y firmaba. |

La regla, para el que agregue una auditoría: **la muestra vacía es una falla, no un
skip**, y el mensaje tiene que decir *"el chequeo quedó ciego"* y no callarse. Un chequeo
que se saltea en silencio es peor que no tenerlo, porque firma lo que no miró.

Y los guards se prueban EN NEGATIVO antes de darlos por buenos —forzando el caso que
tienen que cazar—, porque un guard que nunca se vio disparar tampoco está verificado.

## Legal

Proyecto personal, sin fines comerciales. No está afiliado ni autorizado por ningún club,
jugador, marca ni liga.
