"""Odporność: kłopoty pamięci, sieci i uczącego nie mogą zepsuć polecenia, a tajemnice nie mogą zostać w żadnym pliku.

Scenariusze z drugiej niezależnej recenzji 22.12.2026.
"""
import io
import json
import os
import sqlite3
import sys
import threading
import time

from przebieg import BLEDY, RM, atrapa, linie, obrazy, s, silnik, sowa2, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el
from drzewo import Pozycja
import doswiadczenie
import drzewo
import mapa
import odruch
import pamiec
import zapis
from anthropic.tools import ToolError

dosw = s.dosw
baza = dosw.baza
TABELE = ("drogi", "zdania", "fakty", "dziennik", "szukane", "mapa", "nauka", "stan")


def slady(sekret):
    """Gdzie na dysku stoi ten napis: w tabelach albo choćby w bajtach plików pamięci."""
    tabele = [t for t in TABELE for w in baza._pytaj(f"select * from {t}") if any(sekret in x for x in w if isinstance(x, str) and x.encode() != baza.sol)]   # bez godzin: „937” trafia się w ułamku sekundy
    return tabele + [p.name for p in baza.plik.parent.glob(baza.plik.name + "*") if sekret.encode() in p.read_bytes().replace(baza.sol, b"")]   # sól to 32 losowe znaki: 25.12.2026 trafiło się w niej „5589”


class Zajety:
    """Inny program trzyma plik pamięci."""
    def __enter__(self):
        self.c = sqlite3.connect(baza.plik, isolation_level=None)
        self.c.execute("begin immediate")

    def __exit__(self, *a):
        self.c.execute("rollback")
        self.c.close()


class Zepsuta:
    """Pamięć, w której nie udaje się nic."""
    plik = baza.plik

    def __getattr__(self, nazwa):
        def padnij(*a, **k):
            raise sqlite3.OperationalError("disk I/O error")
        return padnij


def nadrob():
    """Plik się zwolnił: zaległe zapisy dochodzą przy najbliższej okazji."""
    koniec = time.time() + 3
    while dosw.zalegle and time.time() < koniec:
        dosw.w_wolnej_chwili()
        time.sleep(.05)


def proba(f, *a):
    try:
        return f(*a)
    except ToolError as b:
        return f"ToolError: {b}"
    except Exception as b:  # noqa: BLE001
        return repr(b)


def nowa_droga(kroki, zdanie="", wartosci=(), udane=2, aplikacja="Music", odpowiedz="Zrobione."):
    nr = baza.dodaj_droge("Próbna droga", [f"miejsce {i}" for i in range(len(wartosci))], kroki, odpowiedz, aplikacja, "", lagodna=True)
    for _ in range(udane):
        baza.wynik_drogi(nr, True)
    if zdanie:
        baza.zdanie(nr, zdanie, list(wartosci))
    return nr


# ---- tajemnice ----
def pole(nazwa, kursor=False):
    ek = Ekran(el(nazwa, "AXTextField", w=200, wartosc=""), el("Zaloguj", x=400), aplikacja="Safari")
    if kursor:
        ek.fokus_na = ek.elementy[0]
    return ek


def poczta():
    ek = Ekran(el("Allegro"), aplikacja="Mail")
    ek.skutki["Allegro"] = lambda: ek.dodaj(el("553 201", "AXStaticText", y=400), el("Twój kod logowania", "AXStaticText", y=360))
    return ek


