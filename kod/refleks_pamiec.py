"""Pamięć programów Refleksu: raz dopracowany program następnym razem rusza od razu, razem z tym, czego nauczyło się oko i co ustaliło strojenie.

Zapis powstaje sam, gdy program się sprawdził. Miejscem jest strona albo program, w którym grał, a nazwę zadania podaje model. Zgoda na zakup czy wysłanie nigdy
tu nie trafia: była na jeden raz.
"""
import contextlib
import hashlib
import json
import os
import re
import shutil
import statistics
import threading
import time
from pathlib import Path

import pamiec

NAJWIECEJ, PROB, W_SPISIE = 60, 80, 25      # programów, prób strojenia przy jednym i programów, o których model wie od początku rozmowy
NAJKROCEJ_S = 8.0                           # krótsze przebiegi niczego jeszcze nie dowiodły
LUZ_KSZTALTU = 0.04                         # tyle proporcje obszaru mogą się różnić, żeby dało się go tylko przeskalować


def klucz(tekst: str) -> str:
    return " ".join(re.sub(r"[^\w ]+", " ", str(tekst).casefold()).split())


def ocena(zd: dict) -> float:
    """Jak dobrze poszło, do porównania dwóch przebiegów tego samego zadania: typowy wynik próby, a bez wyników czas gry."""
    punkty = [p for _, p in (zd.get("proby") or [])[-max(1, int(zd.get("nowych_prob") or 0)):]] if zd.get("nowych_prob") else []
    return statistics.median(punkty) if punkty else 0.0


