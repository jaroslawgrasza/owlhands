"""Praca po nazwach: rozbiór linii, wybór elementu, czekanie na niego i działanie. Drzewo i ręce są tu podstawione."""
import os
import sys
import time
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import linie  # noqa: E402
import nazwy  # noqa: E402
from drzewo import Element, Widok  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


# ---- rozbiór linii ----
r = linie.rozbierz
for linia, ma in [
    ("klik „Wyślij”", ("klik_nazwa", {"typ": "left_click", "nazwa": "Wyślij"})),
    ("prawy „Raport listopad.pdf”", ("klik_nazwa", {"typ": "right_click", "nazwa": "Raport listopad.pdf"})),
    ("dwuklik „Dokumenty”", ("klik_nazwa", {"typ": "double_click", "nazwa": "Dokumenty"})),
    ("zaznacz „Tytuł”", ("klik_nazwa", {"typ": "triple_click", "nazwa": "Tytuł"})),
    ("klik „Usuń” przy „Faktura 12”", ("klik_nazwa", {"typ": "left_click", "nazwa": "Usuń", "przy": "Faktura 12"})),
    ("klik „Otwórz” cmd", ("klik_nazwa", {"typ": "left_click", "nazwa": "Otwórz", "text": "cmd"})),
    ("klik „Nowa „ważna” karta”", ("klik_nazwa", {"typ": "left_click", "nazwa": "Nowa „ważna” karta"})),
    ('klik "Zapisz"', ("klik_nazwa", {"typ": "left_click", "nazwa": "Zapisz"})),
    ("wpisz „Imię” = Jan Nowak", ("wpisz", {"nazwa": "Imię", "tekst": "Jan Nowak"})),
    ("wpisz „Kwota” przy „Czynsz” = 120", ("wpisz", {"nazwa": "Kwota", "przy": "Czynsz", "tekst": "120"})),
    ("wpisz „Treść” = Ala\\nma kota = tak", ("wpisz", {"nazwa": "Treść", "tekst": "Ala\nma kota = tak"})),
    ("włącz „Bluetooth”", ("przelacz", {"nazwa": "Bluetooth", "ma": True})),
    ("wyłącz „Wi-Fi” przy „Dom”", ("przelacz", {"nazwa": "Wi-Fi", "przy": "Dom", "ma": False})),
    ("menu Plik > Eksportuj jako PDF…", ("menu", {"sciezka": ["Plik", "Eksportuj jako PDF…"]})),
    ("menu Format > Czcionka > Pogrubienie", ("menu", {"sciezka": ["Format", "Czcionka", "Pogrubienie"]})),
    ("sprawdź „Wysłano”", ("sprawdz", {"nazwa": "Wysłano"})),
    ("sprawdź „Sprzedane” przy „Rower”", ("sprawdz", {"nazwa": "Sprzedane", "przy": "Rower"})),
    ("klik „Zapisz” albo „OK”", ("klik_nazwa", {"typ": "left_click", "nazwa": "Zapisz", "albo": ["OK"]})),
    ("prawy „Edytuj” albo „Zmień” lub „Edit” przy „Faktura 12” cmd", ("klik_nazwa", {"typ": "right_click", "nazwa": "Edytuj", "albo": ["Zmień", "Edit"], "przy": "Faktura 12", "text": "cmd"})),
    ("wpisz „Szukaj” albo „Search” = koty albo psy", ("wpisz", {"nazwa": "Szukaj", "albo": ["Search"], "tekst": "koty albo psy"})),
    ("wyłącz „Tryb ciemny” albo „Dark Mode” przy „Wygląd”", ("przelacz", {"nazwa": "Tryb ciemny", "albo": ["Dark Mode"], "przy": "Wygląd", "ma": False})),
    ("sprawdź „Zapisano” albo „Saved”", ("sprawdz", {"nazwa": "Zapisano", "albo": ["Saved"]})),
    ("menu Plik > Nowy albo File > New", ("menu", {"sciezka": ["Plik", "Nowy albo File", "New"], "albo": [["Plik", "Nowy"], ["File", "New"]]})),
    ("menu Plik > Nowy albo Otwórz", ("menu", {"sciezka": ["Plik", "Nowy albo Otwórz"], "albo": [["Plik", "Nowy"], ["Plik", "Otwórz"]]})),
    ("klik „A” albo „B” albo „C” albo „D” albo „E” albo „F” albo „G” albo „H”", ("klik_nazwa", {"typ": "left_click", "nazwa": "A", "albo": list("BCDEFGH")})),
    ("klik „Teraz albo nigdy”", ("klik_nazwa", {"typ": "left_click", "nazwa": "Teraz albo nigdy"})),
    ("klik „Zapisz” albo OK", None),
    ("umiem 12", ("umiem", {"numer": 12, "wartosci": []})),
    ("umiem 3 | Anna Kowalska | będę o 18", ("umiem", {"numer": 3, "wartosci": ["Anna Kowalska", "będę o 18"]})),
    ("zapamiętaj Claude zawsze po lewej", ("zapamietaj", {"tekst": "Claude zawsze po lewej"})),
    ("zapomnij 7", ("zapomnij", {"numer": 7})), ("zapomnij drogę 7", ("zapomnij", {"numer": 7, "droga": True})),
    ("dziennik hydraulik wczoraj", ("przypomnij", {"slowa": "hydraulik wczoraj"})), ("pokaż pamięć", ("pokaz_pamiec", {})),
    ("klik 400 48", ("left_click", {"x": 400, "y": 48})), ("zaznacz 1 2", ("triple_click", {"x": 1, "y": 2})),
    ("menu jest po lewej", None), ("Umiem to zrobić", None), ("włącz muzykę", None), ("wpisz hasło", None), ("sprawdź pocztę", None),
]:
    sprawdz(r(linia), ma, f"„{linia}”")

for linia, ma in [("Klik „Wyślij”", True), ("- klik „Wyślij”", True), ("Sprawdź „Wysłano”", True), ("Wpisz „Imię” = Jan", True), ("Umiem 3 | Ania", True), ("Klik „Zapisz” albo „OK”", True), ("Wpisz „Szukaj” albo „Search” = koty", True), ("klik „Zapisz” albo OK", True),
                  ("Kliknij „Wyślij”, żeby skończyć.", False), ("Sprawdź „Wysłano” i daj znać.", False)]:
    sprawdz(linie.nieczytelna(linia), ma, f"nieczytelna „{linia}”?")

