"""Nazwy, które użytkownik ma teraz przed sobą i w pamięci, podane uchu, zanim zacznie mówić.

Soniox dostaje przy każdym połączeniu listę nazw („terms”) i pisze je wtedy tak, jak tu stoją. Do 26.12.2026 było to dwadzieścia stałych słów, więc tytuł utworu, nazwa
projektu albo sesji wychodziły przekręcone, a model zgadywał albo szukał na ekranie czegoś, czego tam nie ma.

Co idzie do Soniox, czyli poza Maca: same nazwy (programów, stron, sesji, utworów, plików, ludzi z faktów w pamięci), nigdy zdania ani treść. Z ekranu tylko wtedy, gdy strażnik
z widzi.py uznaje to miejsce za zwykłe: nic z banku, haseł, logowania, okien prywatnych, zdrowia, poczty ani rozmów, i nic z programów, na które Owlhands ma nie patrzeć.
Napis, w którym tajemnice.py widzą cokolwiek do ukrycia, odpada w całości.
"""

import json
import re
import threading
import time
import zlib

import nazwy
import tajemnice
from jezyk import wg
from nazwy import norm

NAJWIECEJ, ZNAKOW = 160, 3500      # Soniox bierze do ok. 10 000 znaków; długa lista pospolitych słów tylko by go zwodziła
Z_EKRANU_S = 600                   # tyle pamiętamy nazwy z ostatnio widzianego okna
CO_ILE_S, WOLNE_CO_S = 3.0, 60.0
MIEJSCE = 16000                    # bajtów we wspólnej pamięci, z zapasem na polskie litery
_W = r"(?<!\w)[A-ZĄĆĘŁŃÓŚŻŹÀ-ÖØ-Þ][\w'’.&+-]*"     # słowo od wielkiej litery
WIELKIE = re.compile(rf"{_W}(?:[ ]{_W}){{0,3}}")
W_CUDZYSLOWIE = re.compile(r"[„“\"«]([^„”“\"«»]{2,40})[”“\"»]")
ZLOZONE = re.compile(r"(?<!\w)(?=\w*[a-z])(?=\w*[A-Z0-9])\w*[a-z0-9][A-Z]\w*(?!\w)")   # YouTube, wPolu, iCloud
JA = wg(pl=None, en=re.compile(r"I(?:['’](?:m|ve|ll|d))?"), es=None)   # po angielsku „ja” pisze się wielką literą zawsze, więc wyglądałoby na nazwę
NIE_NAZWA = re.compile(r"[@/\\=<>{}|]|https?:|www\.|\d{3}")
TRESC = {"AXLink", "AXCell", "AXRow", "AXStaticText", "AXHeading", "AXTab", "AXRadioButton", "AXImage", "AXTextField"}


def dobra(nazwa: str) -> str:
    """Nazwa gotowa do wysłania albo pusty napis."""
    n = " ".join(nazwa.split()).strip(" .,;:!?¿¡-()[]\"'„”“«»")
    if not 2 <= len(n) <= 40 or len(n.split()) > 4 or not re.search(r"[^\W\d_]{2}", n) or NIE_NAZWA.search(n) or tajemnice.ukryj(n) != n or tajemnice.zdanie_tajne(n) or tajemnice.pole_tajne(n):
        return ""
    return n


def ze_zdania(tekst: str) -> list[str]:
    """Nazwy własne ze zdania: to, co w cudzysłowie, od wielkiej litery w środku zdania albo z wielką literą w środku słowa."""
    if tajemnice.ukryj(tekst) != tekst or tajemnice.zdanie_tajne(tekst):
        return []
    znalezione = [*W_CUDZYSLOWIE.findall(tekst), *ZLOZONE.findall(tekst)]
    for m in WIELKIE.finditer(tekst):
        przed = tekst[:m.start()].rstrip(" „“\"(¿¡")
        slowa = [s for s in m[0].split() if not (JA and JA.fullmatch(s))]
        if not przed or przed[-1] in ".!?:\n":   # początek zdania: wielka litera nic nie znaczy, chyba że po nim stoi następna
            slowa = slowa if len(slowa) > 1 else []
        znalezione.append(" ".join(slowa))
    return list(dict.fromkeys(n for z in znalezione if (n := dobra(z))))


def z_tytulu(tytul: str) -> list[str]:
    """Tytuł sesji: krótki w całości, bo tak się o nim mówi, a z długiego same nazwy."""
    return [caly] if len(tytul.split()) <= 4 and (caly := dobra(tytul)) else ze_zdania(tytul)


