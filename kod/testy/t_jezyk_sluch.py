"""Słuch po angielsku i po hiszpańsku: kiedy zdanie się skończyło, jak się ją woła, co dostaje Soniox, bramka i rozmowa na głos. Bez sieci."""
from w_jezyku import J  # noqa: I001
import asyncio
import json
import os
import queue
import sys
import threading
import time
import types
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
import imie  # noqa: E402
import jezyk  # noqa: E402
import rozmowa  # noqa: E402
import slowa_ucha  # noqa: E402
import ucho  # noqa: E402
import wysilek  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def zdania(tekst): return [z.strip() for z in tekst.strip().split("\n") if z.strip()]


# ---- koniec zdania ----
CALE = {"en": zdania("""
    Close this window.
    Open Safari.
    Turn it on.
    Turn the lights on.
    Turn that off.
    Turn the volume down a bit.
    What's this for?
    What is this button for?
    Who is this from?
    Who's the last email from?
    Where did this file come from?
    Who did I send it to?
    Which folder is it in?
    What page are we on?
    What am I looking at?
    What are you looking for?
    What's this article about?
    What's it called?
    What does it look like?
    What time is the meeting at?
    Close the one I'm looking at.
    Open the file I was working on.
    Open the folder it's in.
    Play the song I was listening to.
    Delete the thing we talked about.
    Show me the app I'm in.
    Do that.
    Click that.
    No, not that one.
    I think so.
    I don't think so.
    Read it to me.
    Scroll down.
    Zoom in.
    Log in.
    Type it in.
    Hold on.
    Go on.
    What's going on?
    Stop.
    No.
    Yes, please.
    Open it again, please.
    Don't send it yet.
    That's the one I want.
    Tell me why.
    Pick option A.
    Mm-hmm.
    Do the same with this.
    You don't have to.
    Wait a while.
    Send it to her.
    Put some music on.
    Can you hear me?
    Is it on?
    """), "es": zdania("""
    Cierra esta ventana.
    Abre Safari.
    Enciéndelo.
    Apágalo.
    Baja un poco el volumen.
    ¿Para qué sirve esto?
    ¿De quién es este correo?
    ¿De dónde ha salido este archivo?
    ¿A quién se lo mandé?
    ¿En qué carpeta está?
    ¿En qué página estamos?
    ¿Qué estoy viendo?
    ¿De qué va este artículo?
    ¿Cómo se llama?
    ¿Quién es?
    ¿Qué es?
    ¿Dónde está?
    ¿A qué hora es la reunión?
    Cierra la que estoy viendo.
    Abre el archivo en el que estaba trabajando.
    Pon la canción de antes.
    Haz eso.
    Haz clic ahí.
    No, ese no.
    Creo que sí.
    Creo que no.
    Claro que si.
    Léemelo.
    Baja.
    Más abajo.
    Más alto.
    Pon el volumen más bajo.
    Para.
    ¡Para!
    No, para.
    Para, para.
    Para ya.
    Owlhands, para.
    Sí.
    No.
    Sí, por favor.
    Todavía no lo envíes.
    Mándaselo a ella.
    Envíaselo a él.
    Recuérdamelo mañana a la una.
    Dime por qué.
    ¿Por que?
    ¿Para que?
    No sé qué.
    No lo se.
    Elige la opción A.
    Abre otra.
    Dame una.
    Hazlo cuando puedas.
    Si puedes.
    Déjalo tal cual.
    De vez en cuando.
    Está bien, ¿eh?
    ¿Puedes oírme?
    Abre el sobre.
    """)}[J]
