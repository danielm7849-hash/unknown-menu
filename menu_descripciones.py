#!/usr/bin/env python3
"""Reescribe TODAS las descripciones del menú para que coincidan con el bot actual,
ordena categorías y comandos, y publica. Se puede correr más de una vez.
Los alias que ya estén en commands.json se respetan (tienen que coincidir con los del bot)."""
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

QUITAR = {"si", "no"}   # respuestas de .marry: funcionan en el bot pero no van en el menú
CARPETA = Path.home() / "axus-menu"
FILE = CARPETA / "commands.json"

CATEGORIAS = [
    ("utilidad", "Utilidad"),
    ("grupo", "Grupo"),
    ("diversion", "Diversión"),
    ("economia", "Economía"),
    ("perfil", "Perfil"),
    ("mascotas", "Mascotas"),
    ("instagram", "Instagram"),
    ("reacciones", "Reacciones"),
]

U = "utilidad"
G = "grupo"
D = "diversion"
R = "reacciones"
E = "economia"
I = "instagram"
M = "mascotas"
P = "perfil"


def uso(c, t, a=None):
    d = {"c": c, "t": t}
    if a:
        d["a"] = a
    return d


def reaccion(name, al, args, nota, desc, usos):
    return {"name": name, "aliases": al, "category": R, "args": args, "nota": nota, "desc": desc, "usos": usos}


def directa(name, al, que, cuenta, self_ok=False):
    s = "Contigo mismo también sale, con humor." if self_ok else "No sirve contigo mismo."
    return reaccion(name, al, "@usuario", "con GIF",
                    f"{que} a alguien del chat, con GIF. No muestra contador, pero se anota para el .top. {s}",
                    [uso(name, f"{que} a esa persona.", "@usuario")])


def opcional(name, al, que, cuenta_con, cuenta_solo):
    return reaccion(name, al, "[@usuario]", "con GIF",
                    f"{que}, solo o con alguien del chat, con GIF. No muestra contador, pero se anota para el .top.",
                    [uso(name, "Lo haces tú solo."), uso(name, "Lo haces con esa persona.", "@usuario")])


