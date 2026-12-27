"""Odczyt tekstu z obrazu prawdziwym Vision, na sztucznych obrazkach."""
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent.parent))
import drzewo  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


def ekran(napisy, ciemny=False):
    o = Image.new("RGB", (1200, 900), (30, 30, 32) if ciemny else "white")
    d, czcionka = ImageDraw.Draw(o), ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 26)
    for i, t in enumerate(napisy):
        d.text((40 + i % 2 * 560, 40 + i // 2 * 70), t, font=czcionka, fill=(225, 225, 228) if ciemny else (40, 40, 42))
    drzewo.zrodlo_obrazu = lambda: (o, 2.0)


def znajdz(nazwa): return drzewo.z_obrazu(drzewo.Widok([], pid=5), nazwa)


ekran(["Zapisz grę", "Wczytaj ostatni zapis", "Wyjdź do menu", "Zapis"])
t = time.time()
z = znajdz("Zapisz grę")
sprawdz(time.time() - t < 1.5, True, f"pierwszy raz w świeżym programie nie wymaga rozgrzewania ({time.time() - t:.2f} s)")
sprawdz([(e.nazwa, e.pid) for e in z], [("Zapisz grę", 5)], "polskie litery")
x, y = z[0].srodek if z else (0, 0)
sprawdz(40 < x < 100 and 20 < y < 42, True, f"środek napisu w punktach ekranu, nie w pikselach: {round(x)}, {round(y)}")
x = (znajdz("ostatni") or [drzewo.Element("", "", (0, 0, 0, 0))])[0].srodek[0]
sprawdz(355 < x < 400, True, f"słowo ze środka wiersza ma własne miejsce: {round(x)}")
sprawdz(znajdz("Wczyt"), [], "kawałek słowa to nie nazwa")
sprawdz(znajdz("Nie ma tego"), [], "czego nie ma, tego nie ma")
sprawdz(len(znajdz("Zapis")), 2, "dwa takie same słowa to dwa miejsca: niech wybierze model")

NAZWY = ["Połącz", "Udostępnij", "Zmień nazwę", "Świętokrzyskie", "Zapisz jako", "Faktura 12/2026", "Zaloguj się", "Następny utwór", "Usuń", "Wycisz mikrofon", "Ćwiczenia", "Anuluj"]
for ciemny in (False, True):
    ekran(NAZWY, ciemny)
    zle = [n for i, n in enumerate(NAZWY) if [(e.nazwa, round(e.ramka[0] / 30), round(e.ramka[1] / 35)) for e in znajdz(n)] != [(n, 1 if i % 2 == 0 else 10, 1 + i // 2)]]
    sprawdz(len(zle) <= 1, True, f"{'ciemny' if ciemny else 'jasny'} ekran: {len(NAZWY) - len(zle)} z {len(NAZWY)} nazw na swoich miejscach{', bez ' + ', '.join(zle) if zle else ''}")
print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
