"""Klawiatura zabrana przez program bez okna i pisanie w edytorze na stronie (przod.py, Pulpit.type).

25 grudnia 2026 o 01:24 Chrome uruchomiony bez okna przez inną sesję wyszedł na przód w środku pracy w Safari. System jest tu podstawiony: klawisze idą do programu
z przodu, a pierwszy klik w okno, które nie jest z przodu, tylko je wyciąga. Tak samo zrobił wtedy prawdziwy Mac (dziennik WindowServer z 01:24:35-37).
"""
import sys
import time
from types import SimpleNamespace as NS

import atrapa
import dostepnosc
import przod
import rece
from atrapa import sowa2

BLEDY = []
SAFARI, CHROME, EDYTOR, FINDER = 10, 90, 20, 30
T = "Dawny port Hanzy i miasto bursztynu"


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


class Mac:
    """Safari z paskiem adresu i slajdem. Chrome nie ma okna."""

    def __init__(self):
        self.przod, self.okna, self.polecenia, self.wiek = SAFARI, [SAFARI, EDYTOR], {CHROME: "/Chrome --headless=new --remote-debugging-port=9333"}, {}
        self.kursor, self.pasek, self.slajd, self.schowek, self.szukane, self.chrome, self.oddane = "pasek", "", "", "", [], [], []
        self.oddaje, self.kradnie_po = True, None
        self.panele = set()
        przod.przedni_pid = lambda: self.przod
        przod.widoczne = lambda: (list(self.okna), {*self.okna, *self.panele})
        przod._apl = lambda pid: NS(localizedName=lambda: {SAFARI: "Safari", CHROME: "Google Chrome", EDYTOR: "TextEdit"}.get(pid, "?"), activationPolicy=lambda: 0, launchDate=lambda: None)
        przod._polecenie = lambda pid, start: self.polecenia.get(pid, "/Program")
        przod.wiek_s = lambda pid: self.wiek.get(pid, 9999)
        przod.wyciagnij = self.wyciagnij
        rece._wyslij = lambda z: None
        rece.klawisze, rece.klik, rece.pisz, rece.wklej = self.klawisze, self.klik, self.pisz, self.wklej
        dostepnosc.fokus = self.fokus

    def wyciagnij(self, pid):
        self.oddane.append(pid)
        if self.oddaje:
            self.przod = pid
        return self.oddaje

    def fokus(self):
        if self.przod == CHROME:
            return {"aplikacja": "Google Chrome", "rola": "", "nazwa": "", "wartosc": None, "www": False}
        # ukryte pole Prezentacji: puste przed pisaniem i po nim, choć na slajdzie tekst jest
        return {"aplikacja": "Safari", "rola": "AXTextArea", "nazwa": "Document content", "wartosc": "", "www": True} if self.kursor == "slajd" else \
            {"aplikacja": "Safari", "rola": "AXTextField", "nazwa": "smart search field", "wartosc": self.pasek, "www": False}

    def _dopisz(self, t):
        setattr(self, self.kursor, getattr(self, self.kursor) + t)

    def klawisze(self, nazwy):
        k = "+".join(nazwy)
        if self.przod == CHROME:
            self.chrome.append(k)
        elif k == "cmd+x":
            self.schowek = getattr(self, self.kursor) or self.schowek
            setattr(self, self.kursor, "")
        elif k == "cmd+v":
            self._dopisz(self.schowek)
        elif k == "return" and self.kursor == "pasek":
            self.szukane.append(self.pasek)
        elif k == "return":
            self._dopisz("\n")

    def klik(self, x, y, **k):
        if self.przod != SAFARI:
            self.przod = SAFARI   # pierwszy klik tylko wyciąga okno, kursor zostaje, gdzie był
        else:
            self.kursor = "slajd"

    def wklej(self, t, **k):
        self.chrome.append(("wklejone", t)) if self.przod == CHROME else self._dopisz(t)

    def pisz(self, t, po_znaku=False, pilnuj=lambda: None, **k):
        self.po_znaku = po_znaku
        for i, (_, znaki) in enumerate(rece.kawalki(t, po_znaku)):
            if i == self.kradnie_po:
                self.przod, self.kradnie_po = CHROME, None
            pilnuj()
            if self.przod == CHROME:
                self.chrome.append(znaki)
            else:
                self._dopisz(znaki[:1] if self.kursor == "slajd" else znaki)   # edytor na stronie bierze z klawisza jeden znak


s = atrapa.zbuduj()
s.arg.na_sucho = False


def pulpit():
    z = sowa2.Zadanie("zrób prezentację", time.time())
    return z, sowa2.Pulpit(s, z, confirm=lambda k: True)


def klawisz(p, t): return p.key(None, NS(text=t, repeat=1))
def klik(p): return p.left_click(None, NS(coordinate=[600, 400], text=None))


def jak_25_grudnia(mac, p):
    """Kolejność z dziennika: tekst stoi w pasku adresu, model go wycina, klika w slajd, wkleja i robi nowy wiersz."""
    mac.pasek = mac.schowek = T
    klawisz(p, "cmd+c")
    mac.przod = CHROME
    for k in ("cmd+a", "cmd+x", "escape"):
        klawisz(p, k)
    klik(p)
    klawisz(p, "cmd+v")
    klawisz(p, "return")
    return mac.szukane, mac.slajd, mac.chrome