URWANE = {"en": zdania("""
    Open the
    Can you
    Can you please
    Could you open the?
    I want you to
    I want to
    I'd like to
    I need
    Send an email to
    Send it to
    Write to Ann and
    Open Safari and
    Open Safari and then
    Open the file and send it to
    Close this window because
    Remind me to
    Remind me when
    Remind me at
    Set the volume to
    Turn off
    Turn on
    Click on
    Look up
    Fill out
    Open my
    Open a new
    Play something by
    Search for
    Search for flights from
    What's the weather in
    What time is it in
    What's the password for
    What's in
    What's on
    What's wrong with
    What do you think about
    What about
    How do I
    Who's working on
    Put this window on
    Move it to the
    It's not working because
    If
    If you
    When I
    Let me know when
    Save it as
    Make it bigger than
    Open the one that
    Find a hotel with
    Create a folder called
    So,
    Uh,
    Open, um
    I'm
    Let's
    I think it's
    Tell him that I
    Is there
    What is this in
    Send this file \u2014
    Take the first one...
    """), "es": zdania("""
    Abre el
    ¿Puedes
    ¿Me puedes
    ¿Podrías abrir la?
    Quiero que
    Quiero
    Me gustaría
    Necesito
    Manda un correo a
    Mándaselo a
    Escríbele a Ana y
    Abre Safari y
    Abre Safari y luego
    Abre el archivo y mándalo a
    Cierra esta ventana porque
    Recuérdame que
    Avísame cuando
    Recuérdamelo a las ocho de
    Pon el volumen al
    Quiero que me
    Haz clic en
    Busca vuelos de
    Abre mi
    Abre un nuevo
    Pon algo de
    Busca un hotel con
    ¿Qué tiempo hace en
    ¿Qué hora es en
    ¿Cuál es la contraseña de
    ¿Qué hay en
    ¿Qué opinas de
    ¿Cómo puedo
    ¿Dónde puedo
    Pon esta ventana en la
    Muévelo a la
    No funciona porque
    Si
    Si me
    Cuando
    Envíalo, si
    Guárdalo como
    Hazlo más grande que
    Abre la que
    Crea una carpeta llamada
    Es para
    Abre esto para
    Dile que no puedo ir pero
    Este es el primer
    Busca algún
    Es muy
    Vamos a
    O sea
    Bueno, pues
    Eh,
    Abre, eee
    Abre el correo de mi
    Se lo mandas o
    Lo que quiero es que se
    Con
    Manda este archivo \u2014
    Toma el primero...
    """)}[J]
sprawdz(len(CALE) >= 40 and len(URWANE) >= 40, "po czterdzieści zdań", (len(CALE), len(URWANE)))
for z in CALE:
    sprawdz(not ucho.urwane(z), f"całe: {z}")
    sprawdz(not ucho.urwane(z.rstrip(".")), f"całe bez kropki: {z.rstrip('.')}") if z.endswith(".") else None
for z in URWANE:
    sprawdz(ucho.urwane(z), f"urwane: {z}")
    sprawdz(ucho.urwane(z + "."), f"urwane z kropką: {z}.") if z[-1].isalpha() else None
sprawdz(not ucho.urwane(f"{'Yes' if J == 'en' else 'Sí'}. {ucho.NIE_DOTARL}") and ucho.NIE_DOTARL.startswith("("), "dopisek o zgubionej reszcie nie wygląda na urwane zdanie", ucho.NIE_DOTARL)
dlugie = " ".join(["and the one I want to look at it with this and that"] * 40) if J == "en" else " ".join(["y para que el que no lo se como si"] * 40)
od = time.perf_counter()
for _ in range(33):
    ucho.urwane(dlugie)
sprawdz(time.perf_counter() - od < 0.5, "sprawdzanie długiego zdania nie zajmuje ucha", time.perf_counter() - od)

# ---- sklejanie ----
for a, b, c in {"en": [("Can you open the?", "Downloads folder", "Can you open the Downloads folder"), ("Send it to, uh", "To Ann.", "Send it to Ann."), ("Open Safari\u2014", "And go to YouTube.", "Open Safari and go to YouTube."),
                       ("What's this?", "Close it.", "What's this? Close it."), ("Tell him", "I'm late.", "Tell him I'm late.")],
                "es": [("¿Puedes abrir la?", "Carpeta de descargas", "¿Puedes abrir la Carpeta de descargas"), ("Mándaselo a, eh", "A Ana.", "Mándaselo a Ana."), ("Abre Safari y", "Pon música.", "Abre Safari y Pon música."),
                       ("Abre Safari\u2014", "Y entra en YouTube.", "Abre Safari y entra en YouTube."), ("¿Qué es esto?", "Ciérralo.", "¿Qué es esto? Ciérralo.")]}[J]:
    sprawdz(ucho.sklej(a, b) == c, f"sklejone: {a} + {b}", ucho.sklej(a, b))


