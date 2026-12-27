"""Ręce: mysz i klawiatura przez zdarzenia systemowe macOS (wymaga uprawnienia Dostępność)."""

import contextlib
import time

import hamulec

import AppKit
import Quartz

KLAWISZE = {
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12,
    "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23,
    "=": 24, "9": 25, "7": 26, "-": 27, "8": 28, "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34,
    "p": 35, "l": 37, "j": 38, "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44, "n": 45, "m": 46,
    ".": 47, "`": 50,
    "return": 36, "enter": 36, "tab": 48, "space": 49, "delete": 51, "backspace": 51, "escape": 53,
    "esc": 53, "forwarddelete": 117, "home": 115, "end": 119, "pageup": 116, "pagedown": 121,
    "left": 123, "right": 124, "down": 125, "up": 126,
    "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98, "f8": 100, "f9": 101,
    "f10": 109, "f11": 103, "f12": 111,
}
MODYFIKATORY = {
    "cmd": Quartz.kCGEventFlagMaskCommand, "command": Quartz.kCGEventFlagMaskCommand,
    "super": Quartz.kCGEventFlagMaskCommand, "meta": Quartz.kCGEventFlagMaskCommand,
    "win": Quartz.kCGEventFlagMaskCommand,
    "shift": Quartz.kCGEventFlagMaskShift,
    "alt": Quartz.kCGEventFlagMaskAlternate, "option": Quartz.kCGEventFlagMaskAlternate,
    "ctrl": Quartz.kCGEventFlagMaskControl, "control": Quartz.kCGEventFlagMaskControl,
}
# Klawisze, którymi naciska się modyfikatory, w kolejności wciskania
TRZYMANE = ((Quartz.kCGEventFlagMaskCommand, 55), (Quartz.kCGEventFlagMaskShift, 56), (Quartz.kCGEventFlagMaskAlternate, 58), (Quartz.kCGEventFlagMaskControl, 59))
TRZYMANIE_S = 0.012
PAUZA_ZNAKU_S, PAUZA_WWW_S = 0.004, 0.001   # przeglądarka sama ustawia klawisze w kolejce, więc nie trzeba na nią czekać
ZNAKI = {**{k: v for k, v in KLAWISZE.items() if len(k) == 1}, " ": 49, "\t": 48}  # znak -> klawisz, na którym leży


ALIASY = {
    "pagedown": "pagedown", "page_down": "pagedown", "next": "pagedown", "pageup": "pageup", "page_up": "pageup",
    "prior": "pageup", "kp_enter": "return", "backspace": "delete", "del": "forwarddelete",
    "arrowup": "up", "arrowdown": "down", "arrowleft": "left", "arrowright": "right",
    "opt": "option", "ctl": "ctrl", "cmd_l": "cmd", "super_l": "cmd", "minus": "-", "plus": "=", "comma": ",",
    "period": ".", "slash": "/", "semicolon": ";", "apostrophe": "'", "grave": "`", "bracketleft": "[",
    "bracketright": "]", "backslash": "\\", "equal": "=",
}

_PIERWSZA = {v: k for k, v in reversed((*MODYFIKATORY.items(), *KLAWISZE.items()))}   # flagi i kody się nie pokrywają: najmniejsza flaga to 1 << 17


def nazwy_klawiszy(tekst: str | None) -> list[str]:
    """Skrót jako lista nazw, po jednej na klawisz: „command+Q”, „super q” i „cmd+q” ręce naciskają tak samo, więc zgoda i odruchy też mają je za to samo."""
    czesci = [ALIASY.get(k, k) for k in str(tekst or "").lower().replace("+", " ").split()]
    return [_PIERWSZA.get(MODYFIKATORY.get(k, KLAWISZE.get(k)), k) for k in czesci]


def flagi_z(tekst: str | None) -> int:
    """'shift', 'cmd+shift' itp. na flagi zdarzenia."""
    flagi = 0
    for kawalek in (tekst or "").lower().replace(" ", "").split("+"):
        if kawalek in MODYFIKATORY:
            flagi |= MODYFIKATORY[kawalek]
    return flagi


def pozycja_myszy() -> tuple[float, float]:
    p = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
    return p.x, p.y