for linia in ["klik „Usuń” przy „Faktura 12”", "zaznacz „Tytuł”", "klik „Otwórz” cmd", "klik 400 48 cmd", "wpisz „Treść” = Ala\\nma kota", "wyłącz „Wi-Fi” przy „Dom”", "menu Plik > Zapisz",
              "sprawdź „Wysłano”", "klik „Edytuj” albo „Zmień” albo „Edit” przy „Faktura 12” cmd", "wpisz „Szukaj” albo „Search” = koty", "włącz „Tryb ciemny” albo „Dark Mode”", "sprawdź „Zapisano” albo „Saved”",
              "menu Plik > Nowy albo File > New", "umiem 3 | Anna | tekst", "pisz Ala\\nOla", "skrót Tab x3", "skrót cmd+t", "otwórz Notatki", "okno Safari: lewa_polowa, Claude: prawa_polowa", "przewiń 10 20 dół 5",
              "przeciągnij 1 2 3 4", "czekaj 2", "zbliż 1 2 30 40", "zrzut", "= Zrobione."]:
    sprawdz(linie.zapisz(*r(linia)), linia, f"zapis linii „{linia}” jest odwrotnością rozbioru")

for dluga in ("klik " + " albo ".join(["„Zapisz”"] * 17) + " teraz", "wpisz " + " albo ".join(["„Zapisz”"] * 17) + " tekst"):
    t = time.process_time()
    linie.rozbierz(dluga), linie.nieczytelna(dluga)
    sprawdz(time.process_time() - t < .15, True, f"długa linia nie zawiesza rozbioru ({time.process_time() - t:.3f} s): {dluga[:30]}")

opis = linie.przerob_instrukcje("", ["lewa_polowa"])
sprawdz(all(s in opis for s in ("klik „NAZWA”", "wpisz „POLE”", "menu Plik", "sprawdź „NAPIS”", "włącz „NAZWA”", "klik „Zapisz” albo „OK”")), True, "model zna nowe linie")
linie.PO_NAZWACH = False
sprawdz((r("klik „Wyślij”"), linie.nieczytelna("Klik „Wyślij”"), "sprawdź „NAPIS”" in linie.przerob_instrukcje("", ["lewa_polowa"]), r("klik 1 2")), (None, False, False, ("left_click", {"x": 1, "y": 2})), "wyłącznik SOWA_NAZWY=0")
linie.PO_NAZWACH = True

# ---- porównywanie nazw ----
o = lambda a, b: round(nazwy.ocena(nazwy.norm(a), nazwy.norm(b)), 2)  # noqa: E731
sprawdz((o("Wyślij", "wyślij"), o("Zapisz jako…", "Zapisz jako"), o("Nazwa:", "nazwa"), o("Ł. Żak", "l. zak")), (1, 1, 1, 1), "wielkość liter, ogonki, wielokropek i dwukropek nie grają roli")
sprawdz((o("Anna Kowalska, online", "Anna Kowalska"), o("Rozmowa: Anna Kowalska", "Anna Kowalska")), (.92, .86), "nazwa na początku i w środku dłuższej")
sprawdz((o("Annabelle", "Anna"), o("Usuń", "Dodaj"), o("", "x"), o("x", "")), (0, 0, 0, 0), "kawałek słowa to nie nazwa")
sprawdz(.7 < o("Ustawienia ogólne", "Ustawienia ogolna") < .9, True, "literówka daje słabszą ocenę")
sprawdz((o("Faktura 11", "Faktura 12"), o("Nie zezwalaj", "Zezwalaj"), o("Don’t Allow", "Allow"), o("Zapisz bez zmian", "Zapisz")), (0, 0, 0, .92), "inny numer i zaprzeczenie to nie ta nazwa")
sprawdz((o("👍", "👍"), o("+", "+"), o("👍", "👎")), (1, 1, 0), "nazwa z samych znaków")
sprawdz((o("Raport końcowy.pdf", "Raport końcowy"), o("Raport końcowy.pdf", "Raport"), o("Raport 11.pdf", "Raport 12"), o("Raport końcowy", "Raport końcowy.pdf") < nazwy.PEWNA), (.95, .92, 0, True), "plik bez rozszerzenia w poleceniu to ten sam plik, na odwrót już nie")


def el(nazwa, rola="AXButton", x=100, y=100, w=80, h=24, **k):
    return Element(nazwa, rola, (x, y, w, h), **k)


def wyb(lista, *a, **k):
    w = nazwy.wybierz(lista, *a, **k)
    return (w.element.nazwa, w.element.rola, w.element.ramka[:2]) if w.element else w.powod


# ---- wybór ----
sprawdz(wyb([el("Wyślij", "AXStaticText", y=300), el("Wyślij")], "Wyślij"), ("Wyślij", "AXButton", (100, 100)), "przycisk wygrywa z takim samym napisem")
sprawdz(wyb([el("Kowalska", "AXStaticText", y=300), el("Kowalska - opcje")], "Kowalska"), ("Kowalska", "AXStaticText", (100, 300)), "dokładny napis wygrywa z podobnym przyciskiem")
sprawdz(wyb([el("Zapisz"), el("Zapisz", warstwa=2, y=400)], "Zapisz"), ("Zapisz", "AXButton", (100, 400)), "okienko jest nad oknem")
rodzic = el("Wyślij")
sprawdz(wyb([rodzic, el("Wyślij", "AXStaticText", x=110, w=40, rodzic=rodzic)], "Wyślij"), ("Wyślij", "AXButton", (100, 100)), "napis w przycisku to ten sam element")
sprawdz(wyb([el("Usuń", y=100), el("Usuń", y=140)], "Usuń").startswith("„Usuń” jest tu 2 razy"), True, "dwa takie same: pytanie, przy czym")
wiersze = [el("Faktura 11", "AXStaticText", x=20, y=100, sciezka=(0, 1, 0)), el("Usuń", x=400, y=100, sciezka=(0, 1, 1)),
           el("Faktura 12", "AXStaticText", x=20, y=140, sciezka=(0, 2, 0)), el("Usuń", x=400, y=140, sciezka=(0, 2, 1))]
