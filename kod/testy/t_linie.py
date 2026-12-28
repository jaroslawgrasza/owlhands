"""Akcje zapisane liniami tekstu i dobór myślenia: rozbiór linii, a potem cała droga przez prawdziwy Mozg z podstawionym silnikiem."""
import asyncio
import os
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ["SOWA_SLUCH_ASTRY"] = "1"   # domyślnie wyłączony, bo wysyła dźwięk do OpenAI
import linie  # noqa: E402
import mozg  # noqa: E402
import wysilek  # noqa: E402

PRAWDZIWY = mozg.Mozg
import atrapa  # noqa: E402  (podmienia mózg na atrapę, tu chcemy prawdziwego)
import narzedzia  # noqa: E402
import skok  # noqa: E402
import skroty  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


# ---- rozbiór linii ----
r = linie.rozbierz
for linia, ma in [
    ("klik 400 48", ("left_click", {"x": 400, "y": 48})), ("klik 400 48 cmd", ("left_click", {"x": 400, "y": 48, "text": "cmd"})),
    ("prawy 1 2", ("right_click", {"x": 1, "y": 2})), ("zaznacz 1 2", ("triple_click", {"x": 1, "y": 2})),
    ("przeciągnij 1 2 3 4", ("left_click_drag", {"x0": 1, "y0": 2, "x": 3, "y": 4})),
    ("przewiń 10 20 dół 5", ("scroll", {"x": 10, "y": 20, "scroll_direction": "down", "scroll_amount": 5})),
    ("pisz Ala ma kota\\nkot ma Alę", ("type", {"text": "Ala ma kota\nkot ma Alę"})), ("skrót Tab x3", ("key", {"text": "Tab", "repeat": 3})),
    ("otwórz „Notatki”", ("otworz_aplikacje", {"nazwa": "Notatki"})),
    ("okno Safari: lewa_polowa, Claude: prawa_polowa", ("uloz_okna", {"aplikacja": "Safari", "uklad": "lewa_polowa", "druga_aplikacja": "Claude", "drugi_uklad": "prawa_polowa"})),
    ("czekaj 1,5", ("wait", {"duration": 1.5})), ("= Zrobione.", ("zakoncz", {"odpowiedz": "Zrobione."})),
    ("Kliknij w menu Plik.", None), ("przewiń 10 20 bokiem 5", None), ("~ otwórz Safari i wejdź na mapy *", None),
]:
    sprawdz(r(linia), ma, f"„{linia}”")

# linia, która miała być akcją, ale jest źle zapisana, nie może wyjść na ekran jako odpowiedź
for linia, ma in [("Klik 400 48", True), ("klik 400, 48", True), ("przewiń 10 20 w dół 5", True), ("skrót cmd + t", True), ("- klik 4 5", True), ("`klik 4 5`", True), ("wpisz „Szukaj” =", True), ("wpisz „Szukaj”: ", True),
                  ("Kliknij w menu Plik.", False), ("Zaznacz 2 pliki i 3 foldery.", False), ("Skrót cmd+t otwiera kartę", False), ("To kosztuje 400 48", False)]:
    sprawdz(linie.nieczytelna(linia), ma, f"nieczytelna akcja „{linia}”?")

# ---- plan i krok ----
sprawdz(r("plan Otwieram panel | zmieniam hasło. | 3. Sprawdzam"), ("plan", {"kroki": ["Otwieram panel", "Zmieniam hasło", "Sprawdzam"]}), "plan rozpada się na etapy")
sprawdz(r("Plan: Szukam | Porównuję"), ("plan", {"kroki": ["Szukam", "Porównuję"]}), "plan z dwukropkiem")
sprawdz((r("krok 2"), r("Krok 3:")), (("krok", {"numer": 2}), ("krok", {"numer": 3})), "początek etapu")
sprawdz((r("plan jest prosty"), r("krok po kroku"), r("krok 2 to zmiana hasła")), (None, None, None), "zwykłe zdania o planie i krokach to nie sterowanie")

# ---- co było na ekranie ----
sprawdz([r(l) for l in ("widziane", "widziane 10", "widziane 10 min", "widziane 10 kolej", "widziane „czas dostawy”", "widziane 99 minut Kasia")],
        [("widziane", d) for d in ({}, {"minut": 10}, {"minut": 10}, {"minut": 10, "slowo": "kolej"}, {"slowo": "czas dostawy"}, {"minut": 99, "slowo": "Kasia"})], "pytanie o to, co było na ekranie")
sprawdz([r(l) for l in ("Widziane pierwszy raz w tym roku.", "widziane z bliska wygląda to zupełnie inaczej", "To, co widziane, zostaje.")], [None] * 3, "zwykłe zdanie z tym słowem to nie akcja")
sprawdz([r(linie.zapisz(*r(l))) == r(l) for l in ("widziane", "widziane 10 kolej")], [True, True], "i da się zapisać z powrotem")

