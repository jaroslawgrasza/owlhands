"""Strona Sowy dla ikony na pasku menu („Ikona Sowy.app”, pasek/). Ikona łączy się z gniazdem i dopóki jest połączona, wie, że Sowa żyje:
stan idzie do niej, a to, co kliknięto, wraca. Umowa jest w PROJEKT.md.

Nic stąd nie może opóźnić ani wywrócić Sowy. Wszystko dzieje się w osobnym wątku, a błąd zostawia jeden wiersz w zapisie i nic więcej."""

import errno
import json
import os
import selectors
import socket
import struct
import subprocess
import threading
from pathlib import Path

GNIAZDO = Path.home() / "Library/Application Support/Sowa/pasek.sock"
SOWA, IKONA = "local.sowa", "local.sowa.pasek"
PONOWNIE_S = 5.0
NAJDLUZSZA_LINIA = 1 << 16
LOCAL, PEERCRED, PEERPID = 0, 1, 2   # SOL_LOCAL i jego opcje z sys/un.h, których moduł socket nie zna


# ---------- kto jest po drugiej stronie ----------
def uzytkownik(s) -> int:
    return struct.unpack("2I", s.getsockopt(LOCAL, PEERCRED, 76)[:8])[1]


def z_ikony(s) -> bool:
    """Ikona wpuszcza do mikrofonu tylko człowieka. Agent ma terminal, więc mógłby ją ominąć i napisać do gniazda sam."""
    from AppKit import NSRunningApplication
    p = NSRunningApplication.runningApplicationWithProcessIdentifier_(struct.unpack("i", s.getsockopt(LOCAL, PEERPID, 4))[0])
    return p is not None and p.bundleIdentifier() == IKONA


