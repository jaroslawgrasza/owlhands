"""Ekrany podłączone do Maca: główny, monitory, telewizor przez AirPlay, iPad obok. Jedyne miejsce, które wie, gdzie który leży.

Wszystkie punkty w Sowie są wspólne dla całego układu: (0, 0) to lewy górny róg ekranu głównego, a na ekranie po lewej albo wyżej są ujemne.
Tak samo liczą mysz, drzewo dostępności i lista okien, więc ręce działają na każdym ekranie bez przeliczania. Do jednego ekranu należą tylko
współrzędne od modelu, bo to piksele konkretnego zrzutu (Pulpit.ekran w sowa2.py).

Ekran włącza się i znika w trakcie pracy, dlatego nikt nie trzyma listy dla siebie: każdy pyta wszystkie(), a to ułamek milisekundy.
"""

import json
import subprocess
import sys
import threading
import time
from dataclasses import dataclass

import AppKit
import Quartz

import przod

NASZ = 0x5357  # własny, niewidoczny ekran Sowy (ekran.NASZ): pracują na nim agenci w tle, użytkownik go nie ma


@dataclass(eq=False)
class Monitor:
    numer: int                          # 1 to główny, dalej od lewej do prawej
    id: int                             # numer w macOS
    ramka: tuple                        # x, y, szerokość, wysokość w punktach wspólnych dla całego układu
    nazwa: str = ""
    podlaczony: bool = True
    rozmiar: tuple[int, int] = (0, 0)   # zrzut dla modelu w pikselach; ustawia oko.py
    skala: float = 1.0                  # piksele ekranu na punkt; ustawia oko.py

    def zawiera(self, x: float, y: float) -> bool:
        ex, ey, szer, wys = self.ramka
        return ex <= x < ex + szer and ey <= y < ey + wys

    def na_punkt(self, x: float, y: float) -> tuple[float, float]:
        """Piksele zrzutu na punkty."""
        return self.ramka[0] + x * self.ramka[2] / self.rozmiar[0], self.ramka[1] + y * self.ramka[3] / self.rozmiar[1]

    def na_zrzut(self, x: float, y: float) -> tuple[float, float]:
        """Punkty na piksele zrzutu."""
        return (x - self.ramka[0]) * self.rozmiar[0] / self.ramka[2], (y - self.ramka[1]) * self.rozmiar[1] / self.ramka[3]

    def polozenie(self) -> str:
        """Gdzie stoi względem głównego, bo użytkownik mówi też „ten po prawej”."""
        if self.numer == 1:
            return "główny"
        x, y, szer, wys = self.ramka
        gx, gy, gszer, gwys = wszystkie()[0].ramka
        strona = "na prawo od" if x >= gx + gszer else "na lewo od" if x + szer <= gx else "nad" if y + wys <= gy else "pod"
        return f"{strona} {'ekranem' if strona in ('nad', 'pod') else 'ekranu'} 1"

    def __str__(self):
        return f"{self.numer}" + (f" „{self.nazwa}”" if self.nazwa else "")


# ---- układ ----
_zamek = threading.RLock()
_znane: dict[int, Monitor] = {}     # ten sam ekran to zawsze ten sam obiekt, także po zmianie numeru albo miejsca
_ostatni: tuple = ([], [])          # układ i lista, która z niego powstała


def kolejnosc(ekrany: list[tuple[int, tuple]], glowny: int) -> list[tuple[int, tuple]]:
    return sorted(ekrany, key=lambda e: (e[0] != glowny, e[1][0], e[1][1]))


def uklad() -> list[tuple[int, tuple]]:
    """Numer i ramka każdego ekranu, na którym użytkownik coś widzi. Odbicie innego ekranu pokazuje to samo, więc się nie liczy."""
    glowny = Quartz.CGMainDisplayID()
    _, ekrany, ile = Quartz.CGGetActiveDisplayList(32, None, None)
    wynik = []
    for e in list(ekrany or ())[:ile] or [glowny]:
        if e == glowny or Quartz.CGDisplayVendorNumber(e) != NASZ and not Quartz.CGDisplayMirrorsDisplay(e):
            r = Quartz.CGDisplayBounds(e)
            wynik.append((int(e), (r.origin.x, r.origin.y, r.size.width, r.size.height)))
    return kolejnosc(wynik, glowny)


def wszystkie() -> list[Monitor]:
    """Ekrany podłączone w tej chwili, najpierw główny."""
    global _ostatni
    teraz = uklad()
    with _zamek:
        if teraz != _ostatni[0]:
            for m in _znane.values():
                m.podlaczony = False
            lista = []
            for numer, (e, ramka) in enumerate(teraz, 1):
                m = _znane.setdefault(e, Monitor(numer, e, ramka))
                m.numer, m.ramka, m.podlaczony = numer, ramka, True
                lista.append(m)
            if len(lista) > 1:   # jedynego ekranu nikt nie musi nazywać
                nazwane = nazwy(teraz)
                for m in lista:
                    m.nazwa = nazwane.get(m.id, "")
            _ostatni = teraz, lista
        return list(_ostatni[1])


def numer(n: int) -> Monitor | None:
    return next((m for m in wszystkie() if m.numer == n), None)


# ---- co na którym leży ----
def _odleglosc(m: Monitor, x: float, y: float) -> float:
    ex, ey, szer, wys = m.ramka
    return max(ex - x, 0, x - ex - szer) ** 2 + max(ey - y, 0, y - ey - wys) ** 2