# ---- słuch ----
sprawdz([r("dalej"), r("Dalej."), r("dalej klikam po kolei"), r("odtwarzanie dalej")], [("dalej", {}), ("dalej", {}), None, ("media", {"czego": "odtwarzanie", "co": "dalej"})], "„dalej” pod odpowiedzią: praca idzie w następnej wiadomości")
sprawdz(r("posłuchaj 15 co to za utwór"), ("posluchaj", {"sekundy": 15, "pytanie": "co to za utwór"}), "słuchanie tego, co gra")
sprawdz(r("posłuchaj 300 o czym mówią w filmie"), ("posluchaj", {"sekundy": 60, "pytanie": "o czym mówią w filmie"}), "najwyżej minuta naraz")
sprawdz(r("posłuchaj /tmp/a b.wav | co mówi"), ("posluchaj", {"plik": "/tmp/a b.wav", "pytanie": "co mówi"}), "słuchanie pliku")
sprawdz(r("posłuchaj 30 /Users/ja/Application Support/a.b/nagranie.wav | o której jest spotkanie"), ("posluchaj", {"plik": "/Users/ja/Application Support/a.b/nagranie.wav", "pytanie": "o której jest spotkanie"}), "plik z dopisanymi sekundami to dalej plik, nie głośniki")
sprawdz(r("posłuchaj ~/Desktop/a.mp3 co to za utwór"), ("posluchaj", {"plik": "~/Desktop/a.mp3", "pytanie": "co to za utwór"}), "plik bez kreski przed pytaniem")
sprawdz(r("posłuchaj 15 czy mówią o A/B i C | D"), ("posluchaj", {"sekundy": 15, "pytanie": "czy mówią o A/B i C | D"}), "ukośnik w pytaniu to nie plik")
sprawdz(r("posłuchaj sobie muzyki"), None, "zwykłe zdanie o słuchaniu to nie akcja")
opis = linie.przerob_instrukcje("", ["lewa_polowa"])
sprawdz([s in opis for s in ("posłuchaj", "film", "muzyk", "odgłos")], [True] * 4, "model wie, że może słuchać każdego dźwięku")
linie.SLUCH = False
sprawdz((r("posłuchaj 15 co to za utwór"), "posłuchaj" in linie.przerob_instrukcje("", ["lewa_polowa"]).lower()), (None, False), "wyłącznik SOWA_SLUCH_ASTRY=0 działa")
linie.SLUCH = True

# ---- dobór myślenia ----
for zdanie, ma in [("nowa karta w tym oknie", "medium"), ("Otwórz Spotify", "medium"), ("sprawdź, ile kosztuje najtańszy i który jest lepszy", wysilek.TRUDNY),
                   ("napisz mu, że sprawdzę wszystko, jeśli zdążę, i policzę, ile to kosztuje", "medium")]:
    sprawdz(wysilek.ocen(zdanie), ma, f"myślenie dla „{zdanie}”")

# ---- co wolno, gdy zdanie jeszcze trwa ----
f = lambda t: (skok.aplikacja_z_poczatku(t, skroty.znajdz_aplikacje) or ("",))[0]  # noqa: E731
for zdanie, ma in [("Otwórz Safari i", "Safari"), ("Nie otwieraj Safari i", ""), ("Otwórz Safari", ""), ("Wejdź na stronę, gdz", ""), ("W sumie to ch", ""),
                   ("W Safari widziałem wczoraj", ""), ("W Safari jest otw", "")]:
    sprawdz(f(zdanie), ma, f"wczesne otwarcie przy „{zdanie}”")
sprawdz([skok.lagodna("key", {"text": k}, "") for k in ("cmd+t", "cmd+l", "cmd+w", "cmd+q", "Return", "Delete", "cmd+Return")], [True, True] + [False] * 5, "wczesne skróty")
sprawdz([skok.lagodna("left_click", {"x": 1, "y": 1}, rola) for rola in ("AXTextField", "AXButton", "AXLink", "")], [True, False, False, False], "wczesne kliknięcia: tylko pola")
sprawdz([skok.lagodna(n, {"text": "x"}, "") for n in ("type", "left_click_drag", "right_click")], [False] * 3, "pisanie i przeciąganie zawsze czekają")


# ---- cała droga: Sowa, prawdziwy Mozg, podstawiony silnik ----
SE = type("StreamEvent", (), {"__init__": lambda s, e: setattr(s, "event", e)})
RM = type("ResultMessage", (), {"is_error": False})


