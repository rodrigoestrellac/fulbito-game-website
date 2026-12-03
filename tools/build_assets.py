#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera TODOS los assets binarios del sitio a partir de lo que ya existe en los
otros repos. Idempotente: se puede correr las veces que haga falta.

    python tools/build_assets.py

Produce:
    assets/brand/pelota.webp       el mark de la pelota, con alfa
    assets/brand/*.png|ico|jpg     favicons, apple-touch, og-image, ícono del instalador
    assets/roster/*.webp           retratos recortados a busto, 480x480
    assets/firmas/*.webp           los mismos retratos a 720x720, p/ las tarjetas grandes
    assets/img/*.webp              capturas del juego, máx 1600 de ancho

⚠️ CHEQUEO DE MARCAS: este script NO valida marcas registradas. Toda captura
   nueva que se agregue a SHOTS o al álbum hay que mirarla con zoom ANTES
   (escudos de clubes, logos de sponsors). Ver README § Chequeo de marcas.
   El caso testigo fue `rc3b`, que tenía el escudo del Real Madrid y el logo de
   adidas horneados en la textura y estuvo fuera del álbum hasta que se
   re-texturizó (30-jul-2026); hoy sí entra.
   El álbum ya NO se lista a mano: sale del juego, pero cada id tiene que estar
   en `APROBADOS` — esa lista ES el chequeo de marcas. Ver `auditar_album()`.
"""
import json
import os
import shutil
import re
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # p/ importar build_icono
HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.dirname(HERE)
RAIZ = os.path.abspath(os.path.join(WEB, ".."))
CAPS = os.path.join(RAIZ, "game-unity", "captures")
FONT_OSWALD = os.path.join(RAIZ, "fulbito", "api", "assets", "fonts", "Oswald-Bold.ttf")
# El mark de la pelota Teamgeist es el MISMO de la app (fulbito/src/assets):
# el sitio del juego hereda la identidad, no inventa una nueva.
# Ícono original: Javier Flowers / Noun Project — crédito en el footer del sitio.
# El mark de la pelota es un RENDER 3D del modelo que ya esta en el repo de la
# app: «Adidas Teamgeist Ball (Germany 2006)» de Armellino Raffaele (Sketchfab),
# CC-BY-4.0, con las texturas ya editadas — verificado: los PNG del GLB traen
# solo las formas de los paneles, sin logos ni estrellas. La atribucion CC-BY va
# en el footer del sitio.
#   Se rinde con three.js en tools/render3d/ (ver README § El mark de la pelota).
#   Aca solo se recorta y se escala el PNG con alfa que sale de ahi.
# ⚠️ Vuelto atras (2026-07-29): antes esto usaba una pelota generada por Gemini
#    (tools/gen_logo.py). Quedaba linda pero leia como pelota de VOLEY, y no era
#    la Teamgeist. El script queda por si sirve para otra cosa.
MARK_SRC = os.path.join(HERE, "pelota-fuente.png")

ORO = (201, 169, 78)
NOCHE = (13, 27, 15)
CAL = (240, 237, 228)

# ── Retratos del roster ──────────────────────────────────────────────────────
# (archivo en captures/, slug de salida). El slug es SIEMPRE el apodo in-game:
# nunca un apellido real, ni acá ni en el alt-text (ver README § Chequeo).
# El árbitro (pierluigi_check_front.png) queda AFUERA a propósito: es la
# caricatura más reconocible del juego y no aporta a la grilla.
# ⚠️⚠️ EL ROSTER YA NO SE ESCRIBE A MANO (3-ago-2026). Era una lista fija y se
# DESINCRONIZO del juego sin que nadie lo notara: al revisarlo, el album tenia 28
# jugadores y el juego 50 — faltaban los DOCE de M92 (desde el 1-ago) y los DIEZ de
# M94. Es la misma clase de bug que `BluePoolIds` vs. los cuerpos de la escena
# (game-unity, M92g): dos listas que tienen que decir lo mismo y nada las compara.
# Y falla EN SILENCIO, que es lo peor: un album incompleto se ve igual de bien que
# uno completo.
#
# Ahora los candidatos SALEN DEL JUEGO (`MatchTuning.BluePoolIds` + `GkPoolIds`) y el
# slug se DERIVA de `NombreDe`. Sumar un jugador al juego lo pone en la lista solo.
#
# ⚠️ PERO NO SE PUBLICA SOLO, Y ESO ES A PROPOSITO. El README manda mirar cada
# retrato con zoom antes de publicarlo (escudos de clubes, logos de sponsors; el caso
# testigo es `rc3b`). Con un album 100% automatico, un modelo nuevo con el escudo del
# Real Madrid se publicaria sin que nadie lo haya visto: cambiariamos un bug
# silencioso (falta gente) por otro peor (se publica lo que no se reviso).
# Por eso son DOS piezas: la lista se deriva, pero cada id tiene que estar en
# `APROBADOS`, que es la firma de "yo mire este retrato". Un id sin aprobar hace que
# el script AVISE FUERTE y termine con error, en vez de faltar calladito.
APROBADOS = {
    # revisados hasta el 30-jul-2026
    "pulga", "haaland", "maldini", "dibu", "neuer", "zizou", "beckham", "neymar",
    "riquelme", "diegote", "dienton", "cuti", "licha", "toro", "iniesta", "puyol",
    "r9", "dutch", "bati", "bruja", "lucky", "arana", "dinho", "depaul", "samu",
    "zlatan", "pupi",
    # `rc3b` tenia el escudo del Real Madrid y el logo de adidas horneados en la
    # textura y estuvo fuera del album hasta que Rodrigo la re-texturizo (30-jul).
    "rc3",
    # 3-ago-2026 — los DOCE de M92 y los DIEZ de M94. Chequeo de marcas hecho sobre
    # los `_check_front.png` con zoom al torso: los 22 llevan el kit magenta liso de
    # Meshy, sin escudo ni sponsor. (El unico que asustaba era el Faraon por las
    # rayas azul/oro, pero es el NEMES —el tocado de faraon— y no una camiseta.)
    "ruud", "lea", "faraon", "nico", "carlitos", "cholo", "arjen", "pepito",
    "sergio", "kuni", "cr007", "tortuga",
    "ciudadano", "baby", "vini", "franco", "tommy", "lami", "pavelito", "fabio",
    "gigi", "checo",
    # 5-ago-2026 — los DOS de M111. Chequeo de marcas con zoom al torso sobre
    # `iceman_check_front.png` y `general_check_front.png`: kit magenta liso de
    # Meshy, pantalon blanco, sin escudo ni sponsor en ninguno de los dos.
    "iceman", "general",
    # 5-ago-2026 (tarde) — FIDEO (M117, LOS TALLARINES). Mismo chequeo sobre
    # `fideo_check_front.png`: kit magenta liso, pantalon blanco, limpio.
    "fideo",
    # 12-ago-2026 — los QUINCE que la web le debia al juego: TITAN (M164),
    # los cuatro de CA MILLONETAS (M164), los cuatro italianos de SPORTIVO
    # AZZURRI (M173), y los SEIS arqueros que entraron con M159/M173 (pato,
    # mono, casillero, dado, doblev, pinocho). Chequeo de marcas hecho sobre
    # los `_check_front.png` (contact sheet + zoom al torso): los quince
    # llevan el kit magenta liso de Meshy, pantalon blanco o magenta, sin
    # escudo ni sponsor; los arqueros con guantes lisos sin logo.
    "titan", "payasito", "valdanito", "muneco", "jefecito",
    "maestro", "pinturicchio", "divino", "reyromano",
    "pato", "mono", "casillero", "dado", "doblev", "pinocho",
    # 13-ago-2026 — TRENCINHO, que entra a EL SCRATCH en el lugar de PEPITO.
    # Chequeo de marcas con zoom al torso sobre `trencinho_check_front.png`:
    # camiseta bordo LISA (no es el magenta de Meshy, es un kit pintado), sin
    # escudo ni sponsor ni numero; pantalon blanco con vivo bordo.
    "trencinho",
    # 18-ago-2026 — los DIECISEIS que entraron con M194/M194b/M195/M195b-c: los
    # once de M194, los cuatro de THE RED BEATLES y los tres arqueros nuevos
    # (barbab, julito, chauve) mas aquaman. Chequeo de marcas hecho sobre los
    # `_check_front.png` recien rendereados (contact sheet + zoom al torso y a
    # los guantes): los dieciseis llevan el kit magenta liso de Meshy, short
    # blanco, sin escudo, sin sponsor y sin numero. Los cuatro arqueros usan el
    # guante rojo/negro de Meshy: el garabato claro del nudillo es ruido de la
    # textura, no una marca legible — y ademas cae FUERA del recorte del busto,
    # que corta arriba de los hombros.
    "mamut", "torre", "monstro", "patricio", "colorado", "relojero", "capitan",
    "nino", "titi", "dartagnan", "ashley", "lili",
    "barbab", "julito", "chauve", "aquaman",
    # 19-ago-2026 — los CINCO de M196. Mismo chequeo sobre los
    # `_check_front.png` recien rendereados (cuerpo entero + zoom al torso):
    # kit magenta liso de Meshy, short blanco, sin escudo, sin sponsor y sin
    # numero los cinco.
    "bombardero", "elefante", "hummus", "kaiser", "cruyff",
    # 25-ago-2026 — EL GUAJE, el unico que entro al pool despues de M196 (va en
    # LA FURIA). Mismo chequeo sobre `guaje_check_front.png` recien rendereado
    # (cuerpo entero + zoom al torso a 900 px): camiseta bordo LISA —kit
    # pintado, como el de trencinho, no el magenta de Meshy—, short blanco, sin
    # escudo, sin sponsor y sin numero.
    "guaje",
    # 16-sep-2026 — EL CISNE (M233), que entra a NARANJA MECANICA, IL DIAVOLO y
    # LA CANTERA. Zoom al torso sobre `cisne_check_front.png`: camiseta bordo
    # lisa con vivos oscuros, short blanco, sin escudo, sin sponsor y sin numero.
    "cisne",
    # 5-oct-2026 — LA JOYA (M240), que entra a LA LOBA en lugar de EL FARAON. Zoom al
    # torso sobre `joya_check_front.png`: camiseta bordo LISA con cuello oscuro, short
    # blanco, sin escudo, sin sponsor y sin numero.
    "joya",
    # 11-oct-2026 — los TRES de DEPORTIVO CIUDAD (M259). `angelito` y `merlin`: camiseta
    # bordo LISA, short blanco, sin escudo, sin sponsor y sin numero. `gigio` (arquero):
    # buzo fucsia liso; los guantes traen garabatos blancos en la muñequera y el dorso —
    # mirados sobre la TEXTURA a 4x: glifos ilegibles, ni letras ni un logo reconocible.
    "angelito", "merlin", "gigio",
    # 27-oct-2026 — EL BISONTE (M273, DEPORTIVO CIUDAD) y FERDY RIOS (M274, EL TEATRO DE LOS
    # DIABLOS). Zoom al torso sobre `bisonte_check_front.png` y `ferdy_check_front.png`: kit
    # magenta liso, short blanco, sin escudo, sin sponsor y sin numero.
    "bisonte", "ferdy",
    # 28-oct-2026 — los DIEZ de EL MENGÃO y LA GARRA CHARRÚA (avatar procedural, sin Meshy).
    # `render_check_front.py` y zoom al torso: kit magenta liso, short blanco, sin escudo, sin
    # sponsor y sin numero; `muso` (arquero) con guantes blancos lisos de puño negro, sin logo.
    "capacete", "peluca", "galinho", "didico",
    "faraonch", "tota", "pajarito", "cachavacha", "matador", "muso",
    # 3-nov-2026 — los VEINTE de M292 (ATLÉTICO CAFETEROS, LOS LUSOS, LOS DIABLOS y ACADÉMICOS; avatar
    # procedural). `render_check_front.py` + contact sheet: kit magenta liso, short blanco, sin escudo,
    # sin sponsor y sin numero; los guantes de los cuatro arqueros lisos (puño negro, rojo o marrón),
    # la vincha de EL TIGRE blanca lisa.
    "escorpion", "minero", "resorte", "zurdita", "pibe", "botin", "tigre",
    "richardao", "guardian", "trivelinho", "duende", "sietebravo",
    "dragon", "hermanito", "tronco", "bocha",
    "centinela", "mariscal", "pacificador", "principe",
    # 3-nov-2026 — EL GALGO (M286, IL DIAVOLO ROSSONERO), mismo chequeo: kit magenta liso, short blanco,
    # sin escudo, sin sponsor y sin numero.
    "kaka",
    # 22-nov-2026 — los CINCO de LOS ÚLTIMOS SAMURÁI (M294), que el juego tenía y la web nunca aprobó (la
    # pizarra los mostraba con el id pelado), y los CUARENTA Y SIETE de M317 (avatar procedural).
    # `render_check_front.py` + contact sheet + zoom al torso: kit magenta liso, short blanco, sin escudo, sin
    # sponsor y sin numero; los guantes de los nueve arqueros lisos con puño de color, sin logo.
    "reverencia", "trespulmones", "sonny", "cuello", "moto",
    "pechito", "heyjude", "delacasa", "polaco", "cuartogol", "gerente", "ganso", "pedaleador", "orei",
    "arrorro", "bajito", "guarani", "pernambuco", "sereno", "animal", "promesa", "cabezon", "todoterreno",
    "gordito", "pipi", "pocho", "boedo", "candado", "chapu", "incansable", "brujo", "goleadoramerica",
    "cincocopas", "dieciocho", "saltamontes", "escurridizo", "voltereta", "guisante", "bulldog",
    # 23-nov-2026 — `reyarturo` re-mirado con la CRESTA de M318 (FBX nuevo del 22-nov 12:12; render en
    # `captures/m318/web/reyarturo_check_front.png` con FULBITO_CAPS_DIR): kit magenta liso, sin escudo ni sponsor.
    "carrilero", "reyarturo", "mago", "maravilla", "bambam",
    "tranquera", "arqrey", "atajapenales", "sanmarcos", "eterno", "manosplata", "rulitos", "bicampeon",
}

# el archivo de captura cuando NO se llama como el id del juego
ALIAS_CAPTURA = {"bati": "batigol", "rc3": "rc3b", "neymar": "neymarfix"}

# ⚠️ SLUGS YA PUBLICADOS: son URLs vivas. El slug se deriva de `NombreDe`, asi que un
# cambio de apodo en el juego renombraria el archivo y romperia enlaces (y el SEO) sin
# que nadie lo pida. Estos quedan CONGELADOS: si la derivacion deja de coincidir, el
# script avisa — renombrar una URL publicada tiene que ser una decision, no un efecto
# secundario de tocar un nombre en el juego.
SLUGS_CONGELADOS = {
    "pulga": "la-pulga", "haaland": "el-vikingo", "maldini": "il-capitano",
    "dibu": "dibu", "neuer": "manuelito", "zizou": "zizou", "beckham": "david",
    "neymar": "ney", "riquelme": "el-torero", "diegote": "diegote",
    "dienton": "dienton", "cuti": "cuti", "licha": "the-butcher", "toro": "el-toro",
    "iniesta": "el-cerebro", "puyol": "tarzan", "r9": "fenomeno",
    "dutch": "el-holandes", "bati": "batigol", "bruja": "la-bruja", "lucky": "lucky",
    "arana": "la-arana", "dinho": "dinho", "depaul": "el-motorcito", "samu": "samu",
    "zlatan": "zlatan", "pupi": "el-pupi", "rc3": "rober",
}

MATCHTUNING = os.path.join(RAIZ, "game-unity", "FulbitoPenales", "Assets",
                           "Scripts", "MatchTuning.cs")
MATCHDIRECTOR = os.path.join(RAIZ, "game-unity", "FulbitoPenales", "Assets",
                             "Scripts", "MatchDirector.cs")


# ⚠️ M240 — `MatchTuning` es `partial` desde M239: los perfiles nuevos pueden vivir en
# `MatchTuningM240.cs` y siguientes (el de LA JOYA vive ahí). Leer sólo MatchTuning.cs
# dejaba al jugador "sin stats". Se leen TODOS, el principal primero.
def _leer_tuning():
    import glob
    carpeta = os.path.dirname(MATCHTUNING)
    extra = sorted(f for f in glob.glob(os.path.join(carpeta, "MatchTuning*.cs"))
                   if os.path.basename(f) != "MatchTuning.cs")
    return chr(10).join(open(f, encoding="utf-8-sig").read() for f in [MATCHTUNING] + extra)


def _sin_acentos(s):
    return s.translate(str.maketrans("ÁÉÍÓÚÜÑáéíóúüñ", "AEIOUUNaeiouun"))


def slug_de(nombre):
    """`EL VIKINGO` -> `el-vikingo`. Reproduce EXACTO los 28 slugs ya publicados.

    ⚠️ Se sacan los apóstrofos (18-ago-2026, D'ARTAGNAN): el slug es a la vez
    NOMBRE DE ARCHIVO y fragmento de URL del deep-link `#cromo/<slug>`, y un
    `d'artagnan.webp` obliga a escapar la comilla en cada uno de los tres
    lugares (disco, href, comparación en JS). Ninguno de los 28 congelados
    tiene apóstrofo, así que esto no renombra nada publicado.
    """
    s = _sin_acentos(nombre).lower().strip().replace("'", "").replace("’", "")
    return "-".join(p for p in s.replace("/", " ").split(" ") if p)


def _sin_comentarios(txt):
    # los bloques de los .cs llevan comentarios con comillas y llaves adentro
    # ("DIA" no es "MIL", *"pedido de Rodrigo"*): parsear sin sacarlos primero
    # es garantía de leer basura.
    return re.sub(r"//[^\n]*", "", txt)


def _lista_cs(txt, nombre):
    # ⚠️ sin comentarios SIEMPRE. El 11-ago M173 metió un comentario entre el
    # `=` y la `{` de `GkPoolIds` y esta regex dejó de matchear: los DIEZ
    # arqueros desaparecieron del álbum EN SILENCIO (roster.json decía
    # "0 arqueros" y nada gritaba — la clase de bug que este script existe
    # para no tener).
    m = re.search(nombre + r"\s*=\s*\{(.*?)\};", _sin_comentarios(txt), re.S)
    return re.findall(r'"([a-z0-9_]+)"', m.group(1)) if m else []


def roster_del_juego():
    """[(id, archivo_captura, slug, nombre)] del plantel APROBADO, en el orden
    del juego. Los arqueros van al final (el orden de `GkPoolIds`)."""
    txt = _leer_tuning()
    ids = _lista_cs(txt, "BluePoolIds")
    gks = [g for g in _lista_cs(txt, "GkPoolIds") if g not in ids]
    ids += gks
    bloque = re.search(r"NombreDe\(string id\).*?\n    \};", txt, re.S).group(0)
    nombres = dict(re.findall(r'"([a-z0-9_]+)"\s*=>\s*"([^"]+)"', bloque))
    # ⚠️ M317 — `NombreDe` delega en `NombreDe317(id)` (`Nombre317`, en MatchTuning317.cs) para los 47 nuevos.
    # Sin leer esos switches la pizarra publicaba el id pelado («Arqrey al arco»). Se leen todos los
    # `static string Nombre<algo>(string id) => id switch { ... }` de los partial; manda el de `NombreDe`.
    for m in re.finditer(r"static string Nombre\w*\(string id\) => id switch\s*\{(.*?)\};", txt, re.S):
        for i, n in re.findall(r'"([a-z0-9_]+)"\s*=>\s*"([^"]+)"', _sin_comentarios(m.group(1))):
            nombres.setdefault(i, n)
    out, sin_aprobar, choques = [], [], []
    for i in ids:
        # 3-dic-2026: sin álbum (26-oct) no se publica ningún retrato, así que entran TODOS: de acá salen los
        # nombres de la pizarra. `APROBADOS` queda por si vuelve el álbum.
        nombre = nombres.get(i, i.upper())
        slug = slug_de(nombre)
        congelado = SLUGS_CONGELADOS.get(i)
        if congelado and congelado != slug:
            choques.append((i, congelado, slug))
            slug = congelado          # manda la URL viva
        out.append((i, ALIAS_CAPTURA.get(i, i), slug, nombre))
    return out, sin_aprobar, choques, set(gks)


ROSTER_JUEGO, SIN_APROBAR, SLUG_CHOQUES, GK_IDS = roster_del_juego()
ROSTER = [(cap, slug) for _id, cap, slug, _n in ROSTER_JUEGO]


# ── roster.json: la ficha de cada jugador, derivada del juego ────────────────
# La web muestra STATS REALES (la ficha de la figurita) y esos numeros viven en
# los `P("id", pa, po, cu, co, st:, shp:, psp:, dr:, zur:)` de MatchTuning.cs.
# Se parsean de ahi por la misma razon por la que el album se deriva del juego:
# una copia a mano se desincroniza EN SILENCIO (ya paso: 28 vs 50 durante tres
# dias). Lo mismo con la jugada firma, que sale del switch del HUD en
# MatchDirector.cs (`"id" => "LA FIRMA (F)"`) — la unica lista del juego que
# nombra la firma de CADA id (la web decia que El Kuni tenia "El Fenomeno" y en
# el juego su firma es "EL KUNI": exactamente el bug que esto elimina).
# ⚠️ M213 — NUEVE, NO OCHO. `marca` es el primer atributo defensivo del juego y
# entro porque Rodrigo pregunto *"¿por que un equipo de marca va a ser peor?"*: los
# ocho de antes eran de ataque o de fisico, asi que a un defensor se lo describia por
# RESTA. Ademas pesa en `DoTackle`, que hasta M213 calculaba el forcejeo solo con los
# atributos DE LA VICTIMA.
STAT_KEYS = ("ritmo", "pegada", "comba", "control",
             "fuerza", "precision", "pase", "gambeta", "marca")


def stats_del_juego():
    """{id: {stat: multiplicador}} + {id: zurdo} desde los P(...) del juego."""
    txt = _leer_tuning()
    # ⚠️ LA TABLA QUE SE LEE NO ES LA QUE JUEGA, y ahora por DOS motivos: la fabrica
    # `P()` transforma los numeros escritos antes de guardarlos, asi que replicar eso
    # aca no es prolijidad — sin esto la web publica numeros que el juego no usa.
    #   1. M65, `PaceTopMul`: lo que esta por encima de `PaceKnee` se comprime hacia la
    #      rodilla. Es monotona, o sea que no crea empates ni invierte el orden.
    #   2. M213, `ArcadeMul`: los OTROS OCHO se comprimen hacia 1.0 con
    #      `v' = 1 + (v-1)·mul`. `pace` NO pasa por aca — tiene su propia compresion y
    #      aplicarle las dos lo comprimiria dos veces.
    # Los dos diales se LEEN del juego. Hardcodear 0.35 o 0.60 aca es la forma exacta
    # en que esta replica queda vieja en silencio: el juego cambia el dial, la web sigue
    # publicando la escala anterior y nada grita.
    knee = float(re.search(r"PaceKnee = ([\d.]+)f", txt).group(1))
    topmul = float(re.search(r"PaceTopMul = ([\d.]+)f", txt).group(1))
    arcmul = float(re.search(r"ArcadeMul = ([\d.]+)f", txt).group(1))

    arcmul = np.float32(arcmul)
    knee, topmul = np.float32(knee), np.float32(topmul)

    def arc(v):
        return np.float32(1.0) + (np.float32(v) - np.float32(1.0)) * arcmul
    stats, zurdos = {}, {}
    for m in re.finditer(
            r'P\("([a-z0-9_]+)",\s*([\d.]+)f,\s*([\d.]+)f,\s*([\d.]+)f,'
            r'\s*([\d.]+)f([^)]*)\)', txt):
        i, pa, po, cu, co = m.group(1), *(float(m.group(k)) for k in (2, 3, 4, 5))
        extra = m.group(6)

        def kw(nombre, default=1.0):
            k = re.search(nombre + r":\s*([\d.]+)f", extra)
            return float(k.group(1)) if k else default

        pa = np.float32(pa)
        if pa > knee:
            pa = knee + (pa - knee) * topmul
        stats[i] = dict(zip(STAT_KEYS,
                            (pa,) + tuple(arc(v) for v in
                                          (po, cu, co, kw("st"), kw("shp"),
                                           kw("psp"), kw("dr"), kw("mk")))))
        zurdos[i] = "zur: true" in extra
    return stats, zurdos


def firmas_del_juego():
    """{id: 'LA FIRMA'} desde el switch del HUD (`FirmaHud`).
    ⚠️ M287: el switch se mudó de MatchDirector.cs a MatchDirectorFirmas287.cs (lo usa también
    la tienda). Se leen los dos para que un renglón olvidado en el viejo no se pierda."""
    txt = "".join(open(f, encoding="utf-8-sig").read() for f in (
        MATCHDIRECTOR, MATCHDIRECTOR.replace("MatchDirector.cs", "MatchDirectorFirmas287.cs")))
    firmas = dict(re.findall(r'"([a-z0-9_]+)"\s*=>\s*"([^"]+) \(F\)"', txt))
    # ⚠️ M294/M317 — LA FIRMA PRESTADA. El juego resuelve `FirmaHud(PoderDe(id))`, y `PoderDe` le devuelve
    # al que comparte firma el id del DUEÑO (`PoderPrestado294`, `PoderPrestado317`, ...). Tres SAMURÁI
    # (reverencia, trespulmones, sonny) no tienen renglón propio en el switch: en el juego salen bien y acá
    # quedaban "sin firma". Se replica el préstamo leyendo esos switches, nunca copiándolos.
    import glob as _glob
    carpeta = os.path.dirname(MATCHDIRECTOR)
    for f in sorted(_glob.glob(os.path.join(carpeta, "MatchTuning*.cs"))):
        src = open(f, encoding="utf-8-sig").read()
        for m in re.finditer(r"static string PoderPrestado\w*\(string id\) => id switch\s*\{(.*?)\};",
                             src, re.S):
            for i, dueno in re.findall(r'"([a-z0-9_]+)"\s*=>\s*"([a-z0-9_]+)"',
                                       _sin_comentarios(m.group(1))):
                if i not in firmas and dueno in firmas:
                    firmas[i] = firmas[dueno]
    return firmas


def build_roster_json():
    stats, zurdos = stats_del_juego()
    firmas = firmas_del_juego()
    ids = [i for i, _c, _s, _n in ROSTER_JUEGO]
    sin_datos = [i for i in ids if i not in stats]
    sin_firma = [i for i in ids if i not in firmas and i not in GK_IDS]
    if sin_datos or sin_firma:
        # mismo criterio que auditar_album: gritar, no faltar calladito
        print("!! roster.json INCOMPLETO — sin stats: %s / sin firma: %s"
              % (sin_datos or "-", sin_firma or "-"))
        sys.exit(1)
    # 0-99 con min-max POR ATRIBUTO sobre el plantel, piso 40: el peor del
    # juego en algo sigue siendo un jugador de Fulbito, no un tronco. El techo
    # 99 es del mejor REAL en ese atributo — no hay curva inventada.
    rango = {}
    for k in STAT_KEYS:
        vals = [stats[i][k] for i in ids]
        lo, hi = min(vals), max(vals)
        rango[k] = (lo, (hi - lo) or 1.0)
    jugadores = []
    for i, _cap, slug, nombre in ROSTER_JUEGO:
        jugadores.append({
            "id": i, "slug": slug, "nombre": nombre,
            "firma": firmas.get(i, "ARQUERO" if i in GK_IDS else "?"),
            "gk": i in GK_IDS, "zurdo": zurdos.get(i, False),
            "stats": {k: int(round(40 + 59 * (stats[i][k] - rango[k][0])
                                   / rango[k][1])) for k in STAT_KEYS},
        })
    with open(out("assets", "roster", "roster.json"), "w", encoding="utf-8") as f:
        json.dump(jugadores, f, ensure_ascii=False, separators=(",", ":"))
    print("roster.json: %d jugadores (%d arqueros, %d zurdos)"
          % (len(jugadores), sum(j["gk"] for j in jugadores),
             sum(j["zurdo"] for j in jugadores)))
    return jugadores
# ── equipos.json: el catálogo de equipos, derivado del juego (M153…M173) ─────
# Desde M153 el juego no se arma jugador por jugador: se ELIGE un equipo del
# catálogo (`Equipos.cs`), con formación, arquero, escudo y barras VEL/FUE/PRE/DEF.
# La web lo deriva de ahí por la misma razón que el álbum: una copia a mano se
# desincroniza en silencio. Se parsean CUATRO cosas del juego:
#   1. `Equipos.Catalogo`  — nombre, concepto, formación, gk y los 6 de campo
#   2. `Equipos.EscudoId`  — el slug del escudo (mismo orden que el catálogo)
#   3. `Equipos.AbrevId`   — las tres letras del marcador (ídem)
#   4. `MatchTuning.Formations` — los esquemas con sus SLOTS reales (z, x),
#      que es lo que permite dibujar la mini-cancha de la ficha con las
#      posiciones de verdad y no un dibujito inventado.
#
# ⚠️ LAS BARRAS SE RECALCULAN ACÁ con la MISMA cuenta que `Equipos.Barra()`:
# z contra la media y el desvío del pool DE CAMPO (58), desvío dividido √6
# porque se compara una media de seis, escala 15, clamp 10..95. Cualquier
# desvío de esa réplica publica números que el juego no muestra — por eso
# `tools/verificar_barras.py` (una vez) se comparó contra la salida real de
# `PocEquipos.SimEquipos` (27/27 exactos, 12-ago-2026). Si un perfil de
# `MatchTuning` cambia, las barras de acá se mueven SOLAS igual que en el juego.
EQUIPOS_CS = os.path.join(RAIZ, "game-unity", "FulbitoPenales", "Assets",
                          "Scripts", "Equipos.cs")
ESCUDOS_SRC = os.path.join(RAIZ, "game-unity", "FulbitoPenales", "Assets",
                           "Resources", "Escudos")
ESTADIOS_CS = os.path.join(RAIZ, "game-unity", "FulbitoPenales", "Assets",
                           "Scripts", "Estadios.cs")

# El chequeo de marcas de las CAPTURAS DE SEDE, misma mecánica que los escudos.
# Acá el riesgo es distinto y peor: tres de los ocho estadios llegaron con el
# NOMBRE DE UN ESTADIO REAL pintado en la fachada, en los palcos, en murales y
# en la pantalla, y se despersonalizaron a mano en el repo del juego
# (`assets-src/bodegon_fbx.py`, `monumento_fbx.py`). O sea que acá no alcanza
# con mirar las camisetas: hay que LEER EL ESTADIO — fachada, cartel del
# acceso, pantalla y carteles perimetrales — antes de publicar la foto.
SEDES_APROBADAS = {
    # 25-ago-2026 — las OCHO, miradas a 1280x720 y con zoom a cada superficie
    # que lleva texto. Re-miradas el mismo día al cambiar la vista de `_aerea` a
    # `_web`: los dos encuadres que más cambiaron son el del Bodegón (ahora entra
    # por la boca de la herradura y se ve la cancha y los contenedores) y el de
    # Old Road (ahora se ve la cancha por encima de la tribuna baja); en los dos
    # lo único legible sigue siendo props nuestros. Lo que se lee en las fotos es todo del juego:
    # `FULBITO STADIUM` en la fachada de LA CATEDRAL, `STADIO DELLE CURVE` en la
    # marquesina del italiano, `BODEGÓN XENEIZE` sobre los palcos, `EL MONUMENTO`
    # y `PUERTA LA HINCHADA` en el anillo de M188; los carteles perimetrales y
    # los trapos de la hinchada dicen FULBITO / LA BANDA / AGUANTE / VAMOS, que
    # son props nuestros. Ningún nombre de estadio real, ningún sponsor.
    # ⚠️ La pantalla del italiano muestra `CASA 2-1 OSPITI`, que es el marcador
    # clavado del modelo: no es una marca, pero conviene saber que está ahí
    # antes de que alguien pregunte por qué el resultado no cambia.
    "catedral", "coliseo", "municipal", "stadioitaliano", "oldroad",
    "bodegonxeneize", "elmonumento", "maracuya",
    # 16-sep-2026 — COLISEO GALÁCTICO (M230), sobre `_aerea` (ver SEDE_VISTA_DE).
    # Zoom a la fachada y al anillo de video: dicen `COLISEO GALÁCTICO` y `COPA
    # FULBITO` (los pinta `assets-src/galactico_letreros.py`; el nombre es
    # inventado, no de un estadio real). Carteles perimetrales: LA BANDA /
    # FULBITO / AGUANTE / VAMOS. Sin sponsors.
    "coliseogalactico",
    # 11-oct-2026 — LA LÁMPARA BÁVARA (M259), sobre `_aerea` (ver SEDE_VISTA_DE): la
    # piel de almohadillas entera, sin texto. En la `_web` (que recorta la piel) lo
    # único legible son los trapos nuestros: FULBITO / LA BANDA / VAMOS / EL POTRERO.
    # El nombre es inventado y el marcador dice `LA LÁMPARA BÁVARA · COPA FULBITO`.
    "lalamparabavara",
    # 11-oct-2026 — CAMP CATALÀ (M259i), sobre `_aerea` (ver SEDE_VISTA_DE): el techo-anillo,
    # la fachada ondulada con las ventanas encendidas y el anillo de LED. Lo único legible es
    # `CAMP CATALÀ · COPA FULBITO` en el LED (lo pinta `assets-src/camp_letreros.py`; nombre
    # inventado, y el marcador `LOCAL 2 – 1 VISITANT` del modelo se quitó). Franjas azulgranas y
    # la bandera de cuatro barras: colores, no un escudo. Sin sponsors.
    "campcatala",
    # 26-oct-2026 — LA FOSSA DEL BISCIONE y L'ARENA ETERNA (M266), sobre `_web`, con zoom a cada
    # superficie con texto. LA FOSSA: el marcador dice `LA FOSSA DEL BISCIONE · COPA FULBITO`
    # (nombre inventado) y los trapos AGUANTE / VAMOS. L'ARENA: sólo trapos de la hinchada y la
    # ruina de ladrillo, sin texto. Ningún nombre de estadio real, ningún sponsor.
    "fossabiscione", "arenaeterna",
    # 27-oct-2026 — las DOCE `_ciudad` (del build, con el entorno de M268). Mismos estadios y mismos
    # carteles que las aprobadas arriba, desde otro ángulo y con la ciudad de noche alrededor: lo
    # que se lee son los trapos y carteles nuestros (FULBITO / LA BANDA / VAMOS / DALE CAMPEÓN /
    # EL POTRERO) y los nombres inventados de las sedes. Los edificios del entorno no llevan texto.
    # 27-oct-2026 — LE PARC DE FER (M274), sobre `_ciudad` con zoom a los textos: los trapos VAMOS /
    # LA BANDA / DALE CAMPEÓN / EL POTRERO y la torre de hierro sin cartel. Nombre inventado.
    "parcdefer",
    # 28-oct-2026 — THE ROYAL ARCH (sede 14, M279), sobre `_ciudad` (órbita a 32°, rumbo 180: la torre del reloj adelante): el arco
    # de acero, la torre del reloj y la noria son siluetas genéricas de Londres, sin texto. El friso dice
    # THE ROYAL ARCH (inventado); la tira del techo se despersonalizó (decía el lema del subte) y el
    # roundel del subte se sacó con la estación. Sin sponsors ni nombre de estadio real.
    "royalarch",
    # 29-oct-2026 — EL CARGUERO (sede 15, M277/M280), sobre `_aerea` (ver SEDE_VISTA_DE): el buque
    # fondeado con la jaula, las grúas, el pontón y las lanchas. Lo legible es `EL CARGUERO` en el
    # casco (inventado); las marcas de calado son números sin texto. En el modelo hay además ALTA MAR,
    # BOCA 1/2, BAR, BOLETERÍA y BAÑOS (`assets-src/carguero_*.py`). Trapos nuestros. Sin sponsors.
    "elcarguero",
    # 30-oct-2026 — EL ÚLTIMO PISO (sede 16, M285), sobre `_ciudad` AL ATARDECER (órbita a 18°, rumbo
    # 45, del build con `FULBITO_HORA=ATARDECER`): las dos torres, la ciudad de rascacielos y el cielo
    # de la HORA nueva. Zoom a los carteles: AGUANTE / VAMOS / LA BANDA / DALE CAMPEÓN / EL POTRERO
    # (trapos nuestros) y el marcador LOB 0-0 CIU. El helipuerto lleva una H. Sin sponsors ni nombre
    # de estadio real; las torres son genéricas (pódium, fuste escalonado y aguja).
    "ultimopiso",
    # 2-nov-2026 — ARENA DE LOS FARAONES (sede 17, M288), sobre `_ciudad` AL ATARDECER (órbita a 18°, rumbo
    # 270, del build con `FULBITO_FOTO_SEDE` + `FULBITO_SEDE=ArenaFaraones` + `FULBITO_HORA=ATARDECER`): la
    # pirámide abierta, el desierto, el Nilo con palmeras y una pirámide chica. Lo legible: el marcador
    # FUL 0-0 COL y los trapos LA BANDA / FULBITO / AGUANTE / VAMOS; el friso y los pilonos son jeroglíficos
    # (dibujos, no texto). Nombre inventado, sin sponsors ni estadio real. Neutral: no es la cancha de nadie.
    # ⚠️ Las `_ciudad` de las otras sedes se borraron en la limpieza de disco del 2-nov (no estaban en git):
    # NO correr este script entero hasta volver a sacarlas, o rehace sus webp con la vista de editor.
    "arenafaraones",
    # 3-nov-2026 — SAKURA DŌJŌ (sede 18, M291), sobre `_ciudad` AL ATARDECER (órbita a 32°, rumbo 0, del
    # build con `FULBITO_FOTO_SEDE` + `FULBITO_SEDE=SakuraDojo` + `FULBITO_HORA=ATARDECER`): el techo de
    # cinco niveles con la cancha adentro, las dos pagodas, los torii, los cerezos y el estanque. Lo
    # legible: el marcador CAF 0-0 LUS; los estandartes de la fachada son símbolos, sin letras. Nombre
    # inventado, sin sponsors ni estadio real. Neutral: no es la cancha de nadie.
    "sakuradojo",
    # 10-nov-2026 — las CUATRO de M296-M300, sobre `_web` elegida a mano de las capturas de cada sede
    # (`captures/m296_caballo/general`, `m297_hundida/gol`, `m299_valhalla/general_v4`,
    # `m300_kukulkan/general`): no hay `_ciudad` del build de ninguna. Lo legible son los trapos nuestros
    # (LA BANDA / DALE CAMPEÓN / EL POTRERO / VAMOS) y los carteles perimetrales FULBITO / EL CLÁSICO /
    # MVP. El caballo de madera, el dios con el tridente bajo la cúpula, el drakkar y el puente del
    # arcoíris, y la pirámide escalonada en la selva son dibujos nuestros, sin texto. Nombres inventados,
    # sin sponsors ni estadio real. LA CIUDAD HUNDIDA va desde la cancha (la vista de afuera es todo agua
    # celeste y no se lee el estadio).
    "arenacaballo", "ciudadhundida", "elvalhalla", "templokukulkan",
    # 10-nov-2026 — LUNAR PARK (sede 23, M302), sobre `captures/m302_lunar/general.png` (ver SEDE_FOTO_DE): el
    # cráter con las dos bandejas y los visores dorados, la marquesina de bombitas, la Tierra en el cielo y la
    # torre con el cohete. Lo legible: la marquesina LUNAR PARK / ESTA NOCHE / FULBITO EN LA LUNA (la pinta
    # `assets-src/lunarpark_fbx.py`; nombre inventado del juego, juego de palabras con la Luna) y, chiquitos,
    # los trapos y carteles nuestros. Sin sponsors ni estadio real.
    "lunarpark",
    # 23-nov-2026 — RAPA FÚTBOL (sede 24, M318) y LA PARED AMARILLA (sede 25, M318), del BUILD M318 con
    # `FULBITO_FOTO_SEDE` + `FULBITO_SEDE` + `FULBITO_HORA=ATARDECER`, cuadro 10 y 8 del vuelo de la entrada
    # (la órbita de las dos sale ADENTRO de la cancha: no tienen radio en `Mundo268.radios`). Copiadas a
    # `captures/m318/web/` (ver SEDE_FOTO_DE). Zoom a 2560: RAPA = las tribunas de basalto con los moáis en el
    # borde, las velas y la canoa de vela (no es un logo); lo legible es el marcador MAG 0-0 FUL y los trapos
    # AGUANTE / VAMOS / FULBITO / LA BANDA. LA PARED = la tribuna amarilla alta, el techo de panal, los pilones
    # con tensores y la ciudad; lo legible, el marcador y LA BANDA / FULBITO / AGUANTE / VAMOS. Nombres
    # inventados, sin sponsors ni estadio real.
    "rapafutbol", "paredamarilla",
    # 3-dic-2026 — M333: carteles nuestros y nombres inventados, sin sponsors ni estadio real
    "merseyroad", "boccavesuvio", "intipampa", "totaalarena",
}
# de qué toma cada sede su foto.
# ⚠️ `_web` Y NO `_aerea` (25-ago-2026). Las `_tv` y `_aerea_cruce` están
# encuadradas sobre la cancha —que es igual en las ocho— y ahí las sedes se
# vuelven indistinguibles. Pero la `_aerea` tampoco servía: es el ARRANQUE DEL
# VUELO DE LA CEREMONIA, o sea el MISMO acimut para las ocho, y con un ángulo
# fijo el Bodegón (que es una herradura) se veía por la espalda y Old Road (que
# tiene UNA tribuna alta con techo) salía sin cancha. Rodrigo, mirando las ocho:
# *"la visual del Bodegón Xeneize debería ser desde el otro lado"*, *"en Old Road
# no se ve la cancha"*.
# La `_web` la agregó `PocEstadios.CapturarSedes` en M211 y elige el lado y la
# altura MIDIENDO: entra por el sector más bajo del estadio y se eleva lo que
# haga falta para pasar por encima de ese borde. Se regenera con
#   Unity.exe -batchmode -quit -projectPath <proj> #             -executeMethod PocEstadios.CapturarSedes
SEDE_VISTA = "_web"
# ⚠️ LA EXCEPCIÓN, y por qué es una sola. En COLISEO GALÁCTICO la `_web` entra por
# el lado donde `abrir_techo()` estaciona el techo retráctil: `AcimutBajo` mide la
# ALTURA MÁXIMA del sector, y ese lado es el más bajo, pero la losa del techo
# estacionado queda entre la cámara y la cancha y tapa dos tercios del cuadro
# (captura del 8-sep). La `_aerea` de la misma corrida muestra la piel de LED, las
# bandejas y la cancha. Lo correcto a la larga es que `AcimutBajo` pese lo que
# TAPA y no lo que mide de alto; mientras tanto, la foto se elige acá — mirándola.
# 11-oct-2026 — `lalamparabavara`: la piel es mucho más ancha que el bowl del que sale el
# encuadre de `_web`, que la recorta por los cuatro lados; la `_aerea` la muestra entera.
# 11-oct-2026 — `campcatala`: la `_web` entra por el hueco del techo y es casi toda cubierta;
# la `_aerea` muestra el estadio entero con la fachada.
# 29-oct-2026 — `elcarguero`: no tiene `_ciudad` (va en alta mar, sin ciudad) y la `_web` entra
# desde arriba y es casi toda la red de la jaula; la `_aerea` muestra el barco entero con su nombre.
SEDE_VISTA_DE = {"coliseogalactico": "_aerea", "lalamparabavara": "_aerea", "campcatala": "_aerea",
                 "elcarguero": "_aerea"}
# ⚠️ 27-oct-2026 — `_ciudad` MANDA SOBRE TODO LO DE ARRIBA. Rodrigo: *"me gustaría que rehagamos
# las imágenes de los estadios en la escena de las ciudades donde aparecen ahora en el juego.
# Además que en la arena eterna se note que es el coliseo"*. `CapturarSedes` corre en el editor y
# no prende el entorno de M268 (barrio, foro, ciudad futurista: lo arma `Mundo268` al empezar el
# partido), así que las sedes salían flotando en la nada. Las `_ciudad` salen del BUILD con
# `FULBITO_FOTO_SEDE` (game-unity, MatchDirectorFotoSede272.cs: el vuelo de la entrada y una
# órbita a dos alturas y ocho rumbos), vestidas de su primer local, y se ELIGEN mirándolas: se
# copia la elegida a `captures/sede_<slug>_ciudad.png`. La que no tenga (LA CATEDRAL, que no se
# juega) sigue con su vista de antes.
SEDE_VISTA_CIUDAD = "_ciudad"
# 10-nov-2026 — la foto ELEGIDA A MANO de la carpeta de capturas del hito, sin copiarla a `captures/` (la web no
# escribe en game-unity). MANDA SOBRE `_ciudad` y `_web`. LUNAR PARK: `general` es la toma de TV del vuelo (el
# cráter con la marquesina, la Tierra y el cohete); la `aerea` es cenital y oscura, la `tierra` es desde la cancha.
SEDE_FOTO_DE = {"lunarpark": os.path.join("m302_lunar", "general.png"),
                # 23-nov-2026 — M318: el vuelo de la entrada del build (ver SEDES_APROBADAS)
                "rapafutbol": os.path.join("m318", "web", "sede_rapafutbol.png"),
                "paredamarilla": os.path.join("m318", "web", "sede_paredamarilla.png")}
# 3-dic-2026 — M333: de NOCHE (de día las que se lucen al sol: caballo, carguero, faraones, intipampa, maracuyá, kukulkán, totaal, valhalla), órbita del build (`logs/m332b/fotos.sh`), miradas una por una. Las seis que no están acá
# (lámpara, sakura, hundida, lunar, rapa, pared) se quedan con la foto anterior: se lucen más con su luz.
SEDE_FOTO_DE.update({s: os.path.join("m333_sedes", "web", s + ".png") for s in (
    "coliseo", "municipal", "stadioitaliano", "oldroad", "bodegonxeneize", "elmonumento", "maracuya", "coliseogalactico", "campcatala", "fossabiscione", "arenaeterna", "parcdefer", "royalarch", "elcarguero", "ultimopiso", "arenacaballo", "templokukulkan", "merseyroad", "boccavesuvio", "intipampa", "totaalarena", "arenafaraones", "elvalhalla")})
SEDE_MAX_W = 1280
SEDES_NEUTRALES = {"sakuradojo"}   # sin local a propósito (ver auditar_sedes)
HINCHAS_POR_MUNECO = 2   # lo que dice la web = aforo medido × 2 (ver `sedes.json`)

# El chequeo de marcas de los ESCUDOS, misma mecánica que APROBADOS: el slug
# tiene que estar acá o el script termina con error. Son las parodias de
# `game-unity/tools/gen_escudos.py` — la regla de la casa es que el escudo
# dibuja el CONCEPTO, nunca la marca del club real.
ESCUDOS_APROBADOS = {
    # revisados el 12-ago-2026 (contact sheet + zoom, los 27): ninguno
    # reproduce un escudo registrado. Los tres guiños más fuertes usan
    # símbolos de ciudad o heráldica genérica, no la marca: boke = azul/oro
    # con ancla y estrellas (no el escudo de CABJ), millonetas = banda roja
    # sin monograma, culebra = el biscione visconteo (heráldica de Milán).
    "fulbitofc", "scaloneta22", "scaloneta26", "albiceleste", "boke",
    "scratch", "piernacambiada", "capitanes", "pulmones", "polvora", "magos",
    "galacticos", "jogobonito", "rompehuesos", "vikingos", "ultimotango",
    "potrero", "indomables", "millonetas", "tikitaka", "culebra", "diavolo",
    "viejasenora", "teatro", "parisiens", "cantera", "azzurri",
    # 18-ago-2026 — los CUATRO de M195b/c. Mirados con zoom: ninguno reproduce
    # un escudo registrado ni lleva texto. beatles = cuatro siluetas mop-top
    # alrededor de una pelota (dibuja la BANDA, no el escudo del club de la
    # ciudad); leones = tres cabezas de leon doradas sobre azul, heraldica
    # inglesa generica (mismo criterio que `culebra` con el biscione); bleus =
    # el gallo galo sobre azul con la banda tricolor, emblema nacional, sin
    # hexagono ni siglas; artilleros = DOS canones cruzados con balas de canon,
    # heraldica de artilleria — el escudo real de los Gunners es UN canon solo
    # y lleva el nombre escrito.
    "beatles", "leones", "artilleros", "bleus",
    # 19-ago-2026 — los CUATRO de M196. Los cuatro dibujan HERALDICA
    # NACIONAL O REGIONAL, que es dominio publico, y ninguno lleva texto ni la
    # marca de la federacion: mannschaft = el aguila federal con la banda
    # negro/rojo/oro (no el aguila del DFB, que va con siglas); naranja = el
    # leon rampante naranja sobre azul (armas de los Paises Bajos, no el
    # escudo de la KNVB); bavaros = la corona sobre los rombos blanquiazules
    # (la BANDERA DE BAVIERA, mismo criterio que `culebra` con el biscione).
    # ⚠️ El mas al limite es `aristocratas`: cetro + rosa blanca sobre azul y
    # oro toma el VOCABULARIO heraldico del club de Londres, pero no su leon
    # rampante ni el disco, y va sin nombre. Se aprueba con el mismo criterio
    # que `boke` (azul/oro con ancla y estrellas) y `millonetas` (banda roja
    # sin monograma) — si alguna vez se afina la regla, empezar por este.
    "mannschaft", "naranja", "aristocratas", "bavaros",
    # 25-ago-2026 — los DOS de M206/M210. Mirados con zoom, ninguno lleva texto
    # ni reproduce un escudo registrado: `furia` = un toro dorado embistiendo
    # sobre rojo con banda roja y oro (el toro es iconografia nacional espanola,
    # no el escudo de la RFEF, que va con corona y siglas); `colchoneros` =
    # rayas rojas y blancas con banda azul y un CANDADO al medio — o sea el
    # colchon y el candado, que son los dos apodos, y no el oso con el madrono
    # del club real. Mismo criterio que `boke` y `millonetas`: colores de la
    # camiseta si, marca no.
    "furia", "colchoneros",
    # 3-dic-2026 — los TREINTA Y DOS de M320-M330, mirados en hoja a 225 px: ninguno lleva texto, números ni
    # monograma, y cada uno dibuja el apodo (el burro, el arpa, la locomotora, la llave y el martillo, el búho,
    # la cabra, el barril, el portón, el timón, el submarino). Colores de la camiseta sí, escudo real no.
    "jaquemate", "ciuccio", "guarani", "bolso", "carboneros", "barrioobrero", "caciques", "chuncho", "verdolaga",
    "ballet", "realinca", "mitimundo", "aguilas", "tapatio", "bodeguero", "lepra", "lobodelparque", "franja",
    "fortin", "loboplateado", "timao", "cremas", "albos", "aguilasluz", "dragones", "rocher", "bhoys", "cimbom",
    "leonesvascos", "legioen", "submarino", "aquilotti",
    # 31-ago-2026 — `loba` (M229). Mirado con zoom: un LOBO dorado de perfil,
    # parado y aullando, sobre escudo porpora con borde y banda de oro. Sin
    # texto, sin numeros y sin monograma.
    # ⚠️ LO QUE HAY QUE MIRAR ACA NO ES EL ANIMAL, SON LOS GEMELOS. La loba sola
    # es iconografia de la ciudad de Roma —heraldica publica desde hace veinticinco
    # siglos, igual que el toro de `furia` o el aguila de `mannschaft`—; la que ES
    # el escudo del club es la ESCENA de la loba amamantando a los dos bebes. Este
    # no la tiene: el lobo esta parado y solo, y el prompt de `gen_escudos.py` niega
    # los gemelos con todas las letras. Mismo criterio que `colchoneros`, donde el
    # oso quedo AFUERA por ser el emblema literal del club.
    "loba",
    # 11-oct-2026 — `ciudad` (DEPORTIVO CIUDAD, M259): un perfil de edificios blancos
    # sobre celeste con borde y banda azul marino. Sin texto. Dibuja la CIUDAD, no el
    # emblema del club (ni barco, ni rosa, ni aguila, ni forma redonda).
    "ciudad",
    # 28-oct-2026 — `mengao` (EL MENGÃO) y `charrua` (LA GARRA CHARRÚA). Mirados con zoom:
    # mengao = el Pan de Azúcar blanco sobre negro y franjas rojinegras (dibuja la CIUDAD, sin
    # el buitre ni el monograma CRF); charrua = tres zarpazos blancos sobre celeste con franjas
    # (la garra, sin sol, sin estrellas ni escudo de la AUF). Ninguno lleva texto.
    "mengao", "charrua",
    # 3-nov-2026 — los cuatro de M292, mirados con zoom: cafeteros = un grano de café sobre franjas
    # amarillo/azul/rojo (la bandera, sin escudo de federación); lusos = una carabela sobre olas (sin la
    # cruz ni la esfera armilar); diablos = tridente y cuernos blancos sobre rojo (sin el diablo con
    # tridente de ningún club ni federación); academicos = una corona de laurel azul sobre celeste y
    # blanco partido. Ninguno lleva texto.
    "cafeteros", "lusos", "diablos", "academicos",
    # 10-nov-2026 — los tres de M294/M300, mirados con zoom: samurai = una flor de cerezo rosa sobre negro
    # con borde y banda roja (la flor, sin mon de clan ni kanji); jaguar = cabeza de jaguar sobre verde con
    # una pirámide escalonada abajo (la selva y el templo, sin glifos ni letras); atlantes = un tridente
    # blanco sobre olas en celeste con borde azul marino (el mar, sin corona ni monograma). Ninguno lleva
    # texto ni reproduce un escudo registrado.
    "samurai", "jaguar", "atlantes",
    # 10-nov-2026 — `lunatico` (ATLÉTICO LUNÁTICO, M302), mirado con zoom: una medialuna gris con cráteres y un
    # cohete rojo y blanco despegando, sobre azul noche con borde plateado. Sin texto ni escudo registrado.
    "lunatico",
    # 22-nov-2026 — los OCHO de M317, mirados con zoom sobre `Resources/Escudos/<slug>.png`: `colmena` una abeja
    # sobre panal en amarillo y negro; `peixe` un pez con corona sobre olas, negro y blanco; `scratchold` una
    # pelota de cuero entre laureles con tres estrellas, amarillo con franja azul; `verdao` la cara de un chancho
    # verde; `cuervo` un cuervo sobre bastones azul y rojo; `leonplata` una cabeza de león plateada sobre bastones
    # rojo y blanco; `taco` un taco con cara y penacho sobre verde; `andino` un cóndor delante de una cordillera,
    # azul y rojo. Ninguno lleva texto, siglas ni reproduce un escudo registrado (el concepto, no la marca).
    "colmena", "peixe", "scratchold", "verdao", "cuervo", "leonplata", "taco", "andino",
}

ESCUDO_OUT = 256    # los PNG fuente son 256×256; se convierten sin escalar


def formaciones_del_juego():
    """Los 7 esquemas con sus slots (z, x) reales — GK primero."""
    txt = _sin_comentarios(_leer_tuning())
    bloque = re.search(r"Formations\s*=\s*\{(.*?)\n    \};", txt, re.S).group(1)
    formas = []
    for m in re.finditer(
            r'new Formacion\s*\{\s*name = "([^"]+)",\s*def = (\d+),\s*'
            r'mid = (\d+),\s*fwd = (\d+),\s*slots = new\[\]\s*\{(.*?)\}\s*\}',
            bloque, re.S):
        slots = [[float(z), float(x)] for z, x in
                 re.findall(r"new Vector2\(\s*([-\d.]+)f?,\s*([-\d.]+)f?\s*\)",
                            m.group(5))]
        formas.append({"name": m.group(1), "def": int(m.group(2)),
                       "mid": int(m.group(3)), "fwd": int(m.group(4)),
                       "slots": slots})
    return formas


def equipos_del_juego():
    """El catálogo entero, en su orden (que es el de EscudoId y AbrevId)."""
    txt = _sin_comentarios(open(EQUIPOS_CS, encoding="utf-8").read())
    bloque = re.search(r"Catalogo\s*=[^{]*\{(.*?)\n    \};", txt, re.S).group(1)
    equipos = []
    # el lazy corta en la PRIMERA `}`, que es la del arreglo de ids — como los
    # ids son el último campo del struct, el chunk trae todos los campos
    for m in re.finditer(r"new Equipo\s*\{(.*?)\}", bloque, re.S):
        chunk = m.group(1)
        equipos.append({
            "nombre": re.search(r'nombre = "([^"]+)"', chunk).group(1),
            "form": int(re.search(r"form = (\d+)", chunk).group(1)),
            "gk": re.search(r'gk = "([a-z0-9_]+)"', chunk).group(1),
            "concepto": re.search(r'concepto = "([^"]+)"', chunk).group(1),
            # M177 — la cancha del equipo, como CONSTANTE (`sede = Estadios.Coliseo`).
            # Se resuelve contra `Estadios.cs` mas abajo; se guarda el nombre crudo
            # para que un `sede` que no exista se vea como lo que es.
            "sede_const": re.search(r"sede\s*=\s*Estadios\.(\w+)",
                                    chunk).group(1),
            "ids": re.findall(r'"([a-z0-9_]+)"',
                              chunk.split("ids = new[]")[1]),
        })
    # M197 — LAS LIGAS. Un arreglo paralelo más, como `EscudoId`: `Validar()` en el
    # juego le chequea el largo contra el catálogo, y acá se chequea igual (abajo).
    # ⚠️ EL ORDEN DE `LigaNombre` NO ES ALFABÉTICO NI POR TAMAÑO: es el orden en que
    # el selector del juego cicla las ligas, y por eso es el orden de la web.
    ligas = re.findall(r'"([^"]+)"',
                       re.search(r"LigaNombre\s*=\s*[^{]*\{(.*?)\};", txt,
                                 re.S).group(1))
    liga_de = re.findall(r"Liga(Clubes|Selecciones|Combinados|TuEquipo)",   # M299: la 4.ª liga (FULBITO FC y MI GRUPO)
                         re.search(r"LigaDe\s*=\s*\{(.*?)\};", txt, re.S).group(1))
    # M333: los clubes van en LATINOAMÉRICA o EUROPA según su país (`PaisDe` + `PaisesLatam` de CopaFormatos330.cs)
    orden = {"Latam": 0, "Europa": 1, "Selecciones": 2, "Combinados": 3, "TuEquipo": 4}
    paises = re.findall(r'"([A-Z]{0,2})"', re.sub(r"//[^\n]*", "", re.search(
        r"PaisDe\s*=\s*\{(.*?)\};", txt, re.S).group(1)))
    with open(os.path.join(os.path.dirname(EQUIPOS_CS), "CopaFormatos330.cs"), encoding="utf-8") as f:
        latam = set(re.findall(r'"([A-Z]{2})"', re.search(r"PaisesLatam\s*=\s*\{(.*?)\};", f.read(), re.S).group(1)))
    orden_pais = re.findall(r'"([A-Z]{2})"', re.search(r"PaisOrden\s*=\s*\{(.*?)\};", txt, re.S).group(1))
    escudos = re.findall(r'"([a-z0-9_]+)"',
                         re.search(r"EscudoId\s*=\s*\{(.*?)\};", txt,
                                   re.S).group(1))
    abrevs = re.findall(r'"([A-Z0-9]{2,3})"',
                        re.search(r"AbrevId\s*=\s*\{(.*?)\};", txt,
                                  re.S).group(1))
    if not (len(equipos) == len(escudos) == len(abrevs) == len(liga_de) == len(paises)):
        print("!! equipos.json ROTO — catálogo %d / escudos %d / abrevs %d / ligas %d"
              % (len(equipos), len(escudos), len(abrevs), len(liga_de)))
        sys.exit(1)
    for eq, esc, ab, lg, pais in zip(equipos, escudos, abrevs, liga_de, paises):
        if lg == "Clubes":
            lg = "Latam" if pais in latam else "Europa"
        eq["pais"] = pais
        eq["orden"] = orden_pais.index(pais) if pais in orden_pais else len(orden_pais)
        eq["slug"], eq["abrev"], eq["liga"] = esc, ab, orden[lg]
    # 26-oct-2026 — MI GRUPO (el último del catálogo, `Equipos.Grupo`) NO va en la grilla: es el
    # equipo que cada jugador arma en MI EQUIPO (nombre, escudo, kits, DT, titulares), así que
    # su fila de fábrica no es lo que nadie va a ver. Lo cuenta la sección MI EQUIPO del sitio.
    # Va al final del catálogo, así que sacarlo no corre el índice de ningún otro.
    equipos = [e for e in equipos if e["slug"] != "grupo"]
    # M299 — TU EQUIPO es la última liga y en la web queda VACÍA (adentro sólo está MI GRUPO, que no se
    # publica): una liga sin equipos no lleva sección. Sólo se recortan las del FINAL, así no se corre
    # el índice de ninguna otra.
    while ligas and not any(e["liga"] == len(ligas) - 1 for e in equipos):
        ligas.pop()
    return equipos, ligas


# ============================================================================
# LAS CUATRO BARRAS — replica de `Equipos.Eje` + `Equipos.Barra` (M213)
# ============================================================================
# ⚠️ ERAN TRES Y AHORA SON CUATRO. Entro DEFENSA, y no es una barra mas: las tres
# viejas eran VELOCIDAD / FUERZA / PRECISION, o sea tres formas de medir ATACAR, asi
# que un plantel de marca no tenia donde sumar y salia ultimo. Una web que siga
# iterando `for e in range(3)` no muestra una barra de menos: muestra el catalogo
# ordenado por una idea que el juego ya no tiene.
#
# ⚠️ Los cuatro ejes reparten los NUEVE atributos sin dejar ninguno afuera y SIN USAR
# NINGUNO DOS VECES. Por eso DEFENSA es `marca` PURA: mezclarle `fuerza` la haria
# contar en dos barras y un equipo fuerte se veria defensivo sin serlo.
EJES = ("vel", "fue", "pre", "def")

# ⚠️⚠️ TODA ESTA CUENTA VA EN float32, Y NO ES PEDANTERIA. El juego es C# con `float`
# de 32 bits de punta a punta —los literales `0.60f`, los campos de `Prof`, la suma de
# los seis, la division y la escala— y esta replica en `double` daba 35/37: EL SCRATCH
# y LA CANTERA caian del otro lado del `.5` al redondear. O sea que la diferencia no se
# ve como un error, se ve como **un punto de barra**, que es exactamente el tipo de
# mentira que `verificar_barras.py` existe para cazar. Con f32 dan 37/37 exactos.
#
# ⚠️ `np.float32(x)` en cada constante NO es decorativo: numpy promueve a float64 en
# cuanto se mezcla con un float de Python, y ahi vuelve el problema sin avisar.
f32 = np.float32


def _eje(s, e):
    """Los mismos pesos que `Equipos.Eje` (claves en castellano porque
    `stats_del_juego` ya traduce pace→ritmo, etc.), en float32."""
    if e == 0:                                    # VELOCIDAD
        return f32(0.60) * s["ritmo"] + f32(0.40) * s["gambeta"]
    if e == 1:                                    # FUERZA
        return f32(0.50) * s["pegada"] + f32(0.50) * s["fuerza"]
    if e == 3:                                    # DEFENSA — `marca` pura
        return s["marca"]
    return (f32(0.30) * s["precision"] + f32(0.25) * s["pase"]      # PRECISIÓN
            + f32(0.25) * s["control"] + f32(0.20) * s["comba"])


def barras_del_catalogo(equipos, stats):
    """Replica de `Equipos.Barra`: ESCALA ABSOLUTA contra las anclas del juego.

    ⚠️⚠️ M213 — SE FUE EL z-SCORE, y para esta web es la mejor noticia del hito. El
    z-score era suma cero: se media contra la media del pool, asi que **agregar un
    jugador movia las barras de los 37 equipos** y la pagina quedaba vieja por un
    cambio que no la tocaba. Ahora cada eje se mapea contra un rango fijo, o sea que
    una tarjeta solo cambia si cambio ESE equipo. La nota de `regen_listas.py` sobre
    "un jugador nuevo mueve las 37" describe el mundo anterior a esto.

    ⚠️ Las anclas se LEEN de `Equipos.cs`, no se copian. Son el unico numero de esta
    replica que el juego puede mover sin que nada mas cambie de forma — y si se
    copiaran, la web publicaria la escala vieja sin un solo error. Lo mismo el piso y
    el techo del clamp.
    """
    txt = _sin_comentarios(open(EQUIPOS_CS, encoding="utf-8").read())

    def anclas(nombre):
        b = re.search(nombre + r"\s*=\s*\{([^}]*)\}", txt).group(1)
        return [float(v) for v in re.findall(r"([\d.]+)f", b)]

    lo, hi = anclas("AnclaLo"), anclas("AnclaHi")
    piso, techo = (int(v) for v in
                   re.search(r"Piso = (\d+), Techo = (\d+)", txt).groups())
    if not (len(lo) == len(hi) == len(EJES)):
        print("!! las anclas de Equipos.cs son %d/%d y los ejes son %d — la replica "
              "quedo vieja" % (len(lo), len(hi), len(EJES)))
        sys.exit(1)
    lo = [f32(v) for v in lo]
    hi = [f32(v) for v in hi]
    for eq in equipos:
        for e, k in enumerate(EJES):
            # se acumula de a uno y recien despues se divide, como `Equipos.Barra`:
            # sumar en otro orden en float32 puede dar otro ultimo bit
            t = f32(0.0)
            for i in eq["ids"]:
                t = t + _eje(stats[i], e)
            t = t / f32(len(eq["ids"]))
            u = (t - lo[e]) / (hi[e] - lo[e])
            eq[k] = max(piso, min(techo, round(float(u * f32(100.0)))))
            # el mismo aviso que la assertion de PocEquipos: si un equipo toca el
            # piso o el techo, la escala del juego se quedo corta — y la web estaria
            # dibujando una barra llena que en realidad es "no sabemos cuanto mas".
            if eq[k] <= piso or eq[k] >= techo:
                print("  OJO: %s CLAMPEA en %s=%d — las anclas de Equipos.Barra se "
                      "quedaron cortas" % (eq["nombre"], k.upper(), eq[k]))
    return equipos


def build_equipos_json():
    stats, _zurdos = stats_del_juego()
    catalogo, ligas = equipos_del_juego()
    equipos = barras_del_catalogo(catalogo, stats)
    # ⚠️ `equipos` SIGUE EN EL ORDEN DEL CATÁLOGO y eso no se toca: `copa.json` guarda
    # los ÍNDICES de los 16 sorteados, y el número de la pizarra es el del catálogo.
    # Agrupar por liga es cosa del RENDER (regen_listas.py), no del dato.
    data = {"formaciones": formaciones_del_juego(),
            "ligas": ligas,
            "equipos": [{k: eq[k] for k in
                         ("slug", "nombre", "abrev", "concepto", "form",
                          "gk", "ids", "vel", "fue", "pre", "def", "liga", "orden")}
                        for eq in equipos]}
    with open(out("assets", "equipos", "equipos.json"), "w",
              encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("equipos.json: %d equipos en %d ligas (%s), %d formaciones"
          % (len(equipos), len(ligas),
             " ".join("%s %d" % (n, sum(1 for e in equipos if e["liga"] == i))
                      for i, n in enumerate(ligas)),
             len(data["formaciones"])))
    return equipos


def build_escudos(equipos):
    for eq in equipos:
        p = os.path.join(ESCUDOS_SRC, eq["slug"] + ".png")
        if not os.path.exists(p):
            print("  FALTA", p)
            continue
        Image.open(p).convert("RGBA").save(
            out("assets", "equipos", eq["slug"] + ".webp"),
            "WEBP", quality=90, method=6)
    print("escudos: %d" % len(equipos))


# ============================================================================
# LAS SEDES (M177/M207) — los ocho estadios, derivados igual que el catálogo
# ============================================================================
# Mismo contrato que los equipos y el álbum: la lista SALE DEL JUEGO y las
# tarjetas se regeneran desde el JSON (`tools/regen_listas.py`). Acá hay tres
# números que a mano envejecen sin que nada grite, y los tres ya cambiaron una
# vez cada uno:
#
#   · el AFORO no es capacidad de folleto, es la gente que el sembrador pone de
#     verdad y que `AuditarSedes` cuenta colgando de la sede (4 vértices = 1
#     persona). EL MONUMENTO pasó de 30 163 a 34 483 sin tocar el modelo.
#   · quién juega DE LOCAL en cada una sale de `Equipo.sede`, y un equipo nuevo
#     se reparte solo (LOS COLCHONEROS entró al Coliseo en M206).
#   · dónde se juega LA FINAL no está escrito en ningún lado: es `MasGrande`,
#     o sea la sede jugable con más aforo. Se mudó dos veces —Catedral →
#     delle Curve (M176) → MARACUYÁ (M207)— y las dos veces por un número, no
#     por una decisión escrita. Publicar "la final se juega en X" a mano es
#     exactamente la trampa que `DeRonda` tenía en el juego y que se borró.
def sedes_del_juego(equipos):
    txt = _sin_comentarios(open(ESTADIOS_CS, encoding="utf-8").read())
    # `public const int Catedral = 0, Coliseo = 1, ...` — el nombre de la
    # constante NO es el `id` (Italiano vs StadioItaliano), así que hace falta
    # el mapa para resolver el `sede = Estadios.X` de cada equipo.
    consts = {}
    m = re.search(r"public const int (Catedral\s*=.*?);", txt, re.S)
    for nom, val in re.findall(r"(\w+)\s*=\s*(\d+)", m.group(1)):
        consts[nom] = int(val)
    bloque = re.search(r"Sede\[\]\s+Todos\s*=\s*\{(.*?)\n    \};",
                       txt, re.S).group(1)
    sedes = []
    for s in re.finditer(r"new Sede\s*\{(.*?)\}", bloque, re.S):
        c = s.group(1)
        sedes.append({
            "nombre": re.search(r'nombre = "([^"]+)"', c).group(1),
            "id": re.search(r'id = "(\w+)"', c).group(1),
            "concepto": re.search(r'concepto = "([^"]+)"', c).group(1),
            "aforo": int(re.search(r"aforo = (\d+)", c).group(1)),
            "lista": re.search(r"lista = (true|false)", c).group(1) == "true",
        })
    for sd in sedes:
        sd["slug"] = sd["id"].lower()
        sd["equipos"] = []
    for eq in equipos:
        i = consts.get(eq["sede_const"])
        if i is None or i >= len(sedes):
            print("!! %s tiene sede %r y no existe en Estadios.cs"
                  % (eq["nombre"], eq["sede_const"]))
            sys.exit(1)
        eq["sede"] = i
        sedes[i]["equipos"].append(eq["nombre"])
    # `MasGrande` / `MasChica`: la final y el potrero. Replicados tal cual —
    # recorren en orden y se quedan con el PRIMERO que supera, así que un
    # empate de aforo lo gana el de índice más bajo, igual que el juego.
    jugables = [i for i, s in enumerate(sedes) if s["lista"]]
    final = max(jugables, key=lambda i: (sedes[i]["aforo"], -i))
    potrero = min(jugables, key=lambda i: (sedes[i]["aforo"], i))
    for i, sd in enumerate(sedes):
        sd["final"] = (i == final)
        sd["potrero"] = (i == potrero)
    return sedes


def build_sedes(equipos):
    """El JSON + las ocho fotos. Devuelve las sedes (jugables y apagadas)."""
    sedes = sedes_del_juego(equipos)
    # 27-oct-2026 — sólo las que se JUEGAN. Rodrigo: *"la catedral hay que sacarla porque no la
    # usamos más en el juego"*. Estaba apagada (`lista = false`) y aun así salía su foto y su
    # fila en sedes.json. Una sede que se vuelva a prender en Estadios.cs vuelve sola.
    for sd in sedes:
        if not sd["lista"]:
            viejo = out("assets", "sedes", sd["slug"] + ".webp")
            if os.path.exists(viejo):
                os.remove(viejo)
    for sd in [x for x in sedes if x["lista"]]:
        p = os.path.join(CAPS, SEDE_FOTO_DE.get(sd["slug"], "sede_%s%s.png" % (sd["slug"], SEDE_VISTA_CIUDAD)))
        if not os.path.exists(p):
            p = os.path.join(CAPS, "sede_%s%s.png"
                             % (sd["slug"], SEDE_VISTA_DE.get(sd["slug"], SEDE_VISTA)))
        if not os.path.exists(p):
            print("  FALTA", p)
            continue
        im = Image.open(p).convert("RGB")
        if im.width > SEDE_MAX_W:
            im = im.resize((SEDE_MAX_W,
                            round(im.height * SEDE_MAX_W / im.width)),
                           Image.LANCZOS)
        im.save(out("assets", "sedes", sd["slug"] + ".webp"),
                "WEBP", quality=82, method=6)
    # 27-oct-2026 — LOS HINCHAS DE LA WEB SON EL DOBLE DEL AFORO MEDIDO. Rodrigo: *"en la web
    # podríamos multiplicar por 2 la capacidad que dice, total es ficticio y nadie se va a poner a
    # contar muñequitos"*. `aforo` sigue siendo el del juego (el que decide la final y el potrero);
    # lo que se PUBLICA es `hinchas`.
    for sd in sedes:
        sd["hinchas"] = sd["aforo"] * HINCHAS_POR_MUNECO
    with open(out("assets", "sedes", "sedes.json"), "w", encoding="utf-8") as f:
        json.dump([{k: sd[k] for k in ("slug", "nombre", "concepto", "aforo", "hinchas",
                                       "lista", "equipos", "final", "potrero")}
                   for sd in sedes if sd["lista"]], f, ensure_ascii=False,
                  separators=(",", ":"))
    print("sedes.json: %d sedes jugables (%d apagadas fuera), final en %s"
          % (sum(1 for s in sedes if s["lista"]), sum(1 for s in sedes if not s["lista"]),
             next(s["nombre"] for s in sedes if s["final"])))
    return sedes


def auditar_sedes(sedes):
    """Mismo contrato que `auditar_equipos`: la tarjeta tiene que existir y
    tiene que decir lo que dice el juego."""
    html = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
    problemas = []
    # ⚠️ CERO SEDES NO ES "todo bien": es que el parseo de Estadios.cs se quedo sin
    # matchear (le cambiaron el nombre al arreglo, o la forma del struct). Sin esto,
    # el for de abajo no itera, no hay problemas, y la funcion firma un catalogo que
    # nunca leyo. Es el mismo patron del regex sin anclar de verificar_barras.
    if not sedes:
        problemas.append(
            "NO PARSEE NI UNA SEDE de Estadios.cs" + SALTO
            + "   -> NO es que esten todas bien: es que el chequeo quedo ciego.")
    # ⚠️ Y al reves: una tarjeta publicada que el juego ya no tiene. El for de abajo
    # recorre el JUEGO, asi que una sede que se saca del catalogo se queda para
    # siempre en la pagina sin que nadie la nombre.
    en_html = set(re.findall(r"assets/sedes/([a-z0-9]+)\.webp", html))
    huerfanas = en_html - {s["slug"] for s in sedes if s["lista"]}
    if huerfanas:
        problemas.append("TARJETAS DE SEDE SIN SEDE EN EL JUEGO: %s"
                         % ", ".join(sorted(huerfanas)))
    sin_aprobar = [s["slug"] for s in sedes if s["slug"] not in SEDES_APROBADAS]
    if sin_aprobar:
        problemas.append(
            "CAPTURAS DE SEDE SIN CHEQUEO DE MARCAS (%d): %s\n"
            "   -> abri game-unity/captures/sede_<slug>%s.png y LEE EL ESTADIO\n"
            "      (fachada, accesos, pantalla, carteles): ningun nombre de\n"
            "      estadio real ni sponsor. Recien ahi sumalo a SEDES_APROBADAS."
            % (len(sin_aprobar), ", ".join(sin_aprobar), SEDE_VISTA))
    for sd in sedes:
        if not sd["lista"]:
            # una sede apagada no se publica, y eso no es un error: es contenido
            # que el jugador no puede elegir.
            if "assets/sedes/%s.webp" % sd["slug"] in html:
                problemas.append("SEDE APAGADA PUBLICADA: %s (lista = false)"
                                 % sd["nombre"])
            continue
        i = html.find("assets/sedes/%s.webp" % sd["slug"])
        if i < 0:
            problemas.append("SIN TARJETA EN index.html: %s (%s)"
                             % (sd["slug"], sd["nombre"]))
            continue
        li = html[html.rfind('<li class="sede', 0, i):html.find("</li>", i)]
        # el apóstrofo se publica como entidad (regen_listas.esc): L'ARENA ETERNA
        for que, espera in (("nombre", ">%s</h3>" % sd["nombre"].replace("'", "&#x27;")),
                            ("concepto", ">%s</p>" % sd["concepto"]),
                            ("aforo", "<b>%s</b>" % _miles(sd["aforo"] * HINCHAS_POR_MUNECO))):
            if espera not in li:
                problemas.append(
                    ("TARJETA DE SEDE DESFASADA (%s) en %s: falta %r"
                     % (que, sd["nombre"], espera)) + SALTO
                    + "   -> el juego manda; corre tools/regen_listas.py.")
        # 3-nov-2026 — SAKURA DŌJŌ es NEUTRAL a propósito (Rodrigo: "que quede neutral por ahora"): sale
        # elegida a mano en el amistoso, en la Copa y en el online, no como cancha de un local
        if not sd["equipos"] and sd["slug"] not in SEDES_NEUTRALES:
            problemas.append(
                "SEDE SIN DUENO: %s no es la cancha de ningun equipo\n"
                "   -> en el juego eso es contenido muerto (nunca sale en un\n"
                "      amistoso) y lo avisa PocEquipos.SimEquipos." % sd["nombre"])
    if problemas:
        print("\n" + "=" * 70)
        print("SEDES INCOMPLETAS")
        print("=" * 70)
        for p in problemas:
            print(" - " + p)
        print("=" * 70)
        return False
    print("sedes: %d publicadas, todas aprobadas y en el index"
          % sum(1 for s in sedes if s["lista"]))
    return True


def _miles(n):
    """42427 -> '42.427'. El punto es el separador de miles en es-AR."""
    return "{:,}".format(n).replace(",", ".")


# ============================================================================
# LOS CONTADORES DEL COPY — la última lista a mano que nadie comparaba
# ============================================================================
# Las grillas tienen auditoría desde hace semanas, pero los NÚMEROS SUELTOS del
# copy no tenían ninguna, y el 25-ago-2026 se encontró el zócalo del hero
# diciendo "90 jugadores en 35 equipos" con el juego en 91 y 37 — publicado, en
# la PRIMERA pantalla, y sobrevivió a tres pasadas de las otras auditorías.
#
# ⚠️ LA MITAD ESTÁN ESCRITOS EN LETRAS ("Treinta y siete equipos", "¿Los otros
# cuarenta y siete?"), que es justamente por qué se desfasan: un `35` se ve raro
# al lado de una grilla de 37, y "treinta y cinco" no se ve raro nunca. Por eso
# el chequeo también sabe deletrear.
_UNI = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho",
        "nueve", "diez", "once", "doce", "trece", "catorce", "quince",
        "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte",
        "veintiuno", "veintidós", "veintitrés", "veinticuatro", "veinticinco",
        "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
_DEC = {30: "treinta", 40: "cuarenta", 50: "cincuenta", 60: "sesenta",
        70: "setenta", 80: "ochenta", 90: "noventa"}


def en_letras(n, apocope=False):
    """`apocope` para cuando va delante del sustantivo: «cincuenta y UN poderes»,
    no «cincuenta y uno poderes» (el auditor exigia la forma incorrecta)."""
    if apocope and n % 10 == 1 and n != 11:
        return en_letras(n - 1) + " y un" if n > 30 else ("un" if n == 1 else "veintiún")
    if n < 30:
        return _UNI[n]
    if n == 100:
        return "cien"
    d, u = n // 10 * 10, n % 10
    return _DEC[d] if u == 0 else "%s y %s" % (_DEC[d], _UNI[u])


def mas_de(n):
    """28-oct-2026 — Rodrigo: *"actualizá la web para que diga +40 equipos y +100 jugadores"*.
    El copy no lleva la cuenta exacta sino la DECENA cumplida («+40», «más de cuarenta»): así un
    equipo o un jugador nuevo no obliga a tocar el texto. El auditor sigue derivando el número del
    juego, así que si se cruza la decena siguiente vuelve a avisar."""
    return n // 10 * 10


def auditar_release():
    """La versión y el peso que el HTML trae ESCRITOS tienen que ser los del espejo
    FALLBACK de js/releases.js.

    Con JS, releases.js los pisa al cargar y nadie ve el HTML. Sin JS, y para Google
    y para la vista previa de un link compartido, lo que se ve es el HTML: el 29-oct
    decía M229 y 230 MB con M238 publicado. FALLBACK sí se actualiza en cada release
    (su comentario lo exige), así que es la fuente: un número, un lugar.
    El disco de la tabla de requisitos NO sale de acá (es el juego descomprimido, no
    el instalador): se mide a mano y se redondea a GB."""
    # 9-nov-2026 (M299): las descargas son de itch.io; la fuente de la versión es `VERSION` en releases.js
    # (ya no hay FALLBACK ni peso: itch no expone el tamaño sin clave y el botón dice «itch.io»)
    js = open(os.path.join(WEB, "js", "releases.js"), encoding="utf-8").read()
    html = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
    tag = re.search(r"const VERSION = '([^']+)'", js)
    if not tag:
        print("!! auditar_release no encontró VERSION en releases.js: quedó ciego")
        return False
    tag = tag.group(1)
    esperados = [("versión (zócalo y descarga)", 'data-rel="version">%s<' % tag, 2)]
    faltan = [(q, t, n) for q, t, n in esperados if html.count(t) != n]
    if faltan:
        print("\n" + "=" * 70)
        print("EL HTML ESCRITO NO ES LA VERSIÓN DE releases.js (VERSION = %s)" % tag)
        print("=" * 70)
        for q, t, n in faltan:
            print(" - %s: tiene que estar %d vez/veces %r" % (q, n, t))
        print("=" * 70)
        return False
    print("release: el HTML escrito dice %s, igual que VERSION" % tag)
    return True


def auditar_contadores(equipos, sedes, jugadores, ligas):
    html = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
    # los jugadores DEL JUEGO, no los del álbum: el álbum espera el chequeo de marcas de cada
    # retrato (`APROBADOS`) y puede ir atrás del juego; el contador habla del juego
    txt = _leer_tuning()
    nj = len(set(_lista_cs(txt, "BluePoolIds")) | set(_lista_cs(txt, "GkPoolIds")))
    ne = len(equipos)
    ns = sum(1 for s in sedes if s["lista"])
    campo = sum(1 for j in jugadores if not j["gk"])
    poderes = len({j["firma"] for j in jugadores if not j["gk"]})
    # (qué es, el texto que TIENE que estar, dónde vive)
    esperados = [
        ("zócalo del hero", "<b>+%d</b> jugadores en <b>+%d</b> equipos" % (mas_de(nj), mas_de(ne))),
        ("volanta de equipos", ">Más de %s equipos</p>" % en_letras(mas_de(ne))),
        ("volanta de poderes", ">%s poderes</p>" % en_letras(poderes, True).capitalize()),
        ("volanta de sedes", ">%s canchas</p>" % en_letras(ns, True).capitalize()),
        # los poderes con tarjeta o escena en el carril son a mano; el resto es el resto.
        # ⚠️ Se CUENTAN en el HTML: el 27-oct entraron seis escenas al lado de las tres
        # tarjetas y la nota siguió restando 3 («¿Los otros cincuenta y cuatro?» con
        # nueve a la vista), porque el auditor tenía el 3 escrito a mano.
        ("los poderes que faltan", "¿Los otros %s?" % en_letras(
            poderes - len(re.findall(r'<(?:article class="firma|figure class="poder)\b', html)))),
        ("meta description", "+%d jugadores, +%d equipos, %d canchas, %d poderes"
                             % (mas_de(nj), mas_de(ne), ns, poderes)),
    ]
    # el título de cada liga lleva SU cuenta al lado, y ése es el contador que más
    # fácil se desfasa: un equipo nuevo entra a UNA liga y las otras dos no cambian
    for i, liga in enumerate(ligas):
        n = sum(1 for e in equipos if e["liga"] == i)
        esperados.append(("título de la liga %s" % liga,
                          '>%s <span class="liga__n">%d</span></h3>' % (liga, n)))
    # ⚠️ mismo criterio: si no hay nada que comparar, el que fallo es el chequeo
    if not esperados or not html:
        print("!! auditar_contadores no tenia nada que comparar — quedo ciego")
        return False
    faltan = [(q, t) for q, t in esperados if t not in html]
    if faltan:
        print("\n" + "=" * 70)
        print("CONTADORES DESFASADOS EN EL COPY")
        print("=" * 70)
        for q, t in faltan:
            print(" - %s: falta %r" % (q, t))
        print("   -> son a mano (copy editorial); el juego manda.")
        print("=" * 70)
        return False
    print("contadores: %d jugadores · %d equipos en %d ligas · %d canchas · %d poderes,"
          " todos al dia" % (nj, ne, len(ligas), ns, poderes))
    return True


SALTO = chr(10)

# ⚠️ LA TARJETA DE CADA EQUIPO ES A MANO Y SE DESFASA EN SILENCIO. El 13-ago-2026
# la web mostraba CUATRO formaciones viejas, un nombre viejo (BOKE JRS, que en el
# juego ya era ATLETICO XENEIZE) y LA CANTERA con "Manuelito al arco" cuando su
# arquero es PINOCHO desde siempre. Nada de eso rompe nada: la pagina se ve
# perfecta, sólo miente. Por eso se compara contra `equipos.json`, que sí sale
# del juego.
def _tarjeta_desfasada(html, eq):
    with open(os.path.join(WEB, "assets", "equipos", "equipos.json"),
              encoding="utf-8") as f:
        datos = json.load(f)
    forma = datos["formaciones"][eq["form"]]["name"]
    nombres = {i: n for i, _c, _s, n in ROSTER_JUEGO}
    from regen_listas import titulo   # la misma regla que escribe la tarjeta (import tardío: regen_listas importa este módulo)
    gk = titulo(nombres.get(eq["gk"], eq["gk"]))
    # ⚠️ SI NO ENCUENTRA LA TARJETA, ESO ES UNA FALLA — no un chequeo que se saltea.
    # Con `find` devolviendo -1, `html[ini:-1]` es casi el documento entero y TODOS los
    # `espera` aparecen (los pone otra tarjeta), asi que la funcion devolvia "sin
    # fallas" justo cuando no habia mirado nada. Hoy el llamador ya filtra ese caso,
    # pero el que se apoya en su llamador es el chequeo que un dia se apaga solo.
    fallas = []
    i = html.find("assets/equipos/%s.webp" % eq["slug"])
    ini = html.rfind('<li class="equipo', 0, i) if i >= 0 else -1
    fin = html.find("</li>", i) if i >= 0 else -1
    if i < 0 or ini < 0 or fin < 0:
        return [("TARJETA ILEGIBLE en %s: no encontre su <li> completo en index.html"
                 % eq["nombre"]) + SALTO
                + "   -> NO es que la tarjeta este bien; es que el chequeo no pudo mirarla."]
    li = html[ini:fin]
    for que, espera in (("nombre", ">%s</h3>" % eq["nombre"]),
                        ("concepto", ">%s</p>" % eq["concepto"]),
                        ("formacion", "<b>%s</b>" % forma),
                        ("arquero", "%s al arco" % gk),
                        # ⚠️ se chequean VEL y DEF, no una sola: DEF entro en M213 y
                        # una tarjeta con las tres viejas correctas y sin la cuarta
                        # pasaba el chequeo entera.
                        ("barras", "<b>%d</b>" % eq["vel"]),
                        ("barra DEF", 'title="Defensa">DEF</abbr></dt>'
                                      '<dd><i style="--v:%d">' % eq["def"])):
        if espera not in li:
            fallas.append(
                ("TARJETA DESFASADA (%s) en %s: falta %r"
                 % (que, eq["nombre"], espera))
                + SALTO + "   -> el juego manda; corregi el <li> en index.html.")
    return fallas


def auditar_equipos(equipos):
    """Mismo contrato que `auditar_album`: las listas que tienen que decir lo
    mismo, comparadas — y si no, se grita. Devuelve False si hay problemas."""
    # ⚠️ sin comentarios: `GkPoolIds` tiene uno entre el `=` y la `{` que a
    # `_lista_cs` le devuelve lista vacía — y entonces TODO arquero es "de afuera"
    txt = _sin_comentarios(_leer_tuning())
    pool = set(_lista_cs(txt, "BluePoolIds"))
    gks = set(_lista_cs(txt, "GkPoolIds"))
    html = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
    problemas = []
    sin_aprobar = [eq["slug"] for eq in equipos
                   if eq["slug"] not in ESCUDOS_APROBADOS]
    if sin_aprobar:
        problemas.append(
            "ESCUDOS SIN CHEQUEO DE MARCAS (%d): %s\n"
            "   -> abri Resources/Escudos/<slug>.png, verifica que sea la\n"
            "      parodia y no un escudo real, y sumalo a ESCUDOS_APROBADOS."
            % (len(sin_aprobar), ", ".join(sin_aprobar)))
    for eq in equipos:
        if len(eq["ids"]) != 6 or len(set(eq["ids"])) != 6:
            problemas.append("PLANTEL ROTO en %s: %s"
                             % (eq["nombre"], eq["ids"]))
        afuera = [i for i in eq["ids"] if i not in pool]
        if afuera or eq["gk"] not in gks:
            problemas.append("ID FUERA DEL POOL en %s: %s"
                             % (eq["nombre"], afuera or eq["gk"]))
        # 9-nov-2026: la pizarra ya NO dibuja retratos (discos con el número desde el 26-oct; Rodrigo:
        # "no hacen falta los retratos"), así que un jugador sin retrato aprobado no rompe la ficha.
        if ("assets/equipos/%s.webp" % eq["slug"]) not in html:
            problemas.append("SIN TARJETA EN index.html: %s (%s)"
                             % (eq["slug"], eq["nombre"]))
        else:
            problemas += _tarjeta_desfasada(html, eq)
    # ¿algun escudo huerfano en el juego que el catalogo no usa?
    import glob as _glob
    en_disco = {os.path.basename(p)[:-4]
                for p in _glob.glob(os.path.join(ESCUDOS_SRC, "*.png"))}
    huerfanos = en_disco - {eq["slug"] for eq in equipos}
    if huerfanos:
        problemas.append("ESCUDOS SIN EQUIPO en Resources/Escudos: %s"
                         % ", ".join(sorted(huerfanos)))
    if problemas:
        print("\n" + "=" * 70)
        print("CATALOGO DE EQUIPOS INCOMPLETO")
        print("=" * 70)
        for p in problemas:
            print(" - " + p)
        print("=" * 70)
        return False
    print("equipos: %d, todos aprobados y en el index" % len(equipos))
    return True


# La ventana del busto (cabeza + hombros, sin los brazos en T-pose) NO es fija:
# se MIDE sobre cada render. Antes era la constante BUST = (135, 55, 505, 425),
# calibrada a mano contra los renders viejos de 640x720 — y funcionaba mientras
# todos los retratos salieran del mismo Blender con el mismo encuadre. Dejo de
# funcionar el 30-jul-2026, cuando se agregaron los cinco que faltaban con
# `game-unity/assets-src/render_check_front.py`: ese script encuadra desde el
# bounding box del modelo, asi que el muneco entra mas grande y mas arriba, y la
# ventana fija le cortaba la frente.
# Estas tres fracciones REPRODUCEN la ventana vieja sobre los renders viejos
# (contenido en y 83..636 => lado 370, tope 55, centrado en x=320), asi que las
# 22 figuritas que ya estaban no se mueven un pixel.
BUST_LADO = 0.67    # lado del cuadrado, en alturas de muneco
BUST_TOPE = 0.05    # cuanto aire deja arriba de la cabeza, idem
BUST_OUT = 480

# Los tres retratos que van GRANDES en las tarjetas de jugadas firma. Se sacan
# de la misma fuente que el roster pero a 720 para que no queden blandos.
# ⚠️ Antes esta sección usaba las capturas m24n_* del sim de firmas: salen a
# 1280x720 SIN antialias (PocSetup.ShotWithCam) y se veían pixeladas. Los
# retratos son renders limpios y aguantan cualquier tamaño.
# 27-oct-2026 — EL CAÑONAZO en lugar de LA MURALLA (Rodrigo: «cambiaría la muralla por el Cañonazo»).
FIRMAS_BIG = [("haaland", "el-vikingo"), ("toro", "el-toro"), ("bati", "el-canonazo")]
FIRMA_OUT = 720

# ── Capturas ─────────────────────────────────────────────────────────────────
# ⚠️ NO USAR LAS `postfx_*`. Son el A/B de post-proceso de `PocSetup.SimPostFxAB`,
# que abre la escena en MODO EDITOR y renderiza sin jugar: ningun Animator tickea,
# el director no avanza y la fisica esta quieta. Las tres capturas que estuvieron
# publicadas hasta el 30-jul-2026 salian de ahi, y por eso se veian mal:
#   · todos los jugadores en T-pose,
#   · el arquero parado en vez de volando,
#   · nadie pateando,
#   · y la pelota en el punto del medio — la seccion "El gol" no tenia ni un gol.
# Encima son de 720p (el resto ya esta en 2560x1440), asi que ademas se veian
# blandas en pantalla retina.
# Las `web_*` salen de `PocSetup.SimWeb`, que corre el partido de verdad (mismo
# loop que SimMatch: tickea director + fisica + Animator uno por uno) y dispara
# atado a lo que pasa. Para regenerarlas:
#     Unity.exe -batchmode -quit -projectPath <FulbitoPenales> \
#               -executeMethod PocSetup.SimWeb
# y despues elegir a mano: salen ~40 y sirven tres.
#
# ⚠️ Al elegir: descartar los frames de SAQUE. Con el juego detenido el blend
# tree queda en Speed=0 y los jugadores aparecen con los brazos en cruz. Hay que
# quedarse con frames de pelota EN MOVIMIENTO.
SHOTS = [
    # El hero: el MISMO plano que `assets/video/hero.mp4`, sacado del mismo
    # clip. Antes era `web_tv_08` (un plano mas abierto, con tribuna) y al
    # entrar el video se veia el salto de encuadre. Sale de
    #   ffmpeg -ss 17 -i <grabacion> -frames:v 1 \
    #          -vf "crop=1600:900:352:215" captures/web_hero_still.png
    # El crop saca el HUD del juego (marcador arriba, minimapa y barras
    # abajo, y la pildora del jugador que manejas): en un fondo detras del
    # wordmark, medio marcador cortado se lee como un error.
    ("web_hero_still", "cancha-noche"),
    # La banda de firmas: el MISMO plano que `assets/video/firma.mp4` y del
    # mismo clip, con el mismo crop. Antes era `web_tiro_07` (La Muralla),
    # y quedo mezclado: la foto y el epigrafe decian Muralla y el video que
    # se montaba encima era El Martillazo.
    #   ffmpeg -ss 82.93 -i <grabacion> -frames:v 1 \
    #          -vf "crop=1400:788:452:250,scale=1600:900" captures/web_firma_still.png
    # ⚠️ Este crop es MAS CERRADO que el de las otras dos: deja afuera todo el
    # HUD, incluido el cartel "¡EL MARTILLAZO!" y la pildora del jugador que
    # manejas, que pegada al borde de arriba se leia como cortada. El cartel no
    # se extrana porque el epigrafe de la banda ya nombra la jugada, y de paso el
    # golpe se ve el doble de grande.
    ("web_firma_still", "martillazo"),
    # 26-oct-2026 — las cuatro fotos se rehicieron con el juego de M271 (caras de avatar):
    # el hero sale de `web_tv_06` y el gol de `web_golazo_08` (`PocSetup.SimWeb`), el martillazo
    # de `PocSetup.FotoMartillazo271` (cuadro 056), la caja de `PocSimCajas.FotoCajas` y el
    # selector del build con FULBITO_FOTO_MENU + FULBITO_MENU_ABRIR=sel. Los VIDEOS se sacaron del
    # sitio hasta regrabarlos (eran de las caras de Meshy).
    # 27-oct — las fotos de juego salen del BUILD, no del editor: en el editor los cuerpos de avatar
    # no posan y quedaban en T (Rodrigo). `MatchDirectorRafaga272` (FULBITO_RAFAGA) juega un partido
    # CPU contra CPU, dispara firmas y saca ráfagas sin HUD; acá van las elegidas a ojo.
    ("web_gol_m272", "gol"),
    ("web_poder_el-expreso", "poder-el-expreso"),
    ("web_poder_abracadabra", "poder-abracadabra"),
    ("web_poder_los-tallarines", "poder-los-tallarines"),
    ("web_poder_los-flashes", "poder-los-flashes"),
    # 27-oct: LA PINTURA de Pinturicchio en lugar de EL MAREO (Rodrigo: «el mareo lo podemos cambiar
    # por el bote de pintura de Pinturicchio»).
    ("web_poder_la-pintura", "poder-la-pintura"),
    ("web_poder_la-bomba", "poder-la-bomba"),
    # 22-nov-2026 — EL SOMBRERO de O REI (M317), de la ráfaga del build de Windows M317 (FULBITO_RAFAGA_SOLO=orei,
    # FULBITO_RAFAGA_VICTIMA=1, FULBITO_CAMARA=media, PEIXE PRAIANO vs LA COLMENA): `firma_orei_01_1`, la pelota
    # pasándole por arriba al rival, recortada a 960×540. La fuente vive en la carpeta del hito.
    (os.path.join("m317", "web", "web_poder_el-sombrero"), "poder-el-sombrero"),
    # M172 — la caja sorpresa en el círculo central, los dos equipos alrededor.
    # Sale de `PocSimCajas.FotoCajas` (foto ESCENIFICADA de los props, no un
    # frame de sim): los jugadores están en poses de idle, no en T-pose, así
    # que no le cabe la advertencia de arriba. Es 700px y se muestra a mitad
    # de columna, donde alcanza y sobra.
    # 27-oct: la de FotoCajas (formación quieta y la caja sola) "no parece de un partido" (Rodrigo):
    # sale de PocSetup.FotoCajaPartido271, con el partido jugándose alrededor.
    ("web_caja_m272", "caja-sorpresa"),
    # La pantalla ELEGIR EQUIPOS (25-ago-2026). NO va recortada a 16:9 como las
    # otras: es un menu y recortarlo se come la fila de arriba y la de abajo.
    # Entra por SHOTS —y no como .webp suelto en assets/img, que es como estuvo
    # hasta hoy— por la misma razon que el still del hero: un binario que el
    # build no regenera es un binario que nadie puede rehacer sin adivinar de
    # donde salio.
    # ⚠️ Sale de un screenshot del juego y hay que RECORTARLE DOS COSAS antes de
    # dejarlo en captures/, las dos del 12-ago y las dos volvieron a aparecer:
    #   · el sello de build de abajo a la derecha (es una nota de produccion);
    #   · la barra de ayuda del MENU PRINCIPAL, que se filtra abajo de la del
    #     selector y se lee como un error de render.
    # En la captura de M210 (2478x1534) las dos se van con crop 2478x1476 desde
    # 0,0: la barra dorada del selector termina en y=1474 exacto.
    ("web_selector_still", "selector-equipos"),
]
# ⚠️ Solo van las capturas que el sitio USA. Hasta el 30-jul-2026 esta lista
# generaba tambien `menu`, `atajada` y `partido`, que no estan referenciadas en
# ningun lado —ni en el HTML, ni en el CSS, ni en el JS—: sobraron de una version
# anterior del diseno. Ademas de pesar al pedo, tenian un problema peor: sus
# fuentes (`m15_menu_bg`, `m3_save_5`, `m7_match_mid`) las regenera cualquier sim
# del repo del juego, asi que un `build_assets.py` despues de re-correr SimMatch
# metia en el commit una captura distinta que nadie habia mirado. Antes de sumar
# una captura aca, tiene que existir el lugar donde se muestra.
SHOT_MAX_W = 1600


def out(*parts):
    p = os.path.join(WEB, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def recortar(src_id, slug, carpeta, lado):
    p = os.path.join(CAPS, src_id + "_check_front.png")
    if not os.path.exists(p):
        print("  FALTA", p)
        return
    im = Image.open(p).convert("RGB")
    im.crop(ventana_del_busto(im)).resize((lado, lado), Image.LANCZOS) \
      .save(out("assets", carpeta, slug + ".webp"), "WEBP", quality=84, method=6)


def ventana_del_busto(im):
    """Cuadrado cabeza+hombros, medido sobre el render.

    El fondo de estos renders es un gris plano, asi que el muneco es todo lo que
    se despegue de la esquina. Pero solo se mide el ALTO: horizontalmente se usa
    el centro del CUADRO, no el del bulto, porque los dos pipelines encuadran al
    muneco centrado y con los brazos en T el centro del bulto se corre para el
    lado del que lleva un prop — el martillo del Vikingo lo mueve 40 px, que es
    justo lo que le sacaria de cuadro media cara.
    """
    g = im.convert("L")
    fondo = g.getpixel((2, 2))
    mascara = g.point(lambda v: 255 if abs(v - fondo) > 12 else 0)
    caja = mascara.getbbox()
    if not caja:
        return (0, 0, im.width, im.height)
    _, arriba, _, abajo = caja
    alto = abajo - arriba
    lado = alto * BUST_LADO
    tope = arriba - alto * BUST_TOPE
    # clamp: si el muneco viene pegado al borde de arriba, PIL rellena lo que
    # falta con NEGRO y la figurita sale con una banda encima
    tope = max(0.0, min(tope, im.height - lado))
    cx = im.width / 2
    return (int(cx - lado / 2), int(tope), int(cx + lado / 2), int(tope + lado))


# ⚠️ 26-oct-2026 — SIN ÁLBUM NI PIZARRA CON CARAS. El juego dejó las caras reales (M268: caras de
# avatar) y Rodrigo sacó la sección EL PLANTEL; la pizarra muestra discos con número
# (js/equipos.js). Quedan sólo los tres retratos grandes de LOS PODERES, que salen de los renders
# de los FBX ACTUALES (avatar): `blender -b --factory-startup -P assets-src/render_check_front.py
# -- haaland toro maldini`. `roster.json` sigue: son DATOS (nombres, firmas, stats) que usa la pizarra.
def build_roster():
    # 27-oct-2026: las tres tarjetas grandes muestran la FIRMA EN EL JUEGO (captures/web_card_<slug>.png,
    # cuadradas, de la ráfaga del build) y no el retrato de estudio, que salía en T. Si falta la escena
    # se cae al retrato de antes.
    for src, slug in FIRMAS_BIG:
        esc = os.path.join(CAPS, "web_card_%s.png" % slug)
        if os.path.exists(esc):
            Image.open(esc).convert("RGB").resize((FIRMA_OUT, FIRMA_OUT), Image.LANCZOS).save(
                out("assets", "firmas", slug + ".webp"), "WEBP", quality=82, method=6)
        else:
            recortar(src, slug, "firmas", FIRMA_OUT)
    print("poderes: %d tarjetas grandes" % len(FIRMAS_BIG))


# ── retratos para la pizarra: el gris del estudio se vuelve sólido ───────────
# Los retratos del álbum viven sobre tarjetas oscuras y el gris del render no
# molesta; sobre el VERDE de la mini-cancha ese mismo gris se lee como un
# círculo SEMITRANSPARENTE (bug report de Rodrigo, 12-ago: "están con
# opacidad"). No hay opacidad ninguna — es el fondo del retrato. Acá se
# reemplaza por el sólido oscuro del panel (#1C231C, el mismo `background` que
# el CSS le pone al círculo) y la ficha queda sólida de verdad.
#
# ⚠️ FLOOD-FILL DESDE LOS BORDES, no umbral global: el gris del fondo (~#3a)
# cae en el rango de las barbas y el pelo oscuro, y un umbral por valor le
# haría agujeros a la cara. Lo que se pinta es lo CONECTADO al borde, que es
# la definición de "fondo". Sembrado cada 40 px por los cuatro lados porque
# los brazos en T parten el fondo en regiones que un solo corner no alcanza.
PIZARRA_OUT = 240
PIZARRA_FONDO = (28, 35, 28)    # #1C231C


def build_pizarra():
    for src, slug in ROSTER:
        p = os.path.join(CAPS, src + "_check_front.png")
        if not os.path.exists(p):
            print("  FALTA", p)
            continue
        im = Image.open(p).convert("RGB")
        im = im.crop(ventana_del_busto(im))
        fondo = im.getpixel((2, 2))
        seeds = ([(x, y) for x in range(1, im.width, 40)
                  for y in (1, im.height - 2)]
                 + [(x, y) for y in range(1, im.height, 40)
                    for x in (1, im.width - 2)])
        for xy in seeds:
            px = im.getpixel(xy)
            if all(abs(a - b) <= 26 for a, b in zip(px, fondo)):
                ImageDraw.floodfill(im, xy, PIZARRA_FONDO, thresh=26)
        im = im.resize((PIZARRA_OUT, PIZARRA_OUT), Image.LANCZOS)
        im.save(out("assets", "pizarra", slug + ".webp"),
                "WEBP", quality=84, method=6)
    print("pizarra: %d retratos con fondo solido" % len(ROSTER))


# 27-oct-2026 — LA FOTO DE CADA CAJA (la sección de cajas la cambia al tocar una, js/main.js).
# Salen del build con FULBITO_CAJA_SERIE=1 (game-unity, MatchDirectorRafaga272.cs: se usa cada caja y
# se fotografía su efecto con la cámara de TV) y se ELIGEN a ojo: `captures/web_caja_<id>.png`, 16:9.
# Dos anchos (960 para el celular, 1600 para la compu); la página elige con srcset/sizes.
CAJAS_EFECTO = ["pendiente", "unomas", "arbitro", "colectivo", "turbo", "bateria", "hora", "roja", "dt",
                "doble", "arco", "aspersor", "playa", "luz", "perro", "viento"]


def build_cajas_efecto():
    hechas = 0
    for cid in CAJAS_EFECTO:
        p = os.path.join(CAPS, "web_caja_%s.png" % cid)
        if not os.path.exists(p):
            print("  FALTA", p)
            continue
        im = Image.open(p).convert("RGB")
        for w in (960, 1600):
            im.resize((w, round(w * 9 / 16)), Image.LANCZOS).save(
                out("assets", "img", "cajas-efecto", "%s-%d.webp" % (cid, w)), "WEBP", quality=76, method=6)
        hechas += 1
    print("cajas: %d de %d fotos de efecto" % (hechas, len(CAJAS_EFECTO)))
    return hechas == len(CAJAS_EFECTO)


def build_shots():
    for src, slug in SHOTS:
        p = os.path.join(CAPS, src + ".png")
        if not os.path.exists(p):
            print("  FALTA", p)
            continue
        im = Image.open(p).convert("RGB")
        if im.width > SHOT_MAX_W:
            im = im.resize((SHOT_MAX_W, round(im.height * SHOT_MAX_W / im.width)),
                           Image.LANCZOS)
        im.save(out("assets", "img", slug + ".webp"), "WEBP", quality=80, method=6)
    print("capturas:", len(SHOTS))


# 10-nov-2026 — LA TIRA DE PELOTAS (Rodrigo: las de OPCIONES › PELOTA, muy breve). Las fotos salen del
# editor con `PocPelotasWeb300.Fotos` (game-unity: escena vacía, fondo transparente) en
# `captures/web_pelota_<n>.png`, n = el índice de `Pelota.Nombres` (AUTO, el 0, no es una pelota).
PELOTAS = [(1, "clasica"), (2, "fulbito"), (3, "cuero"), (4, "tradicional"), (5, "estrellas-oro"),
           (6, "estrellas-verde"), (7, "invierno"), (8, "sala")]
PELOTA_OUT = 192


def build_pelotas():
    for n, slug in PELOTAS:
        p = os.path.join(CAPS, "web_pelota_%d.png" % n)
        if not os.path.exists(p):
            print("  FALTA", p, "(queda la publicada)")
            continue
        im = Image.open(p).convert("RGBA")
        x0, y0, x1, y1 = im.getchannel("A").getbbox()
        m = round((x1 - x0) * 0.03)
        im = im.crop((x0 - m, y0 - m, x1 + m, y1 + m)).resize((PELOTA_OUT, PELOTA_OUT), Image.LANCZOS)
        im.save(out("assets", "img", "pelotas", slug + ".webp"), "WEBP", quality=86, method=6)
    print("pelotas: %d" % len(PELOTAS))


# ── El mark de la pelota ─────────────────────────────────────────────────────
def mark(size):
    """El render con alfa, recortado a la pelota y centrado en un cuadrado."""
    if not os.path.exists(MARK_SRC):
        print("!! falta", MARK_SRC, "- rendealo con tools/render_pelota.md")
        sys.exit(1)
    im = Image.open(MARK_SRC).convert("RGBA")
    caja = im.split()[-1].getbbox()
    if caja:
        im = im.crop(caja)
    lado = max(im.size)
    lienzo = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    lienzo.alpha_composite(im, ((lado - im.width) // 2, (lado - im.height) // 2))
    return lienzo.resize((size, size), Image.LANCZOS)


def build_brand():
    # el mark suelto: lo usa el wordmark del hero como fallback de la pelota 3D,
    # y la pelotita de la firma del footer
    mark(512).save(out("assets", "brand", "pelota.webp"), "WEBP",
                   quality=90, method=6, lossless=False)
    # los iconos son otra cosa: el logo de la app + «The Game» manuscrito
    from build_icono import construir as construir_icono
    construir_icono(out)
    iconos_del_juego()
    build_og()
    print("brand: pelota.webp + iconos (build_icono.py) + og-image")

def iconos_del_juego():
    """2026-10-31 — «Fulbito: The Beautiful Game». El apple-touch y el .ico salen del MISMO logo que el juego
    (el dibujo de Rodrigo con la cinta «The Beautiful Game», game-unity/assets-src/logo_base/), no del que dibuja
    build_icono.py con «The Game». El favicon chico (svg/32) sigue siendo la pelota sola: a 32 px la cinta no se lee."""
    unity = os.path.join(os.path.dirname(WEB), "game-unity")
    master = os.path.join(unity, "assets-src", "logo_base", "icon-fulbito-the-beautiful-game.png")
    logo = Image.open(master).convert("RGBA")
    fondo = Image.new("RGBA", (180, 180), NOCHE + (255,))   # iOS no respeta el alfa: fondo noche como el viejo
    fondo.alpha_composite(logo.resize((168, 168), Image.LANCZOS), (6, 6))
    fondo.convert("RGB").save(out("assets", "brand", "apple-touch-180.png"))
    shutil.copyfile(os.path.join(unity, "installer", "fulbito.ico"), out("assets", "brand", "fulbito.ico"))


def build_og():
    """1200x630 — el wordmark sobre la cancha de noche, oscurecida."""
    W, H = 1200, 630
    src = os.path.join(CAPS, "web_tv_08.png")
    # 10-nov-2026: captures/ está fuera de git y la foto se perdió; sin ella se deja la og-image
    # publicada como está (igual que los otros builders cuando falta su captura)
    if not os.path.exists(src):
        print("  FALTA", src, "(queda la og-image publicada)")
        return
    base = Image.open(src).convert("RGB")
    s = max(W / base.width, H / base.height)
    base = base.resize((round(base.width * s), round(base.height * s)), Image.LANCZOS)
    x = (base.width - W) // 2
    y = int((base.height - H) * 0.35)
    im = base.crop((x, y, x + W, y + H)).filter(ImageFilter.GaussianBlur(1.2))

    veil = Image.new("L", (1, H))
    for i in range(H):
        veil.putpixel((0, i), int(150 + 95 * (i / (H - 1)) ** 1.6))
    im = Image.composite(Image.new("RGB", (W, H), NOCHE), im, veil.resize((W, H)))
    im = im.convert("RGBA")

    d = ImageDraw.Draw(im)
    f_big = ImageFont.truetype(FONT_OSWALD, 148)
    f_sub = ImageFont.truetype(FONT_OSWALD, 44)
    f_tag = ImageFont.truetype(FONT_OSWALD, 34)

    def tracked(xy, text, font, fill, track, sombra=None):
        cx, cy = xy
        for ch in text:
            if sombra:
                d.text((cx + sombra[0], cy + sombra[1]), ch, font=font, fill=sombra[2])
            d.text((cx, cy), ch, font=font, fill=fill)
            cx += d.textlength(ch, font=font) + track
        return cx - track

    left, top = 82, 250
    # el relieve dorado es el mismo gesto que el wordmark del sitio (CSS): la
    # letra crema con una sombra dura dorada abajo a la derecha
    end = tracked((left, top), "FULBITO", f_big, CAL, 9, sombra=(6, 7, ORO))
    m = mark(112)
    im.alpha_composite(m, (int(end) + 30, top + 34))

    d.line([(left, top + 196), (left + 108, top + 196)], fill=ORO, width=5)
    tracked((left + 128, top + 176), "THE BEAUTIFUL GAME", f_sub, ORO, 13)   # 2026-10-31: renombre
    tracked((left, top + 250), "FÚTBOL ARCADE 7v7 · GRATIS · PC, MAC Y ANDROID · ONLINE", f_tag,
            (168, 178, 165), 2.5)

    im.convert("RGB").save(out("assets", "brand", "og-image.jpg"), "JPEG",
                           quality=86, optimize=True)


def auditar_album():
    """Compara TRES listas que tienen que decir lo mismo, y grita si no.

    ⚠️ Existe porque el album ya se desincronizo una vez EN SILENCIO (28 jugadores
    contra 50 del juego, durante tres dias). Las tres listas son:
        1. el plantel del juego (`BluePoolIds` + `GkPoolIds`)
        2. `APROBADOS`  — el chequeo de marcas, que es manual a proposito
        3. la grilla de `index.html` — donde el jugador realmente los ve
    Generar el .webp no alcanza: si no hay `<li>` en el HTML, la figurita no existe
    para nadie. Es la misma leccion de `BluePoolIds` vs. los cuerpos de la escena.
    """
    problemas, notas = [], []
    if SIN_APROBAR:
        problemas.append(
            "SIN CHEQUEO DE MARCAS (%d): %s\n"
            "   -> abri game-unity/captures/<id>_check_front.png, HACE ZOOM A LA\n"
            "      CAMISETA (escudos de clubes, sponsors) y si esta limpia sumalo a\n"
            "      APROBADOS. Ver README seccion 'Chequeo de marcas'."
            % (len(SIN_APROBAR), ", ".join(SIN_APROBAR)))
    # LOS CHOQUES DE SLUG NO SON UNA FALLA: SON UNA NOTA. Estuvieron en `problemas`
    # hasta el 26-ago-2026 y eso dejaba el build ROJO PARA SIEMPRE — `SLUGS_CONGELADOS`
    # existe justamente para que la derivacion NO coincida, asi que cada congelado
    # garantiza un choque en cada corrida. Un build que siempre termina en rojo deja de
    # ser una senal: el que lo mira aprende a ignorar la salida, y el dia que hay un
    # problema de verdad queda enterrado entre seis avisos que ya sabe que no importan.
    # Se siguen imprimiendo —la informacion sirve— pero ya no tumban la corrida.
    for i, congelado, derivado in SLUG_CHOQUES:
        notas.append(
            "SLUG CONGELADO: '%s' se publica como '%s' y de `NombreDe` ahora sale "
            "'%s'." % (i, congelado, derivado)
            + SALTO + "   Se publica el viejo A PROPOSITO, para no romper la URL. Si"
            + SALTO + "   querés que la URL siga al nombre: sacalo de SLUGS_CONGELADOS"
            + SALTO + "   y meté el viejo en ALIAS_SLUG (js/roster.js), que sostiene"
            + SALTO + "   los links que ya andan dando vueltas.")
    # ¿estan todos en la grilla del sitio?
    html = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
    faltan_html = [s for _i, _c, s, _n in ROSTER_JUEGO
                   if ("assets/roster/%s.webp" % s) not in html]
    if faltan_html:
        problemas.append(
            "SIN <li> EN index.html (%d): %s\n"
            "   -> el .webp se genera igual, pero en el sitio NO SE VE."
            % (len(faltan_html), ", ".join(faltan_html)))
    if problemas:
        print("\n" + "=" * 70)
        print("ALBUM INCOMPLETO")
        print("=" * 70)
        for p in problemas:
            print(" - " + p)
        print("=" * 70)
        return False
    for n in notas:
        print(" · " + n)
    print("album: %d jugadores, todos aprobados y en el index (%d slug congelado)"
          % (len(ROSTER_JUEGO), len(notas)))
    return True


if __name__ == "__main__":
    build_brand()
    build_roster()
    build_roster_json()
    equipos = build_equipos_json()
    build_escudos(equipos)
    sedes = build_sedes(equipos)
    build_shots()
    build_pelotas()
    cajas_ok = build_cajas_efecto()
    ok = auditar_equipos(equipos) and cajas_ok
    ok = auditar_sedes(sedes) and ok
    with open(out("assets", "roster", "roster.json"), encoding="utf-8") as f:
        ok = auditar_contadores(equipos, sedes, json.load(f),
                                json.load(open(out("assets", "equipos",
                                                   "equipos.json"),
                                               encoding="utf-8"))["ligas"]) and ok
    ok = auditar_release() and ok
    print("listo")
    # ⚠️ sale con error DESPUES de generar todo: los assets quedan igual, pero el
    # que corrio esto se entera. Un album incompleto que termina en verde es
    # exactamente como se perdieron doce jugadores durante tres dias.
    sys.exit(0 if ok else 1)
