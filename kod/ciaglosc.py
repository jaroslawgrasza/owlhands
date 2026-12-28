"""Ciągłość rozmowy: długa przechodzi w krótszą, gdy użytkownik milczy, i nie gubi wątku.

Silnik czyta przy każdym zdaniu całą rozmowę, więc co jakiś czas trzeba ją skrócić. Dotąd działo się to w środku pracy: nowa zaczynała
od samej listy poleceń i nie wiedziała, co znaczy „ten drugi”. Teraz stara zostawia notatkę, na czym stanęło, nowa rozgrzewa się obok,
a zamiana trwa ułamek sekundy. Kto się w tym czasie odezwie, dostaje odpowiedź od starej i na nic nie czeka.
"""

import os
import time

from linie import inaczej

WLACZONA = os.environ.get("SOWA_CIAGLOSC", "1") != "0"
# Świeża rozmowa to instrukcja i narzędzia, a one rosną: 27.12.2026 miała już 44-50 tysięcy tokenów. Zamiana ma sens dopiero, gdy trwająca jest od niej
# wyraźnie dłuższa. Przy samym stałym progu 40 000 Owlhands w ciszy co cztery minuty zamieniała rozmowę na tak samo długą, 37 razy w jeden wieczór.
DLUGA, DLUGA_O = 72_000, 20_000       # od tylu tokenów i o tyle dłuższa od świeżej: przy pierwszej wolnej chwili
SREDNIA, SREDNIA_O = 40_000, 10_000   # to samo, zanim silnik i tak zapomni ją z pamięci podręcznej
CHWILA_S = 8
ZAPAS_S = 10                          # tyle przed końcem pamięci podręcznej już na nią nie liczymy
# Tyle ma prawo urosnąć, gdy wolna chwila nie przychodzi. Potem zaczyna od zera i bez notatki, więc granica stoi wysoko: okno modelu ma milion, a długość nie spowalnia
# odpowiedzi (pomiar z 27.12.2026: pierwsza akcja po 2,7 s przy 144-210 tysiącach tokenów i po 2,8 s przy 35-102). Przy 160 000 dwa długie zadania
# tego wieczoru skończyły się ucięciem wątku.
NAJWIECEJ = 300_000
# W środku zadania, z notatką. Bez limitu kroków jedno zadanie samo potrafi dojść do granicy wyżej (62 wiadomości dały 177 tysięcy), a tam wątek przepada, więc skraca się wcześniej.
W_PRACY, W_PRACY_O = 240_000, 60_000
W_PRACY_DOSC, W_ZADANIU = 280_000, 20_000   # od tylu skraca nawet wtedy, gdy właśnie odpowiada; tyle musi przybyć w samym zadaniu, bo dwa kliknięcia w długiej rozmowie nie są warte notatki
PO_NIEPOWODZENIU_S = 60

PROSBA = inaczej("""[Program: ta rozmowa zrobiła się długa, więc zaraz zamienię ją na nową, krótszą. Nowa będzie znała listę poleceń tej sesji i Twoje \
odpowiedzi, ale nie zobaczy zrzutów ani szczegółów. Napisz dla niej notatkę: sam tekst, najwyżej 12 krótkich linii, bez żadnych akcji. Zapisz to, bez czego \
następne zdanie użytkownika byłoby niezrozumiałe: nad czym teraz pracuje i na czym stanęło; co jest otwarte i gdzie; do czego może się odwołać \
słowami „to”, „ten drugi”, „tamta strona” (nazwy, liczby i adresy, w kolejności z ekranu); co obiecałaś albo co czeka; co się nie udało i dlaczego. \
Haseł, kodów i kluczy nie przepisuj. Użytkownik tej notatki nie zobaczy. Gdyby zamiast zamiany przyszło nowe polecenie, notatka jest już niepotrzebna.]""",
                 ("„to”, „ten drugi”, „tamta strona”", "“it”, “the other one”, “that page”", "«eso», «el otro», «esa página»"))
