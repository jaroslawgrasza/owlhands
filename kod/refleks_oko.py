"""Połączenie nadzorcy z szybkim okiem (refleks_widz.py), które działa w osobnym środowisku i patrzy na te same klatki.

Oko rusza dopiero, gdy pierwszy program o nie poprosi, i zostaje na następne: sieci ładują się kilka sekund. Gdy go na tym Macu nie ma, program dostaje to samo co dawniej:
rzeczy wskazuje model, a śledzi je wycinek (refleks_wzrok.py).
"""
import contextlib
import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path

import refleks_wyniki

TU = Path(__file__).resolve().parent
GDZIE = Path(os.environ.get("SOWA_OKO") or Path.home() / "Library/Application Support/Owlhands/oko")
# Oko dostaje obraz z ekranu, więc nie ma dostępu do sieci: to, co widzi, nie może nigdzie wyjść
BEZ_SIECI = "(version 1)(allow default)(deny network*)"


def jest() -> bool:
    return (GDZIE / "modele" / "gotowe.json").exists() and (GDZIE / "venv" / "bin" / "python").exists()


class SzybkieOko:
    def __init__(self, katalog: str, budzik: int):
        self.katalog, self.budzik, self.p = katalog, budzik, None
        self.r, self.sygnal = os.pipe()
        for f in (self.r, self.sygnal):
            os.set_blocking(f, False)
        self.plik = os.path.join(katalog, "rzeczy")
        refleks_wyniki.zrob(self.plik)
        self.odczyt = refleks_wyniki.Odczyt(self.plik)
        self.zdarzenia: queue.SimpleQueue = queue.SimpleQueue()
        self.widok: dict | None = None
        self.co: dict[str, str] = {}
        self.szukane: tuple = {}, None, None        # czego, gdzie i z jaką siecią szuka: gdy padnie, wstaje do tego samego
        self.barwy: dict[str, tuple] = {}

    def dziala(self) -> bool:
        return self.p is not None and self.p.poll() is None

    def wlacz(self) -> bool:
        if self.dziala():
            return True
        if not jest():
            return False
        env = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "USER", "LANG", "__CF_USER_TEXT_ENCODING") if k in os.environ}
        self.p = subprocess.Popen(["/usr/bin/sandbox-exec", "-p", BEZ_SIECI, str(GDZIE / "venv/bin/python"), "-P", str(TU / "refleks_widz.py"), self.katalog, str(GDZIE / "modele"), str(self.r)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None if os.environ.get("OKO_BLEDY") else subprocess.DEVNULL, pass_fds=(self.r,), cwd=TU,
                                  env=env | {"PYTHONPATH": str(TU), "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "OKO_BLEDY": os.environ.get("OKO_BLEDY", "")})
        threading.Thread(target=self._czytaj, args=(self.p,), daemon=True).start()
        if self.widok:
            self._wyslij(**self.widok)
        return True

    def _czytaj(self, p):
        for l in p.stdout:
            with contextlib.suppress(ValueError):
                self.zdarzenia.put(json.loads(l))
                os.write(self.budzik, b"x")
        try:                                          # wyjście zamyka się chwilę przed końcem procesu: bez czekania dziala() mówiłoby jeszcze „tak” i nowe oko by nie ruszyło
            p.wait(2)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        self.zdarzenia.put({"t": "padlo"})
        with contextlib.suppress(OSError):
            os.write(self.budzik, b"x")

    def _wyslij(self, **d):
        if self.dziala():
            with contextlib.suppress(OSError, ValueError):
                self.p.stdin.write((json.dumps(d, ensure_ascii=False) + "\n").encode())
                self.p.stdin.flush()

    def patrz(self, plik: str, W: int, H: int):
        self.widok = {"t": "patrz", "plik": plik, "W": W, "H": H, "wyniki": self.plik}
        self._wyslij(**self.widok)

    def szukaj(self, co: dict, okno: list, siec: str | None) -> bool:
        if not self.wlacz():
            return False
        self.co, self.szukane = co, (co, okno, siec)
        self.barwy = {n: b for n, b in zip(co, ((60, 220, 255), (255, 190, 60), (110, 255, 120), (240, 120, 255), (90, 140, 255), (255, 255, 120)) * 4)}
        self._wyslij(t="szukaj", co=co, okno=okno, siec=siec)
        return True

    def spij(self):
        self.co = {}
        self._wyslij(t="spij")

    def ramki(self, klatka: int, nazwa: str, ramki: list, opisy: list | None = None):
        self._wyslij(t="ramki", klatka=klatka, nazwa=nazwa, ramki=ramki, opisy=opisy or [])

    def teraz(self, nr: int = 0) -> dict:
        """Co oko widzi na klatce o tym numerze, a gdy jej nie zdążyło, na ostatniej, którą widziało: {nazwa: [...]}."""
        k = (nr and self._poczekaj(nr) or self.odczyt.klatka(self.odczyt.numer())) if self.co else None
        return {n: r for n, r in k[1].items() if n in self.co} if k else {}

    def _poczekaj(self, nr: int):
        for _ in range(10):
            if self.odczyt.numer() >= nr:
                break
            time.sleep(0.002)
        return self.odczyt.klatka(nr)

    def zgas(self):
        if self.p:
            with contextlib.suppress(OSError):
                self.p.stdin.close()
            try:
                self.p.wait(1.5)
            except subprocess.TimeoutExpired:
                self.p.kill()
                self.p.wait()
        for f in (self.r, self.sygnal):
            with contextlib.suppress(OSError):
                os.close(f)
