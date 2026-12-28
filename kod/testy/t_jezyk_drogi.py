"""Szybkie drogi bez modelu, nazwy na ekranie, pory i pamięć po angielsku i po hiszpańsku. Bez ekranu, dźwięku i prawdziwej pamięci."""
from w_jezyku import J  # isort: skip  (pierwszy: uruchamia ten plik osobno po angielsku i po hiszpańsku)
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

KAT = Path(tempfile.mkdtemp(prefix="sowa-jezyk-"))
os.environ["SOWA_PAMIEC_PLIK"] = str(KAT / "pamiec.db")
sys.path.insert(0, str(Path(__file__).parent.parent))
import czekanie  # noqa: E402
import czytanie  # noqa: E402
import doswiadczenie  # noqa: E402
import fragment  # noqa: E402
import media  # noqa: E402
import nauka  # noqa: E402
import nazwy  # noqa: E402
import odruch  # noqa: E402
import pamiec  # noqa: E402
import pory  # noqa: E402
import prace  # noqa: E402
import skok  # noqa: E402
import skroty  # noqa: E402
import sposoby  # noqa: E402
from drzewo import Element, Widok  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


def dla(en, es):
    return en if J == "en" else es


# ---- otwieranie, przełączanie i chowanie programów ----
PROGRAMY = {n.lower(): f"/Applications/{n}.app" for n in (
    "Safari", "Claude", "Notes", "Reminders", "Messages", "Photos", "Music", "Spotify", "Finder", "Calculator", "Calendar", "System Settings", "ChatGPT", "Google Chrome", "Preview", "Mail", "Blender",
    "Xcode", "Terminal", "Visual Studio Code", "Maps", "Microsoft Teams", "Microsoft Word", "Home", "News", "Tips", "App Store", "Clock", "Weather", "Voice Memos", "Activity Monitor", "TextEdit")}
skroty._aplikacje = lambda: dict(PROGRAMY)
O, M = "otworz", "minimalizuj"


def droga(zdanie):
    p = skroty.rozpoznaj(zdanie)
    return p and (p["akcja"], p["aplikacja"][0] if p["aplikacja"] else None)


class Dzwiek(media.Niemy):
    """Mac, na którym gra Spotify; niczego naprawdę nie rusza."""
    def __init__(self, gra=True): self.graja, self.g, self.j, self.cicho = {10: "com.spotify.client"} if gra else {}, .5, .5, False
    def gra(self): return dict(self.graja)
    def polecenie(self, co): self.graja = {} if co == "pauza" else {10: "com.spotify.client"}
    def glosnosc(self): return self.g
    def ustaw_glosnosc(self, x): self.g = x
    def wyciszone(self): return self.cicho
    def wycisz(self, tak): self.cicho = tak
    def jasnosc(self): return self.j
    def ustaw_jasnosc(self, x): self.j = x


media.system = Dzwiek(gra=False)
OTWIERA = dla(
    en=(("Open Safari.", O, "Safari"), ("Please open Safari", O, "Safari"), ("Could you open Safari?", O, "Safari"), ("Can you open Spotify for me, please?", O, "Spotify"), ("Hey Owlhands, open Spotify", O, "Spotify"),
        ("Go ahead and open Notes", O, "Notes"), ("Would you please launch Blender?", O, "Blender"), ("I'd like you to open Xcode", O, "Xcode"), ("I want to open Terminal", O, "Terminal"), ("Let's open Claude", O, "Claude"),
        ("Open, open Safari", O, "Safari"), ("Um, open the calculator", O, "Calculator"), ("Launch Visual Studio Code", O, "Visual Studio Code"), ("Open the Notes app", O, "Notes"), ("Open the app store", O, "App Store"),
        ("Open settings", O, "System Settings"), ("Open System Preferences", O, "System Settings"), ("Bring up Finder", O, "Finder"), ("Show me Finder", O, "Finder"), ("Start Spotify", O, "Spotify"), ("Open my browser", O, None),
        ("Open the browser", O, "Safari"), ("Open cloud code", O, "Claude"), ("Open chat GPT", O, "ChatGPT"), ("Switch to Claude", O, "Claude"), ("Go back to Safari", O, "Safari"), ("Go to Calendar", O, "Calendar"),
        ("Take me to Spotify", O, "Spotify"), ("Switch over to Chrome", O, "Google Chrome"), ("Back to Claude", O, "Claude"), ("To Spotify", O, "Spotify"), ("Open Safari again", O, "Safari"), ("Now open Preview, thanks", O, "Preview"),
        ("Open the News app", O, "News"), ("Open the activity monitor", O, "Activity Monitor"), ("Open voice memos", O, "Voice Memos"),
        ("Minimize the window", M, None), ("Hide this", M, None), ("Minimise Safari", M, "Safari"), ("Hide the Spotify window", M, "Spotify"), ("Can you minimize this window?", M, None), ("Minimize the current window", M, None)),
    es=(("Abre Safari.", O, "Safari"), ("Por favor, abre Safari", O, "Safari"), ("¿Puedes abrir Safari?", O, "Safari"), ("¿Me puedes abrir Spotify, por favor?", O, "Spotify"), ("Oye Owlhands, abre Spotify", O, "Spotify"),
        ("Ábreme Notas", O, "Notes"), ("¿Podrías abrir Blender?", O, "Blender"), ("Quiero que abras Xcode", O, "Xcode"), ("Quiero abrir la Terminal", O, "Terminal"), ("Vamos a abrir Claude", O, "Claude"),
        ("Abre, abre Safari", O, "Safari"), ("Eh, abre la calculadora", O, "Calculator"), ("Abrí Safari", O, "Safari"), ("Abra Visual Studio Code", O, "Visual Studio Code"), ("Abre la aplicación Notas", O, "Notes"),
        ("Abre la app de Notas", O, "Notes"), ("Abre los ajustes", O, "System Settings"), ("Abre Ajustes del Sistema", O, "System Settings"), ("Abre la configuración del sistema", O, "System Settings"), ("Muéstrame el Finder", O, "Finder"),
        ("Inicia Spotify", O, "Spotify"), ("Pon Spotify", O, "Spotify"), ("Abre el navegador", O, "Safari"), ("Abre cloud code", O, "Claude"), ("Abre chat GPT", O, "ChatGPT"), ("¿Me abres Safari?", O, "Safari"),
        ("Cambia a Claude", O, "Claude"), ("Vuelve a Safari", O, "Safari"), ("Ve al Calendario", O, "Calendar"), ("Llévame a Spotify", O, "Spotify"), ("Pasa a Chrome", O, "Google Chrome"), ("A Claude", O, "Claude"),
        ("Abre otra vez Safari", O, "Safari"), ("Vuelve a abrir Safari", O, "Safari"), ("Ahora abre Vista Previa, gracias", O, "Preview"), ("Abre el monitor de actividad", O, "Activity Monitor"), ("Entra en Claude", O, "Claude"),
        ("Minimiza la ventana", M, None), ("Esconde esto", M, None), ("Minimiza Safari", M, "Safari"), ("Oculta la ventana de Spotify", M, "Spotify"), ("¿Puedes minimizar esta ventana?", M, None), ("Minimizar la ventana actual", M, None)))
for zdanie, akcja, program in OTWIERA:
    sprawdz(droga(zdanie), None if zdanie == "Open my browser" else (akcja, program), zdanie)

