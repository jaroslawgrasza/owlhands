"""Kawałek tekstu w tekście pola: gdzie stoi i co zostanie po podmianie. Same napisy, bez ekranu.

Model podaje fragment z pamięci albo ze zrzutu, więc bywa, że różni się od pola odstępem, cudzysłowem albo wielkością litery.
"""

import re
import unicodedata

CUDZYSLOWY, KRESKI = '"„”“«»', "-\N{EN DASH}\N{EM DASH}\N{NON-BREAKING HYPHEN}"
APOSTROFY = "'’‘‚"
ZAMIENNE = [CUDZYSLOWY, KRESKI, APOSTROFY]
WIELOKROPEK = re.compile(r"\s*(?:…|\.\.\.)\s*")


def wzorcowo(tekst: str) -> str:
    """Do porównania: bez różnic, które programy wprowadzają same (podwójne odstępy, „ładne” cudzysłowy, kreski i wielokropek)."""
    t = unicodedata.normalize("NFC", tekst).replace("…", "...")
    for znaki in ZAMIENNE:
        t = re.sub(f"[{re.escape(znaki)}]", znaki[0], t)
    return " ".join(t.split())


def litery(tekst) -> str:
    """Same litery i cyfry: tyle zostaje z tekstu, gdy program poprawi w nim odstępy i znaki."""
    return "".join(z for z in str(tekst).casefold() if z.isalnum())


def _luzno(fragment: str) -> str:
    """Wzór, który wybacza odstępy, łamanie wierszy, cudzysłowy i kreski, a „początek … koniec” bierze za cały kawałek między nimi."""
    def znak(z: str) -> str:
        return next((f"[{re.escape(g)}]" for g in ZAMIENNE if z in g), re.escape(z))
    kawalki = [k for k in WIELOKROPEK.split(fragment) if k.strip()]
    return ".*?".join(r"\s+".join("".join(map(znak, slowo)) for slowo in k.split()) for k in kawalki)


def znajdz(tresc: str, fragment: str) -> list[tuple[int, int]]:
    """Miejsca (od, do). Najpierw dosłownie i całymi słowami, potem luźniej; liczy się pierwszy sposób, który coś znalazł."""
    for wzor, jak in ((re.escape(fragment), re.S), (_luzno(fragment), re.S | re.I)):
        for w in (rf"(?<!\w){wzor}(?!\w)", wzor) if wzor else ():
            miejsca = [m.span(1) for m in re.finditer(f"(?=({w}))", tresc, jak)]   # także nachodzące na siebie: dwa możliwe początki to już wątpliwość
            if miejsca:
                return miejsca
    return []


def z_odstepem(tresc: str, od: int, do: int) -> tuple[int, int]:
    """Usuwany kawałek razem z jednym odstępem, żeby nie zostały po nim dwa."""
    przed, po = tresc[max(0, od - 1):od], tresc[do:do + 1]
    if po == " " and (not przed or przed.isspace()):
        return od, do + 1
    if przed == " " and (not po or po.isspace() or po in ".,;:!?)…”»"):
        return od - 1, do
    return od, do


def skleiloby_sie(pole: dict | None, tekst: str, na_koncu: bool = False) -> bool:
    """Czy tekst wpisany teraz przylgnąłby do słowa albo kropki, na których kończy się pole: „telefonie.Wieczorem”. pole: jak z dostepnosc.fokus();
    na_koncu: kursor przed chwilą poszedł na koniec. W polu na jeden wiersz i w środku tekstu nic nie dokładamy: tam bywa dopisywana część słowa."""
    jest = (pole or {}).get("wartosc")
    if not jest or not tekst or pole["rola"] != "AXTextArea" or not (tekst[0].isalnum() or tekst[0] in "(„“\"«¿¡") or not (jest[-1].isalnum() or jest[-1] in ".,;:!?…)”»\""):
        return False
    return pole.get("kursor") == (utf16(jest), 0) if pole.get("kursor") else na_koncu


def utf16(tekst: str) -> int:
    """Długość tak, jak liczy ją macOS: emoji to dwa znaki."""
    return len(tekst.encode("utf-16-le")) // 2
