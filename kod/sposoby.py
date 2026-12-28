"""Co w danym miejscu działa, a co nie. Druga próba ma być inną próbą.

Do 26.12.2026 Owlhands powtarzała to, co przed chwilą zawiodło: trzy razy pisała do pola, które nie przyjmuje klawiszy, i co kilka dni odkrywała od nowa,
że w tym programie pomaga co innego. Tu są dwie rzeczy:
- pisanie: cztery sposoby na wpisanie tego samego tekstu, próbowane po kolei w jednej akcji, a na miejscu, w którym pierwszy zawiódł, od razu ten, który działa,
- próby: co w tym zadaniu już nie wyszło i co ostatnim razem pomogło zamiast tego. Program sam nie robi nic innego, niż napisał model: mówi mu to, co wie.
Odmowa użytkownika nie jest porażką sposobu, więc tu nie trafia i nikt nie podpowiada, jak ją obejść.
"""

import time

from anthropic.tools import ToolError

import linie
from jezyk import t
from nazwy import norm
from tajemnice import tajne

KLAWISZE, SCHOWEK, WPROST, PROSTO = "klawiatura", "schowek", "wprost do pola", "klawisze prosto do programu"
KOLEJNOSC = (KLAWISZE, SCHOWEK, WPROST, PROSTO)
PISANIE = "pisanie"
NAZWANE = {*KOLEJNOSC, PISANIE}   # te nazwy leżą w pamięci po polsku, a użytkownik czyta je w spisie; reszta to linie modelu
SWIEZE_S = 5.0             # tyle ufamy temu, co przed chwilą przeczytaliśmy z pamięci
NAJWIECEJ_KROKOW = 3       # dłuższa podpowiedź to już droga, a te zapisuje nauka
POMOCNE = {"klik_nazwa", "menu", "key", "przelacz", "umiem", "left_click", "double_click"}   # bez adresów: podpowiedź z pamięci nie może nikogo nigdzie wysłać
INNE = {
    "klik_nazwa": "Zobacz linią przeczytaj, co tu naprawdę jest i jak się nazywa, albo użyj menu, skrótu, 2x klik lub adresu strony.",
    "menu": "Zobacz linią menu NAZWA, co w nim jest, albo użyj przycisku lub skrótu.",
    "przelacz": "Kliknij to zwykłym klik i sprawdź na zrzucie.",
    "wpisz": "Zamknij okienko, które zasłania pole, kliknij w nie współrzędnymi albo dojdź do niego klawiszem Tab.",
    "type": "Kliknij właściwe pole po nazwie i dopiero pisz.",
    "zmien": "Wpisz całość od nowa.",
    "key": "Użyj menu albo przycisku.",
}
KLIKI_XY = {"left_click", "right_click", "double_click", "triple_click"}


def dla_czlowieka(co: str) -> str:
    return t(co) if co in NAZWANE else co   # t: NAZWANE


class Zawiodlo(ToolError):
    """Akcja nie zadziałała, choć wolno ją było zrobić. Tylko po takim błędzie szukamy innej drogi."""


class Sposoby:
    """Pamięć między zadaniami. Bez bazy (próby, wyłączona pamięć) działa tak samo, tylko nic nie zostaje."""

    def __init__(self, baza=None, potem=lambda zapis: zapis(), wolno=lambda: True):
        self.baza, self.potem, self.wolno = baza, potem, wolno   # wolno: czy użytkownik pozwala się uczyć; bez tego wiemy to tylko do końca programu
        self.znane: dict[str, tuple[float, dict]] = {}   # miejsce -> (kiedy, {(co, sposób): [udane, pudła z rzędu]})

    def _wszystko(self, miejsce: str) -> dict:
        kiedy, co = self.znane.get(miejsce, (0.0, {}))
        if self.baza is not None and self.wolno() and time.time() - kiedy > SWIEZE_S:
            try:
                co = {(c, s): [u, p] for c, s, u, p in self.baza.sposoby(miejsce)}
            except Exception as b:  # noqa: BLE001  (pamięć to dodatek)
                print(f"  (sposoby: {b!r})")
            self.znane[miejsce] = time.time(), co
        return co

    def zapisz(self, miejsce: str, co: str, sposob: str, wyszlo: bool):
        if not miejsce:
            return
        znane = self._wszystko(miejsce)
        w = znane.setdefault((co, sposob), [0, 0])
        w[:] = [w[0] + 1, 0] if wyszlo else [w[0], w[1] + 1]
        self.znane[miejsce] = time.time(), znane
        if self.baza is not None and self.wolno():
            self.potem(lambda: self.baza.sposob(miejsce, co, sposob, wyszlo))

    # ---- pisanie ----
    def pisanie(self, miejsce: str) -> list[str]:
        """Sposoby od tego, który ma tu szansę. Zwykła klawiatura jest pierwsza wszędzie, gdzie sama nie zawiodła."""
        znane = self._wszystko(miejsce) if miejsce else {}
        pudla = {s: znane.get((PISANIE, s), [0, 0]) for s in KOLEJNOSC}
        return sorted(KOLEJNOSC, key=lambda s: (pudla[s][1] > 0, -pudla[s][0] if pudla[KLAWISZE][1] else 0))

    def pisalo(self, miejsce: str, nieudane: list[str], udany: str):
        """Zapisujemy dopiero, gdy coś zadziałało: gdy nie zadziałało nic, winne było pole, a nie sposób."""
        if not udany or not nieudane and not self._wszystko(miejsce).get((PISANIE, udany), [0, 0])[1]:
            return
        for s in nieudane:
            self.zapisz(miejsce, PISANIE, s, False)
        self.zapisz(miejsce, PISANIE, udany, True)

    # ---- co pomogło ----
    def zamiast(self, miejsce: str, co: str) -> str:
        naj = max(((u, s) for (c, s), (u, _) in self._wszystko(miejsce).items() if c == co and c != PISANIE and u), default=None) if miejsce else None
        return naj[1] if naj else ""