NIE_OTWIERA = dla(
    en=("Open Safari and go to the news", "Open Safari, then search for flights", "Don't open Safari", "Do not open Safari", "Never open Safari", "No, open Safari", "Open Safari or Chrome", "Actually open Chrome", "Open Chrome instead",
        "Open the note", "Open my notes from yesterday", "Show me the photo", "Open the message", "Open this app", "Open the file", "Open a tab", "Open a new Safari window", "Open the first link", "Open Safari settings",
        "Go to settings", "Go to messages", "Go to photos", "Take me to maps", "Go to my mail", "Go to mail", "Go home", "Go to home", "Open home", "Open the news", "Open tips", "Put on music", "Start the music", "Turn on the TV", "Show me the messages", "Open Safari?", "Did you open Safari?",
        "How do I open Safari?", "Why does Safari open?", "Can Safari open PDFs?", "Is Safari open?", "Should I open Safari?", "What is Safari?", "Open Safari in the background", "Open Safari on the side", "Open Safari when I'm back",
        "Open Safari at nine", "Wait, open Safari", "Stop", "Cancel", "To", "To be honest", "To the note", "Back to work", "For later", "Clawdia", "Open the cloud", "Minimize all windows", "Hide this thread", "Hide the note", "Don't minimize it",
        "If you open Safari", "I opened Safari", "Tell me to open Safari", "Close Safari"),
    es=("Abre Safari y ve a las noticias", "Abre Safari, luego busca vuelos", "No abras Safari", "Nunca abras Safari", "No, abre Safari", "Abre Safari o Chrome", "Mejor abre Chrome", "Abre Chrome en vez de Safari", "En lugar de Safari abre Chrome",
        "Abre la nota", "Abre mis notas de ayer", "Muéstrame la foto", "Abre el mensaje", "Abre esta aplicación", "Abre el archivo", "Abre una pestaña", "Abre una ventana nueva de Safari", "Abre el primer enlace", "Abre los ajustes de Safari",
        "Ve a ajustes", "Ve a los mensajes", "Ve a fotos", "Llévame a los mapas", "Ve a mi correo", "Ve al correo", "Vete a casa", "Ve a la casa", "Abre Home", "Abre las noticias", "Pon música", "Ponme la música", "Enciende la televisión", "Muéstrame los mensajes", "¿Abrir Safari?", "¿Abriste Safari?",
        "¿Cómo abro Safari?", "¿Por qué se abre Safari?", "¿Puede Safari abrir un PDF?", "¿Está abierto Safari?", "¿Debo abrir Safari?", "¿Qué es Safari?", "Abre Safari en segundo plano", "Abre Safari en tu pantalla", "Abre Safari cuando vuelva",
        "Abre Safari a las nueve", "Espera, abre Safari", "Para", "Cancela", "A", "A ver", "A la nota", "A trabajar", "Para luego", "Claudia", "Abre la nube", "Minimiza todas las ventanas", "Esconde este hilo", "Oculta la nota", "No la minimices",
        "Si abres Safari", "Abrí ayer Safari", "Dime que abra Safari", "Cierra Safari"))
for zdanie in NIE_OTWIERA:
    sprawdz(droga(zdanie), None, f"{zdanie}: to już dla modelu")
sprawdz(skroty.rozpoznaj(dla("Open Safari", "Abre Safari"))["opis"], dla("Opening Safari.", "Abro Safari."), "zdanie w notchu")
sprawdz([skroty.rozpoznaj(x)["opis"] for x in dla(("Minimize the window", "Minimize Safari"), ("Minimiza la ventana", "Minimiza Safari"))], dla(["Minimizing the window.", "Minimizing Safari."], ["Minimizo la ventana.", "Minimizo Safari."]), "minimalizowanie")
# model podaje nazwę tak, jak widzi ją na ekranie, a macOS bywa w każdym z trzech języków
for nazwa, ma in (("Notatki", "Notes"), ("Notas", "Notes"), ("Notes", "Notes"), ("Ustawienia systemowe", "System Settings"), ("Ajustes del Sistema", "System Settings"), ("System Settings", "System Settings"), ("Kalkulator", "Calculator"),
                  ("Calculadora", "Calculator"), ("Kalendarz", "Calendar"), ("Vista Previa", "Preview"), ("Mensajes", "Messages"), ("Spotfy", "Spotify"), ("Gmail", None)):
    jest = skroty.znajdz_aplikacje(nazwa)
    sprawdz(jest and Path(jest[1]).stem, ma, f"model pisze „{nazwa}”")

# ---- przewijanie ----
for zdanie, przed, ma in dla(
    en=(("Scroll down", False, ("down", 1)), ("Can you scroll down a little?", False, ("down", .3)), ("Scroll up a bit", False, ("up", .3)), ("Scroll down a lot", False, ("down", 2)), ("Please scroll the page up", False, ("up", 1)),
        ("Scroll back up", False, ("up", 1)), ("Page down", False, ("down", 1)), ("Scroll", False, ("down", 1)), ("Lower", True, ("down", 1)), ("A bit further down", True, ("down", .3)), ("Up", True, ("up", 1)), ("Lower", False, None),
        ("Scroll to the bottom", False, None), ("Scroll down to the comments", False, None), ("Don't scroll down", False, None), ("Scroll up and down", False, None), ("Stop scrolling", False, None), ("Scroll back", False, None), ("Scroll all the way down", False, None),
        ("Scroll down two pages", False, None), ("Should I scroll down?", False, None)),
    es=(("Desplázate hacia abajo", False, ("down", 1)), ("¿Puedes bajar un poco la página?", False, ("down", .3)), ("Haz scroll hacia arriba", False, ("up", 1)), ("Desliza un poquito hacia arriba", False, ("up", .3)), ("Baja mucho la página", False, ("down", 2)),
        ("Sube la página, por favor", False, ("up", 1)), ("Scroll abajo", False, ("down", 1)), ("Desplaza la página", False, ("down", 1)), ("Más abajo", True, ("down", 1)), ("Un poco más abajo", True, ("down", .3)), ("Sube", True, ("up", 1)), ("Más abajo", False, None),
        ("Baja hasta el final", True, None), ("Baja hasta los comentarios", True, None), ("No bajes la página", False, None), ("Sube y baja", True, None), ("Deja de bajar", True, None), ("Baja el volumen", True, None), ("Baja del todo", True, None),
        ("Baja dos páginas", False, None), ("¿Debo bajar la página?", False, None))):
    sprawdz(skroty.przewijanie(zdanie, przed), ma, f"przewijanie: {zdanie}{' (zaraz po przewijaniu)' if przed else ''}")

# ---- muzyka, głośność i jasność ----
media.pakiet = lambda sciezka: "com.spotify.client" if "Spotify" in sciezka else "inny.program"
media.UCICHNIE_S = .2


def dzwiek(zdanie, gra=True):
    media.system, media._pauza_o = Dzwiek(gra), 0.0 if gra else time.time()
    p = skroty.rozpoznaj(zdanie)
    if p is None or p["akcja"] != "media":
        return None
    return p["opis"] if skroty.wykonaj(p) else "nie wyszło"


W = dla(en={"stop": "Paused.", "dalej": "Playing again.", "nast": "Next track.", "poprz": "Previous track.", "cicho": "Sound muted.", "g": "Volume {}%.", "j": "Brightness {}%."},
        es={"stop": "En pausa.", "dalej": "Vuelve a sonar.", "nast": "Siguiente canción.", "poprz": "Canción anterior.", "cicho": "Sonido silenciado.", "g": "Volumen al {}%.", "j": "Brillo al {}%."})
