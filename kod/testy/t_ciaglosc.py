"""Ciągłość rozmowy: długa przechodzi w krótszą w wolnej chwili, z notatką, na czym stanęło, i nigdy kosztem użytkownika."""
import asyncio
import sys
import threading
import time

from przebieg import BLEDY, RM, SE, Silnik, s, silnik, sprawdz, sowa2, zadanie
from udawany_ekran import Ekran, el

import ciaglosc  # noqa: E402
import mozg  # noqa: E402

c = s.ciaglosc


class Rozmowa(Silnik):
    """Silnik, który umie pisać powoli, daje się przerwać i liczy długość rozmowy. Zaczyna krótko, a po pierwszej odpowiedzi ma już tyle, ile podano."""

    def __init__(self, *rundy, tokeny=90_000, zwloka=0.0, blad=False):
        super().__init__()
        self.rundy, self.tokeny, self.zwloka, self.blad = list(rundy), tokeny, zwloka, blad
        self.przerwana, self.rozlaczona, self.polaczona = asyncio.Event(), False, False

    async def connect(self): self.polaczona = True
    async def disconnect(self): self.rozlaczona = True
    async def interrupt(self): self.przerwana.set()

    async def receive_response(self):
        self.przerwana.clear()
        if self.blad:
            m = RM()
            m.is_error = True
            yield m
            return
        na_start = min(self.tokeny, 15_000) if len(self.pytania) == 1 else self.tokeny
        yield SE({"type": "message_start", "message": {"usage": {"input_tokens": 5, "cache_read_input_tokens": na_start}}})
        for linia in (self.rundy.pop(0) if self.rundy else "OK").splitlines(keepends=True):
            try:
                await asyncio.wait_for(self.przerwana.wait(), self.zwloka or .001)
                break
            except TimeoutError:
                pass
            yield SE({"type": "content_block_delta", "delta": {"type": "text_delta", "text": linia}})
        yield SE({"type": "content_block_stop"})
        yield SE({"type": "message_delta", "usage": {"output_tokens": 10 + self.tokeny - na_start}})
        yield SE({"type": "message_stop"})
        yield RM()

    def dostala(self, i=-1): return " ".join(b.get("text", "<obraz>") for b in self.pytania[i]) if self.pytania else ""


def ustaw(stara, *nowe):
    """Trwa rozmowa stara, a każda następna to kolejna z nowych."""
    s.mozg.przygotuj().result(5)   # rozruch z poprzedniej próby nie może zabrać pierwszego silnika
    kolejne = [stara, *nowe]
    s.mozg.fabryka = lambda narz: kolejne.pop(0)
    s.mozg.nowa_rozmowa()
    s.dialog.clear()
    s.mowi_do = 0


def powiedz(zdanie, ekran=None):
    ek = ekran or Ekran()
    s.drzewo = ek
    z = s.wykonaj_zadanie(zdanie, time.time())
    z.gotowe.wait(8)
    time.sleep(.05)
    return z


def cicho(): s.rozmowa_kiedy, s.mowi_do = time.time() - 20, 0; s.dialog.clear()  # noqa: E702


# ---- kiedy ----
for tokeny, cisza, od_modelu, ma in ((90_000, 20, 20, True), (90_000, 3, 20, False), (50_000, 20, 20, False), (50_000, 240, 240, True), (50_000, 10, 250, True), (50_000, 240, 400, False), (20_000, 240, 240, False)):
    sprawdz(ciaglosc.pora(tokeny, cisza, od_modelu), ma, f"{tokeny} tokenów, cisza {cisza} s, ostatnie słowo modelu {od_modelu} s temu: {'pora' if ma else 'jeszcze nie'}")

for tokeny, od_modelu, podstawa, pamieta, ma, opis in (
        (50_000, 250, 49_600, 300, False, "świeża rozmowa sama ma 49 600: krótsza już nie będzie, więc jej nie zamienia"),
        (50_000, 3400, 49_600, 3600, False, "także przed końcem godziny"),
        (62_000, 250, 49_600, 3600, False, "urosła, ale silnik pamięta ją godzinę, więc po czterech minutach jeszcze nie pora"),
        (62_000, 3400, 49_600, 3600, True, "tuż przed końcem godziny już tak"),
        (62_000, 3595, 49_600, 3600, False, "po godzinie jest za późno: na notatkę trzeba by ją wysłać od nowa"),
        (62_000, 250, 49_600, 300, True, "gdy silnik pamięta tylko pięć minut, to po czterech"),
        (75_000, 20, 49_600, 3600, True, "długa: przy pierwszej wolnej chwili"),
        (75_000, 20, 74_000, 3600, False, "gdyby świeża miała już 74 000, nie zamieniałaby jej w kółko co osiem sekund")):
    sprawdz(ciaglosc.pora(tokeny, od_modelu, od_modelu, podstawa, pamieta), ma, opis)