# ---- to samo w uchu: urwane czeka i skleja się, całe wychodzi ----
class Strumien:
    """Po każdej wczesnej prośbie oddaje następny kawałek."""
    def __init__(self, kawalki):
        self.kawalki, self.segmenty, self.hipoteza, self.mowca, self.n, self.prosby = kawalki, queue.Queue(), "", "", 0, []
        self.otwarte, self.surowe = True, []

    @property
    def przerobione(self): return self.n * ucho.BLOK_S

    def dodaj(self, _):
        self.n += 1
        if self.prosby and self.n >= self.prosby[0]:
            self.prosby.pop(0)
            self.segmenty.put(("<fin>", self.kawalki.pop(0) if self.kawalki else "", None, ""))

    def dokoncz(self, wczesnie=False): self.prosby.append(self.n + 5)
    def porzuc(self): pass
    def blad(self): return None


los = np.random.default_rng(1)
def dzwiek(s, ile): return [(los.standard_normal(480) * ile).astype(np.float32) for _ in range(round(s / .03))]


def slyszy(bloki, *kawalki):
    wyjscie, it = queue.Queue(), iter(dzwiek(1, .001) + bloki)
    ucho.przetwarzaj(lambda: next(it, None), wyjscie, types.SimpleNamespace(value=0.0), types.SimpleNamespace(zacznij=lambda gwar=False: Strumien(list(kawalki))))
    return [z for z in wyjscie.queue if z[0] in ("tekst", "blad")]


a, b, c = {"en": ("Can you open the", "downloads folder?", "Can you open the downloads folder?"), "es": ("¿Puedes abrir la", "carpeta de descargas?", "¿Puedes abrir la carpeta de descargas?")}[J]
w = slyszy(dzwiek(1, .1) + dzwiek(1.5, .001) + dzwiek(1, .1) + dzwiek(3, .001), a, b)
sprawdz([z[1] for z in w] == [c], "półtorej sekundy namysłu w pół zdania go nie rozcina", w)
w = slyszy(dzwiek(1, .1) + dzwiek(3, .001), CALE[0])
sprawdz(len(w) == 1 and w[0][3] < 1.1, "całe zdanie nie czeka dłużej niż po polsku", w)
w = slyszy([np.zeros(480, np.float32)] * 200)
sprawdz([z[0] for z in w] == ["blad"] and ("silence" if J == "en" else "silencio") in w[0][1], "głuchy mikrofon: mówi o tym w języku użytkownika", w)
for kod, ma in (("402 Balance exhausted", ("credit", "saldo")), ("401 Unauthorized", ("key", "clave")), ("503 busy", ("reach", "conexión"))):
    sprawdz(ma[J == "es"] in ucho.czemu(RuntimeError(kod)), f"błąd {kod}", ucho.czemu(RuntimeError(kod)))


# ---- co dostaje Soniox ----
class Ws:
    def __init__(self): self.wyslane = []
    async def send(self, x): self.wyslane.append(x)
    async def close(self): pass
    def __aiter__(self): return self
    async def __anext__(self): raise StopAsyncIteration


def o_co_prosi(slowa=None):
    petla, ws = asyncio.new_event_loop(), Ws()

    async def polaczenie(): return ws
    w = ucho.Rozpoznawanie.zacznij(types.SimpleNamespace(petla=petla, polaczenie=polaczenie, slowa=lambda: slowa))
    petla.run_until_complete(asyncio.sleep(0.05))
    sprawdz(isinstance(w.blad(), ConnectionError), "koniec połączenia to błąd, a nie cisza", w.blad())
    return json.loads(ws.wyslane[0])