g, j = W["g"].format, W["j"].format
for zdanie, ma in dla(
    en=(("Pause the music.", W["stop"]), ("Stop the music.", W["stop"]), ("Can you pause the video?", W["stop"]), ("Pause.", W["stop"]), ("Pause it", W["stop"]), ("Turn off the music", W["stop"]), ("Turn the music off, please", W["stop"]),
        ("Pause what's playing in the background", W["stop"]), ("Pause Spotify", W["stop"]), ("Pause the music on Spotify", W["stop"]), ("Next song", W["nast"]), ("Play the next song", W["nast"]), ("Skip this song", W["nast"]), ("Skip to the next track", W["nast"]),
        ("Previous track", W["poprz"]), ("Go back to the previous song", W["poprz"]), ("Turn it down", g(38)), ("Turn it down a little", g(44)), ("A bit quieter", g(44)), ("Louder", g(62)), ("Make it a lot louder", g(75)), ("Turn up the volume", g(62)),
        ("Could you turn the volume up a bit?", g(56)), ("Volume down", g(38)), ("Set the volume to 30 percent", g(30)), ("Turn the volume down to 10%", g(10)), ("Volume 40", g(40)), ("Set the volume to max", g(100)), ("Set the volume to half", g(50)),
        ("Mute the sound", W["cicho"]), ("Turn off the sound", W["cicho"]), ("Dim the screen", j(38)), ("Dim the screen a little", j(44)), ("Brighten the screen", j(62)), ("Set the screen brightness to 80%", j(80)), ("Turn down the screen brightness", j(38))),
    es=(("Pausa la música.", W["stop"]), ("Para la música.", W["stop"]), ("¿Puedes pausar el video?", W["stop"]), ("Pausa.", W["stop"]), ("Ponlo en pausa", W["stop"]), ("Quita la música", W["stop"]), ("Detén la música, por favor", W["stop"]),
        ("Pausa lo que está sonando de fondo", W["stop"]), ("Pausa Spotify", W["stop"]), ("Pausa la música en Spotify", W["stop"]), ("Siguiente canción", W["nast"]), ("Pon la siguiente canción", W["nast"]), ("Salta esta canción", W["nast"]), ("Pasa a la próxima canción", W["nast"]),
        ("Canción anterior", W["poprz"]), ("Vuelve a la canción anterior", W["poprz"]), ("Baja la música", g(38)), ("Bájale un poco al volumen", g(44)), ("Un poco más bajo", g(44)), ("Más alto", g(62)), ("Mucho más alto", g(75)), ("Sube el volumen", g(62)),
        ("¿Podrías subir un poco el volumen?", g(56)), ("Baja el volumen", g(38)), ("Pon el volumen al 30 por ciento", g(30)), ("Baja el volumen al 10%", g(10)), ("Volumen 40", g(40)), ("Pon el volumen al máximo", g(100)), ("Pon el volumen a la mitad", g(50)),
        ("Silencia el sonido", W["cicho"]), ("Quita el sonido", W["cicho"]), ("Oscurece la pantalla", j(38)), ("Oscurece un poco la pantalla", j(44)), ("Aclara la pantalla", j(62)), ("Pon el brillo de la pantalla al 80%", j(80)), ("Baja el brillo de la pantalla", j(38)))):
    sprawdz(dzwiek(zdanie), ma, f"„{zdanie}” od razu")
for zdanie in dla(en=("Resume", "Resume the music", "Keep playing", "Unpause"), es=("Reanuda", "Reanuda la música", "Sigue con la música", "Quita la pausa")):
    sprawdz(dzwiek(zdanie, gra=False), W["dalej"], f"„{zdanie}” po pauzie")
for zdanie in dla(
    en=("Don't stop the music", "Never pause the music", "Stop the agent", "Stop recording", "Stop", "Stop it", "Pause the download", "Pause the timer", "Is the music louder?", "Is the music playing?", "Should I pause the music?", "Pause the music?", "Stop the music and open Safari", "Pause the music when the song ends",
        "Pause the music in five minutes", "Next", "Next page", "Next tab", "Next station", "Play something else", "Play music", "Play Spotify", "Mute", "Mute the microphone", "Mute yourself", "Mute this tab", "Turn it down to half", "Turn down the offer", "Turn off the screen",
        "Turn off the video camera", "Turn up the heat", "Lower the price", "Turn down the brightness", "Set the brightness to 80%", "A bit brighter", "Volume", "Volume of the box", "What's the volume?", "Pause the music on YouTube", "Resume the upload", "The next song is great", "The previous song was better",
        "Actually, pause the music", "Skip", "Skip the intro"),
    es=("No pares la música", "Nunca pauses la música", "Para el agente", "Para la grabación", "Para", "Páralo", "Pausa la descarga", "Pausa el temporizador", "¿Está más alta la música?", "¿Suena la música?", "¿Debo pausar la música?", "¿Pausar la música?", "Para la música y abre Safari", "Pausa la música cuando acabe la canción",
        "Pausa la música en cinco minutos", "Siguiente", "Siguiente página", "Siguiente pestaña", "Siguiente emisora", "Pon otra cosa", "Pon música", "Reproduce Spotify", "Silencio", "Silencia el micrófono", "Cállate", "Silencia esta pestaña", "Baja el volumen a la mitad", "Baja la oferta", "Apaga la pantalla",
        "Apaga la cámara de video", "Sube la calefacción", "Baja el precio", "Baja el brillo", "Pon el brillo al 80%", "Un poco más claro", "Volumen", "El volumen de la caja", "¿Cuál es el volumen?", "Pausa la música en YouTube", "Reanuda la subida", "La siguiente canción es genial", "La canción anterior era mejor",
        "Mejor pausa la música", "Salta", "Salta la intro", "Para mi mujer")):
    sprawdz(dzwiek(zdanie), None, f"„{zdanie}” dla modelu")
sprawdz(dzwiek(dla("Turn it down", "Más bajo"), gra=False), None, "w ciszy mogło być do kogoś w pokoju: ocenia model")
media.system = Dzwiek()
media.system.cicho = True
p = skroty.rozpoznaj(dla("Unmute the sound", "Activa el sonido"))
sprawdz(p and skroty.wykonaj(p) and p["opis"], dla("Sound on, volume 50%.", "Sonido activado, volumen al 50%."), "włączenie wyciszonego dźwięku")
sprawdz(media.zrob("odtwarzanie", "od 1:30"), dla("From 1:30.", "Desde 1:30."), "przewinięcie do minuty")

# ---- skok: zdanie jeszcze trwa ----
for zdanie, ma in dla(
    en=(("Open Safari and look for flights", "Safari"), ("Could you open Safari and go to the news", "Safari"), ("In Spotify, play some jazz", "Spotify"), ("Go to Safari then search for shoes", "Safari"), ("Open the Spotify, and", "Spotify"), ("Open Safari", None),
        ("Don't open Safari and", None), ("Open the note and", None), ("In Safari I saw a movie yesterday", None), ("In Safari search is slow", None), ("Open Safari, no, Chrome", None)),
    es=(("Abre Safari y busca vuelos", "Safari"), ("¿Puedes abrir Safari y ver las noticias", "Safari"), ("En Spotify pon algo de jazz", "Spotify"), ("Ve a Safari y luego busca zapatos", "Safari"), ("Abre el Spotify, y", "Spotify"), ("Abre Safari", None),
        ("No abras Safari y", None), ("Abre la nota y", None), ("En Safari vi ayer una película", None), ("En Safari la búsqueda es lenta", None), ("Abre Safari, no, Chrome", None))):
    sprawdz((skok.aplikacja_z_poczatku(zdanie, skroty.dokladna) or [None])[0], ma, f"w trakcie mówienia: {zdanie}")
for zdanie, ma in dla(en=(("yes", False), ("no", False), ("stop", False), ("open", False), ("could you", False), ("remind me", False), ("open safari", True), ("next song", True), ("um", False)),
                      es=(("sí", False), ("no", False), ("para", False), ("abre", False), ("puedes", False), ("recuérdame", False), ("abre safari", True), ("siguiente canción", True), ("eh", False))):
    sprawdz(skok.warto(zdanie, True), ma, f"czy warto już pytać model: {zdanie}")
sprawdz([bool(skok.WAZNE.search(x)) for x in dla(("send it", "delete the file", "buy milk", "close the tab", "turn it off", "cancel my order", "open the page", "show me the news"),
                                                 ("envíalo", "elimina el archivo", "compra leche", "cierra la pestaña", "apágalo", "cancela el pedido", "abre la página", "muéstrame las noticias"))], [True] * 6 + [False] * 2, "przy tych liczy się każde słowo")
sprawdz([bool(skok.ODWROT.search(x)) for x in dla(("don't", "no", "wait", "stop", "actually Chrome", "or Chrome", "to find flights"), ("no", "espera", "para", "mejor Chrome", "o Chrome", "déjalo", "para buscar vuelos"))], [True] * 6 + [False], "zmiana zdania w pół słowa")
a = skok.Podejscie(dla("open the next tab", "abre la siguiente pestaña"), True)
sprawdz([a.doslownie(x) for x in dla(("Open the next tab, please.", "Open the next tab, thank you", "Open the next tab in Chrome"), ("Abre la siguiente pestaña, por favor.", "Abre la siguiente pestaña, gracias", "Abre la siguiente pestaña en Chrome"))], [True, True, False], "grzeczność na końcu niczego nie zmienia")