def z_okna(elementy) -> list[str]:
    """To, co na ekranie da się nazwać: tytuły, ludzie, pliki. „Zapisz” i „Anuluj” Soniox zna i bez nas."""
    pewne, mozliwe = [], []
    for e in elementy:
        if e.rola not in TRESC or not getattr(e, "widoczny", True) or not (n := dobra(e.nazwa)):
            continue
        wielkie = sum(s[0].isupper() for s in n.split())
        if wielkie >= 2 or ZLOZONE.search(n):
            pewne.append(n)
        elif wielkie and len(n) >= 4 and e.rola != "AXStaticText":
            mozliwe.append(n)
    return pewne + mozliwe


def zloz(*zrodla) -> list[str]:
    """Jedna lista bez powtórek, od najważniejszego źródła, w granicach, które Soniox przyjmie."""
    wynik, bylo, znakow = [], set(), 0
    for n in (n for z in zrodla for n in z):
        k = norm(n)
        if not k or k in bylo:
            continue
        if len(wynik) >= NAJWIECEJ or znakow + len(n) > ZNAKOW:
            break
        bylo.add(k)
        wynik.append(n)
        znakow += len(n)
    return wynik


# ---- przez wspólną pamięć do procesu ucha ----
def zapisz(pamiec, lista: list[str]):
    dane = json.dumps(lista, ensure_ascii=False).encode()
    if len(dane) + 9 <= len(pamiec):
        pamiec[:len(dane) + 9] = b"%08x" % zlib.crc32(dane) + dane + b"\0"


def odczytaj(pamiec) -> list[str] | None:
    """None: właśnie się zapisuje. Blokady tu nie ma, bo ucho zabite w trakcie zostawiłoby ją zamkniętą."""
    suma, dane = bytes(pamiec[:8]), bytes(pamiec[8:]).split(b"\0", 1)[0]
    try:
        return json.loads(dane) if dane and suma == b"%08x" % zlib.crc32(dane) else None
    except ValueError:
        return None


class Slowa:
    """Zbiera nazwy w tle. stale: słowa, które idą zawsze. sesje, fakty, programy: funkcje, które oddają napisy."""

    def __init__(self, stale, fakty=lambda: [], sesje=lambda: [], programy=lambda: [], pamiec=None):
        self.stale, self.zrodla, self.pamiec = list(stale), (fakty, sesje, programy), pamiec
        self.ekran: tuple[float, list[str]] = (0.0, [])
        self.lista = list(stale)
        self.wolne, self.wolne_od = ([], []), 0.0
        self.zamek = threading.Lock()

    def widzi(self, elementy, wolno: bool):
        """Okno z przodu. wolno: strażnik uznał je za zwykłe; inaczej zapominamy też to, co było przedtem."""
        self.ekran = (time.time(), z_okna(elementy) if wolno else [])

    @staticmethod
    def _z(zrodlo, na_nazwy) -> list[str]:
        try:
            return [n for napis in zrodlo() for n in na_nazwy(napis)]
        except Exception:  # noqa: BLE001  (bez jednego źródła zostają pozostałe)
            return []

    def odswiez(self):
        fakty, sesje, programy = self.zrodla
        if time.time() - self.wolne_od > WOLNE_CO_S:   # pamięć i pliki sesji zmieniają się rzadko, a czytanie ich kosztuje
            self.wolne, self.wolne_od = (self._z(fakty, ze_zdania), self._z(sesje, z_tytulu)), time.time()
        kiedy, ekran = self.ekran
        with self.zamek:
            self.lista = zloz(self.stale, self._z(programy, lambda p: [dobra(p)])[:25], (ekran if time.time() - kiedy < Z_EKRANU_S else [])[:70], self.wolne[1][:35], self.wolne[0])
            if self.pamiec is not None:
                zapisz(self.pamiec, self.lista)

    def w_tle(self, koniec: threading.Event, slucha=lambda: True):
        """Z wyciszonym mikrofonem słucha tylko telefon, więc wystarczy rzadziej."""
        while not koniec.wait(CO_ILE_S if slucha() else 10 * CO_ILE_S):
            self.odswiez()


def dzialajace() -> list[str]:
    """Nazwy programów z Docka, ten z przodu pierwszy."""
    import AppKit
    ws = AppKit.NSWorkspace.sharedWorkspace()
    przod = ws.frontmostApplication()
    lista = [a for a in ws.runningApplications() if a.activationPolicy() == AppKit.NSApplicationActivationPolicyRegular]
    return [str(a.localizedName() or "") for a in sorted(lista, key=lambda a: a != przod)]