sprawdz(wyb(wiersze, "Usuń", przy="Faktura 12"), ("Usuń", "AXButton", (400, 140)), "przy: ten sam wiersz")
karty = [el("Rower", "AXStaticText", x=20, y=100, sciezka=(0, 0, 0)), el("Kup", x=20, y=300, sciezka=(0, 0, 9)), el("Kup", x=260, y=110, sciezka=(0, 1, 9)), el("Rolki", "AXStaticText", x=260, y=90, sciezka=(0, 1, 0))]
sprawdz(wyb(karty, "Kup", przy="Rower"), ("Kup", "AXButton", (20, 300)), "przy: ta sama karta, choć inny przycisk jest bliżej")
sprawdz("przy „Faktura 11”" in wyb(wiersze, "Usuń") and "przy „Faktura 12”" in wyb(wiersze, "Usuń"), True, "podpowiedź mówi, przy czym stoją")
sprawdz("Nie widać „Faktura 99”" in wyb(wiersze, "Usuń", przy="Faktura 99"), True, "nieznany napis przy")
sprawdz(wyb([el("", "AXTextField", inne=("Szukaj w poczcie", "Szukaj"))], "Szukaj", role=nazwy.POLA), ("", "AXTextField", (100, 100)), "pole znane po podpowiedzi albo etykiecie")
sprawdz(wyb([el("Wygląd", "AXStaticText", x=20, y=100, w=60, sciezka=(0, 1)), el("", "AXPopUpButton", x=300, y=98, wartosc="Jasny", sciezka=(0, 2))], "Wygląd"), ("", "AXPopUpButton", (300, 98)), "napis przy liście rozwijanej prowadzi do listy")
sprawdz(wyb([el("Kup mleko", "AXStaticText", x=60, y=100, w=60, w_wierszu=True, sciezka=(0, 1)), el("", "AXCheckBox", x=300, y=98, w=16, h=16, sciezka=(0, 2))], "Kup mleko"), ("Kup mleko", "AXStaticText", (60, 100)), "w wierszu listy klikamy wiersz, a nie pole obok")
sprawdz(wyb([el("Imię", "AXStaticText", x=20, y=100, w=60, sciezka=(0, 1)), el("Zapisz", x=300, y=98, sciezka=(0, 2))], "Imię"), ("Imię", "AXStaticText", (20, 100)), "zwykły przycisk obok napisu to nie jego kontrolka")
sprawdz(wyb([el("Jasny", "AXPopUpButton", wartosc="Jasny")], "Ciemny"), "Nie ma „Ciemny” na ekranie.", "nie ma, to nie ma")
sprawdz(nazwy.wybierz([el("Ustawienia ogólne")], "Ustawienia ogolna").pewne, False, "podobna nazwa nie jest pewna od razu")
sprawdz(wyb([el("Usuń", aktywny=False)], "Usuń"), "„Usuń” jest teraz nieaktywne.", "wyszarzony przycisk")
sprawdz(wyb([el("Usuń", aktywny=False), el("Usuń", y=300)], "Usuń"), ("Usuń", "AXButton", (100, 300)), "z dwóch wygrywa ten, który działa")
sprawdz(wyb([el("Anna Kowalczyk")], "Anna Kowalska"), "Nie ma „Anna Kowalska” na ekranie.", "podobne nazwisko to inna osoba")
sprawdz(wyb([el("notatki", "AXStaticText", w_wierszu=True)], "notatka"), "Nie ma „notatka” na ekranie.", "podobny plik na liście to inny plik")
kom = wyb([el("Anna Kowalska"), el("Anna Kowalczyk", y=200)], "Anna")
sprawdz((kom.startswith("„Anna” pasuje tu do 2 rzeczy"), "„Anna Kowalska”" in kom, "„Anna Kowalczyk”" in kom), (True, True, True), "skrót pasujący do dwóch osób: pytanie, o którą chodzi")
sprawdz(wyb([el("Wyślij wiadomość"), el("Gdy skończysz, kliknij Wyślij i poczekaj na potwierdzenie, które przyjdzie za chwilę na podany adres.", "AXStaticText", y=300)], "Wyślij"),
        ("Wyślij wiadomość", "AXButton", (100, 100)), "zdanie, w którym pada ta nazwa, nie przeszkadza")
dwa = [el("Faktura 11", "AXStaticText", x=20, y=100, sciezka=(0, 1, 0), w_wierszu=(0, 1)), el("Usuń", x=400, y=100, sciezka=(0, 1, 1), w_wierszu=(0, 1)), el("Faktura 12", "AXStaticText", x=20, y=124, sciezka=(0, 2, 0), w_wierszu=(0, 2))]
sprawdz(wyb(dwa, "Usuń", przy="Faktura 12"), "„Usuń” nie stoi przy „Faktura 12”.", "przycisk z sąsiedniego wiersza to nie ten")
sprawdz(wyb([el("Anna", "AXStaticText", x=20, y=100, sciezka=(0, 1)), el("Usuń", x=900, y=700, sciezka=(5, 1, 2))], "Usuń", przy="Anna"), "„Usuń” nie stoi przy „Anna”.", "daleki przycisk też nie")
sprawdz(wyb([el("Imię", "AXStaticText", x=20, y=100, w=60, sciezka=(0, 1)), el("", "AXTextField", x=20, y=126, w=200, sciezka=(0, 2)), el("Nazwisko", "AXStaticText", x=20, y=160, w=60, sciezka=(0, 3)), el("", "AXTextField", x=20, y=186, w=200, sciezka=(0, 4))], "Imię", role=nazwy.POLA),
        ("", "AXTextField", (20, 126)), "etykieta nad polem")
sprawdz(wyb([el("Opis", "AXStaticText", x=20, y=100, w=60), el("Kwota", "AXStaticText", x=200, y=100, w=60), el("", "AXTextField", x=280, y=98)], "Opis", role=nazwy.POLA), "Nie ma pola „Opis” na ekranie.", "pole stojące przy innej etykiecie to nie to pole")
sprawdz(wyb([el("", "AXCheckBox", x=20, y=100, w=16, h=16), el("Pamiętaj mnie", "AXStaticText", x=44, y=98)], "Pamiętaj mnie", role=nazwy.PRZELACZNIKI), ("", "AXCheckBox", (20, 100)), "kratka po lewej stronie napisu")
sprawdz(wyb([el("Kup mleko", "AXStaticText", x=60, y=100, w=60, w_wierszu=(0, 1), sciezka=(0, 1, 1)), el("", "AXCheckBox", x=30, y=98, w=16, h=16, w_wierszu=(0, 1), sciezka=(0, 1, 0))], "Kup mleko", role=nazwy.PRZELACZNIKI),
        ("", "AXCheckBox", (30, 98)), "w wierszu listy też, gdy chodzi o kratkę")

# ---- czekanie ----


class Drzewo:
    """Ekran w czasie: lista (od której sekundy, elementy). Reszta drzewa osobno."""

    def __init__(self, *klatki, poza=(), inne=(), obraz=(), laduje=lambda t: False):
        self.start, self.klatki, self.poza, self.pozostale, self.obrazu, self.laduje = time.time(), klatki, list(poza), list(inne), list(obraz), laduje
        self.nacisniete, self.pokazane, self.wartosci, self.odczyty = [], [], {}, 0
        self.po_nacisnieciu = None

    def przod(self):
        self.odczyty += 1
        t = time.time() - self.start
        lista = next((l for od, l in reversed(self.klatki) if t >= od), [])
        return Widok(list(lista), laduje=self.laduje(t), aplikacja="Próbna", pid=1)

    def poza_widokiem(self, w): return self.poza
    def inne_programy(self, w): return self.pozostale
    def z_obrazu(self, w, nazwa): return self.obrazu
    def ramka(self, e): return e.ramka
    def ten_sam(self, e): return True
    def trafiony(self, e, x, y): return True
    def wartosc(self, e): return self.wartosci.get(e.nazwa, e.wartosc)

    def nacisnij(self, e):
        self.nacisniete.append(e.nazwa)
        if self.po_nacisnieciu:
            self.po_nacisnieciu()
        return True

    def pokaz(self, e):
        self.pokazane.append(e.nazwa)
        return True