# ---- adresy, na które wystarczy wejść ----
for a, ma in (("https://x.com/darse-de-baja?t=1", True), ("https://x.com/cuenta/eliminar", True), ("https://x.com/confirmar?id=2", True), ("https://x.com/comprar/12", True), ("https://x.com/cerrar-sesion", True), ("https://x.com/unsubscribe", True),
              ("https://x.com/usun/5", True), ("https://x.com/buscar?busqueda=eliminar", False), ("https://x.com/como-borrar-una-cuenta-de-correo", False), ("https://x.com/noticias/baja-california", False)):
    sprawdz(skroty.grozny_adres(a), ma, f"adres {a}")

# ---- to samo polecenie innymi słowami ----
for zdanie, takie_same, inne in dla(
    en=(("Open a new tab", ("New tab", "Could you open a new tab?", "Okay, open the new tab, please", "open, open a new tab", "Launch a new tab", "I'd like you to open a new tab", "Open a new tab for me", "Now open this new tab"),
         ("New tabs", "Open new tabs", "Don't open a new tab", "Open a new tab in Safari", "Close the new tab", "Open the next tab", "New", "Open a new window")),
        ("Show the photo", ("show photo", "Can you show me the photo?"), ("show the photos", "show the thank you photo", "hide the photo"))),
    es=(("Abre una pestaña nueva", ("Nueva pestaña", "Abre una nueva pestaña", "¿Puedes abrir una pestaña nueva?", "Vale, abre la nueva pestaña, por favor", "abre, abre una pestaña nueva", "Quiero que abras una pestaña nueva", "Pestaña nueva", "Abrí una pestaña nueva", "Ahora abre esta pestaña nueva"),
         ("Pestañas nuevas", "Abre pestañas nuevas", "No abras una pestaña nueva", "Abre una pestaña nueva en Safari", "Cierra la pestaña nueva", "Abre la siguiente pestaña", "Nueva", "Abre una ventana nueva")),
        ("Muestra la foto", ("muestra foto", "¿Me puedes mostrar la foto?", "Muéstrame la foto"), ("muestra las fotos", "oculta la foto")))):
    k = pamiec.klucz(zdanie)
    for x in takie_same:
        sprawdz(pamiec.klucz(x), k, f"„{zdanie}” i „{x}” to jedno polecenie")
    for x in inne:
        sprawdz(pamiec.klucz(x) != k, True, f"„{zdanie}” i „{x}” to dwa różne")


# ---- szukanie w pamięci ----
def baza(n): return pamiec.Baza(KAT / n)


b, TERAZ = baza("szukanie.db"), time.time()
DOBA = 86400
for ile_dni, polecenie, odpowiedz in ((2, *dla(("Send the invoice to Ann", "Sent it."), ("Manda la factura a Ana", "La mandé."))), (1, *dla(("Book two flights to Lisbon", "Booked them."), ("Reserva dos vuelos a Lisboa", "Los reservé."))),
                                      (20, *dla(("Write a note about running shoes", "Wrote it."), ("Escribe una nota sobre zapatos", "La escribí."))), (0.001, "Otwórz fakturę za prąd", "Otworzyłam fakturę.")):
    b.dopisz_dziennik(polecenie, odpowiedz, "udane", [], "Mail", "", TERAZ - ile_dni * DOBA)


def znajduje(slowa): return [w.polecenie.split()[0] for w in b.szukaj(slowa, TERAZ)]


F, L, N = dla(("Send", "Book", "Write"), ("Manda", "Reserva", "Escribe"))
for slowa, ma in dla(
    en=(("invoices", [F]), ("the invoice for Ann", [F]), ("yesterday", [L]), ("what did I do yesterday", [L]), ("the day before yesterday", [F]), ("last night", [L]), ("yesterday flight", [L]), ("yesterday invoice", []), ("last week", [F, L, "Otwórz"]),
        ("last week flights", [L]), ("shoe", [N]), ("wczoraj", [L]), ("booking", [L]), ("faktury", ["Otwórz"]), ("faktura za prąd", ["Otwórz"]), ("today", ["Otwórz"]), ("Spain", [])),
    es=(("facturas", [F]), ("la factura de Ana", [F]), ("ayer", [L]), ("qué hice ayer", [L]), ("anteayer", [F]), ("antes de ayer", [F]), ("anoche", [L]), ("ayer vuelo", [L]), ("ayer factura", []), ("la semana pasada", [F, L, "Otwórz"]),
        ("la semana pasada vuelos", [L]), ("zapato", [N]), ("wczoraj", [L]), ("reservar", [L]), ("faktury", ["Otwórz"]), ("faktura za prąd", ["Otwórz"]), ("hoy", ["Otwórz"]), ("España", []))):
    sprawdz(znajduje(slowa), ma, f"dziennik {slowa}")
SR = time.mktime((2026, 12, 24, 12, 0, 0, 0, 0, -1))   # czwartek
for slowa, dzien in dla(en=(("last Monday", 21), ("on Wednesday", 23), ("Thursdays", 17), ("w środę", 23)), es=(("el lunes", 21), ("el miércoles pasado", 23), ("los jueves", 17), ("w środę", 23))):
    czas = pamiec._kiedy(pamiec._slowa(slowa), SR)
    sprawdz(czas and time.localtime(czas[0]).tm_mday, dzien, f"„{slowa}” to dzień")
sprawdz([x for x in dla(("may", "second", "the middle", "one day"), ("mañana", "para una vez", "el medio", "un mes")) if pamiec._kiedy(pamiec._slowa(x), SR)], [], "zwykłe słowa to nie dni")
f1, f2 = (b.dodaj_fakt(x) for x in dla(("Ann is my sister, she lives in Lisbon", "I like dark mode"), ("Ana es mi hermana, vive en Lisboa", "Me gusta el modo oscuro")))
f3 = b.dodaj_fakt("Szef to Zenon Kowalski")
sprawdz([f.numer for f in b.fakty_o(dla("where does my sister live", "dónde vive mi hermana"), set())], [f1], "fakt po słowach pytania")
sprawdz([f.numer for f in b.fakty_o("Zenon", set())], [f3], "fakt zapisany kiedyś po polsku dalej się znajduje")
sprawdz((b.usun_fakt(f2), len(b.fakty()), len(b.dziennik(10))), (True, 2, 4), "zapomnienie faktu nie zabiera wpisów o czym innym")
sprawdz([prace._rozbierz(x, SR)[0] for x in dla(("yesterday Kompas upload", "recently", "ostatnio", "what did I do on the Kompas project"), ("ayer Kompas subida", "últimamente", "ostatnio", "qué hice en el proyecto Kompas"))],
        dla(["Kompas upload", "", "", "Kompas project"], ["Kompas subida", "", "", "proyecto Kompas"]), "pytanie do zapisków z sesji: same słowa kluczowe")


# ---- odruchy: znane zdanie bez modelu ----
def znana(kroki, zdanie, wartosci=(), udane=2, lagodna=True):
    b = baza(f"odruch-{time.time_ns()}.db")
    nr = b.dodaj_droge("Próbna", [f"miejsce {i}" for i in range(len(wartosci))], kroki, "Gotowe.", "Safari", "", lagodna=lagodna)
    for _ in range(udane):
        b.wynik_drogi(nr, True)
    b.zdanie(nr, zdanie, list(wartosci))
    return b


def rusza(b, zdanie):
    o = odruch.znajdz(zdanie, b)
    return list(o.wartosci) if o else None


b = znana(["skrót cmd+t"], dla("Open a new tab", "Abre una pestaña nueva"), udane=1)
for zdanie, ma in dla(en=(("New tab, please", []), ("Could you open a new tab?", []), ("New tabs", None), ("No, new tab", None), ("New tab in Safari", None), ("Open a new tab and go to the news", None)),
                      es=(("Nueva pestaña, por favor", []), ("¿Puedes abrir una pestaña nueva?", []), ("Pestañas nuevas", None), ("No, pestaña nueva", None), ("Pestaña nueva en Safari", None), ("Abre una pestaña nueva y ve a las noticias", None))):
    sprawdz(rusza(b, zdanie), ma, f"odruch: {zdanie}")
