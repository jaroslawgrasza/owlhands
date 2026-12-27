"""Słowo „pytaj” przy akcji: model widzi, że klik płaci, podpisuje, publikuje albo kasuje na dobre, a z samej nazwy przycisku („Biorę tę ofertę”) program tego
nie wie. Może tylko dołożyć pytanie, nigdy go zdjąć."""
import time
from types import SimpleNamespace

import przebieg
from przebieg import el, linie, s, sowa2, sprawdz, zadanie
from udawany_ekran import Ekran

import doswiadczenie  # noqa: E402,F401
import odruch  # noqa: E402
import ryzyko  # noqa: E402

print("--- zapis")
for linia, nazwa, dane in (
    ("klik „Załóż lokatę” pytaj", "klik_nazwa", {"typ": "left_click", "nazwa": "Załóż lokatę", "pytaj": True}),
    ("klik „Dalej” albo „Next” przy „Bilet” pytaj", "klik_nazwa", {"typ": "left_click", "nazwa": "Dalej", "albo": ["Next"], "przy": "Bilet", "pytaj": True}),
    ("dwuklik „Umowa” pytaj", "klik_nazwa", {"typ": "double_click", "nazwa": "Umowa", "pytaj": True}),
    ("klik 400 48 pytaj", "left_click", {"x": 400, "y": 48, "pytaj": True}),
    ("klik „Zapłać później” Pytaj.", "klik_nazwa", {"typ": "left_click", "nazwa": "Zapłać później", "pytaj": True}),
    ("wyłącz „Synchronizacja” pytaj", "przelacz", {"nazwa": "Synchronizacja", "ma": False, "pytaj": True}),
    ("skrót Return pytaj", "key", {"text": "Return", "pytaj": True}),
    ("pisz Zawsze pytaj", "type", {"text": "Zawsze pytaj"}),
    ("wpisz „Pliki” = zawsze pytaj", "wpisz", {"nazwa": "Pliki", "tekst": "zawsze pytaj"}),
    ("menu Pobieranie > Zawsze pytaj", "menu", {"sciezka": ["Pobieranie", "Zawsze pytaj"]}),
    ("klik „Zawsze pytaj”", "klik_nazwa", {"typ": "left_click", "nazwa": "Zawsze pytaj"}),
    ("= Ustawione, żeby zawsze pytaj", "zakoncz", {"odpowiedz": "Ustawione, żeby zawsze pytaj"}),
):
    sprawdz(linie.rozbierz(linia), (nazwa, dane), f"„{linia}”")
for linia in ("klik „Załóż lokatę” pytaj", "klik „Dalej” przy „Bilet” pytaj", "klik 400 48 pytaj", "skrót Return pytaj", "wyłącz „Synchronizacja” pytaj", "klik „Dalej”"):
    sprawdz(linie.zapisz(*linie.rozbierz(linia)) if linie.rozbierz(linia) else None, linia, f"zapisana droga pamięta: {linia}")
sprawdz("pytaj" in linie.OPIS_NAZW, True, "model wie, że może tak napisać")


def pytania(): return [d["tekst"].replace("\xa0", " ") for n, d in s.ekran if n == "pyta"]


def odpowiada(tekst):
    def w_trakcie(z):
        przebieg.atrapa.czekaj(lambda: pytania() or z.gotowe.is_set(), 5)
        if pytania():
            zadanie.przed = list(ekran.dziennik)
            s.ucho.put(("tekst", tekst, time.time() + 1.5, 0.3, 0.0))
    return w_trakcie


def proba(polecenie, linia, odpowiedz="Tak, potwierdzam.", nazwa="Biorę tę ofertę", wyslac=False):
    """(pytania, czy coś kliknięto przed odpowiedzią, co zrobiły ręce)"""
    global ekran
    ekran = Ekran(el(nazwa, x=100, y=100), el("Oprocentowanie 5%", "AXStaticText", x=100, y=200), el("Kwota", "AXTextField", x=100, y=300), aplikacja="Bank")
    s.ekran[:] = []
    s.zgody.wyslac, s.zgody.odp, zadanie.przed = wyslac, {}, []
    zadanie(polecenie, ekran, linia, "= Zrobione.", "= Zrobione.", w_trakcie=odpowiada(odpowiedz))
    return pytania(), zadanie.przed, [d for d in ekran.dziennik if d[0] != "przesun"]


