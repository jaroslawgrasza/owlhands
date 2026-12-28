"""Suwaki z notcha: co znaczą dla Sowy i gdzie leżą, gdy śpi.

Każdy suwak to liczba od 0 do 1. Domyślne położenie daje dokładnie tę Sowę, która działała, zanim suwaki powstały: progi i czasy były mierzone
na prawdziwym mikrofonie, więc to one są punktem odniesienia, a suwak tylko je rozciąga w obie strony.
"""

import json
import math
import os
import threading
from pathlib import Path

import ucho
import wysilek

SUWAKI = {"sluch": 0.66, "cierpliwosc": 0.28, "namysl": 0.25, "ostroznosc": 0.0, "glos": 1.0}
PRZELACZNIKI = {"uczy": True, "wiesci": True, "dzwieki": True, "widzi": False, "auto": False, "astra": False}   # widzi: stałe widzenie ekranu (widzi.py), auto: tryb auto (auto.py), astra: ogląda gry Refleksu (refleks_astra.py), a obraz z gry idzie do OpenAI. Wszystkie trzy tylko na życzenie
NAMYSL = wysilek.KOLEJNOSC
SPOKOJ, ZMIANY, KAZDY_KROK = range(3)   # ostrożność


def miedzy(a: float, b: float, u: float) -> float:
    return a + (b - a) * min(1.0, max(0.0, u))


def _lamana(v: float, dol: float, srodek: float, gora: float, domyslna: float) -> float:
    """Od dolnej wartości przez dzisiejszą do górnej, po krzywej mnożenia: głośność słyszymy w proporcjach, a nie w różnicach."""
    a, b, u = (dol, srodek, v / domyslna) if v <= domyslna else (srodek, gora, (v - domyslna) / (1 - domyslna))
    return math.exp(miedzy(math.log(a), math.log(b), u))


class Ustawienia:
    def __init__(self, plik: Path | None = None):
        self.plik, self.zamek = plik, threading.Lock()
        self.d = {**SUWAKI, **PRZELACZNIKI}
        if plik is None:
            return
        try:
            d = json.loads(plik.read_text("utf-8"))
            for k, v in d.items():
                self._wez(k, v)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError) as blad:
            print(f"  (ustawienia nieczytelne, biorę domyślne: {blad!r})")

    def _wez(self, co: str, v) -> bool:
        if co in PRZELACZNIKI and isinstance(v, bool):
            self.d[co] = v
        elif co in SUWAKI and isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            self.d[co] = min(1.0, max(0.0, float(v)))
        else:
            return False
        return True

    def ustaw(self, co: str, v) -> bool:
        """False: nie ma takiego ustawienia albo wartość jest bez sensu."""
        with self.zamek:
            if not self._wez(co, v):
                return False
            if co == "ostroznosc":   # „pyta zawsze” i „nie pytaj” naraz nie mają sensu: liczy się to, co ustawiono później
                self.d["auto"] = False
            if self.plik is not None:
                try:
                    self.plik.parent.mkdir(parents=True, exist_ok=True)
                    tymczasowy = self.plik.with_suffix(".tmp")
                    tymczasowy.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
                    os.replace(tymczasowy, self.plik)
                except OSError as blad:
                    print(f"  (ustawień nie da się zapisać: {blad!r})")
        return True

    def __getitem__(self, co: str):
        return self.d[co]

    # ---- co z tego wynika ----
    @property
    def prog(self) -> float:
        """Głośność, od której ucho się budzi. Wyżej na suwaku znaczy: słyszy ciszej mówiących."""
        return _lamana(self.d["sluch"], 0.02, ucho.PROG_MOWY, 0.0025, SUWAKI["sluch"])

    @property
    def nad_szumem(self) -> float:
        return _lamana(self.d["sluch"], 4.0, ucho.NAD_SZUMEM, 1.6, SUWAKI["sluch"])

    @property
    def cierpliwosc(self) -> float:
        """Ile sekund ciszy, zanim uzna, że to koniec zdania. Tak samo liczy to notch, gdy pokazuje, ile to trwa."""
        return 0.5 + 2.5 * self.d["cierpliwosc"]

    @property
    def namysl(self) -> str:
        return NAMYSL[round(self.d["namysl"] * (len(NAMYSL) - 1))]

    @property
    def ostroznosc(self) -> int:
        """W trybie auto to, co było przedtem, czeka w pliku, aż ktoś ten tryb wyłączy."""
        return SPOKOJ if self.d["auto"] else round(self.d["ostroznosc"] * 2)

    @property
    def pytania(self) -> float:
        """To samo na jednym suwaku w notchu, od „tryb auto” do „pyta zawsze”. Telefon zna tylko trzy położenia „ostroznosc”, więc zostają bez zmian."""
        return 0.0 if self.d["auto"] else (1 + self.ostroznosc) / 3

    @property
    def glos(self) -> float:
        """Przez ile mnożyć próbki. Połowa suwaka ma brzmieć jak połowa głośności, więc idzie po krzywej, a nie po prostej."""
        return self.d["glos"] ** 1.7
