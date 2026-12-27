"""Rytm: z ciągu pomiarów (jasność lampy, głośność paska, szerokość czegoś) robi odcinki „jest” i „nie ma”, a ich długości dzieli na grupy.

Próg i długości nie są podane z góry, tylko wynikają z samego sygnału: lampa bywa ciemniejsza, kamera zmienia jasność, a nadawca tempo. Nie wie nic o alfabecie Morse'a:
program sam mówi, co znaczy krótki błysk, a co długa przerwa. Działa w piaskownicy, razem z programem od modelu.
"""
from collections import namedtuple

import numpy as np

Odcinek = namedtuple("Odcinek", "stan od trwa grupa pewnosc")
NA_S = 60                      # tyle próbek na sekundę po wyrównaniu
OKOLICA_S = 12.0               # z takiej okolicy liczy, co znaczy „jasno” i „ciemno”


def _odcinki(b: np.ndarray) -> list:
    g = np.r_[0, np.flatnonzero(np.diff(b.astype(int))) + 1, len(b)]
    return [(bool(b[a]), int(a), int(c)) for a, c in zip(g[:-1], g[1:])]


def _mieszanka(x: np.ndarray, k: int):
    """k grup w logarytmach długości: środki, rozrzuty i udziały, od najkrótszej."""
    m, s, w = np.quantile(x, (np.arange(k) + 0.5) / k), np.full(k, max(x.std() / k, 0.08)), np.full(k, 1 / k)
    for _ in range(80):
        p = w * np.exp(-0.5 * ((x[:, None] - m) / s) ** 2) / s + 1e-12
        r = p / p.sum(1, keepdims=True)
        n = r.sum(0) + 1e-9
        m = (r * x[:, None]).sum(0) / n
        s, w = np.sqrt((r * (x[:, None] - m) ** 2).sum(0) / n + 0.05 ** 2), n / n.sum()
    i = np.argsort(m)
    return m[i], s[i], w[i]


def _grupy(dl: np.ndarray, najwiecej: int):
    """Tyle grup długości, ile naprawdę widać: sąsiednie muszą się różnić co najmniej 1,7 raza i mieć po kilka odcinków."""
    x = np.log(np.clip(dl, 0.01, 15))
    for k in range(min(najwiecej, max(1, len(x) // 3)), 1, -1):
        m, s, w = _mieszanka(x, k)
        if np.diff(m).min() > np.log(1.7) and w.min() * len(x) >= min(4, len(x) / (2 * k)):
            return m, s, w
    return np.array([x.mean() if len(x) else 0.0]), np.array([max(0.2, x.std() if len(x) else 0.2)]), np.array([1.0])


class Rytm:
    """r = Rytm(); w pętli r.dodaj(o.t, jasnosc); r.odcinki() oddaje wszystko od początku, policzone na nowo, więc z czasem coraz pewniejsze."""

    def __init__(self):
        self.t: list[float] = []
        self.v: list[float] = []

    def dodaj(self, t, wartosc):
        if not self.t or t > self.t[-1]:
            self.t.append(float(t))
            self.v.append(float(wartosc))
        return self

    def odcinki(self, swiecenia=2, przerwy=3) -> list:
        """[Odcinek(stan, od, trwa, grupa, pewnosc)]: stan True to „jest” (jaśniej), grupa 0 to najkrótsze, 1 dłuższe i tak dalej, osobno dla „jest” i „nie ma”.
        swiecenia, przerwy: najwięcej tyle grup. Ostatni odcinek może jeszcze trwać."""
        if len(self.t) < 8 or self.t[-1] - self.t[0] < 0.5:
            return []
        n = int((self.t[-1] - self.t[0]) * NA_S) + 1
        s = np.interp(self.t[0] + np.arange(n) / NA_S, self.t, self.v)
        u = self._wzgledem_okolicy(s)
        if u is None:
            return []
        dol = u[u < 0.3]
        szum = 1.48 * float(np.median(np.abs(dol - np.median(dol)))) if len(dol) else 0.0
        prog, b, jest = float(np.clip(8 * szum, 0.25, 0.5)), np.zeros(n, bool), False      # błysk krótszy niż klatka filmu świeci tylko częściowo
        for i, v in enumerate(u):
            jest = v > prog * 0.8 if jest else v > prog
            b[i] = jest
        o = _odcinki(b)
        nie = [c - a for stan, a, c in o if not stan]
        for stan, a, c in o:
            if not stan and a > 0 and c - a < 0.3 * np.median(nie):
                b[a:c] = True                          # mignięcie w środku błysku to nie przerwa
        o = _odcinki(b)
        model = {st: _grupy(np.array([(c - a) / NA_S for stan, a, c in o if stan == st]), ile) for st, ile in ((True, swiecenia), (False, przerwy))}
        w = []
        for stan, a, c in o:
            m, sg, wa = model[stan]
            x = np.log(np.clip((c - a) / NA_S, 0.01, 15))
            q = wa * np.exp(-0.5 * ((np.clip(x, m[0], m[-1]) - m) / sg) ** 2) / sg + 1e-12
            q /= q.sum()
            g, pewnosc = int(q.argmax()), float(q.max())
            if x > m[-1] + np.log(1.9) and stan:       # dużo dłuższe niż wszystkie grupy: coś osobnego
                g, pewnosc = len(m), 1.0
            w.append(Odcinek(stan, round(self.t[0] + a / NA_S, 3), round((c - a) / NA_S, 3), g, round(pewnosc, 3)))
        return w

    @staticmethod
    def _wzgledem_okolicy(s: np.ndarray):
        """0 to „ciemno”, 1 to „jasno” w tej części nagrania. None: nic tu nie miga."""
        n, okolo, rozstep = len(s), int(OKOLICA_S * NA_S), None
        d, g = np.empty(n), np.empty(n)
        caly = np.percentile(s, 99) - np.percentile(s, 15)
        if caly < 1e-6:
            return None
        for i in range(0, n, 5):
            a, b = np.percentile(s[max(0, i - okolo):i + okolo], (15, 99))
            if b - a < 0.35 * (rozstep or caly):       # długo nic nie świeciło: „jasno” zostaje takie, jakie było
                b = a + 0.8 * (rozstep or caly)
            else:
                rozstep = b - a if rozstep is None else 0.9 * rozstep + 0.1 * (b - a)
            d[i:i + 5], g[i:i + 5] = a, b
        return (s - d) / np.maximum(g - d, 1e-6)
