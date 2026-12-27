"""Pisak od strony zrzutu: dociąganie ramki do liter, puste miejsca, opis do dziennika."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent.parent))
import pisak  # noqa: E402

BLEDY = []
KROJ = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 32)


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:500]}"))
    if not warunek:
        BLEDY.append(opis)


def strona(tlo, tusz, wiersze=("Tańszy model kosztuje 4 299 zł", "Droższy żółty źdźbło kosztuje 6 799 zł", "Oba mają gwarancję"), szer=1200, wys=400):
    """Retina: dwa piksele na punkt. Wiersze co 27 pt, od x = 40 pt."""
    o = Image.new("RGB", (szer, wys), tlo)
    r = ImageDraw.Draw(o)
    for i, t in enumerate(wiersze):
        r.text((80, 60 + 54 * i), t, font=KROJ, fill=tusz)
    return o


def prawdziwa(o, tekst, przed="", wiersz=0):
    """Ramka samych liter w punktach, policzona z kroju."""
    r = ImageDraw.Draw(o)
    x = 80 + r.textlength(przed, font=KROJ)
    a = r.textbbox((x, 60 + 54 * wiersz), tekst, font=KROJ)
    return tuple(v / 2 for v in a)


def blisko(ramka, wzor, luz=2.6):
    x, y, w, h = ramka
    return all(abs(a - b) <= luz for a, b in zip((x, y, x + w, y + h), wzor))


for nazwa, tlo, tusz in (("jasna strona", "white", "#1d1d1f"), ("ciemna strona", "#202124", "#e8eaed"), ("szary na białym", "white", "#8a8a8e")):
    o = strona(tlo, tusz)
    for tekst, przed, w in (("4 299 zł", "Tańszy model kosztuje ", 0), ("Droższy żółty źdźbło kosztuje 6 799 zł", "", 1)):
        x0, y0, x1, y1 = wzor = prawdziwa(o, tekst, przed, w)
        for dx, dy in ((0, 0), (3, 3), (-3, -4), (4, -3)):
            wynik = pisak.dociagnij(o, 2, (0, 0), (x0 + dx, y0 + dy, x1 - x0, y1 - y0))
            sprawdz(blisko(wynik, wzor), f"{nazwa}: „{tekst[:12]}” przesunięte o {dx},{dy} trafia w litery", (wynik, wzor))

o = strona("white", "black")
wzor = prawdziwa(o, "Tańszy model kosztuje 4 299 zł")
akapit = (wzor[0] - 2, wzor[1] - 3, 300, prawdziwa(o, "Oba mają gwarancję", wiersz=2)[3] - wzor[1] + 5)
w = pisak.dociagnij(o, 2, (0, 0), akapit)
sprawdz(w[3] > 60, "akapit zostaje akapitem", w)
wyc = o.crop((40, 20, 1200, 300))
x0, y0, x1, y1 = wzor
sprawdz(blisko(pisak.dociagnij(wyc, 2, (20, 10), (x0 + 3, y0 + 3, x1 - x0, y1 - y0)), wzor), "wycinek nie musi zaczynać się w rogu ekranu")

szum = Image.effect_noise((1200, 400), 90).convert("RGB")
sprawdz(pisak.dociagnij(szum, 2, (0, 0), (50, 50, 100, 30)) == (50, 50, 100, 30), "na zdjęciu ramka zostaje bez zmian")
sprawdz(pisak.dociagnij(strona("white", "black", ()), 2, (0, 0), (50, 50, 100, 30)) == (50, 50, 100, 30), "na pustym tle ramka zostaje bez zmian")
sprawdz(pisak.dociagnij(o, 2, (0, 0), (598, 198, 40, 30)) == (598, 198, 40, 30), "ramka przy krawędzi ekranu nie wywraca programu")

polowa = Image.new("RGB", (1280, 827), "white")
r = ImageDraw.Draw(polowa)
for y in range(20, 800, 24):
    r.text((20, y), "gęsty tekst na lewej połowie ekranu, wiersz po wierszu", font=KROJ.font_variant(size=17), fill="black")
s = pisak.gestosc(polowa)
sprawdz(len(s) == 62 and all(len(w) == 96 and w.isdigit() for w in s), "siatka ma 96 na 62 cyfry", s[:2])
lewa, prawa = [sum(int(c) for w in s for c in w[a:b]) for a, b in ((2, 28), (60, 96))]
sprawdz(lewa > 26 * 62 * 2.5 and prawa == 0, "tekst jest gęsty, a biel pusta", (lewa, prawa))
sprawdz(pisak.opis({"rodzaj": "ksztalt", "kolor": "zielony", "podpis": "Panorama Tower"}) == "ksztalt (zielony, „Panorama Tower”)"
        and pisak.opis({"rodzaj": "obrys"}) == "obrys", "opis do dziennika")

print(f"\n{'OK' if not BLEDY else f'BŁĘDY: {len(BLEDY)}'}")
sys.exit(bool(BLEDY))
