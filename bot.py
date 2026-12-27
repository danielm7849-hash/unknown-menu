import getpass
import json
import random
import re
import threading
import time
import unicodedata
from functools import partial
from pathlib import Path

from instagrapi import Client
from instagrapi.exceptions import LoginRequired

import afk
import autoreaccion
import avatar
import cuenta
import bienvenida
import diseno
import economia
import matrimonio
import reacciones
import ruleta
import ship
import stats
import sticker
import style
import tienda

SESSION = Path("session.json")
MENU_URL = "https://danielm7849-hash.github.io/unknown-menu/"
MENU_JSON = Path.home() / "axus-menu" / "commands.json"
CMD_RE = re.compile(r"^[.!+\-/]([A-Za-zÁÉÍÓÚÑáéíóúñ]+)(?:\s+(.*))?$", re.S)

FAST = (2.0, 3.5)    # segundos entre revisiones tras un comando reciente
SLOW = (5.0, 8.0)    # segundos entre revisiones en reposo
ACTIVE_FOR = 120     # cuánto tiempo se queda en modo rápido tras un comando
AUTOREACCION = True   # False = el bot ya no reacciona con emojis a los comandos
SIN_REACCION = set()  # comandos a los que NO reacciona aunque esté activada, ej: {"ping", "menu"}
COOLDOWN = 3         # segundos entre comandos de la misma persona

ME_USER = ""

STATS = {"api_ms": None, "render_ms": None, "send_ms": None,
         "start": time.time(), "mode": "reposo", "interval": "—"}


