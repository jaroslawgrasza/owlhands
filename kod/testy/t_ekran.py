"""Ekran Sowy na atrapie systemu: żaden prawdziwy ekran się nie włącza ani nie przestawia."""
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, str(Path(__file__).parent.parent))
import ekran

ekran.ZAMEK = str(Path(tempfile.mkdtemp()) / "zamek")
zle = []


def sprawdz(co, warunek):
    print("ok " if warunek else "ZLE", co)
    if not warunek:
        zle.append(co)


UZYTKOWNIKA = (0.0, 0.0, 1728.0, 1117.0, None, 0)


def proba(przed, po):
    """Włącza monitor na atrapie, w której układ przed i po jest z góry znany."""
    uklady = iter((przed, po))
    ekran._uklad = lambda: next(uklady)
    m = ekran.Monitor()
    ekran.Quartz = N(CGMainDisplayID=lambda: 1, CGDisplayIsOnline=lambda n: m.monitor is not None, CGDisplayVendorNumber=lambda n: 1 if n == 1 else ekran.NASZ,
                     CGDisplayBounds=lambda n: N(origin=N(x=1728.0, y=1117.0), size=N(width=1440.0, height=900.0)))
    m._zbuduj, m._ustaw = lambda: N(displayID=lambda: 7), lambda *_: None
    try:
        return m.wlacz()
    except ekran.BrakEkranu as blad:
        return str(blad)


r = proba({1: UZYTKOWNIKA}, {1: UZYTKOWNIKA, 7: ()})
sprawdz("włącza się obok ekranu użytkownika", r == (1728.0, 1117.0, 1440.0, 900.0))
r = proba({1: UZYTKOWNIKA, 5: ("a",)}, {1: UZYTKOWNIKA, 5: ("b",), 7: ()})
sprawdz("ruch ekranu innego agenta nie przeszkadza", isinstance(r, tuple))
r = proba({1: UZYTKOWNIKA}, {1: (10.0, *UZYTKOWNIKA[1:]), 7: ()})
sprawdz("przestawiony ekran użytkownika: ekran Sowy rezygnuje", isinstance(r, str))

# proces, który trzyma ekran: atrapa zamiast monitora
stan = {"swieci": False}
ekran._uklad = lambda: {7: ()} if stan["swieci"] else {}
ekran.Quartz = N(CGDisplayBounds=lambda n: N(origin=N(x=1.0, y=2.0), size=N(width=3.0, height=4.0)))
prawdziwy = ekran.subprocess.Popen


def udawany(odpowiedz):
    def popen(_, **k):
        stan["swieci"] = True
        p = prawdziwy([sys.executable, "-c", f"import sys; print('{odpowiedz}', flush=True); sys.stdin.read()"], **k)
        czekaj = p.wait
        p.wait = lambda *a: (stan.__setitem__("swieci", False), czekaj(*a))[1]
        return p
    ekran.subprocess.Popen = popen


udawany('{"numer": 7, "ramka": [1, 2, 3, 4]}')
e = ekran.Ekran()
sprawdz("agent dostaje miejsce ekranu", e.wlacz() == (1, 2, 3, 4) and e.numer == 7)
p = e.proces
sprawdz("drugie włączenie to ten sam ekran", e.wlacz() == (1.0, 2.0, 3.0, 4.0) and e.proces is p)
e.wylacz()
sprawdz("wyłączenie kończy proces", p.poll() == 0 and e.proces is None and e.numer == 0)
sprawdz("i da się włączyć jeszcze raz", e.wlacz() == (1, 2, 3, 4))
e.wylacz()
udawany('{"blad": "nie da się"}')
try:
    e.wlacz()
    sprawdz("błąd z procesu dochodzi do agenta", False)
except ekran.BrakEkranu as blad:
    sprawdz("błąd z procesu dochodzi do agenta", str(blad) == "nie da się" and e.proces is None)
ekran.subprocess.Popen = prawdziwy

kolejnosc = []


def agent(nr):
    with ekran._po_kolei():
        kolejnosc.append(("od", nr))
        time.sleep(0.1)
        kolejnosc.append(("do", nr))


watki = [threading.Thread(target=agent, args=(n,)) for n in range(3)]
[w.start() for w in watki]
[w.join() for w in watki]
sprawdz("agenci zmieniają układ po kolei", all(kolejnosc[i][1] == kolejnosc[i + 1][1] for i in (0, 2, 4)))
with ekran._po_kolei():
    try:
        with ekran._po_kolei(0.1):
            sprawdz("czekanie na innego agenta ma koniec", False)
    except ekran.BrakEkranu:
        sprawdz("czekanie na innego agenta ma koniec", True)
print("WSZYSTKO DOBRZE" if not zle else f"ŹLE: {zle}")
sys.exit(bool(zle))
