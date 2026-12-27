"""Szybki odczyt ekranu: nazwy, teksty i wartości, razem z uchwytem do każdej rzeczy, także do tej, która leży poza widokiem.

dostepnosc.py pyta o każdą cechę osobno i zna tylko widoczne przyciski. Tu jedno pytanie przynosi wszystkie cechy naraz, z długich
list czytamy same widoczne wiersze, a programy idą równolegle (22.12.2026, siedem programów: 0,16 s zamiast 0,82 s).
To, co poza widokiem, zostaje odłożone i czyta się dopiero, gdy ktoś o to poprosi. Z uchwytem da się nacisnąć przycisk
bez przewijania i bez myszy. Program, który nie oddaje nazw, ratuje tekst odczytany z obrazu.
"""

import os
import re
import threading
import time
import unicodedata
import warnings
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import AppKit
import ApplicationServices as AX
import Quartz
from CoreFoundation import CFRangeMake

import dostepnosc
import monitory
import przod as przod_mod
from dostepnosc import KLIKALNE, PODROLA_PL, PRZEZROCZYSTE, _atrybut, _widoczny, na_gorze, okna_na_ekranie, pelny_ekran

ATRYBUTY = ("AXRole", "AXSubrole", "AXTitle", "AXDescription", "AXValue", "AXPosition", "AXSize", "AXChildren", "AXHelp",
            "AXPlaceholderValue", "AXEnabled", "AXVisibleRows", "AXVisibleChildren")
POLA = {"AXTextField", "AXSearchField", "AXComboBox", "AXTextArea"}
JEDNOWIERSZOWE = POLA - {"AXTextArea"}
PRZELACZNIKI = {"AXCheckBox", "AXSwitch", "AXToggle", "AXRadioButton"}
STANOWE = PRZELACZNIKI | POLA | {"AXPopUpButton", "AXSlider"}   # mają stan albo treść, więc zwykle stoi przy nich osobny napis
PRZYCISKI = KLIKALNE | STANOWE | {"AXMenuItem", "AXIncrementor", "AXColorWell", "AXDateTimeArea"}
NA_LISCIE = KLIKALNE | {"AXTextArea", "AXSwitch", "AXMenuItem", "AXSlider"}
TEKST = {"AXStaticText", "AXHeading"}
NAZWANE = {"AXImage", "AXCell", "AXRow", "AXGroup"}             # bywa, że tylko one niosą nazwę (kafelek, ikona)
LISTY = {"AXTable", "AXOutline", "AXList", "AXBrowser", "AXGrid"}
WIERSZE = {"AXRow", "AXCell", "AXOutlineRow"}
OKIENKA = {"AXSheet", "AXPopover", "AXDrawer"}
OKIENKA_WWW = {"AXApplicationDialog", "AXApplicationAlertDialog", "AXDialog", "AXSystemDialog"}
POMIJANE = PRZEZROCZYSTE - {"Dock"}
GLEBOKOSC, WEZLY = 70, 6000
CALY_EKRAN = (-1e6, -1e6, 1e6, 1e6)
WIDOK_S, RESZTA_S, MENU_S = 0.7, 0.9, 3.0   # najdłużej tyle trwa odczyt widoku, odczyt reszty i odczyt całego menu
NIE_ODPOWIADA, MILCZY_S = -25204, 5   # program zajęty albo zawieszony: każde pytanie do niego trwa wtedy pół sekundy, więc w tle dajemy mu spokój
NIE_ZNA = -25205                      # program nie ma takiego atrybutu
PRZYCISKI_OKNA = {"AXCloseButton", "AXMinimizeButton", "AXZoomButton", "AXFullScreenButton"}
_AXVALUE = getattr(AX, "AXValueRef", ())


@dataclass(eq=False)
class Element:
    nazwa: str
    rola: str
    ramka: tuple | None = None        # x, y, szerokość, wysokość w punktach ekranu
    wartosc: object = None
    inne: tuple = ()                  # nazwy zapasowe: podpowiedź w pustym polu, napis obok
    podrola: str = ""
    warstwa: int = 1                  # 3 otwarte menu, 2 okienko, 1 okno z fokusem, 0 inne okno programu, -1 inny program
    widoczny: bool = True
    aktywny: bool = True
    w_wierszu: tuple | bool = False   # ścieżka wiersza listy, w którym leży
    rodzic: "Element | None" = None   # przycisk albo link, w którym to leży
    sciezka: tuple = ()               # miejsce w drzewie: wspólny początek znaczy ten sam wiersz albo karta
    aplikacja: str = ""
    pid: int = 0
    el: object = None
    cudzy: bool = False               # z okna zwykłego programu, który nie jest z przodu
    pod_okienkiem: bool = False       # poza widokiem, a na wierzchu jest okienko: bez myszy tego nie naciskamy
    obok: tuple | None = None         # napisy i przyciski z tego wiersza listy, gdy element został wybrany (po_nazwie.py); None: nazwa wystarcza

    @property
    def srodek(self) -> tuple[float, float]:
        x, y, w, h = self.ramka
        return x + w / 2, y + h / 2

    def __str__(self):
        return self.nazwa or next(iter(self.inne), "") or str(self.wartosc or "")


