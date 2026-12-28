"""Własny ekran Sowy: wirtualny monitor, którego nikt nie widzi. Okna, które Sowa sama otwiera, stoją na nim, a nie u użytkownika.

Okno na pulpicie, którego system nie wyświetla (bo użytkownik ma coś na pełnym ekranie), dla programów nie istnieje: Chrome przestaje podawać treść strony
i odświeża ją rzadziej. Na własnym ekranie Sowy okno jest stale „widoczne”, więc program zachowuje się zwyczajnie.

CGVirtualDisplay to prywatna klasa systemu (używają jej m.in. BetterDisplay i DeskPad). Kolejność kroków i pilnowanie układu ekranów za cua-driver
(MIT, (c) 2026 Cua AI, Inc., github.com/trycua/cua). Zmiana układu obowiązuje tylko do wylogowania.

System gasi taki monitor na pewno dopiero wtedy, gdy kończy się program, który go zrobił. Dlatego trzyma go osobny proces (ten sam plik uruchomiony wprost):
wyłączenie to jego koniec, a gdy padnie agent albo cała Sowa, zamknięte wejście kończy go samo i ekran nie zostaje użytkownikowi.
"""

import contextlib
import ctypes
import fcntl
import json
import os
import select
import subprocess
import sys
import tempfile
import threading
import time

import objc
import Quartz

from jezyk import t

ROZMIAR = (1440, 900)
NASZ = 0x5357  # po tym numerze producenta poznajemy ekrany innych agentów: nie są częścią układu użytkownika
ZAMEK = os.path.join(tempfile.gettempdir(), "sowa-ekran.zamek")
CAL_MM = 25.4 / 110
_numery = iter(range(0x5301, 0x6000))  # system rozpoznaje monitor po numerze seryjnym: raz użyty nie wraca, żeby nie przywrócił starego układu


class BrakEkranu(RuntimeError):
    pass


@contextlib.contextmanager
def _po_kolei(limit_s: float = 8):
    """Każdy agent to osobny program z własnym ekranem. Układ zmienia naraz tylko jeden, bo inaczej nawzajem by go sobie psuły."""
    with open(ZAMEK, "w") as f:
        koniec = time.time() + limit_s
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.time() > koniec:
                    raise BrakEkranu("inny agent właśnie zmienia układ ekranów") from None
                time.sleep(0.02)
        yield


def _uklad() -> dict[int, tuple]:
    """Wszystkie ekrany: ramka, tryb i czy któryś jest odbiciem innego."""
    _, ekrany, ile = Quartz.CGGetOnlineDisplayList(32, None, None)
    wynik = {}
    for e in list(ekrany)[:ile]:
        r, t = Quartz.CGDisplayBounds(e), Quartz.CGDisplayCopyDisplayMode(e)
        tryb = (Quartz.CGDisplayModeGetPixelWidth(t), Quartz.CGDisplayModeGetPixelHeight(t), Quartz.CGDisplayModeGetRefreshRate(t)) if t else None
        wynik[e] = (r.origin.x, r.origin.y, r.size.width, r.size.height, tryb, Quartz.CGDisplayMirrorsDisplay(e))
    return wynik


def _ramka(numer: int) -> tuple[float, float, float, float]:
    r = Quartz.CGDisplayBounds(numer)
    return r.origin.x, r.origin.y, r.size.width, r.size.height


