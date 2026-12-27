"""Program wyspy: pada i wstaje, nie daje się skompilować, a przyciski dalej działają. Zamiast okien atrapa w powłoce, więc nic nie wychodzi na ekran."""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

KOD = Path(__file__).parent.parent
sys.path.insert(0, str(KOD))   # kopia wyspa.py leży gdzie indziej, a bierze coś z linie.py
BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


def czekaj(f, s=5.0):
    k = time.time() + s
    while time.time() < k:
        if f():
            return True
        time.sleep(0.02)
    return False


def modul(program: str):
    """Osobna kopia wyspa.py obok atrapy programu."""
    kat = Path(tempfile.mkdtemp(prefix="wyspa-test-"))
    shutil.copy(KOD / "wyspa.py", kat / "wyspa.py")
    (kat / "wyspa.swift").write_text("//")
    if program:
        (kat / "wyspa").write_text(program.replace("KAT", str(kat)))
        (kat / "wyspa").chmod(0o755)
    spec = importlib.util.spec_from_file_location(f"wyspa_{kat.name[-6:]}", kat / "wyspa.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, kat


# pierwszy egzemplarz pada po dwóch wiadomościach, następny zapisuje wszystko, co do niego doszło
PADA = '#!/bin/sh\nn=$(cat "KAT/n" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "KAT/n"\nif [ $n = 1 ]; then read a; read b; exit 134; fi\nexec cat >> "KAT/doszlo"\n'
mod, kat = modul(PADA)
w = mod.Wyspa()
stary, nowe = w.pid, []
w.na_nowo = nowe.append
w("mikrofon", wyciszony=True, nr=3)
w("odpowiedz", tekst="pierwsza")
czekaj(lambda: nowe)
w("odpowiedz", tekst="po wznowieniu")
czekaj(lambda: (kat / "doszlo").exists() and "po wznowieniu" in (kat / "doszlo").read_text())
doszlo = [json.loads(x) for x in (kat / "doszlo").read_text().splitlines()] if (kat / "doszlo").exists() else []
sprawdz(doszlo, [{"t": "mikrofon", "wyciszony": True}, {"t": "odpowiedz", "tekst": "po wznowieniu"}], "wyspa padła: nowa wstaje, wie o śpiącym mikrofonie i pokazuje następną odpowiedź")
sprawdz(nowe, [w.pid], "Sowa dostaje jej nowy pid")
sprawdz(w.pid != stary, True, "i jest to inny proces")
w.zamknij()
time.sleep(1.2)
sprawdz((kat / "n").read_text().strip(), "2", "zamknięta celowo już nie wstaje")
shutil.rmtree(kat)

# zawieszona: nie czyta, więc potok się zapycha. Sowa nie może na niej stanąć, bo pisze do niej pod głównym zamkiem
mod, kat = modul('#!/bin/sh\nn=$(cat "KAT/n" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "KAT/n"\nif [ $n = 1 ]; then exec sleep 60; fi\nexec cat >> "KAT/doszlo"\n')
mod.ZWIS_S = 0.5
w = mod.Wyspa()
start = time.time()
threading.Thread(target=lambda: [w("poziom", v=0.123456789, opis="x" * 100) for _ in range(3000)], daemon=True).start()
time.sleep(0.3)
gotowe = threading.Event()
threading.Thread(target=lambda: (w("mikrofon", wyciszony=False), gotowe.set()), daemon=True).start()
sprawdz(gotowe.wait(1.0), True, "zawieszona wyspa nie zatrzymuje Sowy")
nowa = czekaj(lambda: (w("poziom", v=0), (kat / "doszlo").exists())[1], 6)
w("odpowiedz", tekst="już widać")
sprawdz(nowa and czekaj(lambda: "już widać" in (kat / "doszlo").read_text()), True, "i zostaje zastąpiona nową")
w.zamknij()
shutil.rmtree(kat)

# zepsuty kompilator (aktualizacja Xcode, niezaakceptowana licencja)
narzedzia = Path(tempfile.mkdtemp(prefix="wyspa-test-"))
(narzedzia / "swiftc").write_text("#!/bin/sh\necho licencja >&2\nexit 69\n")
(narzedzia / "swiftc").chmod(0o755)
stara_sciezka, os.environ["PATH"] = os.environ["PATH"], f"{narzedzia}:{os.environ['PATH']}"
mod, kat = modul('#!/bin/sh\nexec cat > "KAT/doszlo"\n')
os.utime(kat / "wyspa", (1, 1))   # źródło nowsze niż program
try:
    w = mod.Wyspa()
    w("odpowiedz", tekst="działa")
    czekaj(lambda: (kat / "doszlo").exists() and "działa" in (kat / "doszlo").read_text())
    jest = "działa" in (kat / "doszlo").read_text()
    w.zamknij()
except Exception as blad:  # noqa: BLE001
    jest = repr(blad)
sprawdz(jest, True, "nieudana kompilacja nie zabiera wyspy, która działała")
shutil.rmtree(kat)
mod, kat = modul("")
try:
    mod.Wyspa()
    jest = "ruszyła bez programu"
except Exception:  # noqa: BLE001
    jest = "błąd"
sprawdz(jest, "błąd", "a gdy żadnej nie ma, mówi o tym")
shutil.rmtree(kat)
os.environ["PATH"] = stara_sciezka

# ---- tekst ----
mod, kat = modul("")
prosto = getattr(mod, "uprosc", lambda t: t)
for a, b in (("Raport jest w `raport_2026.md`, a dane w **tabeli**.", "Raport jest w raport_2026.md, a dane w **tabeli**."),
             ("Strona to https://www.kompas.pl/ i działa.", "Strona to kompas.pl i działa."),
             ("Znalazłam [artykuł](https://sekurak.pl/wyciek?x=1) o tym.", "Znalazłam artykuł o tym."),
             ("Zapisałam w /Users/ktos/Sowa/1224 Wycieki/raport.md.", "Zapisałam w raport.md."),
             ("Plik ~/Downloads/umowa.pdf otwarty.", "Plik umowa.pdf otwarty."),
             ("Mam: 2 * 3 = 6, a a/b to ułamek i 24/7 też.", "Mam: 2 * 3 = 6, a a/b to ułamek i 24/7 też."),
             ("Zwykłe zdanie bez niczego.", "Zwykłe zdanie bez niczego.")):
    sprawdz(prosto(a), b, f"na wyspie prosto: {a[:40]}")
shutil.rmtree(kat)

print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