def szukaj(d, *a, **k):
    t = time.time()
    try:
        e = nazwy.Szukacz(d).szukaj(*a, **k)
        return e.nazwa, round(time.time() - t, 1)
    except nazwy.BrakNazwy as b:
        return str(b), round(time.time() - t, 1)


kom, t = szukaj(Drzewo((0, [el("Zapisz")])), "Zapisz")
sprawdz((kom, t <= .1), ("Zapisz", True), "to, co widać, znajduje od razu")
kom, t = szukaj(Drzewo((0, [el("Zapisz zmiany")])), "Zapisz")
sprawdz((kom, t <= .2), ("Zapisz zmiany", True), "dłuższa nazwa przed pierwszą akcją: od razu, bo w całym oknie nie ma innej")
sprawdz(szukaj(Drzewo((0, [el("Zapisz zmiany")]), poza=[el("Zapisz", widoczny=False)]), "Zapisz")[0], "Zapisz", "dokładna nazwa spoza widoku wygrywa z dłuższą na widoku")
kom, t = szukaj(Drzewo((0, [el("Zapisz zmiany")]), poza=[el("Zapisz plik", widoczny=False, y=3000)]), "Zapisz")
sprawdz(kom.startswith("„Zapisz” pasuje tu do 2 rzeczy"), True, "dwie dłuższe, choć jedna poza widokiem: pytanie, o którą chodzi")
sprawdz(szukaj(Drzewo((0, [el("Hania Kowalska", "AXStaticText")])), "Ania Kowalska")[0], "Nie ma „Ania Kowalska” na ekranie. Podobne: „Hania Kowalska”. Widać teraz: „Hania Kowalska”.", "podobną nazwę podaje, ale jej nie rusza")
sprawdz("jest w innym programie (Mail)" in szukaj(Drzewo((0, [el("Nowy")]), inne=[el("Wyślij", aplikacja="Mail", cudzy=True)]), "Wyślij")[0], True, "przycisk z innego programu: mówi, gdzie jest")
kom, t = szukaj(Drzewo((0, []), (.3, [el("Zapisz")])), "Zapisz")
sprawdz((kom, .3 <= t <= .5), ("Zapisz", True), "czeka, aż okienko się pojawi")
kom, t = szukaj(Drzewo((0, [el("Anuluj"), el("OK")])), "Zapisz")
sprawdz((kom, .6 <= t <= .95), ("Nie ma „Zapisz” na ekranie. Widać teraz: „Anuluj”, „OK”.", True), "gdy ekran stoi, nie czeka do końca i mówi, co widać")
kom, t = szukaj(Drzewo((0, [el("Stara")]), (1.8, [el("Zapisz")]), laduje=lambda t: t < 1.8), "Zapisz")
sprawdz((kom, 1.8 <= t <= 2.1), ("Zapisz", True), "strona się wczytuje: czeka dłużej")
kom, t = szukaj(Drzewo((0, [el("Inne")]), poza=[el("Stopka", widoczny=False)]), "Stopka")
sprawdz((kom, t <= .2), ("Stopka", True), "przed pierwszą akcją szuka też poza widokiem od razu")
d = Drzewo((0, [el("Inne")]), (.3, [el("Zapisz", warstwa=2)]), poza=[el("Zapisz", widoczny=False, y=5000)])
s = nazwy.Szukacz(d)
s.ostatnia_akcja = time.time()
sprawdz(s.szukaj("Zapisz").widoczny, True, "zaraz po akcji czeka na okienko, zamiast brać coś spoza widoku")
sprawdz(szukaj(Drzewo((0, [el("Inne")]), inne=[el("Zezwól", warstwa=-1)]), "Zezwól")[0], "Zezwól", "systemowe okienko innego programu")
sprawdz(szukaj(Drzewo((0, [el("Inne")]), obraz=[el("Start gry", "AXStaticText", podrola="obraz")]), "Start gry")[0], "Start gry", "program bez drzewa: nazwa z obrazu")
kom, t = szukaj(Drzewo((0, [el("Usuń"), el("Usuń", y=200)])), "Usuń")
sprawdz((kom.startswith("„Usuń” jest tu 2 razy"), t < .9), (True, True), "dwa takie same: odpowiedź szybko")
stop = types.SimpleNamespace(is_set=lambda: True, wait=lambda s: True)
try:
    nazwy.Szukacz(Drzewo((0, [])), stop=stop).szukaj("x")
    sprawdz(False, True, "„stop” przerywa szukanie")
except nazwy.Zatrzymane:
    sprawdz(True, True, "„stop” przerywa szukanie")
sprawdz(szukaj(Drzewo((0, [el("Ustawienia ogólne")])), "Ustawienia ogolna")[0], "Ustawienia ogólne", "podobna nazwa po chwili, gdy nic lepszego nie ma")

# ---- dowód ----


def dowod(d, przed, *a, akcja=.1, **k):
    s = nazwy.Szukacz(d)
    s.przed, s.ostatnia_akcja = Widok([x if isinstance(x, Element) else el(x, "AXStaticText", y=900) for x in przed]) if przed is not None else None, akcja
    try:
        return s.sprawdz(*a, **k)
    except nazwy.BrakNazwy:
        return "brak"


sprawdz(dowod(Drzewo((0, []), (.2, [el("Wysłano", "AXStaticText")])), ["Wyślij"], "Wysłano"), True, "nowy napis to dowód")
sprawdz(dowod(Drzewo((0, [el("Wysłano", "AXStaticText")])), ["Wysłano"], "Wysłano"), False, "napis, który był już wcześniej, dowodem nie jest")
sprawdz(dowod(Drzewo((0, [el("", "AXTextArea", wartosc="Będę o 18")])), [], "Będę o 18"), "brak", "tekst, który dalej leży w polu, nie znaczy, że poszedł")
pole_t = el("Wiadomość", "AXTextArea")
sprawdz(dowod(Drzewo((0, [pole_t, el("Będę o 18", "AXStaticText", rodzic=pole_t)])), [], "Będę o 18"), "brak", "napis wewnątrz pola też nie")
sprawdz(dowod(Drzewo((0, [el("Tak", "AXStaticText")])), None, "Tak", akcja=0.0), True, "przed pierwszą akcją wystarcza, że jest")
sprawdz(dowod(Drzewo((0, [el("Tak", "AXStaticText")])), None, "Tak"), False, "po akcji bez wcześniejszego odczytu nie wiadomo, czy nie był już przedtem")
for n in ("Wysłano: 0 z 3", "Wysłano, błąd odbiorcy", "Wysłano częściowo", "Nie wysłano"):
    sprawdz(dowod(Drzewo((0, [el(n, "AXStaticText")])), [], "Wysłano"), "brak", f"„{n}” nie dowodzi „Wysłano”")
