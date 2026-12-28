"""Oczy i ręce do pracy w tle: jedno okno dowolnej aplikacji, także zasłonięte, bez ruszania kursora, fokusu i kolejności okien.

Zwykłe ręce (rece.py) wrzucają zdarzenia do wspólnego strumienia, więc ruszają kursorem użytkownika i trafiają w to, co jest na wierzchu.
Tutaj każde zdarzenie jest zaadresowane do procesu i okna, a zrzut obejmuje tylko to okno.

Publiczne CGEventPostToPid nie wystarcza (Chrome i Electron odrzucają takie kliknięcia), stąd prywatne funkcje SkyLight. Przepis: adresowanie okna,
klik rozgrzewkowy poza oknem, przekazanie okna klawiaturze wewnątrz aplikacji. Za cua-driver (MIT, (c) 2025 Cua AI, Inc., github.com/trycua/cua),
który część z tego wziął z yabai (MIT). Apple może te funkcje zmienić w każdej aktualizacji: wtedy dostepne() mówi „nie”.
"""

import contextlib
import ctypes
import functools
import itertools
import re
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import POINTER, byref, c_bool, c_double, c_int, c_int32, c_int64, c_uint32, c_uint64, c_void_p
from pathlib import Path

import AppKit
import ApplicationServices as AX
import objc
import Quartz
from PIL import Image

import rece
from dostepnosc import PODROLA_PL, PRZEZROCZYSTE, ROLA_PL, _atrybut, w_stronie
from jezyk import t
from oko import BrakObrazu

# ---------- funkcje systemu ----------

class Punkt(ctypes.Structure):
    _fields_ = [("x", c_double), ("y", c_double)]


def _funkcja(biblioteka, nazwa, wynik, *argumenty):
    f = getattr(biblioteka, nazwa, None)
    if f is not None:
        f.restype, f.argtypes = wynik, argumenty
    return f


CG = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
CF = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
HI = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
try:
    SL = ctypes.CDLL("/System/Library/PrivateFrameworks/SkyLight.framework/SkyLight")
except OSError:
    SL = None

zrodlo_nowe = _funkcja(CG, "CGEventSourceCreate", c_void_p, c_int32)
zrodlo_bez_blokady = _funkcja(CG, "CGEventSourceSetLocalEventsSuppressionInterval", None, c_void_p, c_double)
mysz_nowa = _funkcja(CG, "CGEventCreateMouseEvent", c_void_p, c_void_p, c_uint32, Punkt, c_uint32)
klawisz_nowy = _funkcja(CG, "CGEventCreateKeyboardEvent", c_void_p, c_void_p, ctypes.c_uint16, c_bool)
kolko_nowe = _funkcja(CG, "CGEventCreateScrollWheelEvent2", c_void_p, c_void_p, c_uint32, c_uint32, c_int32, c_int32, c_int32)
ustaw_flagi = _funkcja(CG, "CGEventSetFlags", None, c_void_p, c_uint64)
ustaw_miejsce = _funkcja(CG, "CGEventSetLocation", None, c_void_p, Punkt)
ustaw_pole = _funkcja(CG, "CGEventSetIntegerValueField", None, c_void_p, c_uint32, c_int64)
ustaw_znaki = _funkcja(CG, "CGEventKeyboardSetUnicodeString", None, c_void_p, ctypes.c_ulong, c_void_p)
wyslij_publicznie = _funkcja(CG, "CGEventPostToPid", None, c_int32, c_void_p)
zwolnij = _funkcja(CF, "CFRelease", None, c_void_p)
pid_procesu = _funkcja(HI, "GetProcessPID", c_int32, c_void_p, POINTER(c_int32))
okno_elementu = _funkcja(HI, "_AXUIElementGetWindow", c_int32, c_void_p, POINTER(c_uint32))

element_z_numeru = _funkcja(HI, "_AXUIElementCreateWithRemoteToken", c_void_p, c_void_p)

wyslij = SL and _funkcja(SL, "SLEventPostToPid", None, c_int32, c_void_p)
ustaw_miejsce_w_oknie = SL and _funkcja(SL, "CGEventSetWindowLocation", None, c_void_p, Punkt)
wyslij_zapis = SL and _funkcja(SL, "SLPSPostEventRecordTo", c_int32, c_void_p, c_void_p)
przedni_proces = SL and _funkcja(SL, "_SLPSGetFrontProcess", c_int32, c_void_p)
ustaw_przod = SL and _funkcja(SL, "_SLPSSetFrontProcessWithOptions", c_int32, c_void_p, c_uint32, c_uint32)
polaczenie = SL and _funkcja(SL, "SLSMainConnectionID", c_uint32)
granice_okna = SL and _funkcja(SL, "SLSGetWindowBounds", c_int32, c_uint32, c_uint32, c_void_p)
wlasciciel_okna = SL and _funkcja(SL, "SLSGetWindowOwner", c_int32, c_uint32, c_uint32, POINTER(c_uint32))
psn_polaczenia = SL and _funkcja(SL, "SLSGetConnectionPSN", c_int32, c_uint32, c_void_p)
pulpity_okien = SL and _funkcja(SL, "SLSCopySpacesForWindows", c_void_p, c_uint32, c_int, c_void_p)
czynny_pulpit = SL and _funkcja(SL, "SLSGetActiveSpace", c_uint64, c_uint32)
rodzaj_pulpitu = SL and _funkcja(SL, "SLSSpaceGetType", c_int32, c_uint32, c_uint64)  # 0: zwykły, 4: program na pełnym ekranie


def dostepne() -> bool:
    return all((wyslij, ustaw_miejsce_w_oknie, wyslij_zapis, polaczenie, wlasciciel_okna, granice_okna, psn_polaczenia, okno_elementu, przedni_proces,
                ustaw_przod, pid_procesu))


class BrakOkna(RuntimeError):
    """Okna już nie ma albo aplikacja nie pozwala z nim pracować w tle."""


# ---------- okna ----------

def pulpit_okna(wid: int) -> int | None:
    if not pulpity_okien:
        return None
    okna_ = AppKit.NSArray.arrayWithObject_(wid)  # zmienna, nie wyrażenie: tablica musi przeżyć wywołanie
    lista = pulpity_okien(polaczenie(), 7, objc.pyobjc_id(okna_))
    if not lista:
        return None
    pulpity = list(objc.objc_object(c_void_p=lista))
    zwolnij(lista)
    return int(pulpity[0]) if pulpity else None


def okna(pid: int | None = None) -> list[dict]:
    """Zwykłe okna wszystkich pulpitów, od przedniego do tylnego: {wid, pid, aplikacja, tytul, ramka, widoczne}."""
    wynik = []
    for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionAll | Quartz.kCGWindowListExcludeDesktopElements, Quartz.kCGNullWindowID) or []:
        g = w["kCGWindowBounds"]
        if w["kCGWindowLayer"] != 0 or w.get("kCGWindowAlpha", 1) == 0 or g["Width"] < 60 or g["Height"] < 60:
            continue
        if pid is not None and w["kCGWindowOwnerPID"] != pid:
            continue
        wynik.append({"wid": int(w["kCGWindowNumber"]), "pid": int(w["kCGWindowOwnerPID"]), "aplikacja": str(w.get("kCGWindowOwnerName") or ""),
                      "tytul": str(w.get("kCGWindowName") or ""), "ramka": (g["X"], g["Y"], g["Width"], g["Height"]),
                      "widoczne": bool(w.get("kCGWindowIsOnscreen", False))})
    return wynik


def ramka_okna(wid: int) -> tuple[float, float, float, float]:
    r = (c_double * 4)()  # publiczna lista okien nie zna ramek okien z innych pulpitów
    if granice_okna(polaczenie(), wid, r) != 0 or r[2] <= 0:
        raise BrakOkna("Tego okna już nie ma.")
    return r[0], r[1], r[2], r[3]


def tytul_okna(wid: int) -> str | None:
    """Tytuł z listy okien: ułamek milisekundy i bez pytania programu, więc można pytać kilka razy na sekundę. None: system go nie podaje."""
    w = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionIncludingWindow, wid) or []
    return next((str(x["kCGWindowName"]) for x in w if int(x["kCGWindowNumber"]) == wid and x.get("kCGWindowName") is not None), None)


def numer_okna(el) -> int | None:
    wid = c_uint32()
    return wid.value if okno_elementu(objc.pyobjc_id(el), byref(wid)) == 0 and wid.value else None


