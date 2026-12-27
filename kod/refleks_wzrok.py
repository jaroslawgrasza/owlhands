"""Pilnowanie rzeczy na obrazie, klatka po klatce, bez pytania modelu.

Czym rzecz jest, mówi raz ktoś, kto rozumie („przycisk zapisu na jogę”, „ludzik”): nazwy ze strony albo model (refleks_rzeczy.py). Trwa to od kilkudziesięciu
milisekund do sekundy, więc nie da się tak pytać w każdej klatce. Tutaj zostaje wycinek tego, co wskazał, i po nim program poznaje tę rzecz dalej sam, w milisekundę
albo dwie. Gdy rzecz zmieni wygląd tak, że wycinek przestaje pasować, wraca pytanie „gdzie to jest”, a nie błąd: na tym polega odporność na zmianę wyglądu.

Działa w piaskownicy, razem z programem od modelu.
"""
import cv2
import numpy as np

PROG, PEWNE = 0.74, 0.88        # od tylu wycinek pasuje i od tylu nie ma się czego uczyć
BLISKO = 0.62                   # tyle wystarcza tuż obok miejsca, w którym rzecz była na poprzedniej klatce: macha nogami, a za nią przesuwa się tło
TAKIE_SAME = 0.03               # o tyle może się różnić dopasowanie dwóch takich samych rzeczy
WZORCOW = 5                     # tyle wyglądów jednej rzeczy pamięta (najechany przycisk, ludzik w skoku)