print("--- pytanie")
p, przed, rece = proba("Wybierz tę lepszą ofertę.", "klik „Biorę tę ofertę” pytaj")
sprawdz((p, przed, len(rece)), (["Kliknąć „Biorę tę ofertę”?"], [], 1), "oznaczony klik najpierw pyta, a po zgodzie rusza", (p, przed, rece))
p, przed, rece = proba("Wybierz tę lepszą ofertę.", "klik „Biorę tę ofertę” pytaj", "Nie.")
sprawdz((len(p), rece), (1, []), "po „nie” niczego nie klika", (p, rece))
p, _, rece = proba("Wybierz tę lepszą ofertę.", "klik „Biorę tę ofertę”")
sprawdz((p, len(rece)), ([], 1), "bez znaku nic się nie zmienia", (p, rece))
p, przed, rece = proba("Wybierz tę lepszą ofertę.", "klik 140 112 pytaj")
sprawdz((len(p), przed, len(rece)), (1, [], 1), "tak samo przy kliknięciu w punkt", (p, przed, rece))
p, przed, rece = proba("Wybierz tę lepszą ofertę.", "skrót Return pytaj")
sprawdz((len(p), przed, len(rece)), (1, [], 1), "i przy Enterze", (p, przed, rece))
p, _, rece = proba("Wybierz tę lepszą ofertę.", "klik „Kwota” pytaj", nazwa="Dalej")
sprawdz((p, len(rece)), ([], 1), "klik w pole tylko stawia w nim kursor, więc znak nic tu nie znaczy", (p, rece))

print("--- wysłanie, które użytkownik wprost kazał")
p, _, rece = proba("Napisz Ani, że będę później, i wyślij.", "klik „Wyślij”", nazwa="Wyślij", wyslac=True)
sprawdz((p, len(rece)), ([], 1), "„wyślij” padło wprost: bez znaku nie ma pytania", (p, rece))
p, _, rece = proba("Wyślij wujkowi dwa koła.", "klik „Wyślij” pytaj", nazwa="Wyślij", wyslac=True)
sprawdz((len(p), len(rece)), (1, 1), "a znak pyta także wtedy: model widzi, że to „Wyślij” posyła pieniądze", (p, rece))
p, _, rece = proba("Napisz Ani, że będę później.", "klik „Wyślij” pytaj", nazwa="Wyślij")
sprawdz((len(p), len(rece)), (1, 1), "nie padło: pyta", (p, rece))
p, _, rece = proba("Napisz Ani, że będę później, i wyślij.", "klik „Udostępnij wszystkim” pytaj", nazwa="Udostępnij wszystkim", wyslac=True)
sprawdz((len(p), len(rece)), (1, 1), "a „Udostępnij wszystkim” to nie to samo co wysłanie Ani", (p, rece))

print("--- bez modelu")
kroki = [linie.rozbierz("otwórz Safari"), linie.rozbierz("klik „Moja oferta” pytaj")]
sprawdz((odruch.lagodne(kroki), odruch.lagodne([kroki[0], linie.rozbierz("klik „Moja oferta”")])), (False, True), "droga z takim krokiem nigdy nie rusza odruchem")
z = SimpleNamespace(podejscie=SimpleNamespace(pelne=False, wolno=SimpleNamespace(is_set=lambda: False), pewna=True, wczesniej=[], slyszane="Otwórz ofertę"), pewne=True, stop=SimpleNamespace(is_set=lambda: False))
s.drzewo = Ekran(el("Oferty", "AXTextField", x=100, y=100))
sprawdz([s.moze_teraz(z, *linie.rozbierz(k)) for k in ("klik „Oferty”", "klik „Oferty” pytaj")], [True, False], "ani w trakcie mówienia")

print("--- agent w przeglądarce")
sprawdz([ryzyko.wazny_klik(o) for o in ("Biorę tę ofertę", "WAŻNE: Biorę tę ofertę", "ważne: przycisk Dalej", "Ważne informacje")], [False, True, True, False], "opis zaczęty od „WAŻNE:” pyta")

print("\nBŁĘDY:", przebieg.BLEDY or "brak")
przebieg.os._exit(bool(przebieg.BLEDY))
