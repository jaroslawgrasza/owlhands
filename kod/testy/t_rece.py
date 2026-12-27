"""Klawisze i mysz takie, jakie dostaje program: zdarzenia zamieniamy na prawdziwe NSEvent, ale nic nie idzie do systemu.

Blender (GHOST_SystemCocoa.mm, 5.2.1) nie patrzy na flagi przy klawiszu ani przy kliknięciu. Pamięta modyfikatory z osobnego zdarzenia o ich zmianie,
a z klawisza bierze jeden znak. Bez tego zdarzenia cmd+v wpisywało „v”, a z „import bpy” zostawało „i” (2026-12-23).
"""
import sys
import types
from pathlib import Path

import AppKit
import objc
import Quartz

sys.path.insert(0, str(Path(__file__).parent.parent))
import rece
import tlo

BLEDY = []
CMD, SHIFT = Quartz.kCGEventFlagMaskCommand, Quartz.kCGEventFlagMaskShift
MODY = CMD | SHIFT | Quartz.kCGEventFlagMaskAlternate | Quartz.kCGEventFlagMaskControl


def sprawdz(zrob, ma, opis):
    try:
        jest = zrob()
    except Exception as b:  # noqa: BLE001
        jest = repr(b)
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


class Blender:
    """handleKeyEvent, handleApplicationBecomeActiveEvent i kliknięcia, przepisane z GHOST_SystemCocoa.mm."""

    def __init__(self): self.mody, self.tekst, self.skroty, self.kliki, self.system = 0, "", [], [], 0

    def __call__(self, cg):
        e = AppKit.NSEvent.eventWithCGEvent_(cg)
        typ, flagi = e.type(), e.modifierFlags() & MODY
        if typ == AppKit.NSEventTypeFlagsChanged:
            self.mody = self.system = flagi
        elif typ == AppKit.NSEventTypeKeyDown:
            self.system = flagi
            if self.mody & CMD:   # „no text with command key pressed”
                self.skroty.append(e.keyCode())
            else:
                self.tekst += str(e.characters() or "")[:1]
        elif typ == AppKit.NSEventTypeKeyUp:
            self.system = flagi
        elif typ == AppKit.NSEventTypeLeftMouseDown:
            self.kliki.append(self.mody)

    def na_wierzch(self): self.mody = self.system   # stan z chwili, w której program wychodzi na wierzch


class Tablica:
    """Schowek na niby: prawdziwego testy nie ruszają."""
    def __init__(self): self.wpisy, self.zmian = [], 0
    def pasteboardItems(self): return []
    def changeCount(self): return self.zmian

    def clearContents(self):
        self.wpisy.append(None)
        self.zmian += 1

    def setString_forType_(self, t, typ): self.wpisy.append(t)


tablica = Tablica()
rece.AppKit = types.SimpleNamespace(NSPasteboard=types.SimpleNamespace(generalPasteboard=lambda: tablica), NSPasteboardTypeString="tekst", NSPasteboardItem=AppKit.NSPasteboardItem)


def w_blenderze(co):
    """Nowy Blender, a w nim to, co robią ręce."""
    b = rece._wyslij = Blender()
    co(b)
    return b


# ---- skróty ----
def skrot():
    b = w_blenderze(lambda b: rece.klawisze(["cmd+v"]))
    return b.tekst, b.skroty, b.mody, b.system


def dlugi():
    b = w_blenderze(lambda b: rece.wklej("import bpy\nprint(1)"))
    return b.tekst, b.skroty, tablica.wpisy[:2]


def po_skrocie():
    def co(b):
        rece.klawisze(["cmd+c"])   # w TextEdit
        b.na_wierzch()             # a potem na wierzch wychodzi Blender
        rece.klik(10, 10)
        rece.przeciagnij(10, 10, 50, 10)
    return w_blenderze(co).kliki