class Wzorzec:
    """Wycinek z obrazu i to, gdzie w nim leży sama rzecz."""

    def __init__(self, obraz: np.ndarray, ramka, nazwa: str = ""):
        x0, y0, x1, y1 = (int(round(v)) for v in ramka)
        self.szer, self.wys, self.nazwa = x1 - x0, y1 - y0, nazwa
        zapas = 0
        if obraz[max(0, y0):y1, max(0, x0):x1].std(axis=(0, 1)).max(initial=0) < 12:      # jednolita plama: poznaje się ją po brzegach
            zapas = max(4, min(self.szer, self.wys) // 4)
        a0, b0, a1, b1 = max(0, x0 - zapas), max(0, y0 - zapas), min(obraz.shape[1], x1 + zapas), min(obraz.shape[0], y1 + zapas)
        self.dx, self.dy, self.rgb = x0 - a0, y0 - b0, obraz[b0:b1, a0:a1].copy()
        h, w = self.rgb.shape[:2]
        self.nadaje_sie = h >= 6 and w >= 6 and self.rgb.std(axis=(0, 1)).max(initial=0) >= 2
        self.skala = 1.0 if min(h, w) < 16 else 0.5 if min(h, w) < 44 else 0.25
        self.maly = pomniejsz(self.rgb, self.skala) if self.nadaje_sie else None


def pomniejsz(rgb: np.ndarray, skala: float) -> np.ndarray:
    s = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return s if skala == 1 else cv2.resize(s, None, fx=skala, fy=skala, interpolation=cv2.INTER_AREA)


def dopasuj(obraz: np.ndarray, w: Wzorzec, okno: tuple, blisko: tuple | None = None) -> tuple[float, int, int]:
    """(pewność, x, y) najlepszego miejsca w oknie (x0, y0, x1, y1), w pełnej ostrości i w kolorze. blisko: gdy pasuje kilka takich samych rzeczy
    (cztery przyciski „Zapisz się” jeden pod drugim), liczy się ta najbliżej tego miejsca, a nie pierwsza z góry."""
    h, s = w.rgb.shape[:2]
    x0, y0, x1, y1 = max(0, okno[0]), max(0, okno[1]), min(obraz.shape[1], okno[2]), min(obraz.shape[0], okno[3])
    if x1 - x0 < s or y1 - y0 < h:
        return 0.0, 0, 0
    r = cv2.matchTemplate(obraz[y0:y1, x0:x1], w.rgb, cv2.TM_CCOEFF_NORMED)
    _, ile, _, gdzie = cv2.minMaxLoc(r)
    if blisko is not None and ile >= PROG:
        szczyty = np.argwhere((r >= ile - TAKIE_SAME) & (r >= cv2.dilate(r, np.ones((max(3, h // 4 * 2 + 1), max(3, s // 4 * 2 + 1)), np.uint8))))
        if len(szczyty) > 1:
            b, a = min(szczyty.tolist(), key=lambda q: abs(x0 + q[1] - blisko[0]) + abs(y0 + q[0] - blisko[1]))
            return float(r[b, a]), x0 + a, y0 + b
    return float(ile), x0 + gdzie[0], y0 + gdzie[1]


def wszedzie(obraz: np.ndarray, w: Wzorzec, okno: tuple, ile: int) -> list[tuple[float, int, int]]:
    """Wszystkie miejsca, w których wycinek pasuje, od najlepszego. Najpierw na pomniejszonym obrazie, potem dokładnie tam, gdzie warto."""
    x0, y0, x1, y1 = okno
    maly, (h, s) = pomniejsz(obraz[y0:y1, x0:x1], w.skala), w.maly.shape
    if maly.shape[0] < h or maly.shape[1] < s:
        return []
    r = cv2.matchTemplate(maly, w.maly, cv2.TM_CCOEFF_NORMED)
    r[~np.isfinite(r)] = 0
    szczyty = np.argwhere((r >= cv2.dilate(r, np.ones((max(3, h // 2 * 2 + 1), max(3, s // 2 * 2 + 1)), np.uint8))) & (r > PROG - 0.22))
    szczyty = sorted(szczyty.tolist(), key=lambda p: -r[p[0], p[1]])[:max(8, ile * 2)]
    luz, wynik = int(1 / w.skala) + 2, []
    for b, a in szczyty:
        x, y = x0 + round(a / w.skala), y0 + round(b / w.skala)
        p, x, y = dopasuj(obraz, w, (max(x0, x - luz), max(y0, y - luz), min(x1, x + w.rgb.shape[1] + luz), min(y1, y + w.rgb.shape[0] + luz)))
        if p >= PROG:
            wynik.append((p, x, y))
    return wynik


class Szukana:
    """Jedna rzecz, o którą pyta program: jej wyglądy i miejsce, w którym była ostatnio."""

    def __init__(self):
        self.wzorce: list[Wzorzec] = []
        self.ostatnia: tuple | None = None    # (x0, y0) wycinka i który to wzorzec
        self.mylaca = False                   # obok są takie same rzeczy, które nie są tą („Zapisz się” przy innych zajęciach): zgubionej nie szuka po wyglądzie
        self.zgubiona = 0
        self.uczyla_sie = 0

    def naucz(self, obraz: np.ndarray, ramki: list, okno: tuple, wiele: bool):
        """ramki: [x0, y0, x1, y1, nazwa] od tego, kto rozumie. Zastępują wszystko, co było: stary wygląd mógł należeć już do czegoś innego."""
        self.wzorce, self.ostatnia, self.mylaca, self.zgubiona = [], None, False, 0
        for r in ramki:
            w = Wzorzec(obraz, r[:4], str(r[4]) if len(r) > 4 else "")
            if not w.nadaje_sie or len(self.wzorce) >= (12 if wiele else 1):
                continue
            if not any(z.rgb.shape == w.rgb.shape and dopasuj(z.rgb, w, (0, 0, *z.rgb.shape[1::-1]))[0] > 0.97 for z in self.wzorce):
                self.wzorce.append(w)
        if wiele or not self.wzorce:
            return
        w, r = self.wzorce[0], ramki[0]
        self.ostatnia = int(round(r[0])) - w.dx, int(round(r[1])) - w.dy, w
        self.mylaca = any(abs(x - self.ostatnia[0]) > w.szer / 2 or abs(y - self.ostatnia[1]) > w.wys / 2 for _, x, y in wszedzie(obraz, w, okno, 4))

    def zapomnij_miejsce(self):
        """Strona wczytała się od nowa: ten sam wygląd w tym samym miejscu może już znaczyć co innego."""
        self.wzorce, self.ostatnia = [], None

    def _ramka(self, p: float, x: int, y: int, w: Wzorzec) -> tuple:
        return x + w.dx, y + w.dy, x + w.dx + w.szer, y + w.dy + w.wys, round(p, 2), w.nazwa

    def znajdz(self, obraz: np.ndarray, okno: tuple, wiele: bool) -> list[tuple]:
        """[(x0, y0, x1, y1, pewność, nazwa)] na tej klatce; pusto, gdy jej nie widać albo wygląda inaczej niż znane wyglądy."""
        if not self.wzorce:
            return []
        if not wiele and self.ostatnia:
            x, y, w = self.ostatnia
            luz, naj = max(48, w.szer * 3 // 4, w.wys * 3 // 4) * (1 + min(self.zgubiona, 3)), None
            for z in [w, *(z for z in self.wzorce if z is not w)]:
                p, a, b = dopasuj(obraz, z, (max(okno[0], x - luz), max(okno[1], y - luz), min(okno[2], x + z.rgb.shape[1] + luz), min(okno[3], y + z.rgb.shape[0] + luz)), (x, y))
                if naj is None or p > naj[0]:
                    naj = p, a, b, z
                if p >= PEWNE:
                    break
            if naj[0] >= (PROG if self.zgubiona else BLISKO):
                return [self._jest(obraz, *naj)]
        if self.mylaca and not wiele:
            self.zgubiona += 1
            return []
        trafione = sorted(((p, x, y, w) for w in self.wzorce for p, x, y in wszedzie(obraz, w, okno, 12 if wiele else 1)), key=lambda t: -t[0])
        if not trafione:
            self.zgubiona += 1
            return []
        if not wiele:
            return [self._jest(obraz, *trafione[0])]
        zostaja = []
        for p, x, y, w in trafione:
            r = self._ramka(p, x, y, w)
            if not any(abs(r[0] + r[2] - q[0] - q[2]) < max(w.szer, q[2] - q[0]) and abs(r[1] + r[3] - q[1] - q[3]) < max(w.wys, q[3] - q[1]) for q in zostaja):
                zostaja.append(r)
        return zostaja[:60]

    def _jest(self, obraz: np.ndarray, p: float, x: int, y: int, w: Wzorzec) -> tuple:
        ciagle = self.ostatnia is not None and self.zgubiona == 0
        self.zgubiona, self.uczyla_sie = 0, self.uczyla_sie + 1
        if ciagle and p < PEWNE and self.uczyla_sie > 3 and p >= PROG - 0.05 and x >= 0 and y >= 0:      # dalej ta sama rzecz w tym samym miejscu, tylko trochę inna: to też jej wygląd
            nowy = Wzorzec(obraz, (x + w.dx, y + w.dy, x + w.dx + w.szer, y + w.dy + w.wys), w.nazwa)
            if nowy.nadaje_sie:
                self.wzorce = [self.wzorce[0], *self.wzorce[1:][-(WZORCOW - 2):], nowy]
                w, x, y, self.uczyla_sie = nowy, x + w.dx - nowy.dx, y + w.dy - nowy.dy, 0
        self.ostatnia = x, y, w
        return self._ramka(p, x, y, w)


class Miejsce:
    """Punkt przyklejony do tego, co jest na obrazie, a nie do ekranu: gdy kamera się przesunie albo przybliży, punkt jedzie razem z obrazem.
    m = Miejsce(o, x, y); potem w każdej klatce x, y = m.gdzie(o). m.pewnosc 0-1: jaka część obrazu rusza się zgodnie z tym, co policzył."""

    def __init__(self, o, x, y, bez=60):
        self.od, self.bez, self.m, self.pkt, self.pewnosc = (float(x), float(y)), bez, np.eye(3), None, 1.0
        self.poprzedni, self.nr = cv2.cvtColor(o.obraz, cv2.COLOR_RGB2GRAY), o.nr

    def gdzie(self, o) -> tuple:
        if o.nr != self.nr:
            teraz = cv2.cvtColor(o.obraz, cv2.COLOR_RGB2GRAY)
            self._przesun(teraz)
            self.poprzedni, self.nr = teraz, o.nr
        x, y, _ = self.m @ [*self.od, 1]
        return float(x), float(y)

    def _przesun(self, teraz):
        if self.pkt is None or len(self.pkt) < 60:
            maska = np.full(teraz.shape, 255, np.uint8)      # sama rzecz może migać albo się ruszać, więc liczy się wszystko dookoła
            x, y, _ = self.m @ [*self.od, 1]
            cv2.circle(maska, (int(x), int(y)), self.bez, 0, -1)
            self.pkt = cv2.goodFeaturesToTrack(self.poprzedni, 200, 0.01, 9, mask=maska)
        if self.pkt is None or len(self.pkt) < 8:
            self.pewnosc, self.pkt = 0.0, None
            return
        q, jest, _ = cv2.calcOpticalFlowPyrLK(self.poprzedni, teraz, self.pkt, None, winSize=(21, 21), maxLevel=3)
        z = jest[:, 0] == 1
        if z.sum() < 8:
            self.pewnosc, self.pkt = 0.0, None
            return
        a, zgodne = cv2.estimateAffinePartial2D(self.pkt[z], q[z], ransacReprojThreshold=1.5)
        self.pewnosc = float(zgodne.mean()) if a is not None else 0.0
        if a is not None and self.pewnosc > 0.3:             # przy cięciu filmu nic do siebie nie pasuje: lepiej zostać w miejscu
            self.m = np.vstack([a, [0, 0, 1]]) @ self.m
        self.pkt = q[z].reshape(-1, 1, 2)