# ---- tekst dwa razy w pasku adresu ----
mac, (z, p) = Mac(), pulpit()
PILNUJ, przod.Klawiatura.pilnuj = przod.Klawiatura.pilnuj, lambda self: ""
sprawdz(jak_25_grudnia(mac, p), ([T + T], "", ["cmd+a", "cmd+x", "escape"]), "bez pilnowania wychodzi dokładnie to, co 25 grudnia: podwójny tekst wyszukany w Google")
przod.Klawiatura.pilnuj = PILNUJ
mac, (z, p) = Mac(), pulpit()
sprawdz(jak_25_grudnia(mac, p), ([], T + "\n", []), "z pilnowaniem tekst jest na slajdzie, raz, i nic nie poszło do Google ani do Chrome")
sprawdz(mac.oddane, [SAFARI], "klawiatura wróciła do Safari za pierwszym razem")

# ---- pisanie na slajdzie ----
mac, (z, p) = Mac(), pulpit()
mac.kursor = "slajd"
wynik = p.type(None, NS(text="Weekend nad Motławą: bursztyn, żurawie i morze"))
sprawdz((mac.slajd, mac.po_znaku), ("Weekend nad Motławą: bursztyn, żurawie i morze", True), "na slajdzie jest cały tekst, bez wklejania drugi raz")
sprawdz("Sprawdź na zrzucie" in wynik and "nie mówi" in wynik, True, "model wie, że pole nie mówi, co w nim jest")
mac.kursor, mac.pasek = "pasek", ""
wynik = p.type(None, NS(text="https://slides.new"))
sprawdz((mac.pasek, mac.po_znaku, "zawiera teraz" in wynik), ("https://slides.new", False, True), "pasek adresu nie jest stroną: tekst idzie po staremu, szybko")

# ---- klawiatura zabrana w środku zdania ----
mac, (z, p) = Mac(), pulpit()
mac.kursor, mac.kradnie_po = "slajd", 9
wynik = p.type(None, NS(text="Rano: Złota Brama, ulica Długa"))
sprawdz((mac.slajd, mac.chrome), ("Rano: Złota Brama, ulica Długa", []), "Chrome wychodzi na przód w środku pisania: reszta zdania i tak idzie na slajd")
sprawdz("mogła zginąć litera" in wynik, True, "i model wie, że ma to sprawdzić")

# ---- Enter na końcu tekstu sam zmienia program ----
mac, (z, p) = Mac(), pulpit()
p.type(None, NS(text="Notatki\n"))   # jak w Spotlight
mac.przod = 40   # Notatki działały już bez okna
klawisz(p, "cmd+n")
sprawdz((mac.przod, mac.oddane), (40, []), "program otwarty Enterem zostaje, choć nie ma jeszcze okna")

# ---- nie oddał ----
mac, (z, p) = Mac(), pulpit()
mac.przod, mac.oddaje = CHROME, False
try:
    klawisz(p, "return")
    wynik = "bez błędu"
except sowa2.ToolError as b:
    wynik = str(b)
sprawdz(("Google Chrome" in wynik, mac.chrome, mac.szukane), (True, [], []), "gdy klawiatury nie da się odzyskać, Sowa niczego nie naciska i mówi, dlaczego")


# ---- kto jest intruzem, a kto nie ----
def po(zrob, **stan):
    """Klawiatura po tym, jak Sowa pracowała w Safari i na przód wyszedł inny program. Zwraca, komu ją oddała."""
    mac, k = Mac(), przod.Klawiatura()
    k.pilnuj()
    zrob(k)
    for n, w in stan.items():
        setattr(mac, n, w)
    k.pilnuj()
    return mac.oddane


nic = lambda k: None
sprawdz(po(nic, przod=EDYTOR), [], "przejście do programu z oknem jest w porządku")
sprawdz(po(nic, przod=40), [SAFARI], "program bez okna, który wyszedł sam: klawiatura wraca")
sprawdz(po(przod.Klawiatura.zapomnij, przod=40), [], "program bez okna, który Sowa właśnie otworzyła albo kliknęła, zostaje (potem np. cmd+n)")
sprawdz(po(przod.Klawiatura.zapomnij, przod=CHROME), [SAFARI], "uruchomiony bez okna na zawsze (--headless) nie zostaje nigdy")
sprawdz(po(nic, przod=40, wiek={40: 2}), [], "program, który dopiero startuje, ma czas na okno")
sprawdz(po(nic, przod=40, okna=[EDYTOR]), [], "gdy okno programu Sowy zniknęło (cmd+w, cmd+m, cmd+q), nowy z przodu jest tym właściwym")
sprawdz(po(nic, przod=FINDER, panele={FINDER}), [], "Finder z samym biurkiem i panele w rodzaju Spotlight to nie intruzi")
sprawdz(po(nic, przod=CHROME, okna=[]), [], "gdy nic nie widać, nie ma komu oddać")
mac, k = Mac(), przod.Klawiatura()
mac.okna = []
mac.przod = EDYTOR
k.pilnuj()
mac.okna = [SAFARI]
sprawdz((k.pilnuj(), mac.oddane), ("", []), "po zamknięciu ostatniego dokumentu TextEdit dalej ma klawiaturę: cmd+n ma trafić do niego")

# ---- po czym poznać program bez okna ----
for polecenie, ma in (("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome --headless=new --remote-debugging-port=9334", True),
                      ("/Chrome --headless", True), ("/firefox -headless -P x", True), ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", False),
                      ("/usr/bin/edytor /Users/ja/notatki--headless-x.txt", False)):
    przod._polecenie = lambda pid, start, p=polecenie: p
    sprawdz(przod.bez_okna(5), ma, f"bez okna: {polecenie[-45:]}")

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
