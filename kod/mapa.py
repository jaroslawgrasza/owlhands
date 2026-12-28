"""Mapa aplikacji: co jest w jej menu i które przyciski są w niej zawsze.

Model widzi tylko to, co jest na ekranie. Z mapą od razu pisze całą drogę, także przez zamknięte menu i w aplikacji, która jeszcze nie jest otwarta.
Bez historii, zakładek, ostatnich plików i tytułów okien: to dane użytkownika, a nie części aplikacji.
"""

import re
import time

import skroty
from dostepnosc import NAZWY_PODROL
from drzewo import PRZYCISKI
from jezyk import wszystkie
from nazwy import norm

ZMIENNE = re.compile(r"\b" + wszystkie(r"histori|history|zakladk|bookmark|ostatni|recent|okno\b|okna\b|window|uslug|services", "favorites|favourites", "marcador|favorito|recient|ventana|servicio"))
NAJDLUZSZA = 3000     # znaków menu w wiadomości
WSZEDZIE_OD = 4       # w tylu programach naraz (i w co najmniej połowie znanych) pozycja menu przestaje cokolwiek mówić o jednym z nich
NAZW = 60


def dzis() -> str:
    return time.strftime("%Y-%m-%d")


def klucz(aplikacja: str, strona: str) -> str:
    return f"{aplikacja} | {strona}" if strona else aplikacja


def pozycje_menu(drzewo, pid: int, **limit) -> tuple[list[tuple[str, str]], bool]:
    """([(„Plik > Eksportuj…”, skrót)], czy to nie wszystkie). Czyta bez otwierania menu."""
    pozycje = drzewo.menu(pid, tylko=lambda n: n != "Apple" and not ZMIENNE.search(norm(n)), **limit)   # długa historia zjadłaby czas na resztę
    return ([(" > ".join(p.sciezka), p.skrot) for p in pozycje if len(p.sciezka) > 1 and not any(ZMIENNE.search(norm(c)) for c in p.sciezka)],
            getattr(pozycje, "urwane", False))


def poznaj(baza, drzewo):
    """Aplikacja i strona z wierzchu: przyciski za każdym razem, menu raz dziennie."""
    w = drzewo.przod(.5)
    if not w.aplikacja:
        return
    nazwy = [str(e) for e in w.elementy if e.widoczny and e.rola in PRZYCISKI and e.rola != "AXMenuBarItem" and not e.w_wierszu and 1 < len(str(e)) <= 40 and (e.nazwa or e.inne)]
    baza.zapisz_nazwy(klucz(w.aplikacja, w.strona), list(dict.fromkeys(nazwy)), dzis(), jawna=not w.strona)
    if baza.stan(f"menu {w.aplikacja}") != dzis():
        menu, urwane = pozycje_menu(drzewo, w.pid)
        if menu and not (urwane and len(menu) <= len(baza.menu(w.aplikacja))):   # puste albo krótsze: program był zajęty, a nie pozbył się menu
            baza.zapisz_menu(w.aplikacja, menu, dzis())
        if menu and not urwane:
            baza.ustaw(f"menu {w.aplikacja}", dzis())


def wymienione(polecenie: str, klucze: list[str]) -> list[str]:
    """Aplikacje i strony, o których mowa w zdaniu, także po polsku i odmienione: „w notatkach” to Notes."""
    slowa = norm(polecenie).split()

    def mowa_o(nazwa: str) -> bool:
        rdzenie = [c[:-2] if len(c) >= 6 else c[:-1] if len(c) >= 4 else c for c in nazwa.split()]
        return bool(rdzenie) and all(any(s.startswith(r) for s in slowa) for r in rdzenie)

    def nazwy(k: str) -> list[str]:
        aplikacja, _, strona = k.partition(" | ")
        if strona:
            return [strona.split(".")[-2]] if strona.count(".") else []
        return [norm(aplikacja), *(a for a, n in skroty.ALIASY.items() if norm(n) == norm(aplikacja))]
    return [k for k in klucze if any(map(mowa_o, nazwy(k)))]


def _bez_programu(sciezka: str, aplikacja: str) -> str:
    """Pozycja menu tak, jak nazywałaby się w każdym programie: „Quit Notes” i „Quit Safari” to jedno."""
    return sciezka.partition(" > ")[2].replace(aplikacja, "…").rstrip(".…").strip()


def wszedzie(baza) -> set[str]:
    """Pozycje, które dokłada system albo zwyczaj (Kopiuj, Emoji, Writing Tools, Zakończ). Poznajemy je po tym, że są prawie w każdym znanym programie,
    a nie po liście nazw. 27.12.2026 zajmowały od czwartej części do połowy mapy, a w dużych programach wypychały z niej to, co jest tylko tam."""
    gdzie: dict[str, set[str]] = {}
    for a, t in baza.wszystkie_menu():
        gdzie.setdefault(_bez_programu(t, a), set()).add(a)
    prog = max(WSZEDZIE_OD, (len(set().union(*gdzie.values())) + 1) // 2) if gdzie else 0
    return {t for t, programy in gdzie.items() if len(programy) >= prog}


def zloz(cale: list[tuple[str, str]], k: str, zwykle=frozenset()) -> str:
    """Menu programu w jednej linii, najwyżej NAJDLUZSZA znaków, bez pozycji, które są wszędzie."""
    wlasne = [(t, s) for t, s in cale if _bez_programu(t, k) not in zwykle]
    menu = [(t.partition(" > ")[0], t.partition(" > ")[2] + (f" ({s})" if s else "")) for t, s in wlasne]
    grupy: dict[str, list[str]] = {}
    for m, _ in menu:
        grupy.setdefault(m, [])
    # W dużym programie (Xcode ma 421 pozycji) znikają najpierw podmenu, potem końce najdłuższych menu, a nie całe menu Widok, Produkt i Pomoc.
    ktora, kolejnosc, ile, zostaje = dict.fromkeys(grupy, 0), [], 0, set()
    for i, (m, p) in enumerate(menu):
        kolejnosc.append((p.count(" > "), ktora[m], i))
        ktora[m] += 1
    for *_, i in sorted(kolejnosc):
        ile += len(menu[i][1]) + 2
        if ile > NAJDLUZSZA:
            break
        zostaje.add(i)
    for i, (m, p) in enumerate(menu):
        if i in zostaje:
            grupy[m].append(p)
        elif grupy[m][-1:] != ["…"]:   # model wie, że w tym menu jest więcej
            grupy[m].append("…")
    return "; ".join(f"{m}: {', '.join(p)}" for m, p in grupy.items()) + (" (i zwykłe pozycje, jak wszędzie)" if len(wlasne) < len(cale) else "") if grupy else ""


def opis(baza, k: str, przyciski: bool) -> str:
    """Mapa jednej aplikacji dla modelu. przyciski: także stałe przyciski, gdy nie ma jej na wierzchu, więc nie widać ich na zrzucie."""
    menu = zloz(baza.menu(k), k, wszedzie(baza))
    czesci = [f"menu {menu}"] if menu else []
    if przyciski and (nazwy := [n for n in baza.nazwy(k) if n not in NAZWY_PODROL][:NAZW]):
        czesci.append("na ekranie zwykle są: " + ", ".join(f"„{n}”" for n in nazwy))
    return f"[Program: {k}: {'. '.join(czesci)}]" if czesci else ""