def norm(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def rango(r):
    return f"{r[0]:g}–{r[1]:g} s"


def msg_delay(m):
    """Segundos desde que se escribió el mensaje hasta ahora (None si la hora no cuadra)."""
    try:
        d = time.time() - m.timestamp.timestamp()
        return d if 0 <= d < 600 else None
    except Exception:
        return None


# ── Comandos ──────────────────────────────────────────────────────────────
def cmd_ping(cl, t, m, args):
    thread_id = t.id
    detect = msg_delay(m)
    stats = dict(STATS, detect=detect, uptime_s=time.time() - STATS["start"])
    try:
        t0 = time.perf_counter()
        path = style.render_ping(stats)
        STATS["render_ms"] = (time.perf_counter() - t0) * 1000
        t1 = time.perf_counter()
        cl.direct_send_photo(path, thread_ids=[thread_id])
        STATS["send_ms"] = (time.perf_counter() - t1) * 1000
    except Exception as e:
        print("  fallo con la imagen:", type(e).__name__, str(e)[:100])
        cl.direct_send("pong", thread_ids=[thread_id])
        return
    print(f"  ping: detección {style.fmt_s(detect)}, imagen {style.fmt_ms(STATS['render_ms'])}, "
          f"envío {style.fmt_ms(STATS['send_ms'])}")


def cmd_menu(cl, t, m, args):
    thread_id = t.id
    txt = "📖 Menú de comandos de Unknown\n" + MENU_URL
    try:
        cl.direct_send(txt, thread_ids=[thread_id])
    except Exception as e:
        print("  fallo al mandar el menú:", type(e).__name__, str(e)[:100])


def cmd_aviso(tipo, cl, t, m, args):
    try:
        return bienvenida.comando(cl, t, m, args, tipo)
    except Exception as e:
        print(f"  fallo en .{tipo}:", type(e).__name__, str(e)[:120])
        return False


def cmd_reaccion(accion, cl, t, m, args):
    try:
        return reacciones.ejecutar(cl, accion, t, m, args, ME_USER)
    except Exception as e:
        print("  fallo en la reacción:", type(e).__name__, str(e)[:120])
        return False


def cmd_afk(cl, t, m, args):
    try:
        return afk.comando(cl, t, m, args)
    except Exception as e:
        print("  fallo en .afk:", type(e).__name__, str(e)[:120])
        return False


def cmd_avatar(cl, t, m, args):
    try:
        return avatar.comando(cl, t, m, args, ME_USER)
    except Exception as e:
        print("  fallo en .avatar:", type(e).__name__, str(e)[:120])
        return False


def cmd_top(cl, t, m, args):
    try:
        return stats.comando(cl, t, m, args)
    except Exception as e:
        print("  fallo en .top:", type(e).__name__, str(e)[:120])
        return False


def cmd_ship(cl, t, m, args):
    try:
        return ship.comando(cl, t, m, args, ME_USER)
    except Exception as e:
        print("  fallo en .ship:", type(e).__name__, str(e)[:120])
        return False


def cmd_ruleta(cl, t, m, args):
    try:
        return ruleta.comando(cl, t, m, args, ME_USER)
    except Exception as e:
        print("  fallo en .ruleta:", type(e).__name__, str(e)[:120])
        return False


def cmd_sticker(cl, t, m, args):
    try:
        return sticker.comando(cl, t, m, args, ME_USER)
    except Exception as e:
        print("  fallo en .sticker:", type(e).__name__, str(e)[:120])
        return False


def cmd_work(cl, t, m, args):
    try:
        return economia.work(cl, t, m, args, ME_USER)
    except Exception as e:
        print("  fallo en .work:", type(e).__name__, str(e)[:120])
        return False


def _cta(fn, nombre):
    def f(cl, t, m, args):
        try:
            return fn(cl, t, m, args, ME_USER)
        except Exception as e:
            print(f"  fallo en .{nombre}:", type(e).__name__, str(e)[:120])
            return False
    return f


cmd_nota = _cta(cuenta.nota, "nota")
cmd_historia = _cta(cuenta.historia, "historia")
cmd_fondo = _cta(cuenta.fondo, "fondo")
cmd_musica = _cta(cuenta.musica, "musica")
cmd_subir = _cta(cuenta.subir, "subir")
cmd_cancelar = _cta(cuenta.cancelar, "cancelar")
cmd_like = _cta(cuenta.like, "like")
cmd_seguirme = _cta(cuenta.seguirme, "seguirme")
cmd_aprobar = _cta(cuenta.aprobar, "aprobar")
cmd_rechazar = _cta(cuenta.rechazar, "rechazar")
cmd_banear = _cta(cuenta.banear, "banear")
cmd_desbanear = _cta(cuenta.desbanear, "desbanear")


def _mat(fn, nombre):
    def f(cl, t, m, args):
        try:
            return fn(cl, t, m, args, ME_USER)
        except Exception as e:
            print(f"  fallo en .{nombre}:", type(e).__name__, str(e)[:120])
            return False
    return f


cmd_marry = _mat(matrimonio.marry, "marry")
cmd_si = _mat(matrimonio.si, "si")
cmd_no = _mat(matrimonio.no, "no")
cmd_divorcio = _mat(matrimonio.divorcio, "divorcio")
cmd_pareja = _mat(matrimonio.pareja, "pareja")


_saldo, _tienda, _comprar, _estilo = (_cta(tienda.saldo, "saldo"), _cta(tienda.tienda, "tienda"),
                                      _cta(tienda.comprar, "comprar"), _cta(tienda.estilo, "estilo"))
_daily = _cta(economia.daily, "daily")
COMMANDS = {"daily": _daily, "diario": _daily, "bono": _daily, "cobrar": _daily, "saldo": _saldo, "balance": _saldo, "bal": _saldo, "cartera": _saldo, "billetera": _saldo,
            "tienda": _tienda, "shop": _tienda, "store": _tienda,
            "comprar": _comprar, "compra": _comprar, "buy": _comprar,
            "estilo": _estilo, "estilos": _estilo, "style": _estilo,
            "nota": cmd_nota, "note": cmd_nota, "historia": cmd_historia, "story": cmd_historia, "fondo": cmd_fondo, "musica": cmd_musica, "subir": cmd_subir, "cancelar": cmd_cancelar, "like": cmd_like, "megusta": cmd_like, "seguirme": cmd_seguirme, "sigueme": cmd_seguirme, "followme": cmd_seguirme, "aprobar": cmd_aprobar, "denegar": cmd_rechazar, "negar": cmd_rechazar, "banear": cmd_banear, "ban": cmd_banear, "desbanear": cmd_desbanear, "unban": cmd_desbanear, "work": cmd_work, "trabajar": cmd_work, "chamba": cmd_work, "sticker": cmd_sticker, "stiker": cmd_sticker, "marry": cmd_marry, "matrimonio": cmd_marry, "casar": cmd_marry,
            "si": cmd_si, "acepto": cmd_si, "aceptar": cmd_si,
            "no": cmd_no, "rechazo": cmd_no, "rechazar": cmd_no,
            "divorcio": cmd_divorcio, "divorce": cmd_divorcio,
            "pareja": cmd_pareja, "conyuge": cmd_pareja,
            "ruleta": cmd_ruleta, "roulette": cmd_ruleta, "top": cmd_top, "ranking": cmd_top, "ship": cmd_ship, "shipeo": cmd_ship, "afk": cmd_afk, "ausente": cmd_afk, "brb": cmd_afk, "avatar": cmd_avatar, "foto": cmd_avatar, "pfp": cmd_avatar, "ping": cmd_ping, "menu": cmd_menu, "help": cmd_menu, "ayuda": cmd_menu,
            "bienvenida": partial(cmd_aviso, "bienvenida"), "welcome": partial(cmd_aviso, "bienvenida"),
            "despedida": partial(cmd_aviso, "despedida"), "bye": partial(cmd_aviso, "despedida")}
# emoji que el bot le pone al mensaje del comando apenas lo lee
AFK_NOMBRES = {"afk", "ausente", "brb"}
EMOJI = {"daily": "🎁", "diario": "🎁", "bono": "🎁", "cobrar": "🎁", "saldo": "💰", "balance": "💰", "bal": "💰", "cartera": "💰", "billetera": "💰", "tienda": "🛍️", "shop": "🛍️", "store": "🛍️",
         "comprar": "🛍️", "compra": "🛍️", "buy": "🛍️", "estilo": "🎴", "estilos": "🎴", "style": "🎴",
         "marry": "💍", "matrimonio": "💍", "casar": "💍", "si": "💍", "acepto": "💍", "aceptar": "💍",
         "no": "💔", "rechazo": "💔", "rechazar": "💔", "divorcio": "💔", "divorce": "💔", "pareja": "💍", "conyuge": "💍",
         "nota": "📝", "note": "📝", "historia": "📸", "story": "📸", "fondo": "🎨", "musica": "🎵", "subir": "⏫", "cancelar": "❌", "like": "❤️", "megusta": "❤️", "seguirme": "🤝", "sigueme": "🤝", "followme": "🤝", "aprobar": "✅", "denegar": "❌", "negar": "❌", "banear": "🚫", "ban": "🚫", "desbanear": "✅", "unban": "✅", "work": "⚒️", "trabajar": "⚒️", "chamba": "⚒️", "sticker": "🖼️", "stiker": "🖼️", "ruleta": "🎰", "roulette": "🎰", "top": "🏆", "ranking": "🏆", "ship": "💘", "shipeo": "💘", "afk": "💤", "ausente": "💤", "brb": "💤", "ping": "⚡", "menu": "📖", "help": "📖", "ayuda": "📖",
         "avatar": "🖼️", "foto": "🖼️", "pfp": "🖼️",
         "bienvenida": "⚙️", "welcome": "⚙️", "despedida": "⚙️", "bye": "⚙️"}
for _n, _cfg in reacciones.REACCIONES.items():
    for _k in [_n, *_cfg.get("alias", [])]:
        COMMANDS[_k] = partial(cmd_reaccion, _n)
        EMOJI[_k] = _cfg["emoji"]


def check_menu():
    """Avisa si el bot y la página del menú no tienen los mismos comandos."""
    try:
        data = json.loads(MENU_JSON.read_text(encoding="utf-8"))
    except Exception:
        print("Aviso: no encontré", MENU_JSON, "(no pude comparar con el menú)")
        return
    en_menu = set()
    for c in data["commands"]:
        en_menu.add(c["name"])
        en_menu.update(c.get("aliases", []))
    en_bot = set(COMMANDS) - {"si", "acepto", "aceptar", "no", "rechazo", "rechazar"}  # respuestas de .marry, no van en el menú
    for n in sorted(en_bot - en_menu):
        print(f"Aviso: .{n} existe en el bot pero NO está en el menú (corre addcmd.py)")
    for n in sorted(en_menu - en_bot):
        print(f"Aviso: .{n} está en el menú pero el bot NO lo tiene")


# ── Procesar chats ────────────────────────────────────────────────────────
def handle_threads(cl, threads, me, seen, cool):
    """Responde a los mensajes nuevos. Devuelve True si hubo algún comando."""
    got_cmd = False
    for t in threads:
        for m in sorted(t.messages, key=lambda x: x.timestamp):
            if m.id in seen:
                continue
            seen.add(m.id)
            if str(m.user_id) != me:
                try:
                    stats.contar_mensaje(t, m)
                except Exception as e:
                    print("  fallo contando mensaje:", type(e).__name__, str(e)[:100])
                try:
                    economia.xp_mensaje(t, m)
                except Exception as e:
                    print("  fallo sumando XP:", type(e).__name__, str(e)[:100])
                bienvenida.recordar_media(t, m)
                sticker.recordar(t, m)
                try:
                    _mt = CMD_RE.match(m.text.strip()) if m.text else None
                    afk.alerta(cl, t, m, bool(_mt) and norm(_mt.group(1)) in AFK_NOMBRES)
                except Exception as e:
                    print("  fallo en afk:", type(e).__name__, str(e)[:100])
            if str(m.user_id) == me or not m.text:
                continue
            print("MSG en", t.thread_title or t.id, ":", m.text[:40])
            mt = CMD_RE.match(m.text.strip())
            fn = COMMANDS.get(norm(mt.group(1))) if mt else None
            if not fn:
                continue
            got_cmd = True
            now = time.time()
            if now - cool.get(m.user_id, 0) < COOLDOWN:
                continue
            cool[m.user_id] = now
            clave = norm(mt.group(1))
            reaccionar = AUTOREACCION and clave not in SIN_REACCION
            if reaccionar:
                autoreaccion.reaccionar(cl, t.id, m.id, EMOJI.get(clave, "🖤"))
            if fn(cl, t, m, (mt.group(2) or "").strip()) is False and reaccionar:
                autoreaccion.reaccionar(cl, t.id, m.id, "❌")
            print("  -> respondido")
            time.sleep(random.uniform(0.3, 0.8))
    return got_cmd


def main():
    cl = Client()
    cl.delay_range = [0.2, 0.6]
    if SESSION.exists():
        cl.set_settings(cl.load_settings(SESSION))
    user = input("Usuario: ").strip()
    pwd = getpass.getpass("Contraseña: ")
    cl.login(user, pwd)
    cl.dump_settings(SESSION)
    global ME_USER
    ME_USER = user.lstrip("@")
    threading.Thread(target=reacciones.precalentar, daemon=True).start()

    # primer render: calienta fuentes y mide cuánto tarda la imagen
    try:
        t0 = time.perf_counter()
        style.render_ping(dict(STATS, uptime_s=0, interval=rango(SLOW)))
        STATS["render_ms"] = (time.perf_counter() - t0) * 1000
    except Exception as e:
        print("Aviso: no pude generar la imagen de prueba:", type(e).__name__, str(e)[:100])

    check_menu()
    if AUTOREACCION:
        autoreaccion.estado(cl)
        diseno.asegurar()
        try:
            cuenta.asegurar_fuentes()
        except Exception as e:
            print('Aviso: letras de historias:', type(e).__name__)
    me = str(cl.user_id)
    seen, cool = set(), {}
    primed = False
    last_cmd = 0.0

    while True:
        fast = time.time() - last_cmd < ACTIVE_FOR
        STATS["mode"] = "activo" if fast else "reposo"
        STATS["interval"] = rango(FAST if fast else SLOW)
        try:
            t0 = time.perf_counter()
            threads = cl.direct_threads(amount=15, thread_message_limit=5)
            STATS["api_ms"] = (time.perf_counter() - t0) * 1000
            era_primera = not primed
            if not primed:
                for t in threads:
                    for m in t.messages:
                        seen.add(m.id)
                primed = True
                print(f"Escuchando {len(threads)} chats:")
                for t in threads:
                    print(" -", t.thread_title or "(sin título)", "|", len(t.users), "usuarios")
                print("Unknown listo. Ctrl+C para parar.")
            elif handle_threads(cl, threads, me, seen, cool):
                last_cmd = time.time()
            try:
                bienvenida.revisar(cl, threads, avisar=not era_primera)
            except Exception as e:
                print("  fallo revisando miembros:", type(e).__name__, str(e)[:100])
        except LoginRequired:
            print("Sesión caducada, intentando re-login una vez...")
            try:
                cl.relogin()
                cl.dump_settings(SESSION)
            except Exception as e:
                print("No pude re-loguear:", type(e).__name__)
                return
        except Exception as e:
            print("Error:", type(e).__name__, str(e)[:120])
            time.sleep(60)
        time.sleep(random.uniform(*(FAST if fast else SLOW)))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nUnknown apagado.")