COMANDOS = [
    # ── Utilidad ──
    {"name": "menu", "aliases": ["help", "ayuda"], "category": U, "args": "", "nota": "",
     "desc": "Manda el enlace a este menú con todos los comandos.",
     "usos": [uso("menu", "El bot responde con el enlace.")]},
    {"name": "ping", "aliases": [], "category": U, "args": "", "nota": "con tarjeta",
     "desc": "Mide qué tan rápido responde el bot y manda una tarjeta con su estado: latencia, tiempo "
             "encendido y tiempos de proceso.",
     "usos": [uso("ping", "Manda la tarjeta de estado.")]},
    {"name": "avatar", "aliases": ["foto", "pfp"], "category": U, "args": "[@usuario]", "nota": "en HD",
     "desc": "Manda la foto de perfil de alguien del chat en buena calidad, para guardarla. Sin @ manda la "
             "tuya. También funciona con el bot.",
     "usos": [uso("avatar", "Tu foto de perfil."), uso("avatar", "La foto de esa persona.", "@usuario")]},
    {"name": "afk", "aliases": ["ausente", "brb"], "category": U, "args": "[razón]", "nota": "se quita solo",
     "desc": "Avisas que no estás. Si alguien te menciona con tu @, el bot le dice desde hace cuánto estás "
             "AFK y tu razón. Cuando vuelves a escribir, el bot avisa que regresaste y se quita solo. "
             "Funciona por chat.",
     "usos": [uso("afk", "Te pones AFK sin razón."), uso("afk", "Te pones AFK con una razón.", "estoy en clase")]},
    {"name": "sticker", "aliases": ["stiker"], "category": U, "args": "[@usuario]", "nota": "sin fondo",
     "desc": "Convierte una foto en un sticker de Instagram sin fondo: Instagram recorta a la persona o el objeto y quita todo lo demás. "
             "Usa la última foto del chat (de los últimos 30 minutos) o la foto de perfil de @usuario si lo mencionas. "
             "Llega como sticker de verdad, no como foto. Si Instagram no deja mandarlo como sticker, llega como imagen.",
     "usos": [uso("sticker", "Convierte la última foto del chat en sticker sin fondo."),
              uso("sticker", "Hace el sticker con la foto de perfil de esa persona.", "@usuario")]},

    # ── Grupo ──
    {"name": "top", "aliases": ["ranking"], "category": G, "args": "<tema>", "nota": "tarjeta con fotos",
     "desc": "Arma un Top 10 del grupo como imagen, con las fotos de perfil. Si escribes un tema con datos reales "
             "(mensajes, abrazos, besos, golpes, mordidas, mimos, risas, llantos, bailes, muertes, ruleta, pesca o legendarios), el top sale "
             "de lo que de verdad pasó en el chat. Si escribes cualquier otra cosa, el bot elige personas al azar. "
             "Ejemplo: \".top los más guapos\" te da un top al azar con ese título. Cada vez la tarjeta cambia de color.",
     "usos": [uso("top", "Top al azar con tu propio título.", "los más guapos"),
              uso("top", "Quién más escribe en el chat.", "mensajes"),
              uso("top", "Quién da más abrazos.", "abrazos"),
              uso("top", "Quién recibe más abrazos.", "abrazos recibidos"),
              uso("top", "A quién ha elegido más la ruleta.", "ruleta"),
              uso("top", "Quién más ha pescado.", "pescar")]},
    {"name": "bienvenida", "aliases": ["welcome"], "category": G, "args": "[opción]", "nota": "solo admins",
     "desc": "Saluda automáticamente a quien entra al grupo. Viene apagada y se configura por grupo. "
             "Solo los admins pueden cambiarla.",
     "usos": [uso("bienvenida", "Muestra cómo está configurada."),
              uso("bienvenida on", "La activa."),
              uso("bienvenida off", "La apaga."),
              uso("bienvenida mensaje", "Cambia el mensaje. Puedes usar {usuario}, {grupo} y {n} (cuántos hay en el grupo).", "tu texto"),
              uso("bienvenida media", "Agrega una foto, GIF o video: mándalo al grupo y justo después escribe este comando."),
              uso("bienvenida quitar", "Quita la foto, GIF o video."),
              uso("bienvenida reset", "Vuelve al mensaje predeterminado."),
              uso("bienvenida probar", "La muestra como saldría, sin esperar a que entre alguien.")]},
    {"name": "despedida", "aliases": ["bye"], "category": G, "args": "[opción]", "nota": "solo admins",
     "desc": "Se despide automáticamente de quien sale del grupo. Viene apagada y se configura por grupo. "
             "Solo los admins pueden cambiarla.",
     "usos": [uso("despedida", "Muestra cómo está configurada."),
              uso("despedida on", "La activa."),
              uso("despedida off", "La apaga."),
              uso("despedida mensaje", "Cambia el mensaje. Puedes usar {usuario}, {grupo} y {n} (cuántos quedan en el grupo).", "tu texto"),
              uso("despedida media", "Agrega una foto, GIF o video: mándalo al grupo y justo después escribe este comando."),
              uso("despedida quitar", "Quita la foto, GIF o video."),
              uso("despedida reset", "Vuelve al mensaje predeterminado."),
              uso("despedida probar", "La muestra como saldría, sin esperar a que salga alguien.")]},

    # ── Diversión ──
    {"name": "ship", "aliases": ["shipeo"], "category": D, "args": "[@usuario] [@usuario]", "nota": "con tarjeta",
     "desc": "Mide la compatibilidad entre dos personas con un porcentaje al azar y manda una tarjeta con sus "
             "fotos de perfil, el nombre de la pareja y una frase. Con dos menciones junta a esas dos; con "
             "una, a ti con esa persona; sin nada, a ti con alguien del chat. El porcentaje cambia cada vez "
             "que lo repites. 🐾 Si uno de los dos tiene Cisne, suma +10 puntos.",
     "usos": [uso("ship", "Tú con alguien del chat al azar."),
              uso("ship", "Tú con esa persona.", "@usuario"),
              uso("ship", "Esas dos personas.", "@usuario @usuario")]},
    {"name": "ouija", "aliases": [], "category": D, "args": "<pregunta>", "nota": "los espíritus responden",
     "desc": "Le haces una pregunta a los espíritus y la tabla responde: sí, no, tal vez o algo mucho más oscuro. "
             "Cada respuesta sale de un montón de frases distintas, así que no se repiten fácil. Es para divertirse.",
     "usos": [uso("ouija", "Los espíritus responden tu pregunta.", "¿me irá bien en el examen?")]},
    {"name": "todos", "aliases": ["everyone", "all"], "category": G, "args": "[mensaje]", "nota": "menciona a todos",
     "desc": "Escribe el @ de todas las personas del grupo en un solo mensaje, para llamar la atención de todos. "
             "Puedes agregar un mensaje (máximo 100 letras). Se puede usar una vez cada 10 minutos por grupo para "
             "que no se abuse.",
     "usos": [uso("todos", "Llama a todo el grupo."),
              uso("todos", "Llama a todos con un aviso.", "ya empieza la película")]},
    {"name": "ruleta", "aliases": ["roulette"], "category": D, "args": "[título] [@usuario @usuario]", "nota": "con tarjeta",
     "desc": "Gira la ruleta y elige a alguien del chat al azar, con una tarjeta con su foto de perfil. "
             "Puedes ponerle una razón que sale en la tarjeta (máximo 40 letras). Si mencionas a dos o más, elige solo entre "
             "ellas. No repite a la misma persona seguido y cuenta cuántas veces ha salido cada una "
             "(mira .top ruleta).",
     "usos": [uso("ruleta", "Elige a cualquiera del chat."),
              uso("ruleta", "Elige a alguien y la tarjeta lleva tu título.", "quién paga"),
              uso("ruleta", "Elige solo entre las personas que menciones.", "@usuario @usuario @usuario")]},
    {"name": "marry", "aliases": ["matrimonio", "casar"], "category": D, "args": "@usuario", "nota": "acta de matrimonio",
     "desc": "Le propones matrimonio a alguien del chat. Esa persona tiene 5 minutos para responder .si (acepta) o "
             ".no (rechaza). Si acepta, el bot manda un acta de matrimonio con las fotos de ambos, la fecha y el "
             "número del acta. Cada persona puede tener una sola pareja por chat. Para terminar, .divorcio.",
     "usos": [uso("marry", "Le propones matrimonio a esa persona.", "@usuario")]},
    {"name": "divorcio", "aliases": ["divorce"], "category": D, "args": "", "nota": "termina tu matrimonio",
     "desc": "Termina tu matrimonio en este chat. El bot avisa cuántos días duró. Después puedes volver a "
             "casarte con quien quieras.",
     "usos": [uso("divorcio", "Terminas tu matrimonio.")]},
    {"name": "pareja", "aliases": ["conyuge"], "category": D, "args": "[@usuario]", "nota": "con acta",
     "desc": "Muestra con quién estás casado en este chat, con el acta y cuántos días llevan juntos. Con una "
             "mención, muestra la de esa persona.",
     "usos": [uso("pareja", "Tu matrimonio."), uso("pareja", "El de esa persona.", "@usuario")]},

    # ── Economía ──
    {"name": "work", "aliases": ["trabajar", "chamba"], "category": E, "args": "", "nota": "cada 1 hora",
     "desc": "Trabajas y ganas Momentum, la moneda de Unknown. El trabajo sale al azar: los básicos pagan poco "
             "y los raros pagan mucho, y a veces hay mal día (ganas la mitad) o propina (ganas extra). "
             "Puedes trabajar una vez cada hora. Cada mensaje y cada trabajo te dan experiencia: cuanto "
             "más nivel tienes, más fácil te salen los trabajos que mejor pagan. Cada vez que trabajas, el banco del chat también gana. Todo es por chat: cada "
             "grupo tiene sus propias monedas y niveles. 🐾 Gato negro, Zorro, Murciélago, Dragón, Conejo y Búho mejoran el .work (pago, espera, propina, XP y trabajos raros).",
     "usos": [uso("work", "Trabajas y ganas Momentum. Muestra tu saldo y tu nivel."),
              uso("chamba", "Es lo mismo, con otro nombre.")]},
    {"name": "daily", "aliases": ["diario", "bono", "cobrar"], "category": E, "args": "", "nota": "1 vez al día",
     "desc": "Cobras tu bono del día en Momentum y experiencia. Si entras varios días seguidos, tu racha sube y el bono crece "
             "hasta el día 30; la racha sigue contando sin límite y da premios extra a los 7, 14, 30 días y más. "
             "El día cambia a las 12:00 AM hora de Colombia. Si dejas pasar un día, la racha vuelve a empezar. "
             "La racha es por chat. 🐾 Zorro, Dragón, Fénix, Tortuga, Conejo, Cisne y Búho mejoran el bono; el Fénix además salva tu racha y duplica los premios de racha.",
     "usos": [uso("daily", "Cobras tu bono del día y ves tu racha.")]},
    {"name": "cumple", "aliases": ["cumpleanos", "birthday"], "category": G, "args": "[fecha | @usuario | borrar]", "nota": "regalo anual",
     "desc": "Guarda tu cumpleaños una sola vez y vale en todos los chats donde esté el bot. Escribe el día y el mes (15/03); "
             "si pones también el año (15/03/2005), la tarjeta muestra tu edad. El día de tu cumpleaños, el bot te felicita con una "
             "tarjeta con tu foto, del estilo de tu .saldo, y te regala 1.000 Momentum en cada chat donde te felicite. "
             "Para recibir el regalo, tu cumpleaños tiene que estar guardado desde 7 días antes. Solo puedes cambiarlo una vez. "
             "Sin nada, muestra el tuyo; con @usuario, el de otra persona; con 'borrar', lo elimina. 🐾 Con Cisne nivel 3, el regalo es doble.",
     "usos": [uso("cumple", "Guardas tu cumpleaños (día y mes).", "15/03"),
              uso("cumple", "Lo guardas con año para mostrar tu edad.", "15/03/2005"),
              uso("cumple", "Ves el cumpleaños de esa persona.", "@usuario"),
              uso("cumple", "Borras tu cumpleaños.", "borrar")]},
    {"name": "cumples", "aliases": [], "category": G, "args": "", "nota": "próximos del chat",
     "desc": "Lista los próximos cumpleaños de las personas de este chat, ordenados por fecha, con los días que faltan. "
             "Solo salen quienes ya guardaron su cumpleaños con .cumple.",
     "usos": [uso("cumples", "Ves los próximos cumpleaños del chat.")]},
    {"name": "loteria", "aliases": ["sorteo", "boleto"], "category": E, "args": "[comun | plata | oro]", "nota": "sorteo semanal",
     "desc": "Lotería semanal de cada chat. Compras un boleto (uno por persona): Común 300, Plata 700 u Oro 1.500 Momentum. "
             "Cada tipo tiene su propio pozo y compites solo con quienes compraron el mismo tipo. El domingo a las 8:00 PM (hora de Colombia) "
             "el bot sortea un ganador por tipo, que se lleva todo el pozo más un 20% extra que pone el banco si le sobra dinero. "
             "Si en un tipo hay menos de 2 boletos, se devuelve el dinero. Sin nada, muestra los pozos y tu boleto. 🐾 El Conejo nivel 5 abarata los boletos un 30%.",
     "usos": [uso("loteria", "Ves los pozos, cuánto falta para el sorteo y tu boleto."),
              uso("loteria", "Compras un boleto Común (también plata u oro).", "comun")]},
    {"name": "reminder", "aliases": ["recordar", "recordatorio", "recordatorios", "remind"], "category": U, "args": "<tiempo> <texto>", "nota": "te avisa a la hora",
     "desc": "Te deja un recordatorio y el bot te menciona en el chat cuando llegue la hora. Puedes poner cuánto falta (30m, 2h, 1d, "
             "1h30m) o una hora fija en horario de Colombia (8pm, 7:30am, mañana 6am). Máximo 5 recordatorios a la vez, "
             "hasta 7 días y 100 letras cada uno (el Búho sube el límite a 7 recordatorios y 14 días). Sin nada, muestra los tuyos; con 'borrar' y el número, quita uno.",
     "usos": [uso("reminder", "Te avisa en 30 minutos.", "30m sacar la ropa"),
              uso("reminder", "Te avisa a esa hora (hora de Colombia).", "8pm hacer la tarea"),
              uso("reminder", "Ves tus recordatorios."),
              uso("reminder", "Borras el recordatorio número 1.", "borrar 1")]},
    {"name": "mascota", "aliases": ["mascotas", "pet"], "category": M, "args": "[lista | número | nombre X | @usuario]", "nota": "con tarjeta",
     "desc": "Tu mascota, con su tarjeta: nivel, XP, habilidades y cuántas veces la cuidaste. Se compran en .tienda mascotas con .comprar "
             "(hay 14, cada una con su ventaja). Puedes tener varias en un chat, pero solo la activa da su ventaja y gana XP. "
             "Con .mascota lista ves las que tienes y con .mascota 2 cambias la activa (una vez cada 12 horas). "
             "Con .mascota nombre Sombra le pones nombre (el primero es gratis, luego una vez al día; hasta 16 letras o números). "
             "Con .mascota @usuario ves la de otra persona. Tus mascotas son de cada chat, igual que tu saldo.",
     "usos": [uso("mascota", "Ves la tarjeta de tu mascota activa."),
              uso("mascota", "Ves todas tus mascotas con su número.", "lista"),
              uso("mascota", "Cambias tu mascota activa a la número 2.", "2"),
              uso("mascota", "Le pones nombre a tu mascota activa.", "nombre Sombra"),
              uso("mascota", "Ves la mascota de esa persona.", "@usuario")]},
    {"name": "alimentar", "aliases": ["feed"], "category": M, "args": "", "nota": "50 Momentum · +20 XP",
     "desc": "Le das de comer a tu mascota activa. Cuesta 50 Momentum (van al banco del chat), le da 20 XP y puedes hacerlo "
             "una vez cada 4 horas. Es lo que más XP da.",
     "usos": [uso("alimentar", "Alimentas a tu mascota: +20 XP.")]},
    {"name": "jugar", "aliases": ["play"], "category": M, "args": "", "nota": "+12 XP · cada 2 h",
     "desc": "Juegas con tu mascota activa. Es gratis, le da 12 XP y puedes hacerlo una vez cada 2 horas.",
     "usos": [uso("jugar", "Juegas con tu mascota: +12 XP.")]},
    {"name": "acariciar", "aliases": ["acaricia", "caricia"], "category": M, "args": "", "nota": "+5 XP · cada 1 h",
     "desc": "Acaricias a tu mascota activa. Es gratis, le da 5 XP y puedes hacerlo una vez cada hora. "
             "Los niveles se logran con 100, 300, 700 y 1.500 XP; sus habilidades se abren en los niveles 1, 3 y 5.",
     "usos": [uso("acariciar", "Acaricias a tu mascota: +5 XP.")]},
    {"name": "robar", "aliases": ["rob", "steal"], "category": E, "args": "@usuario", "nota": "con riesgo",
     "desc": "Intentas robarle Momentum a alguien del chat: te llevas entre 5% y 15% de lo que tiene (máximo 500). "
             "Tienes 45% de que salga bien; si fallas, pagas una multa que se queda la víctima. Necesitas nivel 3 "
             "y 200 Momentum, la víctima al menos 300, y puedes intentarlo una vez cada 2 horas. A quien le roban "
             "queda protegido 1 hora y nadie puede intentarlo más de 3 veces al día con la misma persona. "
             "Si tienes una deuda vencida con el banco, no puedes robar. "
             "🐾 Cuervo, Dragón y Camaleón ayudan al ladrón; Lobo, Tortuga y Camaleón protegen a la víctima.",
     "usos": [uso("robar", "Intentas robarle a esa persona.", "@usuario")]},
    {"name": "pescar", "aliases": ["pesca", "fish"], "category": E, "args": "", "nota": "cada 25 a 45 min",
     "desc": "Lanzas la caña y pescas algo al azar: desde basura hasta un legendario que paga mucho. Ganas Momentum y un poco de experiencia, "
             "y el banco del chat también gana. Puedes pescar cada 45 minutos con la caña de madera (gratis); las cañas de la tienda esperan menos, "
             "sacan menos basura y pagan más, pero se rompen con el uso. Se anota para .top pescar y .top legendarios.",
     "usos": [uso("pescar", "Lanzas la caña con la que tengas equipada.")]},
    {"name": "cana", "aliases": ["canas", "rod"], "category": E, "args": "[número | nombre]", "nota": "equipar caña",
     "desc": "Ves tus cañas con los usos que les quedan y cuál tienes equipada. Con el número o el nombre equipas otra (solo las que ya compraste). "
             "La de madera viene gratis y no se rompe; las demás se rompen al gastar sus usos y hay que comprarlas de nuevo. "
             "Si se rompe la que llevas puesta, el bot pone la de madera.",
     "usos": [uso("cana", "Ves tus cañas y la que llevas."),
              uso("cana", "Equipas la caña de oro.", "oro"),
              uso("cana", "Equipas la caña número 22.", "22")]},
    {"name": "coinflip", "aliases": ["cf", "moneda", "flip"], "category": E, "args": "<cara|sello> <apuesta>", "nota": "casino",
     "desc": "Apuestas Momentum a cara o sello. Si aciertas, ganas el doble de lo que apostaste; si fallas, lo pierdes. "
             "Apuestas de 50 a 1.000 Momentum y puedes tirar una vez cada 20 segundos. El banco del chat es la casa: "
             "paga los premios y se queda con lo que se pierde, así que si el banco está bajo no puede pagar apuestas grandes. "
             "Con 'todo' apuestas lo que tengas (hasta 1.000). No puedes apostar con una deuda vencida.",
     "usos": [uso("coinflip", "Apuestas 100 a cara.", "cara 100"),
              uso("coinflip", "Apuestas 200 a sello.", "sello 200"),
              uso("coinflip", "Apuestas todo lo que tengas (máximo 1.000).", "cara todo")]},
    {"name": "dados", "aliases": ["dado", "dice"], "category": E, "args": "<apuesta>", "nota": "casino",
     "desc": "Tiras dos dados contra los del bot. Gana la suma más alta y cobras lo que apostaste; si pierdes, lo pierdes. "
             "Si empatan, recuperas la mitad. Si sacas doble seis y ganas, el premio es doble. Apuestas de 50 a 1.000 Momentum "
             "y puedes tirar una vez cada 20 segundos. El banco del chat es la casa: paga los premios y se queda con lo que se pierde. "
             "Con 'todo' apuestas lo que tengas (hasta 1.000). No puedes apostar con una deuda vencida.",
     "usos": [uso("dados", "Apuestas 100 Momentum a los dados.", "100"),
              uso("dados", "Apuestas todo lo que tengas (máximo 1.000).", "todo")]},
    {"name": "dar", "aliases": ["transferir", "enviar"], "category": E, "args": "@usuario <cantidad>", "nota": "5% de impuesto",
     "desc": "Le das Momentum a alguien del chat. El banco se queda con un 5% de impuesto y la otra persona recibe el resto. "
             "Mínimo 10 Momentum y hasta 5.000 por día. No puedes darte a ti mismo ni dar si tienes una deuda vencida. 🐾 La Araña sube el límite diario, baja el impuesto a 1% y quien la tiene recibe sin impuesto.",
     "usos": [uso("dar", "Le das 500 Momentum a esa persona.", "@usuario 500")]},
    {"name": "banco", "aliases": [], "category": E, "args": "", "nota": "por chat",
     "desc": "Muestra el banco de este chat: cuánto dinero tiene y cuánto puedes pedir prestado. Cada chat tiene su banco, que empieza "
             "con 5.000 Momentum y crece con el impuesto de .dar, un 15% extra (que no se le quita a nadie) cada vez que alguien cobra .work o .daily, y los "
             "intereses. Los préstamos abren a los 3 días de que el bot entró al chat.",
     "usos": [uso("banco", "Ves el banco y cuánto puedes pedir.")]},
    {"name": "prestamo", "aliases": ["prestar"], "category": E, "args": "<cantidad>", "nota": "interés 10%",
     "desc": "Pides Momentum prestados al banco. Puedes pedir hasta tu nivel x 300 (máximo 5.000), un préstamo a la vez. "
             "Devuelves lo prestado más 10% de interés en 3 días. Si te pasas del plazo, la mitad de lo que ganes con .work y "
             ".daily va a la deuda hasta pagarla. El banco siempre se queda con una reserva y no presta de ahí. 🐾 La Serpiente baja el interés, sube el máximo y reduce lo que se lleva la deuda vencida.",
     "usos": [uso("prestamo", "Pides 1.000 Momentum al banco.", "1000")]},
    {"name": "deuda", "aliases": ["deudas"], "category": E, "args": "", "nota": "tu préstamo",
     "desc": "Muestra tu deuda con el banco, cuánto debes y cuánto tiempo te queda para pagarla.",
     "usos": [uso("deuda", "Ves tu deuda y su plazo.")]},
    {"name": "abonar", "aliases": ["abono"], "category": E, "args": "<cantidad | todo>", "nota": "paga tu deuda",
     "desc": "Pagas tu deuda con el banco, completa o por partes. Con 'todo' la pagas entera. Al terminar de pagar puedes pedir otro préstamo.",
     "usos": [uso("abonar", "Pagas 500 de tu deuda.", "500"), uso("abonar", "Pagas toda la deuda.", "todo")]},
    {"name": "saldo", "aliases": ["balance", "bal", "cartera", "billetera"], "category": E, "args": "[@usuario]", "nota": "con tarjeta",
     "desc": "Te manda tu tarjeta con tu foto, tus Momentum, tu nivel y tu barra de experiencia. "
             "La tarjeta sale con el estilo que tengas puesto. Con @usuario ves la de otra persona. "
             "El saldo es por chat: cada grupo tiene el suyo.",
     "usos": [uso("saldo", "Tu tarjeta de saldo."),
              uso("saldo", "La tarjeta de esa persona.", "@usuario")]},
    {"name": "tienda", "aliases": ["shop", "store"], "category": E, "args": "", "nota": "con imagen",
     "desc": "Muestra la tienda de Unknown con todo lo que se puede comprar, cada cosa con su número y su precio. "
             "Hay estilos para tu tarjeta de .saldo, 14 mascotas con ventajas y 5 cañas de pescar. "
             "Con lo que compres aquí, usa .comprar.",
     "usos": [uso("tienda", "Ves los estilos de tarjeta con números y precios."),
              uso("tienda", "Ves las 14 mascotas (3 imágenes) con sus números, precios y ventajas.", "mascotas"),
              uso("tienda", "Ves las cañas de pescar con sus usos y ventajas.", "cañas")]},
    {"name": "comprar", "aliases": ["compra", "buy"], "category": E, "args": "<número | nombre>", "nota": "con Momentum",
     "desc": "Compra con tus Momentum lo que quieras de la tienda. Pones el número que aparece en .tienda o el nombre. "
             "Si no te alcanza, te dice cuánto te falta. Lo que compras es tuyo para siempre. "
             "Las mascotas y las cañas se compran por chat; las cañas se rompen al gastar sus usos y se pueden volver a comprar.",
     "usos": [uso("comprar", "Compra el artículo con ese número de la tienda.", "3"),
              uso("comprar", "Adopta una mascota por su nombre.", "gato negro"),
              uso("comprar", "Compras la caña de oro.", "oro")]},
    {"name": "estilo", "aliases": ["estilos", "style"], "category": E, "args": "[número]", "nota": "tarjeta de saldo",
     "desc": "Elige con qué estilo se ve tu tarjeta de .saldo. Solo sirven los estilos que ya compraste "
             "(el Predeterminado es gratis). Sin número te muestra cuáles tienes y cuál está activo. "
             "Los estilos de tarjeta se compran y se usan en cada grupo por separado.",
     "usos": [uso("estilo", "Ves tus estilos y el que tienes puesto."),
              uso("estilo", "Pones ese estilo en tu tarjeta.", "2")]},

    # ── Perfil (global: insignias, estilo, bio y título te siguen a todos los grupos) ──
    {"name": "perfil", "aliases": ["profile"], "category": P, "args": "[@usuario]", "nota": "tarjeta",
     "desc": "Tu tarjeta de perfil: foto, nombre, título, bio, nivel y XP, Momentum, puesto, racha, mensajes, mascota, pareja, "
             "cumpleaños, caña y hasta 6 insignias. Las insignias, el estilo, la bio y el título son tuyos en todos los grupos; "
             "el nivel, el saldo, el puesto, la racha, la mascota y la pareja son del grupo donde lo pides. Con @usuario ves el de otra persona.",
     "usos": [uso("perfil", "Ves tu perfil."), uso("perfil", "Ves el perfil de esa persona.", "@usuario")]},
    {"name": "insignias", "aliases": ["insignia", "badges", "badge", "medallas"], "category": P, "args": "[página | @usuario | nombre]", "nota": "42 insignias",
     "desc": "Muestra las 42 insignias en dos páginas: las que ganaste a color y las que faltan en gris con candado. Hay comunes, raras, épicas, "
             "legendarias y una secreta. Cuando desbloqueas una, el bot lo avisa en el chat. Con un nombre ves qué pide y cuánto llevas "
             "(por ejemplo 642/1.000). Lo que cuenta se suma en todos los grupos.",
     "usos": [uso("insignias", "Ves la página 1."), uso("insignias", "Ves la página 2.", "2"),
              uso("insignias", "Ves qué pide esa insignia y tu progreso.", "Conversador"),
              uso("insignias", "Ves las insignias de esa persona.", "@usuario")]},
    {"name": "equipar", "aliases": [], "category": P, "args": "badge <nombres>", "nota": "6 en el perfil",
     "desc": "Elige cuáles de tus insignias aparecen en tu perfil (hasta 6, separadas por coma). Sin elegir, el bot pone las más raras que tengas. "
             "Con .equipar badge auto vuelves a la elección automática. (.equipar caña sirve para la caña de pescar.)",
     "usos": [uso("equipar", "Pones esas insignias en tu perfil.", "badge Conversador, Asesino, Rico"),
              uso("equipar", "Vuelves a las insignias automáticas.", "badge auto")]},
    {"name": "bio", "aliases": [], "category": P, "args": "<texto>", "nota": "110 letras",
     "desc": "Escribe la descripción que sale en tu perfil (máximo 110 letras, en todos los grupos). Sin texto ves la actual; con 'borrar' la quitas.",
     "usos": [uso("bio", "Guardas tu bio.", "Caminando entre sombras"), uso("bio", "La borras.", "borrar")]},
    {"name": "titulo", "aliases": ["title"], "category": P, "args": "[nombre]", "nota": "de tus insignias",
     "desc": "Elige el título que sale bajo tu nombre en el perfil. Empiezas con «Sombra errante» y cada insignia que ganas te da su nombre como título. "
             "Sin nombre ves cuáles tienes.",
     "usos": [uso("titulo", "Ves tus títulos."), uso("titulo", "Te pones ese título.", "Conversador")]},
    {"name": "tema", "aliases": ["temas", "theme"], "category": P, "args": "[nombre o número]", "nota": "estilo de perfil",
     "desc": "Cambia cómo se ve tu perfil. Hay 12 estilos a la venta (de 2.500 a 20.000 Momentum, se paga con el saldo del grupo donde compras) "
             "y 3 exclusivos que no se compran: Reliquia (se gana con «¿Es este el final?»), Fundador y Fundador II (los da el dueño). "
             "Lo que compras es tuyo para siempre y en todos los grupos. Es distinto de .estilo, que es la tarjeta de saldo.",
     "usos": [uso("tema", "Ves todos los estilos, cuáles tienes y cuánto cuestan."),
              uso("tema", "Compras o te pones ese estilo.", "Sakura nocturna")]},

    # ── Instagram (acciones en la cuenta del bot) ──
    {"name": "nota", "aliases": ["note"], "category": I, "args": "<texto>", "nota": "60 letras",
     "desc": "Pone una nota en la cuenta de Unknown, de máximo 60 letras. Dura 24 horas y reemplaza a la anterior. "
             "Con música busca la canción y la pone en la nota. No acepta enlaces, @ ni insultos. "
             "Tiene límites por persona y por día. Solo el dueño puede borrarla.",
     "usos": [uso("nota", "Pone tu texto como nota.", "hoy me siento gótico"),
              uso("nota musica", "Pone una nota con música. Escribe el nombre de la canción.", "believer"),
              uso("nota borrar", "Quita la nota actual (solo el dueño).")]},
    {"name": "historia", "aliases": ["story"], "category": I, "args": "[texto]", "nota": "con vista previa",
     "desc": "Sube una historia a la cuenta de Unknown. Con texto, el bot crea una tarjeta con una letra y un fondo "
             "elegantes y te la muestra antes de subir. Sin texto, usa la última foto que mandaste al chat "
             "(de los últimos 15 minutos); las fotos las tiene que aprobar el dueño antes de salir. "
             "Antes de subirla puedes cambiar el estilo y ponerle música. Tienes 5 minutos para terminarla.",
     "usos": [uso("historia", "Crea una historia con tu texto y te muestra cómo queda.", "la noche guarda secretos"),
              uso("historia", "Manda una foto al chat y luego escribe esto: la prepara para revisión.")]},
    {"name": "fondo", "aliases": [], "category": I, "args": "[1-6]", "nota": "paso de .historia",
     "desc": "Cambia el estilo de tu historia de texto mientras la armas. Hay seis: Sangre, Medianoche, Cripta, "
             "Ceniza, Rosa negra y Oro. Sin número, pasa al siguiente.",
     "usos": [uso("fondo", "Pasa al siguiente estilo."), uso("fondo", "Elige el estilo 6, Oro.", "6")]},
    {"name": "musica", "aliases": [], "category": I, "args": "<canción>", "nota": "paso de .historia",
     "desc": "Agrega música a la historia que estás armando. Escribe el nombre de la canción y el bot la busca. "
             "Si no la encuentra, prueba con el artista. Es opcional.",
     "usos": [uso("musica", "Busca y elige esa canción.", "believer imagine dragons")]},
    {"name": "subir", "aliases": [], "category": I, "args": "", "nota": "paso de .historia",
     "desc": "Termina tu historia. Si es de texto, la sube al momento. Si es una foto, la manda al dueño para que "
             "la apruebe y te avisa en el chat cuando decida.",
     "usos": [uso("subir", "Sube o manda a revisión tu historia.")]},
    {"name": "cancelar", "aliases": [], "category": I, "args": "", "nota": "paso de .historia",
     "desc": "Cancela la historia que estás armando.",
     "usos": [uso("cancelar", "Descarta tu historia pendiente.")]},
    {"name": "like", "aliases": ["megusta"], "category": I, "args": "<enlace>", "nota": "con límite",
     "desc": "Unknown le da like a una publicación o reel de Instagram. Pega el enlace. Cada publicación recibe "
             "like una sola vez, y hay un límite de likes por persona y por día.",
     "usos": [uso("like", "Le da like a esa publicación.", "https://www.instagram.com/p/XXXXX/")]},
    {"name": "seguirme", "aliases": ["sigueme", "followme"], "category": I, "args": "", "nota": "si me sigues",
     "desc": "Unknown te sigue de vuelta, pero solo si tú ya sigues la cuenta del bot. Si todavía no la sigues, te avisa.",
     "usos": [uso("seguirme", "Te sigue de vuelta.")]},
    {"name": "aprobar", "aliases": [], "category": I, "args": "<número>", "nota": "solo dueño",
     "desc": "Aprueba la solicitud de una historia con foto. El bot la sube y avisa a quien la pidió. "
             "El número llega en el mensaje de la solicitud.",
     "usos": [uso("aprobar", "Aprueba la solicitud número 3.", "3")]},
    {"name": "denegar", "aliases": ["negar"], "category": I, "args": "<número>", "nota": "solo dueño",
     "desc": "Rechaza la solicitud de una historia con foto y avisa a quien la pidió.",
     "usos": [uso("denegar", "Rechaza la solicitud número 3.", "3")]},
    {"name": "banear", "aliases": ["ban"], "category": U, "args": "[@usuario]", "nota": "solo dueño",
     "desc": "Bloquea a una persona para que no pueda usar el bot en ningún chat donde esté Unknown. "
             "Funciona aunque no esté en el chat donde lo escribes. Sin usuario muestra la lista de baneados.",
     "usos": [uso("banear", "Bloquea a esa persona en todos los chats.", "@usuario"),
              uso("banear", "Muestra quién está baneado.")]},
    {"name": "desbanear", "aliases": ["unban"], "category": U, "args": "@usuario", "nota": "solo dueño",
     "desc": "Le devuelve el acceso al bot a alguien que estaba baneado.",
     "usos": [uso("desbanear", "Quita el baneo.", "@usuario")]},

    # ── Reacciones ──
    directa("hug", ["abrazo", "abrazar"], "Le das un abrazo", "Cuenta cuántos abrazos se han dado."),
    directa("kiss", ["beso", "besar"], "Le das un beso", "Cuenta cuántos besos se han dado."),
    directa("bite", ["morder", "mordida"], "Le das una mordida", "Cuenta cuántas mordidas se han dado."),
    directa("poke", ["picar", "toquecito"], "Le das un toquecito", "Cuenta cuántos toquecitos se han dado."),
    directa("punch", ["golpe", "golpear", "pegar"], "Le das un puñetazo", "Cuenta cuántos golpes se han dado."),
    directa("slap", ["cachetada", "bofetada"], "Le das una cachetada", "Cuenta cuántas cachetadas se han dado.", self_ok=True),
    directa("kill", ["matar", "asesinar"], "Mandas al más allá", "Cuenta cuántas veces se han matado."),
    reaccion("cry", ["llorar", "llanto"], "", "con GIF",
             "Te pones a llorar, con GIF. No lleva @. No muestra contador, pero se anota para el .top.",
             [uso("cry", "Lloras.")]),
    opcional("laugh", ["risa", "carcajada"], "Te ríes", "cuántas veces se han reído juntos", "tus risas en el chat"),
    opcional("cuddle", ["acurrucar", "acurruco"], "Te acurrucas", "cuántas veces se han acurrucado", "tus acurrucos en el chat"),
    opcional("angry", ["enojo", "enojar"], "Te enojas", "cuántas veces se han enojado entre ustedes", "tus enojos en el chat"),
    opcional("dance", ["bailar", "baile"], "Bailas", "cuántas veces han bailado juntos", "tus bailes en el chat"),
    opcional("run", ["correr", "huir"], "Sales corriendo", "cuántas veces han huido entre ustedes", "tus escapadas en el chat"),
    opcional("clap", ["aplaudir", "aplauso"], "Aplaudes", "cuántos aplausos se han dado", "tus aplausos en el chat"),
    opcional("eat", ["comer", "nom"], "Te pones a comer", "cuántas veces han comido juntos", "tus comidas en el chat"),
    reaccion("hi", ["hola", "saludo"], "[@usuario]", "con GIF",
             "Saludas, a todo el chat o a alguien en concreto, con GIF.",
             [uso("hi", "Saludas a todos."), uso("hi", "Saludas a esa persona.", "@usuario")]),
]