class Refleksy:
    def __init__(self, folder: Path | None = None):
        self.folder = folder or pamiec.domyslny().with_name("refleksy")
        self.zamek = threading.RLock()
        self.lista: list[dict] = []
        with contextlib.suppress(OSError, ValueError, TypeError):
            d = json.loads((self.folder / "spis.json").read_text())
            self.lista = [w for w in d if isinstance(w, dict) and isinstance(w.get("program"), str) and w.get("nazwa")]

    def _zapisz(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        t = self.folder / "spis.json.nowy"
        t.write_text(json.dumps(self.lista, ensure_ascii=False, indent=1))
        os.replace(t, self.folder / "spis.json")

    def znajdz(self, nazwa: str, miejsce: str = "") -> dict | None:
        """Po nazwie, a gdy ta sama jest w kilku miejscach, to z tego, w którym teraz jesteśmy."""
        k, m = klucz(nazwa), klucz(miejsce)
        z = [w for w in self.lista if klucz(w["nazwa"]) == k] or [w for w in self.lista if k and (k in klucz(w["nazwa"]) or klucz(w["nazwa"]) in k)]
        return max(z, key=lambda w: (klucz(w["miejsce"]) == m, w.get("kiedy", 0)), default=None)

    def zapamietaj(self, nazwa: str, miejsce: str, program: str, dane: dict, zd: dict, sieci: dict | None = None, astra: dict | None = None) -> str:
        """Oddaje zdanie dla modelu albo nic, gdy nie było czego zapisywać. dane: to, z czym program ruszył. sieci: {klucz: plik} od szybkiego oka.
        astra: zakazy programu, który ma jej poprawki. Zostają przy nim także następnym razem."""
        if not nazwa.strip() or (zd.get("czas_s") or 0) < NAJKROCEJ_S or zd.get("rodzaj") in ("blad", "zawisl"):
            return ""
        with self.zamek:
            byl = next((w for w in self.lista if klucz(w["nazwa"]) == klucz(nazwa) and klucz(w["miejsce"]) == klucz(miejsce)), None)
            ile, nowy = ocena(zd), byl is None
            if byl and byl["program"] != program and ile < byl.get("ocena", 0):
                return f"W pamięci zostaje wcześniejszy program „{byl['nazwa']}”, bo miał lepszy wynik ({byl['ocena']:g} wobec {ile:g})."
            w = byl or {"id": time.time_ns(), "razy": 0, "od": time.time()}
            if byl is None:
                self.lista.append(w)
            zostaje = byl is not None and byl["program"] == program
            w.update(nazwa=" ".join(re.sub(r"[^\w .,:+-]+", " ", nazwa).split())[:60], miejsce=" ".join(re.sub(r"[^\w .:-]+", " ", miejsce).split())[:80], program=program, obszar=dane["obszar"], W=dane["W"], H=dane["H"], szer=dane["szer"], wys=dane["wys"], okno=dane.get("okno"),
                     nastawy=zd.get("nastawy") or (w.get("nastawy") if zostaje else None) or {}, proby=(zd.get("proby") or (w.get("proby") if zostaje else None) or [])[-PROB:], ulamek=ulamek(dane),
                     ocena=max(ile, w.get("ocena", 0)) if zostaje else ile, razy=w["razy"] + 1, kiedy=time.time())
            w["astra"] = astra
            w["sieci"] = (w.get("sieci") or {}) | self._schowaj(w["id"], sieci or {})
            while len(self.lista) > NAJWIECEJ:
                self.zapomnij(min(self.lista, key=lambda q: q.get("kiedy", 0)))
            self._zapisz()
        return f"Program {'zapamiętany' if nowy else 'zapisany od nowa'} pod nazwą „{w['nazwa']}”: następnym razem wystarczy gotowy."

    def _schowaj(self, id_: int, sieci: dict) -> dict:
        """Nauczone sieci leżą w folderze, który zniknie razem z nadzorcą, więc kopia idzie obok spisu."""
        w = {}
        for k, plik in sieci.items():
            cel = self.folder / f"{id_}-{hashlib.blake2b(k.encode(), digest_size=6).hexdigest()}.pt"      # po tym, czego się uczyła: nowa sieć nie nadpisze innej, z której ten program dalej korzysta
            with contextlib.suppress(OSError):
                self.folder.mkdir(parents=True, exist_ok=True)
                shutil.copy2(plik, cel)
                shutil.rmtree(f"{cel}.mlmodelc", ignore_errors=True)
                shutil.copytree(f"{plik}.mlmodelc", f"{cel}.mlmodelc")
                w[k] = str(cel)
        return w

    def zapomnij(self, w: dict):
        with self.zamek:
            self.lista = [q for q in self.lista if q is not w]
            for plik in (w.get("sieci") or {}).values():
                if Path(plik).parent == self.folder:      # ścieżka jest ze spisu na dysku: nic poza własnym folderem
                    with contextlib.suppress(OSError):
                        os.unlink(plik)
                    shutil.rmtree(f"{plik}.mlmodelc", ignore_errors=True)
            self._zapisz()

    def dla_modelu(self) -> str:
        """Na początek rozmowy. Same nazwy: programy rusza się po nich, a kodu model nie musi oglądać."""
        z = sorted(self.lista, key=lambda w: -w.get("kiedy", 0))[:W_SPISIE]
        if not z:
            return ""
        return "\n\n# Gotowe refleksy\nDopracowane wcześniej, ruszają od razu (refleks z gotowy: nazwa), bez pisania programu od nowa:\n" + "\n".join(
            f"- „{w['nazwa']}” ({w['miejsce'] or 'dowolne okno'}" + (f", wynik {w['ocena']:g}" if w.get("ocena") else "") + ")" for w in z)


def na_miejsce(d: dict, w: dict, wlasny_obszar: bool) -> dict:
    """Dane startu (refleks.uloz) dla zapisanego programu. Program dostaje te same współrzędne, w których powstał, a przelicza je nadzorca: okno mogło się przesunąć
    albo zmienić wielkość. wlasny_obszar: model wskazał miejsce na świeżym zrzucie. Bez tego liczy się to samo miejsce w oknie."""
    s, sy = d["skala"], d.get("skala_y", d["skala"])
    if wlasny_obszar or not d["wid"] or not w.get("okno") or not all(w["okno"][2:]):
        x0, y0, x1, y1 = d["obszar"]
        lewy, gora, szer, wys = d["rog"][0] + x0 * s, d["rog"][1] + y0 * sy, (x1 - x0) * s, (y1 - y0) * sy        # w punktach, od rogu okna (albo ekranu)
    else:
        ulamek = w.get("ulamek")
        if not ulamek:
            return d
        _, _, oszer, owys = d["okno"]
        lewy, gora, szer, wys = ulamek[0] * oszer, ulamek[1] * owys, ulamek[2] * oszer, ulamek[3] * owys
    ax, ay = szer / w["W"], wys / w["H"]
    if abs(ax / ay - 1) > LUZ_KSZTALTU:
        raise ValueError("obszar ma dziś inne proporcje")
    x0, y0, _, _ = w["obszar"]
    return d | {"obszar": list(w["obszar"]), "W": w["W"], "H": w["H"], "szer": w["szer"], "wys": w["wys"], "skala": ax, "skala_y": ay, "rog": (lewy - x0 * ax, gora - y0 * ay),
                "oko": [d["oko"][0], d["oko"][1], lewy, gora, szer, wys, *d["oko"][6:]]}


def ulamek(d: dict) -> list | None:
    """Obszar jako część okna: po nim da się go znaleźć, gdy okno stoi gdzie indziej."""
    if not d["wid"] or not all(d["okno"][2:]):
        return None
    s, sy, (x0, y0, x1, y1), (_, _, w, h) = d["skala"], d.get("skala_y", d["skala"]), d["obszar"], d["okno"]
    return [(d["rog"][0] + x0 * s) / w, (d["rog"][1] + y0 * sy) / h, (x1 - x0) * s / w, (y1 - y0) * sy / h]