k = o_co_prosi()
sprawdz(k["language_hints"] == [J] and k["model"] == "stt-rt-v6" and k["enable_endpoint_detection"] is False, "Soniox słucha w języku użytkownika", k)
sprawdz({"Owlhands", "Sowa", "Claude", {"en": "Notes", "es": "Notas"}[J]} <= set(k["context"]["terms"]) and not any(x in str(k["context"]) for x in ("Notatki", "polecenia", "włącz")), "nazwy i dziedzina bez polskich słów", k["context"])
sprawdz(o_co_prosi(["Kompas"])["context"]["terms"] == ["Kompas"], "a nazwy z ekranu idą tak jak dotąd")

# ---- wołacz ----
import re  # noqa: E402
SLOWO = re.compile(rf"^\W*(?:hej\W+|hey\W+)?{imie.WOLACZ}\b\W*(.*)$", re.I | re.S)   # tak składa go sowa2.py
wolania = ["Owlhands", "owlhands", "Owl hands", "Owl-hands", "Olhands", "Aul hans", "Al hands", "Hey, Owlhands", "Sowa", "Sova"]
wolania += {"en": ["Owl hand's", "Owlands", "Ol' hands", "Owl hens"], "es": ["Aul jans", "Owl jands", "Al jans", "Aúl hans", "Oulans", "Soba"]}[J]
for x in wolania:
    m = SLOWO.match(f"{x}, open Safari.")
    sprawdz(m is not None and m[1] == "open Safari.", f"„{x}” to ona", m and m[1])
obce = ["Open Safari.", "All hands is at ten.", "Alan is here.", "Al Hansen called.", "Owls fly at night.", "Hand me that."]
obce += {"en": ["Our hands are cold.", "Oh, and close it.", "So what now?", "How hands-on is it?"], "es": ["Al han llegar.", "Aulas abiertas.", "Sofá nuevo.", "Alán ha llegado.", "Sobra uno.", "Al anochecer."]}[J]
for x in obce:
    sprawdz(SLOWO.match(x) is None, f"„{x}” to nie ona", SLOWO.match(x))

# ---- ile myśleć ----
PROSTE = {"en": ["Open Safari", "Close this tab", "Can you turn it up", "Open the latest email", "Open the first result", "Next song", "Write to Ann that if all of them come, then we'll need every chair before noon",
                 "Owlhands, can you reply that I checked all of it and explain why", "Play some music", "Scroll down a bit", "Tell her I'll read everything first", "Add that all of them are ready if they check"],
          "es": ["Abre Safari", "Cierra esta pestaña", "¿Puedes subir el volumen?", "Abre el último correo", "Abre mi cuenta", "La siguiente canción", "Escríbele a Ana que si vienen todos, luego harán falta más sillas antes de las doce",
                 "Owlhands, respóndele que lo he revisado todo y explícale por qué", "Pon música", "Baja un poco", "Dile que primero lo leo todo", "Añádele que todos están listos si los revisan"]}[J]
TRUDNE = {"en": ["Check which flight is the cheapest", "Compare these two laptops and tell me which is better", "Read all of these emails and summarize them", "First open the report, then count the rows",
                 "Explain why this is more expensive and calculate the difference", "If there's a new email from Ann, read it to me", "How many of these are there and which one is the biggest?", "Add up all of these invoices and tell me the total percent"],
          "es": ["Comprueba cuál es el vuelo más barato", "Compara estos dos portátiles y dime cuál es mejor", "Lee todos estos correos y resúmelos", "Primero abre el informe y luego cuenta las filas",
                 "Explica por qué es más caro y calcula la diferencia", "Si hay un correo nuevo de Ana, léemelo", "¿Cuántos hay y cuál es el más grande?", "Añade a la tabla cuántos hay de cada uno"]}[J]
for x in PROSTE:
    sprawdz(wysilek.ocen(x) == wysilek.ZWYKLY, f"proste: {x}", wysilek.punkty(x))
for x in TRUDNE:
    sprawdz(wysilek.ocen(x) == wysilek.TRUDNY, f"trudne: {x}", wysilek.punkty(x))