b = znana(["skrót cmd+w"], dla("Close the tab", "Cierra la pestaña"), udane=1, lagodna=False)
for zdanie, ma in dla(en=(("Close tab", []), ("Can you close this tab?", []), ("Close the tabs", None), ("Close all tabs", None), ("Close the last tab", None), ("Close the tab with the mail", None), ("Don't close the tab", None), ("Close", None), ("Close the tab and the window", None)),
                      es=(("Cierra pestaña", []), ("¿Puedes cerrar esta pestaña?", []), ("Cierra las pestañas", None), ("Cierra todas las pestañas", None), ("Cierra la última pestaña", None), ("Cierra la pestaña del correo", None), ("No cierres la pestaña", None), ("Cierra", None), ("Cierra la pestaña y la ventana", None))):
    sprawdz(rusza(b, zdanie), ma, f"zamykanie odruchem: {zdanie}")
b = znana(["wpisz „Szukaj” = {1}\\n"], dla("Search YouTube for jazz", "Busca en YouTube jazz"), ["jazz"])
for zdanie, ma in dla(
    en=(("Search YouTube for cats", ["cats"]), ("search youtube for Mozart Requiem", ["Mozart Requiem"]), ("Search YouTube for cats and dogs", None), ("Search YouTube for that song", None), ("Search YouTube for it", None), ("Search YouTube for the latest news", None), ("Search YouTube for my videos", None),
        ("Search YouTube for how to cook", None), ("Search YouTube for the longest film", None), ("Search YouTube for something calm", None), ("Search YouTube for cats but not dogs", None), ("Search YouTube for cats then play it", None), ("Search YouTube for new songs", None), ("Search YouTube for pictures from yesterday", None)),
    es=(("Busca en YouTube gatos", ["gatos"]), ("busca en youtube Réquiem Mozart", ["Réquiem Mozart"]), ("Busca en YouTube gatos y perros", None), ("Busca en YouTube esa canción", None), ("Busca en YouTube lo mismo", None), ("Busca en YouTube las últimas noticias", None), ("Busca en YouTube mis videos", None),
        ("Busca en YouTube cómo cocinar", None), ("Busca en YouTube la película más larga", None), ("Busca en YouTube algo tranquilo", None), ("Busca en YouTube gatos pero no perros", None), ("Busca en YouTube gatos y luego ponlo", None), ("Busca en YouTube nuevas canciones", None), ("Busca en YouTube fotos de ayer", None))):
    sprawdz(rusza(b, zdanie), ma, f"nowa wartość: {zdanie}")
for zdanie, krok_, ma in dla(
    en=(("open the last file", "klik „X”", None), ("show it", "klik „X”", None), ("click this", "klik „X”", None), ("show tomorrow", "klik „X”", None), ("open the newest movie", "klik „X”", None), ("play the first result", "klik „X”", None), ("play something calm", "klik „X”", None), ("next track", "klik „X”", None),
        ("next track", "klik „Next Track”", []), ("open the new tab", "klik „X”", None), ("go to settings and turn on dark mode", "klik „X”", []), ("open the interest list", "klik „X”", []), ("open the news page", "klik „X”", [])),
    es=(("abre el último archivo", "klik „X”", None), ("ábrelo", "klik „X”", None), ("haz clic en esto", "klik „X”", None), ("muestra mañana", "klik „X”", None), ("abre la película más nueva", "klik „X”", None), ("pon el primer resultado", "klik „X”", None), ("pon algo tranquilo", "klik „X”", None), ("siguiente canción", "klik „X”", None),
        ("siguiente canción", "klik „Siguiente canción”", []), ("abre la pestaña nueva", "klik „X”", None), ("entra en ajustes y activa el modo oscuro", "klik „X”", []), ("abre la escala", "klik „X”", []), ("abre el tablero", "klik „X”", []), ("actualiza el tablero", "klik „X”", None))):
    sprawdz(rusza(znana([krok_], zdanie), zdanie), ma, f"{'odruch' if ma == [] else 'model'}: {zdanie} ({krok_})")


# ---- pamięć: co wspomina, co poprawia, co pokazuje ----
for zdanie, ma in dla(
    en=(("What did I do yesterday?", 1), ("open the file from last week", 1), ("what have we done recently", 1), ("Do you remember that invoice?", 1), ("the one from two days ago", 1), ("what did I send on Friday", 1), ("Open Safari", 0), ("the last tab", 0), ("scroll down once again", 0), ("next week", 0), ("play some music", 0)),
    es=(("¿Qué hice ayer?", 1), ("abre el archivo de la semana pasada", 1), ("qué hemos hecho últimamente", 1), ("¿Te acuerdas de esa factura?", 1), ("el de hace dos días", 1), ("qué mandé el viernes", 1), ("Abre Safari", 0), ("la última pestaña", 0), ("baja otra vez", 0), ("la semana que viene", 0), ("pon música", 0))):
    sprawdz(bool(doswiadczenie.WSPOMINA.search(zdanie)), bool(ma), f"sięga do dziennika: {zdanie}")
for zdanie, ma in dla(en=(("No, not that", 1), ("Wrong one", 1), ("Undo", 1), ("That’s not it", 1), ("That's wrong", 1), ("Stop", 1), ("Now open Notes", 0), ("Nothing else", 0), ("Note this down", 0), ("Great", 0)),
                      es=(("No, eso no", 1), ("Mal", 1), ("Deshaz eso", 1), ("Ese no", 1), ("Te equivocaste", 1), ("Déjalo", 1), ("Ahora abre Notas", 0), ("Nota esto", 0), ("Genial", 0), ("Malaga", 0))):
    sprawdz(bool(doswiadczenie.POPRAWIA.match(zdanie)), bool(ma), f"poprawia: {zdanie}")
for zdanie, ma in dla(en=(("click this", 1), ("reply to the last message", 1), ("open the new one", 1), ("open Safari", 0), ("turn on dark mode", 0)), es=(("haz clic en esto", 1), ("responde al ultimo mensaje", 1), ("abrelo", 1), ("quiero cerrarla", 1), ("abre safari", 0), ("activa el modo oscuro", 0))):
    sprawdz(bool(nauka.WSKAZUJE.search(zdanie)), bool(ma), f"wskazuje na ekran: {zdanie}")
wstaw = doswiadczenie._wstaw
sprawdz([wstaw(x, ["jazz%20live"]) for x in dla(("Searched for {1}.", "Searched for “{1}”.", "Saved the note: {1}."), ("Busqué {1}.", "Busqué «{1}».", "Nota guardada: {1}."))],
        dla(["Searched for “jazz live”.", "Searched for “jazz live”.", "Saved the note: jazz live."], ["Busqué «jazz live».", "Busqué «jazz live».", "Nota guardada: jazz live."]), "wartość w cudzysłowie właściwym dla języka, jednym")
sprawdz([len({getattr(m, n) for m in (doswiadczenie, nauka) if hasattr(m, n)}) for n in ("OPIS_PAMIECI", "INSTRUKCJA")], [1, 1], "instrukcje są")
JAK = dla("po angielsku", "po hiszpańsku")
sprawdz([JAK in x for x in (doswiadczenie.OPIS_PAMIECI, nauka.INSTRUKCJA, pory.OPIS, czekanie.OPIS)], [True] * 4, "instrukcje mówią, w jakim języku zapisywać to, co przeczyta użytkownik")

m = baza("spis.db")
m.dodaj_fakt(dla("Ann is my sister", "Ana es mi hermana")), m.dodaj_fakt("Szef to Zenon Kowalski")
m.dodaj_droge(dla("New note in Notes", "Nueva nota en Notas"), [dla("text", "texto")], ["skrót cmd+n"], "", "Notes", "", lagodna=True)
KIEDY = time.mktime((2026, 12, 24, 17, 42, 0, 0, 0, -1))
for i, stan in enumerate(("udane", "przerwane (zamknięcie Owlhands)", "nieudane")):
    m.dopisz_dziennik(dla("Open Notes", "Abre Notas"), "", stan, ["otwórz Notes"] if not i else [], "Notes", "", KIEDY + i)