sprawdz(dowod(Drzewo((0, [el("Wysłano, dziś", "AXStaticText")])), [], "Wysłano"), True, "dopisek bez liczb i zaprzeczeń nie przeszkadza")
sprawdz(dowod(Drzewo((0, [el("Dostarczono", "AXStaticText")]), (.2, [el("Dostarczono", "AXStaticText"), el("Dostarczono", "AXStaticText", y=300)])), ["Dostarczono"], "Dostarczono"), True, "drugi taki sam napis to też nowość")
sprawdz(dowod(Drzewo((0, [el("Wysłane", "AXStaticText")])), [], "Wysłano"), "brak", "podobny napis to nie dowód")
sprawdz(dowod(Drzewo((0, [el("", "AXStaticText"), el("Wygląd", "AXPopUpButton", wartosc="Ciemny")])), ["Wygląd", "Jasny"], "Ciemny"), True, "nowa wartość listy rozwijanej")
sprzedaz = [el("Rower", "AXStaticText", x=20, y=100, sciezka=(0, 0, 0), w_wierszu=(0, 0)), el("Rolki", "AXStaticText", x=20, y=130, sciezka=(0, 1, 0), w_wierszu=(0, 1)), el("Sprzedane", "AXStaticText", x=300, y=130, sciezka=(0, 1, 1), w_wierszu=(0, 1))]
sprawdz((dowod(Drzewo((0, sprzedaz)), [], "Sprzedane", "Rower"), dowod(Drzewo((0, sprzedaz)), [], "Sprzedane", "Rolki"), dowod(Drzewo((0, sprzedaz)), sprzedaz, "Sprzedane", "Rolki")), ("brak", True, False), "dowód przy właściwej rzeczy")

# ---- czy coś się zmieniło, i co jest listą ----
a, b = [el("A"), el("B", y=200)], [el("A"), el("B", y=200), el("C", y=300)]
sprawdz([nazwy.rozne(Widok(x), Widok(y, niepelny=n)) for x, y, n in ((a, a, False), (a, b, False), (a, b, True), (a, [el("A"), el("X", y=200)], True))], [False, True, False, True], "odczyt urwany w połowie to jeszcze nie zmiana")
sprawdz([nazwy.rozne(Widok(a, fokus=1), Widok(a, fokus=2), fokus=f) for f in (True, False)], [True, False], "przejście kursora liczy się tylko tam, gdzie ma się liczyć")
rozmowy = [el(n, "AXStaticText", x=60, y=100 + 60 * i, w=80 + 9 * i, h=18, sciezka=(0, 1, i, 1, 0)) for i, n in enumerate(("Ania", "Tomek", "Szef"))]
kropka, tytul = el("2", "AXStaticText", x=300, y=100, w=10, sciezka=(0, 1, 0, 2)), el("Rozmowa z Tomkiem", "AXHeading", x=500, y=40, sciezka=(0, 2, 0))
nalezy = nazwy.lista_z(rozmowy[0], Widok([*rozmowy, kropka, tytul]))
sprawdz([bool(nalezy and nalezy(x)) for x in (*rozmowy, kropka, tytul)], [True, True, True, True, False], "lista rozmów na stronie: karty należą do niej razem z licznikami, nagłówek rozmowy nie")
sprawdz([nazwy.lista_z(x, Widok(l)) for x, l in ((rozmowy[0], [rozmowy[0], tytul]), (el("Zapisz"), [el("Zapisz"), el("Anuluj", x=200)]))], [None, None], "pojedyncza rzecz i przyciski obok siebie to nie lista")
pola = [el(f"Pole {i}", "AXTextField", y=100 + 40 * i) for i in range(3)]
sprawdz(nazwy.lista_z(pola[0], Widok(pola)), None, "pola formularza też nie")

# ---- kliknięcie współrzędnymi zamienione na nazwę ----
def w_punkcie(elementy, x, y): return nazwy.nazwij(Widok(elementy), x, y)


zapisz = el("Zapisz", x=100, y=100)
sprawdz(w_punkcie([zapisz, el("Zapisz", "AXStaticText", x=110, y=104, w=40, h=14, rodzic=zapisz)], 130, 110), ("Zapisz", ""), "punkt w przycisku: jego nazwa")
sprawdz(w_punkcie([zapisz], 500, 500), None, "pusty punkt nie ma nazwy")
w1, w2 = el("Faktura 1", "AXStaticText", x=20, y=200, sciezka=(0, 1, 0), w_wierszu=(0, 1)), el("Faktura 2", "AXStaticText", x=20, y=230, sciezka=(0, 2, 0), w_wierszu=(0, 2))
u1, u2 = el("Usuń", x=300, y=200, sciezka=(0, 1, 1), w_wierszu=(0, 1)), el("Usuń", x=300, y=230, sciezka=(0, 2, 1), w_wierszu=(0, 2))
sprawdz(w_punkcie([w1, u1, w2, u2], 320, 240), ("Usuń", "Faktura 2"), "jeden z kilku takich samych: nazwa i to, przy czym stoi")
sprawdz(w_punkcie([el("Usuń", x=300, y=200), el("Usuń", x=300, y=230)], 320, 240), None, "nie do odróżnienia: lepiej nic niż zły przycisk")
sprawdz(w_punkcie([el("Cała strona o wszystkim", "AXGroup", x=0, y=0, w=1200, h=800)], 600, 400), None, "wielka grupa to nie nazwa miejsca")
sprawdz(w_punkcie([el("Imię", "AXStaticText", x=20, y=100, w=50), el("", "AXTextField", x=100, y=100, w=200, inne=("Imię",))], 150, 110), ("Imię", ""), "pole pod nazwą swojej etykiety")


# ---- znana droga: każdy krok w swojej aplikacji i na swojej stronie ----
class Przeskok(Drzewo):
    """Program i strona z przodu zmieniają się w czasie: (od której sekundy, program, strona)."""
    gdzie = ((0, "Próbna", ""),)

    def przod(self, *a):
        w, t = super().przod(), time.time() - self.start
        w.aplikacja, w.strona = next(g[1:] for g in reversed(self.gdzie) if t >= g[0])
        return w

    def program(self): return self.przod().aplikacja


def w_miejscu(miejsce, *gdzie, co="Zapisz", jak="szukaj"):
    d = Przeskok((0, [el("Zapisz")]))
    d.gdzie = gdzie
    sz, t = nazwy.Szukacz(d), time.time()
    sz.miejsce = miejsce
    try:
        wynik = getattr(sz, jak)(co)
    except nazwy.BrakNazwy as b:
        wynik = b
    return getattr(wynik, "nazwa", wynik if wynik is True else str(wynik)), round(time.time() - t, 1)


