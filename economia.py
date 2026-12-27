"""Economía de Unknown: moneda Momentum, niveles por actividad y el comando .work."""
import math
import random
import time
from contextlib import closing

import reacciones

MONEDA = "Momentum"
ESPERA_WORK = 3600          # 1 hora
XP_WORK = 15
XP_MENSAJE = 1
XP_ENTRE_MENSAJES = 30      # segundos mínimos entre dos mensajes que suman XP (anti-spam)
XP_NIVEL = 25               # nivel = int(sqrt(xp / 25)) + 1
PROB_MAL_DIA = 0.08
PROB_PROPINA = 0.05

# (emoji, oficio, frase, mínimo, máximo)
TRABAJOS = {
    "basico": [
        ("🧹", "Barrendero del cementerio", "barrió las tumbas antes del amanecer", 40, 90),
        ("🕯️", "Vendedor de velas", "vendió velas a los que le temen a la oscuridad", 40, 90),
        ("🐦‍⬛", "Cuidador de cuervos", "alimentó a los cuervos de la torre", 40, 90),
        ("🪦", "Limpiador de lápidas", "le sacó el musgo a unas lápidas viejas", 40, 90),
        ("🥀", "Florista de funerales", "armó coronas de rosas negras", 40, 90),
        ("🔔", "Campanero", "tocó las campanas a medianoche", 40, 90),
        ("🪣", "Aguatero del pantano", "cargó baldes de agua turbia", 40, 90),
        ("🧺", "Lavandero de mortajas", "lavó mortajas en el río", 40, 90),
        ("🕸️", "Quitatelarañas", "limpió las telarañas de la cripta", 40, 90),
        ("🪵", "Leñador del bosque oscuro", "cortó leña entre los árboles torcidos", 40, 90),
        ("🥖", "Panadero de madrugada", "horneó pan negro para los insomnes", 40, 90),
        ("🗝️", "Cuidador de llaves", "ordenó un manojo de llaves oxidadas", 40, 90),
    ],
    "normal": [
        ("⚰️", "Sepulturero", "cavó tumbas toda la noche", 80, 150),
        ("🔨", "Herrero", "forjó cadenas para una cripta", 80, 150),
        ("👻", "Cazador de sombras", "atrapó unas sombras rebeldes", 80, 150),
        ("🍺", "Tabernero", "atendió a los muertos en la taberna", 80, 150),
        ("🏹", "Cazador de lobos", "espantó a una manada de lobos", 80, 150),
        ("🎻", "Violinista fúnebre", "tocó en un entierro de lujo", 80, 150),
        ("🕰️", "Relojero embrujado", "arregló un reloj que marcaba la hora de los muertos", 80, 150),
        ("🧵", "Costurero de capas", "cosió capas para una familia de vampiros", 80, 150),
        ("🚪", "Guardia de la mansión", "vigiló la mansión de la colina", 80, 150),
        ("🐴", "Cochero de la noche", "llevó un carruaje sin farolas por el bosque", 80, 150),
        ("🪓", "Verdugo retirado", "afiló hachas para el pueblo", 80, 150),
        ("📖", "Bibliotecario prohibido", "ordenó libros que no deberían existir", 80, 150),
    ],
    "bueno": [
        ("🌙", "Mercader nocturno", "vendió amuletos bajo la luna", 140, 230),
        ("🧛", "Cazavampiros", "le dejó sin colmillos a un vampiro", 140, 230),
        ("⚗️", "Alquimista", "vendió una poción que nadie entendió", 140, 230),
        ("📜", "Escriba oscuro", "copió un grimorio prohibido", 140, 230),
        ("🔮", "Vidente de feria", "leyó el futuro a un cliente asustado", 140, 230),
        ("🗡️", "Mercenario de las sombras", "cumplió un encargo sin hacer preguntas", 140, 230),
        ("🦇", "Domador de murciélagos", "presentó su espectáculo de murciélagos", 140, 230),
        ("🧪", "Boticario maldito", "preparó un remedio para una maldición menor", 140, 230),
        ("🛡️", "Guardián de la catedral", "defendió la catedral de unos saqueadores", 140, 230),
        ("🕷️", "Criador de arañas gigantes", "vendió huevos de araña a un coleccionista", 140, 230),
        ("🏰", "Constructor de castillos", "reforzó los muros de un castillo", 140, 230),
        ("🎭", "Actor del teatro macabro", "protagonizó una función de terror", 140, 230),
    ],
    "raro": [
        ("💀", "Ladrón de criptas", "saqueó una cripta olvidada", 250, 400),
        ("🏺", "Vendedor de reliquias", "vendió una reliquia maldita", 250, 400),
        ("👑", "Cazatesoros", "encontró un tesoro enterrado", 250, 400),
        ("🐉", "Cazador de dragones", "le arrancó una escama a un dragón dormido", 250, 400),
        ("🩸", "Banquero de los vampiros", "administró la fortuna de un conde inmortal", 250, 400),
        ("🌑", "Invocador de demonios", "cerró un trato con un demonio y salió ganando", 250, 400),
        ("🪄", "Hechicero real", "lanzó un hechizo para el rey", 250, 400),
        ("⚔️", "Campeón del torneo oscuro", "ganó un duelo a medianoche", 250, 400),
    ],
}
MAL_DIA = ["se le cayó la mitad del botín", "un cuervo se llevó parte de la paga",
           "le pagaron con la mitad de lo prometido"]