m.wszystkie_sposoby = lambda: [("Edytor|x.com", sposoby.PISANIE, sposoby.SCHOWEK), ("Edytor", "klik zapisz jako", "klik „Plik”")]
dosw = doswiadczenie.Doswiadczenie(None, m)
lista = Path(dosw.spisz())
tekst = lista.read_text("utf-8")
sprawdz(lista.name, dla("What Owlhands remembers.txt", "Lo que recuerda Owlhands.txt"), "nazwa pliku ze spisem")
sprawdz([x for x in dla(("Facts (2). To delete one, say: forget fact", "Ann is my sister", "Szef to Zenon Kowalski", "New note in Notes", "Recent requests", "[Dec 24, 5:42 PM] “Open Notes” -> done (Notes); steps: otwórz Notes", "-> interrupted", "-> failed", "on one of the sites", "typing: clipboard", "klik zapisz jako: klik „Plik”"),
                        ("Datos (2). Para borrar uno, di: olvida", "Ana es mi hermana", "Szef to Zenon Kowalski", "Nueva nota en Notas", "Peticiones recientes", "[24/12, 17:42] «Abre Notas» -> hecho (Notes); pasos: otwórz Notes", "-> interrumpido", "-> fallido", "en uno de los sitios", "escritura: portapapeles", "klik zapisz jako: klik „Plik”")) if x not in tekst], [], "spis pamięci w języku użytkownika")
sprawdz([x for x in ("Fakty", "Drogi", "udane", "przerwane", "Żeby", "polecenia", "pisanie", "schowek", "naukę") if x in tekst], [], "i bez polskich zdań")
stara = m.plik.with_name("Co pamięta Owlhands.txt")
stara.write_text("Szef to Zenon Kowalski")
dosw.wykonaj("zapomnij", {"numer": m.fakty()[-1].numer})
sprawdz((lista.exists(), stara.exists(), len(m.fakty())), (False, False, 1), "po „zapomnij” znika spis, także ten sprzed zmiany języka")


# ---- nazwy na ekranie: mowa w jednym języku, ekran w każdym ----
PRZYCISK, TRESC = "przycisk", ""


def el(nazwa, rola="AXButton", x=100, y=100, w=80, h=24, **k):
    return Element(nazwa, rola, (x, y, w, h), **k)


def wybrany(szukana, *napisy):
    w = nazwy.wybierz([el(n, y=100 + 60 * i) for i, n in enumerate(napisy)], szukana)
    return w.element.nazwa if w.element else None


for szukana, napisy, ma in (
        ("Save", ("Save", "Cancel"), "Save"), ("Save", ("Save As…",), None), ("Save", ("Don’t Save",), None), ("Save", ("Don't Save", "Save"), "Save"), ("Delete", ("Delete All",), None), ("Reply", ("Reply All",), None), ("Changes", ("Discard Changes",), None),
        ("Check", ("Check Out",), None), ("Continue", ("Continue Without Saving",), None), ("Continue", ("Continue Anyway",), None), ("Follow", ("Unfollow",), None), ("Downloads", ("Downloads",), "Downloads"),
        ("Guardar", ("Guardar", "Cancelar"), "Guardar"), ("Guardar", ("Guardar como…",), None), ("Guardar", ("No guardar",), None), ("Eliminar", ("Eliminar todo",), None), ("Responder", ("Responder a todos",), None), ("cambios", ("Descartar cambios",), None),
        ("Continuar", ("Continuar sin guardar",), None), ("Pedido", ("Realizar pedido",), None), ("Enviar", ("Enviar más tarde",), None), ("mensaje", ("Eliminar mensaje",), None), ("mensaje", ("Enviar mensaje",), None), ("Sesión", ("Cerrar sesión",), None),
        ("Configuracion", ("Configuración",), "Configuración"), ("Sesion", ("Sesión",), "Sesión"), ("Más información", ("Mas informacion",), "Mas informacion"), ("Año nuevo", ("Año nuevo",), "Año nuevo"),
        ("Zapisz", ("Zapisz jako…",), None), ("Zapisz", ("Nie zapisuj", "Zapisz"), "Zapisz"), ("Usuń", ("Usuń wszystko",), None), ("Bluetooth", ("Bluetooth",), "Bluetooth")):
    sprawdz(wybrany(szukana, *napisy), ma, f"„{szukana}” na ekranie: {', '.join(napisy)}")
for nazwa, szukana, ma in (("Ann and Tom", "Ann", 0), ("Ana y Luis", "Ana", 0), ("Ania i Tomek", "Ania", 0), ("Ann, 5:42 PM", "Ann", 1), ("Ana (trabajo)", "Ana", 1), ("Budget 2026.xlsx", "Budget 2026", 1), ("Presupuesto.pdf", "presupuesto", 1), ("Invoice 12", "Invoice 13", 0)):
    sprawdz(nazwy.stopien(nazwa, szukana) >= nazwy.PEWNA, bool(ma), f"wiersz „{nazwa}”, szukane „{szukana}”")
for nazwa, szukana, ma in (("Downloads", "download", 1), ("Reminders", "reminder", 1), ("Categories", "category", 1), ("Downloading", "download", 1), ("Boxes", "box", 0), ("Generate", "general", 0), ("Instance", "install", 0), ("Contacts", "contract", 0), ("Archived", "archive", 0),
                           ("Descargas", "descarga", 1), ("Notificaciones", "notificación", 1), ("Privada", "privado", 1), ("Públicas", "público", 1), ("Contactos", "contratos", 0), ("Cuenta", "cuento", 1), ("Anna", "Ann", 0), ("Marcos", "Marco", 0), ("Maria", "Mario", 0), ("Williams", "William", 0)):
    sprawdz(nazwy._koncowka(nazwa, szukana), bool(ma), f"ta sama nazwa z inną końcówką: „{nazwa}”, „{szukana}”")
for napis, szukana, ma in (("Sent", "Sent", 1), ("Saved: 3 failed", "Saved", 0), ("Saved, waiting for upload", "Saved", 0), ("Message sent, 5:42 PM", "Message sent", 0), ("Guardado", "Guardado", 1), ("Guardado: error", "Guardado", 0), ("Guardado, pendiente de enviar", "Guardado", 0), ("No enviado", "Enviado", 0), ("Not sent", "Sent", 0),
                           ("Couldn’t save", "save", 0), ("Zapisano, czeka na wysłanie", "Zapisano", 0), ("Guardado (borrador)", "Guardado", 1), ("Saved (draft)", "Saved", 1)):
    sprawdz(nazwy.dowodzi(napis, szukana), bool(ma), f"„{napis}” potwierdza „{szukana}”")
CZASY = ("2 min ago", "5 hours ago", "hace 3 días", "hace 2 horas", "3 semanas", "17:42", "5:42 PM", "2 min temu")
sprawdz([x for x in CZASY if not nazwy.CZAS.search(x)] + [x for x in ("3 items", "3 artículos", "Quantity 2", "Cantidad 2", "3 sztuki") if nazwy.CZAS.search(x)], [], "co na ekranie zmienia się samo, a co od czegoś")