@dataclass
class Widok:
    elementy: list[Element]
    odlozone: list = field(default_factory=list)   # poddrzewa poza widokiem, jeszcze nieprzeczytane
    laduje: bool = False
    strona: str = ""
    adres: str = ""                                # cały adres tej strony
    aplikacja: str = ""
    pid: int = 0
    okna: list = field(default_factory=list)
    fokus: object = None                           # element z fokusem klawiatury: jego zmiana to też skutek akcji
    niepelny: bool = False                         # odczyt urwany limitem: czegoś, co widać, może tu nie być
    milczy: bool = False                           # program nie odpowiada


@dataclass
class Pozycja:
    """Pozycja zamkniętego menu."""
    sciezka: tuple
    skrot: str
    aktywny: bool
    el: object = None


class Milczy(Exception):
    """Program przestał odpowiadać w trakcie odczytu."""


# ---- jedno pytanie o jeden element ----
def paczka(el, atrybuty=ATRYBUTY) -> list | None:
    blad, w = AX.AXUIElementCopyMultipleAttributeValues(el, atrybuty, 0, None)
    if blad == NIE_ODPOWIADA:
        raise Milczy
    if blad != 0 or w is None:
        return None
    return [None if isinstance(v, _AXVALUE) and AX.AXValueGetType(v) == AX.kAXValueAXErrorType else v for v in w]


def ramka_z(poz, roz) -> tuple | None:
    if poz is None or roz is None:
        return None
    ok1, p = AX.AXValueGetValue(poz, AX.kAXValueCGPointType, None)
    ok2, r = AX.AXValueGetValue(roz, AX.kAXValueCGSizeType, None)
    return (p.x, p.y, r.width, r.height) if ok1 and ok2 else None


def _tekst(v, ile: int = 300) -> str:
    if not isinstance(v, str):
        return ""
    t = v if len(v) <= 2 * ile else v[:ile] + " " + v[-ile:]   # długi dokument: liczy się początek i to, co dopisano na końcu
    return " ".join(str(t).split())


def _wspolny(a, b) -> tuple | None:
    """Część wspólna dwóch prostokątów (x0, y0, x1, y1); None, gdy się nie stykają."""
    k = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return k if k[0] < k[2] and k[1] < k[3] else None


def _rogi(r) -> tuple:
    return r[0], r[1], r[0] + r[2], r[1] + r[3]


# ---- obchód drzewa ----
def _obejdz(stos: list, w: Widok, koniec: float, cale: bool):
    """stos: (element, głębokość, widoczny kadr, warstwa, ścieżka, rodzic, wiersz listy). cale: czytamy też to, co poza kadrem."""
    wezly = 0
    while stos:
        if wezly >= WEZLY or time.time() > koniec:
            w.odlozone += reversed(stos)
            w.niepelny = True
            return
        el, g, kadr, warstwa, sciezka, rodzic, wiersz = stos.pop()
        wezly += 1
        try:
            p = paczka(el)
        except Milczy:
            w.niepelny = w.milczy = True
            return
        if p is None:
            continue
        rola, podrola, tytul, opis, wartosc, poz, roz, dzieci, pomoc, podpowiedz, aktywny, wiersze, widoczne = p
        if podrola in ("AXSwitch", "AXToggle"):
            rola = "AXSwitch"   # przełącznik bywa w drzewie zwykłym przyciskiem
        ramka = ramka_z(poz, roz)
        ma_ramke = ramka is not None and ramka[2] > 0 and ramka[3] > 0
        if rola == "AXMenu" and not ma_ramke:
            continue   # zamknięte
        wspolny = _wspolny(kadr, _rogi(ramka)) if ma_ramke else kadr
        if wspolny is None and not cale:
            w.odlozone.append((el, g, kadr, warstwa, sciezka, rodzic, wiersz))
            continue
        if warstwa >= 0:
            warstwa = 3 if rola == "AXMenu" else max(warstwa, 2) if rola in OKIENKA or podrola in OKIENKA_WWW and rola != "AXWindow" else warstwa
        wiersz = wiersz or (sciezka if rola in WIERSZE else False)
        e = _element(el, rola, podrola or "", tytul, opis, wartosc, ramka, pomoc, podpowiedz, aktywny, warstwa, sciezka, rodzic, wiersz, kadr, w)
        if e is not None and (e.nazwa or e.inne or e.rola in STANOWE):
            w.elementy.append(e)
        if rola == "AXWebArea" and len(sciezka) and not w.strona:
            w.adres = str(_atrybut(el, "AXURL") or "")
            w.strona = _domena(w.adres)
            w.laduje = w.laduje or _atrybut(el, "AXLoaded") is False or _atrybut(el, "AXLoaded") == 0
        if g >= GLEBOKOSC or rola == "AXMenuBarItem" and not _atrybut(el, "AXSelected"):
            continue
        if rola in ("AXScrollArea", "AXWindow", "AXMenu") and wspolny is not None:
            kadr = wspolny
        if rola in LISTY and not cale and (widac := wiersze or widoczne):
            if len(widac) < len(dzieci or ()):
                w.odlozone.append((el, g, kadr, warstwa, sciezka, rodzic, wiersz))
            dzieci = widac
        nad = e if rola in PRZYCISKI else rodzic
        stos += [(d, g + 1, kadr, warstwa, (*sciezka, i), nad, wiersz) for i, d in reversed(list(enumerate(dzieci or ())))]