sprawdz(skrot, ("", [9], 0, 0), "cmd+v to wklejenie, a nie litera „v”, i Command jest potem puszczony")
sprawdz(dlugi, ("", [9], [None, "import bpy\nprint(1)"]), "długi tekst idzie przez schowek i wkleja się")
def kopia_w_trakcie():
    """Użytkownik kopiuje coś swojego w tej chwili, gdy program czyta schowek."""
    def co(b):
        prawdziwe = rece.klawisze
        rece.klawisze = lambda nazwy: (prawdziwe(nazwy), tablica.clearContents(), tablica.setString_forType_("jego kopia", "tekst"))
        try:
            rece.wklej("tekst od Sowy")
        finally:
            rece.klawisze = prawdziwe
    w_blenderze(co)
    return tablica.wpisy[-1]


sprawdz(kopia_w_trakcie, "jego kopia", "co użytkownik skopiował w trakcie wklejania, to zostaje w schowku")
sprawdz(po_skrocie, [0, 0], "klik i przeciągnięcie po skrócie w innym programie są bez modyfikatorów")

F, D, G = Quartz.kCGEventFlagsChanged, Quartz.kCGEventKeyDown, Quartz.kCGEventKeyUp


def zdarzenia(co, awaria=False):
    lista = []

    def przyjmij(z):
        lista.append((Quartz.CGEventGetType(z), Quartz.CGEventGetIntegerValueField(z, Quartz.kCGKeyboardEventKeycode), Quartz.CGEventGetFlags(z) & MODY))
        if awaria and lista[-1][0] == D:
            raise RuntimeError("awaria w środku skrótu")
    rece._wyslij = przyjmij
    try:
        co()
    except RuntimeError:
        pass
    return lista


sprawdz(lambda: zdarzenia(lambda: rece.klawisze(["cmd+shift+z"])),
        [(F, 55, CMD), (F, 56, CMD | SHIFT), (D, 6, CMD | SHIFT), (G, 6, CMD | SHIFT), (F, 56, CMD), (F, 55, 0)], "kolejność jak na prawdziwej klawiaturze")
sprawdz(lambda: zdarzenia(lambda: rece.klawisze(["return"])), [(D, 36, 0), (G, 36, 0)], "zwykły klawisz nie rusza modyfikatorów")
sprawdz(lambda: zdarzenia(lambda: rece.klawisze(["cmd+v"]), awaria=True)[-1], (F, 55, 0), "awaria w środku skrótu nie zostawia wciśniętego Command")


# ---- mysz z klawiszem ----
def mysz():
    def co(b):
        rece.klik(10, 10, flagi=CMD)
        rece.klik(10, 10)
        rece.przeciagnij(0, 0, 9, 9, flagi=SHIFT)
        rece.przewin_kierunek("down", 2, CMD)
    b = w_blenderze(co)
    return b.kliki, b.mody


sprawdz(mysz, ([CMD, 0, SHIFT], 0), "klik z cmd i ciągnięcie z shift trzymają klawisz tylko na czas ruchu")


# ---- pisanie ----
def znaki(tekst, **k):
    lista = []
    rece._wyslij = lambda z: lista.append(AppKit.NSEvent.eventWithCGEvent_(z)) if Quartz.CGEventGetType(z) == D else None
    rece.pisz(tekst, **k)
    return [(str(e.characters()), e.keyCode()) for e in lista]


TEKST = "Zażółć (gęślą) \"JAŹŃ\" x+=1; # koniec"
sprawdz(lambda: w_blenderze(lambda b: rece.pisz("import bpy", po_znaku=True)).tekst, "import bpy", "program, który bierze jeden znak z klawisza, dostaje cały tekst")
sprawdz(lambda: w_blenderze(lambda b: rece.pisz(TEKST, po_znaku=True)).tekst, TEKST, "polskie litery, znaki i wielkie litery")
sprawdz(lambda: znaki("aB 🦉", po_znaku=True), [("a", 0), ("B", 11), (" ", 49), ("🦉", 0)], "każdy znak ma swój klawisz, a emoji jest całe")
sprawdz(lambda: [z for z, _ in znaki("Dzień dobry, piszę dalej 🦉")], ["Dzień dobry, pis", "zę dalej 🦉"], "zwykłe pole dalej dostaje tekst kawałkami")