def program(pid: int):
    aplikacja = AX.AXUIElementCreateApplication(pid)
    AX.AXUIElementSetMessagingTimeout(aplikacja, 0.5)
    return aplikacja


def okno_ax(pid: int, wid: int):
    """Okno w drzewie dostępności; None, gdy aplikacja go nie pokazuje."""
    for w in _atrybut(program(pid), "AXWindows") or []:
        if numer_okna(w) == wid:
            return w
    return _okno_z_innego_pulpitu(pid, wid)


def _okno_z_innego_pulpitu(pid: int, wid: int, limit_s: float = 0.4):
    """Lista okien aplikacji obejmuje tylko pulpit, na który patrzy użytkownik. Do okna z innego dochodzimy po numerze elementu."""
    if not element_z_numeru:
        return None
    koniec = time.time() + limit_s
    for numer in range(2000):
        if time.time() > koniec:
            return None
        znak = AppKit.NSData.dataWithBytes_length_(pid.to_bytes(4, "little") + bytes(4) + (0x636F636F).to_bytes(4, "little") + numer.to_bytes(8, "little"), 20)
        wsk = element_z_numeru(objc.pyobjc_id(znak))
        if not wsk:
            continue
        el = objc.objc_object(c_void_p=wsk)
        zwolnij(wsk)
        if numer_okna(el) == wid:
            okno = el if _atrybut(el, "AXRole") == "AXWindow" else _atrybut(el, "AXWindow")
            if okno is not None:
                return okno
    return None


def _punkt_ax(x: float, y: float):
    return AX.AXValueCreate(AX.kAXValueCGPointType, (x, y))


def postaw(pid: int, wid: int, x: float, y: float, najwiecej: tuple[float, float] | None = None, limit_s: float = 0.6) -> bool:
    """Przesuwa okno tak, żeby stało w tym miejscu, i pilnuje tego chwilę: program przy starcie lubi je jeszcze poprawić."""
    okno = okno_ax(pid, wid)
    if okno is None:
        return False
    spokojne, koniec = 0, time.time() + limit_s
    while time.time() < koniec and spokojne < 3:
        ox, oy, szer, wys = ramka_okna(wid)
        if najwiecej and (szer > najwiecej[0] or wys > najwiecej[1]):
            AX.AXUIElementSetAttributeValue(okno, "AXSize", AX.AXValueCreate(AX.kAXValueCGSizeType, (min(szer, najwiecej[0]), min(wys, najwiecej[1]))))
        if abs(ox - x) > 2 or abs(oy - y) > 2:
            AX.AXUIElementSetAttributeValue(okno, "AXPosition", _punkt_ax(x, y))
            spokojne = 0
        else:
            spokojne += 1
        time.sleep(0.03)
    ox, oy, _, _ = ramka_okna(wid)
    return abs(ox - x) <= 2 and abs(oy - y) <= 2


EKRAN_SOWY = 0x5357  # producent wirtualnego monitora, ten sam numer co ekran.NASZ


class PilnujOkien:
    """Włączenie i wyłączenie ekranu Sowy zmienia układ ekranów. Programy ustawiają wtedy swoje okna od nowa i potrafią wrócić do rozmiaru sprzed paru
    godzin: Safari z połowy ekranu robiło się samo na cały (2026-12-23). Straż pamięta, jak stały okna użytkownika, i odstawia te, które ruszył system.
    Okien Sowy (poza, czytane na bieżąco) nie dotyka, a okno, które użytkownik sam właśnie rusza, zostawia jemu."""

    def __init__(self, poza=(), po_s: float = 1.2):
        self.poza, self.po_s, self.koniec, self.odstawione = poza, po_s, threading.Event(), []

    def __enter__(self):
        self.start, self.byly, self.proby = time.time(), {}, {}
        ekrany = [Quartz.CGDisplayBounds(e) for e in Quartz.CGGetOnlineDisplayList(32, None, None)[1] or () if Quartz.CGDisplayVendorNumber(e) != EKRAN_SOWY]
        for o in okna():
            with contextlib.suppress(BrakOkna):
                x, y, szer, wys = ramka = ramka_okna(o["wid"])
                if o["wid"] not in self.poza and any(Quartz.CGRectContainsPoint(e, (x + szer / 2, y + wys / 2)) for e in ekrany):
                    self.byly[o["wid"]] = (o["pid"], ramka)
        self.watek = threading.Thread(target=self._pilnuj, daemon=True)
        self.watek.start()
        return self

    def _pilnuj(self):
        do = None
        while do is None or time.time() < do:
            if do is None and self.koniec.is_set():
                do = time.time() + self.po_s
            for wid, (pid, byla) in list(self.byly.items()):
                if wid in self.poza:   # Sowa wzięła je do siebie już po włączeniu ekranu: bez tego oba przestawiałyby je na zmianę
                    del self.byly[wid]
                    continue
                try:
                    if any(abs(a - b) > 2 for a, b in zip(ramka_okna(wid), byla)):
                        if self._sam_rusza(byla):
                            del self.byly[wid]
                        else:
                            self._odstaw(pid, wid, byla)
                except BrakOkna:
                    del self.byly[wid]
            time.sleep(0.03)

    def _sam_rusza(self, byla: tuple) -> bool:
        """Czy użytkownik sam zmienia to okno: trzyma przycisk albo od początku straży kliknął w pasek okna. Klik gdzie indziej o niczym nie świadczy."""
        stan = Quartz.kCGEventSourceStateHIDSystemState
        if Quartz.CGEventSourceButtonState(stan, Quartz.kCGMouseButtonLeft):
            return True
        p, (x, y, szer, _) = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None)), byla
        return x <= p.x <= x + szer and y <= p.y <= y + 60 and \
            Quartz.CGEventSourceSecondsSinceLastEventType(stan, Quartz.kCGEventLeftMouseDown) < time.time() - self.start

    def _odstaw(self, pid: int, wid: int, byla: tuple):
        self.proby[wid] = self.proby.get(wid, 0) + 1
        okno = okno_ax(pid, wid)
        if okno is None or self.proby[wid] > 5:  # program się upiera albo nie daje się ustawiać
            del self.byly[wid]
            return
        ustaw_ramke(okno, byla)
        self.odstawione.append(wid)

    def __exit__(self, *_):
        self.koniec.set()

    def poczekaj(self):
        self.koniec.set()
        self.watek.join()


def odkryj(pid: int):
    AX.AXUIElementSetAttributeValue(program(pid), "AXHidden", False)


def ukryty(pid: int) -> bool:
    return bool(_atrybut(program(pid), "AXHidden"))


def ukryj(pid: int, limit_s: float = 0.4) -> bool:
    """To samo co cmd+H. W ukrytym programie okna da się przestawić, wyjąć z Docka i schować w nim tak, że nic nie mignie."""
    AX.AXUIElementSetAttributeValue(program(pid), "AXHidden", True)
    koniec = time.time() + limit_s
    while not (jest := ukryty(pid)) and time.time() < koniec:
        time.sleep(0.01)
    return jest


def okna_ax(pid: int) -> dict[int, object]:
    """Okna, o których program sam teraz mówi: na tym pulpicie, w Docku i ukryte razem z programem. Zamkniętych tu nie ma, choć system dalej je wymienia."""
    return {wid: el for el in _atrybut(program(pid), "AXWindows") or [] if (wid := numer_okna(el))}


def mowi_o_oknach(pid: int) -> bool:
    """Czy program w ogóle odpowiada na pytanie o swoje okna. Brak odpowiedzi to nie to samo co brak okien."""
    return _atrybut(program(pid), "AXWindows") is not None


def na_widoku(pid: int) -> set[int]:
    """Okna programu, które użytkownik ma przed sobą albo na innym pulpicie. Zamknięte, schowane w Docku i ukryte razem z programem się nie liczą.
    Zamknięte poznajemy po tym, że program już o nim nie mówi: na liście systemu zostaje i nadal ma swój pulpit (Gemini, 2026-12-25)."""
    if ukryty(pid):
        return set()
    czynny, wynik = czynny_pulpit(polaczenie()) if czynny_pulpit else None, set()
    for o in okna(pid):
        wid = o["wid"]
        if o["widoczne"]:
            wynik.add(wid)
        elif (pulpit := pulpit_okna(wid)) is not None and pulpit != czynny and (el := okno_ax(pid, wid)) is not None and not _atrybut(el, "AXMinimized"):
            wynik.add(wid)
    return wynik