def _wyslij(zdarzenie):
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, zdarzenie)


def _klawisz(kod: int, wcisniety: bool, flagi: int = 0, znaki: str = ""):
    z = Quartz.CGEventCreateKeyboardEvent(None, kod, wcisniety)
    if znaki:
        Quartz.CGEventKeyboardSetUnicodeString(z, len(znaki.encode("utf-16-le")) // 2, znaki)  # długość w jednostkach UTF-16: emoji ma dwie
    Quartz.CGEventSetFlags(z, flagi)
    _wyslij(z)


@contextlib.contextmanager
def trzymane(flagi: int, klawisz=_klawisz):
    """Naprawdę wciska modyfikatory na czas akcji, a potem je puszcza, także po awarii. Same flagi przy zdarzeniu nie wystarczają: Blender i inne
    programy, które same czytają klawiaturę, pamiętają modyfikatory z osobnego zdarzenia o ich zmianie. Bez niego cmd+v wpisywało „v”, a po cmd+c
    w innym programie Blender wychodził na wierzch z wciśniętym Command i kliknięcia robiły co innego (2026-12-23).
    klawisz(kod, wciśnięty, flagi) wysyła jedno zdarzenie."""
    razem, wcisniete = 0, []
    try:
        for flaga, kod in TRZYMANE:
            if flagi & flaga:
                razem |= flaga
                wcisniete.append((flaga, kod))
                klawisz(kod, True, razem)
        if wcisniete:
            time.sleep(TRZYMANIE_S)
        yield
        if wcisniete:
            time.sleep(TRZYMANIE_S)  # program, który pyta o stan klawiatury zamiast czytać zdarzenie, ma je jeszcze zastać wciśnięte
    finally:
        for flaga, kod in reversed(wcisniete):
            razem &= ~flaga
            klawisz(kod, False, razem)


def _mysz(typ, x, y, przycisk=Quartz.kCGMouseButtonLeft, ktory_klik=1, flagi=0):
    z = Quartz.CGEventCreateMouseEvent(None, typ, (x, y), przycisk)
    Quartz.CGEventSetIntegerValueField(z, Quartz.kCGMouseEventClickState, ktory_klik)
    Quartz.CGEventSetFlags(z, flagi)  # zawsze jawnie, także zero: zdarzenie bez źródła nie może przejąć cudzych modyfikatorów
    _wyslij(z)


swoja = None   # myszka.Myszka, gdy Sowa ma własną (sowa2 przy starcie). Bez niej wszystko idzie strzałką użytkownika


def _przesun(x, y):
    _mysz(Quartz.kCGEventMouseMoved, x, y)


def przesun(x, y):
    """Mysz staje w tym miejscu: pod kółko albo żeby pokazać, o co chodzi."""
    if swoja is None or not swoja.postaw(x, y):
        _przesun(x, y)


def najedz(x, y):
    """Mysz staje w tym miejscu po to, żeby coś się pod nią pokazało."""
    if swoja is None:
        return przesun(x, y)
    swoja.najedz(x, y)
    _przesun(x, y)


@contextlib.contextmanager
def _pod_kolko():
    """Kółko kręci tym, co leży pod strzałką, więc gdy musi pójść prawdziwe, strzałka staje na chwilę tam, gdzie Sowa ma swoją myszkę."""
    if swoja is None or swoja.gdzie is None or swoja.trzyma:
        yield
        return
    with _kursor(*swoja.gdzie):
        _przesun(*swoja.gdzie)
        time.sleep(0.02)
        yield
        time.sleep(0.02)


def _kursor(x, y):
    """Na czas akcji prawdziwym kursorem, która kończy się w tym miejscu. Potem strzałka użytkownika wraca, skąd była."""
    return swoja.pozyczony((x, y)) if swoja is not None else contextlib.nullcontext()


class Zaslonil(RuntimeError):
    """W miejscu kliku leży już co innego, niż widział model."""


def _na_wierzch(x, y):
    import tlo   # tlo samo korzysta z rąk, więc dopiero tutaj
    if not tlo.wyciagnij(x, y):
        raise Zaslonil("Zanim kliknęłam, w tym miejscu znalazło się inne okno, więc klik nie poszedł. Spójrz na świeży zrzut.")


def klik(x, y, prawy=False, ile=1, flagi=0, srodkowy=False):
    _na_wierzch(x, y)
    if swoja is not None and swoja.klik(x, y, prawy, ile, flagi, srodkowy):
        return
    if prawy:
        dol, gora, przycisk = Quartz.kCGEventRightMouseDown, Quartz.kCGEventRightMouseUp, Quartz.kCGMouseButtonRight
    elif srodkowy:
        dol, gora, przycisk = Quartz.kCGEventOtherMouseDown, Quartz.kCGEventOtherMouseUp, Quartz.kCGMouseButtonCenter
    else:
        dol, gora, przycisk = Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp, Quartz.kCGMouseButtonLeft
    with _kursor(x, y), trzymane(flagi):
        _przesun(x, y)
        time.sleep(0.03)
        for n in range(1, ile + 1):
            hamulec.sprawdz()
            _mysz(dol, x, y, przycisk, n, flagi)
            time.sleep(0.02)  # prawdziwy klik trwa chwilę; część aplikacji (Electron, pola www) gubi kliki o zerowej długości
            _mysz(gora, x, y, przycisk, n, flagi)
            time.sleep(0.05)


def wcisnij_lewy(x, y, puszczony=False):
    if swoja is not None:
        swoja.przycisk(x, y, puszczony)
    _mysz(Quartz.kCGEventLeftMouseUp if puszczony else Quartz.kCGEventLeftMouseDown, x, y)
    if swoja is not None:
        swoja.oddaj()   # dopóki przycisk jest wciśnięty, nic nie robi


def przeciagnij(x0, y0, x1, y1, flagi=0):
    import tlo
    if tlo.jedno_okno(x0, y0, x1, y1):   # między oknami nie: to, które wyszłoby na wierzch, mogłoby zakryć miejsce upuszczenia
        _na_wierzch(x0, y0)
    if swoja is not None and swoja.przeciagnij(x0, y0, x1, y1, flagi):
        return
    with _kursor(x1, y1), trzymane(flagi):
        _przesun(x0, y0)
        _mysz(Quartz.kCGEventLeftMouseDown, x0, y0, flagi=flagi)
        for i in range(1, 11):
            _mysz(Quartz.kCGEventLeftMouseDragged, x0 + (x1 - x0) * i / 10, y0 + (y1 - y0) * i / 10, flagi=flagi)
            time.sleep(0.015)
        _mysz(Quartz.kCGEventLeftMouseUp, x1, y1, flagi=flagi)


def kawalki(linia: str, po_znaku: bool) -> list[tuple[int, str]]:
    """Linia pocięta na zdarzenia: (klawisz, znaki). Pola systemowe biorą po 16 znaków naraz, ale program, który sam czyta klawiaturę (Blender, gry,
    edytory na stronach), bierze z klawisza tylko pierwszy: z „import bpy” zostawało „i”, a z „Weekend nad Motławą: bursztyn, żurawie i morze”
    w Prezentacjach Google „Wau”. Dla niego każdy znak idzie osobno, klawiszem, na którym leży."""
    if po_znaku:
        return [(ZNAKI.get(z.lower(), 0), z) for z in linia]
    return [(0, linia[i:i + 16]) for i in range(0, len(linia), 16)]


def pisz(tekst: str, po_znaku: bool = False, pauza_s: float = PAUZA_ZNAKU_S, pilnuj=lambda: None):
    """pilnuj: wołane tuż przed każdym naciśnięciem, bo inny program może zabrać klawiaturę także w środku zdania."""
    for linia_i, linia in enumerate(tekst.split("\n")):
        if linia_i:
            pilnuj()
            hamulec.sprawdz()
            klawisze(["return"])
        for kod, znaki in kawalki(linia, po_znaku):
            pilnuj()
            hamulec.sprawdz()
            for wcisniety in (True, False):
                _klawisz(kod, wcisniety, 0, znaki)
            time.sleep(pauza_s if po_znaku else 0.01)


def prosto(pid: int, tekst: str):
    """Te same klawisze, ale prosto do programu: omijają okienko, które nasłuchuje klawiatury i zjada je po drodze."""
    import tlo
    tlo.pisz(pid, tekst, po_znaku=True, pauza_s=PAUZA_WWW_S)


def schowek() -> str:
    return str(AppKit.NSPasteboard.generalPasteboard().stringForType_(AppKit.NSPasteboardTypeString) or "")


def wklej(tekst: str, odczekaj_s: float = 0.3, doszlo=None):
    """Wpisanie przez schowek, gdy zdarzenia klawiatury nie dotarły do pola. Poprzednia zawartość schowka wraca na miejsce, gdy tekst widać
    w polu (doszlo), najpóźniej po odczekaj_s."""
    tablica = AppKit.NSPasteboard.generalPasteboard()
    zapas = [{t: el.dataForType_(t) for t in el.types()} for el in (tablica.pasteboardItems() or [])]
    hamulec.sprawdz()
    tablica.clearContents()
    tablica.setString_forType_(tekst, AppKit.NSPasteboardTypeString)
    nasz = tablica.changeCount()
    try:
        klawisze(["cmd+v"])
        koniec = time.monotonic() + odczekaj_s
        while (zostalo := koniec - time.monotonic()) > 0 and not (doszlo and doszlo()):
            hamulec.sprawdz()
            time.sleep(min(zostalo, .02))
    finally:
        # Nawet przerwanie między przygotowaniem schowka a wklejeniem musi go oddać.
        if tablica.changeCount() == nasz:
            tablica.clearContents()
            if zapas:
                elementy = []
                for dane in zapas:
                    el = AppKit.NSPasteboardItem.alloc().init()
                    for typ, wartosc in dane.items():
                        if wartosc is not None:
                            el.setData_forType_(wartosc, typ)
                    elementy.append(el)
                tablica.writeObjects_(elementy)


def klawisze(nazwy: list[str]):
    """Skrót w rodzaju ["cmd", "space"] albo ["Return"]."""
    hamulec.sprawdz()
    glowny, flagi = rozbierz_skrot(nazwy)
    with trzymane(flagi):
        for wcisniety in (True, False):
            _klawisz(glowny, wcisniety, flagi)


def rozbierz_skrot(nazwy: list[str]) -> tuple[int, int]:
    """Kod klawisza i flagi; ValueError, gdy nazwa nieznana. Niczego nie naciska."""
    flagi, glowny = 0, None
    for n in nazwy:
        for kawalek in str(n).lower().replace("+", " ").split():
            kawalek = ALIASY.get(kawalek, kawalek)
            if kawalek in MODYFIKATORY:
                flagi |= MODYFIKATORY[kawalek]
            elif kawalek in KLAWISZE:
                if glowny not in (None, KLAWISZE[kawalek]):   # nacisnąłby się tylko ostatni, a zgoda dotyczyłaby obu
                    raise ValueError(f"dwa klawisze naraz w {nazwy}, a skrót ma jeden i modyfikatory")
                glowny = KLAWISZE[kawalek]
            else:
                raise ValueError(f"nieznany klawisz: {kawalek}")
    if glowny is None:
        raise ValueError(f"brak klawisza głównego w {nazwy}")
    return glowny, flagi


def przewin(piksele: float):
    """Dodatnie w górę, ujemne w dół (jak w opisie narzędzia Qwena)."""
    piksele = max(-1500, min(1500, int(piksele)))
    if swoja is not None and swoja.kolko(piksele):
        return
    with _pod_kolko():
        _wyslij(Quartz.CGEventCreateScrollWheelEvent(None, Quartz.kCGScrollEventUnitPixel, 1, piksele))


def przewin_kierunek(kierunek: str, ile: int, flagi=0):
    """Przewija o `ile` ząbków kółka: up, down, left, right."""
    hamulec.sprawdz()
    ile = max(1, min(30, int(ile)))
    if swoja is not None and swoja.kolko(kierunek=kierunek, ile=ile, flagi=flagi):
        return
    dy = {"up": ile, "down": -ile}.get(kierunek, 0)
    dx = {"left": ile, "right": -ile}.get(kierunek, 0)
    z = Quartz.CGEventCreateScrollWheelEvent(None, Quartz.kCGScrollEventUnitLine, 2, dy, dx)
    Quartz.CGEventSetFlags(z, flagi)
    with _pod_kolko(), trzymane(flagi):
        _wyslij(z)