def _element(el, rola, podrola, tytul, opis, wartosc, ramka, pomoc, podpowiedz, aktywny, warstwa, sciezka, rodzic, wiersz, kadr, w: Widok) -> Element | None:
    if rola in TEKST:
        nazwa = _tekst(wartosc) or _tekst(tytul) or _tekst(opis)
        wartosc = None
    elif rola in PRZYCISKI or rola in NAZWANE:
        nazwa = _tekst(tytul) or _tekst(opis)
        if not nazwa and rola in PRZYCISKI:
            nazwa = PODROLA_PL.get(podrola, "") or (_tekst(pomoc) if rola not in POLA else "")
    else:
        return None
    if podrola == "AXSecureTextField":
        wartosc = None
    elif isinstance(wartosc, str):
        wartosc = _tekst(wartosc, 2000)
    inne = ()
    if rola in POLA or rola in STANOWE and not nazwa:
        etykieta = "" if nazwa else _etykieta(el)
        inne = tuple(dict.fromkeys(n for n in (etykieta, _tekst(opis), _tekst(podpowiedz)) if n and n != nazwa))
    widoczny = False
    if ramka is not None and ramka[2] >= 4 and ramka[3] >= 4:
        x, y = ramka[0] + ramka[2] / 2, ramka[1] + ramka[3] / 2
        widoczny = kadr[0] <= x < kadr[2] and kadr[1] <= y < kadr[3] and (rola == "AXMenuBarItem" or warstwa == 3 or _widoczny(w.pid, x, y, w.okna))
    return Element(nazwa, rola, ramka, wartosc, inne, podrola, warstwa, widoczny, aktywny is None or bool(aktywny), wiersz, rodzic, sciezka, w.aplikacja, w.pid, el)


def _etykieta(el) -> str:
    """Napis, który program sam wskazuje jako podpis tego pola."""
    napis = _atrybut(el, "AXTitleUIElement")
    return "" if napis is None else _tekst(_atrybut(napis, "AXValue")) or _tekst(_atrybut(napis, "AXTitle"))


def _domena(adres) -> str:
    adres = str(adres or "")
    if "://" not in adres:
        return ""
    host = adres.split("://", 1)[1].split("/", 1)[0].split("@")[-1].split(":")[0].lower()
    return host.removeprefix("www.")


def _czytaj(apl, pid: int, okna: list, przedni: bool = True, pasek: bool = True, limit_s: float = WIDOK_S) -> Widok:
    w = Widok([], aplikacja=str(_atrybut(apl, "AXTitle") or ""), pid=pid, okna=okna)
    z_fokusem = _atrybut(apl, "AXFocusedWindow") if przedni else None
    w.fokus = _atrybut(apl, "AXFocusedUIElement") if przedni else None
    korzenie = [(o, 1 if o == z_fokusem or z_fokusem is None and i == 0 else 0) for i, o in enumerate(_atrybut(apl, "AXWindows") or ())
                if not _atrybut(o, "AXMinimized")]
    korzenie.sort(key=lambda k: -k[1])
    if w.aplikacja == "Dock":
        korzenie = [(o, 0) for o in _atrybut(apl, "AXChildren") or ()]
    if przedni and pasek and (belka := _atrybut(apl, "AXMenuBar")) is not None:
        korzenie.append((belka, 1))
    stos = [(o, 0, CALY_EKRAN, warstwa if przedni else -1, (i,), None, False) for i, (o, warstwa) in enumerate(korzenie)]
    _obejdz(stos[::-1], w, time.time() + limit_s, cale=False)
    return w


# ---- cały ekran ----
_obudzone: set[int] = set()
_milczace: dict[int, float] = {}   # pid -> do kiedy go nie pytamy


def _na_cef(pid: int) -> bool:
    a = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    return a is not None and a.bundleURL() is not None and os.path.isdir(f"{a.bundleURL().path()}/Contents/Frameworks/Chromium Embedded Framework.framework")


def _aplikacja(pid: int):
    apl = AX.AXUIElementCreateApplication(pid)
    AX.AXUIElementSetMessagingTimeout(apl, 0.5)
    if pid not in _obudzone:
        blad = AX.AXUIElementSetAttributeValue(apl, "AXManualAccessibility", True)   # Electron pokazuje wtedy swoje drzewo
        if blad == NIE_ZNA and _na_cef(pid):   # Spotify i inne na CEF: bez tego okno to kilkanaście grup bez nazw. Zwykłym programom tego nie włączamy, bo wtedy animują okna
            blad = AX.AXUIElementSetAttributeValue(apl, "AXEnhancedUserInterface", True)
        if blad != NIE_ODPOWIADA:
            _obudzone.add(pid)
    return apl


def _uspij_puste(w: Widok):
    """Przełącznik ustawiony, zanim program miał okno, przepada. Dopóki w oknie nie ma nic poza jego przyciskami, ustawiamy go przy każdym odczycie od nowa."""
    if not any(e.rola != "AXMenuBarItem" and e.podrola not in PRZYCISKI_OKNA for e in w.elementy):
        _obudzone.discard(w.pid)


