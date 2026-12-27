"""Mapa programu dla modelu: bez tego, co jest wszędzie, więc mieści się to, co jest tylko tutaj."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["SOWA_PAMIEC_PLIK"] = str(Path(tempfile.mkdtemp(prefix="sowa-pamiec-")) / "pamiec.db")
import mapa  # noqa: E402
import pamiec  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


WSZEDZIE = [("Edit > Undo", "cmd+z"), ("Edit > Copy", "cmd+c"), ("Edit > Emoji & Symbols", ""), ("Edit > Writing Tools > Proofread", "")]
baza = pamiec.Baza()


def program(nazwa, *wlasne):
    baza.zapisz_menu(nazwa, [(f"{nazwa} > About {nazwa}", ""), (f"{nazwa} > Quit {nazwa}", "cmd+q"), *WSZEDZIE, *wlasne])


# ---- za mało programów, żeby wiedzieć, co jest wszędzie ----
program("Spotify", ("File > New Playlist", "cmd+n"))
program("Notes", ("File > New Note", "cmd+n"))
program("Finder", ("File > New Folder", "cmd+shift+n"), ("Go > Downloads", "alt+cmd+l"))
sprawdz("Emoji & Symbols" in mapa.opis(baza, "Spotify", False), True, "z trzech programów nic nie wynika: mapa jest pełna")

# ---- cztery i więcej ----
program("Safari", *[(f"File > Pozycja numer {i} tylko z Safari", "") for i in range(75)], ("View > Show Reader", "cmd+shift+r"))
t = mapa.opis(baza, "Spotify", False)
sprawdz(("New Playlist (cmd+n)" in t, [x for x in ("Undo", "Emoji", "Writing Tools", "About Spotify", "Quit Spotify") if x in t]), (True, []), f"zostaje to, co jest tylko tutaj ({t})")
sprawdz("jak wszędzie" in t, True, "model wie, że zwykłe pozycje też tu są")
sprawdz(len(mapa.opis(baza, "Safari", False)) <= mapa.NAJDLUZSZA + 200, True, "długie menu dalej ma granicę")
sprawdz("Show Reader" in mapa.opis(baza, "Safari", False), True, "i ostatnie menu się w niej mieści")

# ---- program, który nie ma nic swojego ----
program("Pusty")
sprawdz(mapa.opis(baza, "Pusty", False), "", "program z samymi zwykłymi pozycjami: nie ma o czym mówić")
baza.zapisz_menu("Bez edycji", [("File > Print…", "cmd+p")])
sprawdz("jak wszędzie" in mapa.opis(baza, "Bez edycji", False), False, "a gdy program ich nie ma, model tego nie słyszy")

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