PROPINAS = ["un desconocido le dejó propina", "encontró unas monedas en el suelo",
            "un fantasma agradecido le dio un extra"]


# ── Datos ─────────────────────────────────────────────────────────────────
def _db():
    con = reacciones._db()
    con.execute("""CREATE TABLE IF NOT EXISTS economia (
        chat TEXT NOT NULL, de INTEGER NOT NULL,
        arums INTEGER NOT NULL DEFAULT 0, xp INTEGER NOT NULL DEFAULT 0,
        works INTEGER NOT NULL DEFAULT 0, ultimo_work REAL NOT NULL DEFAULT 0,
        ultimo_xp REAL NOT NULL DEFAULT 0, PRIMARY KEY (chat, de))""")
    return con


def _fila(con, chat, pk):
    con.execute("INSERT OR IGNORE INTO economia (chat, de) VALUES (?,?)", (str(chat), int(pk)))
    return con.execute("SELECT arums, xp, works, ultimo_work, ultimo_xp FROM economia WHERE chat=? AND de=?",
                       (str(chat), int(pk))).fetchone()


def nivel(xp):
    return int(math.sqrt(max(xp, 0) / XP_NIVEL)) + 1


def xp_mensaje(t, m):
    """Cada mensaje suma 1 XP (como mucho uno cada 30 s por persona)."""
    pk, ahora = int(m.user_id), time.time()
    with reacciones._lock, closing(_db()) as con, con:
        _, _, _, _, ult = _fila(con, t.id, pk)
        if ahora - ult >= XP_ENTRE_MENSAJES:
            con.execute("UPDATE economia SET xp=xp+?, ultimo_xp=? WHERE chat=? AND de=?",
                        (XP_MENSAJE, ahora, str(t.id), pk))


# ── Utilidades de texto ───────────────────────────────────────────────────
def fmt(n):
    return f"{n:,}".replace(",", ".")


def _tiempo(seg):
    seg = int(math.ceil(seg))
    if seg >= 3600:
        h, mi = divmod(seg, 3600)[0], (seg % 3600 + 59) // 60
        if mi == 60:
            h, mi = h + 1, 0
        return f"{h} h" + (f" {mi} min" if mi else "")
    if seg >= 60:
        return f"{(seg + 59) // 60} min"
    return f"{seg} s"


