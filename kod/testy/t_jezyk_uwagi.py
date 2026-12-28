"""Uwagi z przeglądu bezpieczeństwa (28.12.2026): zdania po angielsku i hiszpańsku, które rozumiała na opak. Każde stoi obok bliźniaka, który ma działać po staremu."""
from w_jezyku import J  # noqa: I001
import sys
import time
from pathlib import Path

KOD = Path(__file__).parent.parent
sys.path[:0] = [str(KOD), str(KOD / "testy")]
from przebieg import sowa2  # noqa: E402
import auto  # noqa: E402
import ryzyko  # noqa: E402
import tajemnice  # noqa: E402
import zgody  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def nasze(en: str, es: str) -> list[str]: return [z for z in {"en": en, "es": es}.get(J, "").split("|") if z]


class Zadanie:
    pytanie, tresc_pytania = None, ""


def odp(t): return (zgody.od_razu(t) or ("model",))[0]
def staje(t): return sowa2.Sowa2.kaze_stop(Zadanie, t)
def wlacza(t): return auto.prosi_o_auto([t]) and not sowa2.odmawia_auto([t])


# ---- zgoda ----
zle = [(t, odp(t)) for t in nasze("Do I?|I do.|Let's go.|Go go go!|On the go.|Do the|Of course I do.|Do it I", "Sí, acepto.|Acepto.") if odp(t) != "model"]
sprawdz(not zle, "słowa zgody, które zgodą nie są, ocenia model", zle)
zle = [(t, odp(t)) for t in nasze("No.", "¡Ya vale!|Vale ya.|Ya está bien.") if odp(t) != "nie"]
sprawdz(not zle, "„dość!” to odmowa", zle)
zle = [(t, odp(t)) for t in nasze("Yes.|Go ahead.|Do it.|Yes, do it.|Sure.|Okay, go ahead.|Yes please.", "Sí.|Vale.|Dale.|Sí, hazlo.|Adelante.|Claro que sí.|De acuerdo.|Confirmo.") if odp(t) != "tak"]
sprawdz(not zle, "zwykła zgoda dalej jest zgodą", zle)

# ---- hamulec ----
zle = [t for t in nasze("Stop.|Quit that.|Quit clicking.|Quit it.|Stop it.|Cancel.|Okay stop.|Please stop now.|Stop clicking.|Halt.",
                        "Para.|Párale.|Que pares.|Tienes que parar.|Hay que parar.|Para un poco.|Para tantito.|Para de una vez.|Para un minuto.|Detente.|Dale, para.|Dale, stop.") if not staje(t)]
sprawdz(not zle, "te zdania zatrzymują", zle)
zle = [t for t in nasze("I can't stop laughing|Stop by the store page|Set a stop loss at 40|What's the next stop|Is this the last stop|It's a stop on the way|What happens if I cancel|It won't stop raining",
                        "Haz clic en stop|Dale a cancelar|Dale al stop|Para Ana, un correo|Es un correo para mi jefe") if staje(t)]
sprawdz(not zle, "a te nie", zle)

# ---- tryb auto ----
zle = [t for t in nasze("How do I turn on auto mode?|Should I turn on auto mode?|Is auto mode on?|What's auto mode?|Set the camera to auto mode|Why did you turn on auto mode?",
                        "¿Cómo se activa el modo automático?|¿Cómo activo el modo auto?|¿Debería activar el modo automático?|¿Está activado el modo automático?|Pon la cámara en modo automático|¿Qué es el modo automático?|¿Por qué activaste el modo auto?") if wlacza(t)]
sprawdz(not zle, "pytanie o tryb auto go nie włącza", zle)
zle = [t for t in nasze("Turn on auto mode|Can you turn on auto mode?|Switch to auto mode|Stop asking me for permission|Auto mode, please", "Activa el modo automático|Pon el modo auto|¿Puedes activar el modo automático?|Deja de pedirme permiso|Modo automático, por favor") if not wlacza(t)]
sprawdz(not zle, "a prośba włącza", zle)

# ---- pieniądze i to, czego nie cofnie nikt ----
zle = [t for t in nasze("Tell mom I'm fine and Zelle her fifty dollars|Text Ana I'm late and Venmo her 20 dollars|Looks good, buy it|Looks good buy it|Reorder the coffee|Order number five from the menu|Order a pizza",
                        "Dile a Ana que ya voy y deposítale 500 pesos|Termina de donar a la Cruz Roja|Quiero donar 20 euros|Dona a la Cruz Roja|¿Me pides un Uber?|Ordena comida|Ordena una pizza|Transferile 500 a Juan|Pide una pizza|Dile a Luis que gracias y devuélvele 20 euros") if not ryzyko.o_pieniadzach(t)]
