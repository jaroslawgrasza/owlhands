"""Strojenie: program od modelu sam szuka lepszych wartości swoich liczb, próba po próbie.

Model nie wie z góry, ile wcześniej skoczyć ani od ilu pikseli to już przeszkoda. W programie pisze: nastaw("wyprzedzenie", 0.12, 0.02, 0.4), a po każdej
próbie wynik(punkty). Pierwsza próba idzie na jego wartościach. Następne sprawdzają inne tam, gdzie z dotychczasowych prób wychodzi, że może być lepiej,
a co czwarta powtarza najlepszą, bo w grze jeden dobry wynik bywa szczęściem.

Prób jest mało (kilkanaście, po kilka sekund każda) i są rozchwiane, dlatego wyniki łączy proces gaussowski: mówi, czego się gdzie spodziewać i jak bardzo
nie wie. Działa w piaskownicy razem z programem, więc ma tylko numpy.
"""
import numpy as np

NAJWIECEJ, KANDYDATOW, POWTORKA_CO = 80, 400, 4
UTKNELO_PO, BEZ_POPRAWY = 12, 9      # tyle prób i tyle z nich bez lepszego wyniku: liczby już nie pomogą, trzeba zmienić program


class Liczba:
    def __init__(self, wartosc, od, do):
        self.calkowita = isinstance(wartosc, int) and not isinstance(wartosc, bool) and all(x is None or float(x).is_integer() for x in (od, do))
        w = float(wartosc)
        od = float(od) if od is not None else (w / 3 if w > 0 else w * 3 if w < 0 else -1.0)
        do = float(do) if do is not None else (w * 3 if w > 0 else w / 3 if w < 0 else 1.0)
        self.od, self.do = min(od, do, w), max(od, do, w)
        self.log = self.od > 0 and self.do / self.od >= 8    # od 5 do 500 krok o 10 znaczy na każdym końcu co innego
        self.domyslna = w

    def na_osi(self, w: float) -> float:
        if self.do == self.od:
            return 0.0
        a, b, w = (np.log(x) for x in (self.od, self.do, min(max(w, self.od), self.do))) if self.log else (self.od, self.do, min(max(w, self.od), self.do))
        return float((w - a) / (b - a))

    def z_osi(self, u: float):
        u = min(max(float(u), 0.0), 1.0)
        w = float(np.exp(np.log(self.od) + u * (np.log(self.do) - np.log(self.od)))) if self.log else self.od + u * (self.do - self.od)
        return int(round(w)) if self.calkowita else float(f"{w:.4g}")


def _jadro(a: np.ndarray, b: np.ndarray, zasieg: float) -> np.ndarray:
    r = np.sqrt(np.maximum(((a[:, None] - b[None]) ** 2).sum(-1), 0)) / zasieg * np.sqrt(5)
    return (1 + r + r * r / 3) * np.exp(-r)