def przestaw(okno, x: float, y: float):
    """Od razu i bez sprawdzania: dla okna, które właśnie wyskoczyło tam, gdzie nie powinno."""
    AX.AXUIElementSetAttributeValue(okno, "AXPosition", _punkt_ax(x, y))


def ustaw_ramke(okno, ramka: tuple):
    rozmiar, miejsce = AX.AXValueCreate(AX.kAXValueCGSizeType, ramka[2:]), _punkt_ax(*ramka[:2])
    for co, ile in (("AXSize", rozmiar), ("AXPosition", miejsce), ("AXSize", rozmiar)):  # dwa razy, bo system przycina okno do ekranu, na którym stoi
        AX.AXUIElementSetAttributeValue(okno, co, ile)


def do_docka(pid: int, wid: int, limit_s: float = 1.2) -> bool:
    okno = okno_ax(pid, wid)
    if okno is None or AX.AXUIElementSetAttributeValue(okno, "AXMinimized", True) != 0:
        return False
    koniec = time.time() + limit_s
    while time.time() < koniec:
        if _atrybut(okno, "AXMinimized"):
            return True
        time.sleep(0.05)
    return False


def w_docku(pid: int, wid: int) -> bool:
    okno = okno_ax(pid, wid)
    return okno is not None and bool(_atrybut(okno, "AXMinimized"))


def z_docka(pid: int, wid: int):
    if (okno := okno_ax(pid, wid)) is not None:
        AX.AXUIElementSetAttributeValue(okno, "AXMinimized", False)


# ---------- oczy ----------

def zrzut(wid: int, najwiecej: tuple[int, int] = (1280, 900)) -> Image.Image:
    """Samo okno, także całkiem zasłonięte i na innym pulpicie, ok. 0,13 s. ScreenCaptureKit bywa szybszy, ale potrafi zaciąć się na minuty
    w całym systemie (patrz oko.py), a systemowe screencapture działa wtedy dalej. W tle liczy się pewność."""
    with tempfile.TemporaryDirectory() as katalog:
        plik = Path(katalog) / "okno.png"
        try:
            subprocess.run(["screencapture", "-x", "-o", "-l", str(wid), "-t", "png", str(plik)], check=True, timeout=5, capture_output=True)
            with Image.open(plik) as obraz:
                obraz = obraz.convert("RGB")
        except (OSError, subprocess.SubprocessError) as blad:
            ramka_okna(wid)  # zamknięte okno ma dać jasny powód, a nie „brak obrazu”
            raise BrakObrazu(f"screencapture: {blad}") from None
    obraz.thumbnail(najwiecej, Image.LANCZOS)
    return obraz


# ---------- ręce ----------

@functools.lru_cache(maxsize=256)
def chromium_w(sciezka: str) -> bool:
    # icudtl.dat wozi ze sobą każdy program na silniku Chromium: Chrome, Edge, Electron, CEF, także pod własną nazwą
    return any(True for wzor in ("*.framework/Resources/icudtl.dat", "*.framework/Versions/*/Resources/icudtl.dat")
               for _ in Path(sciezka, "Contents/Frameworks").glob(wzor))


@functools.lru_cache(maxsize=256)
def _chromium(pid: int, start: float) -> bool:
    apl = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    paczka = apl.bundleURL() if apl is not None else None
    return paczka is not None and chromium_w(paczka.path())


def chromium(pid: int) -> bool:
    apl = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    kiedy = apl.launchDate() if apl is not None else None
    return _chromium(pid, kiedy.timeIntervalSince1970() if kiedy is not None else 0.0)  # ten sam numer może dostać inny program


def przedni_pid() -> int | None:
    """Proces, do którego trafia teraz klawiatura użytkownika. AppKit bez pętli zdarzeń podaje stary stan, więc pytamy system."""
    psn, pid = (ctypes.c_uint8 * 8)(), c_int32()
    if przedni_proces(psn) != 0 or pid_procesu(psn, byref(pid)) != 0:
        return None
    return pid.value

_grupy = itertools.count(int(time.time()) % 1_000_000 + 1)
RUCH, KOLKO = 5, 22
PRZYCISKI = {"lewy": (1, 2, 6, 0), "prawy": (3, 4, 7, 1), "srodkowy": (25, 26, 27, 2)}  # wciśnięcie, puszczenie, przeciąganie, numer
P_KLIK, P_FAZA, P_PRZYCISK, P_RODZAJ, P_PID, P_OKNO, P_GRUPA, P_POD, P_PRZYJMIE = 1, 0, 3, 7, 40, 51, 58, 91, 92


@contextlib.contextmanager
def _zrodlo():
    z = zrodlo_nowe(1)
    zrodlo_bez_blokady(z, 0.0)  # bez tego system na ćwierć sekundy przestaje słuchać prawdziwej myszy i klawiatury
    try:
        yield z
    finally:
        zwolnij(z)


def _psn(pid: int, wid: int):
    cid, psn = c_uint32(), (ctypes.c_uint8 * 8)()
    if wlasciciel_okna(polaczenie(), wid, byref(cid)) != 0 or psn_polaczenia(cid, psn) != 0:
        raise BrakOkna("Tego okna już nie ma.")
    return psn


def _zapis(rodzaj: int, wid: int, kierunek: int = 0, klucz: bool = False):
    z = (ctypes.c_uint8 * 0xF8)()
    z[0x04], z[0x08], z[0x8A] = 0xF8, rodzaj, kierunek
    z[0x3C:0x40] = wid.to_bytes(4, "little")
    if klucz:
        z[0x3A] = 0x10
        z[0x20:0x30] = b"\xff" * 16
    return z


BEZ_OKIEN, OD_UZYTKOWNIKA = 0x400, 0x200
KAZDE_ZDARZENIE = 0xFFFFFFFF


def kursor() -> tuple[float, float]:
    p = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
    return p.x, p.y


def ustaw_kursor(x: float, y: float):
    Quartz.CGWarpMouseCursorPosition((x, y))
    Quartz.CGAssociateMouseAndMouseCursorPosition(True)  # bez tego system po przestawieniu przez ćwierć sekundy nie słucha prawdziwej myszy


def na_ekranie_sowy(x: float, y: float) -> bool:
    """Pytamy o sam monitor, a nie o zapamiętaną ramkę: gdy użytkownik podłączy w trakcie swój, układ się zmienia."""
    _, ekrany, ile = Quartz.CGGetDisplaysWithPoint((x, y), 4, None, None)
    return any(Quartz.CGDisplayVendorNumber(e) == EKRAN_SOWY for e in list(ekrany or ())[:ile])


class StrazKursora:
    """Program w tle potrafi sam przestawić prawdziwą mysz: Blender przy przeciąganiu ściąga ją do swojego okna i użytkownikowi kursor znikał na ekranie Sowy,
    którego nie widać (2026-12-25). Dopóki ten ekran świeci, kursor, który się na nim znajdzie, od razu wraca tam, gdzie był."""

    def __init__(self, co_s: float = 0.01):
        self.co_s, self.koniec, self.porwania, self.byl = co_s, threading.Event(), 0, None
        self.watek = threading.Thread(target=self._pilnuj, daemon=True)
        self.watek.start()

    def sprawdz(self):
        teraz = kursor()
        if not na_ekranie_sowy(*teraz):
            self.byl = teraz
        elif self.byl is not None:
            self.porwania += 1
            ustaw_kursor(*self.byl)

    def _pilnuj(self):
        while not self.koniec.wait(self.co_s):
            self.sprawdz()

    def zakoncz(self):
        self.koniec.set()
        self.watek.join(1)
        self.sprawdz()  # ekran zaraz zgaśnie: system przerzuciłby kursor w róg ekranu użytkownika


straz_kursora: StrazKursora | None = None