class Silnik:
    """Scenariusz to lista rund, runda to lista kawałków tekstu, ("mcp", nazwa, dane), ("pauza", s) albo "|" (nowa wiadomość modelu)."""

    def __init__(self, narz):
        self.narz, self.rundy, self.pytania, self.wysilki = narz, [], [], []
        self._query = types.SimpleNamespace(_send_control_request=self.ster)

    async def ster(self, prosba):
        self.wysilki.append(prosba["settings"]["effortLevel"])
        return {}

    async def connect(self): pass
    async def disconnect(self): pass
    async def interrupt(self): pass
    async def query(self, wiad): self.pytania.append([w async for w in wiad][0]["message"]["content"])

    async def receive_response(self):
        poczatek = {"type": "message_start", "message": {"usage": {}}}
        yield SE(poczatek)
        otwarty, narz = False, []
        for k in self.rundy.pop(0):
            if isinstance(k, str) and k != "|":
                yield SE({"type": "content_block_delta", "delta": {"type": "text_delta", "text": k}})
                otwarty = True
                await asyncio.sleep(0.01)
                continue
            if otwarty:
                yield SE({"type": "content_block_stop"})
                otwarty = False
            if k == "|":
                yield SE({"type": "message_stop"})
                await asyncio.gather(*narz)
                yield SE(poczatek)
            elif k[0] == "pauza":
                await asyncio.sleep(k[1])
            else:
                yield SE({"type": "content_block_start", "content_block": {"type": "tool_use", "name": "mcp__mac__" + k[1]}})
                narz.append(asyncio.ensure_future(self.narz[k[1]](k[2])))
        if otwarty:
            yield SE({"type": "content_block_stop"})
        yield SE({"type": "message_stop"})
        yield RM()


atrapa.sowa2.mozg_mod.Mozg = PRAWDZIWY
atrapa.sowa2.mozg_mod.Mozg._silnik = lambda self, narz: Silnik(narz)
atrapa.sowa2.Pulpit.uspokoj = lambda self, *a, **k: True
s = atrapa.zbuduj()
s.skacze, s.potwierdz, zrobione = False, lambda *a: True, []
silnik = Silnik(s.mozg.narzedzia)
s.mozg.fabryka = lambda n: silnik
s.mozg.nowa_rozmowa()
prawdziwe_zrob = narzedzia.Wykonawca._zrob


def zrob(self, nazwa, dane):
    if nazwa not in narzedzia.NA_EKRANIE and nazwa != "otworz_aplikacje":
        return prawdziwe_zrob(self, nazwa, dane)
    zrobione.append(nazwa)
    self.z.zaczete += 1
    if dane.get("text") == "blad":
        raise narzedzia.ToolError("nie wyszło")
    self.z.udane += 1
    return [narzedzia.tekst("Zrobione.")]


narzedzia.Wykonawca._zrob = zrob


def zadanie(polecenie, *rundy):
    zrobione.clear()
    silnik.rundy, silnik.pytania, silnik.wysilki = list(rundy), [], []
    s.dialog.clear()
    s.przypisy.clear()
    z = s.wykonaj_zadanie(polecenie, time.time())
    if not z.gotowe.wait(8):
        BLEDY.append(f"„{polecenie}” się nie skończyło")
    time.sleep(0.05)
    return [x[2] for x in s.dialog if x[1] == "sowa"], list(zrobione)


def pytanie(i): return silnik.pytania[i][-1]["text"] if i < len(silnik.pytania) else ""


sprawdz(zadanie("nowa karta i coś", ["skr", "ót cmd+t\n", "= Otwo", "rzyłam."], ["OK"]), (["Otworzyłam."], ["key"]), "akcja i odpowiedź z jednej wiadomości")
sprawdz(zadanie("co to jest", ["= To jest mapa."]), (["To jest mapa."], []), "sama odpowiedź")
sprawdz(zadanie("zrób to i to", ["klik 10 20\npisz ala ma kota\nskrót Return\n"], ["= Już."]), (["Już."], ["left_click", "type", "key"]), "trzy linie po kolei")
sprawdz(zadanie("pokaż najwyższy", ["= Najwyższy jest Jan.", ("mcp", "rysuj", {"znaki": [{"rodzaj": "obrys", "x0": 1, "y0": 1, "x1": 90, "y1": 40}]}), "|", "OK"]),
        (["Najwyższy jest Jan."], []), "odpowiedź przed rysowaniem widać od razu")
sprawdz(zadanie("zamknij to", ["skrót cmd+w\n= Zamknęłam."], ["= Nie zamknęło się, karta dalej jest."])[0][-1][:19], "Nie zamknęło się, k", "poprawka po sprawdzeniu zrzutu")

odp, ak = zadanie("wpisz i wyślij to", ["pisz blad\nskrót Return\n= Wysłałam."], ["= Nie udało się."])
sprawdz((odp, ak), (["Nie udało się."], ["type"]), "po nieudanej akcji następne z tej samej wiadomości nie ruszają")
sprawdz("key: BŁĄD: Pominięte" in pytanie(1) and silnik.pytania[1][0]["type"] == "image", True, f"model wie, co pominięto, i widzi zrzut: {pytanie(1)!r}")
sprawdz(silnik.wysilki[-1:], [wysilek.TRUDNY], "po błędzie więcej myślenia")