# ---- przeprowadzka ----
stara = Rozmowa("= Są trzy faktury.", "Użytkownik przegląda faktury: 11, 12 i 13.\nTrzecia to 13 na 200 zł.")
nowa = Rozmowa("OK", "= Otworzyłam fakturę 13.", tokeny=15_000)
ustaw(stara, nowa)
powiedz("jakie mam faktury")
sprawdz(c.przenies(), False, "zaraz po zdaniu jeszcze nie: rozmowa dopiero trwa")
cicho()
sprawdz((c.przenies(), stara.rozlaczona, s.mozg.tokeny), (True, True, 15_015), "w ciszy przechodzi do nowej, krótkiej")
sprawdz(("nową" in stara.dostala(), len(stara.pytania)), (True, 2), "stara rozmowa zostawiła notatkę")
d = nowa.dostala(0)
sprawdz(("jakie mam faktury" in d, "Trzecia to 13 na 200 zł." in d, "<obraz>" in d), (True, True, False), "nowa zna przebieg sesji i notatkę")
powiedz("otwórz tę trzecią")
sprawdz((len(stara.pytania), len(nowa.pytania), "Przebieg tej sesji" in nowa.dostala(1), "<obraz>" in nowa.dostala(1)), (2, 2, False, True), "następne zdanie idzie już do nowej: ze zrzutem i bez powtarzania przebiegu")
sprawdz([d[2] for d in s.dialog if d[1] == "sowa"][-1:], ["Otworzyłam fakturę 13."], "i dostaje odpowiedź")

# ---- użytkownik odzywa się w trakcie notatki ----
stara = Rozmowa("= Dobrze.", "raz\ndwa\ntrzy\ncztery\npięć\nsześć\n", "= Już robię.", zwloka=.15)
ustaw(stara, Rozmowa())
powiedz("zacznijmy")
cicho()
wynik = []
w = threading.Thread(target=lambda: wynik.append(c.przenies()))
w.start()
time.sleep(.3)
t = time.time()
s.mowi_do = time.time() + 1.5   # słychać głos
z = powiedz("kliknij to drugie")
w.join(5)
sprawdz((wynik, stara.rozlaczona, len(stara.pytania)), ([False], False, 3), "ustępuje: zdanie dostaje stara rozmowa")
sprawdz(time.time() - t < .9, True, f"i prawie na to nie czeka ({time.time() - t:.2f} s)")

# ---- zdanie w trakcie rozgrzewania nowej ----
stara = Rozmowa("= Dobrze.", "Notatka.", "= Zrobione.")
nowa = Rozmowa("OK\nOK\nOK\nOK\nOK\nOK\n", zwloka=.15)
ustaw(stara, nowa)
powiedz("zacznijmy")
cicho()
znane = s.dosw.znane_drogi
wynik.clear()
w = threading.Thread(target=lambda: wynik.append(c.przenies()))
w.start()
time.sleep(.35)
powiedz("kliknij to drugie")
w.join(5)
sprawdz((wynik, nowa.rozlaczona, stara.rozlaczona, len(stara.pytania)), ([False], True, False, 3), "rozmowa poszła dalej, więc nowa odpada")
sprawdz(s.dosw.znane_drogi is znane, True, "a pamięć wie, że stara nie zna nowych dróg")

# ---- kłopoty ----
stara = Rozmowa("= Dobrze.", blad=False)
ustaw(stara, Rozmowa(blad=True))
powiedz("zacznijmy")
cicho()
sprawdz((c.przenies(), stara.rozlaczona), (False, False), "nowa nie wstała: zostaje stara")
stara.rundy = ["klik 5 5\nskrót cmd+q\n"]
ek = s.drzewo = Ekran(el("Coś", x=0, y=0, w=50, h=50))
nowa = Rozmowa("OK", tokeny=15_000)
s.mozg.fabryka = lambda narz: nowa
cicho()
c.przenies()
sprawdz(ek.dziennik, [], "linie akcji w notatce niczego nie robią")

# ---- silnik milknie w trakcie notatki ----
class Milczy(Rozmowa):
    """Na prośbę o notatkę nie odpowiada. reaguje: czy daje się wtedy przerwać."""
    reaguje = True

    async def receive_response(self):
        if len(self.pytania) != 2:
            async for m in super().receive_response():
                yield m
            return
        await self.przerwana.wait()
        if not self.reaguje:
            await asyncio.sleep(60)
        yield RM()


for reaguje in (True, False):
    stara, nowa = Milczy("= Dobrze.", "= Już robię."), Rozmowa("= Zaczynam od nowa.")
    stara.reaguje = reaguje
    ustaw(stara, nowa)
    powiedz("zacznijmy")
    cicho()
    bylo, mozg.MILCZENIE_S, mozg.UCISZ_S, c.nie_wczesniej = mozg.MILCZENIE_S, .3, .4, 0
    wynik = c.przenies()
    mozg.MILCZENIE_S, c.nie_wczesniej = bylo, 0
    powiedz("kliknij to drugie")
    sprawdz((wynik, stara.rozlaczona, len(stara.pytania), len(nowa.pytania)), (False, False, 3, 0) if reaguje else (False, True, 2, 1),
            "brak sieci przy notatce: rozmowa trwa dalej" if reaguje else "a silnik, który nie daje się nawet przerwać, zastępuje nowy")