# ---- to samo w tle (tlo.py) ----
def w_tle(co):
    b = Blender()
    tlo.wyslij = lambda pid, z: b(objc.objc_object(c_void_p=z))
    co()
    return b.tekst, b.skroty, b.mody


sprawdz(lambda: w_tle(lambda: tlo.klawisze(1, "cmd+v")), ("", [9], 0), "agent w tle: cmd+v wkleja i puszcza Command")
sprawdz(lambda: w_tle(lambda: tlo.pisz(1, "import bpy", po_znaku=True)), ("import bpy", [], 0), "agent w tle: cały tekst")
sprawdz(lambda: w_tle(lambda: tlo.pisz(1, "ab\ncd", miekko=True, po_znaku=True)), ("ab\rcd", [], 0), "agent w tle: shift+Enter puszcza shift")



def z_zapamietanym(co):
    """Program sam pamięta modyfikatory i zastał wciśnięty Command (użytkownik trzymał go, gdy program się budził)."""
    b = Blender()
    tlo.wyslij = lambda pid, z: b(objc.objc_object(c_void_p=z))
    b.mody = CMD
    co()
    return b.tekst, b.skroty, b.mody


sprawdz(lambda: z_zapamietanym(lambda: tlo.pisz(1, "monkey", po_znaku=True)), ("monkey", [], 0), "agent w tle: cudzy Command w pamięci programu nie robi z tekstu skrótów")
sprawdz(lambda: z_zapamietanym(lambda: tlo.klawisze(1, "a")), ("a", [], 0), "agent w tle: zwykły klawisz też nie")

# ---- okno z tyłu: klik w nie macOS zużywa na samo wyciągnięcie go na wierzch, więc film nie wszedł na pełny ekran (22.12.2026) ----
CLAUDE, SAFARI, DOCK = 100, 200, 300


def o(wid, pid, x=0, szer=1000, warstwa=0, nazwa="", alfa=1.0):
    return {"kCGWindowNumber": wid, "kCGWindowOwnerPID": pid, "kCGWindowLayer": warstwa, "kCGWindowAlpha": alfa, "kCGWindowOwnerName": nazwa,
            "kCGWindowBounds": {"X": x, "Y": 0, "Width": szer, "Height": 800}}


def klik_w(x, okna, pod, glowne=(), po=None, wychodzi=True, zwykly=True, dokad=None):
    """Co się stało po kolei. pod: (pid, numer) okna, które widzi tam drzewo dostępności; glowne: numery głównych okien; po: okna po wyciągnięciu;
    dokad: przeciągnięcie zamiast kliku."""
    stan, slad = {"okna": okna, "przod": CLAUDE}, []

    def wysun(okno, pid):
        slad.append(("wychodzi", okno[1]))
        if wychodzi:
            stan.update(przod=pid, okna=po or [w for w in stan["okna"] if w["kCGWindowNumber"] == okno[1]] + [w for w in stan["okna"] if w["kCGWindowNumber"] != okno[1]])
    tlo._lista_okien, tlo.przedni_pid = lambda: stan["okna"], lambda: stan["przod"]
    tlo._okno_pod, tlo._pid_elementu = lambda x, y: pod, lambda okno: okno[0]
    tlo._glowne, tlo._zwykly, tlo._wysun = lambda okno: okno[1] in glowne, lambda pid: zwykly, wysun

    def przyjmij(z):
        if Quartz.CGEventGetType(z) == Quartz.kCGEventLeftMouseDown:
            slad.append("klik")
        elif dokad and Quartz.CGEventGetType(z) == Quartz.kCGEventLeftMouseUp:
            p = Quartz.CGEventGetLocation(z)
            slad.append(f"puszczone nad {tlo._pod_punktem(p.x, p.y)[0]}")
    rece._wyslij = przyjmij
    try:
        rece.przeciagnij(x, 10, dokad, 10) if dokad else rece.klik(x, 10)
    except rece.Zaslonil as b:
        slad.append(str(b)[:24])
    return slad