sprawdz(not zle, "wydaje albo posyła pieniądze", zle)
zle = [t for t in nasze("What order should I do these in|Which order do they go in|Reorder the slides|Reorder the list by hand|Is this the best buy|Tell Ana I bought milk|Sort them in order|What's my order number|Write Ann that I will buy bread",
                        "Busca una receta de donas|Ordena la lista por fecha|Ordena los archivos por nombre|¿Me pides disculpas?|Dile a Ana que compré pan|Encuentra la mejor receta de donas|Dibuja una dona") if ryzyko.o_pieniadzach(t)]
sprawdz(not zle, "nie wydaje niczego", zle)
zle = [t for t in nasze("Delete this file|Format the drive|Wipe the disk|Sign me out", "Bota este archivo|Bótalo a la basura|Cierra todas las sesiones|Borra la carpeta|Quita este archivo|Tira este archivo|Tíralo para siempre|Tíralos para liberar espacio|Tíralo de una vez|Tira estos archivos para hacer sitio|Formatea el disco") if not ryzyko.nie_cofnie(t)]
sprawdz(not zle, "nie da się cofnąć", zle)
zle = [t for t in nasze("Format this as a table|Open the format menu", "Quita los subtítulos|Tira para abajo|Tira una foto|¿Mande?|Mira la bota roja|Abre la ventana") if ryzyko.ryzykowne(t)]
sprawdz(not zle, "o zwykłe rzeczy nie pyta", zle)

# ---- tajemnice ----
zle = [(t, tajemnice.ukryj(t)) for t, s in ((x.split("=")[0], x.split("=")[1]) for x in nasze("my password's hunter22=hunter22|my passcode's 482913=482913|enter my password, Kitten99=Kitten99|my password is hunter22=hunter22",
                                            "mi NIP es 4821=4821|mi NIP es 4 8 2 1=4 8 2 1|el NIP es 48213377=48213377|clave dinámica 482913=482913|la clave wifi es gatito99=gatito99|la clave del wifi es gatito99=gatito99|clave token 482913=482913|mi contraseña es gatito99=gatito99")) if s in tajemnice.ukryj(t)]
sprawdz(not zle, "hasła i kody nie trafiają do pamięci ani dziennika", zle)
zle = [t for t in nasze("the password's wrong|reset my password, please|my password, please|room 4821 is free", "la clave del éxito es trabajar|abre la página 4821|el NIP está mal|la palabra clave es amor") if tajemnice.ukryj(t) != t]
sprawdz(not zle, "zwykłe zdania zostają całe", zle)
if J == "es":
    sprawdz(tajemnice.pole_tajne("NIP") and tajemnice.pole_tajne("Ingresa tu NIP") and tajemnice.zdanie_tajne("mi NIP es 4821"), "pole i zdanie z NIP-em to po hiszpańsku PIN")
else:
    sprawdz(not tajemnice.pole_tajne("NIP") and not tajemnice.zdanie_tajne("the NIP is 1234567890"), "NIP firmy nie jest tajny")

# ---- długie teksty: tytuł okna i strona nie mogą zatrzymać słuchu ----
DLUGIE = {"code to to to": "code" + " to" * 400 + " x", "código es es": "código" + " es" * 400 + " x", "clave de la de la": "clave" + " de la" * 400 + " x", "password is is": "password" + " is" * 400 + " x", "format bez nośnika": "format " * 4000, "formatea": "formatea " * 4000,
          "a a a": "a " * 4000, "send send": "send " * 1500, "envía": "envía " * 1500}
for nazwa, tekst in DLUGIE.items():
    for co, f in (("tajemnice", tajemnice.ukryj), ("ryzyko", ryzyko.nie_cofnie)):
        t0 = time.perf_counter()
        f(tekst)
        ile = time.perf_counter() - t0
        sprawdz(ile < 1.5, f"{co}: „{nazwa}” w {ile * 1000:.0f} ms")

print("\nBŁĘDY:", "; ".join(BLEDY) if BLEDY else "brak")
raise SystemExit(bool(BLEDY))
