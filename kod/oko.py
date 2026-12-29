"""Oko: klatki ekranu prosto z ScreenCaptureKit, już zmniejszone (~50 ms na klatkę)."""

import subprocess
import tempfile
import threading
import time
from pathlib import Path

import numpy as np
import Quartz
import ScreenCaptureKit as SCK
from PIL import Image

import monitory
import uprawnienia
from monitory import Monitor

PROPORCJE = 1728 / 1117   # ekran Maca, dla którego dobrano szerokość zrzutu
NAJDLUZSZY_BOK = 1568     # większy obraz model i tak dostałby pomniejszony


class BrakObrazu(RuntimeError):
    """macOS nie oddał zrzutu żadną drogą."""


class NieZnaEkranu(BrakObrazu):
    """ScreenCaptureKit nie ma jeszcze na liście ekranu, który przed chwilą podłączono."""


def _czekaj(funkcja, *argumenty, limit_s: float = 5.0):
    """ScreenCaptureKit odpowiada przez callback; tu zamieniamy to na zwykłe wywołanie."""
    gotowe = threading.Event()
    wynik = {}

    def koniec(obiekt, blad):
        wynik["obiekt"], wynik["blad"] = obiekt, blad
        gotowe.set()

    funkcja(*argumenty, koniec)
    if not gotowe.wait(limit_s) or wynik.get("blad") is not None or wynik.get("obiekt") is None:
        raise BrakObrazu(f"ScreenCaptureKit: {wynik.get('blad') or f'brak odpowiedzi przez {limit_s:.1f} s'}")
    return wynik["obiekt"]


def rozmiar_zrzutu(szer_pt: float, wys_pt: float, szerokosc: int, krok: int) -> tuple[int, int]:
    """Zrzut każdego ekranu kosztuje tyle samo co zrzut ekranu Maca, więc szeroki jest niższy, a pionowy węższy."""
    proporcje = szer_pt / wys_pt
    szer = min(szerokosc * (proporcje / PROPORCJE) ** 0.5, NAJDLUZSZY_BOK, NAJDLUZSZY_BOK * proporcje)
    szer = max(1, round(szer / krok)) * krok
    return szer, max(1, round(szer * wys_pt / szer_pt / krok)) * krok


