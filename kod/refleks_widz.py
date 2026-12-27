"""Szybkie oko: patrzy na każdą klatkę i mówi, jakie rzeczy na niej są, dokąd lecą i na ile to pewne.

Osobny proces w osobnym środowisku, bo potrzebuje torch i Core ML, a program refleksu ma ruszać w ćwierć sekundy. Klatki bierze ze wspólnej pamięci zerki, a wyniki kładzie do drugiej
wspólnej pamięci, z której program czyta je sam: bez potoków i bez czekania na nadzór.

    refleks_widz.py KATALOG MODELE SYGNAŁ   (wejście i wyjście: linie JSON)
"""
import collections
import contextlib
import ctypes
import json
import os
import queue
import select
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

import refleks_siec as siec
from refleks_pamiec_obrazu import Pamiec
from refleks_slad import Slady, bez_powtorek
from refleks_wyniki import Zapis

TU = Path(__file__).resolve().parent
ZNIKA_S = 0.25                                       # tyle rzecz, której przez chwilę nie widać, zostaje na przewidzianym miejscu
TRUDNA_CO_S = 0.5                                    # pierwsze klatki, na których się waha, podaje nauczycielowi tak często, a każdą następną o połowę rzadziej
OD_NAUCZYCIELA_S = 0.8                               # zanim mikrosieć się nauczy, miejsca są od nauczyciela, więc starsze
ILE_PAMIETA = 240
UCZNIOW = 3                                          # tyle razy najwyżej rusza nauczyciel: ten, który pada w kółko, tylko zabierałby prąd


def mow(**d):
    sys.stdout.write(json.dumps(d, ensure_ascii=False) + "\n")
    sys.stdout.flush()