odp, ak = zadanie("kliknij tam", ["Klik 40 50\npisz ala\n"], ["klik 40 50\n= Kliknęłam."], ["OK"])
sprawdz((odp, ak), (["Kliknęłam."], ["left_click"]), "źle zapisana akcja wraca do modelu, a nie na ekran")

zadanie("nowa karta w tym oknie", ["= Już."])
sprawdz(silnik.wysilki, ["medium"], "proste polecenie wraca na zwykły poziom")
zadanie("sprawdź, ile kosztuje najtańszy i który jest lepszy", ["= Ten."])
sprawdz(silnik.wysilki, [wysilek.TRUDNY], "trudne dostaje więcej")
odp, _ = zadanie("ogarnij to", ["pomyśl"], ["= Zrobione dobrze."])
sprawdz((odp, silnik.wysilki, "Masz czas" in pytanie(1)), (["Zrobione dobrze."], ["medium", wysilek.TRUDNY], True), "model może sam poprosić o czas")

# Suwak „Namysł” na najniższym: długie zadanie dostaje tyle, co trudne przy tym ustawieniu, a nie od razu high (27.12.2026)
s.dziupla.u.d["namysl"] = 0.0
kroki = [["skrót cmd+t\n"]] * 7
zadanie("poklikaj trochę", *kroki, ["= Już."])
sprawdz(silnik.wysilki, ["low", "medium"], "przy najniższym namyśle długie zadanie rośnie o stopień")
zadanie("poklikaj trochę", ["pisz blad\n"], ["skrót cmd+t\n"], ["= Już."], ["OK"])
sprawdz(silnik.wysilki, ["low", "medium"], "jedna nieudana akcja też")
zadanie("poklikaj trochę", ["pisz blad\n"], ["pisz blad\n"], ["skrót cmd+t\n"], ["= Już."], ["OK"])
sprawdz(silnik.wysilki, ["low", "medium", wysilek.TRUDNY], "a dwie w jednym zadaniu to już kłopot: pełny namysł")
zadanie("ogarnij to", ["pomyśl"], ["= Zrobione dobrze."])
sprawdz(silnik.wysilki, ["low", wysilek.TRUDNY], "i model dalej może o niego poprosić")
s.dziupla.u.d["namysl"] = 0.25
zadanie("poklikaj trochę", *kroki, ["= Już."])
sprawdz(silnik.wysilki, ["medium", wysilek.TRUDNY], "przy zwykłym ustawieniu wszystko jak dotąd")

# słuchanie w całej Sowie: nagranie, Astra, sprzątanie
nagrane = []


def nagraj(sekundy, stop):
    p = Path(tempfile.mkdtemp()) / "n.wav"
    p.write_bytes(b"x")
    nagrane.append((sekundy, p))
    return p


s.nagraj_dzwiek = nagraj
s.sluch = types.SimpleNamespace(posluchaj=lambda plik, pytanie, dosc=None: f"{Path(plik).is_file()}: {pytanie}")
odp, _ = zadanie("o czym oni mówią w tym filmie", ["klik 10 20\nposłuchaj 9 o czym mówią"], ["= O podróży na Marsa."])
sprawdz((odp, "Astra usłyszała: True: o czym mówią" in pytanie(1)), (["O podróży na Marsa."], True), f"odpowiedź Astry wraca do modelu: {pytanie(1)!r}")
sprawdz((nagrane[0][0], nagrane[0][1].exists()), (9, False), "po odpowiedzi nagranie znika z dysku")


def nic_nie_gra(sekundy, stop): raise atrapa.sowa2.sluch_mod.BrakSluchu("Na Macu nic teraz nie gra.")


s.nagraj_dzwiek = nic_nie_gra
odp, _ = zadanie("co to za piosenka", ["posłuchaj 9 co to za piosenka"], ["= Nic teraz nie gra."])
sprawdz((odp, "BŁĄD: Na Macu nic teraz nie gra." in pytanie(1)), (["Nic teraz nie gra."], True), "cisza: model wie, że nic nie gra")
moj = Path(tempfile.mkdtemp()) / "moje.wav"
moj.write_bytes(b"x")
zadanie("co jest na tym nagraniu", [f"posłuchaj {moj} | co mówi"], ["= Coś."])
sprawdz(moj.exists(), True, "plik użytkownika zostaje na dysku")

sprawdz([x for x in atrapa.RUCHY if x != "skrót"], [], "test niczego nie dotknął")
print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
__import__("os")._exit(bool(BLEDY))