def main():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    viejos = {c["name"]: c for c in data["commands"]}
    nuevos = []
    for c in COMANDOS:
        c = dict(c)
        if c["name"] in viejos and "aliases" in viejos[c["name"]]:
            c["aliases"] = viejos[c["name"]]["aliases"]      # coinciden con el bot
        nuevos.append(c)
    propios = {c["name"] for c in nuevos}
    resto = [c for c in data["commands"] if c["name"] not in propios and c["name"] not in QUITAR]   # cualquier otro que ya hubiera
    for c in resto:
        c.setdefault("aliases", [])
    data["categories"] = [{"id": i, "name": n} for i, n in CATEGORIAS]
    orden = {i: k for k, (i, _) in enumerate(CATEGORIAS)}
    data["commands"] = sorted(nuevos + resto, key=lambda c: orden.get(c.get("category"), 99))
    data["bot"] = "Unknown"
    data["updated"] = datetime.now(timezone(timedelta(hours=-5))).strftime("%Y-%m-%d")
    FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✔ {len(nuevos)} comandos actualizados" + (f" (y {len(resto)} más intactos)" if resto else ""))
    try:
        subprocess.run(["git", "add", "-A"], cwd=CARPETA, check=True)
        r = subprocess.run(["git", "commit", "-m", "menú: descripciones al día"], cwd=CARPETA)
        if r.returncode == 0:
            subprocess.run(["git", "push"], cwd=CARPETA, check=True)
            print("✔ Publicado. La página se actualiza en ~1 minuto.")
        else:
            print("Nada nuevo que publicar (ya estaba).")
    except subprocess.CalledProcessError:
        print("✖ No pude publicar. Corre: cd ~/axus-menu && git add -A && git commit -m x && git push")


if __name__ == "__main__":
    main()
