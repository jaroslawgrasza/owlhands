"""Kamera od strony Pythona: prawdziwy proces, ale zamiast kamery skrypt, który wypisuje te same wiersze. Kamery test nie dotyka."""
import os
import stat
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import kamera  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:600]}"))
    if not warunek:
        BLEDY.append(opis)


def czekaj(warunek, ile=4.0):
    koniec = time.time() + ile
    while time.time() < koniec:
        if warunek():
            return True
        time.sleep(0.005)
    return False


katalog = Path(tempfile.mkdtemp(prefix="sowa-kamera-"))
starty = katalog / "starty"


def program(tresc: str) -> Path:
    """Udaje program patrzący: robi, co każe test, a potem czeka, aż Sowa zamknie mu wejście."""
    p = katalog / f"p{len(list(katalog.iterdir()))}"
    skrypt = p.with_suffix(".py")
    skrypt.write_text(f"import os, sys, time\nopen({str(starty)!r}, 'a').write(str(os.getpid()) + ' ')\n"
                      f"def m(w): print(w, flush=True)\n{tresc}\n")
    p.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{skrypt}"\n')   # w ścieżce Pythona jest spacja, więc nie zmieści się po #!
    p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return p


def pidy():
    return [int(x) for x in starty.read_text().split()] if starty.exists() else []


def zyje(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


CZEKA = "sys.stdin.read()"
kamera.zbuduj = lambda: None
zd = []
k = kamera.Kamera(zd.append)
sprawdz(not k.patrzy, "na starcie nie patrzy")

kamera.PROGRAM = program(f"""m('{{"t":"patrzy","reakcje":false}}')
m('śmieć'); m('[1]')
m('{{"t":"gest","gest":"dlon","trwal":0.5}}')
{CZEKA}""")
k.wlacz()
sprawdz(k.patrzy and czekaj(lambda: len(zd) == 2) and [z["t"] for z in zd] == ["patrzy", "gest"], "gesty przechodzą, śmieć nie zrywa kanału", zd)
sprawdz(k.czekaj(1) == "patrzy", "wiadomo, że kamera się zapaliła", k.czekaj(0))
k.wlacz()
time.sleep(0.2)
sprawdz(len(pidy()) == 1, "drugie włączenie nie uruchamia drugiej kamery", pidy())
t = time.time()
k.wylacz()
sprawdz(not k.patrzy and not zyje(pidy()[0]) and time.time() - t < 1, "po wyłączeniu nie ma już procesu, więc lampka gaśnie", pidy())
time.sleep(0.1)
sprawdz(len(zd) == 2, "wyłączenie na życzenie nie jest żadną wieścią", zd)
k.wylacz()

zd.clear()
kamera.PROGRAM = program("time.sleep(60)")          # nie słucha, że ma skończyć
k.wlacz()
czekaj(lambda: len(pidy()) == 2)
k.wylacz()
sprawdz(czekaj(lambda: not zyje(pidy()[1]), 1), "kamera, która nie chce zgasnąć, jest kończona siłą")

zd.clear()
kamera.PROGRAM = program("""m('{"t":"koniec","powod":"kamery używa inny program"}')""")
k.wlacz()
sprawdz(czekaj(lambda: zd) and zd == [{"t": "koniec", "powod": "kamery używa inny program", "zaczela": False}] and not k.patrzy, "nie zapaliła się: jest powód", zd)
sprawdz(k.czekaj(1) == "kamery używa inny program", "czekający też go dostaje", k.czekaj(0))

zd.clear()
kamera.PROGRAM = program("""m('{"t":"patrzy","reakcje":false}'); m('{"t":"koniec","powod":"klapa jest zamknięta","s":12.5,"zDlonia":3}')""")
k.wlacz()
sprawdz(czekaj(lambda: len(zd) == 2) and zd[1] == {"t": "koniec", "powod": "klapa jest zamknięta", "s": 12.5, "zDlonia": 3, "zaczela": True}, "zgasła sama po czasie patrzenia", zd)

zd.clear()
kamera.PROGRAM = program("os._exit(134)")            # tak macOS kończy program, który sięga po kamerę bez prawa
k.wlacz()
sprawdz(czekaj(lambda: zd) and zd == [{"t": "koniec", "powod": "padła", "zaczela": False}], "śmierć bez słowa też jest końcem", zd)

zd.clear()
kamera.PROGRAM = katalog / "nie-ma"
k.wlacz()
sprawdz(czekaj(lambda: zd, 1) and zd[0]["powod"] == "padła" and not k.patrzy, "brak programu nie wywraca Sowy", zd)

k2 = kamera.Kamera(lambda z: 1 / 0)
kamera.PROGRAM = program(f"""m('{{"t":"patrzy"}}'); m('{{"t":"gest"}}')\n{CZEKA}""")
k2.wlacz()
sprawdz(k2.czekaj(2) == "patrzy" and k2.patrzy, "błąd w obsłudze gestu nie gasi kamery")
sprawdz(k2.czekaj(0) == "patrzy", "pytać można wiele razy")
k2.wylacz()

kamera.PROGRAM = program(CZEKA)
k3 = kamera.Kamera(zd.append)
k3.wlacz()
sprawdz(k3.czekaj(0.2) == "", "kamera jeszcze czeka na zgodę: nie wiadomo")
k3.wylacz()

# ---- kiedy kciuk wystarczy ----
for tresc, tak in [("Pozwolić agentowi zmieniać pliki w Dokumenty? Zaczyna od „a.txt”.", True), ("Pozwolić agentowi zapisać plik „plan.md”?", True),
                   ("Pozwolić agentowi zamknąć okno „Notatki” w programie Notatki?", True), ("Pozwolić agentowi otworzyć „Ustawienia” w Safari?", True),
                   ("Pozwolić agentowi na polecenie: rm -rf build", False), ("Pozwolić agentowi na polecenie: git push", False),
                   ("Pozwolić agentowi wysłać wiadomość do Oli?", False), ("Pozwolić agentowi kliknąć „Usuń” w Poczta?", False),
                   ("Pozwolić agentowi otworzyć „Usuń konto” w Safari?", False), ("Pozwolić agentowi zamknąć i wysłać formularz?", False),
                   ("Agent czytał Twoje pliki. Pozwolić mu wejść na example.com?", False), ("Pozwolić agentowi otworzyć „Kup teraz” w Safari?", False),
                   ("Pozwolić agentowi otworzyć „Send” w Mail?", False), ("", False)]:
    sprawdz(kamera.kciuk_wystarczy(tresc) is tak, f"kciuk {'wystarczy' if tak else 'nie wystarczy'}: {tresc[:60]}")

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