sprawdz(w_miejscu(("Próbna", ""), (0, "Próbna", "x.pl"))[0], "Zapisz", "strona nieważna: wystarcza aplikacja")
kom, t = w_miejscu(("Safari", "x.pl"), (0, "Notatki", ""), (.3, "Safari", "y.pl"), (.6, "Safari", "x.pl"))
sprawdz((kom, .6 <= t <= 1.2), ("Zapisz", True), f"czeka, aż wejdzie właściwa aplikacja i strona ({t} s)")
kom, t = w_miejscu(("Safari", "x.pl"), (0, "Safari", "y.pl"))
sprawdz(("Safari, x.pl" in kom, "Safari, y.pl" in kom, 3.5 <= t <= 5), (True, True, True), f"inna strona: staje i mówi, gdzie jest ({kom}, {t} s)")
sprawdz("Notatki" in w_miejscu(("Safari", ""), (0, "Notatki", ""), jak="sprawdz")[0], True, "sprawdź też patrzy tylko na swoją aplikację")
sprawdz(w_miejscu(None, (0, "Notatki", ""))[0], "Zapisz", "zwykła linia modelu: miejsce nie ma znaczenia")

# ---- czekanie tylko wtedy, gdy jest na co ----
def po_akcji(d, przed, *co, pisanie="", znana=False, wtedy=None, urwany=False, **k):
    """Szukanie zaraz po akcji. wtedy: ekran, na który patrzył model, jeśli od tamtej pory coś już zrobiliśmy; pisanie: rodzaj pola.
    Zwraca nazwę albo powód, ile to trwało, i szukacza."""
    s = nazwy.Szukacz(d)
    for w in ([wtedy] if wtedy is not None else []) + [przed]:
        s.widok = Widok(list(w), aplikacja="Próbna", pid=1, niepelny=urwany)
        s.zapamietaj()
    s.zrobione(pisanie)
    s.scisle, t = znana, time.time()
    try:
        return s.szukaj(*co, **k).nazwa, time.time() - t, s
    except nazwy.BrakNazwy as b:
        return str(b), time.time() - t, s


stare, anna = el("Notatki"), el("Anna Kowalska", "AXStaticText", y=150)
kom, t, _ = po_akcji(Drzewo((0, [anna, el("Wyślij", y=700)])), [stare], "Ania Kowalska")
sprawdz(("Podobne: „Anna Kowalska”" in kom, .3 <= t <= .55), (True, True), f"zamiast zgadniętej nazwy przyszła podobna: nie ma na co czekać ({t:.2f} s)")
kom, t, _ = po_akcji(Drzewo((0, [anna, el("Nowe")])), [anna], "Ania Kowalska")
sprawdz(("Nie ma" in kom, .65 <= t <= 1.1), (True, True), f"podobna, która była tu już wcześniej, o niczym nie świadczy ({t:.2f} s)")
sprawdz(po_akcji(Drzewo((0, [anna]), poza=[el("Ania Kowalska", "AXStaticText", y=3000, widoczny=False)]), [stare], "Ania Kowalska")[0], "Ania Kowalska", "dokładna jest niżej na liście: podobna na widoku jej nie zastąpi")
napis = el("Nazwa pliku", "AXStaticText")
sprawdz(po_akcji(Drzewo((0, [napis]), (.5, [napis, el("Nazwa plik", "AXTextField", y=300)])), [stare], "Nazwa plik", role=nazwy.POLA)[0], "Nazwa plik", "podobny napis to nie pole: na pole czeka")
kom, t, _ = po_akcji(Drzewo((0, [el("OK")])), [stare], "Zapisz", znana=True)
sprawdz(("Nie ma" in kom, .95 <= t <= 1.4), (True, True), f"nazwa ze znanej drogi była tu już kiedyś: czeka dłużej niż na zgadniętą ({t:.2f} s)")


def pole_(v): return el("Wiadomość", "AXTextField", x=300, y=700, w=400, wartosc=v)


wyslij = el("Wyślij", x=900, y=700)
kom, t, _ = po_akcji(Drzewo((0, [pole_("Cześć"), wyslij])), [pole_(""), wyslij], "Wyślij", pisanie="pole")
sprawdz((kom, t < .15), ("Wyślij", True), f"po pisaniu przycisk, który stoi, gdzie stał, od razu ({t:.2f} s)")
for opis, bylo, jest in (("przesunął się", wyslij, el("Wyślij", x=900, y=724)), ("jest w wierszu listy", el("Wyślij", x=900, y=700, w_wierszu=(1,)), el("Wyślij", x=900, y=700, w_wierszu=(1,))),
                         ("to podpowiedź", el("Wyślij", "AXMenuItem"), el("Wyślij", "AXMenuItem")),
                         ("dopiero się pojawił", stare, wyslij)):
    kom, t, _ = po_akcji(Drzewo((0, [pole_("Cześć"), jest])), [pole_(""), bylo], "Wyślij", pisanie="pole")
    od_, do_ = (.3, .6) if bylo is stare else (.6, .9)   # to, co przyszło po pisaniu, jest jego skutkiem; to, co było wcześniej, mogło zostać po poprzedniej osobie
    sprawdz((kom, od_ <= t <= do_), ("Wyślij", True), f"po pisaniu {opis}: czeka, aż ekran stanie ({t:.2f} s)")
wynik_ = el("Tomek Nowak", "AXStaticText", x=20, y=100, w_wierszu=(0, 0))
for opis, rodzaj, obok, od_razu in (("w polu szukania", "szukanie", [], False), ("w zwykłym polu nad listą", "pole", [wynik_], False), ("w polu na dłuższy tekst, choć obok jest lista", "tekst", [wynik_], True)):
    kom, t, _ = po_akcji(Drzewo((0, [pole_("Cześć"), wyslij, *obok])), [pole_(""), wyslij, *obok], "Wyślij", pisanie=rodzaj)
    sprawdz((kom, t < .2), ("Wyślij", od_razu), f"po pisaniu {opis}: karta obok może się jeszcze przestawić, więc od razu tylko tam, gdzie nic się nie przestawia ({t:.2f} s)")
kom, t, _ = po_akcji(Drzewo((0, [stare, el("OK", y=300)])), [stare], "OK", urwany=True)
sprawdz((kom, t >= .7), ("OK", True), f"odczyt sprzed akcji był urwany, więc nie wiadomo, czy „OK” to jej skutek: czeka na zmianę jak przy starym ({t:.2f} s)")

spi = el("Wyślij", x=900, y=700, aktywny=False)
kom, t, _ = po_akcji(Drzewo((0, [pole_("Cześć"), spi]), (.2, [pole_("Cześć"), wyslij])), [pole_(""), spi], "Wyślij", pisanie="pole")
sprawdz((kom, .15 <= t <= .32), ("Wyślij", True), f"przycisk budzi się dopiero po wpisaniu: rusza, gdy się obudzi ({t:.2f} s)")
kom, t, _ = po_akcji(Drzewo((0, [pole_("Cześć"), spi]), (.85, [pole_("Cześć"), wyslij])), [pole_(""), spi], "Wyślij", pisanie="pole")
sprawdz(kom, "Wyślij", f"jest, tylko śpi: to nie zgadnięta nazwa, więc czeka dłużej ({t:.2f} s)")
kasia = el("Kasia", "AXStaticText", y=200, w_wierszu=(1,))
kom, t, s_ = po_akcji(Drzewo((0, [pole_("Ka"), kasia])), [pole_("")], "Zapisz", pisanie="pole")
t = time.time()
sprawdz((s_.szukaj("Kasia").nazwa, time.time() - t < .15), ("Kasia", True), "ekran stał już przy poprzednim szukaniu: drugi raz tego nie odczekuje")
kom, t, s_ = po_akcji(Drzewo((0, [pole_("Ka"), kasia]), (1.1, [pole_("Ka"), el("Kasia", "AXStaticText", y=260, w_wierszu=(2,))])), [pole_("")], "Zapisz", pisanie="pole")
time.sleep(max(0, 1.15 - t))
t = time.time()
sprawdz((s_.szukaj("Kasia").nazwa, time.time() - t >= .3), ("Kasia", True), "w międzyczasie coś się przestawiło: czeka od nowa")

