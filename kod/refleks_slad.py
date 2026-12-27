"""Ślady: która ramka z tej klatki to ta sama rzecz co przed chwilą, dokąd leci i na ile to pewne.

Zasada z ByteTracka (Zhang i in., 2022): najpierw pasują do siebie ramki pewne, a dopiero potem niepewne, i tylko do śladów, które już są. Dzięki temu auto za innym autem
nie gubi numeru, a odbicie światła na jezdni nie zakłada nowego. Ruch liczy się w sekundach, a nie w klatkach, bo sieć nie patrzy na każdą.
"""
import collections
import math

import numpy as np
from scipy.optimize import linear_sum_assignment

WSPOLNE_SLABE = 0.3                     # niepewna ramka przedłuża ślad tylko wtedy, gdy naprawdę się z nim pokrywa: inaczej urwany kawałek nowego auta na skraju obrazu przejmuje numer tego, które właśnie wyjechało
NOWY, PEWNY, WSPOLNE = 0.7, 0.6, 0.1    # od takiego wyniku sieci rzecz dostaje ślad, taki pasuje w pierwszej kolejności, tyle ramki muszą mieć wspólnego
DOJRZALY = 2                            # tyle klatek z rzędu, zanim rzecz pokaże się programowi
PAMIETA_S = 1.0                         # tyle ślad czeka na rzecz, która zniknęła za inną