for opis, sekret, polecenie, ek, linie_ in (
        ("kod z SMS-a wpisany tam, gdzie kursor", "482913", "wpisz kod 482913", pole("Kod", True), "pisz 482913\n= Wpisane."),
        ("kod z SMS-a po kliknięciu w pole", "771204", "kod z esemesa to 771204", pole("Kod weryfikacyjny"), "klik „Kod weryfikacyjny”\npisz 771204\n= Wpisane."),
        ("kod w polu po nazwie", "661204", "wpisz kod 661204", pole("Kod"), "wpisz „Kod” = 661204\n= Wpisane."),
        ("PIN", "4821", "wpisz pin 4821", pole("PIN"), "wpisz „PIN” = 4821\n= Wpisane."),
        ("kod z tyłu karty", "937", "wpisz cvv 937", pole("CVV"), "wpisz „CVV” = 937\n= Wpisane."),
        ("hasło z cyfrą", "Kotek123", "wpisz hasło Kotek123", pole("Hasło"), "wpisz „Hasło” = Kotek123\n= Wpisane."),
        ("hasło bez cyfry", "kotekburek", "hasło do wifi to kotekburek, wpisz je", pole("Hasło"), "klik „Hasło”\npisz kotekburek\n= Wpisane."),
        ("hasło jako fakt", "burekpies", "zapamiętaj że hasło do wifi to burekpies", Ekran(), "zapamiętaj Hasło do domowego wifi to burekpies\n= Zapamiętałam."),
        ("kod do drzwi jako fakt", "2580", "zapamiętaj kod do drzwi wejściowych w biurze 2580", Ekran(), "zapamiętaj Kod do drzwi wejściowych w biurze na Woli to 2580\n= Zapamiętałam."),
        ("numer karty w czterech polach", "4242", "wpisz numer karty 4242 4242 4242 4242", pole("Numer karty"), "klik „Numer karty”\npisz 4242\npisz 4242\npisz 4242\npisz 4242\n= Wpisane."),
        ("kod, który pojawił się na ekranie", "553 201", "otwórz mail od Allegro", poczta(), "klik „Allegro”\n= Otworzyłam mail od Allegro.")):
    odp, ak, ile = zadanie(polecenie, ek, linie_, "= Tego nie zapisuję." if "zapamiętaj" in linie_ else "OK")
    w = baza.dziennik(1)
    sprawdz((slady(sekret), bool(w) and w[0].stan, bool(odp)), ([], "udane", True), f"tajne nie zostaje nigdzie, a zadanie w dzienniku jest: {opis}")
# tajemnica, której nie udało się wpisać: z samych udanych kroków nie widać, że nią była
bez_hasla = nowa_droga(["klik „Nie ma tego”", "wpisz „Hasło” = {1}"], wartosci=["x"])
for opis, sekret, polecenie, ek, linie_, koncowka in (
        ("program nie pisze do pola na hasło", "burekpies", "wpisz tam burekpies", Ekran(el("Hasło", "AXTextField", podrola="AXSecureTextField")), "wpisz „Hasło” = burekpies\n= Wpisane.", "= Nie wpisałam burekpies."),
        ("pola o tej nazwie nie ma", "5589", "wpisz 5589", pole("Kod"), "wpisz „PIN” = 5589\n= Wpisane.", "= Nie widzę takiego pola."),
        ("nie wyszło kliknięcie w pole, więc pisanie przepadło", "kotekpies", "zaloguj mnie kotekpies", Ekran(el("Szukaj")), "klik „Hasło”\npisz kotekpies\n= Zalogowałam.", "= Nie widzę pola."),
        ("droga stanęła przed wpisaniem", "burekkot", "zaloguj mnie burekkot", Ekran(el("Szukaj"), aplikacja="Music"), f"umiem {bez_hasla} | burekkot\n", "= Nie udało się."),
        ("model nie miał gdzie wpisać", "5589", "wpisz 5589", Ekran(), "= Nie widzę pola.", "OK")):
    odp, ak, ile = zadanie(polecenie, ek, linie_, koncowka)
    w = baza.dziennik(1)
    sprawdz((slady(sekret), bool(w) and w[0].stan, bool(odp)), ([], "udane", True), f"tajne nie zostaje nigdzie, choć nic nie wpisano: {opis}")
sprawdz([z for _, z in baza.kolejka_nauki() if z["polecenie"] != "otwórz mail od Allegro"], [], "z zadań z hasłem niczego się nie uczy")
baza.nauczone([n for n, _ in baza.kolejka_nauki()])

# ---- plik zajęty przez inny program ----
with Zajety():
    t = time.time()
    odp, ak, ile = zadanie("kliknij to tutaj", Ekran(el("A")), "klik „A”\n= Kliknęłam.", "OK")
    trwalo = time.time() - t