class Ekran:
    """Ekran Sowy od strony agenta: włącza i kończy proces, który go trzyma."""

    def __init__(self):
        self.proces, self.numer = None, 0
        self.zamek = threading.Lock()

    def wlacz(self) -> tuple[float, float, float, float]:
        with self.zamek:
            if self.proces is not None and self.proces.poll() is None and self.numer in _uklad():
                return _ramka(self.numer)
            self._zgas()
            self.proces = subprocess.Popen([sys.executable, os.path.abspath(__file__)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            gotowe, _, _ = select.select([self.proces.stdout], [], [], 15)
            linia = self.proces.stdout.readline() if gotowe else b""
            wynik = json.loads(linia) if linia.strip() else {"blad": "własny ekran się nie włączył"}
            if "blad" in wynik:
                self._zgas()
                raise BrakEkranu(wynik["blad"])
            self.numer = wynik["numer"]
            return tuple(wynik["ramka"])

    def _zgas(self):
        if self.proces is None:
            return
        with contextlib.suppress(OSError):
            self.proces.stdin.close()
        try:
            self.proces.wait(3)
        except subprocess.TimeoutExpired:
            self.proces.kill()
            self.proces.wait()
        self.proces.stdout.close()
        self.proces = None
        koniec = time.time() + 2
        while self.numer and self.numer in _uklad() and time.time() < koniec:  # CGDisplayIsOnline jeszcze długo mówi „tak” o zgaszonym
            time.sleep(0.02)
        self.numer = 0

    def wylacz(self):
        """Najpierw zabierz z niego okna: system przeniósłby je użytkownikowi na ekran."""
        with self.zamek:
            if self.proces is None:
                return
            with contextlib.suppress(BrakEkranu), _po_kolei():
                self._zgas()
            self._zgas()  # inny agent trzyma układ za długo: własny ekran i tak trzeba oddać


class Monitor:
    """Wirtualny monitor w prawym dolnym rogu układu. Styka się z ekranem użytkownika samym rogiem, więc kursor na niego nie ucieka. Żyje do końca procesu."""

    def __init__(self):
        self.monitor, self.numer = None, 0

    def wlacz(self) -> tuple[float, float, float, float]:
        przed, glowny = _uklad(), Quartz.CGMainDisplayID()
        try:
            self.monitor = self._zbuduj()
            self.numer = int(self.monitor.displayID())
            koniec = time.time() + 2
            while not Quartz.CGDisplayIsOnline(self.numer) or _ramka(self.numer)[2] <= 0:
                if time.time() > koniec:
                    raise BrakEkranu("własny ekran się nie włączył")
                time.sleep(0.02)
            self._ustaw(przed, glowny)
            po = _uklad()
            if any(po.get(e) != u for e, u in przed.items() if Quartz.CGDisplayVendorNumber(e) != NASZ) or Quartz.CGMainDisplayID() != glowny:
                raise BrakEkranu("system zmienił układ ekranów użytkownika")
            return _ramka(self.numer)
        except Exception as blad:
            raise blad if isinstance(blad, BrakEkranu) else BrakEkranu(f"{type(blad).__name__}: {blad}") from None

    @staticmethod
    def _zbuduj():
        klasy = {n: objc.lookUpClass(n) for n in ("CGVirtualDisplayDescriptor", "CGVirtualDisplaySettings", "CGVirtualDisplayMode", "CGVirtualDisplay")}
        szer, wys = ROZMIAR
        o = klasy["CGVirtualDisplayDescriptor"].alloc().init()
        kolejka = ctypes.CDLL(None).dispatch_get_global_queue
        kolejka.restype, kolejka.argtypes = ctypes.c_void_p, (ctypes.c_long, ctypes.c_ulong)
        o.setName_(t("Ekran Owlhands"))      # widać go w Ustawieniach systemowych, w Monitorach
        o.setMaxPixelsWide_(szer)
        o.setMaxPixelsHigh_(wys)
        o.setSizeInMillimeters_((szer * CAL_MM, wys * CAL_MM))
        o.setWhitePoint_((0.3125, 0.3291))
        o.setBluePrimary_((0.1494, 0.0557))
        o.setGreenPrimary_((0.2559, 0.6983))
        o.setRedPrimary_((0.6797, 0.3203))
        o.setVendorID_(NASZ)
        o.setProductID_(0x0A01)
        o.setSerialNum_(next(_numery) + int(time.time()) % 100_000 * 0x1000)
        o.setQueue_(objc.objc_object(c_void_p=kolejka(2, 0)))
        monitor = klasy["CGVirtualDisplay"].alloc().initWithDescriptor_(o)
        ustawienia = klasy["CGVirtualDisplaySettings"].alloc().init()
        ustawienia.setHiDPI_(0)
        ustawienia.setModes_([klasy["CGVirtualDisplayMode"].alloc().initWithWidth_height_refreshRate_(szer, wys, 60.0)])
        if monitor is None or not monitor.applySettings_(ustawienia):
            raise BrakEkranu("system nie dał włączyć własnego ekranu")
        return monitor

    def _ustaw(self, przed: dict[int, tuple], glowny: int):
        """Nowy monitor obok, a nie jako odbicie; ekrany użytkownika tak, jak stały."""
        blad, zmiana = Quartz.CGBeginDisplayConfiguration(None)
        if blad:
            raise BrakEkranu(f"układ ekranów: {blad}")
        if Quartz.CGDisplayIsInMirrorSet(self.numer):
            Quartz.CGConfigureDisplayMirrorOfDisplay(zmiana, self.numer, Quartz.kCGNullDirectDisplay)
        for e in sorted(przed, key=lambda e: e != glowny):
            x, y, *_, odbicie = przed[e]
            if not odbicie:
                if Quartz.CGDisplayMirrorsDisplay(e):
                    Quartz.CGConfigureDisplayMirrorOfDisplay(zmiana, e, Quartz.kCGNullDirectDisplay)
                Quartz.CGConfigureDisplayOrigin(zmiana, e, int(x), int(y))
        x, y, szer, wys = max((u[:4] for u in przed.values()), key=lambda r: (r[0] + r[2], r[1] + r[3]))
        Quartz.CGConfigureDisplayOrigin(zmiana, self.numer, int(x + szer), int(y + wys))
        if blad := Quartz.CGCompleteDisplayConfiguration(zmiana, Quartz.kCGConfigureForSession):
            raise BrakEkranu(f"układ ekranów: {blad}")


if __name__ == "__main__":
    monitor = Monitor()
    try:
        with _po_kolei():
            odp = {"ramka": monitor.wlacz(), "numer": monitor.numer}
    except BrakEkranu as blad:
        odp = {"blad": str(blad)}
    print(json.dumps(odp), flush=True)
    if "blad" not in odp:
        sys.stdin.buffer.read()  # do zamknięcia wejścia, czyli do końca pracy albo do końca Sowy
    os._exit(0)