def _odpowiada(apl) -> bool:
    """Jedno krótkie pytanie na początek: zawieszonego programu nie pytamy o resztę."""
    return AX.AXUIElementCopyAttributeValue(apl, "AXRole", None)[0] != NIE_ODPOWIADA


def przedni() -> int:
    a = przod_mod.aplikacja()
    return int(a.processIdentifier()) if a is not None else 0


def przod(limit_s: float = WIDOK_S) -> Widok:
    """Program na wierzchu: to, co widać."""
    pid = przedni()
    apl, okna = _aplikacja(pid), okna_na_ekranie()
    if not _odpowiada(apl):
        return Widok([], pid=pid, okna=okna, niepelny=True, milczy=True)
    w = _czytaj(apl, pid, okna, przedni=True, pasek=not pelny_ekran(pid), limit_s=limit_s)
    _uspij_puste(w)
    return w


def _gdzie(el) -> tuple | None:
    return ramka_z(_atrybut(el, "AXPosition"), _atrybut(el, "AXSize"))


def do_przewijania(limit_s: float = .25) -> tuple[float, float, float, float]:
    """Ramka tego, co w oknie z przodu ma najwięcej miejsca i umie się przewijać: strony, rozmowy, listy. Gdy program nie mówi: całe okno."""
    okno, koniec = _atrybut(_aplikacja(przedni()), "AXFocusedWindow"), time.time() + limit_s
    calosc = _gdzie(okno) if okno is not None else None
    if calosc is None:
        return tuple(monitory.z_przodu().ramka)
    najwieksze, stos = None, [okno]
    while stos and time.time() < koniec:
        el = stos.pop(0)
        if _atrybut(el, "AXRole") in ("AXWebArea", "AXScrollArea") and (r := _gdzie(el)) and (w := _wspolny(_rogi(calosc), _rogi(r))):
            miejsce = w[0], w[1], w[2] - w[0], w[3] - w[1]
            if najwieksze is None or miejsce[2] * miejsce[3] > najwieksze[2] * najwieksze[3]:
                najwieksze = miejsce
            continue   # w środku są już tylko mniejsze
        stos += list(_atrybut(el, "AXChildren") or ())[:40]
    return najwieksze or calosc


def program() -> str:
    """Nazwa programu na wierzchu, ta sama co Widok.aplikacja."""
    return str(_atrybut(_aplikacja(przedni()), "AXTitle") or "")


def _zwykly(pid: int) -> bool:
    """Czy to program z własną ikoną w Docku, a nie część systemu: pytanie o zgodę, Dock, pasek menu."""
    a = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    return a is not None and a.activationPolicy() == 0


def _czytaj_inny(pid: int, okna: list, limit_s: float) -> Widok:
    """Program z tyłu. Gdy nie odpowiada, przez chwilę go pomijamy: jego cisza nie może zatrzymywać pracy w innym."""
    if _milczace.get(pid, 0) > time.time():
        return Widok([], pid=pid, okna=okna)
    apl = _aplikacja(pid)
    w = _czytaj(apl, pid, okna, przedni=False, limit_s=limit_s) if _odpowiada(apl) else Widok([], pid=pid, okna=okna, milczy=True)
    if w.milczy:
        _milczace[pid] = time.time() + MILCZY_S
    return w


def _pozostali(okna: list, bez: int) -> list[int]:
    return list(dict.fromkeys(pid for pid, _, _, nazwa in okna if pid != bez and nazwa not in POMIJANE))


def inne_programy(w: Widok, limit_s: float = 0.5) -> list[Element]:
    """Widoczne rzeczy z okien pozostałych programów, od przedniego do tylnego: drugie okno obok, systemowe pytanie o zgodę, Dock."""
    pidy = _pozostali(w.okna, w.pid)
    if not pidy:
        return []
    schowany_dock = pelny_ekran(w.pid)
    with ThreadPoolExecutor(8) as pula:
        widoki = list(pula.map(lambda pid: _czytaj_inny(pid, w.okna, limit_s), pidy))
    wynik = [e for x in widoki if not (x.aplikacja == "Dock" and schowany_dock) for e in x.elementy if e.widoczny]
    zwykle = {pid for pid in {e.pid for e in wynik} if _zwykly(pid)}
    for e in wynik:
        e.cudzy = e.pid in zwykle
    return wynik


def poza_widokiem(w: Widok, limit_s: float = RESZTA_S) -> list[Element]:
    """Reszta programu z przodu: to, do czego trzeba by przewinąć."""
    znane = {(e.rola, e.nazwa, e.ramka) for e in w.elementy}
    reszta = Widok([], aplikacja=w.aplikacja, pid=w.pid, okna=w.okna, strona=w.strona or "-")
    _obejdz(list(reversed(w.odlozone)), reszta, time.time() + limit_s, cale=True)
    return [e for e in reszta.elementy if (e.rola, e.nazwa, e.ramka) not in znane]