# ---- nazwy dla ucha ----
fakt, ma = {"en": ("The user is building Kompas. She said I'm often in Boston, so I'll sync the Mac.", ["Kompas. She", "Boston", "Mac"]), "es": ("La usuaria trabaja en Kompas. ¿Vive en Bogotá? Sí, cerca de Íñigo.", ["Kompas", "Bogotá", "Íñigo"])}[J]
sprawdz(slowa_ucha.ze_zdania(fakt) == ma, "nazwy ze zdania bez „I” i bez początku pytania", slowa_ucha.ze_zdania(fakt))
sprawdz(slowa_ucha.dobra("«Bohemian Rhapsody»") == slowa_ucha.dobra("“Bohemian Rhapsody”") == "Bohemian Rhapsody" and slowa_ucha.dobra("¿Dónde Estás?") == "Dónde Estás", "cudzysłowy i odwrócone znaki nie należą do nazwy")

# ---- rozmowa na głos ----
from websockets.sync.server import serve  # noqa: E402
from udawany_ekran import Ekran, el  # noqa: E402

przyszlo = []


def gosc(ws):
    przyszlo.append(json.loads(ws.recv()))
    ws.send(json.dumps({"type": "error", "error_code": 402, "error_message": "Balance exhausted"}))


serwer = serve(gosc, "127.0.0.1", 0)
threading.Thread(target=serwer.serve_forever, daemon=True).start()
rozmowa.URL = f"ws://127.0.0.1:{serwer.socket.getsockname()[1]}"
os.environ["SONIOX_API_KEY"] = "klucz-z-testu"
rozmowa.Glos = lambda *a: types.SimpleNamespace(wlacz=lambda: None, wylacz=lambda: None, cicho=lambda nr=None: None)
s = types.SimpleNamespace(dialog=[], drzewo=Ekran(el("Save"), aplikacja="Notes"), pokaz=lambda *a, **k: None)
bieg = rozmowa.Bieg(types.SimpleNamespace(s=s, slady=None, skonczona=lambda b: None))
bieg.prowadz()
o = przyszlo[0]
sprawdz(o["initial_language"] == J and o["single_language"] is True, "rozmowa zaczyna się w języku użytkownika", o["initial_language"])
sprawdz(o["opening"]["text"] == {"en": "I\N{RIGHT SINGLE QUOTATION MARK}m listening.", "es": "Te escucho."}[J], "i wita się w nim", o["opening"])
from zoneinfo import ZoneInfo  # noqa: E402
import datetime  # noqa: E402
sprawdz(datetime.datetime.now(ZoneInfo(o["timezone"])).utcoffset() == datetime.datetime.now().astimezone().utcoffset(), "strefa czasowa jest z Maca", o["timezone"])
caly = json.dumps(o, ensure_ascii=False)
sprawdz("Polish" not in caly and ("English" if J == "en" else "Spanish") in o["instructions"] and not re.search("[ąćęłńśźż]", o["instructions"] + json.dumps(o["tools"], ensure_ascii=False)), "instrukcja i narzędzia nie każą mówić po polsku",
        re.findall(r".{20}(?:Polish|[ąćęłńśźż]).{20}", caly))
sprawdz(len(o["instructions"]) + len(json.dumps(o["tools"])) < 48000 and "{" not in o["instructions"], "instrukcja jest cała i mieści się w limicie")
sprawdz(("credit" if J == "en" else "saldo") in bieg.powod, "puste konto: mówi o tym w języku użytkownika", bieg.powod)
os.environ.pop("SONIOX_API_KEY")
sprawdz(("key" if J == "en" else "clave") in rozmowa.czemu(OSError("x")), "brak klucza też", rozmowa.czemu(OSError("x")))
bieg = rozmowa.Bieg(types.SimpleNamespace(s=s))
bieg._glosnik({"t": "koniec", "powod": "x"})
sprawdz(bieg.powod == jezyk.t("Nie mogę rozmawiać: {powod}.", powod="x") and "rozmawiać" not in bieg.powod, "powód od programu dźwięku wchodzi w przetłumaczone zdanie", bieg.powod)

print("\nBŁĘDY:", "; ".join(BLEDY) if BLEDY else "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