sprawdz((odp, ak, trwalo < 3), (["Kliknęłam."], [("klik", "A")], True), f"polecenie idzie jak zwykle ({trwalo:.1f} s)")
nadrob()
sprawdz(baza.dziennik(1)[0].polecenie, "kliknij to tutaj", "a wpis trafia do dziennika, gdy plik się zwolni")
nr = nowa_droga(["klik „Następny”"], "następny utwór")
dosw.ostatnia = time.time(), nr, "nastepny utwor"
with Zajety():
    t = time.time()
    odp, _, ile = zadanie("nie, nie o to mi chodziło", Ekran(), "= Dobrze, cofam.")
    sprawdz((odp, ile, "nie o to mi chodziło" in tekst(0), time.time() - t < 3), (["Dobrze, cofam."], 1, True, True), "sprzeciw dochodzi do modelu")
    sprawdz(proba(dosw.po_skrocie, "otwórz safari", "Otworzyłam Safari."), None, "skrót bez modelu też niczego nie zatrzymuje")
nadrob()
sprawdz(([z for z in baza.zdania() if z.droga == nr], [w.polecenie for w in baza.dziennik(2)]), ([], ["nie, nie o to mi chodziło", "otwórz safari"]), "zaległe zapisy dochodzą potem, wszystkie i po kolei")
for i in range(80):
    dosw._potem(lambda: baza._pytaj("select * from tabela_ktorej_nie_ma"))
dosw._potem(lambda: baza.dopisz_dziennik("po zepsutych", "", "udane", [], "", ""))
nadrob()
sprawdz((len(dosw.zalegle), baza.dziennik(1)[0].polecenie), (0, "po zepsutych"), "zapis, który nie może się udać, nie blokuje następnych")

# ---- pamięć, w której nie działa nic ----
nr = nowa_droga(["klik „Następny”"], "następny utwór")
dosw.baza = Zepsuta()
odp, ak, ile = zadanie("kliknij to tutaj", Ekran(el("A")), "klik „A”\n= Kliknęłam.", "OK")
sprawdz((odp, ak, ile), (["Kliknęłam."], [("klik", "A")], 2), "polecenie działa bez pamięci")
sprawdz(("# Pamięć" in proba(dosw.system), proba(dosw.do_wiadomosci, "co wczoraj robiłam"), proba(dosw.odruch, "następny utwór")), (True, [], None), "instrukcja i dopiski do wiadomości też")
odp, ak, ile = zadanie("puść następny", Ekran(el("Następny")), f"umiem {nr}", "klik „Następny”\n= Puściłam.", "OK")
sprawdz((odp, ak, "amięć" in tekst(1)), (["Puściłam."], [("klik", "Następny")], True), "znana droga nie działa: model robi to sam")
odp, _, _ = zadanie("zapamiętaj że wolę herbatę", Ekran(), "zapamiętaj Woli herbatę\n= Zapamiętałam.", "= Pamięć teraz nie działa.")
sprawdz((odp, "amięć" in tekst(1)), (["Pamięć teraz nie działa."], True), "model wie, że nic nie zapisał")
sprawdz("ToolError" in str(proba(dosw.wykonaj, "pokaz_pamiec", {})), True, "pokaż pamięć mówi, że się nie da")
sprawdz([proba(f, *a) for f, a in ((dosw.poprawka, ("nie, nie to",)), (dosw.po_skrocie, ("a", "b")), (dosw.przywroc, (sowa2.Pamiec(),)), (dosw.zacznij, ()), (dosw.nazwa_drogi, (nr,)), (dosw.w_wolnej_chwili, ()))], [None, None, None, None, "", None], "nic innego nie rzuca wyjątku")
dosw.baza = baza
dosw.zalegle.clear()

# ---- pełny dysk ----
class PelnyPlik:
    """Plik na dysku, na którym nie ma już miejsca."""
    def write(self, *a):
        raise OSError(28, "No space left on device")
    flush = write


def brak_miejsca(*a, **k):
    raise OSError(28, "No space left on device")


terminal, stdout, mkdir = io.StringIO(), sys.stdout, doswiadczenie.Path.mkdir
sprawdz(proba(lambda: print("abc", file=zapis.Rozdzielacz(terminal, PelnyPlik(), threading.RLock()))), None, "zapis przebiegu się nie mieści: wypisywanie nie rzuca błędu")
sprawdz(terminal.getvalue(), "abc\n", "a w terminalu widać wszystko")
sys.stdout, doswiadczenie.Path.mkdir = zapis.Rozdzielacz(stdout, PelnyPlik(), threading.RLock()), brak_miejsca
wynik = proba(lambda: zadanie("kliknij to tutaj", Ekran(el("A")), "klik „A”\n= Kliknęłam.", "OK"))
sys.stdout, doswiadczenie.Path.mkdir = stdout, mkdir
sprawdz(wynik, (["Kliknęłam."], [("klik", "A")], 2), "polecenie wykonuje się, choć nie ma gdzie zapisać jego przebiegu")