def wszystko(limit_s: float = 0.5) -> list[Widok]:
    """Widok wszystkich programów na ekranie, najpierw przedni."""
    okna, pid = okna_na_ekranie(), przedni()
    pierwszy = _aplikacja(pid)
    odpowiada = _odpowiada(pierwszy)
    pelny = odpowiada and pelny_ekran(pid)

    def widok(p):
        if p != pid:
            return _czytaj_inny(p, okna, limit_s)
        return _czytaj(pierwszy, pid, okna, przedni=True, pasek=not pelny, limit_s=limit_s) if odpowiada else Widok([], pid=pid, okna=okna, niepelny=True, milczy=True)
    with ThreadPoolExecutor(8) as pula:
        widoki = list(pula.map(widok, [pid, *_pozostali(okna, pid)]))
    _uspij_puste(widoki[0])
    return [w for w in widoki if not (w.aplikacja == "Dock" and pelny)]


def dla_modelu(widoki: list[Widok]) -> list[dict]:
    """Widoczne, nazwane przyciski i pola w tej samej postaci co dostepnosc.elementy(). Pasek menu na początku: lista ma limit długości.
    To, co leży poza wszystkimi ekranami, odpada: nie ma go na żadnym zrzucie."""
    wynik = [{"aplikacja": e.aplikacja, "rola": e.rola, "podrola": e.podrola, "nazwa": e.nazwa or e.inne[0], "ramka": [round(v, 1) for v in e.ramka]}
             for w in widoki for e in w.elementy if e.rola in NA_LISCIE and e.widoczny and (e.nazwa or e.inne) and monitory.zawiera(*e.srodek)]
    return sorted(wynik, key=lambda e: e["rola"] != "AXMenuBarItem")


# ---- zamknięte menu ----
KLAWISZE_MENU = {36: "return", 48: "tab", 49: "space", 51: "delete", 53: "escape", 123: "left", 124: "right", 125: "down", 126: "up", 116: "pageup", 121: "pagedown",
                 115: "home", 119: "end", 122: "f1", 120: "f2", 99: "f3", 118: "f4", 96: "f5", 97: "f6", 98: "f7", 100: "f8", 101: "f9", 109: "f10", 103: "f11", 111: "f12"}


def _skrot(el, znak, klawisz, mod) -> str:
    znak = str(znak or "").lower().strip()
    if not znak or not znak.isprintable():
        znak = KLAWISZE_MENU.get(int(klawisz), "") if klawisz is not None else ""
    mod = int(mod or 0)
    if not znak or mod & 16:   # 16: klawisz fn. Tego nie umiemy nacisnąć, a bez niego „fn+E” byłoby literą „e” w tekście
        return ""
    return "+".join([m for m, bit in (("ctrl", 4), ("alt", 2)) if mod & bit] + ([] if mod & 8 else ["cmd"]) + (["shift"] if mod & 1 else []) + [znak])


class Menu(list):
    """Pozycje zamkniętych menu. urwane: program przestał odpowiadać albo minął czas, więc to nie wszystkie."""
    urwane = False


def _menu(apl, tylko=None, limit_s: float = MENU_S) -> Menu:
    """Wszystkie pozycje paska menu bez otwierania go. tylko: czy dane menu z paska w ogóle nas interesuje."""
    wynik, koniec = Menu(), time.time() + limit_s
    atr = ("AXTitle", "AXChildren", "AXEnabled", "AXMenuItemCmdChar", "AXMenuItemCmdVirtualKey", "AXMenuItemCmdModifiers")

    def w_dol(el, sciezka, g):
        for menu in _atrybut(el, "AXChildren") or ():
            for poz in _atrybut(menu, "AXChildren") or ():
                if time.time() > koniec:
                    raise Milczy
                p = paczka(poz, atr)
                if p is None or not _tekst(p[0]):
                    continue
                nowa = (*sciezka, _tekst(p[0]))
                if p[1] and g < 4:
                    w_dol(poz, nowa, g + 1)
                else:
                    wynik.append(Pozycja(nowa, _skrot(poz, *p[3:]), p[2] is None or bool(p[2]), poz))

    for el in _atrybut(_atrybut(apl, "AXMenuBar"), "AXChildren") or () if _atrybut(apl, "AXMenuBar") is not None else ():
        nazwa = _tekst(_atrybut(el, "AXTitle"))
        if nazwa and (tylko is None or tylko(nazwa)):
            try:
                w_dol(el, (nazwa,), 0)
            except Milczy:
                wynik.urwane = True
                break
    return wynik


def menu(pid: int = 0, tylko=None, limit_s: float = MENU_S) -> Menu:
    apl = _aplikacja(pid or przedni())
    return _menu(apl, tylko, limit_s) if _odpowiada(apl) else Menu()


# ---- działanie na elemencie ----
def ramka(e: Element) -> tuple | None:
    """Gdzie element jest teraz."""
    return e.ramka if e.el is None else ramka_z(_atrybut(e.el, "AXPosition"), _atrybut(e.el, "AXSize"))


def wartosc(e: Element):
    return e.wartosc if e.el is None else _atrybut(e.el, "AXValue")


def ten_sam(e: Element) -> bool:
    """Czy uchwyt dalej wskazuje tę samą rzecz: długie listy podstawiają nowy tekst w stary wiersz."""
    if e.el is None or not e.nazwa:
        return True
    kolejno = ("AXValue", "AXTitle", "AXDescription") if e.rola in TEKST else ("AXTitle", "AXDescription", "AXHelp")
    teraz = next((t for a in kolejno if (t := _tekst(_atrybut(e.el, a)))), "")
    return teraz == e.nazwa or not teraz and _atrybut(e.el, "AXRole") == e.rola


