"""Kręcenie się w kółko. Zadanie nie ma limitu kroków, więc coś musi zauważyć, że kolejne niczego nie zmieniają.

27.12.2026 o 22:30 dema stanęły na 62. wiadomości, choć szło dobrze: limit liczył kroki, a nie to, czy coś z nich wynika. Tu liczy się powtórka: te same akcje
na tak samo wyglądającym ekranie. Czwarta każe zmienić sposób, a gdy trzy zmiany nie pomogły, Owlhands mówi, na czym stoi, i pyta. Pojedyncze klikanie bez skutku
łapią wcześniej zwinnosc.Postep i sposoby.Proby; to jest siatka pod nimi, także na dłuższe kółka (otwórz, zamknij, otwórz, zamknij).
"""
import json
from collections import deque

import numpy as np

POWTORZEN = 4      # tyle razy to samo na tym samym ekranie znaczy, że sposób nie działa
ZMIAN = 3          # po tylu bezskutecznych zmianach sposobu pyta użytkownika
PAMIETA = 40       # wiadomości wstecz: kółko z dziesięciu kroków też się w tym mieści
SPOKOJ = 20        # po tylu wiadomościach bez powtórki poprzednie kłopoty się nie liczą, bo praca poszła dalej
PRZEGLAD = 50      # co tyle wiadomości model sam ocenia, czy coś przybyło: gdy obok gra film, żaden ekran nie wygląda tak samo
CZEKAN = 10        # czekanie i patrzenie to nie próby: trzy eksporty w jednym zadaniu to zwykła praca, ale czterdzieści spojrzeń z rzędu na to samo już nie
CZEKA = {"wait", "screenshot", "zoom", "agenci", "moj_ekran patrzy"}
NIGDZIE = np.zeros((1, 1), np.int16)   # klatka dla akcji, których skutku nie ma na ekranie użytkownika: tam liczy się to, co odpowiedziały
KLIKI_XY = {"left_click", "right_click", "double_click", "triple_click", "mouse_move"}

ZMIEN = ("[Program: to już {ile}. raz to samo na tak samo wyglądającym ekranie, więc ten sposób nie działa. Nie rób tego kolejny raz. Zastanów się, czemu nic się nie zmienia, "
         "i weź się do tego inaczej: przez menu, skrót, inne miejsce albo inny program. Gdy na coś czekasz, użyj „czekaj aż”.]")
CZEKAJ = ("[Program: to już {ile}. raz patrzysz na to samo i nic się nie zmienia. Gdy na coś czekasz, użyj „czekaj aż”, a program sam Cię zawoła. "
          "Gdy nie ma na co czekać, zrób następny krok.]")
PYTAJ = ("[Program: kręcisz się w kółko, a zmiany sposobu nie pomogły. Nic więcej nie klikaj, bo program już tego nie zrobi. Napisz linią „= ” w dwóch zdaniach, "
         "co jest zrobione i na czym stanęło, i zapytaj użytkownika, co dalej. Gdy naprawdę na coś czekasz, zamiast pytać użyj „czekaj aż”.]")
PRZEJRZYJ = ("[Program: to {ile}. wiadomość w tym zadaniu. Limitu nie ma. Sprawdź tylko, czy od {temu} wiadomości coś naprawdę przybyło. Jeśli tak, pracuj dalej, bez słów do użytkownika. "
             "Jeśli nie, zmień sposób, a gdy nie masz już innego, powiedz, na czym stoisz, i zapytaj.]")
STOISZ = "Nie zrobione: kręcisz się w kółko. Napisz linią „= ”, na czym stanęło, i zapytaj użytkownika, co dalej."


def ta_sama(a: "np.ndarray | None", b: "np.ndarray | None") -> bool:
    """Klatki różnią się najwyżej migającym kursorem (jak sowa2.rozne)."""
    return a is not None and b is not None and a.shape == b.shape and int((np.abs(a - b) > 12).sum()) <= 20


def klucz(nazwa: str, dane: dict) -> str:
    """Ta sama akcja: klik kilka pikseli dalej to nadal ten sam klik."""
    dane = {k: v for k, v in dane.items() if v is not None and k != "pytaj"}
    if nazwa in KLIKI_XY and isinstance(dane.get("x"), (int, float)) and isinstance(dane.get("y"), (int, float)):
        dane |= {"x": int(dane["x"]) // 12, "y": int(dane["y"]) // 12}
    return nazwa + json.dumps(dane, sort_keys=True, ensure_ascii=False, default=str)


class Kolko:
    def __init__(self):
        self.stoi = False      # program nie robi już nic poza odpowiedzią
        self.ile = 0
        self.od_nowa()

    def od_nowa(self):
        """Użytkownik coś powiedział: to nowa wskazówka, więc stare próby się nie liczą."""
        self.slady: deque = deque(maxlen=PAMIETA)   # (akcje, klatka, odcisk napisów) po każdej wiadomości
        self.zmian, self.czekan, self.spokojnie, self.stoi = 0, 0, 0, False

    def zanotuj(self, akcje: list[tuple[str, dict]], klatka: "np.ndarray | None", napisy: "int | None" = None) -> str:
        """Po każdej wiadomości modelu. Zwraca dopisek dla niego albo pusty napis. napisy: odcisk tego, co program mówi o swoim oknie. Dzięki niemu
        klikanie „+”, po którym na małej klatce prawie nic nie widać, nie wygląda na stanie w miejscu."""
        self.ile += 1
        przeglad = PRZEJRZYJ.format(ile=self.ile, temu=PRZEGLAD) if self.ile % PRZEGLAD == 0 else ""
        if not akcje:
            return przeglad
        co = tuple(klucz(*a) for a in akcje)
        razy = 1 + sum(c == co and ta_sama(k, klatka) and (n is None or napisy is None or n == napisy) for c, k, n in self.slady)
        self.slady.append((co, klatka, napisy))
        self.spokojnie += 1
        if razy >= POWTORZEN:
            self.slady.clear()   # nowy sposób zaczyna z czystą kartą
            self.spokojnie, patrzy = 0, all(nazwa in CZEKA for nazwa, _ in akcje)
            self.zmian, self.czekan = self.zmian + (not patrzy), self.czekan + patrzy
            self.stoi = self.zmian >= ZMIAN or self.czekan >= CZEKAN
            return PYTAJ if self.stoi else (CZEKAJ if patrzy else ZMIEN).format(ile=razy)
        if self.spokojnie >= SPOKOJ:
            self.zmian = self.czekan = 0
        return przeglad