# ---- pole, plik i czytanie strony ----
POLE = {"wartosc": "Hola.", "rola": "AXTextArea", "kursor": (5, 0)}
sprawdz([fragment.skleiloby_sie(POLE | {"wartosc": w, "kursor": (len(w), 0)}, x) for w, x in (("Hola.", "¿Qué tal?"), ("Hola.", "¡Vale!"), ("dijo «sí»", "Luego"), ("Hello.", "“Hi”"), ("Hola. ", "¿Qué?"), ("Hola", ", bien"))], [True, True, True, True, False, False], "odstęp przed „¿”, „¡” i po „»”")
sprawdz(fragment.znajdz("He said “hello” twice", 'said "hello"') + fragment.znajdz("Dijo «hola» dos veces", "dijo “hola”"), [(3, 15), (0, 11)], "fragment mimo innych cudzysłowów")
sprawdz([bool(czytanie.PLIK.search(x)) for x in ("imagen", "icono", "photo.png", "Imagen de Ana en la playa")], [True, True, True, False], "nazwa bez treści zamiast opisu obrazka")
STRONA = ["Privacy policies", "Facturas pagadas", "Shipping", "Rechnungen", "Faktury"]
sprawdz([[linia for linia in STRONA if czytanie.szukaj([linia], x)] for x in ("policy", "factura", "ship", "rechnung", "fakturę")], [[x] for x in STRONA], "słowo w innej odmianie na stronie")


# ---- pory: umówiona postać, słowa użytkownika i to, co widzi ----
CHWILA = datetime(2026, 12, 23, 12, 0)   # środa
D = datetime


def pora(tekst):
    try:
        p = pory.rozbierz(tekst, CHWILA)
    except pory.ZlaPora:
        return None
    return p.pierwszy, p.dni or (p.co, p.jednostka) * bool(p.co), p.do and p.do.strftime("%d.%m.%Y")


JUTRO, PT, PN, SR17 = D(2026, 12, 24, 8, 0), D(2026, 12, 25, 17, 30), D(2026, 12, 28, 9, 0), D(2026, 12, 23, 17, 0)
CODZIENNIE, ROBOCZE, WEEKEND = pory.KAZDY, pory.ROBOCZE, pory.WEEKEND
for tekst, ma in (("jutro 8:00", (JUTRO, (), None)), ("piątek 17:30", (PT, (), None)), ("co 45 min", (D(2026, 12, 23, 12, 45), (45, "min"), None)), ("w dni robocze 8:00", (JUTRO, ROBOCZE, None)), ("codziennie od jutra 8:00 do 31.12", (JUTRO, CODZIENNIE, "31.12.2026")),
                  ("co drugi piątek 17:30", (PT, (14, "dni"), None)), ("za 10 min", (D(2026, 12, 23, 12, 10), (), None))):
    sprawdz(pora(tekst), ma, f"umówiona postać: {tekst}")
for tekst, ma in dla(
    en=(("tomorrow at 8", (JUTRO, (), None)), ("tomorrow 8:00 AM", (JUTRO, (), None)), ("8 am tomorrow", (JUTRO, (), None)), ("tomorrow morning at 8", (JUTRO, (), None)), ("Friday at 5:30 pm", (PT, (), None)), ("on Friday, 17:30", (PT, (), None)), ("December 25 at 5:30 p.m.", (PT, (), None)),
        ("December 25th, 2026 at 5:30 PM", (PT, (), None)), ("25 Dec 17:30", (PT, (), None)), ("today at 5 pm", (SR17, (), None)), ("tonight at 8", (D(2026, 12, 23, 20, 0), (), None)), ("the day after tomorrow at noon", (D(2026, 12, 25, 12, 0), (), None)), ("half past eight", (D(2026, 12, 24, 8, 30), (), None)),
        ("in 10 minutes", (D(2026, 12, 23, 12, 10), (), None)), ("in half an hour", (D(2026, 12, 23, 12, 30), (), None)), ("in an hour", (D(2026, 12, 23, 13, 0), (), None)), ("in 2 hours and 15 minutes", (D(2026, 12, 23, 14, 15), (), None)),
        ("every day at 8", (JUTRO, CODZIENNIE, None)), ("daily at 8:00", (JUTRO, CODZIENNIE, None)), ("every weekday at 8 am", (JUTRO, ROBOCZE, None)), ("Monday to Friday at 8", (JUTRO, ROBOCZE, None)), ("every Monday at 9", (PN, (0,), None)), ("on Mondays and Wednesdays at 5 PM", (SR17, (0, 2), None)),
        ("every other Friday at 5:30 pm", (PT, (14, "dni"), None)), ("every 45 minutes", (D(2026, 12, 23, 12, 45), (45, "min"), None)), ("every hour", (D(2026, 12, 23, 13, 0), (60, "min"), None)), ("every weekend at 10", (D(2026, 12, 26, 10, 0), WEEKEND, None)), ("on the 10th of every month at 9", (D(2027, 1, 10, 9, 0), (1, "mies"), None)),
        ("every day starting tomorrow at 8 until December 31", (JUTRO, CODZIENNIE, "31.12.2026")), ("every day at 8 until the end of the year", (JUTRO, CODZIENNIE, "31.12.2026")),
        ("tomorrow", None), ("midnight", None), ("12/25 at 9", None), ("next Friday at 5", None), ("soon", None), ("yesterday at 8", None), ("today at 8 am", None), ("tomorrow at 27", None), ("every", None)),
    es=(("mañana a las 8", (JUTRO, (), None)), ("mañana a las 8 de la mañana", (JUTRO, (), None)), ("a las 8 de la mañana", (JUTRO, (), None)), ("mañana por la mañana a las 8", (JUTRO, (), None)), ("el viernes a las 5:30 de la tarde", (PT, (), None)), ("viernes, 17:30", (PT, (), None)),
        ("el 25 de diciembre a las 17:30", (PT, (), None)), ("el 25 de diciembre de 2026 a las 17:30", (PT, (), None)), ("25/12 a las 17:30", (PT, (), None)), ("hoy a las 5 de la tarde", (SR17, (), None)), ("esta noche a las 8", (D(2026, 12, 23, 20, 0), (), None)), ("pasado mañana a mediodía", (D(2026, 12, 25, 12, 0), (), None)),
        ("a las ocho y media", (D(2026, 12, 24, 8, 30), (), None)), ("en 10 minutos", (D(2026, 12, 23, 12, 10), (), None)), ("en media hora", (D(2026, 12, 23, 12, 30), (), None)), ("dentro de una hora", (D(2026, 12, 23, 13, 0), (), None)), ("dentro de 2 horas y 15 minutos", (D(2026, 12, 23, 14, 15), (), None)),
        ("todos los días a las 8", (JUTRO, CODZIENNIE, None)), ("cada día a las 8:00", (JUTRO, CODZIENNIE, None)), ("de lunes a viernes a las 8", (JUTRO, ROBOCZE, None)), ("los días laborables a las 8", (JUTRO, ROBOCZE, None)), ("cada lunes a las 9", (PN, (0,), None)), ("los lunes y miércoles a las 5 de la tarde", (SR17, (0, 2), None)),
        ("cada dos viernes a las 17:30", (PT, (14, "dni"), None)), ("cada 45 minutos", (D(2026, 12, 23, 12, 45), (45, "min"), None)), ("cada hora", (D(2026, 12, 23, 13, 0), (60, "min"), None)), ("los fines de semana a las 10", (D(2026, 12, 26, 10, 0), WEEKEND, None)), ("el 10 de cada mes a las 9", (D(2027, 1, 10, 9, 0), (1, "mies"), None)),
        ("todos los días desde mañana a las 8 hasta el 31 de diciembre", (JUTRO, CODZIENNIE, "31.12.2026")), ("todos los días a las 8 hasta fin de año", (JUTRO, CODZIENNIE, "31.12.2026")),
        ("mañana", None), ("medianoche", None), ("el fin de semana a las 10", None), ("pronto", None), ("ayer a las 8", None), ("hoy a las 8 de la mañana", None), ("mañana a las 27", None), ("cada", None))):
    sprawdz(pora(tekst), ma, f"słowami użytkownika: {tekst}")
