"""Dwie osobne zgody macOS: dostępność (ręce: rece.py, tlo.py, drzewo.py) i nagrywanie ekranu (oko.py). Cofnięta psuje tylko swoją drogę, i to po cichu:
bez dostępności macOS wyrzuca kliknięcia i klawisze bez żadnego błędu, więc Owlhands słyszy, widzi ekran i nic się nie dzieje.

Przed startem pilnuje ich Owlhands.app. Nie widzi jednak zgody cofniętej później, wstawania po awarii ani Owlhands uruchomionej bez niej, dlatego to samo
sprawdza tu sama Owlhands. Aplikacji to nie zmienia, bo po jej przebudowie macOS pyta o wszystkie zgody od nowa.
"""

import subprocess
import sys
from typing import NamedTuple

import ApplicationServices as AX

from jezyk import t

SWIEZY_S = 3.0   # zwykle 0,04 s
# Same biblioteki systemu, bez PyObjC, bo to ono wstaje najdłużej.
_PYTANIE = """import ctypes
a = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
for f in (a.AXIsProcessTrusted, a.CGPreflightScreenCaptureAccess):
    f.restype = ctypes.c_bool
    print(int(f()))"""

# Dla modelu. Zdanie do użytkownika układa on sam, w jego języku.
BEZ_RAK = ("macOS nie daje teraz Owlhands zgody na Dostępność, więc kliknięcia i klawisze nigdzie nie docierają, choć ekran widać. Nic nie zrobiłam i żadna inna droga "
           "też nie zadziała. Zakończ i powiedz użytkownikowi, żeby włączył Owlhands w Ustawieniach systemowych: Prywatność i ochrona, Dostępność. "
           "Gdy jest tam już włączona, trzeba ją usunąć z listy minusem i otworzyć Owlhands jeszcze raz.")


class Stan(NamedTuple):
    """None: nie udało się sprawdzić. To nie to samo co brak zgody, więc nikogo tym nie straszymy."""
    dostepnosc: bool | None
    ekran: bool | None


def dostepnosc() -> bool:
    """Teraz, w tym procesie. Kosztuje 0,01 ms, więc można pytać przed każdą akcją."""
    return bool(AX.AXIsProcessTrusted())


def stan() -> Stan:
    """Obie naraz, w świeżym procesie: działający program dowiaduje się o zmianie zgody na ekran dopiero po restarcie. Świeży należy do tej samej aplikacji, więc ma te same zgody."""
    try:
        w = subprocess.run([sys.executable, "-I", "-S", "-c", _PYTANIE], capture_output=True, text=True, timeout=SWIEZY_S, check=True).stdout.split()
        return Stan(*(x == "1" for x in w))
    except (OSError, subprocess.SubprocessError, TypeError):
        return Stan(None, None)


def ekran() -> bool | None:
    return stan().ekran


def opis(s: Stan) -> str:
    """Do dziennika: obie, także gdy wszystko jest. Przy „słyszała i nic nie zrobiła” od razu widać, która droga nie działa."""
    return ", ".join(f"{co} {'nie wiadomo' if jest is None else 'jest' if jest else 'BRAK'}" for co, jest in (("dostępność", s.dostepnosc), ("nagrywanie ekranu", s.ekran)))


def zdanie(s: Stan) -> str:
    """Do użytkownika: czego nie zrobi i gdzie to włączyć. Pusty napis, gdy żadnej zgody na pewno nie brakuje."""
    if s.dostepnosc is False and s.ekran is False:
        return t("Nie widzę ekranu i nie mogę klikać. Włącz Owlhands w Ustawieniach, w Prywatność i ochrona, w dwóch miejscach: Dostępność oraz Nagrywanie ekranu i dźwięku systemowego. Potem otwórz mnie jeszcze raz.")
    if s.dostepnosc is False:
        return t("Widzę ekran, ale nie mogę klikać ani pisać. Włącz Owlhands w Ustawieniach: Prywatność i ochrona, Dostępność.")
    if s.ekran is False:
        return t("Nie widzę ekranu, bo nie mam na to zgody. Włącz Owlhands w Ustawieniach: Prywatność i ochrona, Nagrywanie ekranu i dźwięku systemowego. Potem otwórz mnie jeszcze raz.")
    return ""


def po_braku_obrazu() -> str:
    """Mac nie oddał obrazu: chwilowa zacinka czy brak zgody. Sam błąd tego nie mówi, bo ten sam przychodzi też wtedy, gdy zrzuty w systemie się zatną."""
    return zdanie(Stan(None, ekran())) or t("Mac nie oddaje obrazu ekranu. Powtórz za chwilę.")