PROSBA_W_PRACY = """[Program: to zadanie trwa długo i rozmowa zrobiła się za długa, więc zaraz zamienię ją na nową i dokończysz je tam. Nowa dostanie \
polecenie użytkownika, wszystko, co dopowiedział, listę zrobionych akcji i świeży zrzut, ale nie zobaczy poprzednich zrzutów, wyników ani szczegółów. Nic teraz nie rób. \
Napisz dla siebie notatkę: sam tekst, najwyżej 20 krótkich linii, bez żadnych akcji. Zapisz: co jest zrobione i sprawdzone; co zostało, po kolei; co już wiesz o tym \
programie albo stronie (gdzie co jest, co działa, czego nie próbować i czemu); liczby, nazwy i adresy, które będą jeszcze potrzebne; co obiecałaś użytkownikowi i o co \
prosił po drodze. Haseł, kodów i kluczy nie przepisuj. Użytkownik tej notatki nie zobaczy.]"""
BEZ_ZAMIANY = "[Program: rozmowa na razie się nie zmienia, bo użytkownik coś powiedział. Pracuj dalej.]"
WSTEP = """[Program: to dalszy ciąg tej samej sesji w nowej, krótszej rozmowie. Twoja notatka z poprzedniej, na czym stanęło:
{notatka}
Nowego polecenia jeszcze nie ma. Odpisz samo OK.]"""


def dluga(tokeny: int, podstawa: int) -> bool: return tokeny > max(DLUGA, podstawa + DLUGA_O)
def za_dluga_w_pracy(tokeny: int, podstawa: int) -> bool: return tokeny > max(W_PRACY, podstawa + W_PRACY_O)
def srednia(tokeny: int, podstawa: int) -> bool: return tokeny > max(SREDNIA, podstawa + SREDNIA_O)


def pora(tokeny: int, cisza: float, od_modelu: float, podstawa: int = 0, pamieta: float = 300) -> bool:
    """cisza: od ilu sekund nic się nie dzieje. od_modelu: od ilu nikt o nic nie pytał tej rozmowy. podstawa: ile miała, gdy się zaczynała.
    pamieta: ile sekund silnik trzyma ją w pamięci podręcznej; potem trzeba by ją wysłać od nowa."""
    dzwonek = pamieta - max(60, pamieta / 12)
    return cisza >= CHWILA_S and od_modelu < pamieta - ZAPAS_S and (dluga(tokeny, podstawa) or srednia(tokeny, podstawa) and od_modelu >= dzwonek)


def zapomniana(m, od_modelu: float) -> bool:
    """Silnik już jej nie pamięta, a jest od świeżej wyraźnie dłuższa: taniej i szybciej zacząć od streszczenia."""
    return srednia(m.tokeny, m.podstawa) and od_modelu > m.pamieta_s - ZAPAS_S


def cisza(s) -> float:
    """Od ilu sekund nikt nic nie mówi i nic się nie dzieje."""
    return 0 if ktos_czeka(s) else time.time() - max(s.mowi_do, s.rozmowa_kiedy, s.dialog[-1][0] if s.dialog else 0)


def ktos_czeka(s) -> bool:
    return s.zadanie is not None or s.proba is not None or time.time() < s.mowi_do


class Ciaglosc:
    def __init__(self, sowa):
        self.sowa, self.nie_wczesniej = sowa, 0.0

    def przenies(self) -> bool:
        """Zamienia rozmowę na krótszą, jeśli to dobra chwila. Zwraca, czy zamieniła."""
        s, m = self.sowa, self.sowa.mozg
        if m.swieza or time.time() < self.nie_wczesniej or not pora(m.tokeny, cisza(s), time.time() - s.rozmowa_kiedy, m.podstawa, m.pamieta_s):
            return False
        t, dluga, przerwane = time.time(), m.tokeny, []

        def dosc() -> bool:
            if ktos_czeka(s):
                przerwane.append(True)
            return bool(przerwane)

        notatka, tura = m.zapytaj(PROSBA, dosc)
        klient = None
        if notatka:
            poczatek = [{"type": "text", "text": b["text"]} for b in s.pamiec.bloki()] + [{"type": "text", "text": WSTEP.format(notatka=notatka)}]
            klient, tokeny = m.obok(poczatek)
        if klient is None:
            self.nie_wczesniej = 0.0 if przerwane else time.time() + PO_NIEPOWODZENIU_S
            return False
        if not m.zamien(klient, tokeny, tura):
            return False
        if s.dosw:
            s.dosw.zacznij()
        s.wyslany_ekran, s.rozmowa_kiedy = None, time.time()
        s.auto_wie = False   # nowa nie słyszała jeszcze o trybie auto: dowie się przy pierwszym zdaniu
        print(f"  (rozmowa miała {dluga} tokenów, przeszłam w ciszy do nowej, {tokeny}; {time.time() - t:.1f} s)")
        return True

    def w_tle(self, koniec):
        while not koniec.wait(1):
            try:
                self.przenies()
            except Exception as b:  # noqa: BLE001  (to dodatek: bez niego rozmowa skróci się po staremu)
                self.nie_wczesniej = time.time() + PO_NIEPOWODZENIU_S
                print(f"  (ciągłość rozmowy: {b!r})")