def wspolne(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """IoU każdej ramki z a z każdą z b."""
    s = np.clip(np.minimum(a[:, None, 2:4], b[None, :, 2:4]) - np.maximum(a[:, None, :2], b[None, :, :2]), 0, None).prod(2)
    pole = lambda r: (r[:, 2] - r[:, 0]) * (r[:, 3] - r[:, 1])
    return s / (pole(a)[:, None] + pole(b)[None] - s + 1e-6)


def bez_powtorek(r: np.ndarray, prog: float = 0.75) -> np.ndarray:
    """Ta sama rzecz nazwana dwa razy („car” i „truck”): zostaje pewniejsza."""
    if len(r) < 2:
        return r
    r = r[np.argsort(-r[:, 4])]
    w, z = wspolne(r, r), []
    for i in range(len(r)):
        if not z or w[i, z].max() < prog:
            z.append(i)
    return r[z]


class Ruch:
    """Skąd dokąd leci rzecz: prosta albo parabola przez ostatnie położenia, przez tyle klatek, ile się z nią zgadza.

    Okno dobiera reguła przecięcia przedziałów (Goldenshluger i Nemirovski, 1997): auto jedzie równo, więc liczy się 9 klatek i drżenie ramki znika, a po skoku ptaka wystarczą dwie.
    Filtr Kalmana musi wybrać jedno z dwojga: na nagranej grze mylił się o 3,4 px przy przewidywaniu na 40 ms, a to okno o 0,8 px."""
    OKNO, NAJDALEJ_S, UFA = 9, 0.4, 1.5

    def __init__(self, t: float, x: float, y: float, wspolny: "Przyspieszenie"):
        self.p, self.wspolny = collections.deque([(t, x, y)], maxlen=self.OKNO), wspolny
        self.t, self.x, self.v, self.a, self.dv = t, (x, y), (0.0, 0.0), wspolny.a, 300.0      # dv: na ile pewna jest prędkość

    def dodaj(self, t: float, x: float, y: float):
        self.p.append((t, x, y))
        self.t, self.a = t, self.wspolny.a
        osie = [self._os(i + 1, self.a[i]) for i in (0, 1)]
        self.x, self.v, self.dv = (osie[0][0], osie[1][0]), (osie[0][1], osie[1][1]), max(osie[0][2], osie[1][2])
        self.wspolny.zbierz(self.p)

    def _os(self, i: int, a: float) -> tuple[float, float, float]:
        n = st = sy = stt = sty = 0.0
        dol, gora, wynik, szum = -math.inf, math.inf, (self.p[-1][i], 0.0, 300.0), self.wspolny.szum
        for q in reversed(self.p):
            t = q[0] - self.t
            if t < -self.NAJDALEJ_S:
                break
            y = q[i] - a * t * t / 2                      # bez znanego przyspieszenia zostaje prosta
            n, st, sy, stt, sty = n + 1, st + t, sy + y, stt + t * t, sty + t * y
            if n < 2 or (s := stt - st * st / n) < 1e-9:
                continue
            v, dv = (sty - st * sy / n) / s, szum / math.sqrt(s)
            dol, gora = max(dol, v - self.UFA * dv), min(gora, v + self.UFA * dv)
            if dol > gora:
                break
            wynik = (sy - v * st) / n, v, dv
        return wynik

    def za(self, t: float) -> tuple[float, float]:
        s = t - self.t
        return tuple(x + v * s + a * s * s / 2 for x, v, a in zip(self.x, self.v, self.a))

    def predkosc(self, t: float) -> tuple[float, float]:
        return tuple(v + a * (t - self.t) for v, a in zip(self.v, self.a))


class Przyspieszenie:
    """Czego o ruchu uczą się od siebie wszystkie rzeczy jednego rodzaju: jak drży ich położenie i czy coś je stale ciągnie (w grze: grawitacja)."""

    def __init__(self):
        self.a, self.szum = (0.0, 0.0), 0.8
        self.probki, self.drgania, self.ile = collections.deque(maxlen=240), collections.deque(maxlen=240), 0

    def zbierz(self, p):
        if len(p) < 8 or not 0.05 < (dt := p[-1][0] - p[0][0]) < 0.6:
            return
        d = np.array(p)
        A = np.vander(d[:, 0] - d[-1, 0], 3)
        w, *_ = np.linalg.lstsq(A, d[:, 1:], rcond=None)
        r = np.sqrt(((d[:, 1:] - A @ w) ** 2).sum(0) / (len(d) - 3))
        self.drgania.append(float(r.min()))
        if r.max() < 1.5 * self.szum + 0.3:                # w tym oknie nie było skoku
            self.probki.append(2 * w[0])
        self.ile += 1
        if self.ile % 10:
            return
        self.szum = min(3.0, max(0.25, 2.3 * float(np.median(self.drgania))))
        if len(self.probki) >= 20:
            s = np.array(self.probki)
            m = np.median(s, 0)
            rozrzut = np.median(np.abs(s - m), 0)
            self.a = tuple(float(v) if abs(v) > 2 * o else 0.0 for v, o in zip(m, rozrzut))      # auta jadą każde inaczej, więc u nich zostaje zero


class Slad:
    def __init__(self, r, t: float, wspolny: Przyspieszenie):
        self.nr, self.bok = -1, np.array([r[2] - r[0], r[3] - r[1]], float)
        self.ruch = Ruch(t, float(r[0] + r[2]) / 2, float(r[1] + r[3]) / 2, wspolny)
        self.t, self.widziany, self.od, self.z_rzedu, self.ile = t, t, t, 1, 1
        self.wyniki, self.skad, self.byla = [float(r[4])], self.ruch.x, self.ruch.x      # gdzie się pojawiła i gdzie była klatkę temu
        self.przewidz(t)

    def srodek(self) -> tuple:
        return (self.x[0] + self.x[2]) / 2, (self.x[1] + self.x[3]) / 2

    @property
    def v(self) -> tuple:
        return self.ruch.v

    def przewidz(self, t: float):
        x, y = self.ruch.za(t)
        self.t, self.x = t, np.array([x - self.bok[0] / 2, y - self.bok[1] / 2, x + self.bok[0] / 2, y + self.bok[1] / 2])

    def popraw(self, r, t: float):
        self.byla = self.ruch.x
        self.ruch.dodaj(t, float(r[0] + r[2]) / 2, float(r[1] + r[3]) / 2)
        self.bok += (np.array([r[2] - r[0], r[3] - r[1]]) - self.bok) * 0.5
        self.widziany, self.ile = t, self.ile + 1
        self.wyniki = [*self.wyniki[-11:], float(r[4])]
        self.przewidz(t)

    @property
    def wynik(self) -> float:
        return sum(self.wyniki) / len(self.wyniki)


class Slady:
    """Wszystkie rzeczy jednego rodzaju."""

    def __init__(self, nowy: float = NOWY, pewny: float = PEWNY, pamieta_s: float = PAMIETA_S):
        self.slady: list[Slad] = []
        self.wspolny = Przyspieszenie()
        self.nowy, self.pewny, self.pamieta_s, self.nastepny = nowy, pewny, pamieta_s, 1

    def _pary(self, slady: list, ramki: np.ndarray, daleko: bool, prog: float = WSPOLNE) -> tuple[list, list, list]:
        if not slady or not len(ramki):
            return [], slady, list(range(len(ramki)))
        x = np.array([s.x for s in slady])
        w = wspolne(x, ramki)
        if daleko:                                              # mała albo szybka rzecz potrafi przeskoczyć własną ramkę: wtedy liczy się odległość
            sx, sr = (x[:, None, :2] + x[:, None, 2:]) / 2, (ramki[None, :, :2] + ramki[None, :, 2:4]) / 2
            bok = np.maximum(x[:, None, 2:] - x[:, None, :2], ramki[None, :, 2:4] - ramki[None, :, :2]).max(2)
            pole = lambda r: np.maximum((r[..., 2] - r[..., 0]) * (r[..., 3] - r[..., 1]), 1)
            stosunek = np.minimum(pole(x)[:, None] / pole(ramki)[None], pole(ramki)[None] / pole(x)[:, None])
            w = np.where((w < WSPOLNE) & (stosunek > 0.35), np.clip(0.4 - 0.25 * np.hypot(*(sx - sr).transpose(2, 0, 1)) / bok, 0, None), w)
        i, j = linear_sum_assignment(-w)
        para = [(slady[a], int(b)) for a, b in zip(i, j) if w[a, b] >= prog]
        ma, zajete = {id(s) for s, _ in para}, {b for _, b in para}
        return para, [s for s in slady if id(s) not in ma], [b for b in range(len(ramki)) if b not in zajete]

    def krok(self, t: float, ramki: np.ndarray) -> list[Slad]:
        """ramki: x0, y0, x1, y1, wynik. Oddaje ślady widoczne w tej klatce."""
        for s in self.slady:
            s.przewidz(t)
        mocne, slabe = ramki[ramki[:, 4] >= self.pewny], ramki[ramki[:, 4] < self.pewny]
        para, reszta, wolne = self._pary(self.slady, mocne, False)
        para2, reszta, _ = self._pary(reszta, slabe, False, WSPOLNE_SLABE)
        para3, reszta, zostaly = self._pary(reszta, mocne[wolne], True)
        for s, r in [*((s, mocne[b]) for s, b in para), *((s, slabe[b]) for s, b in para2), *((s, mocne[wolne[b]]) for s, b in para3)]:
            s.popraw(r, t)
            s.z_rzedu += 1
            if s.nr < 0 and s.z_rzedu >= DOJRZALY:
                s.nr, self.nastepny = self.nastepny, self.nastepny + 1
        for s in reszta:
            s.z_rzedu = 0
        self.slady = [s for s in self.slady if t - s.widziany <= (self.pamieta_s if s.nr >= 0 else 0)]
        self.slady += [Slad(mocne[wolne[b]], t, self.wspolny) for b in zostaly if mocne[wolne[b]][4] >= self.nowy]
        return [s for s in self.slady if s.nr >= 0 and s.widziany == t]
