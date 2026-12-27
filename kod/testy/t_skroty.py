"""Otwieranie i minimalizowanie programów bez modelu. Działa tylko dokładna nazwa: 23.12.2026 „No to pokaż mi tę notatkę” otworzyło program Notatki,
a „Wejdź w Claude” czekało trzy sekundy na model. Resztę rozstrzyga model, bo widzi ekran."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import skok  # noqa: E402
import skroty  # noqa: E402

BLEDY, spisow = [], []
PROGRAMY = {n.lower(): f"/Applications/{n}.app" for n in ("Safari", "Claude", "Notes", "Reminders", "Messages", "Photos", "Music", "Spotify", "Finder", "Calculator", "System Settings",
                                                          "ChatGPT", "Google Chrome", "Preview", "Mail", "Blender", "Xcode", "Terminal", "Visual Studio Code", "Maps", "Microsoft Teams", "Microsoft Word")}
skroty._aplikacje = lambda: (spisow.append(1), dict(PROGRAMY))[1]


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


def co(zdanie):
    p = skroty.rozpoznaj(zdanie)
    return p and (p["akcja"], p["aplikacja"][0] if p["aplikacja"] else None)


for zdanie, program in (("Otwórz Safari.", "Safari"), ("Odpal mi, odpal mi Safari", "Safari"), ("Sowa, otwórz Spotify, proszę", "Spotify"), ("No dobra, wejdź w Claude", "Claude"),
                        ("Wróćmy do Claude'a", "Claude"), ("Wróć do Findera.", "Finder"), ("Przełącz się na Spotify", "Spotify"), ("Przejdź teraz do Blendera", "Blender"),
                        ("Do Claude'a", "Claude"), ("Na Spotify", "Spotify"), ("Uruchom kalkulator", "Calculator"), ("Otwórz ustawienia systemowe", "System Settings"),
                        ("Przejdź do kalkulatora", "Calculator"), ("Wróć do notatek", "Notes"), ("Otwórz ustawienia", "System Settings"), ("Wróć do wiadomości", "Messages"), ("Otwórz program Notatki", "Notes"),
                        ("Otwórz aplikację Visual Studio Code", "Visual Studio Code"), ("Włącz klod", "Claude"), ("otwórz chat gpt", "ChatGPT"), ("Pokaż mi Finder", "Finder"),
                        ("Yyy, wejdź na, wejdź na Safari", "Safari"), ("Otwórz przeglądarkę", "Safari"), ("Wróć do przeglądarki", "Safari")):
    sprawdz(co(zdanie), ("otworz", program), zdanie)
for zdanie in ("No to pokaż mi tę notatkę", "Otwórz notatkę", "Wróć do notatki", "Wejdź w notatkę", "Wejdź w tę wiadomość", "Pokaż zdjęcie", "Włącz muzykę", "Otwórz mapę", "Otwórz stronę onet",
               "Otwórz Safari i wejdź na onet", "Wejdź w ustawienia Claude'a", "Nie otwieraj Safari", "Do domu", "Na później", "Do", "Wróć do tego", "Wejdź w pierwszy link", "Otwórz ten program",
               "Czy możesz otworzyć Safari?", "Otwórz kartę", "Klodia",
               "Wejdź w ustawienia", "Wejdź w wiadomości", "No to wejdź mi w zdjęcia", "Wejdź na mapy", "Przejdź do ustawień", "Idź do wiadomości"):   # te rzeczy ma w środku co drugi program
    sprawdz(co(zdanie), None, f"{zdanie}: to już dla modelu")

for zdanie, ma in (("Zminimalizuj okno", ("minimalizuj", None)), ("Schowaj to", ("minimalizuj", None)), ("Zminimalizuj Cloud Code", ("minimalizuj", "Claude")), ("Schowaj tę notatkę", None),
                   ("Zwiń Safari", ("minimalizuj", "Safari")), ("Zwiń ten wątek", None)):
    sprawdz(co(zdanie), ma, zdanie)

# początek dłuższego zdania otwiera program, gdy ktoś jeszcze mówi: tam pomyłka też kosztuje
sprawdz(skok.aplikacja_z_poczatku("Otwórz notatkę, w której jest lista", skroty.dokladna), None, "„otwórz notatkę, w której…” nie otwiera Notatek w pół zdania")
sprawdz((skok.aplikacja_z_poczatku("Otwórz Safari i wejdź na onet", skroty.dokladna) or [None])[0], "Safari", "a „otwórz Safari i…” dalej otwiera")

# model podaje nazwę po swojemu, więc jemu wolno się trochę pomylić
sprawdz((skroty.znajdz_aplikacje("Spotfy") or [None])[0], "Spotify", "narzędzie modelu znajduje nazwę z literówką")
for nazwa, ma in (("Teams", "Microsoft Teams"), ("chrome", "Google Chrome"), ("Gmail", None), ("kod", None), ("Microsoft", None), ("maila", None), ("Safri", None), ("Calculater", "Calculator")):
    jest = skroty.znajdz_aplikacje(nazwa)
    sprawdz(jest and Path(jest[1]).stem, ma, f"model pisze „{nazwa}”: {ma or 'nic podobnego nie otwieramy'}")
ile = len(spisow)
PROGRAMY["nowy"] = "/Applications/Nowy.app"
skroty._SPIS_OD -= 3600
sprawdz((skroty.znajdz_aplikacje("Nowy") or [None])[0], "Nowy", "program zainstalowany po starcie Sowy też się znajdzie")
sprawdz((skroty.znajdz_aplikacje("Nie ma takiego"), len(spisow) - ile), (None, 1), "ale spis nie powstaje od nowa przy każdej nieznanej nazwie")

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