# ---------- gniazdo ----------
class Pasek:
    def __init__(self, stan, co, gniazdo=GNIAZDO):
        """stan() oddaje {"mikrofon": True}, a co(wiadomość) dostaje {"t": "mikrofon", "wlacz": True}, {"t": "ustawienia"} albo {"t": "wylacz"}."""
        self.stan, self.co, self.gniazdo = stan, co, Path(gniazdo)
        self.klienci = {}                       # połączenie -> [niedokończona linia, ostatnio wysłany stan]
        self.nasluch = self.moje = None         # moje: numer pliku gniazda, które założyliśmy sami, żeby nie skasować cudzego
        self.budzik = self.budzony = self.watek = None
        self.koniec, self.ostatni = threading.Event(), None

    def start(self):
        try:
            self.budzony, self.budzik = socket.socketpair()   # przerywa czekanie, więc niczego nie trzeba sprawdzać co chwilę
            self.budzony.setblocking(False)
            self.budzik.setblocking(False)
            self.watek = threading.Thread(target=self._pilnuj, daemon=True, name="pasek")
            self.watek.start()
        except Exception as blad:  # noqa: BLE001  (bez ikony Sowa działa dalej)
            self._powiedz(repr(blad))
        return self

    def oglos(self):
        """Coś się zmieniło. Wraca od razu i z każdego wątku, a nowy stan wysyła już wątek ikony."""
        try:
            self.budzik.send(b".")
        except (OSError, AttributeError):       # pełna rura znaczy, że i tak zaraz się obudzi
            pass

    def zamknij(self):
        self.koniec.set()
        self.oglos()
        if self.watek is not None and self.watek is not threading.current_thread():
            self.watek.join(1)

    def _powiedz(self, tekst: str):
        """Jednym wierszem i raz: ten sam błąd co kilka sekund zasypałby zapis."""
        if tekst != self.ostatni:
            self.ostatni = tekst
            print(f"  (ikona na pasku: {tekst})")

    def _pilnuj(self):
        while not self.koniec.is_set():
            try:
                if self._otworz():
                    self._sluchaj()
            except Exception as blad:  # noqa: BLE001
                self._powiedz(repr(blad))
            self._posprzataj()
            self.koniec.wait(PONOWNIE_S)

    # ---- zakładanie i sprzątanie ----
    def _otworz(self) -> bool:
        """Gniazdo zostawione po awarii zastępuje. Gniazda żywej Sowy nie rusza: ikona zostaje przy niej, a my czekamy na swoją kolej."""
        katalog = self.gniazdo.parent
        katalog.mkdir(mode=0o700, parents=True, exist_ok=True)
        katalog.chmod(0o700)
        if self._ktos_slucha():
            self._powiedz("rozmawia z inną Owlhands, która jeszcze działa")
            return False
        nowe = katalog / f".{self.gniazdo.stem}-{os.getpid()}"   # pod właściwą nazwą pojawia się już gotowe, więc ikona łączy się za pierwszym razem
        nowe.unlink(missing_ok=True)
        s = socket.socket(socket.AF_UNIX)
        try:
            s.bind(str(nowe))
            nowe.chmod(0o600)
            s.listen(8)
            s.setblocking(False)
            os.replace(nowe, self.gniazdo)
        except OSError:
            s.close()
            nowe.unlink(missing_ok=True)
            raise
        self.nasluch, self.moje = s, os.stat(self.gniazdo).st_ino
        return True

    def _ktos_slucha(self) -> bool:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(1)
            try:
                s.connect(str(self.gniazdo))
            except TimeoutError:                # zajęta, ale żywa
                return True
            except OSError as blad:
                if blad.errno in (errno.ENOENT, errno.ECONNREFUSED, errno.ENOTSOCK):
                    return False
                raise
            return True

    def _posprzataj(self):
        try:                                    # najpierw nazwa, żeby ikona nie wróciła do gniazda, które właśnie gaśnie
            if self.moje is not None and os.stat(self.gniazdo).st_ino == self.moje:
                self.gniazdo.unlink()
        except OSError:
            pass
        for s in [self.nasluch, *self.klienci]:
            if s is not None:
                s.close()
        self.klienci, self.nasluch, self.moje = {}, None, None

    # ---- rozmowa ----
    def _sluchaj(self):
        with selectors.DefaultSelector() as wybor:
            wybor.register(self.nasluch, selectors.EVENT_READ, self._przyjmij)
            wybor.register(self.budzony, selectors.EVENT_READ, lambda s, w: s.recv(4096))
            while not self.koniec.is_set():
                for klucz, _ in wybor.select():
                    klucz.data(klucz.fileobj, wybor)
                self._rozeslij(wybor)

    def _przyjmij(self, nasluch, wybor):
        try:
            s, _ = nasluch.accept()
        except (BlockingIOError, ConnectionAbortedError):   # zrezygnował, zanim doszło do rozmowy. Inne błędy mają zerwać pętlę: wracałyby bez końca.
            return
        try:
            nasz = uzytkownik(s) == os.getuid()
        except OSError:                         # zdążył się rozłączyć, na przykład druga Sowa, która tylko sprawdzała, czy ktoś tu słucha
            nasz = False
        if not nasz:
            s.close()
            return
        s.setblocking(False)
        self.klienci[s] = [b"", None]
        wybor.register(s, selectors.EVENT_READ, self._czytaj)

    def _rozlacz(self, s, wybor):
        if self.klienci.pop(s, None) is not None:
            wybor.unregister(s)
            s.close()

    def _czytaj(self, s, wybor):
        try:
            kawalek = s.recv(4096)
        except BlockingIOError:
            return
        except OSError:
            kawalek = b""
        *linie, reszta = (self.klienci[s][0] + kawalek).split(b"\n")
        self.klienci[s][0] = reszta
        for linia in linie:
            self._wiadomosc(s, linia)
        if not kawalek or len(reszta) > NAJDLUZSZA_LINIA:
            self._rozlacz(s, wybor)

    def _wiadomosc(self, s, linia: bytes):
        try:
            zd = json.loads(linia)
            if not isinstance(zd, dict) or not isinstance(zd.get("t"), str):
                return
            if zd["t"] == "mikrofon" and zd.get("wlacz") and not z_ikony(s):
                self._powiedz("nie włączam mikrofonu, bo prosił o to inny program niż ikona")
                return
            self.co(zd)
        except Exception as blad:  # noqa: BLE001  (jedna zła wiadomość nie może odebrać ikony na resztę dnia)
            self._powiedz(repr(blad))

    def _rozeslij(self, wybor):
        if not self.klienci:
            return
        try:
            linia = json.dumps({"t": "stan", **self.stan(), "pid": os.getpid()}, ensure_ascii=False).encode() + b"\n"
        except Exception as blad:  # noqa: BLE001
            self._powiedz(repr(blad))
            return
        for s, k in list(self.klienci.items()):
            if k[1] != linia:
                k[1] = linia
                try:
                    calosc = s.send(linia) == len(linia)
                except OSError:
                    calosc = False
                if not calosc:                  # nie czyta albo już jej nie ma. Połączy się od nowa, a Sowa na nikogo nie czeka.
                    self._rozlacz(s, wybor)


# ---------- program ----------
def _dzialajace(identyfikator: str) -> list[Path]:
    from AppKit import NSRunningApplication
    return [Path(p.bundleURL().path()) for p in NSRunningApplication.runningApplicationsWithBundleIdentifier_(identyfikator) if p.bundleURL()]


def uruchom_ikone():
    """Otwiera „Ikona Sowy.app” leżącą obok Sowa.app, z której działa Sowa, gdy ikony jeszcze nie ma. Uruchomiona z terminala nie ma obok czego szukać."""
    threading.Thread(target=_otworz_ikone, daemon=True, name="ikona").start()


def _otworz_ikone():
    try:
        if _dzialajace(IKONA):
            return
        for sowa in _dzialajace(SOWA):
            ikona = sowa.parent / "Ikona Owlhands.app"
            if ikona.is_dir():
                subprocess.run(["open", "-g", str(ikona), "--args", "--z-sowa"], capture_output=True, timeout=15, check=False)
                return
    except Exception as blad:  # noqa: BLE001
        print(f"  (ikona na pasku: {blad!r})")
