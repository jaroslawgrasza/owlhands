"""Seria: te same kroki dla wielu rzeczy, napisane raz.

Do 26.12.2026 każda następna rzecz z listy kosztowała tyle co pierwsza: model patrzył na zrzut, pisał te same trzy linie z inną nazwą i czekał na następny
zrzut. Teraz pisze kroki raz, z miejscami na dane, a program przechodzi całą listę sam:

    dla każdego: Anna ; anna@firma.pl | Bartek ; bartek@firma.pl
    klik „Dodaj osobę”
    wpisz „Imię” = {1}
    wpisz „E-mail” = {2}
    klik „Zapisz”
    koniec

Zgody, sprawdzanie nazw i dowody skutku są dokładnie te same co przy pojedynczej linii, bo każdy krok idzie tą samą drogą (narzedzia.Wykonawca.zrob).
"""

import re

import linie
import nauka
from nazwy import norm
from pamiec import MIEJSCE
from po_nazwie import POWAZNE, ryzyko

ZAKRES = re.compile(r"(\d{1,4})\s*(?:\.\.\.?|-)\s*(\d{1,4})")
NAJWIECEJ = 60                 # rzeczy w jednej serii
KROKOW = 25
WOLNO = {"klik_nazwa", "wpisz", "przelacz", "menu", "sprawdz", "zmien", "left_click", "right_click", "double_click", "triple_click", "mouse_move", "left_click_drag", "scroll", "type", "key",
         "wait", "pauza", "otworz_strone", "otworz_aplikacje", "zamknij_aplikacje", "uloz_okna", "umiem", "przeczytaj", "sesja"}
POMIJANE = {"plan", "krok", "screenshot"}   # w środku serii nic nie wnoszą
# Od takiego kroku można zacząć następną rzecz, choć poprzednia stanęła w połowie: albo go widać, albo nie ruszy
OD_NOWA = {"klik_nazwa", "wpisz", "przelacz", "menu", "otworz_strone", "otworz_aplikacje", "umiem", "sesja"}
WSPOLRZEDNE = {"left_click", "right_click", "double_click", "triple_click", "mouse_move", "left_click_drag", "scroll"}


class Zla(ValueError):
    """Serii nie da się przejść tak, jak jest zapisana. Nic jeszcze nie ruszyło."""


def pozycje(tekst: str, kolumn: int) -> list[list[str]]:
    """Rzeczy z linii „dla każdego”. Średnik dzieli jedną rzecz na kolumny tylko wtedy, gdy kroki naprawdę o nie pytają: w zwykłym zdaniu bywa zwykłym średnikiem."""
    if m := ZAKRES.fullmatch(tekst.strip()):
        od, do = int(m[1]), int(m[2])
        return [[str(i)] for i in range(od, do + 1)][:NAJWIECEJ + 1]
    rzeczy = [r.strip() for r in tekst.split("|") if r.strip()]
    return [[c.strip(" „”\"") if kolumn > 1 else c.strip() for c in (r.split(";") if kolumn > 1 else [r])] for r in rzeczy]


def zloz(tekst: str, kroki: list[str]) -> tuple[list[list[str]], list[str]]:
    """(rzeczy, kroki) gotowe do przejścia. Wszystko sprawdzamy przed pierwszą akcją: zła linia ma wyjść na jaw teraz, a nie przy trzeciej osobie."""
    zostaje = []
    for k in kroki:
        r = linie.rozbierz(k)
        if r is None or r[0] not in WOLNO | POMIJANE:
            raise Zla(f"W serii stoi linia, której nie da się powtarzać: „{k[:80]}”. Zostaw w niej same akcje, a odpowiedź napisz po linii koniec.")
        if r[0] not in POMIJANE:
            zostaje.append(k)
    if not zostaje:
        raise Zla("Seria nie ma ani jednego kroku. Pod linią „dla każdego” napisz akcje, a po nich linię koniec.")
    if len(zostaje) > KROKOW:
        raise Zla(f"Seria ma {len(zostaje)} kroków, a najwyżej może mieć {KROKOW}.")
    kolumn = max((int(n) for k in zostaje for n in MIEJSCE.findall(k)), default=0)
    rzeczy = pozycje(tekst, kolumn)
    if not kolumn:
        raise Zla("W krokach serii nie ma miejsca na dane. Napisz {1} tam, gdzie ma stanąć nazwa każdej rzeczy.")
    if not rzeczy:
        raise Zla("Po „dla każdego” nie ma ani jednej rzeczy.")
    if len(rzeczy) > NAJWIECEJ:
        raise Zla(f"Naraz najwyżej {NAJWIECEJ} rzeczy. Podziel to na części.")
    for r in rzeczy:
        if len(r) < kolumn or not all(r[:kolumn]):
            raise Zla(f"„{' ; '.join(r)}” ma za mało kolumn: kroki potrzebują {kolumn}. Oddziel je średnikiem.")
    return rzeczy, zostaje


def dla(kroki: list[str], wartosci: list[str]) -> list[tuple[str, dict]]:
    """Kroki z danymi tej jednej rzeczy."""
    gotowe = [nauka.krok(k, wartosci) for k in kroki]
    if None in gotowe:
        raise Zla(f"Dla „{wartosci[0]}” nie da się złożyć kroku „{kroki[gotowe.index(None)]}”.")
    return gotowe


def powazny(nazwa: str, dane: dict) -> bool:
    """Wysyła, kasuje, kosztuje albo zatwierdza. Gdy coś takiego nie wyszło do końca, nie wiadomo, co się stało, więc seria staje od razu."""
    if dane.get("pytaj"):
        return True
    if nazwa == "sesja":
        return bool(dane.get("tresc"))
    if nazwa in ("type", "wpisz"):   # Enter w czacie wysyła, a w formularzu zatwierdza
        return "\n" in str(dane.get("text") or dane.get("tekst") or "")
    if nazwa == "key":
        return "return" in str(dane.get("text", "")).lower() or "enter" in str(dane.get("text", "")).lower()
    nazwy = [dane.get("nazwa") or "", *(dane.get("sciezka") or []), *(n for n in dane.get("albo") or [] if isinstance(n, str))]
    return nazwa in ("klik_nazwa", "menu", "przelacz", "zamknij_aplikacje") and any(POWAZNE.search(norm(n)) or ryzyko(n) for n in nazwy if n)


def raport(zrobione: list[str], niewyszly: list[tuple[str, str]], zostaly: list[str]) -> str:
    """Co się stało, tak żeby model nie musiał tego zgadywać ze zrzutu i nie robił niczego drugi raz."""
    ile = len(zrobione) + len(niewyszly) + len(zostaly)
    czesci = [f"Seria: zrobione {len(zrobione)} z {ile}."]
    if niewyszly:
        czesci.append("Nie wyszło: " + "; ".join(f"„{kto}” ({czemu})" for kto, czemu in niewyszly) + ".")
    if zostaly:
        czesci.append("Jeszcze nieruszone: " + ", ".join(f"„{k}”" for k in zostaly[:40]) + ".")
    if zrobione and (niewyszly or zostaly):
        czesci.append("Zrobionych nie powtarzaj: " + ", ".join(f"„{k}”" for k in zrobione[:40]) + ".")
    return " ".join(czesci)
