"""Program od modelu. Rusza w piaskownicy (refleks_rece.py): bez sieci, plików i innych programów. Widzi obraz, który oko (zerka) wkłada do wspólnej
pamięci, i może tylko poprosić o ruch. Prośby wykonuje i pilnuje ich refleks_rece.py.

Współrzędne są takie same jak na zrzucie, który widział model: o.obraz[y, x] to piksel (x, y) zrzutu. Poza obszarem refleksu jest tam czerń.
"""
import ast
import contextlib
import ctypes
import gc
import importlib.util
import json
import math
import mmap
import os
import random
import resource
import select
import struct
import sys
import time
import traceback
from collections import deque, namedtuple

sys.path.append(sys.argv[1])   # biblioteki Sowy; bez site, żeby program nie zaczynał od czytania ustawień
import cv2  # noqa: E402
import numpy as np  # noqa: E402


def _modul(nazwa: str):
    """Sąsiedni plik Sowy. Zwykły import szukałby go w katalogu, którego piaskownica nie pozwala przejrzeć."""
    s = importlib.util.spec_from_file_location(nazwa, os.path.join(os.path.dirname(os.path.abspath(__file__)), nazwa + ".py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


_strojenie, _wzrok, _czas, _wyniki = _modul("refleks_strojenie"), _modul("refleks_wzrok"), _modul("refleks_czas"), _modul("refleks_wyniki")

np.set_printoptions(legacy="1.25", precision=4, suppress=True)   # w notatkach „0.1”, a nie „np.float64(0.1)”: te ozdoby zabierały pół miejsca, z którego model się uczy
OPIS, MIEJSCE = 16384, 64
TEN = "<refleks>"
Plama = namedtuple("Plama", "x y x0 y0 x1 y1 szer wys ile")
Trafienie = namedtuple("Trafienie", "x y pewnosc")
Napis = namedtuple("Napis", "tekst x y x0 y0 x1 y1")
class Rzecz(namedtuple("Rzecz", "x y x0 y0 x1 y1 szer wys pewnosc nazwa nr vx vy wiek skad byla od ax ay", defaults=(0, 0.0, 0.0, 0.0, None, None, 0.0, 0.0, 0.0))):
    __slots__ = ()

    def za(self, s, ax=None, ay=None):
        """Ta sama rzecz za s sekund, gdy leci dalej tak samo. Przyspieszenie, np. spadanie, oko zna z obserwacji; ax i ay podaje się tylko wtedy, gdy ma być inne."""
        ax, ay = self.ax if ax is None else ax, self.ay if ay is None else ay
        dx, dy = self.vx * s + ax * s * s / 2, self.vy * s + ay * s * s / 2
        return self._replace(x=self.x + dx, x0=self.x0 + dx, x1=self.x1 + dx, y=self.y + dy, y0=self.y0 + dy, y1=self.y1 + dy, vx=self.vx + ax * s, vy=self.vy + ay * s)

    def kiedy(self, x=None, y=None):
        """Za ile sekund jej środek dojdzie do x albo y; None, gdy stoi albo idzie w drugą stronę."""
        ile, v = (x - self.x, self.vx) if x is not None else (y - self.y, self.vy)
        return ile / v if abs(v) > 1 and ile / v >= 0 else None


STARE_S = 1.0                                 # tyle wolno wierzyć wynikowi szybkiego oka z dawnej klatki
STANU = 60000                                 # najdłuższy zapis zmiennej stan
PYTA_CO_S, PYTA_NAJRZADZIEJ_S = 1.0, 30.0    # zgubiona rzecz: tyle mija do następnego pytania „gdzie to jest”; za każdym razem dwa razy dłużej
POTWIERDZ_S = 45.0                            # co tyle rzecz śledzona po wyglądzie jest sprawdzana, czy to dalej ona
ODPOWIEDZI_S = 25.0                           # po tylu sekundach bez odpowiedzi pytanie przepadło


class _Koniec(BaseException):   # nie Exception: „except Exception” w programie ma go nie połknąć
    pass


def _barwa(k) -> tuple:
    if isinstance(k, str):
        k = k.lstrip("#")
        return int(k[0:2], 16), int(k[2:4], 16), int(k[4:6], 16)
    return tuple(int(v) for v in k[:3])


class Obraz:
    """Jedna klatka. obszar w metodach to (x0, y0, x1, y1) w pikselach zrzutu; bez niego cały obszar refleksu."""

    def __init__(self, obraz, t, nr, nowa, stoi, przed):
        self.obraz, self.t, self.nr, self.nowa, self.stoi, self._przed = obraz, t, nr, nowa, stoi, przed

    def wytnij(self, obszar=None):
        x0, y0, x1, y1 = _oko.przytnij(obszar)
        return self.obraz[y0:y1, x0:x1].copy()

    def kolor(self, x, y, r=1):
        """Środkowa barwa kwadratu wokół punktu: (r, g, b)."""
        x0, y0, x1, y1 = _oko.przytnij((x - r, y - r, x + r + 1, y + r + 1))
        w = self.obraz[y0:y1, x0:x1].reshape(-1, 3)
        return tuple(int(v) for v in np.median(w, axis=0)) if len(w) else (0, 0, 0)

    def maska(self, kolor, tol=40, obszar=None):
        """255 tam, gdzie barwa jest blisko podanej (albo jednej z listy), 0 gdzie indziej. Rozmiar taki jak obszar."""
        x0, y0, x1, y1 = _oko.przytnij(obszar)
        w, m = self.obraz[y0:y1, x0:x1], None
        for k in kolor if isinstance(kolor, list) else [kolor]:
            r, g, b = _barwa(k)
            j = cv2.inRange(w, (max(r - tol, 0), max(g - tol, 0), max(b - tol, 0)), (min(r + tol, 255), min(g + tol, 255), min(b + tol, 255)))
            m = j if m is None else cv2.bitwise_or(m, j)
        return m

    def ile(self, kolor, tol=40, obszar=None):
        """Ile pikseli ma tę barwę."""
        return int(cv2.countNonZero(self.maska(kolor, tol, obszar)))

    def plamy(self, kolor, tol=40, obszar=None, najmniej=20):
        """Skupiska tej barwy, od największego: x, y (środek), x0, y0, x1, y1, szer, wys, ile."""
        px, py, _, _ = _oko.przytnij(obszar)
        n, _, s, c = cv2.connectedComponentsWithStats(self.maska(kolor, tol, obszar), connectivity=8)
        w = [Plama(px + round(c[i][0]), py + round(c[i][1]), px + int(s[i][0]), py + int(s[i][1]), px + int(s[i][0] + s[i][2]), py + int(s[i][1] + s[i][3]),
                   int(s[i][2]), int(s[i][3]), int(s[i][4])) for i in range(1, n) if s[i][4] >= najmniej]
        return sorted(w, key=lambda p: -p.ile)[:60]

    def zmiana(self, obszar=None, od=None, prog=24):
        """Jaka część obszaru (0-1) wygląda inaczej niż na poprzedniej klatce albo na klatce od."""
        inna = od.obraz if isinstance(od, Obraz) else self._przed
        if inna is None:
            return 0.0
        x0, y0, x1, y1 = _oko.przytnij(obszar)
        r = cv2.absdiff(self.obraz[y0:y1, x0:x1], inna[y0:y1, x0:x1])
        return 1 - cv2.countNonZero(cv2.inRange(r, (0, 0, 0), (prog, prog, prog))) / max(1, (x1 - x0) * (y1 - y0))

    def szukaj(self, wzor, obszar=None, prog=0.8):
        """Gdzie na obrazie jest wycinek wzor (z wytnij): x, y (środek), pewnosc. None, gdy go nie ma."""
        x0, y0, x1, y1 = _oko.przytnij(obszar)
        h, w = wzor.shape[:2]
        if x1 - x0 < w or y1 - y0 < h:
            return None
        if wzor.std(axis=(0, 1)).max() < 2:   # wycinek jednej barwy: korelacja nic na nim nie znaczy, liczy się sama barwa
            inny, _, gdzie, _ = cv2.minMaxLoc(cv2.matchTemplate(self.obraz[y0:y1, x0:x1], wzor, cv2.TM_SQDIFF_NORMED))
            ile = 1 - inny
        else:
            _, ile, _, gdzie = cv2.minMaxLoc(cv2.matchTemplate(self.obraz[y0:y1, x0:x1], wzor, cv2.TM_CCOEFF_NORMED))
        return Trafienie(x0 + gdzie[0] + w // 2, y0 + gdzie[1] + h // 2, round(ile, 3)) if ile >= prog else None

    def napisy(self, obszar=None):
        """Teksty z ekranu z miejscami. Trwa kilkadziesiąt ms, więc nie w każdej klatce."""
        x0, y0, x1, y1 = _oko.przytnij(obszar)
        _oko.pytan += 1
        _pros("czytaj", _oko.pytan, x0 - _oko.x0, y0 - _oko.y0, x1 - x0, y1 - y0)
        return [Napis(t, _oko.x0 + (a + c) // 2, _oko.y0 + (b + d) // 2, _oko.x0 + a, _oko.y0 + b, _oko.x0 + c, _oko.y0 + d) for t, a, b, c, d, _ in _odpowiedz(_oko.pytan)]

    def napis(self, obszar=None):
        return " ".join(n.tekst for n in self.napisy(obszar))

    def gdzie(self, co, obszar=None, czekaj=0.0):
        """Rzecz opisana słowami: x, y (środek), x0, y0, x1, y1, szer, wys, pewnosc, nazwa. None: nie widać jej albo jeszcze nie wiadomo, gdzie jest."""
        w = _znajdz(self, co, obszar, czekaj, False)
        return w[0] if w else None

    def wszystkie(self, co, obszar=None, czekaj=0.0):
        """Wszystkie takie rzeczy naraz, od najpewniejszej."""
        return _znajdz(self, co, obszar, czekaj, True)

    def rzeczy(self, nazwa, czekaj=0.03):
        """Rzeczy o nazwie podanej w rozpoznaj(), od najpewniejszej, na tej klatce: x, y, x0, y0, x1, y1, szer, wys, vx, vy, pewnosc, nr, skad, byla, od, wiek."""
        return _rzeczy(self, str(nazwa), czekaj)


class _Oko:
    def __init__(self, d: dict, sygnal: int):
        self.W, self.H, self.x0, self.y0, self.szer, self.wys, self.start, self.sygnal = d["W"], d["H"], d["x0"], d["y0"], d["szer"], d["wys"], d["start"], sygnal
        with open(d["plik"], "rb") as f:
            self.pamiec = mmap.mmap(f.fileno(), 0, prot=mmap.PROT_READ)
        self.miejsc = struct.unpack_from("I", self.pamiec, 12)[0]
        self.krok = (self.W * self.H * 4 + 16383) & ~16383
        self.nr, self.ostatni, self.probka, self.zmiana_o = 0, None, None, d["start"]
        self.oddany, self.klatek, self.praca, self.wyslane_o = 0.0, 0, [], 0.0
        self.t_klatki, self.pytan = 0.0, 0
        self.wyniki, self.widziane = _wyniki.Odczyt(d["wyniki"]) if d.get("wyniki") else None, (0, 0.0, {})
        self.stan_o = ""

    def przytnij(self, o):
        if o is None:
            return self.x0, self.y0, self.x0 + self.W, self.y0 + self.H
        x0, y0, x1, y1 = (int(round(v)) for v in o)
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        return max(x0, self.x0), max(y0, self.y0), max(min(x1, self.x0 + self.W), max(x0, self.x0)), max(min(y1, self.y0 + self.H), max(y0, self.y0))

    def najnowsza(self) -> int:
        return struct.unpack_from("Q", self.pamiec, 16)[0]

    def zyje(self):
        """Co pół sekundy znak życia i tempo pętli: po nim nadzór poznaje program, który się zawiesił."""
        teraz = time.perf_counter()
        if self.oddany:
            self.praca.append(teraz - self.oddany)
            self.oddany = 0.0
        if teraz - self.wyslane_o > 0.5:
            _pros("zyje", self.klatek, round(sorted(self.praca)[len(self.praca) // 2] * 1000, 2) if self.praca else 0, round(max(self.praca, default=0) * 1000, 1))
            self.wyslane_o, self.praca = teraz, []
            if _stan and (s := _zapakuj()) != self.stan_o:
                self.stan_o = s
                _pros("stan", s, False)

    def patrz(self, czekaj: float):
        self.zyje()
        _odbierz()
        koniec = time.perf_counter() + czekaj
        while True:
            n = self.najnowsza()
            if n != self.nr and (o := self._wez(n)) is not None:
                self.oddany = time.perf_counter()
                self.klatek += 1
                return o
            zostalo = koniec - time.perf_counter()
            if zostalo <= 0:
                break
            if select.select([self.sygnal], [], [], min(zostalo, 0.25))[0]:
                os.read(self.sygnal, 65536)
            else:
                self.zyje()
        s, teraz = self.ostatni, time.perf_counter()
        if s is None:
            return self.patrz(1.0)
        self.oddany = teraz
        self.ostatni = o = Obraz(s.obraz, teraz - self.start, s.nr, False, teraz - self.zmiana_o, s.obraz)
        return o

    def _wez(self, n: int):
        i = n % self.miejsc
        a = np.frombuffer(self.pamiec, np.uint8, self.W * self.H * 4, OPIS + i * self.krok).reshape(self.H, self.W, 4)
        plotno = np.zeros((self.wys, self.szer, 3), np.uint8)
        plotno[self.y0:self.y0 + self.H, self.x0:self.x0 + self.W] = cv2.cvtColor(a, cv2.COLOR_BGRA2RGB)
        nr, kiedy, _ = struct.unpack_from("Qdd", self.pamiec, 64 + i * MIEJSCE)
        if nr != n:   # oko zdążyło wpisać tu nowszą klatkę: ta jest posklejana z dwóch
            return None
        probka = plotno[self.y0:self.y0 + self.H:4, self.x0:self.x0 + self.W:4]
        if self.probka is None or np.count_nonzero(cv2.absdiff(np.ascontiguousarray(probka), self.probka) > 16) > probka.size * 0.002:
            self.zmiana_o = kiedy
        self.probka = np.ascontiguousarray(probka)
        self.nr, self.t_klatki = n, kiedy
        self.ostatni = Obraz(plotno, kiedy - self.start, n, True, max(0.0, kiedy - self.zmiana_o), self.ostatni.obraz if self.ostatni else None)
        return self.ostatni


# ---- co może program ----
def patrz(czekaj=0.1):
    return _oko.patrz(czekaj)


_wcisniete_do: dict = {}
_ostatnie: dict = {}
_trzymane: tuple = ()


def nacisnij(klawisz, ms=45, przerwa=0.0):
    teraz, k = time.perf_counter(), str(klawisz).lower()
    if teraz < _wcisniete_do.get(k, 0) or teraz - _ostatnie.get(k, -1e9) < przerwa:
        return False
    _ostatnie[k], _wcisniete_do[k] = teraz, teraz + ms / 1000 + 0.012   # chwila przerwy, żeby program widział dwa naciśnięcia, a nie jedno długie
    _pros("nacisnij", k, float(ms))
    return True


def trzymaj(*klawisze):
    global _trzymane
    chce = tuple(sorted({str(k).lower() for k in klawisze if k}))
    if chce != _trzymane:
        _trzymane = chce
        _pros("trzymaj", *chce)


def klik(x, y, ms=25, przycisk="lewy"):
    _pros("klik", float(x), float(y), float(ms), str(przycisk))


def mysz(x, y, wcisnieta=None):
    _pros("mysz", float(x), float(y), None if wcisnieta is None else bool(wcisnieta))


def przeciagnij(x0, y0, x1, y1, ms=120):
    _pros("przeciagnij", float(x0), float(y0), float(x1), float(y1), float(ms))


def przewin(ile, x=None, y=None):
    """Dodatnie w górę, ujemne w dół, w pikselach."""
    _pros("przewin", int(ile), None if x is None else float(x), None if y is None else float(y))


def pisz(tekst):
    _pros("pisz", str(tekst))


_spij = time.sleep


def czekaj(s):
    koniec = time.perf_counter() + s
    _oko.zyje()   # praca pętli kończy się tutaj: spanie nią nie jest
    while (zostalo := koniec - time.perf_counter()) > 0:
        if zostalo > 0.02:
            _odbierz(min(zostalo - 0.01, 0.2))     # w tym czasie może przyjść prośba o oddanie stanu albo spóźniona odpowiedź
        else:
            _spij(zostalo)
        _oko.zyje()


def teraz():
    return time.perf_counter() - _oko.start


def zanotuj(*co):
    _pros("zanotuj", " ".join(str(c) for c in co)[:300])


def zdjecie(opis=""):
    _pros("zdjecie", str(opis)[:80])


def budz(powod=""):
    _pros("budz", str(powod)[:300])


def koniec(powod=""):
    raise _Koniec(str(powod))


class Sledz:
    """Ruch jednej rzeczy z kilku ostatnich położeń: s.dodaj(o.t, x, y), potem s.vx, s.vy (piksele na sekundę), s.za(0.2), s.kiedy(x=300)."""

    def __init__(self, ile=6, przerwa=0.25):
        self.p, self.przerwa, self.vx, self.vy = deque(maxlen=ile), przerwa, 0.0, 0.0

    def dodaj(self, t, x, y):
        if self.p and t - self.p[-1][0] > self.przerwa:
            self.p.clear()
        if self.p and t <= self.p[-1][0]:
            return self
        self.p.append((t, x, y))
        if len(self.p) >= 2:
            a = np.array(self.p, float)
            dt = a[:, 0] - a[:, 0].mean()
            self.vx, self.vy = (float((dt * (a[:, i] - a[:, i].mean())).sum() / (dt * dt).sum()) for i in (1, 2))
        return self

    def za(self, s):
        """Gdzie będzie za tyle sekund."""
        return (self.p[-1][1] + self.vx * s, self.p[-1][2] + self.vy * s) if self.p else None

    def kiedy(self, x=None, y=None):
        """Za ile sekund dojdzie do x albo y; None, gdy stoi albo idzie w drugą stronę."""
        if len(self.p) < 2:
            return None
        ile, v = (x - self.p[-1][1], self.vx) if x is not None else (y - self.p[-1][2], self.vy)
        return ile / v if abs(v) > 1 and ile / v >= 0 else None


# ---- rozumienie: o znaczenie pyta nadzorcę, a wygląd pilnuje sam (refleks_wzrok.py) ----
class _Pytanie:
    """Jedno pytanie, na które odpowiedź przychodzi później."""

    def __init__(self):
        self.numer, self.od, self.nastepne, self.klatka, self.odpowiedz = None, 0.0, 0.0, None, None

    def zadaj(self, co: str, *dane):
        _oko.pytan += 1
        self.numer, self.od, self.klatka = _oko.pytan, time.perf_counter(), _oko.ostatni
        _czekaja[self.numer] = self._przyszla
        _pros(co, self.numer, *dane)

    def _przyszla(self, d):
        self.numer = None
        self.odebrana(d)

    def odebrana(self, d):
        self.odpowiedz = d

    def zajete(self) -> bool:
        if self.numer is not None and time.perf_counter() - self.od > ODPOWIEDZI_S:
            _czekaja.pop(self.numer, None)
            self.numer = None
        return self.numer is not None


class _Gdzie(_Pytanie):
    def __init__(self, okno: tuple, wiele: bool):
        super().__init__()
        self.okno, self.wiele, self.s, self.odstep, self.sprawdzona = okno, wiele, _wzrok.Szukana(), PYTA_CO_S, 0.0

    def odebrana(self, d):
        teraz, ramki = time.perf_counter(), [[r[0] + _oko.x0, r[1] + _oko.y0, r[2] + _oko.x0, r[3] + _oko.y0, *r[4:]] for r in d.get("ramki") or []]
        self.nastepne, self.sprawdzona = teraz + self.odstep, teraz
        if "ramki" in d and d.get("klatka") != self.klatka.nr:    # nadzór nie zdążył na tę klatkę, więc miejsca są z innej: pyta jeszcze raz
            self.nastepne = teraz
            return
        if "ramki" not in d:                 # nie „nie ma”, tylko „nie wiadomo”: znany wygląd zostaje
            self.odstep = min(self.odstep * 2, PYTA_NAJRZADZIEJ_S)
            return
        self.s.naucz(self.klatka.obraz, ramki, self.okno, self.wiele)
        self.odpowiedz = bool(ramki)
        self.odstep = PYTA_CO_S if ramki else min(self.odstep * 2, PYTA_NAJRZADZIEJ_S)

    def warto(self, o: Obraz, jest: bool) -> bool:
        teraz = time.perf_counter()
        if teraz < self.nastepne or self.zajete():
            return False
        if self.odpowiedz is None or jest and teraz - self.sprawdzona > POTWIERDZ_S or not jest and self.odpowiedz:
            return True
        return not jest and (teraz - self.sprawdzona > PYTA_NAJRZADZIEJ_S or o.zmiana(self.okno, od=self.klatka) > 0.004)    # nie było jej: pyta znowu dopiero, gdy coś się zmieniło


_szukane: dict = {}
_pytania: dict = {}


def _znajdz(o: Obraz, co, obszar, czekaj: float, wiele: bool) -> list:
    okno, koniec_ = _oko.przytnij(obszar), time.perf_counter() + czekaj
    if (klucz := (str(co), okno, wiele)) not in _szukane:
        _szukane[klucz] = _Gdzie(okno, wiele)
    g = _szukane[klucz]
    while True:
        _odbierz()
        w = [Rzecz((r[0] + r[2]) // 2, (r[1] + r[3]) // 2, *r[:4], r[2] - r[0], r[3] - r[1], r[4], r[5] or str(co)) for r in g.s.znajdz(o.obraz, okno, wiele)]
        if g.warto(o, bool(w)):
            g.zadaj("gdzie", str(co)[:300], okno[0] - _oko.x0, okno[1] - _oko.y0, okno[2] - okno[0], okno[3] - okno[1], 12 if wiele else 1)
        if w or time.perf_counter() >= koniec_:
            return w
        o = _oko.patrz(min(0.1, max(0.0, koniec_ - time.perf_counter())))


def pytaj(pytanie, czekaj=8.0, obszar=None):
    """Pytanie o to, co widać i co jest na stronie: True, False, liczba albo tekst; None, gdy nie wiadomo. Gdy nic się nie zmieniło, odpowiedź jest ta sama co przedtem i od razu."""
    if _oko.ostatni is None:
        _oko.patrz(1.0)
    okno, koniec_ = _oko.przytnij(obszar), time.perf_counter() + czekaj
    p = _pytania.setdefault((str(pytanie), okno), _Pytanie())
    _odbierz()
    if not p.zajete() and time.perf_counter() >= p.nastepne:
        p.nastepne = time.perf_counter() + 0.5
        p.zadaj("pytaj", str(pytanie)[:600], okno[0] - _oko.x0, okno[1] - _oko.y0, okno[2] - okno[0], okno[3] - okno[1])
    _czekaj_na(p, koniec_)
    return (p.odpowiedz or {}).get("odp")


def _czekaj_na(p: _Pytanie, koniec_: float):
    while p.zajete() and (zostalo := koniec_ - time.perf_counter()) > 0:
        _odbierz(min(zostalo, 0.2))
        _oko.zyje()
    _oko.oddany = 0.0


def odswiez(czekaj=40.0):
    """Wczytuje stronę od nowa (tylko w dyżurze). Fałsz: nie wczytała się. Za częste prośby nadzór sam rozciąga w czasie."""
    p = _Pytanie()
    p.zadaj("odswiez")
    _czekaj_na(p, time.perf_counter() + czekaj)
    for g in _szukane.values():
        g.s.zapomnij_miejsce()
        g.odpowiedz, g.nastepne, g.odstep = None, 0.0, PYTA_CO_S
    if not (ok := bool((p.odpowiedz or {}).get("ok"))):
        zanotuj("strona się nie wczytała:", (p.odpowiedz or {}).get("powod") or "za długo")
    return ok


# ---- szybkie oko: rzeczy z nazwy, na każdej klatce (refleks_widz.py) ----
_rozpoznawane: dict = {}      # nazwa i opis po angielsku
_gdzie_rozpoznaje = None


def rozpoznaj(obszar=None, czekaj=0.0, **rzeczy):
    """Mówi szybkiemu oku, czego ma szukać: rozpoznaj(ptak="yellow bird", rura="green pipe"). Oddaje to samo co jakosc()."""
    global _gdzie_rozpoznaje
    if not rzeczy or len(rzeczy) > 6:
        raise ValueError("rozpoznaj() przyjmuje od 1 do 6 rzeczy: nazwa=\"opis po angielsku\"")
    okno, koniec_ = _oko.przytnij(obszar), time.perf_counter() + czekaj
    _rozpoznawane.clear()
    _sledzone.clear()
    _rozpoznawane.update({str(n)[:40]: " ".join(str(o).split())[:120] for n, o in rzeczy.items()})
    _gdzie_rozpoznaje = okno
    _pros("rozpoznaj", json.dumps(_rozpoznawane, ensure_ascii=False), okno[0] - _oko.x0, okno[1] - _oko.y0, okno[2] - _oko.x0, okno[3] - _oko.y0)
    while time.perf_counter() < koniec_ and None in jakosc().values():
        if _bez_oka:
            _oko.patrz(0.1)
        else:
            _odbierz(0.1)
        _oko.zyje()
    _oko.oddany = 0.0
    return jakosc()


def jakosc():
    """{nazwa: na ile oko zgadza się z nauczycielem, 0-1}. None: jeszcze się jej uczy."""
    if _bez_oka:
        if _oko.ostatni is not None:
            for n in _rozpoznawane:
                _rzeczy_bez_oka(_oko.ostatni, n)
        return {n: 0.5 if n in _sledzone and _sledzone[n][0].nastepny > 1 else None for n in _rozpoznawane}
    s = (_oko.wyniki.stan() if _oko.wyniki else {}).get("rzeczy") or {}
    return {n: (0.6 if s[n]["jakosc"] is None else s[n]["jakosc"]) if n in s and s[n]["gotowe"] else None for n in _rozpoznawane}


def _rzeczy(o: Obraz, nazwa: str, czekaj: float) -> list:
    if nazwa not in _rozpoznawane:
        raise ValueError(f"o.rzeczy(\"{nazwa}\"): tej nazwy nie ma w rozpoznaj(), są: {', '.join(_rozpoznawane) or 'żadne'}")
    if _bez_oka:
        return _rzeczy_bez_oka(o, nazwa)
    if _oko.widziane[0] != o.nr:
        koniec_ = time.perf_counter() + czekaj
        while (n := _oko.wyniki.numer()) < o.nr and time.perf_counter() < koniec_:
            _spij(0.0004)
        if w := _oko.wyniki.klatka(o.nr) or (_oko.wyniki.klatka(n) if n else None):
            _oko.widziane = o.nr if n >= o.nr else 0, w[0], w[1]
    _, t, r = _oko.widziane
    if t and o.t + _oko.start - t > STARE_S:      # oko stanęło: rzeczy sprzed sekundy nie ma już tam, gdzie były
        return []
    dt, w = min(0.3, max(-0.05, o.t + _oko.start - t)) if t else 0.0, []      # wynik z innej klatki: przesuwa rzecz tam, gdzie powinna być teraz
    for nr, x0, y0, x1, y1, vx, vy, p, wiek, sx, sy, bx, by, od, ax, ay in r.get(nazwa, ()):
        x0, x1, y0, y1 = x0 + _oko.x0, x1 + _oko.x0, y0 + _oko.y0, y1 + _oko.y0
        w.append(Rzecz(round((x0 + x1) / 2, 1), round((y0 + y1) / 2, 1), round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1), round(x1 - x0, 1), round(y1 - y0, 1), p, nazwa, nr, vx, vy,
                       round(max(0.0, wiek + dt), 3), (sx + _oko.x0, sy + _oko.y0), (bx + _oko.x0, by + _oko.y0), round(od - _oko.start, 2), ax, ay).za(dt))
    return w


_bez_oka, _sledzone = False, {}


def _rzeczy_bez_oka(o: Obraz, nazwa: str) -> list:
    """Na tym Macu nie ma szybkiego oka: rzecz wskazuje model, dalej pilnuje jej wycinek, a numer, prędkość i to, skąd przyszła, daje ten sam ślad, co z okiem."""
    s, nr, w = _sledzone.get(nazwa) or (_slad.Slady(0.5, 0.4), None, [])
    if nr != o.nr:
        r = [[r.x0, r.y0, r.x1, r.y1, max(0.5, r.pewnosc)] for r in _znajdz(o, _rozpoznawane[nazwa], _gdzie_rozpoznaje, 0.0, True)]
        w = [Rzecz(round((q.x[0] + q.x[2]) / 2, 1), round((q.x[1] + q.x[3]) / 2, 1), *(round(float(v), 1) for v in q.x), round(float(q.x[2] - q.x[0]), 1), round(float(q.x[3] - q.x[1]), 1), round(q.wynik, 2), nazwa,
                   q.nr, *(round(float(v), 1) for v in q.v), 0.0, tuple(map(float, q.skad)), tuple(map(float, q.byla)), round(q.od, 2), *(round(float(v)) for v in q.ruch.a)) for q in s.krok(o.t, np.array(r, float).reshape(-1, 5))]
        w.sort(key=lambda r: -r.pewnosc)
        _sledzone[nazwa] = s, o.nr, w
    return w


def zdarzenie(nazwa, pewnosc=1.0, rzecz=None):
    """Coś się stało i ma zostać policzone. Bilans z przedziałem niepewności i obrazki niepewnych dostaje model, także w trakcie."""
    r = [None] * 4 if rzecz is None else [float(v) for v in (rzecz.x0, rzecz.y0, rzecz.x1, rzecz.y1)]
    _pros("zdarzenie", str(nazwa)[:80], min(1.0, max(0.0, float(pewnosc))), *r)


# ---- stan: to, co ma przetrwać podmianę programu ----
_stan: dict = {}


def _czysty(x, gleb=0):
    if isinstance(x, (bool, int, float, str)) or x is None:
        return x if not isinstance(x, float) or math.isfinite(x) else None
    if isinstance(x, np.generic):
        return _czysty(x.item())
    if gleb > 6:
        return None
    if isinstance(x, dict):
        return {k if isinstance(k, (bool, int, float, str)) or k is None else _czysty(k, gleb + 1) if isinstance(k, (tuple, np.generic)) else str(k): _czysty(v, gleb + 1) for k, v in x.items()}
    if isinstance(x, tuple):
        return tuple(_czysty(v, gleb + 1) for v in x)
    if isinstance(x, (set, frozenset)):
        return {_czysty(v, gleb + 1) for v in x}
    if isinstance(x, (list, deque, np.ndarray)):
        return [_czysty(v, gleb + 1) for v in x]
    return None


_dobry_stan, _za_duzy = "{}", False


def _zapakuj() -> str:
    """Stan, który nie mieści się w zapisie, nie może skasować poprzedniego: dyżur zapomniałby wszystko, co już widział."""
    global _dobry_stan, _za_duzy
    try:
        t = repr(_czysty(_stan))
    except (TypeError, RecursionError):
        t = ""
    if t and len(t) <= STANU:
        _dobry_stan, _za_duzy = t, False
    elif not _za_duzy:
        _za_duzy = True
        zanotuj(f"stan jest za duży ({len(t)} znaków, mieści się {STANU}): po podmianie wróci poprzedni. Usuwaj z niego to, co stare" if t else "stanu nie da się zapisać: po podmianie wróci poprzedni")
    return _dobry_stan


# ---- strojenie: liczby, których model nie jest pewien (refleks_strojenie.py) ----
_stroik = None


def nastaw(nazwa, wartosc, od=None, do=None):
    """Liczba do dostrojenia. W jednej próbie zawsze ta sama, po wynik() bywa inna."""
    return _stroik.nastaw(nazwa, wartosc, od, do)


def wynik(punkty, opis=""):
    """Koniec jednej próby: im więcej punktów, tym lepiej."""
    punkty = float(punkty)
    if not math.isfinite(punkty):
        zanotuj("wynik, który nie jest liczbą:", punkty)
        return
    uzyte = _stroik.wynik(punkty)
    _pros("wynik", punkty, str(opis)[:200], json.dumps(uzyte), json.dumps(_stroik.do_zapisu()))
    if _stroik.utknelo() and not _stroik.mowil:
        _stroik.mowil = True
        budz(f"strojenie już nie pomaga: {len(_stroik.proby)} prób i żadna z ostatnich nie pobiła wcześniejszych. Trzeba zmienić sam program")


def zglos(opis=""):
    """To jest błąd w tym, co testujesz: ta chwila trafia do raportu z filmem."""
    _pros("zglos", str(opis)[:300])


# ---- rozmowa z nadzorem ----
def _pros(*co):
    dane = (json.dumps([_oko.nr if _oko else 0, _oko.t_klatki if _oko else 0, *co], ensure_ascii=False, separators=(",", ":"), default=str) + "\n").encode()
    while dane:
        dane = dane[os.write(_prosby, dane):]


_zebrane = b""
_czekaja: dict = {}       # numer pytania i co zrobić z odpowiedzią


def _odbierz(czekaj: float = 0.0):
    """Odpowiedzi przychodzą drugim potokiem, w dowolnej kolejności. Spóźniona, na którą nikt już nie czeka, przepada."""
    global _zebrane
    if select.select([_odpowiedzi], [], [], max(0.0, czekaj))[0]:
        *linie, _zebrane = (_zebrane + os.read(_odpowiedzi, 65536)).split(b"\n")
        for nr, d in map(json.loads, linie):
            if nr == 0:                           # model podał lepszy program: ten oddaje, co pamięta, i czeka, aż tamten przejmie grę
                _pros("stan", _zapakuj(), True)
                _spij(60)
            if odbierz := _czekaja.pop(nr, None):
                odbierz(d)


def _odpowiedz(pytanie: int):
    """Napisy: bez odpowiedzi przez sekundę nic nie zostało przeczytane."""
    koniec_, wynik_ = time.perf_counter() + 1.0, []
    _czekaja[pytanie] = wynik_.append
    while not wynik_ and (zostalo := koniec_ - time.perf_counter()) > 0:
        _odbierz(zostalo)
    _czekaja.pop(pytanie, None)
    _oko.oddany = 0.0   # czytanie to nie praca pętli
    return wynik_[0] if wynik_ else []


class _Druk:
    """print w programie to notatka."""
    def __init__(self):
        self.linia = ""

    def write(self, t):
        self.linia += t
        while "\n" in self.linia:
            l, self.linia = self.linia.split("\n", 1)
            if l.strip():
                zanotuj(l)

    def flush(self):
        pass


def _blad(e: BaseException, linie: list) -> str:
    if isinstance(e, SyntaxError):
        nr, opis = e.lineno or 0, e.msg
    else:
        nr = next((f.lineno for f in reversed(traceback.extract_tb(e.__traceback__)) if f.filename == TEN), 0)
        opis = f"{type(e).__name__}: {e}"
    return f"linia {nr} „{linie[nr - 1].strip()[:120]}”: {opis}"[:600] if 0 < nr <= len(linie) else opis[:600]


def _na_koniec(powod: str, rodzaj: str):
    """Ostatni stan idzie przed pożegnaniem: następna próba może zacząć od niego."""
    if _oko is not None and _stan:
        _pros("stan", _zapakuj(), False)
    _pros("koniec", powod, rodzaj)


_oko = None
_prosby, _odpowiedzi = int(sys.argv[2]), int(sys.argv[3])

if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))   # jedyny plik, do którego sięga, to własne błędy: ma nie zapchać dysku
    ctypes.CDLL(None).pthread_set_qos_class_self_np(0x21, 0)   # szybkie rdzenie: na oszczędnych pętla bywa trzy razy wolniejsza
    cv2.setNumThreads(2)
    cv2.connectedComponentsWithStats(cv2.inRange(np.zeros((64, 64, 3), np.uint8), (0, 0, 0), (1, 1, 1)))   # pierwsze wywołanie jest wolne: niech pójdzie teraz
    gc.collect()
    gc.freeze()
    _pros("gotowy")
    dane = json.loads(sys.stdin.readline() or "{}")
    if not dane:
        sys.exit(0)
    zrodlo = dane["program"].split("\n")
    try:
        gotowy = compile(dane["program"], TEN, "exec")
        if dane.get("czeka"):                                  # stary program gra, dopóki nie wiadomo, że ten się skompilował
            _pros("daj stan")
            dane["stan"] = json.loads(sys.stdin.readline() or "{}").get("stan")
        _bez_oka = not dane.get("wyniki")
        _slad = _modul("refleks_slad") if _bez_oka and "rozpoznaj" in dane["program"] else None      # ładuje scipy, a to trwa
        _oko = _Oko(dane, int(sys.argv[4]))
        with contextlib.suppress(ValueError, SyntaxError, TypeError):
            _stan.update(ast.literal_eval(dane.get("stan") or "{}"))
            _dobry_stan = dane.get("stan") or "{}"
        _stroik = _strojenie.Strojenie(dane.get("nastawy"), dane.get("proby"))
        sys.stdout, time.sleep = _Druk(), czekaj   # czekaj() daje znak życia, a długi zwykły sleep wyglądałby na zawieszenie
        przestrzen = {n: globals()[n] for n in ("patrz", "nacisnij", "trzymaj", "klik", "mysz", "przeciagnij", "przewin", "pisz", "czekaj", "teraz", "zanotuj", "zdjecie", "budz", "koniec", "nastaw", "wynik", "pytaj", "odswiez", "zglos",
                                                "rozpoznaj", "jakosc", "zdarzenie",
                                                "Sledz", "Obraz", "np", "cv2", "math", "random", "time", "deque", "namedtuple")}
        _pros("ruszyl")
        exec(gotowy, {"__name__": "refleks", "OBSZAR": (_oko.x0, _oko.y0, _oko.x0 + _oko.W, _oko.y0 + _oko.H), "stan": _stan, "Miejsce": _wzrok.Miejsce, "Rytm": _czas.Rytm, **przestrzen})
        _na_koniec("program doszedł do ostatniej linii", "doszedl")
    except _Koniec as e:
        _na_koniec(str(e), "sam")
    except SystemExit:
        _na_koniec("", "sam")
    except BaseException as e:  # noqa: BLE001
        _na_koniec(_blad(e, zrodlo), "blad")
    _spij(20)   # nadzór zamyka go sam, gdy dokończy jego ostatni ruch