class Oko:
    def __init__(self, szerokosc: int = 1280, krok: int = 32, pomin_pid: int | None = None):
        """krok: zaokrąglenie rozmiaru (32 dla Qwena; 1 = dokładne proporcje ekranu).
        pomin_pid: program, którego okien nie ma na zrzutach (wyspa w notchu)."""
        self.szerokosc, self.krok, self.pomin_pid = szerokosc, krok, pomin_pid
        self.podpis: list | None = None         # układ, dla którego policzono rozmiary zrzutów i zebrano filtry
        self.filtry: dict[int, object] = {}     # ekran -> skąd ScreenCaptureKit bierze jego obraz
        self.pomin_do: dict[int, float] = {}    # ekran, którego ScreenCaptureKit jeszcze nie zna: do kiedy go o niego nie pytamy
        self.zaciete_do = 0.0  # do tej chwili nie pytamy ScreenCaptureKit, tylko od razu bierzemy zapasowy zrzut
        self.odswiez()
        try:
            self._filtr(monitory.wszystkie()[0], limit_s=5.0)
        except BrakObrazu as blad:
            if uprawnienia.ekran() is not False:   # bez zgody zapasowa droga też nie pomoże
                print(f"  (oko: {blad}; na razie biorę zrzuty z screencapture)")
                self.zaciete_do = time.time() + 60

    # ---- ekrany ----
    def odswiez(self) -> list[Monitor]:
        """Ekrany podłączone w tej chwili, każdy z rozmiarem swojego zrzutu. Telewizor włącza się i znika w trakcie pracy, więc pytamy przed każdym zrzutem."""
        ekrany = monitory.wszystkie()
        podpis = [(m.id, m.ramka) for m in ekrany]
        if podpis != self.podpis:
            for m in ekrany:
                m.rozmiar = rozmiar_zrzutu(m.ramka[2], m.ramka[3], self.szerokosc, self.krok)
                m.skala = self._skala(m)
            self.podpis, self.filtry, self.pomin_do = podpis, {}, {}
        return ekrany

    @staticmethod
    def _skala(m: Monitor) -> float:
        """Piksele na punkt: 2.0 na Retinie. Po dłuższym boku, bo obrócony monitor podaje tryb sprzed obrotu."""
        tryb = Quartz.CGDisplayCopyDisplayMode(m.id)
        if tryb is None:
            return 1.0
        return max(Quartz.CGDisplayModeGetPixelWidth(tryb), Quartz.CGDisplayModeGetPixelHeight(tryb)) / max(m.ramka[2:])

    @staticmethod
    def _numer_w_systemie(m: Monitor) -> int:
        """Którym ekranem jest dla screencapture: liczy wszystkie, także własny ekran Sowy, a my nie."""
        _, ekrany, ile = Quartz.CGGetActiveDisplayList(32, None, None)
        ekrany = [int(e) for e in list(ekrany or ())[:ile]]
        if m.id not in ekrany:
            raise BrakObrazu(f"ekran {m} jest odłączony")
        return ekrany.index(m.id) + 1

    # ekran główny, dla tych, którym inne nie są potrzebne
    @property
    def rozmiar(self) -> tuple[int, int]:
        return self.odswiez()[0].rozmiar

    @property
    def ekran_pt(self) -> tuple[float, float]:
        return self.odswiez()[0].ramka[2:]

    @property
    def skala_retina(self) -> float:
        return self.odswiez()[0].skala

    @property
    def filtr(self):
        """Dla nagrywania dźwięku (nagranie.py)."""
        return self._filtr(self.odswiez()[0], limit_s=5.0)

    def _filtr(self, m: Monitor, limit_s: float = 0.6):
        filtry = self.filtry
        if m.id not in filtry:
            if time.time() < self.pomin_do.get(m.id, 0):
                raise NieZnaEkranu(f"ScreenCaptureKit nie zna jeszcze ekranu {m}")
            zawartosc = _czekaj(SCK.SCShareableContent.getShareableContentWithCompletionHandler_, limit_s=limit_s)
            pomijane = [a for a in zawartosc.applications() if self.pomin_pid and a.processID() == self.pomin_pid]
            filtry.update({int(d.displayID()): SCK.SCContentFilter.alloc().initWithDisplay_excludingApplications_exceptingWindows_(d, pomijane, [])
                           for d in zawartosc.displays()})
            if m.id not in filtry:
                self.pomin_do[m.id] = time.time() + 2
                raise NieZnaEkranu(f"ScreenCaptureKit nie zna jeszcze ekranu {m}")
        return filtry[m.id]

    # ---- zrzuty ----
    @staticmethod
    def _konfiguracja(szer: int, wys: int, obszar=None):
        k = SCK.SCStreamConfiguration.alloc().init()
        k.setWidth_(int(szer))
        k.setHeight_(int(wys))
        k.setShowsCursor_(False)
        if obszar is not None:
            k.setSourceRect_(obszar)
        return k

    def _zrob(self, m: Monitor, konfiguracja, wycinek: tuple | None = None) -> Image.Image:
        """wycinek: x, y, szerokość i wysokość w punktach od rogu tego ekranu; bez niego cały ekran."""
        # Zwykle 50 ms. ScreenCaptureKit potrafi jednak zaciąć się na minuty w całym systemie (także dla nowych programów),
        # a systemowe polecenie screencapture działa wtedy dalej.
        if time.time() < self.zaciete_do:
            return self._zapasowo(m, konfiguracja, wycinek)
        try:
            obraz = _czekaj(SCK.SCScreenshotManager.captureImageWithFilter_configuration_completionHandler_,
                            self._filtr(m), konfiguracja, limit_s=0.6)
        except NieZnaEkranu:
            return self._zapasowo(m, konfiguracja, wycinek)
        except BrakObrazu as blad:
            if not m.podlaczony:
                raise
            if uprawnienia.ekran() is False:   # screencapture bez zgody może oddać samą tapetę, a według pustego biurka nie wolno klikać
                raise BrakObrazu("macOS nie daje zgody na nagrywanie ekranu") from None
            print(f"  (oko: {blad}; przez minutę biorę zrzuty z screencapture)")
            self.zaciete_do = time.time() + 60
            return self._zapasowo(m, konfiguracja, wycinek)
        szer, wys = Quartz.CGImageGetWidth(obraz), Quartz.CGImageGetHeight(obraz)
        dane = Quartz.CGDataProviderCopyData(Quartz.CGImageGetDataProvider(obraz))
        wiersz = Quartz.CGImageGetBytesPerRow(obraz)
        return Image.frombuffer("RGBA", (szer, wys), bytes(dane), "raw", "BGRA", wiersz, 1).convert("RGB")

    def _zapasowo(self, m: Monitor, konfiguracja, wycinek: tuple | None) -> Image.Image:
        """Ten sam kadr przez screencapture (ok. 0,2 s). Widać na nim też wyspę w notchu; to jedyna różnica.
        Zawsze cały ekran, a fragment wycinamy sami: gdy zrzuty w systemie się zacinają, screencapture -R bywa odmawiane, a -D działa (2026-12-23)."""
        with tempfile.TemporaryDirectory() as katalog:
            plik = Path(katalog) / "ekran.jpg"
            try:
                subprocess.run(["screencapture", "-x", "-t", "jpg", "-D", str(self._numer_w_systemie(m)), str(plik)],
                               check=True, timeout=4, capture_output=True)
                with Image.open(plik) as obraz:
                    if abs(obraz.width - m.skala * m.ramka[2]) > 2:   # układ zmienił się w tej chwili i to obraz innego ekranu
                        raise BrakObrazu(f"zamiast ekranu {m} przyszedł inny, {obraz.width}x{obraz.height}")
                    if wycinek is not None:
                        x, y, szer, wys = (v * m.skala for v in wycinek)
                        obraz = obraz.crop((round(x), round(y), round(x + szer), round(y + wys)))
                    return obraz.convert("RGB").resize((int(konfiguracja.width()), int(konfiguracja.height())), Image.LANCZOS)
            except (OSError, subprocess.SubprocessError) as blad:
                raise BrakObrazu(f"screencapture: {blad}") from None

    def klatka(self, ekran: Monitor | None = None) -> Image.Image:
        """Cały ekran w rozmiarze dla modelu; bez podania którego: główny."""
        ekrany = self.odswiez()
        m = ekran or ekrany[0]
        if not m.podlaczony:
            raise BrakObrazu(f"ekran {m} jest odłączony")
        return self._zrob(m, self._konfiguracja(*m.rozmiar))

    def wycinek(self, x0: float, y0: float, x1: float, y1: float, najwiecej: tuple[int, int]) -> Image.Image:
        """Fragment ekranu (w punktach) w pełnej rozdzielczości, zmieszczony w rozmiarze `najwiecej`. Ekran wynika z miejsca."""
        self.odswiez()
        m = monitory.w_punkcie((x0 + x1) / 2, (y0 + y1) / 2)
        szer_pt, wys_pt = max(1.0, x1 - x0), max(1.0, y1 - y0)
        skala = min(m.skala or 2.0, najwiecej[0] / szer_pt, najwiecej[1] / wys_pt)
        wycinek = x0 - m.ramka[0], y0 - m.ramka[1], szer_pt, wys_pt
        return self._zrob(m, self._konfiguracja(round(szer_pt * skala), round(wys_pt * skala), Quartz.CGRectMake(*wycinek)), wycinek)


def roznica(a: Image.Image | None, b: Image.Image | None) -> float:
    """0 = ten sam ekran, 1 = zupełnie inny. Liczone na miniaturze w skali szarości."""
    if a is None or b is None:
        return 1.0
    ma = np.asarray(a.convert("L").resize((96, 62)), dtype=np.float32)
    mb = np.asarray(b.convert("L").resize((96, 62)), dtype=np.float32)
    return float(np.abs(ma - mb).mean() / 255)
