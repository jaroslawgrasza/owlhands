"""Własna myszka Sowy: klik, najechanie i kółko trafiają prosto do okna pod wskazanym punktem, a strzałka użytkownika stoi tam, gdzie ją zostawił.
Na ekranie widać ją jako oko, które wylatuje z notcha i siada przy celu (wyspa.swift).

Prośba właściciela z 2026-12-26: Sowa klikała systemową myszą, więc przy każdym kliku zabierała mu kursor. Trzy drogi, od najlepszej:
  "okno"  zdarzenie zaadresowane do okna (tlo.py): zwykłe okna programów
  "ax"    naciśnięcie przez dostępność: menu, Dock i pasek menu. Śledzą prawdziwą mysz, więc zaadresowanych kliknięć nie biorą
  ""      pożyczony kursor: skacze do celu i od razu wraca. Zostaje dla przeciągania (upuszczanie macOS prowadzi za prawdziwą myszą, a program, który
          zacząłby je bez niej, upuściłby rzecz pod strzałką użytkownika), dla tego, czego nie da się nacisnąć inaczej, i dla programu, na który
          poprzedni klik w to samo miejsce nie podziałał
"""
import contextlib
import threading
import time
from dataclasses import dataclass

import rece
import tlo

WARSTWY = (0, 3, 8)        # zwykłe okno, pływający panel, okno, które czeka na odpowiedź; wyżej są już menu, Dock i dymki systemu
LISTA = "AXPopUpButton"     # lista rozwijana na stronie w Chromie: otwarta zaadresowanym klikiem znikała po 0,4 s, a naciśnięta czeka na wybór
CHROME_MYSLI_S = 0.04
SUWAKI = {"AXSlider", "AXScrollBar", "AXValueIndicator", "AXSplitter"}   # jadą za zdarzeniami i nikt na nie niczego nie upuszcza
TO_SAMO_PT, PAMIETA_S = 6, 20
ODDAJE_PO_S = 3.0          # najechanie prawdziwym kursorem ma chwilę trwać, bo to, co pod nim wyszło, zaraz by się schowało, ale nie dłużej
ZABRAL_PT = 60             # o tyle ruszony kursor ma już użytkownik
OPORNY = 2                 # po tylu nieprzyjętych klikach program dostaje od razu prawdziwy kursor, do końca swojego życia


@dataclass(frozen=True)
class Cel:
    droga: str = ""
    pid: int = 0
    wid: int = 0
    el: object = None


def _blisko(a, b) -> bool:
    return abs(a[0] - b[0]) <= TO_SAMO_PT and abs(a[1] - b[1]) <= TO_SAMO_PT


def _w_ramce(ramka, x: float, y: float) -> bool:
    return bool(ramka) and ramka[0] <= x <= ramka[0] + ramka[2] and ramka[1] <= y <= ramka[1] + ramka[3]