def pesos(niv):
    """Probabilidades (%) de cada tipo de trabajo según el nivel: más nivel, mejores trabajos."""
    k = min(max(niv - 1, 0), 20)
    return {"basico": 40 - 1.5 * k, "normal": 35.0, "bueno": 20 + 0.75 * k, "raro": 5 + 0.75 * k}


def elegir_trabajo(niv):
    p = pesos(niv)
    tipo = random.choices(list(p), weights=list(p.values()))[0]
    return tipo, random.choice(TRABAJOS[tipo])


# ── Comando .work ─────────────────────────────────────────────────────────
def work(cl, t, m, args, mi_usuario=""):
    tid, pk = t.id, int(m.user_id)
    nombre = reacciones.usuario_en_chat(t, pk) or "alguien"
    ahora = time.time()
    with reacciones._lock, closing(_db()) as con, con:
        arums, xp, works, ult, _ = _fila(con, tid, pk)
        falta = ult + ESPERA_WORK - ahora
        if falta > 0:
            cl.direct_send(f"⏳ @{nombre}, aún estás cansado\n\nVuelve en {_tiempo(falta)}", thread_ids=[tid])
            return False
        niv0 = nivel(xp)
        tipo, (emoji, oficio, frase, lo, hi) = elegir_trabajo(niv0)
        pago = random.randint(lo, hi)
        suceso = ""
        r = random.random()
        if r < PROB_MAL_DIA:
            pago = max(1, pago // 2)
            suceso = f"😵 Mal día: {random.choice(MAL_DIA)}"
        elif r < PROB_MAL_DIA + PROB_PROPINA:
            extra = random.randint(10, 40)
            pago += extra
            suceso = f"🎁 Propina de +{extra}: {random.choice(PROPINAS)}"
        arums += pago
        xp += XP_WORK
        con.execute("UPDATE economia SET arums=?, xp=?, works=works+1, ultimo_work=? WHERE chat=? AND de=?",
                    (arums, xp, ahora, str(tid), pk))
    niv1 = nivel(xp)

    partes = []
    if tipo == "raro":
        partes.append("✨ ¡Trabajo raro!")
    partes.append(f"{emoji} {oficio}")
    partes.append(f"@{nombre} {frase} y ganó\n💰 +{fmt(pago)} {MONEDA}")
    if suceso:
        partes.append(suceso)
    partes.append(f"🏦 Saldo: {fmt(arums)} {MONEDA}\n⭐ Nivel {niv1}")
    if niv1 > niv0:
        partes.append(f"🆙 ¡Subiste al nivel {niv1}!")
    partes.append("⏳ Próximo trabajo en 1 hora")
    cl.direct_send("\n\n".join(partes), thread_ids=[tid])
    return True


# ── .daily: bono diario con racha ─────────────────────────────────────────
TZ_HORAS = -5               # el día cambia a las 12:00 AM hora de Colombia
DAILY_BASE = 150
DAILY_SUBE = 20             # +20 por cada día seguido...
DAILY_TOPE = 30             # ...hasta el día 30 (después ya no sube, pero la racha sigue contando)
DAILY_XP_BASE = 30
DAILY_XP_SUBE = 3
# premios extra: (condición sobre la racha, Momentum, XP, texto)
PREMIOS_RACHA = [
    (lambda r: r == 7, 500, 100, "7 días seguidos"),
    (lambda r: r == 14, 1000, 200, "14 días seguidos"),
    (lambda r: r % 30 == 0, 3000, 500, "{r} días seguidos"),
    (lambda r: r % 100 == 0, 10000, 1000, "¡{r} días! Leyenda"),
]


def _dia(ahora=None):
    return int(((ahora if ahora is not None else time.time()) + TZ_HORAS * 3600) // 86400)


def _a_medianoche(ahora=None):
    ahora = ahora if ahora is not None else time.time()
    return 86400 - ((ahora + TZ_HORAS * 3600) % 86400)


def _daily_valores(r):
    k = min(r, DAILY_TOPE) - 1
    return DAILY_BASE + DAILY_SUBE * k, DAILY_XP_BASE + DAILY_XP_SUBE * k


def _proximo_premio(r):
    d = r + 1
    while True:
        if any(c(d) for c, *_ in PREMIOS_RACHA):
            return d
        d += 1


def _db_racha():
    con = _db()
    con.execute("""CREATE TABLE IF NOT EXISTS racha (
        chat TEXT NOT NULL, de INTEGER NOT NULL, dias INTEGER NOT NULL DEFAULT 0,
        ultimo INTEGER NOT NULL DEFAULT 0, mejor INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (chat, de))""")
    return con


def daily(cl, t, m, args, mi_usuario="", ahora=None):
    tid, pk = t.id, int(m.user_id)
    nombre = reacciones.usuario_en_chat(t, pk) or "alguien"
    ahora = ahora if ahora is not None else time.time()
    hoy = _dia(ahora)
    with reacciones._lock, closing(_db_racha()) as con, con:
        con.execute("INSERT OR IGNORE INTO racha (chat, de) VALUES (?,?)", (str(tid), pk))
        dias, ultimo, mejor = con.execute("SELECT dias, ultimo, mejor FROM racha WHERE chat=? AND de=?",
                                          (str(tid), pk)).fetchone()
        if ultimo == hoy:
            cl.direct_send(f"⏳ @{nombre}, ya cobraste tu bono de hoy\n\n🔥 Racha: {dias} {'día' if dias == 1 else 'días'}\n\n"
                           f"Vuelve mañana desde las 12:00 AM (en {_tiempo(_a_medianoche(ahora))})", thread_ids=[tid])
            return False
        perdio = dias if (ultimo and ultimo < hoy - 1 and dias > 1) else 0
        dias = dias + 1 if ultimo == hoy - 1 else 1
        mejor = max(mejor, dias)
        pago, xp_gana = _daily_valores(dias)
        extras = []
        for cond, mom, xpx, texto in PREMIOS_RACHA:
            if cond(dias):
                pago += mom
                xp_gana += xpx
                extras.append((mom, texto.format(r=dias)))
        arums, xp, *_ = _fila(con, tid, pk)
        niv0 = nivel(xp)
        arums += pago
        xp += xp_gana
        con.execute("UPDATE economia SET arums=?, xp=? WHERE chat=? AND de=?", (arums, xp, str(tid), pk))
        con.execute("UPDATE racha SET dias=?, ultimo=?, mejor=? WHERE chat=? AND de=?", (dias, hoy, mejor, str(tid), pk))
    niv1 = nivel(xp)

    partes = [f"🎁 Bono diario\n\n@{nombre} cobró su bono y ganó\n💰 +{fmt(pago)} {MONEDA}\n⭐ +{xp_gana} XP"]
    if perdio:
        partes.append(f"💔 Perdiste tu racha de {perdio} días, empiezas de nuevo")
    partes.append(f"🔥 Racha: {dias} {'día' if dias == 1 else 'días'}")
    for mom, texto in extras:
        partes.append(f"🎉 {texto}: premio extra +{fmt(mom)} {MONEDA}")
    partes.append(f"🏦 Saldo: {fmt(arums)} {MONEDA}\n⭐ Nivel {niv1}")
    if niv1 > niv0:
        partes.append(f"🆙 ¡Subiste al nivel {niv1}!")
    falta = _proximo_premio(dias) - dias
    partes.append(f"🎯 Próximo premio de racha en {falta} {'día' if falta == 1 else 'días'}\n"
                  f"⏳ Próximo bono: mañana desde las 12:00 AM (en {_tiempo(_a_medianoche(ahora))})")
    cl.direct_send("\n\n".join(partes), thread_ids=[tid])
    return True
