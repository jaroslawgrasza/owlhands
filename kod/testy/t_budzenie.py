"""Budzenie drzewa dostępności: Electron, CEF (Spotify), CEF, który dopiero wstaje, i zwykły program. Podstawione są tylko wywołania systemu.

Spotify odpowiadał na AXManualAccessibility „nie znam” i Sowa widziała w nim 12 elementów bez jednego przycisku (24.12.2026), więc klikała w obraz.
"""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent.parent))
import drzewo  # noqa: E402
import okna  # noqa: E402

BLEDY = []
NIE_ZNA = -25205
OBUDZI = {"Electron": "AXManualAccessibility", "CEF": "AXEnhancedUserInterface", "CEF wstaje": "AXEnhancedUserInterface", "zwykły": None}


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


class Program:
    def __init__(self, rodzaj):
        self.rodzaj, self.ustawione, self.odczyty, self.drzewo = rodzaj, [], 0, rodzaj == "zwykły"

    def ustaw(self, atrybut):
        zna = {"Electron": {"AXManualAccessibility", "AXEnhancedUserInterface"}}.get(self.rodzaj, {"AXEnhancedUserInterface"})
        if atrybut not in zna:
            return NIE_ZNA
        self.ustawione.append(atrybut)
        if atrybut == OBUDZI[self.rodzaj] and not (self.rodzaj == "CEF wstaje" and self.odczyty < 1):   # zanim powstanie okno, przełącznik nic nie robi
            self.drzewo = True
        return 0


programy = {1: Program("Electron"), 2: Program("CEF"), 3: Program("CEF wstaje"), 4: Program("zwykły")}
drzewo.AX = SimpleNamespace(AXUIElementCreateApplication=lambda pid: programy[pid], AXUIElementSetMessagingTimeout=lambda *a: 0,
                            AXUIElementSetAttributeValue=lambda apl, atrybut, w: apl.ustaw(atrybut), AXUIElementCopyAttributeValue=lambda *a: (0, "AXApplication"))
drzewo.okna_na_ekranie, drzewo.pelny_ekran = lambda: [], lambda pid: False
drzewo._na_cef = lambda pid: programy[pid].rodzaj.startswith("CEF")


def czytaj(apl, pid, okna, przedni=True, pasek=True, limit_s=0):
    """Pasek menu i przyciski okna są zawsze, treść dopiero z obudzonym drzewem."""
    e = [drzewo.Element("File", "AXMenuBarItem"), drzewo.Element("czerwony przycisk zamykania", "AXButton", podrola="AXCloseButton")]
    e += [drzewo.Element("Play", "AXButton"), drzewo.Element("Search", "AXTextField")] if apl.drzewo else []
    apl.odczyty += 1
    return drzewo.Widok(e, pid=pid)


drzewo._czytaj = czytaj
for pid, p in programy.items():
    drzewo.przedni = lambda pid=pid: pid
    ile = [len(drzewo.przod().elementy) for _ in range(3)]
    ma = {"CEF wstaje": [2, 4, 4]}.get(p.rodzaj, [4, 4, 4])
    sprawdz(ile, ma, f"{p.rodzaj}: elementów w trzech odczytach")
sprawdz(programy[4].ustawione, [], "zwykłemu programowi niczego nie włączamy: animowałby okna")
sprawdz(len(programy[2].ustawione), 1, "obudzonego nie budzimy przy każdym odczycie")

# ---- okno programu na CEF: z tym przełącznikiem macOS przesuwa je animacją, więc na czas ustawiania ma być zgaszony ----
stan, zapis = {"AXEnhancedUserInterface": True}, []


def ustaw_atrybut(element, atrybut, wartosc):
    zapis.append((element, atrybut, wartosc if element == "program" else stan["AXEnhancedUserInterface"]))
    if element == "program":
        stan[atrybut] = wartosc
    return 0


okna.AX = SimpleNamespace(AXUIElementSetAttributeValue=ustaw_atrybut, AXValueCreate=lambda typ, w: w, kAXValueCGPointType=1, kAXValueCGSizeType=2)
okna._atrybut = lambda e, nazwa: "program" if nazwa == "AXParent" else stan.get(nazwa)
okna._ramka = lambda w: (0, 0, 800, 600)
okna._ustaw_ramke("okno", (0, 0, 800, 600))
sprawdz([w for e, _, w in zapis if e == "okno"], [False] * 3, "ramka ustawiana przy zgaszonym przełączniku")
sprawdz((zapis[-1], stan["AXEnhancedUserInterface"]), (("program", "AXEnhancedUserInterface", True), True), "a potem włączony z powrotem")
stan["AXEnhancedUserInterface"], zapis[:] = False, []
okna._ustaw_ramke("okno", (0, 0, 800, 600))
sprawdz([z for z in zapis if z[0] == "program"], [], "innym programom niczego nie przełączamy")

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