def wiersz(e: Element, limit_s: float = .3) -> list[Element] | None:
    """Wszystko, co stoi teraz w wierszu listy, w którym leży ten element, także poza widokiem. None, gdy program nie odpowiedział do końca."""
    el, caly = e.el, None
    for _ in range(GLEBOKOSC):
        if el is None:
            break
        rola = _atrybut(el, "AXRole")
        if rola in WIERSZE:
            caly = el
            if rola != "AXCell":   # komórka to tylko kawałek wiersza, a tabela w tabeli ma swoje własne
                break
        el = _atrybut(el, "AXParent")
    w = Widok([], pid=e.pid)
    if caly is not None:
        _obejdz([(caly, 0, CALY_EKRAN, 1, (), None, False)], w, time.time() + limit_s, cale=True)
    return None if w.niepelny else w.elementy


def ma_fokus(e: Element) -> bool | None:
    """Czy klawiatura pisze teraz do tego elementu. None: program nie mówi, gdzie jest fokus."""
    f = _atrybut(_aplikacja(e.pid), "AXFocusedUIElement")
    if f is None or f == e.el:
        return None if f is None else True
    a, b = ramka_z(_atrybut(f, "AXPosition"), _atrybut(f, "AXSize")), ramka(e)
    return _atrybut(f, "AXRole") in POLA and a is not None and b is not None and _wspolny(_rogi(a), _rogi(b)) is not None


def z_kursorem() -> Element | None:
    """Pole, do którego pisze teraz klawiatura, razem z tym, co w nim jest. None: kursor nie stoi w polu tekstowym."""
    pid = przedni()
    f = _atrybut(_aplikacja(pid), "AXFocusedUIElement")
    rola = _atrybut(f, "AXRole") if f is not None else None
    if rola not in POLA:
        return None
    return Element(next((t for a in ("AXTitle", "AXDescription", "AXPlaceholderValue") if (t := _tekst(_atrybut(f, a)))), ""), rola,
                   ramka_z(_atrybut(f, "AXPosition"), _atrybut(f, "AXSize")), _atrybut(f, "AXValue"), podrola=str(_atrybut(f, "AXSubrole") or ""), pid=pid, el=f)


def w_stronie(e: Element) -> bool:
    return e.el is not None and dostepnosc.w_stronie(e.el)


def zaznacz(e: Element, od: int, ile: int) -> bool:
    """Zaznacza kawałek tekstu w polu. od, ile: w jednostkach UTF-16, tak jak liczy je macOS."""
    return e.el is not None and AX.AXUIElementSetAttributeValue(e.el, "AXSelectedTextRange", AX.AXValueCreate(AX.kAXValueCFRangeType, CFRangeMake(od, ile))) == 0


def zaznaczone(e: Element) -> str | None:
    """Zaznaczony tekst. None: program tego nie mówi."""
    t = _atrybut(e.el, "AXSelectedText") if e.el is not None else None
    return t if isinstance(t, str) else None


def ustaw_fokus(e: Element) -> bool:
    return e.el is not None and AX.AXUIElementSetAttributeValue(e.el, "AXFocused", True) == 0


def trafiony(e: Element, x: float, y: float) -> bool:
    """Czy pod tym punktem macOS widzi ten element, a nie coś, co go zasłania. Gdy nie wiadomo: tak."""
    if e.el is None:
        return True
    pod = _pod_punktem(e, x, y)
    if pod is None:
        return True
    # trafiony jest on sam, coś w nim albo to, w czym leży: strony często podają pod punktem dopiero całą grupę
    for start, cel, ile in ((pod, e.el, 8), (e.el, pod, 40)):
        for _ in range(ile):
            if start is None:
                break
            if start == cel:
                return True
            start = _atrybut(start, "AXParent")
    return _ta_sama_karta(e, pod)


def _pod_punktem(e: Element, x: float, y: float):
    """Program pytany o punkt nie wie, że leży na nim cudze okno, np. film w małym okienku: klik dostałby film. Wtedy pytamy cały system."""
    if e.rola != "AXMenuBarItem" and e.warstwa < 3 and na_gorze(e.pid, x, y, okna_na_ekranie()) not in (None, e.pid):
        system = AX.AXUIElementCreateSystemWide()
        AX.AXUIElementSetMessagingTimeout(system, 0.3)
        blad, pod = AX.AXUIElementCopyElementAtPosition(system, x, y, None)
        if blad == 0 and pod is not None:
            return pod
    blad, pod = AX.AXUIElementCopyElementAtPosition(_aplikacja(e.pid), x, y, None)
    return pod if blad == 0 else None


def _podpis(el) -> str:
    return next((t for a in ("AXTitle", "AXDescription", "AXValue") if (t := _tekst(_atrybut(el, a)))), "")