class Straz:
    """Pilnuje, żeby to, co robi Sowa, nie wyciągnęło niczego na wierzch: programy lubią same wychodzić przed inne przy starcie i przy nowym oknie.
    Gdy na przód wyjdzie program Sowy (moje(pid)), od razu wraca tam okno użytkownika. Gdy użytkownik sam się przełączy, straż idzie za nim.
    Pilnuje też pulpitu: macOS potrafi zjechać z filmu na pełnym ekranie na pulpit, na którym otworzyło się nowe okno."""

    def __init__(self, moje, po_s: float = 1.5):
        self.moje, self.po_s = moje, po_s
        self.koniec, self.oddane, self.powroty, self.tab = threading.Event(), 0, 0, 0.0

    def _zapamietaj(self):
        psn, pid = (ctypes.c_uint8 * 8)(), przedni_pid()
        if przedni_proces(psn) == 0 and pid:
            self.psn, self.pid, self.okno = psn, pid, okno_z_klawiatura(pid) or 0
            self.pulpit = self._pulpit()

    @staticmethod
    def _pulpit() -> int:
        return czynny_pulpit(polaczenie()) if czynny_pulpit else 0

    def _oddaj(self) -> bool:
        if self.psn is None:
            return False
        # okno z innego pulpitu pociągnęłoby użytkownika za sobą, wtedy oddajemy sam program
        tu = self.okno and pulpit_okna(self.okno) in (self.pulpit, None)
        return ustaw_przod(self.psn, self.okno if tu else 0, OD_UZYTKOWNIKA if tu else BEZ_OKIEN) == 0

    @staticmethod
    def _od(zdarzenie) -> float:
        return Quartz.CGEventSourceSecondsSinceLastEventType(Quartz.kCGEventSourceStateHIDSystemState, zdarzenie)

    def _sam_przeszedl(self, pid: int) -> bool:
        """Czy to użytkownik wybrał ten program, a nie program sam wyszedł na wierzch: cmd+tab, klik w jego okno albo w Docka, przejście na inny pulpit."""
        if time.time() - self.tab < 0.6 or self.oddane >= 4:
            return True
        if self.pulpit and self._pulpit() not in (self.pulpit, 0) and self._od(KAZDE_ZDARZENIE) < 1.0:
            return True
        if self._od(Quartz.kCGEventLeftMouseDown) > 0.6:
            return False
        p = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
        for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, Quartz.kCGNullWindowID) or []:
            g = w["kCGWindowBounds"]
            if g["X"] <= p.x < g["X"] + g["Width"] and g["Y"] <= p.y < g["Y"] + g["Height"] and w.get("kCGWindowAlpha", 1) > 0:
                if w["kCGWindowOwnerPID"] == pid or w.get("kCGWindowOwnerName") == "Dock":
                    return True
                if w["kCGWindowLayer"] == 0:
                    return False
        return False

    def __enter__(self):
        self.psn, self.pid, self.okno, self.pulpit = None, None, 0, 0
        self._zapamietaj()
        self.nasz_od_razu = bool(self.pid and self.moje(self.pid))  # użytkownik sam pracuje w tym programie: nie ma czego oddawać
        self.watek = threading.Thread(target=self._pilnuj, daemon=True)
        self.watek.start()
        return self

    def _pilnuj(self):
        do = None
        while do is None or time.time() < do:
            if do is None and self.koniec.is_set():
                do = time.time() + self.po_s
            if Quartz.CGEventSourceKeyState(Quartz.kCGEventSourceStateHIDSystemState, 48) and Quartz.CGEventSourceFlagsState(Quartz.kCGEventSourceStateHIDSystemState) & Quartz.kCGEventFlagMaskCommand:
                self.tab = time.time()
            pid = przedni_pid()
            if pid and pid != self.pid and not self.nasz_od_razu:
                if self.moje(pid) and not self._sam_przeszedl(pid):
                    self.oddane += self._oddaj()
                else:
                    self._zapamietaj()
            elif self.pulpit and self._pulpit() not in (self.pulpit, 0):  # 0: układ ekranów właśnie się zmienia i system chwilowo nie wie
                if self._od(KAZDE_ZDARZENIE) < 1.0 or self.powroty >= 3:
                    self._zapamietaj()  # użytkownik sam zmienił pulpit
                else:
                    self.powroty += 1
                    self._oddaj()
                    time.sleep(0.4)  # przejście między pulpitami trwa; w jego trakcie system podaje jeszcze ten drugi
            time.sleep(0.003)  # macOS zmienia pulpit po ok. 25 ms od wyjścia programu na wierzch, więc trzeba zdążyć wcześniej

    def __exit__(self, *_):
        self.koniec.set()

    def poczekaj(self):
        self.koniec.set()
        self.watek.join()


def okno_z_klawiatura(pid: int) -> int | None:
    aplikacja = AX.AXUIElementCreateApplication(pid)
    AX.AXUIElementSetMessagingTimeout(aplikacja, 0.3)
    okno = _atrybut(aplikacja, "AXFocusedWindow")
    return numer_okna(okno) if okno is not None else None


def _czynne(pid: int, wid: int) -> bool:
    """Czy aplikacja sama uważa się za czynną i to jest jej okno do klawiszy. AXFocusedWindow nie wystarcza: uśpiona aplikacja podaje tam ostatnie okno."""
    return bool(_atrybut(program(pid), "AXFrontmost")) and okno_z_klawiatura(pid) == wid


def _daj_klucz(psn, wid: int):
    for rodzaj in (1, 2):
        wyslij_zapis(psn, _zapis(rodzaj, wid, klucz=True))


def przygotuj(pid: int, wid: int):
    """Mówi aplikacji, że to okno jest czynne. Aplikacja użytkownika nie dostaje nic, więc jego klawiatura zostaje na miejscu."""
    psn, czynne = _psn(pid, wid), _czynne(pid, wid)
    wyslij_zapis(psn, _zapis(0x0D, wid, 1))
    time.sleep(0.05)
    if not czynne:  # bez tego strona w dopiero obudzonym oknie połyka pierwszy klik: bierze go za samo wybranie okna
        _daj_klucz(psn, wid)
        time.sleep(0.05)


def oddaj_klawiature(pid: int, wid: int, limit_s: float = 0.4) -> bool:
    """Robi z okna to, do którego aplikacja kieruje klawisze. Prawda dopiero, gdy aplikacja to potwierdzi."""
    if _czynne(pid, wid):
        return True
    psn = _psn(pid, wid)
    for _ in range(2):
        obecne = okno_z_klawiatura(pid)
        if obecne and obecne != wid:
            wyslij_zapis(psn, _zapis(0x0D, obecne, 2))
            time.sleep(0.12)
        wyslij_zapis(psn, _zapis(0x0D, wid, 1))
        time.sleep(0.12)
        _daj_klucz(psn, wid)
        koniec = time.time() + limit_s
        while time.time() < koniec:
            if _czynne(pid, wid):
                return True
            time.sleep(0.02)
    return False


def uspij(pid: int, wid: int):
    """Po pracy: aplikacja w tle przestaje uważać się za czynną. Inaczej dalej migałaby kursorem w oknie, w którym nikt nie pisze."""
    if przedni_pid() != pid and _atrybut(program(pid), "AXFrontmost"):
        wyslij_zapis(_psn(pid, wid), _zapis(0x0D, wid, 2))


def na_wierzch(pid: int, wid: int):
    """Oddaje użytkownikowi jego okno w programie, w którym pracuje też Sowa: przed jej okno i z klawiaturą."""
    okno = okno_ax(pid, wid)
    if okno is not None:
        AX.AXUIElementPerformAction(okno, "AXRaise")
    oddaj_klawiature(pid, wid)


# ---------- okno pod zwykłym kursorem ----------

def _lista_okien() -> list:
    return Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements, Quartz.kCGNullWindowID) or []


def element_pod(x: float, y: float):
    """To, co według drzewa dostępności leży w tym punkcie ekranu; None, gdy program nic o tym nie mówi."""
    system = AX.AXUIElementCreateSystemWide()
    AX.AXUIElementSetMessagingTimeout(system, 0.3)
    blad, el = AX.AXUIElementCopyElementAtPosition(system, x, y, None)
    return el if blad == 0 else None


def _okno_z(el):
    return None if el is None else el if _atrybut(el, "AXRole") == "AXWindow" else _atrybut(el, "AXWindow")


def _okno_pod(x: float, y: float):
    """Okno, do którego według drzewa dostępności należy to, co leży w tym punkcie. Ikona Docka i baner powiadomienia nie mają okna albo mają cudze."""
    return _okno_z(element_pod(x, y))


def czyj(el) -> set[int]:
    """Programy, do których należy element: jego własny i ten, w którego oknie stoi. Stronę w Safari trzyma osobny proces."""
    return {_pid_elementu(e) for e in (el, _okno_z(el)) if e is not None} - {0}


def da_sie(el, czynnosc: str) -> bool:
    """Czy element da się tak ruszyć przez dostępność. Pozycja z podmenu nie: naciśnięcie jej nie rozwija, a tylko zamyka menu."""
    AX.AXUIElementSetMessagingTimeout(el, 0.5)   # menu odpowiada na naciśnięcie dopiero, gdy się zamknie
    blad, czynnosci = AX.AXUIElementCopyActionNames(el, None)
    if blad != 0 or czynnosc not in (czynnosci or []):
        return False
    return _atrybut(el, "AXRole") != "AXMenuItem" or not _atrybut(el, "AXChildren")