class Myszka:
    def __init__(self, slad=lambda x, y, wid: None, rozne=lambda a, b: True, mow=lambda tekst: None):
        """slad(x, y, okno): jak wygląda teraz to okno, a rozne(a, b), czy dwa ślady się różnią: po nich widać, że poprzedni klik nic nie dał."""
        self.slad, self.rozne, self.mow = slad, rozne, mow
        self.gdzie: tuple[float, float] | None = None    # tu Sowa trzyma swoją myszkę
        self.ostatni: tuple | None = None                # (co, miejsce, pid, okno, kiedy, ślad sprzed)
        self.dlug: tuple | None = None                   # (gdzie był kursor użytkownika, gdzie postawiła go Sowa)
        self.trzyma = False                              # lewy przycisk wciśnięty osobną akcją
        self.oporne: dict[int, int] = {}
        self.pozyczen = 0
        self.zamek = threading.RLock()

    # ---- dokąd i którą drogą ----
    def cel(self, x: float, y: float, prawy: bool = False, zwykly: bool = True, dokladnie: bool = False) -> Cel:
        """zwykly: pojedynczy klik bez klawiszy, czyli taki, który da się zastąpić naciśnięciem.
        dokladnie: Chrome o tym, co leży w punkcie, odpowiada najpierw z pamięci, tuż po przewinięciu nieprawdę, więc pytamy go drugi raz."""
        if not tlo.dostepne():
            return Cel()
        okno, el = tlo._pod_punktem(x, y), tlo.element_pod(x, y)
        if okno is not None:
            wid, pid, warstwa, _ = okno
            if warstwa in WARSTWY and tlo._zwykly(pid) and (el is None or pid in tlo.czyj(el)):
                if dokladnie and el is not None and tlo.chromium(pid):
                    time.sleep(CHROME_MYSLI_S)
                    el = tlo.element_pod(x, y)
                    if el is not None and zwykly and not prawy and tlo.opisz(el)[1] == LISTA and _w_ramce(tlo.miejsce_elementu(el), x, y) and tlo.da_sie(el, "AXPress"):
                        return Cel("ax", pid, wid, el)
                return Cel("" if self.oporne.get(pid, 0) >= OPORNY else "okno", pid, wid, el)
        if el is not None and zwykly and tlo.da_sie(el, "AXShowMenu" if prawy else "AXPress"):
            return Cel("ax", el=el)
        return Cel(el=el)

    def _na_nic(self, co, x: float, y: float) -> bool:
        """Czy dokładnie to samo było tu przed chwilą, a okno wygląda, jakby nic się nie stało."""
        if self.ostatni is None:
            return False
        bylo, miejsce, _, wid, kiedy, przed = self.ostatni
        if bylo != co or not _blisko(miejsce, (x, y)) or time.time() - kiedy > PAMIETA_S or przed is None:
            return False
        teraz = self.slad(x, y, wid)
        return teraz is not None and not self.rozne(przed, teraz)

    def bez_kursora(self, x: float, y: float) -> bool:
        """Czy klik w to miejsce obejdzie się bez strzałki użytkownika. Gdy tak, Sowa nie musi czekać, aż użytkownik odłoży mysz."""
        return bool(self.cel(x, y).droga) and not self._na_nic(("klik", False, 1, 0, False), x, y)

    # ---- co robi ----
    def klik(self, x: float, y: float, prawy: bool = False, ile: int = 1, flagi: int = 0, srodkowy: bool = False) -> bool:
        """Fałsz: trzeba pożyczyć kursor."""
        self.oddaj()
        co = "klik", prawy, ile, flagi, srodkowy
        c = self.cel(x, y, prawy, ile == 1 and not flagi and not srodkowy, dokladnie=True)
        if self._na_nic(co, x, y):
            pid = self.ostatni[2]
            self.oporne[pid] = self.oporne.get(pid, 0) + 1
            self.ostatni = None
            self.mow("poprzedni klik w to miejsce nic nie zmienił, więc na chwilę pożyczam kursor")
            return False
        self.gdzie = x, y
        self.ostatni = co, (x, y), c.pid, c.wid, time.time(), self.slad(x, y, c.wid) if c.droga else None
        if c.droga == "ax":
            return tlo.nacisnij(c.el, "AXShowMenu" if prawy else "AXPress")
        if c.droga != "okno":
            return False
        try:
            ox, oy, _, _ = tlo.ramka_okna(c.wid)
            tlo.klik(c.pid, c.wid, x - ox, y - oy, "prawy" if prawy else "srodkowy" if srodkowy else "lewy", ile, flagi, z_przodu=tlo.przedni_pid() == c.pid)
        except tlo.BrakOkna:
            raise rece.Zaslonil("Zanim kliknęłam, to okno zniknęło, więc klik nie poszedł. Spójrz na świeży zrzut.") from None
        return True

    def postaw(self, x: float, y: float) -> bool:
        """Myszka Sowy staje w tym miejscu, a program pod nią dostaje o tym zdarzenie. Fałsz: trwa przeciąganie prawdziwym kursorem."""
        if self.trzyma:
            return False
        self.oddaj()
        self.gdzie = x, y
        c = self.cel(x, y)
        if c.droga == "okno":
            with contextlib.suppress(tlo.BrakOkna):   # nad niczym nie ma na co najechać
                ox, oy, _, _ = tlo.ramka_okna(c.wid)
                tlo.najedz(c.pid, c.wid, x - ox, y - oy)
        return True

    def najedz(self, x: float, y: float):
        """Najechanie, po którym coś ma się pokazać, zawsze idzie pożyczonym kursorem. O tym, na co się najechało, mówi
        programom system, a on zna jedną strzałkę: zdarzenia zaadresowane do okna nie robiły tu nic ani w WebKicie, ani w Chromie (2026-12-26).
        Pożyczony kursor wraca po następnej akcji, po ODDAJE_PO_S, a gdy użytkownik ruszy myszą, to od razu."""
        if self.trzyma:
            return
        self.oddaj()
        self.gdzie, self.ostatni = (x, y), None
        self._pozycz((x, y))
        threading.Thread(target=self._pilnuj, args=(self.dlug,), daemon=True).start()

    def _pilnuj(self, dlug: tuple):
        koniec = time.time() + ODDAJE_PO_S
        dojechal = False
        while self.dlug is dlug and time.time() < koniec:
            jest = rece.pozycja_myszy()
            tu = abs(jest[0] - dlug[1][0]) + abs(jest[1] - dlug[1][1]) <= 2
            if dojechal and not tu:
                break
            dojechal = dojechal or tu
            time.sleep(0.01)
        self.oddaj(dlug)

    def kolko(self, piksele: int = 0, kierunek: str = "", ile: int = 0, flagi: int = 0) -> bool:
        """Kółko tam, gdzie stoi myszka Sowy. Fałsz: trzeba zakręcić pod prawdziwym kursorem."""
        if self.gdzie is None or self.trzyma:
            return False
        c = self.cel(*self.gdzie)
        if c.droga != "okno":
            return False
        try:
            ox, oy, _, _ = tlo.ramka_okna(c.wid)
            x, y = self.gdzie[0] - ox, self.gdzie[1] - oy
            if kierunek:
                tlo.przewin(c.pid, c.wid, x, y, kierunek, ile, flagi)
            else:
                tlo.kolko(c.pid, c.wid, x, y, piksele, w_pikselach=True)
        except tlo.BrakOkna:
            pass
        return True

    def przeciagnij(self, x0: float, y0: float, x1: float, y1: float, flagi: int = 0) -> bool:
        self.oddaj()
        self.ostatni, self.gdzie = None, (x1, y1)
        c = self.cel(x0, y0, dokladnie=True)
        if c.droga != "okno" or c.el is None or tlo.opisz(c.el)[1] not in SUWAKI:
            return False
        try:
            ox, oy, _, _ = tlo.ramka_okna(c.wid)
            tlo.przeciagnij(c.pid, c.wid, x0 - ox, y0 - oy, x1 - ox, y1 - oy, flagi, z_przodu=tlo.przedni_pid() == c.pid)
        except tlo.BrakOkna:
            return False
        return True

    # ---- pożyczony kursor ----
    def _pozycz(self, dokad: tuple[float, float]):
        with self.zamek:
            if self.dlug is None:
                self.pozyczen += 1
                self.dlug = rece.pozycja_myszy(), dokad
            else:
                self.dlug = self.dlug[0], dokad

    def oddaj(self, tylko: tuple | None = None):
        """Kursor wraca tam, skąd Sowa go wzięła, razem z tym, o ile użytkownik ruszył w tym czasie myszą."""
        with self.zamek:
            if self.dlug is None or self.trzyma or tylko is not None and self.dlug is not tylko:
                return
            (x, y), (sx, sy) = self.dlug
            self.dlug = None
            jx, jy = rece.pozycja_myszy()
            dx, dy = jx - sx, jy - sy
            if _blisko((jx, jy), (x, y)) or tylko is not None and abs(dx) + abs(dy) > ZABRAL_PT:
                return   # nigdy stąd nie wyszedł albo użytkownik sam go już stamtąd zabrał
            tlo.ustaw_kursor(x + dx, y + dy)

    @contextlib.contextmanager
    def pozyczony(self, dokad: tuple[float, float]):
        """dokad: gdzie kursor skończy to, co Sowa nim robi."""
        self._pozycz(dokad)
        try:
            yield
        finally:
            self.oddaj()

    def przycisk(self, x: float, y: float, puszczony: bool):
        """Lewy przycisk wciśnięty jedną akcją, a puszczony następną. Między nimi kursor jest pożyczony."""
        if not puszczony:
            self.oddaj()
        self._pozycz((x, y))
        self.trzyma = not puszczony