# ---- odruch, w którym coś pęka ----
def gra():
    ek = Ekran(el("Następny"), el("Utwór pierwszy", "AXStaticText", y=300), aplikacja="Music")
    ek.skutki["Następny"] = lambda: (ek.usun("Utwór pierwszy"), ek.dodaj(el("Utwór drugi", "AXStaticText", y=300)))
    return ek


for co in ("przejdz", "nazwa_drogi", "_potem"):
    baza.zapomnij_zdanie(nr, "nastepny utwor")
    baza.zdanie(nr, "następny utwór", [])
    dobra = getattr(dosw, co)

    def pada(*a, **k):
        raise RuntimeError("zepsute w środku")
    setattr(dosw, co, pada)
    odp, ak, ile = zadanie("następny utwór", gra() if co != "_potem" else Ekran(el("Następny"), aplikacja="Music"), "klik „Następny”\n= Włączyłam.", "= Włączyłam.", "OK")
    delattr(dosw, co)
    sprawdz((bool(odp), zadanie.z.gotowe.is_set(), s.zadanie), (True, True, None), f"błąd w {co}: zadanie i tak kończy się odpowiedzią")

# ---- wyłączone nazwy przy włączonej pamięci ----
baza.nauczone([n for n, _ in baza.kolejka_nauki()])
nr = nowa_droga(["klik „Nowa”", "pisz {1}"], "zapisz w notatkach kup chleb", ["kup chleb"], aplikacja="Notatki")
baza.dodaj_fakt("Woli herbatę")
linie.PO_NAZWACH = False
sprawdz(("Próbna droga" in dosw.system(), "Co już umiesz" in dosw.system(), "Woli herbatę" in dosw.system()), (False, False, True), "SOWA_NAZWY=0: o drogach ani słowa, fakty zostają")
dosw.nowe, dosw.znane_drogi, dosw.znane_mapy = None, set(), set()
sprawdz(" ".join(dosw.do_wiadomosci("zapisz w notatkach kup chleb", ("Notatki", ""))).count("Próbna droga"), 0, "także przy poleceniach")
przed = baza.droga(nr)
odp, ak, ile = zadanie("zapisz w notatkach kup chleb", Ekran(el("Nowa"), aplikacja="Notatki"), f"umiem {nr} | kup chleb", "= Robię inaczej.", "OK")
sprawdz((ak, baza.droga(nr)), ([], przed), "droga, której nie da się wtedy przejść, nie jest temu winna")
zadanie("kliknij A", Ekran(el("A")), "skrót cmd+t\n= Zrobione.", "OK")
sprawdz((baza.kolejka_nauki(), baza.dziennik(1)[0].polecenie), ([], "kliknij A"), "niczego się nie uczy, dziennik prowadzi dalej")
zadanie("poczekaj chwilę proszę", Ekran(), "czekaj 0.1", "= Już.")
sprawdz(obrazy(1), 1, "po czekaj wraca jeden zrzut, także przy wyłączonej nauce")
odczyty = s.drzewo.odczyty
dosw.poznaj()
sprawdz(s.drzewo.odczyty, odczyty, "i nie zbiera mapy")
linie.PO_NAZWACH = True
zadanie("poczekaj chwilę proszę", Ekran(), "czekaj 0.1", "= Już.")
sprawdz(obrazy(1), 1, "a z nazwami jest od razu, bez dodatkowego pytania")

# ---- sieć pada po dobrze przebytej drodze ----
prawdziwe = type(silnik).receive_response


async def z_bledem(self):
    if len(self.pytania) >= 2:
        m = RM()
        m.is_error = True
        yield m
        return
    async for m in prawdziwe(self):
        yield m


for kroki, wartosci, ma, opis in ((["klik „{1}”", "sprawdź „Utwór drugi”"], ("Następny",), (True, "probna", 0, 0), "brak odpowiedzi modelu to nie wina drogi"),
                                  (["klik „Następny”", "sprawdź „Utwór drugi”"], (), (True, "pewna", 1, 0), "a drodze, która sama sprawdziła napis, model nie jest już do niczego potrzebny")):
    nr = nowa_droga(kroki, udane=0, wartosci=wartosci)
    type(silnik).receive_response = z_bledem
    zadanie("puść kolejny proszę", gra(), " | ".join([f"umiem {nr}", *wartosci]), "OK")
    type(silnik).receive_response = prawdziwe
    d = baza.droga(nr)
    sprawdz((zadanie.z.slad.doszla, d.stan, d.udane, d.pudla), ma, opis)