d = Drzewo((0, [anna]))
s_ = nazwy.Szukacz(d)
sprawdz(s_.odczekane(), False, "przed pierwszą akcją nie wiadomo, czy ekran stoi")
_, _, s_ = po_akcji(d, [stare], "Ania Kowalska")
sprawdz(s_.odczekane(), True, "szukanie widziało skutek i spokój po nim: zrzut nie musi na to czekać")
s_.zrobione()
sprawdz(s_.odczekane(), False, "po następnej akcji trzeba patrzeć od nowa")
_, _, s_ = po_akcji(Drzewo((0, [stare])), [stare], "Zapisz")
sprawdz(s_.odczekane(), False, "akcja niczego nie zmieniła: zrzut czeka po swojemu")
_, _, s_ = po_akcji(d, [stare], "Ania Kowalska")
time.sleep(.4)
sprawdz(s_.odczekane(), False, "dawny odczyt nic już nie mówi")

# ---- kilka możliwych nazw tej samej rzeczy ----
ok, zapisz_ = el("OK", y=300), el("Zapisz", x=300, y=300)


def ktora(d, przed, *co, **k):
    nazwa, t, s = po_akcji(d, przed, *co, **k)
    return nazwa, round(t, 2), s.trafiona


sprawdz(ktora(Drzewo((0, [ok, zapisz_])), [stare], "Zapisz", albo=("OK",))[::2], ("Zapisz", "Zapisz"), "są obie: pierwsza z podanych")
n, t, ktora_ = ktora(Drzewo((0, [ok])), [stare], "Zapisz", albo=("OK",))
sprawdz((n, ktora_, .3 <= t <= .55), ("OK", "OK", True), f"jest tylko zapasowa: bierze ją, gdy ekran stanie ({t} s)")
sprawdz(ktora(Drzewo((0, [ok]), (.2, [ok, zapisz_])), [stare], "Zapisz", albo=("OK",))[0], "Zapisz", "właściwa przychodzi chwilę później: zapasowa jej nie uprzedza")
sprawdz(ktora(Drzewo((0, [ok])), [stare], "Zapisz", role=nazwy.POLA, albo=("OK",))[0].startswith("Nie ma pola „Zapisz” ani „OK”"), True, "przycisk to nie pole, także o zapasowej nazwie")
sprawdz(ktora(Drzewo((0, [ok, el("Zapisz jako…", x=300, y=300)])), [stare], "Zapisz", albo=("OK",))[0], "OK", "dokładna zapasowa wygrywa z dłuższą właściwą")
spi = el("Zapisz", x=300, y=300, aktywny=False)
sprawdz(ktora(Drzewo((0, [ok, spi]), (.5, [ok, zapisz_])), [stare], "Zapisz", albo=("OK",))[0], "Zapisz", "właściwa jeszcze śpi: czeka na nią, a nie klika w zapasową")
n, t, _ = ktora(Drzewo((0, [el("Anuluj")])), [stare], "Zapisz", albo=("OK", "Gotowe"))
sprawdz((n.startswith("Nie ma „Zapisz”, „OK” ani „Gotowe” na ekranie."), .6 <= t <= .95), (True, True), f"nie ma żadnej: powód wymienia wszystkie, a czeka tyle, co na jedną ({t} s)")
n, _, _ = ktora(Drzewo((0, [zapisz_, el("Zapisz", x=300, y=500), ok])), [stare], "Zapisz", albo=("OK",))
sprawdz("„Zapisz” jest tu 2 razy" in n, True, "właściwa jest dwa razy: pyta, zamiast brać zapasową")
n, t, _ = ktora(Drzewo((0, [anna])), [stare], "Ania Kowalska", albo=("Kowalska Ania",))
sprawdz(("Podobne: „Anna Kowalska”" in n, t <= .55), (True, True), "podobna do którejś z nich: też nie ma na co czekać")
nizej = el("Regulamin", y=4000, widoczny=False)
d_ = Drzewo((0, [stare]), poza=[nizej])
licz = []
stare_poza = d_.poza_widokiem
d_.poza_widokiem = lambda w, **k: (licz.append(1), stare_poza(w, **k))[1]
sprawdz((ktora(d_, [stare], "Terms", albo=("Warunki", "Regulamin"))[::2], len(licz)), (("Regulamin", "Regulamin"), 1), "zapasowa poza widokiem: czyta to raz dla wszystkich nazw")
s_ = nazwy.Szukacz(Drzewo((0, [ok])))
t = time.time()
sprawdz((s_.szukaj("Zapisz", albo=("OK",)).nazwa, time.time() - t < .15), ("OK", True), "pierwsza akcja: ekran jest taki, jakim widzi go model, więc od razu")
kom, _, _ = po_akcji(Drzewo((0, [ok])), [ok, stare], "Zapisz", albo=("OK",))
sprawdz(kom.startswith("„OK” jest na ekranie, ale było"), True, f"zapasowa stała tu już przed akcją: że coś się zmieniło, to za mało, okienko może dopiero nadchodzić ({kom[:80]})")
kom, _, _ = po_akcji(Drzewo((0, [ok])), [ok, stare], "Zapisz", albo=("OK",), urwany=True)
sprawdz(kom.startswith("„OK” jest na ekranie, ale"), True, "a po urwanym odczycie nie wiadomo, czy stała")
for opis, wtedy, rodzaj, rola, ma in (("formularz otworzył się po drodze", [stare], "pole", "AXButton", True), ("w polu szukania", [stare], "szukanie", "AXButton", False), ("model widział „OK”, zanim zaczął", [stare, ok], "pole", "AXButton", False),
                                      ("to pozycja listy, a nie przycisk", [stare], "pole", "AXStaticText", False)):
    jest_ = el("OK", rola, y=300, w_wierszu=(0,) if rola == "AXStaticText" else False)
    kom, t, _ = po_akcji(Drzewo((0, [pole_("Cześć"), jest_])), [pole_(""), jest_], "Zapisz", albo=("OK",), pisanie=rodzaj, wtedy=wtedy)
    sprawdz(kom == "OK", ma, f"zapasowa po pisaniu, {opis} ({t:.2f} s)")
