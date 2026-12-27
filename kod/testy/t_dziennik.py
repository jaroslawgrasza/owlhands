"""Sprzątanie dziennika na przełomie roku: „0101” jest mniejsze niż „1231”, więc bez roku w nazwie znikały najnowsze zapisy, a zostawały najstarsze."""
import sys
import tempfile
import time
from pathlib import Path

import atrapa
from atrapa import sowa2

import numpy as np
import ucho

BLEDY = []


def sprawdz(warunek, opis, co=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {co}"))
    if not warunek:
        BLEDY.append(opis)


PRAWDZIWY = time.strftime
TERAZ = [0.0]
time.strftime = lambda f, *a: PRAWDZIWY(f, *(a or (time.localtime(TERAZ[0]),)))


def dnia(tekst): return time.mktime(time.strptime(tekst, "%Y-%m-%d %H:%M"))


D = sowa2.DZIENNIK
for i in range(80):
    (D / f"1225-{100000 + i}000-stara_nazwa_{i}").mkdir(parents=True)   # tak nazywały się foldery do 25.12.2026
grudzien, styczen = [], []
for i in range(6):
    TERAZ[0] = dnia(f"2026-12-31 23:0{i}")
    grudzien.append(sowa2.Zadanie(f"grudniowe {i}", TERAZ[0]).katalog.name)
for i in range(4):
    TERAZ[0] = dnia(f"2027-01-01 00:0{i}")
    styczen.append(sowa2.Zadanie(f"styczniowe {i}", TERAZ[0]).katalog.name)
zostaly = sorted(k.name for k in D.iterdir() if k.name[:1].isdigit())
sprawdz(set(grudzien + styczen) <= set(zostaly) and zostaly[-4:] == styczen, "po Nowym Roku zostają najnowsze zadania", zostaly[-8:])
sprawdz(len(zostaly) == 80 and f"1225-{100000}000-stara_nazwa_0" not in zostaly, "a znikają najstarsze, także te ze starą nazwą", (len(zostaly), zostaly[:3]))

ucho.PUSTE = Path(tempfile.mkdtemp())
for i in range(ucho.PUSTE_ILE):
    (ucho.PUSTE / f"1231-{100000 + i}000.wav").write_bytes(b"x")
nazwa = ucho.zapisz_puste([np.zeros(1600, dtype=np.float32)], [{"a": 1}])
sprawdz((ucho.PUSTE / f"{nazwa}.wav").exists() and len(list(ucho.PUSTE.glob("*.wav"))) == ucho.PUSTE_ILE, "nagranie bez słów z 1 stycznia nie znika od razu po zapisaniu", nazwa)

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
