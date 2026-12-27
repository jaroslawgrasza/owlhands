"""Szybkie oko (refleks_siec.py, refleks_nauczyciel.py, refleks_widz.py): nauka z niepewnych i postrzępionych ramek, słowa od Claude'a, pamięć nauki.
Prawdziwa mikrosieć na prawdziwym Neural Engine, a zamiast dużego nauczyciela podstawiony, który rozumie tylko wybrane słowa. Potrzebuje środowiska oka."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

KOD = Path(__file__).resolve().parent.parent
OKO = Path(os.environ.get("SOWA_OKO") or Path.home() / "Library/Application Support/Owlhands/oko").expanduser() / "venv/bin/python"
if not os.environ.get("T_OKO"):
    if not OKO.exists():
        print("POMINIĘTE: na tym Macu nie ma środowiska szybkiego oka")
        sys.exit(0)
    os.execve(OKO, [str(OKO), "-P", __file__], {**os.environ, "T_OKO": "1", "PYTHONPATH": str(KOD)})

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import refleks_nauczyciel as rn  # noqa: E402
import refleks_siec as siec  # noqa: E402
import refleks_slad as slad  # noqa: E402
import refleks_widz as widz  # noqa: E402

BLEDY = []
MOWI = []
rn.mow = lambda **d: MOWI.append(d)
WYS, SZER = 256, 320


def ok(nazwa, warunek, info=""):
    print(("PASS " if warunek else "FAIL ") + nazwa + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(nazwa)


def scena(i, zebate=False):
    """Żółte kółko i zielony słup, każde co klatkę gdzie indziej, i ich prawdziwe ramki."""
    o = np.full((WYS, SZER, 3), (60, 40, 30), np.uint8)
    x, y, s = 30 + i * 17 % 60, 60 + i * 37 % 130, 130 + i * 41 % 130
    if zebate:
        for yy in range(40, WYS):
            cv2.line(o, (s + abs(yy % 24 - 12), yy), (s + 39 - abs(yy % 24 - 12), yy), (150, 150, 150), 1)
    else:
        o[40:, s:s + 40] = (60, 180, 70)
    cv2.circle(o, (x, y), 12, (40, 210, 250), -1)
    return o, np.array([[x - 12, y - 12, x + 13, y + 13, .9, 0], [s, 40, s + 40, WYS, .9, 1]], np.float32)


# ---- maska: czego sieć ma się uczyć ----
o, r = scena(0)
r[1, 4] = 0.22
m = siec.maska(o.shape, r, 0.3)
ok("ramka, której nauczyciel nie jest pewny, to „nie wiadomo”, a nie tło", set(np.unique(m)) == {0, 1, siec.NIE_WIEM} and m[200, int(r[1, 0]) + 20] == siec.NIE_WIEM, np.unique(m))
o, r = scena(0, zebate=True)
z, bez = siec.maska(o.shape, r, 0.3, o, [1]), siec.maska(o.shape, r, 0.3, o)
s = int(r[1, 0])
ok("zębaty słup: trójkąty tła w ramce nie są słupem, a jego środek jest", z[100:240, s + 20].min() == 2 == z[100:240, s + 20].max() and (z[100:240, s] == siec.NIE_WIEM).mean() > .5, z[100:130, s])
ok("bez tego sposobu cała ramka jest słupem", (bez[100:240, s:s + 40] == 2).all())
ok("w jednobarwnym otoczeniu rzecz tej samej barwy zostaje cała", siec.jak_tlo(np.full((50, 50, 3), 90, np.uint8), 10, 10, 40, 40) is None)

# ---- ocena ----
a = np.array([[0, 0, 100, 100, 1]], np.float32)
ok("luźna ramka ma gorszą ocenę niż ciasna", rn.zgodnosc(a, a) == 1.0 > rn.zgodnosc(np.array([[0, 0, 160, 100, 1]], np.float32), a) > 0.7, rn.zgodnosc(np.array([[0, 0, 160, 100, 1]], np.float32), a))
ok("gdy nikt nic nie widzi, nie ma czego oceniać, a gdy widzi tylko jedno, jest zero", rn.zgodnosc(a[:0], a[:0]) is None and rn.zgodnosc(a, a[:0]) == 0.0)


class Slowa:
    """Rozumie „ball” i „column”, a „pipe” myli z kółkiem."""
    prawda = {}

    def __init__(self, umie=("ball", "column")):
        self.umie = umie

    def opisz(self, obraz, opisy, prog=0.3):
        r, w = Slowa.prawda[obraz.tobytes()], []
        for i, opis in enumerate(opisy):
            ktora = {"ball": 0, "column": 1, "pipe": 0}.get(opis)
            if ktora is not None and (opis in self.umie or opis == "pipe"):
                w.append([*r[ktora, :4], 0.24 if opis == "column" else 0.6, i])
        return np.array([q for q in w if q[4] > prog], np.float32).reshape(-1, 6)


def nauczyciel(umie=("ball", "column"), co=None):
    n = rn.Nauczyciel("", tempfile.mkdtemp())
    n.slowa, n.rzeczy = Slowa(umie), [rn.Rzecz(k, v) for k, v in (co or {"kulka": "ball", "slup": "pipe"}).items()]
    return n


sceny = [scena(i) for i in range(12)]
Slowa.prawda = {o.tobytes(): r for o, r in sceny}

# ---- słowa od Claude'a ----
n = nauczyciel()
n.klatki = [[o, n.opisz(o)] for o, _ in sceny[:4]]
przed = n.klatki[0][1]
for o, r in sceny[4:6]:
    n.przyjmij(o, 1, np.c_[r[1:2, :5], [[1]]].astype(np.float32), ["tower", "column"])
sl = n.rzeczy[1]
ok("z podanych słów wybiera to, które nauczyciel rozumie, razem z progiem, przy którym je widzi", sl.uczy == "column" and sl.prog < 0.24 and not sl.sam, (sl.uczy, sl.prog, sl.sam, MOWI))
ok("i mówi o tym", any(d["t"] == "slowa" and d["nazwa"] == "slup" and d["oceny"]["column"] == 1.0 for d in MOWI), MOWI)
po = n.klatki[0][1]
ok("dawne klatki opisuje od nowa: słup jest teraz słupem", abs(po[po[:, 5] == 1][0, 0] - sceny[0][1][1, 0]) < 1 and abs(przed[przed[:, 5] == 1][0, 0] - sceny[0][1][1, 0]) > 1, (przed, po))
ok("cichszy wynik przeliczony na próg tej rzeczy jest pewny", len(rn.pewne(po)) == 2, po)
n = nauczyciel(umie=("ball",))
for o, r in sceny[4:6]:
    n.przyjmij(o, 1, np.c_[r[1:2, :5], [[1]]].astype(np.float32), ["tower", "column"])
ok("gdy nie rozumie żadnego, uczy tylko z tego, co zaznaczył Claude", n.rzeczy[1].sam and len(n.klatki) == 2 and all((k[1][:, 5] == 1).sum() == 1 for k in n.klatki), (n.rzeczy[1].sam, n.klatki))

# ---- nauka, pamięć nauki i powrót do lepszej sieci ----
rn.UCZY_S = rn.DOUCZA_S = 5.0
MOWI.clear()
n = nauczyciel(co={"kulka": "ball", "slup": "column"})
n.rzeczy[1].prog = 0.2
n.klatki = [[o, n.opisz(o)] for o, _ in sceny[:8]]
n.ucz_moze()
nauczona = next((d for d in MOWI if d["t"] == "siec"), None)
ok("uczy się z ośmiu klatek", nauczona is not None and nauczona["nazwy"] == ["kulka", "slup"], MOWI)
plik = nauczona["plik"]
dobra = n.ocen(n.siec, [[o, r] for o, r in sceny[8:]], [r for _, r in sceny[8:]])
ok("i widzi obie rzeczy na klatkach, których nie znała", dobra > 0.75, dobra)      # nauka trwa stały czas, więc na zajętym Macu wychodzi trochę słabsza
ok("pamięta, czego się uczyła i jakimi słowami", siec.nauka(plik) == {"nazwy": ["kulka", "slup"], "opisy": {"kulka": ["ball", 0.3], "slup": ["column", 0.2]}, "sam": [], "zebate": []}, siec.nauka(plik))
ok("pliku bez takiej pamięci nie zmyśla", siec.nauka(plik + "-nie-ma") == {})

MOWI.clear()
stara, prawdziwa = n.siec, siec.ucz
siec.ucz = lambda obrazy, maski, ile, *a, **k: (siec.Mikro(ile).to(siec.GPU).eval(), 9.0)
n.trudnych = rn.NA_TRUDNYCH
n.ucz_moze()
siec.ucz = prawdziwa
ok("nauka, która wyszła gorzej, nie zastępuje dobrej sieci", n.siec is not None and abs(n.ocen(n.siec, [[o, r] for o, r in sceny[8:]], [r for _, r in sceny[8:]]) - dobra) < 0.01 and [d["t"] for d in MOWI if d["t"] in ("siec", "gorsza")] == ["gorsza"], MOWI)

n2 = nauczyciel(co={"kulka": "ball", "slup": "pipe"})
n2.rzeczy = []
n2.odbierz({"t": "szukaj", "co": {"kulka": "ball", "slup": "pipe"}, "okno": None, "siec": plik})
ok("zapamiętana sieć wraca razem ze słowami, które Claude wtedy poprawił", n2.siec is not None and n2.rzeczy[1].uczy == "column" and n2.rzeczy[1].prog == 0.2 and n2.rzeczy[1].jak == "mikro", vars(n2.rzeczy[1]))
n2 = nauczyciel()
n2.rzeczy = []
n2.odbierz({"t": "szukaj", "co": {"slup": "pipe", "kulka": "ball"}, "okno": None, "siec": plik})
ok("przy innej kolejności nazw uczy się od nowa, zamiast pomylić słup z kulką", n2.siec is None and [r.uczy for r in n2.rzeczy] == ["pipe", "ball"], [vars(r) for r in n2.rzeczy])

# ---- szybkie oko z zapamiętaną siecią ----
widz.mow = lambda **d: None
w = widz.Widz(tempfile.mkdtemp(), "/nie/ma", -1)
w.pamiec = types.SimpleNamespace(W=SZER, H=WYS)
w.odbierz({"t": "szukaj", "co": {"kulka": "ball", "slup": "pipe"}, "okno": None, "siec": plik})
koniec = time.time() + 20
while w.siec is None and time.time() < koniec:
    if not w.polecenia.empty():
        w.odbierz(w.polecenia.get())
    time.sleep(0.02)
o, r = sceny[9]
jest = w.widac(o) if w.siec is not None else {}
ok("oko widzi od pierwszej klatki i nie myli nazw", len(jest.get("kulka", [])) == 1 == len(jest.get("slup", [])) and abs(jest["kulka"][0][:4] - r[0, :4]).max() < 5 and abs(jest["slup"][0][:4] - r[1, :4]).max() < 5, (jest, r))
t = []
for o, _ in sceny * 5:
    od = time.perf_counter()
    w.siec.widz(o)
    t.append(time.perf_counter() - od)
ok(f"jedna klatka w {np.median(t) * 1000:.1f} ms", np.median(t) < 0.016, np.median(t))


# ---- ślady: numer nie przeskakuje na inną rzecz ----
def mijanka(prog):
    """Prawdziwe ramki z kamery nad ulicą (5,5 s): na prawym skraju jedno auto wyjeżdża, a drugie wjeżdża i z obu widać przez chwilę tylko urwany kawałek. Ile aut przejechało w lewo przez x = 250."""
    stary, slad.WSPOLNE_SLABE = slad.WSPOLNE_SLABE, prog
    d, s, numery = json.loads((KOD / "testy/mijanka.json").read_text()), slad.Slady(), set()
    for i, r in enumerate(d["ramki"]):
        for q in s.krok(i / d["klatek_na_s"], slad.bez_powtorek(np.array(r, float).reshape(-1, 5))):
            if q.skad[0] > 250 >= q.srodek()[0] and 85 < q.srodek()[1] < 245:
                numery.add(q.nr)
    slad.WSPOLNE_SLABE = stary
    return len(numery)


ok("auto, które wjeżdża, gdy inne wyjeżdża, dostaje własny numer", mijanka(slad.WSPOLNE_SLABE) == 2 and mijanka(0.1) == 1, (mijanka(slad.WSPOLNE_SLABE), mijanka(0.1)))
nie_ma = rn.Nauczyciel("", tempfile.mkdtemp())
nie_ma.odbierz({"t": "patrz", "plik": "/nie/ma", "W": 10, "H": 10})
ok("nauczyciel przeżywa obraz, którego już nie ma", nie_ma.pamiec is None and not nie_ma.pracuje())

# ---- oko po awarii ----
import refleks_oko  # noqa: E402

_, budzik = os.pipe()
os.set_blocking(budzik, False)
bystre = refleks_oko.SzybkieOko(tempfile.mkdtemp(), budzik)


def az(co, ile):
    koniec = time.time() + ile
    while time.time() < koniec:
        if not bystre.zdarzenia.empty() and bystre.zdarzenia.get()["t"] == co:
            return True
        time.sleep(0.01)
    return False


wstalo = [bystre.szukaj({"auto": "car"}, [0, 0, 320, 240], None) and az("gotowy", 60)]
for _ in range(3):
    dawne = bystre.p
    dawne.kill()
    wstalo.append(az("padlo", 5) and bystre.szukaj(*bystre.szukane) and bystre.p is not dawne and az("gotowy", 60) and bystre.dziala())
ok("oko zabite w trakcie wstaje od nowa, za każdym razem", all(wstalo) and len(wstalo) == 4, wstalo)
bystre.p.kill()
az("padlo", 5)
# system zamyka wyjście chwilę przed tym, jak uzna proces za skończony: w tej chwili oko nie może jeszcze uchodzić za żywe
bystre.p = wolny = subprocess.Popen([sys.executable, "-c", "import os, time; os.close(1); time.sleep(0.4)"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
threading.Thread(target=bystre._czytaj, args=(wolny,), daemon=True).start()
ok("gdy przychodzi wieść, że oko padło, nie uchodzi już za żywe", az("padlo", 5) and not bystre.dziala())
bystre.zgas()

# ---- nauczyciel po awarii ----
w = widz.Widz(tempfile.mkdtemp(), "", 0)
dane, w.uczen = [], lambda: setattr(w, "uczniow", w.uczniow + 1) or setattr(w, "nauczyciel", True)
w.do_nauczyciela, w.patrzy, widz.mow = lambda **d: dane.append(d), {"t": "patrz", "plik": "p"}, lambda **d: None
w.uczniow, w.opisy, w.okno, w.plik_sieci = 1, {"kulka": "ball"}, [0, 0, 9, 9], "/nauka.pt"
for _ in range(4):
    w.odbierz({"t": "nauczyciel padł"})
ok("nauczyciel, który padł, wraca do tego samego i do zapamiętanej nauki, ale nie w kółko", dane == [{"t": "patrz", "plik": "p"}, {"t": "szukaj", "co": {"kulka": "ball"}, "okno": [0, 0, 9, 9], "siec": "/nauka.pt"}] * 2 and w.nauczyciel is None, dane)

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