def w_punkcie(x: float, y: float) -> Monitor:
    """Ekran, na którym leży punkt, a gdy leży poza wszystkimi, najbliższy."""
    lista = wszystkie()
    return next((m for m in lista if m.zawiera(x, y)), None) or min(lista, key=lambda m: _odleglosc(m, x, y))


def zawiera(x: float, y: float) -> bool:
    """Czy ten punkt widać na którymś ekranie."""
    return any(m.zawiera(x, y) for m in wszystkie())


def okna(ramka: tuple | None) -> Monitor:
    """Ekran, na którym stoi okno: ten, na którym jest go najwięcej."""
    lista = wszystkie()
    if ramka is None:
        return lista[0]
    x, y, szer, wys = ramka

    def wspolne(m: Monitor) -> float:
        ex, ey, es, ew = m.ramka
        return max(0, min(x + szer, ex + es) - max(x, ex)) * max(0, min(y + wys, ey + ew) - max(y, ey))
    naj = max(lista, key=wspolne)
    return naj if wspolne(naj) > 0 else w_punkcie(x + szer / 2, y + wys / 2)


def z_przodu() -> Monitor:
    """Ekran, na którym stoi okno programu z przodu: tam idzie klawiatura i zwykle o tym mówi użytkownik."""
    lista = wszystkie()
    if len(lista) == 1:
        return lista[0]
    a = przod.aplikacja()
    pid = a.processIdentifier() if a is not None else 0
    opcje = Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements
    for w in Quartz.CGWindowListCopyWindowInfo(opcje, Quartz.kCGNullWindowID) or ():   # od przedniego do tylnego
        g = w["kCGWindowBounds"]
        if w["kCGWindowOwnerPID"] == pid and w["kCGWindowLayer"] == 0 and w.get("kCGWindowAlpha", 1) and min(g["Width"], g["Height"]) >= 40:
            return okna((g["X"], g["Y"], g["Width"], g["Height"]))
    return lista[0]


# ---- to, co wie tylko AppKit: nazwa, miejsce bez paska menu i Docka, osobne biurka ----
def _z_appkit() -> dict:
    ekrany = list(AppKit.NSScreen.screens())
    dol = ekrany[0].frame().size.height if ekrany else 0   # AppKit liczy od dołu ekranu głównego, reszta systemu od góry

    def od_gory(r) -> tuple:
        return r.origin.x, dol - r.origin.y - r.size.height, r.size.width, r.size.height
    return {"osobne": bool(AppKit.NSScreen.screensHaveSeparateSpaces()), "ekrany": {
        int(e.deviceDescription()["NSScreenNumber"]): {"nazwa": str(e.localizedName()), "ramka": od_gory(e.frame()), "wolne": od_gory(e.visibleFrame())} for e in ekrany}}


SWIEZE_S = 3                          # dłużej nie wierzymy, że Dock i pasek menu są tam, gdzie były
_z_boku: tuple = (None, 0.0, {})      # układ, kiedy i odpowiedź świeżego procesu


def _appkit(ekrany: list[tuple[int, tuple]], najstarsze: float = float("inf")) -> dict:
    """Przy jednym ekranie pytamy tutaj. Przy kilku odpowiada świeży proces (ok. 0,2 s), bo Sowa nie jest dla AppKit aplikacją z pętlą zdarzeń:
    nie dowiaduje się o podłączonym ekranie i nie widzi na dodatkowych paska menu, a wtedy okno ustawione dobrze wygląda na ustawione źle (2026-12-23)."""
    global _z_boku

    def zna(co: dict) -> bool:
        return all(e in co["ekrany"] and tuple(co["ekrany"][e]["ramka"]) == tuple(ramka) for e, ramka in ekrany)
    tu = _z_appkit()
    if len(ekrany) == 1 and zna(tu):
        return tu
    with _zamek:
        if _z_boku[0] != ekrany or time.time() - _z_boku[1] > najstarsze:
            try:
                wynik = subprocess.run([sys.executable, __file__], capture_output=True, text=True, timeout=5, check=True)
                obok = json.loads(wynik.stdout)
                obok["ekrany"] = {int(k): v for k, v in obok["ekrany"].items()}
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as blad:
                print(f"  (ekrany: {blad!r})")
                return tu
            if not zna(obok):   # układ właśnie się zmienia
                return obok
            _z_boku = ekrany, time.time(), obok
        return _z_boku[2]


def nazwy(ekrany: list[tuple[int, tuple]]) -> dict[int, str]:
    return {e: v["nazwa"] for e, v in _appkit(ekrany)["ekrany"].items()}


def wolne_miejsce(m: Monitor) -> tuple[float, float, float, float]:
    """Miejsce na okna: ekran bez paska menu i Docka."""
    znane = _appkit([(e.id, e.ramka) for e in wszystkie()], SWIEZE_S)["ekrany"].get(m.id)
    return tuple(znane["wolne"]) if znane else m.ramka


def osobne_biurka() -> bool:
    """Czy każdy ekran ma swoje biurka i swój pasek menu. Wtedy program na pełnym ekranie zajmuje tylko jeden z nich."""
    return _appkit([(e.id, e.ramka) for e in wszystkie()])["osobne"]


if __name__ == "__main__":
    AppKit.NSApplicationLoad()   # bez tego AppKit nie podaje paska menu na dodatkowych ekranach; ikony w Docku ani okna z tego nie ma
    print(json.dumps(_z_appkit()))