def _ta_sama_karta(e: Element, pod) -> bool:
    """Strony kładą na kaflu niewidoczny link na całą jego wielkość: klik w tytuł trafia wtedy w ten link i to jest w porządku.
    Inny przycisk na tym samym kaflu, ze swoją nazwą, to już nie to samo."""
    nade_mna, el = [], e.el
    for _ in range(3):
        el = _atrybut(el, "AXParent") if el is not None else None
        nade_mna.append(el)
    for _ in range(6):
        if pod is None:
            return False
        if any(m is not None and m == pod for m in nade_mna):
            r = ramka_z(_atrybut(pod, "AXPosition"), _atrybut(pod, "AXSize"))
            return r is not None and r[2] * r[3] <= max(60000, 4 * e.ramka[2] * e.ramka[3])
        a, b = _podpis(pod).casefold(), e.nazwa.casefold()
        if a and _atrybut(pod, "AXRole") in PRZYCISKI and a not in b and b not in a:
            return False
        pod = _atrybut(pod, "AXParent")
    return False


def zaslania(e: Element) -> str:
    """Nazwa tego, co leży na środku elementu zamiast niego; pusta, gdy program nie mówi."""
    el = _pod_punktem(e, *e.srodek) if e.el is not None and e.ramka is not None else None
    for _ in range(5):
        if el is None:
            return ""
        if nazwa := _podpis(el):
            return nazwa[:80]
        el = _atrybut(el, "AXParent")
    return ""


def nacisnij(e: Element | Pozycja) -> bool:
    """Naciska bez myszy i bez przewijania. Prawda: program przyjął polecenie."""
    el = e.el
    for _ in range(4):
        if el is None:
            return False
        blad, akcje = AX.AXUIElementCopyActionNames(el, None)
        if blad == 0 and "AXPress" in (akcje or ()):
            # -25204: przycisk otworzył okienko i odpowie dopiero po jego zamknięciu; naciśnięcie i tak doszło
            return AX.AXUIElementPerformAction(el, "AXPress") in (0, -25204)
        if _atrybut(el, "AXRole") == "AXRow":
            return AX.AXUIElementSetAttributeValue(el, "AXSelected", True) == 0
        el = _atrybut(el, "AXParent")
        if el is not None and _atrybut(el, "AXRole") in ("AXWindow", "AXWebArea", "AXScrollArea", "AXApplication"):
            return False
    return False


def pokaz(e: Element) -> bool:
    """Strona www sama przewija do elementu. Zwykłe okna tego nie umieją: tam przycisk działa i spoza widoku."""
    el = e.el
    for _ in range(3):
        if el is None:
            break
        if AX.AXUIElementPerformAction(el, "AXScrollToVisible") == 0:
            return True
        el = _atrybut(el, "AXParent")
    return False


def przewin(e: Element) -> bool:
    """W zwykłym oknie przesuwa suwak tak, żeby element był na środku."""
    el = e.el
    for _ in range(12):
        el = _atrybut(el, "AXParent") if el is not None else None
        if el is None:
            return False
        if _atrybut(el, "AXRole") == "AXScrollArea":
            break
    else:
        return False
    suwak, widac = _atrybut(el, "AXVerticalScrollBar"), ramka_z(_atrybut(el, "AXPosition"), _atrybut(el, "AXSize"))
    if suwak is None or widac is None:
        return False
    dzieci = [d for d in _atrybut(el, "AXChildren") or () if _atrybut(d, "AXRole") != "AXScrollBar"]
    ramki = [r for d in (dzieci if len(dzieci) <= 60 else dzieci[:5] + dzieci[-5:]) if (r := ramka_z(_atrybut(d, "AXPosition"), _atrybut(d, "AXSize")))]
    droga = max((r[1] + r[3] for r in ramki), default=0) - min((r[1] for r in ramki), default=0) - widac[3]
    for _ in range(3):   # pierwszy raz na oko, potem według tego, o ile treść naprawdę się przesunęła
        r, teraz = ramka(e), float(_atrybut(suwak, "AXValue") or 0)
        if r is None:
            return False
        brakuje = r[1] + r[3] / 2 - widac[1] - widac[3] / 2
        if widac[1] <= r[1] and r[1] + r[3] <= widac[1] + widac[3]:
            return True
        cel = min(1.0, max(0.0, teraz + brakuje / droga)) if droga > 0 else 0.0
        if cel == teraz or AX.AXUIElementSetAttributeValue(suwak, "AXValue", cel) != 0:
            return False
        time.sleep(.03)
        nowa = ramka(e)
        if nowa is not None and nowa[1] != r[1]:
            droga = (r[1] - nowa[1]) / (cel - teraz)
    r = ramka(e)
    return r is not None and r[1] < widac[1] + widac[3] and r[1] + r[3] > widac[1]


def na_wierzch(e: Element):
    """Pierwszy klik w okno innego programu tylko je wyciąga, więc wyciągamy je wcześniej."""
    apl = _aplikacja(e.pid)
    okno = _atrybut(e.el, "AXWindow") if e.el is not None else None
    if okno is not None:
        AX.AXUIElementPerformAction(okno, "AXRaise")
    AX.AXUIElementSetAttributeValue(apl, "AXFrontmost", True)