for rola, ma in (("AXTextField", True), ("AXButton", False)):
    jest_ = el("Treść", rola, y=300)
    kom, t, _ = po_akcji(Drzewo((0, [anna, jest_])), [stare, jest_], "Wiadomość", albo=("Treść",), wtedy=[stare])
    sprawdz(kom == "Treść", ma, f"zapasowa po kliknięciu, {rola}: pole stoi, zanim klikniemy osobę, a przycisk może należeć do czegoś innego ({t:.2f} s)")
nowe_ok = el("OK", x=500, y=500)
kom, _, _ = po_akcji(Drzewo((0, [stare, zapisz_, nowe_ok])), [stare, zapisz_], "Zapisz", albo=("OK",))
sprawdz(("„Zapisz”" in kom, "„OK”" in kom, "Nie wiadomo, o które chodzi" in kom), (True, True, True), f"pierwsza stoi tu od dawna, a zapasowa dopiero się pojawiła: nie zgaduje ({kom[:140]})")
kom, _, _ = po_akcji(Drzewo((0, [stare, zapisz_]), (.25, [stare, zapisz_, nowe_ok])), [zapisz_], "Zapisz", albo=("OK",))
sprawdz("Nie wiadomo, o które chodzi" in kom, True, "także gdy zapasowa przychodzi chwilę później")
sprawdz(po_akcji(Drzewo((0, [stare, zapisz_])), [zapisz_], "Zapisz", albo=("OK",))[0], "Zapisz", "nic nowego nie przyszło: stara pierwsza jest dobra")
nizej_ = el("Zapisz", x=300, y=3000, widoczny=False)
kom, _, _ = po_akcji(Drzewo((0, [stare, nowe_ok]), poza=[nizej_]), [stare], "Zapisz", albo=("OK",))
sprawdz(("poza widokiem" in kom, "„OK”" in kom), (True, True), f"pierwsza tylko poza widokiem, a zapasowa na wierzchu: nie zgaduje ({kom[:140]})")
kom, t, _ = po_akcji(Drzewo((0, [ok, stare])), [ok, stare], "Zapisz", albo=("OK",))
sprawdz((kom.startswith("„OK” jest na ekranie, ale było"), 1.3 <= t <= 2), (True, True), f"ostatnia akcja niczego nie zmieniła, a „OK” to jeszcze stary ekran: nie klika ({t:.2f} s)")
sprawdz(po_akcji(Drzewo((0, [ok, stare]), (1.1, [ok, stare, zapisz_])), [ok, stare], "Zapisz", albo=("OK",))[0], "Zapisz", "wolne okienko: stare „OK” go nie uprzedza")
ania = el("Ania Kowalska", "AXStaticText", y=3000, widoczny=False)
kom = ktora(Drzewo((0, [anna]), poza=[ania]), [stare], "Ania Kowalska", albo=("Anna Kowalska",))[0]
sprawdz(("„Ania Kowalska” jest poza widokiem" in kom, "„Anna Kowalska”" in kom), (True, True), f"są obie osoby, a właściwa niżej na liście: nie zgaduje ({kom[:140]})")
okienko = el("OK", x=600, y=100, aplikacja="Powiadomienia")
sprawdz(po_akcji(Drzewo((0, [anna]), inne=[okienko]), [stare], "Zapisz", albo=("OK",))[0].startswith("Nie ma „Zapisz” ani „OK”"), True, "„OK” w okienku innego programu to nie to, o które chodziło")
sprawdz(po_akcji(Drzewo((0, [anna]), inne=[okienko]), [stare], "OK", albo=("Zapisz",))[0], "OK", "pierwszej nazwy szuka tam jak dotąd")
sprawdz(po_akcji(Drzewo((0, [ok, stare]), inne=[el("Zezwól", x=600, y=100, aplikacja="Powiadomienia")]), [ok, stare], "Zezwól", albo=("OK",))[0], "Zezwól", "pierwsza w okienku systemu wygrywa ze starym „OK” z przodu")
kom, t, _ = po_akcji(Drzewo((0, [pole_("Cześć"), ok])), [pole_(""), ok], "Zapisz", pisanie="pole", wtedy=[stare], albo=("OK",))
sprawdz((kom, .3 <= t <= .6), ("OK", True), f"po pisaniu: zapasowa z tego samego formularza, gdy ekran stanie ({t:.2f} s)")


class Inny(Drzewo):
    """Po akcji z przodu stoi już inny program."""
    def przod(self, *a):
        w = super().przod(*a)
        w.aplikacja = "Wiadomości"
        return w


sprawdz(po_akcji(Inny((0, [anna])), [anna], "Ania Kowalska", albo=("Anna Kowalska",), urwany=True)[0], "Anna Kowalska", "ta sama nazwa w poprzednim programie niczego nie psuje")


def dowod2(d, przed, *co, **k):
    s = nazwy.Szukacz(d)
    s.widok = s.przed = Widok(list(przed), aplikacja="Próbna", pid=1)
    s.zrobione()
    try:
        return s.sprawdz(*co, **k), s.trafiona
    except nazwy.BrakNazwy as b:
        return str(b), ""


saved, zapisano = el("Saved", "AXStaticText", y=400), el("Zapisano", "AXStaticText", y=400)
sprawdz(dowod2(Drzewo((0, [stare]), (.2, [stare, saved])), [stare], "Zapisano", albo=("Saved",)), (True, "Saved"), "dowodem jest dowolna z podanych, jeśli dopiero się pojawiła")
sprawdz(dowod2(Drzewo((0, [stare, saved])), [stare, saved], "Zapisano", albo=("Saved",))[0], False, "zapasowa stała tu już wcześniej: niczego nie dowodzi")
sprawdz(dowod2(Drzewo((0, [stare])), [stare], "Zapisano", albo=("Saved",))[0].startswith("Nie ma „Zapisano” ani „Saved” na ekranie."), True, "nie ma żadnego napisu")

# ---- nazwa, pod którą znana droga znajdzie to samo ----
wiersz_ = el("Kasia Nowak, Do zobaczenia jutro, 14:32", "AXRow", w_wierszu=(1,))
for e, szukana, ma in ((el("Zapisz zmiany"), "Zapisz", "Zapisz zmiany"), (wiersz_, "Kasia Nowak", "Kasia Nowak"), (el("raport.pdf", "AXStaticText"), "raport", "raport"), (el("", "AXTextField", wartosc="stare"), "Imię", "Imię"), (el("Zapisz"), "zapisz", "zapisz")):
    sprawdz(nazwy.pelna(e, szukana), ma, f"„{szukana}” na „{e}”: droga zapamięta „{ma}”")
sprawdz([nazwy.tytul(e) for e in (wiersz_, el("Zapisz, wyślij i zamknij"), el("Usuń", "AXMenuItem"))], ["Kasia Nowak", "Zapisz, wyślij i zamknij", "Usuń"], "z wiersza listy liczy się początek, a z przycisku wszystko")

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