# ---- uczący, który się myli ----
def czeka(polecenie="zanotuj chleb", kroki=("klik „Nowa”", "pisz chleb"), nowe=("chleb", "Zapisano"), **k):
    baza.do_nauki({"polecenie": polecenie, "dopowiedziane": [], "kroki": [{"linia": l, "aplikacja": "Notatki", "strona": ""} for l in kroki], "nowe": list(nowe), "odpowiedz": "Ok.",
                   "aplikacja": "Notatki", "strona": "", "kiedy": time.time(), **k})


def ucz(*odpowiedzi):
    pytania = []
    dosw.raz = lambda *a: (pytania.append(1), odpowiedzi[0] if isinstance(odpowiedzi[0], str) else json.dumps(list(odpowiedzi)))[1]
    return proba(dosw.ucz_sie), len(pytania), len(baza.kolejka_nauki())


D = {"nazwa": "Nowa notatka", "parametry": ["treść"], "kroki": ["klik „Nowa”", "pisz {1}"], "odpowiedz": "Zapisałam: {1}.", "wartosci": ["chleb"]}
baza.nauczone([n for n, _ in baza.kolejka_nauki()])
for i in range(8):
    czeka(f"zanotuj rzecz {i}")
przerwy = []
for _ in range(7):
    wynik = ucz("")
    przerwy.append(dosw.przerwa_nauki)
sprawdz((wynik, przerwy[:3], przerwy[-1]), ((0, 1, 8), [360, 720, 1440], 3600), "brak sieci: zadania czekają, a pytania są coraz rzadsze")
baza.nauczone([n for n, _ in baza.kolejka_nauki()])
ile_faktow, ile_drog = len(baza.fakty()), len(baza.drogi(1000))
for opis, p in (("fakty jako napis", {"zadanie": 1, "droga": None, "fakty": "Ania to siostra"}), ("fakt, który nie jest napisem", {"zadanie": 1, "droga": None, "fakty": [{"a": 1}, 7]}), ("nazwa jako lista", {"zadanie": 1, "droga": {**D, "nazwa": ["Nowa", "notatka"]}}),
                ("kroki jako liczby", {"zadanie": 1, "droga": {**D, "kroki": [1, 2]}}), ("parametry jako napis", {"zadanie": 1, "droga": {**D, "parametry": "x"}}), ("miejsce, którego nie ma", {"zadanie": 1, "droga": {**D, "odpowiedz": "Zapisałam {1} w {2}."}}),
                ("od sprawdzenia", {"zadanie": 1, "droga": {**D, "kroki": ["sprawdź „Zapisano”", "klik „Nowa”", "pisz {1}"]}}), ("droga jako lista", {"zadanie": 1, "droga": [1]}), ("numer zadania jako napis", {"zadanie": "pierwsze", "droga": D}),
                ("nieznana droga", {"zadanie": 1, "droga": None, "jak_droga": 9999, "wartosci": []}), ("wartości jako liczba", {"zadanie": 1, "droga": None, "jak_droga": nr, "wartosci": 5})):
    czeka()
    sprawdz((ucz(p), len(baza.fakty()), len(baza.drogi(1000))), ((0, 1, 0), ile_faktow, ile_drog), f"odpada i nie wraca: {opis}")