class Widz:
    def __init__(self, katalog: str, modele: str, sygnal: int):
        self.katalog, self.modele, self.sygnal = katalog, Path(modele), sygnal
        self.polecenia: queue.Queue = queue.Queue()
        self.nauczyciel = None
        self.gotowa = None
        self.siec, self.nazwy_mikro = None, []
        self.pamiec = self.wyniki = self.okno = None
        self.opisy: dict[str, str] = {}
        self.slady: dict[str, Slady] = {}
        self.jakosc: dict[str, list] = {}
        self.historia: collections.OrderedDict = collections.OrderedDict()
        self.ostatnia, self.praca, self.klatek, self.mowil_o = 0, [], 0, 0.0
        self.od_nauczyciela, self.spi = None, False
        self.trudnych, self.trudna_o = 0, 0.0
        self.patrzy, self.uczniow = None, 0      # ostatnie „patrz” i ile razy nauczyciel wstawał
        self.plik_sieci: str | None = None       # nauka, z której patrzy: nauczyciel, który padł, zaczyna od niej, a nie od zera

    # ---- rozmowa ----
    def sluchaj(self):
        for l in sys.stdin:
            self.polecenia.put(json.loads(l))
        self.polecenia.put({"t": "koniec"})

    def uczen(self):
        """Nauczyciel ładuje się kilka sekund i pracuje obok: szybkie oko nigdy na niego nie czeka."""
        self.uczniow += 1
        self.nauczyciel = n = subprocess.Popen([sys.executable, "-P", str(TU / "refleks_nauczyciel.py"), str(self.modele / "nauczyciel"), self.katalog], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                           stderr=subprocess.DEVNULL if not os.environ.get("OKO_BLEDY") else None, text=True, env={**os.environ, "PYTHONPATH": str(TU)})
        def czytaj():
            for l in n.stdout:
                with contextlib.suppress(ValueError):
                    self.polecenia.put({**json.loads(l), "od": "nauczyciel"})
            self.polecenia.put({"t": "nauczyciel padł"})
        threading.Thread(target=czytaj, daemon=True).start()

    def do_nauczyciela(self, **d):
        if self.nauczyciel:
            with contextlib.suppress(OSError, ValueError):
                self.nauczyciel.stdin.write(json.dumps(d) + "\n")
                self.nauczyciel.stdin.flush()

    def odbierz(self, d: dict) -> bool:
        t = d["t"]
        if t == "koniec":
            return False
        if t == "patrz":
            self.pamiec, self.ostatnia, self.patrzy = Pamiec(d["plik"], d["W"], d["H"]), 0, d
            self.wyniki = Zapis(d["wyniki"])
            self.wyniki.zeruj()
            self.pokaz_stan(False)
            self.historia.clear()
            for s in self.slady.values():
                s.slady = []
            self.do_nauczyciela(**d)
        elif t == "szukaj":
            self.szukaj(d)
        elif t == "spij":                                 # nowy program nie pyta o rzeczy: sieci odpoczywają, ale tego, czego się nauczyły, nie zapominają
            self.spi = True
            self.do_nauczyciela(t="spij")
        elif t == "ramki" and "od" not in d:
            self.do_nauczyciela(**d)
        elif t == "ramki":
            self.od_nauczyciela = d["klatka"], d["rzeczy"]
        elif t == "co widzisz":
            n = min(self.historia, key=lambda k: abs(k - d["klatka"]), default=None)
            if n is not None and abs(n - d["klatka"]) <= 2:
                self.do_nauczyciela(t="wynik", klatka=d["klatka"], rzeczy=self.historia[n])
        elif t == "siec":                                 # w tym czasie patrzy poprzednia
            threading.Thread(target=self.wczytaj, args=(d,), daemon=True).start()
        elif t == "wczytana" and d["nazwy"] == [n for n in self.opisy if n in d["nazwy"]]:
            self.zmien_siec(d["siec"], d["nazwy"])
            self.plik_sieci = d["plik"]
            if "klatek" in d:
                mow(t="nauczone", **{k: d[k] for k in ("plik", "nazwy", "klatek", "blad")})
        elif t == "stan":
            self.jakosc = {k: v for k, v in d["rzeczy"].items() if k in self.opisy}
            for n, (jak, *_) in self.jakosc.items():
                if jak == "mikro" and n not in self.nazwy_mikro and self.siec is None:
                    self.slady[n] = Slady(0.5, 0.4)
            self.pokaz_stan(d["uczy"])
        elif t in ("pomoz", "uwaga", "slowa", "gorsza"):
            mow(**{k: v for k, v in d.items() if k != "od"})
        elif t == "nauczyciel gotowy":
            mow(t="nauczyciel gotowy")
        elif t == "nauczyciel padł":
            self.nauczyciel = None
            wstaje = self.uczniow < UCZNIOW and bool(self.opisy) and not self.spi
            mow(t="uwaga", tekst="nauczyciel oka padł" + (" i wstaje od nowa" if wstaje else ": znane rzeczy widzę dalej, nowych się nie nauczę"))
            if wstaje:
                self.uczen()
                if self.patrzy:
                    self.do_nauczyciela(**self.patrzy)
                self.do_nauczyciela(t="szukaj", co=self.opisy, okno=self.okno, siec=self.plik_sieci)
        return True

    def szukaj(self, d: dict):
        self.spi = False
        if d["co"] == self.opisy and d.get("okno") == self.okno:       # ten sam program po podmianie: numery i nauka zostają
            self.do_nauczyciela(t="wstan")
            return
        zostaja = self.nazwy_mikro if d.get("okno") == self.okno and all(self.opisy.get(n) == d["co"].get(n) for n in {*self.opisy, *d["co"]}) else []
        self.opisy, self.okno = d["co"], d.get("okno")
        self.slady = {n: Slady() if siec.z_coco(o) else Slady(0.5, 0.4) for n, o in self.opisy.items()}
        self.jakosc = {n: ["gotowa" if siec.z_coco(o) else "mikro", None, 0, 0] for n, o in self.opisy.items()}
        if not zostaja:
            self.siec, self.nazwy_mikro, self.trudnych, self.plik_sieci = None, [], 0, None
        if d.get("siec"):
            nazwy = siec.nauka(d["siec"]).get("nazwy") or []
            if nazwy and all(n in self.opisy for n in nazwy):      # także rzecz, którą zna gotowa sieć, mogła okazać się dla niej za dziwna: rysunkowy ptak
                for n in nazwy:
                    self.jakosc[n][0] = "mikro"
                self.odbierz({"t": "siec", "plik": d["siec"], "nazwy": nazwy})
        self.historia.clear()
        if self.nauczyciel is None and self.uczniow < UCZNIOW:      # padł wcześniej: bez niego żadna nowa rzecz nigdy nie byłaby gotowa
            self.uczen()
            if self.patrzy:
                self.do_nauczyciela(**self.patrzy)
        self.do_nauczyciela(**d)
        self.pokaz_stan(False)

    def wczytaj(self, d: dict):
        with contextlib.suppress(Exception):
            self.polecenia.put(d | {"t": "wczytana", "siec": siec.Nauczona(d["plik"])})

    def zmien_siec(self, s: siec.Nauczona, nazwy: list):
        x0, y0, x1, y1 = self.okno or (0, 0, self.pamiec.W, self.pamiec.H)
        if (s.wys, s.szer) == (y1 - y0, x1 - x0):
            self.siec, self.nazwy_mikro = s, nazwy
            self.jakosc = {n: ["mikro", None, 0, 0] if n in nazwy else j for n, j in self.jakosc.items()}

    def pokaz_stan(self, uczy: bool):
        if self.wyniki:
            self.wyniki.stan({"uczy": uczy, "rzeczy": {n: {"jak": j[0], "jakosc": j[1], "sprawdzen": j[2], "gotowe": j[0] == "gotowa" or n in self.nazwy_mikro} for n, j in self.jakosc.items()},
                              "ms": round(float(np.median(self.praca)) * 1000, 1) if self.praca else None})

    # ---- patrzenie ----
    def petla(self):
        ctypes.CDLL(None).pthread_set_qos_class_self_np(0x21, 0)      # szybkie rdzenie, jak u programu
        threading.Thread(target=self.sluchaj, daemon=True).start()
        self.uczen()
        self.gotowa = siec.Gotowa(str(self.modele / "gotowa.mlpackage"))
        mow(t="gotowy")
        while True:
            with contextlib.suppress(queue.Empty):
                while True:
                    if not self.odbierz(self.polecenia.get_nowait()):
                        return
            if not self.pamiec or not self.opisy or self.spi:
                with contextlib.suppress(queue.Empty):
                    if not self.odbierz(self.polecenia.get(timeout=1.0)):
                        return
                continue
            n = self.pamiec.numer()
            if n == self.ostatnia or not n:
                if select.select([self.sygnal], [], [], 0.02)[0]:
                    os.read(self.sygnal, 65536)
                continue
            od = time.perf_counter()
            if (k := self.pamiec.klatka(n)) is None:
                continue
            self.ostatnia = n
            self.klatka(*k)
            self.praca = [*self.praca[-119:], time.perf_counter() - od]
            if time.perf_counter() - self.mowil_o > 2.0:
                self.mowil_o = time.perf_counter()
                self.pokaz_stan(False)

    def widac(self, obraz: np.ndarray) -> dict[str, np.ndarray]:
        w = {}
        gotowe = {n: siec.z_coco(self.opisy[n]) for n, j in self.jakosc.items() if j[0] == "gotowa"}
        if gotowe:
            r = self.gotowa.widz(obraz, sorted({k for v in gotowe.values() for k in v}))
            w.update({n: bez_powtorek(r[np.isin(r[:, 5], k), :5]) for n, k in gotowe.items()})
        if self.siec is not None:
            w.update(dict(zip(self.nazwy_mikro, self.siec.widz(obraz))))
            if self.siec.watpi and self.nauczyciel and time.time() - self.trudna_o > TRUDNA_CO_S * 1.5 ** self.trudnych:
                self.trudnych, self.trudna_o = self.trudnych + 1, time.time()
                plik = f"{self.katalog}/trudna-{time.time_ns()}.npy"
                np.save(plik, obraz)
                self.do_nauczyciela(t="trudna", plik=plik)
        return w

    def klatka(self, n: int, t: float, obraz: np.ndarray):
        x0, y0, x1, y1 = self.okno or (0, 0, self.pamiec.W, self.pamiec.H)
        widac = self.widac(obraz[y0:y1, x0:x1])
        self.historia[n] = {k: v[v[:, 4] > 0.5].round(1).tolist() for k, v in widac.items()}      # niepewnych program i tak nie zobaczy, więc nauczyciel też ich nie ocenia
        if len(self.historia) > ILE_PAMIETA:
            self.historia.popitem(last=False)
        if self.od_nauczyciela:
            _, r = self.od_nauczyciela
            self.od_nauczyciela = None
            for k in set(r) & set(self.slady) - set(widac):
                self.slady[k].krok(t, np.array(r[k], np.float32).reshape(-1, 5))
        przesun, wynik = np.array([x0, y0, x0, y0]), {}
        for k, slady in self.slady.items():
            if k in widac:
                slady.krok(t, widac[k])
            ile = ZNIKA_S if k in widac else OD_NAUCZYCIELA_S
            jakosc, lista = self.jakosc.get(k, [None, None])[1], []
            for s in slady.slady:
                wiek = t - s.widziany
                if s.nr < 0 or wiek > ile:
                    continue
                s.przewidz(t)
                x, (vx, vy), (ax, ay) = s.x + przesun, s.ruch.predkosc(t), s.ruch.a
                pewnosc = s.wynik * (1 - wiek / ile / 2) * (1 if k in widac and self.jakosc[k][0] == "gotowa" else 0.6 if jakosc is None else jakosc)
                lista.append([s.nr, *x.round(1).tolist(), round(vx, 1), round(vy, 1), round(pewnosc, 2), round(wiek, 3),
                              round(s.skad[0] + x0, 1), round(s.skad[1] + y0, 1), round(s.byla[0] + x0, 1), round(s.byla[1] + y0, 1), round(s.od, 3), round(ax), round(ay)])
            wynik[k] = sorted(lista, key=lambda q: -q[7])
        self.wyniki.klatka(n, t, wynik)


if __name__ == "__main__":
    w = Widz(sys.argv[1], sys.argv[2], int(sys.argv[3]))
    try:
        w.petla()
    finally:
        if w.nauczyciel:
            w.nauczyciel.kill()