# ---- tekst z obrazu ----
zrodlo_obrazu = None      # ustawia Sowa: () -> (zrzut w pełnej ostrości, piksele na punkt, lewy górny róg w punktach)
_vision: dict = {}
_zamek_vision, _czyta = threading.Lock(), threading.Lock()
OBRAZ_S = 1.5
# Szybki odczyt działa od razu, ale nie zna polskich liter i gubi odstępy: „Połącz” wraca jako „Polqcz”, „Zmień nazwę” jako „Zmien nazwo”,
# „12/2026” jako „1212026”. Dokładny jest lepszy tylko trochę, a macOS potrafi przygotowywać go pół minuty i po kilku minutach zgubić.
MYLONE = {"ą": "[aq]", "ę": "[eo]?", "ł": "[lit1|]?", "ź": "[zt]", "y": "[yv]", "j": "[ji]", "l": "[lit1|]", "i": "[il1|j]", "1": "[1il|]", "o": "[o0]", "0": "[0o]", "/": "[/1il|]?", " ": " ?"}


def _wczytaj_vision():
    with _zamek_vision:
        if not _vision:
            import Foundation
            import objc
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                objc.loadBundle("Vision", {}, "/System/Library/Frameworks/Vision.framework", scan_classes=False)
            _vision.update(prosba=objc.lookUpClass("VNRecognizeTextRequest"), obsluga=objc.lookUpClass("VNImageRequestHandler"), F=Foundation)
    return _vision


def _bez_bledu(wynik):
    """Vision wczytane bez opisu metod oddaje sam wynik, z opisem: parę (wynik, błąd)."""
    return wynik[0] if isinstance(wynik, tuple) else wynik


def napisy(obraz) -> list:
    """Wiersze tekstu na obrazie: (tekst, ramka(od znaku, ile znaków) w pikselach)."""
    import io
    v, bufor = _wczytaj_vision(), io.BytesIO()
    obraz.save(bufor, format="BMP")
    dane = bufor.getvalue()
    h = v["obsluga"].alloc().initWithData_options_(v["F"].NSData.dataWithBytes_length_(dane, len(dane)), v["F"].NSDictionary.dictionary())
    p = v["prosba"].alloc().init()
    p.setRecognitionLevel_(1)
    p.setUsesLanguageCorrection_(False)
    if not _bez_bledu(h.performRequests_error_([p], None)):
        return []
    szer, wys = obraz.size

    def wycinek(kandydat, caly):
        def ramka(od, ile):
            r = (_bez_bledu(kandydat.boundingBoxForRange_error_((od, ile), None)) or caly).boundingBox()
            return r.origin.x * szer, (1 - r.origin.y - r.size.height) * wys, r.size.width * szer, r.size.height * wys
        return ramka

    return [(str(k.string()), wycinek(k, o)) for o in p.results() or () if (k := (o.topCandidates_(1) or [None])[0]) is not None]


def _bez_ogonkow(tekst: str) -> str:
    """Tyle samo znaków co na wejściu, żeby miejsce w tekście było też miejscem na obrazie."""
    return "".join(unicodedata.normalize("NFKD", z.lower().replace("ł", "l"))[:1] or z for z in tekst)


def _wzor(nazwa: str) -> re.Pattern:
    znaki = " ".join(nazwa.split()).lower().rstrip(".…:")
    return re.compile(r"(?<![^\W_])" + "".join(MYLONE.get(z) or MYLONE.get(p := _bez_ogonkow(z)) or re.escape(p) for z in znaki) + r"(?![^\W_])")


def z_obrazu(w: Widok, nazwa: str, limit_s: float = OBRAZ_S) -> list[Element]:
    """Ta nazwa odczytana z samego obrazu: ratunek dla programów, które nie oddają swoich nazw (gry, rysunki, zdalny pulpit).
    Nazwą jest cały wiersz („Don't Save”, a nie samo „Save”), miejscem to słowo, którego szukamy."""
    if zrodlo_obrazu is None or sum(z.isalnum() for z in nazwa) < 2:   # sam znak pasowałby do czegokolwiek
        return []
    if not _czyta.acquire(blocking=False):   # poprzedni odczyt się zawiesił: następny na niego nie czeka
        return []
    odczyt: list = []

    def praca():
        try:
            obraz, k, *rog = zrodlo_obrazu()
            odczyt.append((napisy(obraz), k, rog[0] if rog else (0, 0)))
        except Exception as b:  # noqa: BLE001  (bez tego nazwę znajdzie model, na zrzucie)
            print(f"  (odczyt tekstu z obrazu: {b!r})")
        finally:
            _czyta.release()
    watek = threading.Thread(target=praca, daemon=True)
    watek.start()
    watek.join(limit_s)
    wynik, wzor = [], _wzor(nazwa)
    for wiersze, k, (x0, y0) in odczyt:
        for tekst, ramka_w in wiersze:
            for m in wzor.finditer(_bez_ogonkow(tekst)):
                x, y, sz, wy = ramka_w(m.start(), len(m[0]))
                caly = " ".join(f"{tekst[:m.start()]}{nazwa}{tekst[m.end():]}".split())   # szukane słowo tak, jak je podano: obraz myli litery
                wynik.append(Element(caly, "AXStaticText", (x0 + x / k, y0 + y / k, sz / k, wy / k), podrola="obraz", aplikacja=w.aplikacja, pid=w.pid))
    return wynik