# ---- w ciszy zamienia raz, a nie w kółko ----
kolejne = [Rozmowa("Notatka.", tokeny=50_000) for _ in range(4)]
stara = Rozmowa("= Dobrze.", "Notatka.", tokeny=90_000)
ustaw(stara, *kolejne)
powiedz("zacznijmy")
wyniki = []
for _ in range(4):
    s.rozmowa_kiedy, s.mowi_do = time.time() - 250, 0
    s.dialog.clear()
    wyniki.append(c.przenies())
sprawdz((wyniki, s.mozg.podstawa, sum(len(r.pytania) for r in kolejne)), ([True, False, False, False], 50_015, 1), "cztery razy po cztery minuty ciszy: jedna zamiana i ani jednego pytania więcej")

# ---- jak długo silnik pamięta rozmowę, mówi sam silnik ----
class Pamieta(Rozmowa):
    zapis = {}

    async def receive_response(self):
        async for m in super().receive_response():
            if getattr(m, "event", {}).get("type") == "message_start":
                m.event["message"]["usage"]["cache_creation"] = self.zapis
            yield m


for zapis, ma in (({"ephemeral_1h_input_tokens": 900, "ephemeral_5m_input_tokens": 0}, 3600), ({"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 900}, 300), ({}, 300)):
    r = Pamieta("= Dobrze.")
    r.zapis = zapis
    ustaw(r)
    s.mozg.pamieta_s = 300
    powiedz("zacznijmy")
    sprawdz(s.mozg.pamieta_s, ma, f"zapis {zapis or 'bez słowa o czasie'}: {ma} s")

# ---- odzywa się po długiej ciszy ----
for od, tokeny, pamieta, ma, opis in ((1200, 62_000, 3600, 0, "po dwudziestu minutach rozmowa trwa dalej, bo silnik ją pamięta"), (3700, 62_000, 3600, 1, "po godzinie urośnięta zaczyna się od streszczenia"),
                                      (3700, 50_000, 3600, 0, "a świeża zostaje: streszczenie nie byłoby krótsze"), (400, 62_000, 300, 1, "pamięć pięciominutowa: po niecałych siedmiu minutach od streszczenia")):
    ustaw(Rozmowa(), Rozmowa())
    s.mozg.przygotuj().result(5)
    s.mozg.swieza, s.mozg.tokeny, s.mozg.podstawa, s.mozg.pamieta_s, s.rozmowa_kiedy = False, tokeny, 49_600, pamieta, time.time() - od
    zwiniete, bylo = [], s.zwin_rozmowe
    s.zwin_rozmowe = lambda: zwiniete.append(1)
    s.rozgrzej_polaczenie()
    s.zwin_rozmowe = bylo
    sprawdz(len(zwiniete), ma, opis)
s.mozg.pamieta_s = 300

# ---- tryb auto po zamianie ----
stara, nowa = Rozmowa("= Dobrze.", "Notatka."), Rozmowa("OK", "= Już.", "= I już.", tokeny=15_000)
ustaw(stara, nowa)
s.dziupla.u.d["auto"] = True
powiedz("zacznijmy")
cicho()
sprawdz((c.przenies(), "tryb auto jest włączony" in stara.dostala(0)), (True, True), "stara rozmowa wie o trybie auto")
powiedz("dalej")
powiedz("i jeszcze to")
sprawdz(["tryb auto jest włączony" in nowa.dostala(i) for i in (1, 2)], [True, False], "nowa dowiaduje się o nim przy pierwszym zdaniu, raz")
s.dziupla.u.d["auto"] = False

# ---- granice i wyłącznik ----
# po długim zadaniu (27.12.2026: 226 tysięcy) nie ucina rozmowy bez notatki, tylko przechodzi do krótszej w pierwszej wolnej chwili
stara, nowa = Rozmowa("= Dema gotowe.", "Zostało ostatnie, dziesiąte.", tokeny=226_000), Rozmowa("OK", "= Robię.", tokeny=15_000)
ustaw(stara, nowa)
c.nie_wczesniej = 0
powiedz("nagraj dema")
sprawdz((stara.rozlaczona, s.mozg.tokeny), (False, 226_015), "długie zadanie się skończyło, a rozmowa trwa dalej")
cicho()
sprawdz((c.przenies(), stara.rozlaczona, "Zostało ostatnie" in nowa.dostala(0)), (True, True, True), "w wolnej chwili przechodzi do krótszej i nie gubi wątku")
sprawdz(s.rozmowa_najwiecej(), 300_000, "z ciągłością rozmowę zwijamy w trakcie pracy dopiero w ostateczności")
s.ciaglosc = None
sprawdz(s.rozmowa_najwiecej(), 120_000, "SOWA_CIAGLOSC=0: jak dotąd")
print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
