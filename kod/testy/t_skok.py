"""Skok: kiedy wolno wykonać akcję zaplanowaną, zanim zdanie się skończyło."""
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from skok import Podejscie, warto  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


# model znał całe zdanie
p = Podejscie("Odpal Spotify", pelne=True)
sprawdz(p.pasuje("Odpal Spotify.", koniec=True), True, "to samo zdanie, inna kropka")
sprawdz(p.pasuje("odpal spotify proszę", koniec=True), True, "samo „proszę” na końcu niczego nie zmienia")
sprawdz(p.pasuje("Odpal Spotify i puść coś", koniec=True), False, "doszedł dalszy ciąg")
sprawdz(p.pasuje("Nie odpalaj Spotify", koniec=True), False, "inne zdanie")
sprawdz(p.pasuje("Odpal Safari", koniec=True), False, "poprawione słowo")

# model słyszał początek i zgadł koniec
p = Podejscie("Dobra, zamknij ten", pelne=False)
sprawdz(p.pasuje("Dobra, zamknij ten film", koniec=False), True, "zanim zgadnie, dalszy ciąg niczemu nie przeczy")
sprawdz(p.pasuje("Dobra, zamknij ten film", koniec=True), False, "koniec zdania, a zgadnięcia jeszcze nie ma: zaczynamy od nowa")
p.zgadl("Dobra, zamknij ten film.")
sprawdz(p.pasuje("Dobra, zamknij ten film", koniec=True), True, "zgadnięte słowo w słowo")
sprawdz(p.pasuje("Dobra, zamknij ten film i otwórz nowy", koniec=False), False, "zdanie poszło dalej niż zgadnięte")
sprawdz(p.pasuje("Dobra, zamknij to", koniec=False), False, "rozpoznawanie zmieniło słyszany początek")
p2 = Podejscie("Zmień model na Son", pelne=False)
sprawdz(p2.pasuje("Zmień model na Sonnet", koniec=False), True, "słowo ucięte w połowie to nie zmiana zdania")
p2.zgadl("Zmień model na Sonnet 5.6")
sprawdz(p2.pasuje("Zmień model na Sonn", koniec=False), True, "zgadnięte dłuższe od tego, co na razie słychać")

# gwiazdka: akcja słuszna bez względu na koniec
p = Podejscie("I wyszukaj jakąś fajną piosenkę i ją", pelne=False)
p.zgadl("I wyszukaj jakąś fajną piosenkę i ją odpal *")
sprawdz(p.pasuje("I wyszukaj jakąś fajną piosenkę i ją włącz", koniec=True), True, "gwiazdka: inny koniec, ta sama pierwsza akcja")
sprawdz(p.pasuje("I wyszukaj jakiś film i go włącz", koniec=True), False, "gwiazdka nie ratuje zmienionego początku")
sprawdz(p.pasuje("I wyszukaj jakąś fajną piosenkę i ją zapisz, albo nie, zostaw", koniec=True), False, "gwiazdka nie działa, gdy zdanie się odwraca")
p = Podejscie("Wyślij to do", pelne=False)
p.zgadl("Wyślij to do Ani *")
sprawdz(p.pasuje("Wyślij to do Marka", koniec=True), False, "wysyłanie i usuwanie nigdy na gwiazdkę")
p.zgadl("Wyślij to do Marka")
sprawdz(p.pasuje("Wyślij to do Marka", koniec=True), True, "ale zgadnięte słowo w słowo jest w porządku")

# czekanie narzędzia
p = Podejscie("Odpal", pelne=False)
stop = threading.Event()
threading.Timer(0.15, p.zwolnij).start()
t = time.time()
sprawdz((p.czekaj(stop), 0.1 < time.time() - t < 0.35), (True, True), "narzędzie rusza, gdy zdanie się skończy")
p = Podejscie("Odpal", pelne=False)
threading.Timer(0.15, stop.set).start()
sprawdz(p.czekaj(stop), False, "zatrzymane podejście niczego nie robi")
stop = threading.Event()
sprawdz(Podejscie("x", pelne=True).czekaj(stop, limit_s=0.1), False, "zdanie bez końca: po limicie też nic nie robi")

# kiedy w ogóle zaczynać
for tekst, pelne, ma in [("Odpal", False, False), ("Odpal Spotify", False, False), ("Zmień model na", False, True), ("Odpal Spotify", True, True),
                         ("Zamknij", True, True), ("Napisz do", True, False), ("Yyy, no", False, False), ("stop", True, False), ("Tak.", True, False),
                         # sam rozkaz bez dopełnienia: Opus zgadywałby na próżno, a reszta zdania już pada
                         ("Otwórz.", True, False), ("Dobra, napisz.", True, False), ("Pokaż mi", True, False), ("Zrób", True, False), ("Yyy, wejdź", True, False), ("Chciałbym", True, False),
                         ("Dalej.", True, True), ("Zapisz.", True, True), ("Cofnij.", True, True), ("Wysyłaj.", True, True), ("Zrób to jeszcze raz.", True, True), ("Ustaw głośniej.", True, True), ("Pokaż mi to.", True, True)]:
    sprawdz(warto(tekst, pelne), ma, f"zaczynać przy „{tekst}”{' (pełne)' if pelne else ''}?")
print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
