"""Ślad zadania: co naprawdę się wykonało, krok po kroku i po nazwach. Z niego jest wpis w dzienniku i materiał do nauki.

Krok zapisuje się tak, żeby dał się powtórzyć bez zgadywania: pełna nazwa z ekranu zamiast skrótu, którym trafił model, nazwa zamiast punktu,
i miejsce, w którym padł, czyli to, co było na wierzchu tuż przed nim.
"""

import linie
import nauka
import nazwy
from nazwy import norm

KLIKI_XY = {"left_click", "right_click", "double_click", "triple_click"}
BEZ_SLADU = {"screenshot", "zoom", "wait", "mouse_move", "wybierz_ekran", "zakoncz", "widziane", "przeczytaj", "seria", "sesja"} | linie.PAMIECI
TRESC = {"AXLink", "AXRow", "AXCell"}      # to, co ma w środku cudzą treść: następnym razem w tym miejscu stoi co innego


class Slad:
    def __init__(self, szukacz: nazwy.Szukacz | None):
        self.szukacz = szukacz
        self.kroki: list[dict] = []
        self.obce = False               # było coś, czego nie powtórzy sama droga: agent, słuchanie, rysowanie
        self.cisza = False              # dalsze przejścia tej samej serii (seria.py): kroki już tu stoją
        self.seria = 0                  # dla ilu rzeczy padły te same kroki
        self.wiadomosc = 0              # która to wiadomość modelu
        self.droga: tuple[int, list[str], int] | None = None   # numer, wartości, wiadomość
        self.doszla = False             # droga przeszła wszystkie kroki
        self.slepa = False              # przeszła, ale program na końcu niczego nie pokazywał: to nie jej pudło
        self.poprawki = 0               # kroki dołożone przez model już po obejrzeniu wyniku drogi
        self.nowe: list[str] = []       # napisy, których nie było przed ostatnią akcją
        self.nowe_po = 0                # po ilu krokach je zebrano
        self.proby: list[tuple[str, dict]] = []   # co miało być kliknięte i wpisane, także gdy nie wyszło: po tym poznaje się tajemnice

    def zamiar(self, nazwa: str, dane: dict):
        """Przed wykonaniem. Hasło, którego nie udało się wpisać, dalej stoi w zdaniu użytkownika, a to zdanie idzie do dziennika."""
        if nazwa in ("type", "wpisz", "zmien", "klik_nazwa"):
            self.proby.append((nazwa, dict(dane)))   # kopia: po trafieniu z „albo” zostaje jedna nazwa, a „Hasło” mogło być wśród pozostałych

    def dopisz(self, nazwa: str, dane: dict, punkt: tuple | None = None, trafiony=None, pole: str = ""):
        """punkt: gdzie poszedł klik współrzędnymi; trafiony: element albo pozycja menu, w którą trafiła akcja po nazwie; pole: gdzie poszedł tekst."""
        if nazwa in BEZ_SLADU or self.cisza:
            return
        if nazwa not in nauka.KROKI | KLIKI_XY | {"scroll", "left_click_drag"}:
            self.obce = True
            return
        w = None if self.szukacz is None else self.szukacz.widok if nazwa == "sprawdz" else self.szukacz.przed
        if nazwa in KLIKI_XY and w is not None and punkt is not None and (co := nazwy.nazwij(w, *punkt)):
            nazwa, dane = "klik_nazwa", {"typ": nazwa, "nazwa": co[0], "przy": co[1], "text": dane.get("text")}
            trafiony = nazwy.wybierz(w.elementy, *co, scisle=True).element
        elif trafiony is not None:
            pelne = {**dane, "sciezka": list(trafiony.sciezka)} if nazwa == "menu" else {**dane, "nazwa": nazwy.pelna(trafiony, dane["nazwa"])}
            if linie.rozbierz(linie.zapisz(nazwa, pelne)) == (nazwa, pelne):   # nazwa z cudzysłowem w środku nie zmieściłaby się w linii
                dane = pelne
        krok = {"linia": linie.zapisz(nazwa, dane), "aplikacja": w.aplikacja if w else "", "strona": w.strona if w else ""}
        if nazwa == "klik_nazwa" and trafiony is not None:
            if trafiony.rola in nazwy.POLA:
                pole = dane["nazwa"]
            elif trafiony.w_wierszu or {trafiony.rola, getattr(trafiony.rodzic, "rola", "")} & TRESC or w is not None and nazwy.lista_z(trafiony, w):
                krok["tresc"] = True
        self.poprawki += self.droga is not None and self.wiadomosc > self.droga[2]
        self.kroki.append(krok | ({"pole": pole} if pole else {}))

    def zbierz(self, drzewo):
        """Co pojawiło się po ostatnim kroku. Czytane, zanim użytkownik zdąży cokolwiek zrobić sam."""
        ile, widok = len(self.kroki), self.szukacz.przed if self.szukacz else None
        if widok is None:
            return
        przed = {norm(n) for e in widok.elementy if e.widoczny for n in (e.nazwa, *e.inne) if n}
        widoczne = [e for e in drzewo.przod(.3).elementy if e.widoczny and e.rola != "AXMenuBarItem"]
        napisy = [str(e) for e in widoczne] + [e.wartosc for e in widoczne if e.rola in nazwy.POLA and isinstance(e.wartosc, str) and len(e.wartosc) <= 120]
        if ile == len(self.kroki):
            self.nowe, self.nowe_po = list(dict.fromkeys(n[:120] for n in napisy if n and norm(n) not in przed))[:15], ile