def _pid_elementu(el) -> int:
    blad, pid = AX.AXUIElementGetPid(el, None)
    return pid if blad == 0 else 0


def _glowne(okno) -> bool:
    return _atrybut(okno, "AXMain") is not False


def _zwykly(pid: int) -> bool:
    a = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    return a is not None and a.activationPolicy() == 0


def _wysun(okno, pid: int):
    AX.AXUIElementPerformAction(okno, "AXRaise")
    AX.AXUIElementSetAttributeValue(okno, "AXMain", True)
    AX.AXUIElementSetAttributeValue(program(pid), "AXFrontmost", True)


def _pod_punktem(x: float, y: float) -> tuple[int, int, int, bool] | None:
    """Pierwsze od góry okno w tym miejscu: (numer, pid, warstwa, czy to przednie okno swojego programu). Przezroczyste nakładki systemu przepuszczają mysz."""
    programy = set()
    for w in _lista_okien():
        if not w.get("kCGWindowAlpha", 1) or w.get("kCGWindowOwnerName") in PRZEZROCZYSTE:
            continue
        g, pid, warstwa = w["kCGWindowBounds"], int(w["kCGWindowOwnerPID"]), int(w["kCGWindowLayer"])
        if g["X"] <= x < g["X"] + g["Width"] and g["Y"] <= y < g["Y"] + g["Height"]:
            return int(w["kCGWindowNumber"]), pid, warstwa, pid not in programy
        if warstwa == 0:
            programy.add(pid)
    return None


def jedno_okno(x0: float, y0: float, x1: float, y1: float) -> bool:
    """Czy oba miejsca leżą teraz na tym samym oknie."""
    a, b = _pod_punktem(x0, y0), _pod_punktem(x1, y1)
    return a is not None and b is not None and a[0] == b[0]


def wyciagnij(x: float, y: float, limit_s: float = 0.6) -> bool:
    """Klik w okno, które nie jest na przedzie, macOS zwykle zużywa na samo wyciągnięcie go na wierzch: film nie wszedł na pełny ekran, a Sowa
    powiedziała, że wszedł (22.12.2026). Dlatego najpierw wychodzi okno, a dopiero potem idzie klik. Menu, Dock i dymki leżą na innych warstwach
    i same przyjmują pierwszy klik. Fałsz: po wyciągnięciu leży tam już co innego."""
    cel = _pod_punktem(x, y)
    if cel is None or not dostepne():
        return True
    wid, pid, warstwa, przednie = cel
    ten_sam = pid == przedni_pid()
    if warstwa or ten_sam and przednie or not _zwykly(pid):
        return True
    okno = _okno_pod(x, y)
    if okno is None or _pid_elementu(okno) != pid or ten_sam and _glowne(okno):
        return True
    _wysun(okno, pid)
    koniec = time.time() + limit_s
    while (teraz := _pod_punktem(x, y)) is None or not teraz[3] or przedni_pid() != pid:
        if time.time() > koniec:
            break
        time.sleep(0.01)
    return teraz is not None and teraz[0] == wid


def _mysz(zrodlo, pid, wid, typ, ekran, w_oknie, przycisk=0, ktory=0, faza=0, rodzaj=3, grupa=0, flagi=0):
    z = mysz_nowa(zrodlo, typ, Punkt(*ekran), przycisk)
    ustaw_flagi(z, flagi)
    ustaw_miejsce_w_oknie(z, Punkt(*w_oknie))
    for pole, wartosc in ((P_FAZA, faza), (P_KLIK, ktory), (P_PRZYCISK, przycisk), (P_RODZAJ, rodzaj), (P_PID, pid), (P_OKNO, wid), (P_GRUPA, grupa),
                          (P_POD, wid), (P_PRZYJMIE, wid)):
        ustaw_pole(z, pole, wartosc)
    wyslij(pid, z)
    zwolnij(z)


def klik(pid: int, wid: int, x: float, y: float, przycisk: str = "lewy", ile: int = 1, flagi: int = 0, z_przodu: bool = False):
    """Klik w punkt okna (w punktach, od lewego górnego rogu okna). z_przodu: program jest na wierzchu i to do niego idzie klawiatura, więc nie ma
    go na co przygotowywać, a jego dymek albo lista podpowiedzi schowałyby się, gdyby dostały klawiaturę."""
    ox, oy, _, _ = ramka_okna(wid)
    ekran, tu, poza = (ox + x, oy + y), (x, y), (-1.0, -1.0)
    dol, gora, _, numer = PRZYCISKI[przycisk]
    if not z_przodu:
        przygotuj(pid, wid)
    grupa = next(_grupy)
    with _zrodlo() as zr:
        _mysz(zr, pid, wid, RUCH, ekran, tu, faza=2, grupa=grupa, flagi=flagi)
        time.sleep(0.015)
        # Rozgrzewka poza oknem: Chrome i Electron uznają potem następny klik za prawdziwy gest. Zwykły program oddałby ją ostatnio klikniętemu
        # widokowi (płótno dostawało kreskę spoza siebie), więc tylko dla nich.
        if przycisk == "lewy" and chromium(pid) and not (z_przodu and okno_z_klawiatura(pid) != wid):
            _mysz(zr, pid, wid, dol, poza, poza, 0, 1, 1, grupa=grupa)
            time.sleep(0.001)
            _mysz(zr, pid, wid, gora, poza, poza, 0, 1, 2, grupa=grupa)
            time.sleep(0.1)
        with _trzymane(zr, pid, flagi):
            for n in range(1, ile + 1):
                _mysz(zr, pid, wid, dol, ekran, tu, numer, n, 3, grupa=grupa, flagi=flagi)
                time.sleep(0.028)
                _mysz(zr, pid, wid, gora, ekran, tu, numer, n, 3, grupa=grupa, flagi=flagi)
                time.sleep(0.05)


def najedz(pid: int, wid: int, x: float, y: float):
    ox, oy, _, _ = ramka_okna(wid)
    with _zrodlo() as zr:
        _mysz(zr, pid, wid, RUCH, (ox + x, oy + y), (x, y), faza=2, grupa=next(_grupy))


def przeciagnij(pid: int, wid: int, x0: float, y0: float, x1: float, y1: float, flagi: int = 0, z_przodu: bool = False) -> bool:
    """Fałsz: program sięgnął przy tym po prawdziwą mysz. Taki czyta jej położenie, a nie nasze zdarzenia, więc przeciągnięcie pewnie nie wyszło."""
    ox, oy, _, _ = ramka_okna(wid)
    bylo = straz_kursora.porwania if straz_kursora else 0
    dol, gora, ciagnij, _ = PRZYCISKI["lewy"]
    if not z_przodu:
        przygotuj(pid, wid)
    grupa = next(_grupy)
    with _zrodlo() as zr:
        def zd(typ, x, y, faza):
            _mysz(zr, pid, wid, typ, (ox + x, oy + y), (x, y), 0, int(typ != RUCH), faza, 0, grupa, flagi)
        with _trzymane(zr, pid, flagi):
            zd(RUCH, x0, y0, 2)
            time.sleep(0.03)
            zd(dol, x0, y0, 3)
            for i in range(1, 13):
                time.sleep(0.016)
                zd(ciagnij, x0 + (x1 - x0) * i / 12, y0 + (y1 - y0) * i / 12, 3)
            time.sleep(0.05)
            zd(gora, x1, y1, 3)
    if straz_kursora is None:
        return True
    time.sleep(0.12)  # program z ciężkim obrazem dochodzi do końca przeciągania z opóźnieniem
    return straz_kursora.porwania == bylo


def _kolko(zr, pid: int, wid: int, ekran, w_oknie, dy: int, dx: int = 0, flagi: int = 0, w_pikselach: bool = False):
    z = kolko_nowe(zr, 0 if w_pikselach else 1, 2, dy, dx, 0)
    ustaw_miejsce(z, Punkt(*ekran))
    ustaw_miejsce_w_oknie(z, Punkt(*w_oknie))
    ustaw_flagi(z, flagi)
    for pole, wartosc in ((P_OKNO, wid), (P_POD, wid), (P_PRZYJMIE, wid), (P_PID, pid)):
        ustaw_pole(z, pole, wartosc)
    wyslij(pid, z)
    zwolnij(z)


