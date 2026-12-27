"""Dziennik pisze kilka wątków naraz: wiersze mają zostać całe, każdy z godziną. Do 24.12.2026 potrafiły się skleić, a z nich liczymy, co Sowa robi źle."""
import io
import os
import re
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import zapis  # noqa: E402

BLEDY = []
prawdziwe = sys.stdout, sys.stderr


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:500]}"), file=prawdziwe[0])
    if not warunek:
        BLEDY.append(opis)


sys.stdout, sys.stderr = io.StringIO(), io.StringIO()
sys.setswitchinterval(1e-6)
plik = Path(tempfile.mkdtemp(prefix="sowa-zapis-")) / "x.log"
zapis.wlacz(plik)


def pisz(n):
    for i in range(3000):
        print(f"<wątek {n} wiersz {i}>")


watki = [threading.Thread(target=pisz, args=(n,)) for n in range(4)]
for w in watki:
    w.start()
for w in watki:
    w.join()
print("bez końca wiersza", end="")
print(", a teraz z nim\n\ndrugi")
wiersze = plik.read_text().splitlines()
zle = [w for w in wiersze[:-3] if w and not re.fullmatch(r"\d\d:\d\d:\d\d <wątek \d wiersz \d+>", w)]
sprawdz(not zle and sum("<wątek" in w for w in wiersze) == 12000, "cztery wątki naraz: każdy wiersz cały", (len(zle), zle[:3]))
sprawdz([w[9:] if w else w for w in wiersze[-3:]] == ["bez końca wiersza, a teraz z nim", "", "drugi"], "wiersz pisany po kawałku też jest jednym wierszem", wiersze[-3:])
print("\nBŁĘDY:", BLEDY or "brak", file=prawdziwe[0])
prawdziwe[0].flush()
os._exit(bool(BLEDY))