czeka()
czeka("zanotuj masło", ("klik „Nowa”", "pisz masło"), ("masło",))
sprawdz((ucz({"zadanie": 1, "droga": {**D, "nazwa": None}}, {"zadanie": 2, "droga": {**D, "wartosci": ["masło"]}, "fakty": ["Notatki robi w Notatkach"]}), len(baza.fakty())), ((1, 1, 0), ile_faktow + 1), "zła propozycja nie zabiera ze sobą dobrej")
zla = baza.dodaj_droge("Zapisana kiedyś ze złym miejscem", ["treść"], ["klik „Nowa”", "pisz {1}"], "Zapisałam {1} w {2}.", "Inna", "")
baza.wynik_drogi(zla, True)
ek = Ekran(el("Nowa"), aplikacja="Inna")
ek.skutki["Nowa"] = lambda: (ek.dodaj(el("Treść", "AXTextArea", y=300, w=300, h=200, wartosc="")), setattr(ek, "fokus_na", ek.jest("Treść")))
sprawdz(zadanie("zanotuj tu ser", ek, f"umiem {zla} | ser", "OK")[0], ["Zapisałam „ser” w ."], "stara odpowiedź ze złym miejscem nie wywraca zadania")
zla = baza.dodaj_droge("Kroki ze złym miejscem", [], ["klik „{3}”"], "Zrobione.", "Inna", "")
odp, ak, ile = zadanie("zrób to po staremu", ek, f"umiem {zla}", "= Zrobię inaczej.", "OK")
sprawdz((odp, f"Droga {zla}" in tekst(1)), (["Zrobię inaczej."], True), "a krok ze złym miejscem mówi modelowi, żeby zrobił to sam")

# ---- mapa ----
class Menu:
    """Program z dużym menu, jak Xcode: 421 pozycji."""
    def __init__(self, ile, podmenu=0): self.ile, self.podmenu = ile, podmenu
    def nazwy(self, k): return []
    def wszystkie_menu(self): return []
    def menu(self, k): return [(f"{m} > Pozycja numer {i}", "") for m in ("Plik", "Edycja") for i in range(self.ile)] + [(f"Edycja > Znajdź > W podmenu numer {i}", "") for i in range(self.podmenu)] + [("Produkt > Buduj", "cmd+b"), ("Produkt > Uruchom", "cmd+r"), ("Widok > Pasek boczny", "")]


o = mapa.opis(Menu(5), "Xcode", False)
sprawdz(o, "[Program: Xcode: menu Plik: Pozycja numer 0, Pozycja numer 1, Pozycja numer 2, Pozycja numer 3, Pozycja numer 4; Edycja: Pozycja numer 0, Pozycja numer 1, Pozycja numer 2, Pozycja numer 3, Pozycja numer 4; Produkt: Buduj (cmd+b), Uruchom (cmd+r); Widok: Pasek boczny]", "krótkie menu idzie całe")
o = mapa.opis(Menu(20, 300), "Xcode", False)
sprawdz((all(x in o for x in ("Buduj (cmd+b)", "Uruchom (cmd+r)", "Pasek boczny", "Pozycja numer 19")), len(o) < mapa.NAJDLUZSZA + 200, "; Produkt: Buduj (cmd+b), Uruchom (cmd+r); " in o, ", …; Produkt" in o), (True, True, True, True), "w dużym menu znikają podmenu, a nie całe ostatnie menu, i model wie, że to nie wszystko")
o = mapa.opis(Menu(400), "Xcode", False)
sprawdz((all(x in o for x in ("Buduj (cmd+b)", "Pasek boczny", "Plik: Pozycja numer 0", "Edycja: Pozycja numer 0")), len(o) < mapa.NAJDLUZSZA + 200, o.count("…")), (True, True, 2), "a gdy i to za dużo, każde menu ma swój początek")
ek = Ekran(el("Wyniki badań: ujemny", "AXLink"), el("Kasia Nowak, rozmowa", y=200), el("Szukaj", "AXSearchField", y=300), aplikacja="Safari")
ek.strona = "pacjent.gov.pl"
mapa.poznaj(baza, ek)
sprawdz([slady(x) for x in ("ujemny", "Kasia Nowak", "pacjent.gov.pl")], [[], [], []], "to, co było widać raz, i strona odwiedzona raz: same odciski")
ek = Ekran(el("Nowa wiadomość"), aplikacja="Mail")
ek.menu = lambda pid=0, tylko=None: [Pozycja(("Plik", "Nowa wiadomość"), "cmd+n", True)] if pid else [Pozycja(("Shell", "New Command..."), "cmd+shift+n", True)]
mapa.poznaj(baza, ek)
sprawdz(baza.menu("Mail"), [("Plik > Nowa wiadomość", "cmd+n")], "menu tego programu, który był czytany, a nie tego, który właśnie wszedł na wierzch")
baza.ustaw("menu Mail", "2026-12-20")
ek.menu = lambda pid=0, tylko=None: []
mapa.poznaj(baza, ek)
sprawdz((baza.menu("Mail"), baza.stan("menu Mail")), ([("Plik > Nowa wiadomość", "cmd+n")], "2026-12-20"), "program zajęty, menu puste: zostaje stare, a próba będzie następnym razem")