for tekst, en, es in (("jutro 8:00", "tomorrow at 8:00 AM", "mañana a las 8:00"), ("13:00", "today at 1:00 PM", "hoy a las 13:00"), ("jutro 1:05", "tomorrow at 1:05 AM", "mañana a la 1:05"), ("jutro 12:00", "tomorrow at 12:00 PM", "mañana a las 12:00"), ("jutro 0:30", "tomorrow at 12:30 AM", "mañana a las 0:30"),
                      ("piątek 17:30", "on Friday, December 25 at 5:30 PM", "el viernes 25 de diciembre a las 17:30"), ("1.12 9:00", "on Wednesday, December 1, 2027 at 9:00 AM", "el miércoles 1 de diciembre de 2027 a las 9:00"),
                      ("codziennie 8:00", "every day at 8:00 AM, starting tomorrow", "todos los días a las 8:00, la primera vez mañana"), ("w dni robocze 8:00", "on weekdays at 8:00 AM, starting tomorrow", "de lunes a viernes a las 8:00, la primera vez mañana"),
                      ("co poniedziałek i sobotę 17:00", "every Monday and Saturday at 5:00 PM, starting on Saturday, December 26", "los lunes y sábados a las 17:00, la primera vez el sábado 26 de diciembre"),
                      ("co 45 min", "every 45 min, starting today at 12:45 PM", "cada 45 min, la primera vez hoy a las 12:45"), ("co godzinę do 18:00", "every hour, starting today at 1:00 PM, ending today at 6:00 PM", "cada hora, la primera vez hoy a las 13:00, la última vez hoy a las 18:00")):
    sprawdz(pory.rozbierz(tekst, CHWILA).slowami(CHWILA), dla(en, es), f"dla użytkownika: {tekst}")
for tekst, en, es in (("co 2 godz", "every 2 hours", "cada 2 horas"), ("co 3 dni 8:00", "every 3 days", "cada 3 días"), ("co tydzień 8:00", "every week", "cada semana"), ("co 2 tyg 8:00", "every 2 weeks", "cada 2 semanas"), ("co miesiąc 10. 9:00", "every month", "cada mes"), ("co rok 8:00", "every year", "cada año"),
                      ("w weekendy 10:00", "on weekends", "los fines de semana"), ("co wtorek 8:00", "every Tuesday", "los martes")):
    sprawdz(pory.rozbierz(tekst, CHWILA).rytm(), dla(en, es), f"rytm: {tekst}")
plan = pory.Lista(KAT / "plan.json", lambda: CHWILA)
raz, stale, robi, zaraz = (plan.dodaj(*x) for x in (("13:00", dla("Take the laundry out", "Saca la ropa")), ("codziennie 8:00", dla("Drink some water", "Bebe agua")), ("jutro 8:00", dla("Mute the sound. Then quit Music", "Silencia el sonido. Luego cierra Música"), True), ("za 30 s", dla("Tea", "El té"))))
sprawdz([r.potwierdzenie(CHWILA) for r in (raz, stale, robi, zaraz)], dla(["I’ll remind you at 1:00 PM.", "I’ll remind you every day at 8:00 AM, starting tomorrow.", "I’ll do it tomorrow at 8:00 AM.", "I’ll remind you in 30 s."],
        ["Te lo recordaré a las 13:00.", "Te lo recordaré todos los días a las 8:00, la primera vez mañana.", "Lo haré mañana a las 8:00.", "Te lo recordaré en 30 s."]), "potwierdzenia")
sprawdz([raz.przypomnienie(CHWILA + timedelta(hours=2)), raz.przypomnienie(CHWILA + timedelta(days=1)), raz.przypomnienie(CHWILA + timedelta(hours=1))],
        dla(["Due at 1:00 PM: Take the laundry out", "Due yesterday at 1:00 PM: Take the laundry out", "Take the laundry out"], ["Estaba previsto a las 13:00: Saca la ropa", "Estaba previsto ayer a las 13:00: Saca la ropa", "Saca la ropa"]), "spóźnione przypomnienie")
sprawdz([raz.kiedy_miala(CHWILA), raz.kiedy_miala(CHWILA + timedelta(days=1)), robi.krotko()], dla(["1:00 PM", "yesterday at 1:00 PM", "Mute the sound."], ["13:00", "ayer a las 13:00", "Silencia el sonido."]), "w notchu")
sprawdz([pory.Rzecz(1, x, raz.pora, raz.termin, CHWILA).krotko() for x in dla(("Call Dr. Smith back", "Be there at 5 p.m. sharp", "Ready? Then go"), ("Llama al Dr. García", "Ve con la Sra. López", "Listo. Luego sal"))],
        dla(["Call Dr. Smith back.", "Be there at 5 p.m. sharp.", "Ready."], ["Llama al Dr. García.", "Ve con la Sra. López.", "Listo."]), "skrót w środku zdania go nie urywa")
sprawdz([pory.potwierdz(x, CHWILA) for x in ([("odwolaj", raz)], [("odwolaj", raz), ("odwolaj", stale), ("odwolaj", robi)], [("odwolaj", raz), ("przypomnij_o", zaraz)])],
        dla(["Canceled: Take the laundry out.", "Canceled 3 things.", "Canceled: Take the laundry out. I’ll remind you in 30 s."], ["Cancelado: Saca la ropa.", "Canceladas 3 cosas.", "Cancelado: Saca la ropa. Te lo recordaré en 30 s."]), "odwołane")
sprawdz(["jutro" in robi.dla_modelu(CHWILA - timedelta(days=1)) or "dziś" in robi.dla_modelu(CHWILA), "środa 23.12.2026" in robi.dla_agenta(CHWILA)], [True, True], "zdania dla modelu zostają po polsku")
sprawdz([r.co for r in pory.Lista(plan.plik, lambda: CHWILA).rzeczy], [r.co for r in (raz, stale, robi, zaraz)], "plan wraca z dysku")

# ---- droga poznana w innym języku ----
import sqlite3  # noqa: E402

stary = KAT / "stary.db"
nowa = pamiec.Baza(stary)
nr = nowa.dodaj_droge("Lista", [], ["klik „Open list”"], "Listo." if J == "es" else "Done.", "Shop", "")
sprawdz(nowa.droga(nr).jezyk, J, "droga pamięta, w jakim języku powstała")
nowa.zamknij()
z_bliska = sqlite3.connect(stary)   # plik sprzed innych języków
z_bliska.execute("alter table drogi drop column jezyk")
z_bliska.commit()
z_bliska.close()
nowa = pamiec.Baza(stary)
sprawdz((nowa.droga(nr).jezyk, nowa.droga(nr).kroki), ("pl", ["klik „Open list”"]), "drogi ze starego pliku są po polsku, a reszta zostaje")
sprawdz((nowa.dodaj_droge("Open the list", [], ["klik „Open list”"], "Opened.", "Shop", ""), nowa.droga(nr).jezyk, nowa.droga(nr).odpowiedz), (nr, J, "Opened."), "poznana drugi raz przechodzi na nowy język")

# ---- czekanie ----
c = czekanie.Czekanie(lambda c: None, okna=lambda: [], przedni=lambda: 0, tytul=lambda pid: "")
c.dodaj(dla("you sign in", "inicies sesión"), "x", 60.0)
sprawdz([(w["nazwa"], w["krok"]) for w in c.w_uchu()], [dla(("Waiting", "until you sign in"), ("Espero", "a que inicies sesión"))], "na co czeka, w uchu notcha")
sprawdz([czekanie.na_sekundy(x) for x in ("3 godz", "3 hours", "3 horas", "30 min", "30 minutos", "90 s", "90 seconds", "2 semanas", "2 weeks", "15", None)], [10800, 10800, 10800, 1800, 1800, 90, 90, czekanie.NAJDLUZEJ_S, czekanie.NAJDLUZEJ_S, 900, czekanie.ZWYKLE_S], "jak długo")
sprawdz([x for x in ("Sign in", "Log in to GitHub", "Log on", "Login", "Enter your password", "Inicia sesión", "Iniciar sesión - Google", "Inicio de sesión", "Contraseña", "Identifícate", "Zaloguj się", "Hasło") if not czekanie.LOGOWANIE.search(x)] +
        [x for x in ("Inbox", "Design inspiration", "Blog in progress", "Bandeja de entrada", "Inicio", "Faktury", "Sesión de fotos") if czekanie.LOGOWANIE.search(x)], [], "tytuł strony logowania w trzech językach")
print("\nBŁĘDY:", "; ".join(BLEDY) if BLEDY else "brak")
sys.exit(bool(BLEDY))