def kolko(pid: int, wid: int, x: float, y: float, dy: int, dx: int = 0, w_pikselach: bool = False):
    """Jedno zdarzenie kółka w tym miejscu okna, bez najeżdżania."""
    ox, oy, _, _ = ramka_okna(wid)
    with _zrodlo() as zr:
        _kolko(zr, pid, wid, (ox + x, oy + y), (x, y), dy, dx, w_pikselach=w_pikselach)


def przewin(pid: int, wid: int, x: float, y: float, kierunek: str, ile: int = 3, flagi: int = 0):
    """O tyle ząbków kółka, w tym miejscu okna."""
    ox, oy, _, _ = ramka_okna(wid)
    ile = max(1, min(30, int(ile)))
    dy, dx = {"up": 1, "down": -1}.get(kierunek, 0), {"left": 1, "right": -1}.get(kierunek, 0)
    najedz(pid, wid, x, y)
    time.sleep(0.02)
    with _zrodlo() as zr, _trzymane(zr, pid, flagi):
        while ile > 0:
            porcja = min(5, ile)
            ile -= porcja
            _kolko(zr, pid, wid, (ox + x, oy + y), (x, y), dy * porcja, dx * porcja, flagi)
            time.sleep(0.03)


def _klawisz(zrodlo, pid, kod, wcisniety, flagi=0, znaki=""):
    z = klawisz_nowy(zrodlo, kod, wcisniety)
    ustaw_flagi(z, flagi)
    if znaki:
        dane = znaki.encode("utf-16-le")
        ustaw_znaki(z, len(dane) // 2, dane)
    ustaw_pole(z, P_PID, pid)
    wyslij(pid, z)
    zwolnij(z)


def _pusc_modyfikatory(zr, pid: int):
    """Program, który sam pamięta modyfikatory (Blender), przy każdym przebudzeniu przepisuje je z ostatniego zdarzenia. Gdy użytkownik trzymał wtedy Command
    w innym programie, „monkey” wpisane przez Sowę było cmd+O, cmd+N i tak dalej (2026-12-25). Jedno zdarzenie o zmianie, bez żadnej flagi, czyści wszystkie."""
    _klawisz(zr, pid, 55, False, 0)


@contextlib.contextmanager
def _trzymane(zr, pid: int, flagi: int):
    """Tylko te modyfikatory, naprawdę wciśnięte w tym programie na czas akcji (rece.trzymane)."""
    _pusc_modyfikatory(zr, pid)
    with rece.trzymane(flagi, lambda kod, wcisniety, razem: _klawisz(zr, pid, kod, wcisniety, razem)):
        yield


def pisz(pid: int, tekst: str, miekko: bool = False, po_znaku: bool = False, pauza_s: float = rece.PAUZA_ZNAKU_S):
    """Pisze tam, gdzie aplikacja ma teraz fokus. Najpierw oddaj_klawiature() albo klik w pole. miekko: nowa linia przez shift+Enter.
    po_znaku: dla programu, który sam czyta klawiaturę (rece.kawalki)."""
    flagi = Quartz.kCGEventFlagMaskShift if miekko else 0
    with _zrodlo() as zr:
        _pusc_modyfikatory(zr, pid)
        for i, linia in enumerate(tekst.split("\n")):
            if i:
                with _trzymane(zr, pid, flagi):
                    _klawisz(zr, pid, 36, True, flagi)
                    _klawisz(zr, pid, 36, False, flagi)
                time.sleep(0.01)
            for kod, znaki in rece.kawalki(linia, po_znaku):
                for wcisniety in (True, False):
                    _klawisz(zr, pid, kod, wcisniety, 0, znaki)
                time.sleep(pauza_s if po_znaku else 0.01)


def klawisze(pid: int, skrot: str):
    glowny, flagi = rece.rozbierz_skrot([skrot])
    with _zrodlo() as zr, _trzymane(zr, pid, flagi):
        for wcisniety in (True, False):
            _klawisz(zr, pid, glowny, wcisniety, flagi)
            time.sleep(0.01)


# ---------- co jest w oknie ----------

CHCE = ("AXRole", "AXSubrole", "AXTitle", "AXDescription", "AXValue", "AXPosition", "AXSize", "AXChildren", "AXEnabled", "AXFocused",
        "AXPlaceholderValue", "AXSelected", "AXHelp")
DO_RUSZENIA = {**ROLA_PL, "AXTextArea": "pole tekstowe", "AXSlider": "suwak", "AXRow": "wiersz", "AXCell": "komórka", "AXMenuItem": "pozycja menu",
               "AXIncrementor": "licznik", "AXSwitch": "przełącznik", "AXColorWell": "kolor", "AXImage": "obraz"}
POLA = {"AXTextField", "AXTextArea", "AXComboBox", "AXSearchField"}
LISTY = {"AXTable", "AXOutline", "AXList", "AXBrowser"}
PRZELACZNIKI = {"AXCheckBox", "AXRadioButton", "AXSwitch", "AXDisclosureTriangle"}
_wlaczone: dict[int, str] = {}  # programy, którym włączyliśmy drzewo stron; po pracy wraca, jak było
_budzone: set[int] = set()  # okna, w których czekaliśmy już na przebudzenie strony


_NIE_MA = {AX.kAXErrorNoValue, AX.kAXErrorAttributeUnsupported, AX.kAXErrorInvalidUIElement}       # „nie mam tego”, a nie „nie odpowiem”


def _wiele(el, chce: tuple = CHCE, bledy: set | None = None) -> dict:
    """bledy: gdy podane, dostaje nazwy właściwości, o które program nie odpowiedział, choć mogą tam być; "" to cały element."""
    blad, wartosci = AX.AXUIElementCopyMultipleAttributeValues(el, chce, 0, None)
    if blad != 0 or wartosci is None:
        if bledy is not None and blad not in _NIE_MA:
            bledy.add("")
        return {}
    if bledy is not None:
        bledy |= {n for n, w in zip(chce, wartosci) if isinstance(w, AX.AXValueRef) and AX.AXValueGetType(w) == AX.kAXValueAXErrorType and AX.AXValueGetValue(w, AX.kAXValueAXErrorType, None)[1] not in _NIE_MA}
    return {n: w for n, w in zip(chce, wartosci) if not (isinstance(w, AX.AXValueRef) and AX.AXValueGetType(w) == AX.kAXValueAXErrorType)}


def _tekst(wartosc) -> str:
    return " ".join(wartosc.split()) if isinstance(wartosc, str) else ""


def _miejsce(w: dict):
    if "AXPosition" not in w or "AXSize" not in w:
        return None
    ok1, p = AX.AXValueGetValue(w["AXPosition"], AX.kAXValueCGPointType, None)
    ok2, r = AX.AXValueGetValue(w["AXSize"], AX.kAXValueCGSizeType, None)
    return (p.x, p.y, r.width, r.height) if ok1 and ok2 else None


def miejsce_elementu(el) -> tuple[float, float, float, float] | None:
    """Gdzie element jest teraz (w punktach ekranu); None, gdy już go nie ma."""
    return _miejsce(_wiele(el))


def pokaz_drzewo(pid: int, okno):
    """Chrome i programy na Electronie pokazują zawartość stron dopiero na prośbę."""
    if pid in _wlaczone or not chromium(pid):
        return
    apl = program(pid)
    _wlaczone[pid] = ""
    if AX.AXUIElementSetAttributeValue(apl, "AXManualAccessibility", True) == 0:
        _wlaczone[pid] = "AXManualAccessibility"
    elif not _atrybut(apl, "AXEnhancedUserInterface"):
        # Chrome odpowiada błędem, a i tak to włącza, tylko dopiero po dwóch sekundach spokoju. Druga prośba liczyłaby je od nowa.
        AX.AXUIElementSetAttributeValue(apl, "AXEnhancedUserInterface", True)
        _wlaczone[pid] = "AXEnhancedUserInterface" if _atrybut(apl, "AXEnhancedUserInterface") else ""
    koniec = time.time() + 4
    while _wlaczone[pid] and time.time() < koniec and not _jest_strona(okno):
        time.sleep(0.1)


def _jest_strona(el, glebokosc: int = 0) -> bool:
    for d in _atrybut(el, "AXChildren") or []:
        if _atrybut(d, "AXRole") == "AXWebArea":
            return bool(_atrybut(d, "AXChildren"))
        if glebokosc < 12 and _jest_strona(d, glebokosc + 1):
            return True
    return False


def adres_z_drzewa(okno, najwiecej: int = 400) -> str:
    """Adres strony w tym oknie, szukany od góry: pytanie „co jest pod tym punktem” nie działa, gdy okno stoi poza ekranem albo na innym biurku."""
    kolejka = [okno]
    for el in kolejka:                       # rośnie w trakcie
        if _atrybut(el, "AXRole") == "AXWebArea":
            return str(_atrybut(el, "AXURL") or "")
        kolejka += list(_atrybut(el, "AXChildren") or [])[:max(0, najwiecej - len(kolejka))]
    return ""


def schowaj_drzewa():
    for pid, nazwa in _wlaczone.items():
        if nazwa == "AXEnhancedUserInterface":  # spowalnia Chrome'a, więc nie zostaje po nas
            AX.AXUIElementSetAttributeValue(program(pid), nazwa, False)
    _wlaczone.clear()


def przeczytaj(pid: int, wid: int, limit_s: float = 1.5, najwiecej: int = 6000, slad: dict | None = None) -> tuple[list[dict], list[str]]:
    """(rzeczy, w które da się kliknąć albo coś wpisać; teksty okna po kolei). Ramki w punktach, od lewego górnego rogu okna.
    slad: gdy podany, dostaje „adresy” wszystkich stron w oknie, z ramkami w środku włącznie, „uciete”, gdy odczyt nie objął całego okna, „haslo”, gdy jest w nim pole na hasło, „pola”: nazwy i podpowiedzi wszystkich pól, i „gluche”, gdy jest w nim wielka pusta grupa."""
    okno = okno_ax(pid, wid)
    if okno is None:
        return [], []
    pokaz_drzewo(pid, okno)
    ox, oy, szer, wys = ramka_okna(wid)
    if chromium(pid):  # pytanie o punkt na stronie każe zasłoniętemu Chrome'owi najpierw odświeżyć to, co podaje
        AX.AXUIElementCopyElementAtPosition(program(pid), ox + szer / 2, oy + wys / 2, None)
    elementy, teksty, koniec, ile, gluche = [], [], time.time() + limit_s, 0, False

    def idz(el, glebokosc: int, wlasciciel: dict | None, www: bool = False):
        nonlocal ile, gluche
        if ile >= najwiecej or time.time() > koniec or glebokosc > 70:
            if slad is not None:
                slad["uciete"] = True
            return
        ile += 1
        bledy: set | None = None if slad is None else set()
        w = _wiele(el, CHCE, bledy) if bledy is not None else _wiele(el)
        rola = str(w.get("AXRole") or "")
        if bledy and (bledy & {"", "AXRole", "AXChildren"} or rola in POLA and bledy & {"AXSubrole", "AXTitle", "AXDescription", "AXPlaceholderValue", "AXHelp", "AXPosition", "AXSize"}):
            slad["uciete"] = True            # nie odpowiedział, a dalej jest w oknie: pod nim może być wszystko, a pole może być na hasło
        if slad is not None and w.get("AXSubrole") == "AXSecureTextField":
            slad["haslo"] = True             # także takie, które nie mówi, gdzie stoi, więc nie trafi na listę rzeczy
        if slad is not None and rola in POLA:
            slad.setdefault("pola", []).extend(filter(None, map(_tekst, map(w.get, ("AXTitle", "AXDescription", "AXPlaceholderValue", "AXHelp")))))
        if slad is not None and rola == "AXWebArea":
            slad.setdefault("adresy", []).append(adres := str(_atrybut(el, "AXURL") or ""))
            slad["uciete"] = slad.get("uciete", False) or not adres
        if rola in ("AXMenuBar", "AXScrollBar", "AXSplitter"):
            return
        wartosc = w.get("AXValue")
        nazwa = _tekst(w.get("AXTitle")) or _tekst(w.get("AXDescription"))
        if rola == "AXStaticText":
            t = _tekst(wartosc) or nazwa
            if t:
                if not teksty or teksty[-1] != t:
                    teksty.append(t)
                if wlasciciel is not None and len(wlasciciel["srodek"]) < 160:
                    wlasciciel["srodek"] = f"{wlasciciel['srodek']} {t}".strip()
            return
        if rola in DO_RUSZENIA and (rola != "AXImage" or nazwa) and (rola != "AXCell" or wlasciciel is None):
            m = _miejsce(w)
            if m and m[2] >= 3 and m[3] >= 3:
                x, y = m[0] - ox, m[1] - oy
                haslo = str(w.get("AXSubrole") or "") == "AXSecureTextField"
                e = {"el": el, "rola": rola, "nazwa": nazwa or PODROLA_PL.get(str(w.get("AXSubrole") or ""), ""), "podpowiedz": _tekst(w.get("AXPlaceholderValue")) or _tekst(w.get("AXHelp")), "podrola": str(w.get("AXSubrole") or ""),
                     "srodek": "", "ramka": (x, y, m[2], m[3]), "widac": 0 <= x + m[2] / 2 < szer and 0 <= y + m[3] / 2 < wys, "haslo": haslo,
                     "wartosc": None if haslo else wartosc if isinstance(wartosc, (str, int, float)) else None, "wlaczony": w.get("AXEnabled") is not False,
                     "fokus": bool(w.get("AXFocused")), "wybrany": bool(w.get("AXSelected")), "www": www}
                elementy.append(e)
                if rola in POLA and not haslo and isinstance(wartosc, str) and wartosc.strip():
                    teksty.append(_tekst(wartosc)[:4000])
                wlasciciel = e
        dzieci = w.get("AXChildren") or []
        if not dzieci and rola in ("AXGroup", "AXScrollArea") and not www:
            m = _miejsce(w)
            gluche = gluche or bool(m and m[2] >= 200 and m[3] >= 150)
        if rola in LISTY and len(dzieci) > 60:  # skrzynka z tysiącami listów: czytamy to, co widać
            widac = _atrybut(el, "AXVisibleRows") or _atrybut(el, "AXVisibleChildren")
            if slad is not None and not widac:
                slad["uciete"] = True
            dzieci = widac or list(dzieci)[:60]
        for d in dzieci:
            idz(d, glebokosc + 1, wlasciciel, www or rola == "AXWebArea")

    idz(okno, 0, None)
    # Strona w Safari i w programach na jego silniku budzi się dopiero na pierwsze pytanie i odpowiada od następnego: do tego czasu jest wielką pustą grupą.
    if gluche and wid not in _budzone:
        _budzone.add(wid)
        do = time.time() + 1
        while gluche and time.time() < do:
            time.sleep(0.05)
            elementy, teksty, koniec, ile, gluche = [], [], time.time() + limit_s, 0, False
            if slad is not None:
                slad.clear()
            idz(okno, 0, None)
    if slad is not None:
        slad["gluche"] = gluche              # wielka pusta grupa: w przeglądarce strona, która jeszcze nie mówi, a gdzie indziej zwykle po prostu plansza gry
    return elementy, teksty


def fokus(pid: int) -> dict | None:
    """Gdzie w tej aplikacji trafią klawisze."""
    el = _atrybut(program(pid), "AXFocusedUIElement")
    if el is None:
        return None
    w = _wiele(el)
    haslo = str(w.get("AXSubrole") or "") == "AXSecureTextField"
    m = _miejsce(w)
    return {"el": el, "rola": str(w.get("AXRole") or ""), "podrola": str(w.get("AXSubrole") or ""), "www": w_stronie(el), "haslo": haslo, "wysokosc": m[3] if m else 0, "nazwa": _tekst(w.get("AXTitle")) or _tekst(w.get("AXDescription")) or _tekst(w.get("AXPlaceholderValue")),
            "wartosc": w.get("AXValue") if isinstance(w.get("AXValue"), str) and not haslo else None}


def opisz(el) -> tuple[str, str, str]:
    """(nazwa, rola, podrola) elementu w tej chwili: przycisk mikrofonu potrafi po wpisaniu tekstu stać się przyciskiem wysyłania."""
    w = _wiele(el)
    return _tekst(w.get("AXTitle")) or _tekst(w.get("AXDescription")), str(w.get("AXRole") or ""), str(w.get("AXSubrole") or "")


def domyslny_przycisk(pid: int, wid: int) -> str:
    """Nazwa przycisku, który w tym oknie naciska Enter; pusta, gdy takiego nie ma."""
    okno = okno_ax(pid, wid)
    el = _atrybut(okno, "AXDefaultButton") if okno is not None else None
    return (opisz(el)[0] or t("bez nazwy")) if el is not None else ""


def nazwa_w_punkcie(pid: int, wid: int, x: float, y: float) -> tuple[str, str]:
    """(rola, nazwa) tego, co aplikacja ma w tym punkcie okna, albo najbliższego nazwanego rodzica. Bez nazwy: sama rola. Puste, gdy nic nie mówi."""
    ox, oy, _, _ = ramka_okna(wid)
    blad, el = AX.AXUIElementCopyElementAtPosition(program(pid), ox + x, oy + y, None)
    pierwsza = ""
    for _ in range(4):
        if blad != 0 or el is None or numer_okna(el) not in (wid, None):
            return pierwsza, ""
        w = _wiele(el)
        pierwsza = pierwsza or str(w.get("AXRole") or "")
        if nazwa := _tekst(w.get("AXTitle")) or _tekst(w.get("AXDescription")) or (_tekst(w.get("AXValue")) if w.get("AXRole") == "AXStaticText" else ""):
            return str(w.get("AXRole") or ""), nazwa[:120]
        el = _atrybut(el, "AXParent")
        if el is None or _atrybut(el, "AXRole") in ("AXWindow", "AXWebArea", "AXApplication"):
            break
    return pierwsza, ""


def _sciezka_z(adres) -> str:
    """Ścieżka z adresu pliku. Finder podaje sam numer („file:///.file/id=…”), więc rozwija go system."""
    url = adres if hasattr(adres, "filePathURL") else AppKit.NSURL.URLWithString_(adres) if isinstance(adres, str) and adres.startswith("file:") else None
    plik = url.filePathURL() if url is not None and url.isFileURL() else None
    return str(plik.path() or "") if plik is not None else ""


def plik_elementu(el) -> str:
    """Który plik pokazuje ten element Findera: on sam, coś w jego środku (wiersz listy) albo obok (ikona w komórce). Pusto, gdy program tego nie mówi."""
    def szukaj(e, glebiej: int) -> str:
        if plik := _sciezka_z(_atrybut(e, "AXURL")):
            return plik
        return next((p for d in (_atrybut(e, "AXChildren") or [])[:8] if (p := szukaj(d, glebiej - 1))), "") if glebiej else ""
    if plik := szukaj(el, 3):
        return plik
    rodzic = _atrybut(el, "AXParent")
    return szukaj(rodzic, 2) if rodzic is not None and _atrybut(rodzic, "AXRole") in ("AXCell", "AXRow") else ""


def plik_w_punkcie(pid: int, wid: int, x: float, y: float) -> str:
    ox, oy, _, _ = ramka_okna(wid)
    blad, el = AX.AXUIElementCopyElementAtPosition(program(pid), ox + x, oy + y, None)
    return plik_elementu(el) if blad == 0 and el is not None and numer_okna(el) in (wid, None) else ""


def dokument_okna(pid: int, wid: int) -> str:
    """Ścieżka pliku otwartego w tym oknie, także strony spod file://. Pusto: strona z internetu, okno bez pliku albo program, który o tym nie mówi."""
    okno = okno_ax(pid, wid)
    return _sciezka_z(_atrybut(okno, "AXDocument")) if okno is not None else ""


def nacisnij(el, czynnosc: str = "AXPress") -> bool:
    """Naciska element przez drzewo dostępności: bez myszy, fokusu i widocznego okna."""
    blad, czynnosci = AX.AXUIElementCopyActionNames(el, None)
    if blad != 0 or czynnosc not in (czynnosci or []):
        return False
    # część aplikacji zgłasza błąd, choć akcję wykonała; o tym, czy zadziałało, i tak mówi zrzut
    return AX.AXUIElementPerformAction(el, czynnosc) in (0, -25204, -25205, -25200)


def wstaw(el, tekst: str, zastap: bool) -> bool:
    """Wpisuje tekst przez drzewo dostępności: gdy klawiatura jest zajęta albo pole nie przyjęło klawiszy."""
    atrybut = "AXValue" if zastap else "AXSelectedText"
    blad, mozna = AX.AXUIElementIsAttributeSettable(el, atrybut, None)
    return blad == 0 and bool(mozna) and AX.AXUIElementSetAttributeValue(el, atrybut, tekst) == 0


def zaznacz_wszystko(pid: int) -> bool:
    """Zaznacza całą zawartość pola z fokusem bez skrótu z menu. Prawda, gdy aplikacja to potwierdzi."""
    f = fokus(pid)
    if f is None or f["wartosc"] is None:
        return False
    dlugosc = len(f["wartosc"].encode("utf-16-le")) // 2
    if not dlugosc:
        return True
    if AX.AXUIElementSetAttributeValue(f["el"], "AXSelectedTextRange", AX.AXValueCreate(AX.kAXValueCFRangeType, (0, dlugosc))) != 0:
        return False
    zaznaczone = _atrybut(f["el"], "AXSelectedText")
    return isinstance(zaznaczone, str) and len(zaznaczone.encode("utf-16-le")) // 2 == dlugosc


# ---------- menu ----------

KLAWISZE_MENU = {"return": (36,), "delete": (51,), "escape": (53,), "tab": (48,), "left": (123,), "right": (124,), "down": (125,), "up": (126,), "space": (49,)}


W_MENU = ("AXRole", "AXChildren", "AXMenuItemCmdChar", "AXMenuItemCmdVirtualKey", "AXMenuItemCmdModifiers")


def _pozycje_menu(dzieci, poziom: int = 0):
    """(pozycja, co o niej wiadomo). Wszystko o pozycji jednym pytaniem: Blender odpowiada na każde po parę ms, więc osobno szło na jedno cmd+z 9 s (2026-12-25)."""
    for d in dzieci or []:
        w = _wiele(d, W_MENU)
        if w.get("AXRole") == "AXMenu":
            yield from _pozycje_menu(w.get("AXChildren"), poziom)
        elif w.get("AXRole") in ("AXMenuBarItem", "AXMenuItem"):
            yield d, w
            if poziom < 3:
                yield from _pozycje_menu(w.get("AXChildren"), poziom + 1)


_skroty: dict[tuple, tuple] = {}  # (pid, klawisz, modyfikatory) -> (kiedy, pozycja): jeden krok pyta o to samo trzy razy
SKROT_PAMIETAM_S = 2


def pozycja_skrotu(pid: int, skrot: str):
    """Pozycja menu, która ma ten skrót. Klawisze wysłane do programu w tle nie docierają do jego menu, a naciśnięcie pozycji tak."""
    klucz = pid, *rece.rozbierz_skrot([skrot])
    kiedy, pozycja = _skroty.get(klucz, (0, None))
    if time.time() - kiedy > SKROT_PAMIETAM_S:
        pozycja = _szukaj_skrotu(pid, skrot)
        _skroty[klucz] = time.time(), pozycja
    return pozycja


def _szukaj_skrotu(pid: int, skrot: str):
    kod, flagi = rece.rozbierz_skrot([skrot])
    if not flagi & Quartz.kCGEventFlagMaskCommand:
        return None
    maska = sum(b for f, b in ((Quartz.kCGEventFlagMaskShift, 1), (Quartz.kCGEventFlagMaskAlternate, 2), (Quartz.kCGEventFlagMaskControl, 4)) if flagi & f)
    znak = next((k for k, v in rece.KLAWISZE.items() if v == kod and len(k) == 1), "")
    pasek = _atrybut(program(pid), "AXMenuBar")
    for p, w in _pozycje_menu(_atrybut(pasek, "AXChildren")) if pasek is not None else ():
        litera = str(w.get("AXMenuItemCmdChar") or "").lower()
        if (litera == znak if litera else w.get("AXMenuItemCmdVirtualKey") == kod) and int(w.get("AXMenuItemCmdModifiers") or 0) == maska and (litera or not znak):
            return p
    return None


def pozycja_menu(pid: int, droga: list[str]):
    """Pozycja o tej drodze, np. ["Plik", "Eksportuj…"]. Gdy jej nie ma: (None, co jest na tym poziomie)."""
    def czysta(t):
        return re.sub(r"[\s.…]+$", "", str(t or "")).casefold()

    miejsce = _atrybut(program(pid), "AXMenuBar")
    for krok in droga:
        dzieci = _atrybut(miejsce, "AXChildren") or [] if miejsce is not None else []
        if len(dzieci) == 1 and _atrybut(dzieci[0], "AXRole") == "AXMenu":
            dzieci = _atrybut(dzieci[0], "AXChildren") or []
        miejsce = next((d for d in dzieci if czysta(_atrybut(d, "AXTitle")) == czysta(krok)), None)
        if miejsce is None:
            return None, [str(n) for d in dzieci if (n := _atrybut(d, "AXTitle"))][:60]
    return miejsce, []