OBOK = [o(1, CLAUDE, 0, 500), o(2, SAFARI, 500, 500)]
sprawdz(lambda: klik_w(100, OBOK, None), ["klik"], "okno z przodu: klik od razu")
sprawdz(lambda: klik_w(600, OBOK, (SAFARI, 2)), [("wychodzi", 2), "klik"], "okno programu z tyłu najpierw wychodzi na wierzch")
sprawdz(lambda: klik_w(600, [o(9, SAFARI, 0, 1000, warstwa=101), *OBOK], (SAFARI, 2)), ["klik"], "menu samo bierze pierwszy klik")
sprawdz(lambda: klik_w(600, [o(8, DOCK, nazwa="Dock", warstwa=20), *OBOK], (DOCK, None)), ["klik"], "ikona w Docku nad oknem z tyłu: okno zostaje, gdzie było")
sprawdz(lambda: klik_w(600, [o(8, DOCK, nazwa="Dock", warstwa=20), *OBOK], (SAFARI, 2)), [("wychodzi", 2), "klik"], "a przezroczysta reszta Docka nie zasłania")
sprawdz(lambda: klik_w(600, [o(7, DOCK, alfa=0), *OBOK], (SAFARI, 2)), [("wychodzi", 2), "klik"], "okno zupełnie przezroczyste też nie")
sprawdz(lambda: klik_w(600, OBOK, None), ["klik"], "drzewo dostępności milczy: klik jak dotąd")
sprawdz(lambda: klik_w(600, OBOK, (SAFARI, 2), zwykly=False), ["klik"], "okienko procesu bez ikony w Docku: klik od razu")
sprawdz(lambda: klik_w(600, OBOK, (SAFARI, 2), wychodzi=False), [("wychodzi", 2), "klik"], "program nie chce wyjść: klik i tak idzie, tylko chwilę później")
sprawdz(lambda: klik_w(600, OBOK, (SAFARI, 2), po=[o(5, SAFARI, 400, 500), *OBOK]), [("wychodzi", 2), "Zanim kliknęłam, w tym m"], "z oknem wyszło inne i leży na nim: bez kliku")
sprawdz(lambda: klik_w(600, OBOK, (SAFARI, 2), po=[o(1, CLAUDE, 0, 500)]), [("wychodzi", 2), "Zanim kliknęłam, w tym m"], "okno zniknęło w trakcie: bez kliku w pulpit i bez błędu programu")
DWA = [o(1, CLAUDE, 0, 500), o(3, CLAUDE, 500, 500)]
sprawdz(lambda: klik_w(600, DWA, (CLAUDE, 3), glowne=(1,)), [("wychodzi", 3), "klik"], "drugie okno tego samego programu też")
sprawdz(lambda: klik_w(600, DWA, (CLAUDE, 3), glowne=(3,)), ["klik"], "ale nie wtedy, gdy na przedzie jest tylko jego dymek")

# ---- przeciąganie: wyciągnięte okno mogłoby zakryć miejsce, w którym model chce coś upuścić ----
PLIKI = [o(1, CLAUDE, 600, 1000), o(2, SAFARI, 0, 1200)]
sprawdz(lambda: klik_w(300, PLIKI, (SAFARI, 2), dokad=900), ["klik", "puszczone nad 1"], "z okna z tyłu do okna z przodu: nic nie wychodzi na wierzch i nie zakrywa celu")
sprawdz(lambda: klik_w(300, PLIKI, (SAFARI, 2), dokad=400), [("wychodzi", 2), "klik", "puszczone nad 2"], "w jednym oknie z tyłu: najpierw wychodzi ono")

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
