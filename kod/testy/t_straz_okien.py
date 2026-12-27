"""Zmiana układu ekranów nie rusza okien użytkownika. Atrapa: nic nie dotyka Maca."""
import sys
import time
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, str(Path(__file__).parent.parent))
import tlo  # noqa: E402

BLEDY = 0


def sprawdz(co, warunek):
    global BLEDY
    print("ok " if warunek else "ZLE", co)
    BLEDY += not warunek


POL, CALE = (0.0, 33.0, 864.0, 1023.0), (0.0, 33.0, 1728.0, 1023.0)
s = N(ramki={}, przycisk=False, klik=1e9, mysz=(1000, 700), uparte=set(), proby=0)


def ustaw(okno, co, ile):
    s.proby += 1
    if okno not in s.uparte:
        x, y, w, h = s.ramki[okno]
        s.ramki[okno] = (x, y, *ile) if co == "AXSize" else (*ile, w, h)
    return 0


def ramka(wid):
    if wid not in s.ramki:
        raise tlo.BrakOkna("nie ma")
    return s.ramki[wid]


tlo.okna = lambda pid=None: [{"wid": w, "pid": 1} for w in s.ramki]
tlo.ramka_okna, tlo.okno_ax, tlo._punkt_ax = ramka, lambda pid, wid: wid, lambda x, y: (x, y)
tlo.AX = N(AXValueCreate=lambda rodzaj, wartosc: wartosc, kAXValueCGSizeType=0, AXUIElementSetAttributeValue=ustaw)
ekran = N(origin=N(x=0, y=0), size=N(width=1728, height=1117))
tlo.Quartz = N(CGGetOnlineDisplayList=lambda *_: (0, [1, 5], 2), CGDisplayVendorNumber=lambda e: tlo.EKRAN_SOWY if e == 5 else 1552,
               CGDisplayBounds=lambda e: ekran if e == 1 else N(origin=N(x=1728, y=1117), size=N(width=1440, height=900)),
               CGRectContainsPoint=lambda r, p: r.origin.x <= p[0] < r.origin.x + r.size.width and r.origin.y <= p[1] < r.origin.y + r.size.height,
               CGEventSourceButtonState=lambda *_: s.przycisk, CGEventSourceSecondsSinceLastEventType=lambda *_: s.klik,
               CGEventGetLocation=lambda _: N(x=s.mysz[0], y=s.mysz[1]), CGEventCreate=lambda _: None,
               kCGEventSourceStateHIDSystemState=1, kCGMouseButtonLeft=0, kCGEventLeftMouseDown=1)


def zmiana(przed, po, poza=(), **stan):
    """Układ ekranów się zmienia, a system w tym czasie przestawia okna z „przed” na „po”."""
    s.ramki, s.uparte, s.przycisk, s.klik, s.mysz, s.proby = dict(przed), stan.get("uparte", set()), stan.get("przycisk", False), stan.get("klik", 1e9), stan.get("mysz", (1000, 700)), 0
    straz = tlo.PilnujOkien(poza, po_s=0.3)
    with straz:
        time.sleep(0.05)
    s.ramki.update(po)  # reakcja systemu przychodzi już po włączeniu ekranu
    straz.poczekaj()
    return s.ramki


sprawdz("okno, które system powiększył, wraca na swoje miejsce", zmiana({1: POL}, {1: CALE})[1] == POL)
sprawdz("okno, które stoi, zostaje w spokoju", zmiana({1: POL}, {})[1] == POL and s.proby == 0)
sprawdz("okno, które użytkownik właśnie ciągnie, zostaje jemu", zmiana({1: POL}, {1: CALE}, przycisk=True)[1] == CALE)
sprawdz("i takie, które sam powiększył klikiem w pasek", zmiana({1: POL}, {1: CALE}, klik=0.0, mysz=(100, 45))[1] == CALE)
sprawdz("klik gdzie indziej nie wyłącza straży", zmiana({1: POL}, {1: CALE}, klik=0.0, mysz=(1200, 600))[1] == POL)
sprawdz("okien agentów nie rusza", zmiana({1: POL}, {1: CALE}, poza={1})[1] == CALE)
sprawdz("okna na ekranie Sowy też nie", zmiana({1: (1748.0, 1151.0, 900.0, 700.0)}, {1: POL})[1] == POL)
zmiana({1: POL}, {1: CALE}, uparte={1})
sprawdz("z programem, który się upiera, nie walczy bez końca", s.proby == 15)
s.ramki = {1: POL}
with tlo.PilnujOkien(po_s=0.1) as st:
    s.ramki.clear()
st.poczekaj()
sprawdz("zamknięte okno niczego nie psuje", st.odstawione == [])
print("WSZYSTKO DOBRZE" if not BLEDY else f"BŁĘDÓW: {BLEDY}")
sys.exit(BLEDY > 0)