# długie menu z historią zjadało cały czas, a mapa bez reszty programu zostawała na cały dzień
pytane_menu = []
ek.menu = lambda pid=0, tylko=lambda n: True: [Pozycja((m, "Coś"), "", True) for m in ("Apple", "Plik", "Historia", "Zakładki", "Okno", "Widok") if tylko(m) and not pytane_menu.append(m)]
mapa.poznaj(baza, ek)
sprawdz((pytane_menu, baza.menu("Mail")), (["Plik", "Widok"], [("Plik > Coś", ""), ("Widok > Coś", "")]), "historii, zakładek i okien w ogóle nie czyta, bo i tak ich nie zapisze")


def urwane(*nazwy):
    m = drzewo.Menu(Pozycja(("Plik", n), "", True) for n in nazwy)
    m.urwane = True
    return m


baza.ustaw("menu Mail", "2026-12-20")
ek.menu = lambda pid=0, tylko=None: urwane("Nowy")
mapa.poznaj(baza, ek)
sprawdz((len(baza.menu("Mail")), baza.stan("menu Mail")), (2, "2026-12-20"), "menu urwane w połowie nie zastępuje dłuższego i nie liczy się za dzisiejsze")
ek.menu = lambda pid=0, tylko=None: urwane("Nowy", "Otwórz", "Zapisz")
mapa.poznaj(baza, ek)
sprawdz((len(baza.menu("Mail")), baza.stan("menu Mail")), (3, "2026-12-20"), "gdy wie więcej niż stare, zostaje, a program i tak będzie czytany jeszcze raz")

# ---- fakty i zapominanie ----
for i in range(200):
    baza.dodaj_fakt(f"Fakt numer {i} o czymś zwykłym")
dosw.system(), dosw.zacznij()
sprawdz(" ".join(dosw.do_wiadomosci("która godzina")).count("Fakt numer"), 0, "starszych faktów, które nie mieszczą się w instrukcji, nie dokłada do każdej rozmowy")
dosw.nowe, dosw.znane_fakty = None, set()
sprawdz(" ".join(dosw.do_wiadomosci("która godzina")).count("Fakt numer"), doswiadczenie.FAKTOW, "a gdy nie zna żadnych, dostaje najnowsze")
zadanie("zapamiętaj że mój szef to Zenon Sekretny", Ekran(), "zapamiętaj Szef to Zenon Sekretny\n= Zapamiętałam.")
n = baza.fakty()[-1].numer
plik = doswiadczenie.Path(dosw.spisz())
sprawdz("Zenon" in plik.read_text(encoding="utf-8"), True, "lista pokazuje fakt")
zadanie("zapomnij to o szefie", Ekran(), f"zapomnij {n}\n= Zapomniałam.")
sprawdz((slady("Zenon"), plik.exists()), ([], False), "zapomniane: nie ma tego w pamięci ani na wydrukowanej liście")
baza.zapisz_nazwy("Mail", ["Nowa wiadomość"], "2026-12-20")
baza.zapisz_nazwy("Mail", ["Nowa wiadomość"], "2026-12-21")
czeka()
baza.plik.with_name(baza.plik.name + ".uszkodzona-1").write_text("x")
lista = doswiadczenie.Path(dosw.spisz()).read_text(encoding="utf-8")
sprawdz([x in lista for x in ("Mail", "zapomnij mapę", "czeka na naukę: 1", ".uszkodzona-1")], [True] * 4, "lista mówi też o mapach, kolejce i odłożonych plikach")
sprawdz([linie.zapisz(*linie.rozbierz(l)) for l in ("zapomnij mapę", "zapomnij mape")], ["zapomnij mapę"] * 2, "linia „zapomnij mapę” zapisuje się i czyta")
odp, _, _ = zadanie("zapomnij mapę programów", Ekran(), "zapomnij mapę\n= Zapomniałam.")
sprawdz((odp, baza.mapy()), (["Zapomniałam."], []), "mapę da się skasować słowem")

sprawdz(set(atrapa.RUCHY) - {"open", "przesun"}, set(), "test niczego nie dotknął")
print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