def przewidz(X: np.ndarray, y: np.ndarray, gdzie: np.ndarray, srodek: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(czego się spodziewać, jak bardzo nie wiadomo) w podanych miejscach. srodek: wartości od modelu; bez wyników bliżej nich spodziewamy się lepszego."""
    prior = lambda p: -0.35 * ((p - srodek) ** 2).sum(-1)      # noqa: E731
    r, naj = y - prior(X), None
    for zasieg in (0.12, 0.2, 0.35, 0.6) if len(X) >= 4 else (0.35,):
        for szum in (0.05, 0.2, 0.5, 0.9) if len(X) >= 4 else (0.3,):
            L = np.linalg.cholesky(_jadro(X, X, zasieg) + (szum + 1e-6) * np.eye(len(X)))
            a = np.linalg.solve(L.T, np.linalg.solve(L, r))
            ocena = -0.5 * float(r @ a) - float(np.log(np.diag(L)).sum())
            if naj is None or ocena > naj[0]:
                naj = ocena, zasieg, L, a
    _, zasieg, L, a = naj
    k = _jadro(gdzie, X, zasieg)
    v = np.linalg.solve(L, k.T)
    return prior(gdzie) + k @ a, np.sqrt(np.maximum(1 - (v ** 2).sum(0), 1e-9))


class Strojenie:
    """nastawy: {nazwa: [wartość, jaka była wtedy domyślna]} z poprzednich przebiegów; proby: [[{nazwa: wartość}, punkty], ...] tego samego programu."""

    def __init__(self, nastawy: dict | None = None, proby: list | None = None, ziarno: int = 0):
        self.liczby: dict[str, Liczba] = {}
        self.wczesniej = {str(k): (float(v[0]), float(v[1])) for k, v in (nastawy or {}).items()}
        self.proby = [({str(k): float(w) for k, w in n.items()}, float(p)) for n, p in proby or []][-NAJWIECEJ:]
        self.los = np.random.default_rng(ziarno + len(self.proby))
        self.teraz: dict[str, float] = {}       # wartości tej próby: w trakcie się nie zmieniają
        self.plan: dict[str, float] = {}
        self.nr, self.mowil = len(self.proby), False

    def nastaw(self, nazwa, wartosc, od=None, do=None):
        nazwa = str(nazwa)[:40]
        if nazwa not in self.liczby:
            self.liczby[nazwa] = Liczba(wartosc, od, do)
            if self.proby and self.nr == len(self.proby) and nazwa not in self.plan:
                self._zaplanuj()                 # wznowione strojenie: próby już są, a liczby poznaje dopiero teraz
        if nazwa not in self.teraz:
            l = self.liczby[nazwa]
            self.teraz[nazwa] = self.plan.get(nazwa, self._start(nazwa))
            self.teraz[nazwa] = l.z_osi(l.na_osi(self.teraz[nazwa]))
        return self.teraz[nazwa]

    def _start(self, nazwa: str) -> float:
        """Najlepsza znana wartość, chyba że model sam podał teraz inną niż wtedy: wtedy liczy się jego."""
        l, (stara, wtedy) = self.liczby[nazwa], self.wczesniej.get(nazwa, (None, None))
        return stara if stara is not None and wtedy == l.domyslna else l.domyslna

    def wynik(self, punkty) -> dict:
        """Koniec próby. Oddaje wartości, na których szła."""
        uzyte = dict(self.teraz)
        if uzyte and np.isfinite(float(punkty)):
            self.proby = [*self.proby, (uzyte, float(punkty))][-NAJWIECEJ:]
        self.nr += 1
        self.teraz = {}
        if uzyte:
            self._zaplanuj()
        return uzyte

    def _osie(self) -> tuple[list[str], np.ndarray, np.ndarray, np.ndarray]:
        nazwy = list(self.liczby)
        srodek = np.array([self.liczby[n].na_osi(self._start(n)) for n in nazwy])
        X = np.array([[self.liczby[n].na_osi(p[n]) if n in p else srodek[i] for i, n in enumerate(nazwy)] for p, _ in self.proby]).reshape(-1, len(nazwy))
        y = np.array([p for _, p in self.proby])
        # Pół na pół kolejność i rozmiar. Sam rozmiar: jeden szczęśliwy rekord zagłuszyłby resztę prób. Sama kolejność: „60 zamiast 3” znaczyłoby tyle co „3,2 zamiast 3”.
        if len(y) < 2 or np.ptp(y) < 1e-12:
            return nazwy, X, np.zeros(len(y)), srodek
        miejsca = np.array([(np.sum(y < v) + (np.sum(y == v) - 1) / 2) for v in y]) / (len(y) - 1)
        return nazwy, X, miejsca + (y - y.min()) / np.ptp(y) - 1, srodek

    def _zaplanuj(self):
        nazwy, X, y, srodek = self._osie()
        if not nazwy or not len(X):
            return
        if len(X) % POWTORKA_CO == POWTORKA_CO - 1:
            u = self._najlepszy(X, y, srodek)
        else:
            naj, ile = self._najlepszy(X, y, srodek), KANDYDATOW // 4
            blisko = [naj + self.los.normal(0, s, (ile, len(nazwy))) * (self.los.random((ile, len(nazwy))) < max(0.5, 1.5 / len(nazwy))) for s in (0.06, 0.15, 0.3)]
            k = np.clip(np.vstack([*blisko, self.los.random((ile, len(nazwy)))]), 0, 1)
            ile_, niepewnosc = przewidz(X, y, k, srodek)
            u = k[int(np.argmax(ile_ + 1.4 * niepewnosc))]
        self.plan = {n: self.liczby[n].z_osi(u[i]) for i, n in enumerate(nazwy)}

    @staticmethod
    def _najlepszy(X, y, srodek) -> np.ndarray:
        """Z tego, co już było, wartości o najlepszym spodziewanym wyniku. Pojedynczy szczęśliwy strzał obok samych słabych nim nie jest."""
        return X[int(np.argmax(przewidz(X, y, X, srodek)[0]))]

    def najlepsze(self) -> dict[str, float]:
        if not self.liczby:               # wynik() bez nastaw(): liczymy próby, a nie ma czego stroić
            return {}
        nazwy, X, y, srodek = self._osie()
        if not nazwy or not len(X):
            return {n: self._start(n) for n in nazwy}
        u = self._najlepszy(X, y, srodek)
        return {n: self.liczby[n].z_osi(u[i]) for i, n in enumerate(nazwy)}

    def do_zapisu(self) -> dict:
        return {n: [w, self.liczby[n].domyslna] for n, w in self.najlepsze().items()}

    def utknelo(self) -> bool:
        p = [x for _, x in self.proby]
        return len(p) >= UTKNELO_PO and max(p[-BEZ_POPRAWY:]) <= max(p[:-BEZ_POPRAWY])