def klucz(nazwa: str, dane: dict) -> str:
    """Ta sama akcja bez danych, które w niej stały. Pusty: tego nie porównujemy."""
    if nazwa in KLIKI_XY:
        return f"{nazwa} {int(dane['x']) // 12} {int(dane['y']) // 12}"
    if nazwa in ("type", "zmien"):
        return nazwa
    if nazwa == "wpisz":
        return norm(f"wpisz {dane['nazwa']} {dane.get('przy') or ''}")
    if nazwa in ("klik_nazwa", "menu", "key", "przelacz"):
        return norm(linie.zapisz(nazwa, {k: v for k, v in dane.items() if k not in ("albo", "pytaj")})) + (" ma" if dane.get("ma") else "")
    return ""


class Proby:
    """Co w tym zadaniu już było próbowane."""

    def __init__(self, sposoby: Sposoby, gdzie):
        self.sposoby, self.gdzie = sposoby, gdzie          # gdzie: miejsce, w którym teraz pracujemy
        self.przebieg: list[tuple[str, str, str, bool, int]] = []   # miejsce, klucz, linia, czy wyszło, wiadomość
        self.razy: dict[tuple[str, str], int] = {}
        self.stany: dict[tuple[str, str], tuple[int, int]] = {}     # przy której wiadomości i jaki był ekran tuż przed ostatnim razem

    def _uwaga(self, m: str, co: str, nazwa: str, razy: int) -> str:
        czesci = []
        if pomoglo := self.sposoby.zamiast(m, co):
            czesci.append(f"Poprzednio, gdy to tutaj zawiodło, pomogło: {pomoglo}.")
        if razy >= 2:
            czesci.append(f"To już {razy}. raz to samo i dalej nic, więc nie powtarzaj tego. {INNE.get(nazwa, 'Zrób to inną drogą.')}")
        return "".join(" " + c for c in czesci)

    def zawiodlo(self, nazwa: str, dane: dict, wiadomosc: int) -> str:
        """Dopisek do błędu."""
        co = klucz(nazwa, dane)
        if not co:
            return ""
        m = self.gdzie()
        self.przebieg.append((m, co, "", False, wiadomosc))
        self.razy[m, co] = razy = self.razy.get((m, co), 0) + 1
        return self._uwaga(m, co, nazwa, razy)

    def zrobione(self, nazwa: str, dane: dict, wiadomosc: int, stan: int | None, powazne: bool, ciche: bool) -> str:
        """Dopisek do wyniku. stan: odcisk ekranu tuż przed akcją; ten sam co przed poprzednią taką samą znaczy, że tamta nic nie zmieniła."""
        co, m = klucz(nazwa, dane), self.gdzie()
        if nazwa in POMOCNE | {"wpisz"}:
            self.przebieg.append((m, co, "" if nazwa in KLIKI_XY | {"wpisz"} else linie.zapisz(nazwa, {k: v for k, v in dane.items() if k != "albo"}), True, wiadomosc))
        if not co or ciche or nazwa in ("type", "wpisz", "zmien") or stan is None:
            return ""
        kiedy, bylo = self.stany.get((m, co), (wiadomosc, None))
        self.stany[m, co] = wiadomosc, stan
        if kiedy == wiadomosc or bylo != stan:
            return ""
        self.razy[m, co] = razy = self.razy.get((m, co), 0) + 1
        self.przebieg.insert(len(self.przebieg) - 1, (m, co, "", False, kiedy))   # tamta próba okazała się pudłem
        if powazne:
            return " Uwaga: to samo było już naciśnięte przed chwilą, a na ekranie nic się od tego nie zmieniło. Nie naciskaj kolejny raz, dopóki nie sprawdzisz, czy nie zadziałało już wtedy."
        return self._uwaga(m, co, nazwa, razy + 1)

    def wnioski(self) -> list[tuple[str, str, str]]:
        """(miejsce, co zawiodło, co pomogło) po udanym zadaniu. Pomogło to, co wyszło po porażce, aż do chwili, gdy ta sama akcja się udała, a gdy
        już jej nie było, pierwsza następna udana."""
        wynik = {}
        for i, (m, co, _, wyszlo, kiedy) in enumerate(self.przebieg):
            if wyszlo or co in ("type", "zmien"):
                continue
            dalej = [(c, l) for g, c, l, w, k in self.przebieg[i + 1:] if w and g == m and k >= kiedy]
            do = next((n for n, (c, _) in enumerate(dalej) if c == co), None)
            if do == 0:
                continue   # po prostu za drugim razem się udało
            kroki = [l for _, l in (dalej[:1] if do is None else dalej[:do + 1])]
            if m and kroki and all(kroki) and len(kroki) <= NAJWIECEJ_KROKOW and not any(tajne(l) for l in (co, *kroki)):
                wynik[m, co] = "; ".join(kroki)
        return [(m, co, czym) for (m, co), czym in wynik.items()]


def odcisk(widok) -> int | None:
    """Co widać, jedną liczbą. None, gdy program tego nie mówi, więc nie ma czego porównać."""
    if widok is None or widok.milczy or widok.niepelny:
        return None
    widac = [(e.rola, e.nazwa, str(e.wartosc), e.aktywny, e.ramka and tuple(round(v) for v in e.ramka)) for e in widok.elementy if e.widoczny and e.rola != "AXMenuBarItem"]
    return hash((widok.aplikacja, widok.adres, tuple(widac))) if len(widac) >= 2 else None
