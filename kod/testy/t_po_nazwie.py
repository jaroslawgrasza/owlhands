"""Cała droga po nazwach: linie modelu, prawdziwy Mozg i Wykonawca, podstawiony ekran, na którym klik naprawdę coś zmienia."""
import os
import sys
import time

from przebieg import BLEDY, PRAWDZIWY, atrapa, linie, obrazy, s, silnik, spokoje, sprawdz, tekst, zadanie
from drzewo import Pozycja
from udawany_ekran import Ekran, el

# ---- jedna wiadomość modelu od początku do końca ----
ek = Ekran(el("Napisz"))
ek.skutki["Napisz"] = lambda: ek.za(.2, lambda: ek.dodaj(el("Zapisz szkic", y=300, warstwa=2)))
ek.skutki["Zapisz szkic"] = lambda: (ek.usun("Zapisz szkic"), ek.za(.2, lambda: ek.dodaj(el("Szkic zapisany", "AXStaticText", y=500))))
wynik = zadanie("zapisz szkic", ek, "klik „Napisz”\nklik „Zapisz szkic”\nsprawdź „Szkic zapisany”\n= Zapisałam szkic.")
sprawdz(wynik, (["Zapisałam szkic."], [("klik", "Napisz"), ("klik", "Zapisz szkic")], 1), "dwa kroki, w tym jeden niewidoczny na początku, i koniec bez drugiego pytania do modelu")
sprawdz(spokoje, [], "sprawdzone na miejscu: bez czekania na zrzut")
sprawdz(zadanie.z.akcje, ["Klikam „Napisz”", "Klikam „Zapisz szkic”"], "przebieg zadania")
zadanie("co dalej", Ekran(), "= Nic.")
sprawdz("udały" in tekst(0) and "Zapisałam szkic." in tekst(0), True, f"przy następnym zdaniu model wie, że poprzednie się udało: {tekst(0)[:160]!r}")

# ---- czego nie ma, tego nie klika ----
ek = Ekran(el("Anuluj"), el("OK", y=200))
odp, ak, ile = zadanie("zapisz to", ek, "klik „Zapisz”\npisz coś\n= Zapisałam.", "= Nie ma tu zapisywania.")
sprawdz((odp, ak, ile), (["Nie ma tu zapisywania."], [], 2), "nietrafiona nazwa zatrzymuje resztę")
sprawdz(("BŁĄD: Nie ma „Zapisz” na ekranie. Widać teraz: „Anuluj”, „OK”." in tekst(1), "Pominięte" in tekst(1), obrazy(1)), (True, True, 1), "model dostaje powód, listę nazw i zrzut")

ek = Ekran(el("Synchronizuj"))
odp, ak, ile = zadanie("zsynchronizuj to", ek, "klik „Synchronizuj”\nsprawdź „Zakończono”\n= Zsynchronizowałam.", "= Nie poszło, serwer nie odpowiada.")
sprawdz((odp, ile, obrazy(1)), (["Nie poszło, serwer nie odpowiada."], 2, 1), "bez dowodu nie ma odpowiedzi: model patrzy na zrzut")

ek = Ekran(el("Odśwież"), el("Gotowe", "AXStaticText", y=300))
odp, ak, ile = zadanie("odśwież", ek, "klik „Odśwież”\nsprawdź „Gotowe”\n= Odświeżyłam.", "OK")
sprawdz((odp, ile, len(spokoje) > 0), (["Odświeżyłam."], 2, True), "napis, który był już wcześniej, nie zwalnia ze spojrzenia na zrzut")

# ---- pola ----
ek = Ekran(el("Imię", "AXStaticText", x=20, w=60), el("", "AXTextField", x=100, w=200, wartosc="stare"), el("Uwagi", "AXTextArea", y=300, w=300, h=90, wartosc="Dzień dobry. "))
wynik = zadanie("wpisz imię Jan", ek, "wpisz „Imię” = Jan\n= Wpisałam.")
sprawdz(wynik, (["Wpisałam."], [("klik", "stare"), ("skrót", "cmd+a"), ("pisz", "Jan")], 1), "pole po etykiecie: zawartość zastąpiona, treść pola jest dowodem")
sprawdz(ek.elementy[1].wartosc, "Jan", "w polu jest to, co miało być")
wynik = zadanie("dopisz uwagi", ek, "wpisz „Uwagi” = Pozdrawiam\n= Dopisałam.")
sprawdz((wynik[2], ek.elementy[2].wartosc), (1, "Dzień dobry. Pozdrawiam"), "w polu na dłuższy tekst dopisuje na końcu")
# „sprawdź” o tekście, który właśnie wpisany stoi w polu: pisanie samo to sprawdziło, a treści pól „sprawdź” nie liczy, więc kończyło się drugim pytaniem do modelu
ek = Ekran(el("Uwagi", "AXTextArea", y=300, w=300, h=90, wartosc=""), el("Szukaj", "AXTextField", podrola="AXSearchField", wartosc=""), el("Zapisz", y=600))
sprawdz(zadanie("dopisz uwagi", ek, "wpisz „Uwagi” = Jutro kupić prezent dla Ani\nsprawdź „kupić prezent dla Ani”\n= Dopisałam.")[::2], (["Dopisałam."], 1), "własny tekst w polu jest już sprawdzony")
sprawdz(zadanie("dopisz uwagi", ek, "wpisz „Uwagi” = Mleko\nsprawdź „Chleb”\n= Dopisałam.", "= Nie ma chleba.")[::2], (["Nie ma chleba."], 2), "ale tylko to, co naprawdę wpisane")
sprawdz(zadanie("poszukaj słuchawek", ek, "wpisz „Szukaj” = słuchawki\nsprawdź „słuchawki”\n= Są.", "= Nic nie znalazło.")[::2], (["Nic nie znalazło."], 2), "w polu szukania pytanie jest o wyniki, a nie o to, co wpisane")
sprawdz(zadanie("zapisz uwagi", ek, "wpisz „Uwagi” = Masło\nklik „Zapisz”\nsprawdź „Masło”\n= Zapisałam.", "= Nie widać, czy zapisane.")[::2], (["Nie widać, czy zapisane."], 2), "po następnym kroku tekst w polu niczego już nie dowodzi")
ek = Ekran(el("Hasło", "AXTextField", podrola="AXSecureTextField"))
odp, ak, ile = zadanie("wpisz hasło", ek, "wpisz „Hasło” = abc\n= Wpisałam.", "= Wpisz hasło sam.")
sprawdz((odp, ak, "BŁĄD" in tekst(1)), (["Wpisz hasło sam."], [], True), "haseł nie wpisuje")

# ---- przełączniki ----
ek = Ekran(el("Bluetooth", "AXCheckBox", wartosc=1), el("Wi-Fi", "AXCheckBox", y=200, wartosc=0))
ek.skutki["Wi-Fi"] = lambda: ek.za(.1, lambda: setattr(ek.jest("Wi-Fi"), "wartosc", 1))
sprawdz(zadanie("włącz bluetooth", ek, "włącz „Bluetooth”\n= Bluetooth jest włączony."), (["Bluetooth jest włączony."], [], 1), "już włączone: nic nie klika")
sprawdz(zadanie("włącz wifi", ek, "włącz „Wi-Fi”\n= Włączyłam."), (["Włączyłam."], [("klik", "Wi-Fi")], 1), "włączone i sprawdzone")
ek = Ekran(el("Tryb samolotowy", "AXCheckBox", wartosc=0))
odp, ak, ile = zadanie("włącz tryb samolotowy", ek, "włącz „Tryb samolotowy”\n= Włączyłam.", "= Nie dało się.")
sprawdz((odp, "dalej jest wyłączone" in tekst(1)), (["Nie dało się."], True), "przełącznik, który nie zadziałał")

# ---- poza widokiem ----
ek = Ekran(el("Góra"))
ek.poza, ek.pokazuje = [el("Regulamin", y=4000, widoczny=False)], False
ek.skutki["Regulamin"] = lambda: ek.dodaj(el("Treść regulaminu", "AXStaticText", y=300))
wynik = zadanie("otwórz regulamin", ek, "klik „Regulamin”\nsprawdź „Treść regulaminu”\n= Otworzyłam regulamin.")
sprawdz(wynik, (["Otworzyłam regulamin."], [("naciśnięte", "Regulamin")], 1), "naciśnięte bez przewijania i bez myszy")
ek = Ekran(el("Góra"))
ek.poza = [el("Regulamin", "AXLink", y=4000, widoczny=False)]
sprawdz(zadanie("otwórz regulamin", ek, "klik „Regulamin”\n", "= Już.")[1], [("przewinięte do", "Regulamin"), ("klik", "Regulamin")], "strona sama przewija do linku, potem zwykły klik")

# ---- menu ----
ek = Ekran(el("Plik", "AXMenuBarItem", y=0))
ek.pozycje = [Pozycja(("Plik", "Nowa karta"), "cmd+t", True), Pozycja(("Plik", "Zapisz"), "cmd+s", False), Pozycja(("Plik", "Zamknij okno"), "cmd+w", True), Pozycja(("Plik", "Eksportuj jako", "PDF…"), "", True)]
ek.skutki["Nowa karta"] = lambda: ek.dodaj(el("Karta bez nazwy", "AXRadioButton", y=40))
sprawdz(zadanie("nowa karta", ek, "menu Plik > Nowa karta\nsprawdź „Karta bez nazwy”\n= Otworzyłam nową kartę."), (["Otworzyłam nową kartę."], [("menu", "Plik > Nowa karta")], 1), "pozycja menu bez otwierania menu")
odp, ak, _ = zadanie("wydrukuj", ek, "menu Plik > Drukuj…\n= Drukuję.", "= Nie ma drukowania.")
sprawdz(("Nie ma „Drukuj…” w menu „Plik”. Jest tam: „Nowa karta”, „Zapisz”" in tekst(1), odp), (True, ["Nie ma drukowania."]), "nie ma takiej pozycji: model widzi, co jest")
zadanie("zapisz", ek, "menu Plik > Zapisz\n= Zapisałam.", "= Nie ma czego zapisać.")
sprawdz("nieaktywne" in tekst(1), True, "wyszarzona pozycja menu")
limit_pozycji = ek.limit_menu
zadanie("eksportuj", ek, "klik „Eksportuj jako”\n= Już.", "= Nie ma.")
sprawdz((limit_pozycji, ek.limit_menu), (3.0, .4), "podpowiedź z zamkniętego menu ma mało czasu: pierwszy odczyt dużego programu trwa i 3 s")
ek.za(.6, lambda: ek.pozycje.__setitem__(1, Pozycja(("Plik", "Zapisz"), "cmd+s", True)))
ek.dziennik.clear()
sprawdz(zadanie("zapisz", ek, "menu Plik > Zapisz\n", "= Już.")[1], [("menu", "Plik > Zapisz")], "macOS odświeża stan zamkniętego menu z opóźnieniem: czekamy na niego chwilę")
ek.dziennik.clear()
sprawdz(zadanie("zapisz jako pdf", ek, "menu Plik > Eksportuj jako > PDF\n", "= Już.")[1], [("menu", "Plik > Eksportuj jako > PDF…")], "podmenu, wielokropek nie gra roli")


# ---- zgoda ----
def odpowiedz(co):
    def powiedz(z):
        if not atrapa.czekaj(lambda: z.pytanie is not None, 3):
            BLEDY.append("nie zapytała o zgodę")
            return
        odpowiedz.pytanie = z.tresc_pytania
        z.pytanie.put((co, co == "tak"))
    return powiedz


def pytala(): return any(t == "pyta" for t, _ in s.ekran)


ek = Ekran(el("Usuń"))
sprawdz((zadanie("wywal tę notatkę", ek, "klik „Usuń”\n", "= Usunęłam.", w_trakcie=odpowiedz("tak"))[1], odpowiedz.pytanie), ([("klik", "Usuń")], "Kliknąć „Usuń”?"), "usuwanie pyta, choć w poleceniu nie padło „usuń”")
ek = Ekran(el("Usuń"))
odp, ak, _ = zadanie("usuń tę notatkę", ek, "klik „Usuń”\n= Usunęłam.", "= Dobrze, zostaje.", w_trakcie=odpowiedz("nie"))
sprawdz((odp, ak), (["Dobrze, zostaje."], []), "odmowa: nic nie kliknięte")
s.ekran.clear()
ek = Ekran(el("Usunięte", "AXRadioButton"), el("Kupione", "AXRadioButton", y=200))
sprawdz((zadanie("pokaż mi to, czego już nie ma", ek, "klik „Usunięte”\n", "= Są.")[1], pytala()), ([("klik", "Usunięte")], False), "zakładka „Usunięte” niczego nie usuwa, więc nie pyta")
ek = Ekran()
ek.pozycje = [Pozycja(("Plik", "Zamknij okno"), "cmd+w", True), Pozycja(("Safari", "Zakończ Safari"), "cmd+q", True)]
zadanie("ogarnij to okno", ek, "menu Plik > Zamknij okno\n", "= Już.", w_trakcie=odpowiedz("tak"))
sprawdz(odpowiedz.pytanie, "Wybrać „Zamknij okno”?", "zamykanie przez menu pyta tak samo jak cmd+w")
s.ekran.clear()
sprawdz((zadanie("zamknij to okno", ek, "menu Plik > Zamknij okno\n", "= Już.")[1][-1:], pytala()), ([("menu", "Plik > Zamknij okno")], False), "gdy polecenie samo każe zamknąć, nie pyta")
s.ekran.clear()
ek = Ekran(el("Wiadomość", "AXTextArea", w=300, h=60), el("Wyślij", y=300))
s.zgody.wyslac = False
odp, ak, _ = zadanie("napisz do Ani, ale nie wysyłaj", ek, "wpisz „Wiadomość” = Cześć\nklik „Wyślij”\n", "= Zostaje szkic.", w_trakcie=odpowiedz("nie"))
sprawdz((ak[-1], odpowiedz.pytanie), (("pisz", "Cześć"), "Kliknąć „Wyślij”?"), "wysyłanie bez wyraźnego polecenia pyta; wpisanie w pole nie")

for linie_m in ("wpisz „Wiadomość” = Cześć\\n\n", "klik „Wiadomość”\npisz Cześć\\n\n"):
    ek = Ekran(el("Wiadomość", "AXTextArea", w=300, h=60))
    odp, ak, _ = zadanie("napisz do Ani, ale nie wysyłaj", ek, linie_m, "= Zostaje szkic.", w_trakcie=odpowiedz("nie"))
    sprawdz((any(a[0] == "pisz" for a in ak), odpowiedz.pytanie), (False, "Wpisać „Cześć” i nacisnąć ↩?"), f"tekst zakończony Enterem pyta tak samo jak Enter: {linie_m.split()[-1]}")
s.ekran.clear()
ek = Ekran(el("Szukaj", "AXSearchField", w=300))
sprawdz((zadanie("znajdź mail, który wysłałem Ani", ek, "wpisz „Szukaj” = Ania\\n\n", "= Jest.")[1][-1], pytala()), (("pisz", "Ania\n"), False), "Enter w polu wyszukiwania niczego nie wysyła, więc nie pyta")

# ---- skutek poprzedniego kroku ----
ek = Ekran(el("Anna Kowalska", "AXStaticText", w_wierszu=(0, 1)), el("Tomasz", "AXStaticText", y=60), el("Wiadomość", "AXTextArea", y=500, w=300, h=40, wartosc=""))
stare = ek.jest("Wiadomość")


def przelacz():
    ek.usun("Wiadomość", "Tomasz")
    ek.dodaj(el("Anna Kowalska", "AXHeading", x=400, y=30), el("Wiadomość", "AXTextArea", y=500, w=300, h=40, wartosc=""))


ek.skutki["Anna Kowalska"] = lambda: ek.za(.45, przelacz)
odp, ak, ile = zadanie("napisz Ani cześć", ek, "klik „Anna Kowalska”\nwpisz „Wiadomość” = Cześć\n= Wpisałam.")
sprawdz((stare.wartosc, ek.jest("Wiadomość").wartosc, ile), ("", "Cześć", 1), "pisze dopiero, gdy rozmowa naprawdę się przełączyła, a nie w starą")

# ---- słowa w trakcie ----
ek = Ekran(el("Dalej"))
ek.skutki["Dalej"] = lambda: ek.za(.4, lambda: ek.dodaj(el("Koniec", "AXStaticText", y=300)))
odp, ak, ile = zadanie("kliknij dalej", ek, "klik „Dalej”\nsprawdź „Koniec”\n= Kliknęłam.", "= Kliknęłam i zostaję tutaj.",
                       w_trakcie=lambda z: (time.sleep(.2), s.wykonaj_zadanie("i zostań tam", time.time())))
sprawdz((odp, ile, "i zostań tam" in tekst(1)), (["Kliknęłam i zostaję tutaj."], 2, True), "dopowiedzenie w trakcie: odpowiedź czeka na nową turę")

# ---- podpowiedź z zamkniętego menu ----
from drzewo import Pozycja  # noqa: E402

ek = Ekran(el("Dalej"))
ek.pozycje = [Pozycja(("Plik", "Eksportuj jako PDF…"), "", True), Pozycja(("Plik", "Zamknij"), "cmd+w", True)]
odp, ak, ile = zadanie("wyeksportuj to do pdf", ek, "klik „Eksportuj jako PDF”\n= Wyeksportowałam.", "menu Plik > Eksportuj jako PDF…\n= Wyeksportowałam.", "OK")
sprawdz(("menu Plik > Eksportuj jako PDF…" in tekst(1), ak), (True, [("menu", "Plik > Eksportuj jako PDF…")]), "nie ma na ekranie, ale jest w menu: model dowiaduje się o tym od razu")

# ---- akcje, które sprawdzają się same ----
atrapa.sowa2.skroty.znajdz_aplikacje = lambda n: ("Notatki", "/Applications/Notatki.app")
s.na_wierzchu = lambda sciezka: True
sprawdz(zadanie("chcę zobaczyć swoje notatki", Ekran(), "otwórz Notatki\n= Otworzyłam Notatki.")[::2], (["Otworzyłam Notatki."], 1), "otwarta aplikacja jest na wierzchu: bez patrzenia na zrzut")
ek = Ekran(el("Notatka", "AXTextArea", w=300, h=90, wartosc=""))
ek.fokus_na = ek.elementy[0]
sprawdz(zadanie("napisz tu mleko", ek, "pisz mleko\n= Napisałam.")[::2], (["Napisałam."], 1), "tekst potwierdzony w polu")
sprawdz(zadanie("nowa karta tam", Ekran(), "skrót cmd+t\n= Otworzyłam.", "OK")[::2], (["Otworzyłam."], 2), "skrót bez sprawdzenia: jak dotąd zrzut i OK")

# ---- czekanie ----
zadanie("poczekaj aż się wczyta", Ekran(), "czekaj 1\n", "= Wczytane.")
sprawdz(obrazy(1), 1, "po czekaj model od razu dostaje zrzut, nie musi o niego prosić")

# ---- skok: zanim zdanie się skończy ----
import skok  # noqa: E402
from sowa2 import Zadanie  # noqa: E402

s.drzewo = Ekran(el("Szukaj", "AXSearchField", x=200, y=40, w=100, h=20), el("Usuń", x=400, y=40), el("Wi-Fi", "AXSwitch", x=500, y=40))
pd = skok.Podejscie("wyszukaj na tej stronie", False)
pd.zgadl("~ wyszukaj na tej stronie coś *")
zp = Zadanie("wyszukaj na tej stronie", time.time(), podejscie=pd)
zp.pewne = True


def wczesnie(linia):
    zp.podejscie.wczesniej.clear()
    return s.moze_teraz(zp, *linie.rozbierz(linia))


sprawdz([wczesnie(x) for x in ("klik „Szukaj”", "klik „Usuń”", "klik „Szukaj” cmd", "prawy „Szukaj”", "włącz „Wi-Fi”", "wpisz „Szukaj” = kot", "klik „Nie ma takiego”", "menu Plik > Nowa karta")],
        [True, False, False, False, False, False, False, False], "w trakcie mówienia wolno tylko kliknąć w pole")
sprawdz([wczesnie(x) for x in ("klik „Szukaj” albo „Search”", "klik „Search” albo „Szukaj”", "klik „Usuń” albo „Kasuj”")], [True, False, False], "przy kilku nazwach liczy się tylko pierwsza: „Search” może być niżej, w stopce strony")
s.wyceluj(zp, None, dict(linie.rozbierz("klik „Usuń” albo „Kasuj”")[1]))
sprawdz([d for n, d in s.ekran if n == "celuje"][-1:], [{"x": 400, "y": 40, "w": 80, "h": 24}], "źrenica wisi przy celu podanym nazwą")
sprawdz(zp.wycelowane, True, "i wiadomo, że trzeba ją potem zdjąć")

# ---- koniec tury ----
def pokazana(*t): return "zakoncz", [{"type": "text", "text": x} for x in t], False


klik = "klik_nazwa", [{"type": "text", "text": "Kliknięte."}], False
sprawdz([PRAWDZIWY._koniec(w) for w in ([], [pokazana("Odpowiedź pokazana.")], [klik, pokazana("Odpowiedź pokazana.")], [klik, pokazana("Odpowiedź pokazana i sprawdzona.")])],
        [True, True, False, True], "kiedy nie ma już o co pytać modelu")
sprawdz([PRAWDZIWY._koniec(w) for w in ([pokazana("Odpowiedź pokazana.", "Mikrofon usłyszał")], [klik, pokazana("Odpowiedź pokazana i sprawdzona.", "Mikrofon usłyszał")])],
        [False, False], "zdanie powiedziane w ostatniej chwili nie ginie")

# ---- tryb łagodny: tak idzie odruch ----
import po_nazwie  # noqa: E402
import rece  # noqa: E402
from anthropic.tools import ToolError  # noqa: E402


def lagodnie(ek, *linie_, miejsce=None):
    """Te kroki bez pytania modelu. Zwraca (co zrobiły ręce, komunikat, czy widać skutek)."""
    for n in ("klik", "klawisze", "pisz", "wklej"):
        setattr(rece, n, getattr(ek, n))
    po_nazwie.dostepnosc.fokus, s.drzewo = ek.fokus, ek
    z = Zadanie("próba", time.time())
    pulpit = atrapa.sowa2.Pulpit(s, z, confirm=lambda k: True)
    w = atrapa.sowa2.narzedzia.Wykonawca(s, z, pulpit, [])
    w.po_nazwie.scisle = w.po_nazwie.lagodnie = True
    w.po_nazwie.s.miejsce = miejsce
    try:
        for l in linie_:
            w.zrob(*linie.rozbierz(l))
    except ToolError as b:
        return list(ek.dziennik), str(b), None
    return list(ek.dziennik), "", w.po_nazwie.skutek(.4)


def pole(nazwa, rola="AXTextArea"):
    ek = Ekran(el(nazwa, rola, w=300, h=40, wartosc=""))
    ek.fokus_na = ek.elementy[0]
    return ek


for ek, linia, ma, opis in [
    (Ekran(el("Wyślij, Return")), "klik „Wyślij”", [], "prawdziwa nazwa przycisku jest poważna"),
    (Ekran(el("Zamknij kartę")), "klik „Zamknij kartę”", [], "zamykanie też"),
    (Ekran(el("Zadania, wyślij raport szefowi", "AXRow", w_wierszu=(1,))), "klik „Zadania”", [("klik", "Zadania, wyślij raport szefowi")], "w wierszu listy liczy się tytuł, a nie treść obok"),
    (pole("Wiadomość"), "wpisz „Wiadomość” = cześć\\n", [], "Enter w polu wiadomości"),
    (pole("Wiadomość"), "pisz cześć\\n", [], "to samo bez nazwy pola"),
    (pole("Wiadomość"), "skrót Return", [], "sam Enter"),
    (pole("Szukaj w sieci", "AXTextField"), "pisz kot\\n", [("pisz", "kot\n")], "Enter w szukaniu wolno"),
    (pole("Wiadomość"), "skrót space", [], "spacja w polu to tekst, a nie pauza"),
    (Ekran(el("Film", "AXGroup", w=900, h=600)), "skrót space", [("skrót", "space")], "spacja na filmie wolno"),
]:
    ak, kom, _ = lagodnie(ek, linia)
    sprawdz((ak, bool(kom)), (ma, not ma), f"odruch: {opis} ({linia}: {kom[:90]})")
ek = Ekran(el("Zniszcz"))
ek.pozycje = [Pozycja(("Plik", "Usuń projekt"), "", True), Pozycja(("Widok", "Powiększ"), "", True)]
sprawdz((lagodnie(ek, "menu Plik > Usuń projekt")[0], lagodnie(ek, "menu Widok > Powiększ")[0]), ([], [("menu", "Widok > Powiększ")]), "odruch: w menu też")
ek = Ekran(el("Dalej"))
sprawdz(lagodnie(ek, "klik „Dalej”")[2], False, "klik, po którym nic się nie zmieniło: skutku nie widać")
ek = Ekran(el("Dalej"))
ek.skutki["Dalej"] = lambda: ek.za(.2, lambda: ek.dodaj(el("Krok drugi", "AXStaticText", y=300)))
sprawdz(lagodnie(ek, "klik „Dalej”")[2], True, "skutek, który przychodzi po chwili, widać")

# ---- krok w swoim miejscu ----
t = time.time()
ek = pole("Szukaj", "AXTextField")
ak, kom, _ = lagodnie(ek, "pisz kot", miejsce=("Safari", ""))
sprawdz((ak, "Safari" in kom and "Próbna" in kom), ([], True), f"tekst należy do innej aplikacji: nic nie wpisane ({kom})")
ek = pole("Szukaj", "AXTextField")
ek.za(.3, lambda: setattr(ek, "aplikacja", "Safari"))
sprawdz(lagodnie(ek, "skrót cmd+l", miejsce=("Safari", ""))[0], [("skrót", "cmd+l")], "na swoją aplikację chwilę czeka")
ek = Ekran(el("A"))
ek.pozycje = [Pozycja(("Widok", "Powiększ"), "", True)]
sprawdz(lagodnie(ek, "menu Widok > Powiększ", miejsce=("Safari", ""))[0], [], "pozycja menu innej aplikacji: nie rusza")
s.ekran.clear()

# ---- „stop” w trakcie szukania ----
ETAPY = ["poza_widokiem", "inne_programy", "z_obrazu", "menu"]


def szukane(linia, kiedy):
    """Po kolei etapy szukania rzeczy, której nie ma. „Stop” pada w trakcie tego jednego."""
    ek, bylo = Ekran(el("A")), []

    def etap(n):
        def szukaj(*a, tylko=None, **k):
            bylo.append(n)
            if tylko:
                tylko("Plik")
            if n == kiedy and bylo.count(n) == 1:
                s.przerwij(s.zadanie, "„stop”")
            return []
        return szukaj
    for n in ETAPY:
        setattr(ek, n, etap(n))
    zadanie("zrób coś", ek, linia)
    return bylo


for i, n in enumerate(ETAPY):
    sprawdz(szukane("klik „Eksportuj”", n), ETAPY[:i + 1], f"„stop” w trakcie etapu {n}: następny już nie rusza")
sprawdz(szukane("menu Plik > Eksportuj", "menu"), ["menu"], "nie czyta też menu drugi raz, żeby powiedzieć, jakie są")
ek, menu = Ekran(el("A")), []


def dlugie_menu(pid=0, tylko=None, limit_s=3.0):
    for n in ("Plik", "Edycja", "Widok"):
        if tylko(n):
            menu.append(n)
        if n == "Edycja":
            s.przerwij(s.zadanie, "„stop”")
    return []


ek.menu = dlugie_menu
zadanie("zrób coś", ek, "klik „Eksportuj”")
sprawdz(menu, ["Plik", "Edycja"], "długie menu przestaje czytać w połowie")
s.ekran.clear()

# ---- kilka możliwych nazw ----
def linie_sladu(): return [k["linia"] for k in zadanie.z.slad.kroki] if zadanie.z.slad else None


ek = Ekran(el("Notatki"), aplikacja="Wiadomości")
ek.skutki["Notatki"] = lambda: ek.dodaj(el("Anna Kowalska", "AXStaticText", y=200, w_wierszu=(1,)), el("Wiadomość", "AXTextField", x=300, y=700, w=400), el("Wyślij", x=720, y=700))
ek.skutki["Anna Kowalska"] = lambda: ek.dodaj(el("Anna Kowalska", "AXHeading", x=300, y=20))
ek.skutki["Wyślij"] = lambda: (setattr(ek.jest("Wiadomość"), "wartosc", ""), ek.dodaj(el("Będę o 8", "AXStaticText", x=300, y=300)))
odp, ak, ile = zadanie("napisz do Ani Kowalskiej, że będę o 8, i wyślij", ek, "klik „Notatki”\nklik „Ania Kowalska” albo „Anna Kowalska”\nwpisz „Message” albo „Wiadomość” = Będę o 8\nklik „Send” albo „Wyślij”\nsprawdź „Będę o 8”\n= Wysłałam.", w_trakcie=odpowiedz("tak"))
sprawdz(odpowiedz.pytanie, "Kliknąć „Wyślij”?", "pyta o przycisk, który naprawdę tam jest")
sprawdz((odp, [a for a in ak if a[0] == "klik"], ile), (["Wysłałam."], [("klik", "Notatki"), ("klik", "Anna Kowalska"), ("klik", "Wiadomość"), ("klik", "Wyślij")], 1), "zgadnięta osoba, pole i przycisk mają inne nazwy, a cała droga i tak idzie w jednej turze")
if zadanie.z.slad:
    sprawdz(linie_sladu()[1:4], ["klik „Anna Kowalska”", "wpisz „Wiadomość” = Będę o 8", "klik „Wyślij”"], "w śladzie zostaje tylko to, co naprawdę kliknięte")
    import tajemnice  # noqa: E402
    ek = Ekran(el("Klucz sieci", "AXTextField", w=300))
    odp, _, _ = zadanie("wpisz tam kotekburek", ek, "wpisz „Klucz sieci” albo „Hasło” = kotekburek\n= Wpisałam.")
    cz = tajemnice.oczysc("wpisz tam kotekburek", odp[0], [(k["linia"], k.get("pole", "")) for k in zadanie.z.slad.kroki], [], zadanie.z.slad.proby)
    sprawdz((cz.tajne, "kotekburek" in " ".join([cz.polecenie, *cz.linie])), (True, False), "pole nazywa się inaczej, ale model wziął je za pole hasła: treść nie zostaje nigdzie")
pyt = []
stara_zgoda = s.zgoda_dla_sdk
s.zgoda_dla_sdk = lambda z, p, k: (pyt.append((k.cel, k.ryzyko)), False)[1]
odp, ak, ile = zadanie("idź dalej", Ekran(el("Kup teraz")), "klik „Dalej” albo „Kup teraz”\n= Już.", "= Nie kupuję.")
s.zgoda_dla_sdk = stara_zgoda
sprawdz((pyt, ak), ([("Kup teraz", "nieodwracalne")], []), "o zgodę pyta za to, w co naprawdę trafi, a nie za pierwszą nazwę")
ek = Ekran(el("Dark Mode", "AXCheckBox", wartosc=0))
ek.skutki["Dark Mode"] = lambda: setattr(ek.jest("Dark Mode"), "wartosc", 1)
sprawdz(zadanie("ustaw tryb ciemny", ek, "włącz „Tryb ciemny” albo „Dark Mode”\n= Włączyłam."), (["Włączyłam."], [("klik", "Dark Mode")], 1), "przełącznik pod drugą nazwą")
ek = Ekran(el("File", "AXMenuBarItem", y=0))
ek.pozycje = [Pozycja(("File", "New Tab"), "cmd+t", True)]
ek.skutki["New Tab"] = lambda: ek.dodaj(el("Tab 2", "AXRadioButton", y=40))
sprawdz(zadanie("nowa karta", ek, "menu Plik > Nowa karta albo File > New Tab\nsprawdź „Karta 2” albo „Tab 2”\n= Otworzyłam."), (["Otworzyłam."], [("menu", "File > New Tab")], 1), "menu w innym języku")
if zadanie.z.slad:
    sprawdz(linie_sladu()[0], "menu File > New Tab", "i takie zostaje w śladzie")
odp, ak, ile = zadanie("drukuj", ek, "menu Plik > Drukuj albo File > Print\n= Drukuję.", "= Nie ma drukowania.")
sprawdz((odp, "Nie ma menu „Plik”" in tekst(1), "Nie ma „Print” w menu „File”" in tekst(1)), (["Nie ma drukowania."], True, True), "żadnej z pozycji nie ma: model dowiaduje się o każdej")
ek = Ekran(el("Anuluj"))
ek.pozycje = [Pozycja(("File", "Export"), "cmd+e", True)]
zadanie("eksportuj", ek, "klik „Eksportuj” albo „Export”\n= Już.", "= Jest w menu.")
sprawdz("File > Export" in tekst(1), True, "podpowiedź z zamkniętego menu zna też drugą nazwę")

# ---- co stało na ekranie już wcześniej, to nie skutek ----
def messenger(po_ilu):
    """Po lewej dawne rozmowy. Właściwa osoba przychodzi po chwili: w wynikach szukania albo w panelu nowej wiadomości."""
    szukaj = el("Szukaj", "AXSearchField", 20, 40, 200, 24, wartosc="")
    szukaj.sciezka = (0, 0, 0)
    ek = Ekran(szukaj, el("Nowa wiadomość", x=240, y=40, w=40, sciezka=(0, 0, 1)), el("Anna Kowalska", "AXStaticText", 20, 100, 200, 20, w_wierszu=(0, 0), sciezka=(0, 1, 0)), el("Szef", "AXStaticText", 20, 160, 200, 20, w_wierszu=(0, 1), sciezka=(0, 1, 1)),
               el("Szef", "AXHeading", 400, 20, 300, 30, sciezka=(0, 2, 0)), el("Wiadomość", "AXTextArea", 400, 700, 500, 40, wartosc="", sciezka=(0, 2, 1)), aplikacja="Messenger")
    ek.otwarta = "Szef"

    def otworz(kto):
        def zrob():
            ek.otwarta = kto
            ek.elementy = [e for e in ek.elementy if e.rola != "AXHeading"] + [el(kto, "AXHeading", 400, 20, 300, 30, sciezka=(0, 2, 0))]
        return zrob

    def osoba(): ek.dodaj(el("Ania Kowalska", "AXStaticText", 20, 220, 200, 20, w_wierszu=(0, 2), sciezka=(0, 1, 2)))
    for kto in ("Anna Kowalska", "Ania Kowalska", "Szef"):
        ek.skutki[kto] = otworz(kto)
    ek.skutki["Nowa wiadomość"] = lambda: (otworz("Do:")(), ek.za(po_ilu, osoba))
    pisz = ek.pisz

    def napisz(t, **k):
        pisz(t, **k)
        if ek.fokus_na is szukaj:
            ek.za(po_ilu, osoba)
    ek.pisz = napisz
    return ek


for poczatek in ("wpisz „Szukaj” = Ania Kowalska", "klik „Nowa wiadomość”"):
    for po_ilu in (.5, .8):
        ek = messenger(po_ilu)
        _, ak, _ = zadanie("napisz do Ani Kowalskiej, że będę o 8", ek, poczatek + "\nklik „Ania Kowalska” albo „Anna Kowalska”\nwpisz „Wiadomość” = Będę o 8\n= Napisałam.", "= Nie wyszło.", "= Nie wyszło.")
        sprawdz((("klik", "Anna Kowalska") in ak, ("pisz", "Będę o 8") in ak and ek.otwarta != "Ania Kowalska"), (False, False), f"{poczatek.split()[0]}, osoba po {po_ilu} s: tekst idzie do właściwej osoby albo donikąd ({ek.otwarta})")


ek = messenger(99)
_, ak, _ = zadanie("napisz do Ani Kowalskiej, że będę o 8", ek, "wpisz „Szukaj” = Ania Kowalska\nwpisz „Wiadomość” = Będę o 8\n= Napisałam.", "= Nie wyszło.", "= Nie wyszło.")
sprawdz(("pisz", "Będę o 8") in ak, False, "samo szukanie nie otwiera rozmowy: nie pisze do osoby, która była otwarta wcześniej")


def kontakty(po_ilu, pole, kto="Szef", lista_od_razu=False):
    """Po wpisaniu program sam pokazuje kartę pierwszego wyniku, a „zadzwoń” stoi w tym samym miejscu, co u poprzedniej osoby."""
    pole.sciezka = (0, 0)
    ek = Ekran(pole, aplikacja="Kontakty")
    ek.dzwoni = []

    def karta(kto, lista):
        ek.elementy = [pole, *(el(n, "AXStaticText", 20, 100 + 30 * i, 200, 20, w_wierszu=(0, i), sciezka=(0, 1, i)) for i, n in enumerate(lista)), el(kto, "AXHeading", 400, 40, 300, 30, sciezka=(0, 2, 0)), el("zadzwoń", x=400, y=90, sciezka=(0, 2, 1))]
        ek.skutki["zadzwoń"] = lambda: ek.dzwoni.append(kto)
    karta(kto, ["Ania Kowalska", "Szef", "Tomek Nowak"])
    pisz = ek.pisz
    ek.pisz = lambda t, **k: (pisz(t, **k), lista_od_razu and karta(kto, ["Tomek Nowak"]), ek.za(po_ilu, lambda: karta("Tomek Nowak", ["Tomek Nowak"])))
    return ek


def w_szukaj(): return el("Szukaj", "AXSearchField", 20, 40, 200, 24, wartosc="")


for opis, po_ilu, od_razu in (("karta po 1 s", 1.0, False), ("lista od razu, karta po 0,6 s", .6, True), ("lista od razu, karta po 1,2 s", 1.2, True)):
    for klawisz in ("", "skrót Return\n"):
        ek = kontakty(po_ilu, w_szukaj(), lista_od_razu=od_razu)
        zadanie("zadzwoń do Tomka Nowaka", ek, "wpisz „Szukaj” = Tomek Nowak\n" + klawisz + "klik „zadzwoń”\n= Dzwonię.", "= Nie wyszło.", "= Nie wyszło.")
        sprawdz("Szef" in ek.dzwoni, False, f"{opis}{', po Return' if klawisz else ''}: nie dzwoni do osoby, która była tu wcześniej ({ek.dzwoni})")
ek = kontakty(99, w_szukaj())
zadanie("zadzwoń do Tomka", ek, "wpisz „Szukaj” = Tomek\nklik „zadzwoń”\n= Dzwonię.", "klik „zadzwoń”\n= Dzwonię.", "= Już.")
sprawdz((ek.dzwoni, "było tam już przed ostatnią akcją" in tekst(1)), (["Szef"], True), "karta się nie zmieniła: najpierw patrzy model, a to, co wskaże po obejrzeniu zrzutu, już się dzieje")
ek = kontakty(99, w_szukaj(), kto="Tomek Nowak")
zadanie("zadzwoń do Tomka Nowaka", ek, "wpisz „Szukaj” = Tomek Nowak\nklik „zadzwoń”\n= Dzwonię.", "= Nie wyszło.", "= Nie wyszło.")
sprawdz(ek.dzwoni, ["Tomek Nowak"], "na karcie jest już osoba, której szukamy: dzwoni bez dodatkowej tury")
ek = kontakty(99, w_szukaj(), kto="T. Nowak")
zadanie("zadzwoń do Tomka", ek, "wpisz „Szukaj” = Tomek\nklik „zadzwoń” przy „T. Nowak”\n= Dzwonię.", "= Nie wyszło.", "= Nie wyszło.")
sprawdz(ek.dzwoni, ["T. Nowak"], "model sam powiedział, przy kim: dzwoni")
ek = Ekran(el("Szukaj", "AXSearchField", 20, 40, 200, 24, wartosc="", sciezka=(0, 0, 0)), el("Idź", x=230, y=40, sciezka=(0, 0, 1)), el("Polecane", "AXHeading", y=200, sciezka=(0, 1, 0)), aplikacja="Safari")
ek.skutki["Idź"] = lambda: ek.dodaj(el("Wyniki", "AXHeading", y=300, sciezka=(0, 1, 1)))
odp, ak, ile = zadanie("poszukaj słuchawek", ek, "wpisz „Szukaj” = słuchawki\nklik „Idź”\nsprawdź „Wyniki”\n= Są.", "= Nie wyszło.")
sprawdz((odp, ("klik", "Idź") in ak, ile), (["Są."], True, 1), "przycisk przy samym polu szukania: od razu")


for pole_k in (("Szukaj", "AXSearchField"), ("Nazwisko", "AXTextField")):
    for po_ilu in (.3, .5):
        ek = kontakty(po_ilu, el(*pole_k, 20, 40, 200, 24, wartosc=""))
        zadanie("zadzwoń do Tomka Nowaka", ek, f"wpisz „{pole_k[0]}” = Tomek Nowak\nklik „zadzwoń”\n", "= Już.")
        sprawdz(ek.dzwoni, ["Tomek Nowak"], f"pole „{pole_k[0]}”, karta po {po_ilu} s: dzwoni do tej osoby, a nie do poprzedniej")

edytuj = el("Edytuj", x=600, y=300)
ek = Ekran(el("Faktura 12", "AXHeading"), el("OK", x=500, y=900), edytuj, aplikacja="Safari")
ek.skutki["Edytuj"] = lambda: (setattr(ek, "fokus_na", edytuj), ek.za(.6, lambda: ek.dodaj(el("Zapisz", x=650, y=550, warstwa=2))))
sprawdz(zadanie("zmień tę fakturę", ek, "klik „Edytuj”\nklik „Zapisz” albo „OK”\n", "= Już.")[1], [("klik", "Edytuj"), ("klik", "Zapisz")], "okienko przychodzi po chwili: „OK” z paska ciasteczek go nie uprzedza")

for warstwa in (1, 2):
    ek = Ekran(el("Dodaj adres", x=600, y=300), aplikacja="Safari")
    ek.poza = [el("Zapisz", x=600, y=3000, widoczny=False)]
    ek.skutki["Dodaj adres"] = lambda: ek.dodaj(el("Nowy adres", "AXHeading", 300, 200, 300, 30, warstwa=warstwa), el("OK", x=600, y=500, warstwa=warstwa))
    _, ak, _ = zadanie("dodaj mi tam adres", ek, "klik „Dodaj adres”\nklik „Zapisz” albo „OK”\n= Dodałam.", "= Które?")
    sprawdz((ak, "Nie wiadomo, o które chodzi" in tekst(1)), ([("klik", "Dodaj adres")], True), f"nowe „OK” na wierzchu, a „Zapisz” całej strony niżej: decyduje model (warstwa {warstwa})")

ek = Ekran(el("Zmień adres"), aplikacja="Safari")
ek.skutki["Zmień adres"] = lambda: ek.dodaj(el("Ulica", "AXTextField", 300, 300, 200, wartosc=""), el("OK", x=300, y=400))
ek.skutki["OK"] = lambda: (ek.usun("Ulica", "OK"), ek.dodaj(el("Adres zmieniony", "AXStaticText", y=300)))
wynik = zadanie("zmień adres na Długa 5", ek, "klik „Zmień adres”\nwpisz „Ulica” = Długa 5\nklik „Zapisz” albo „OK”\nsprawdź „Adres zmieniony”\n= Zmieniłam adres.")
sprawdz((wynik[0], wynik[1][-1], wynik[2]), (["Zmieniłam adres."], ("klik", "OK"), 1), "formularz, który otworzył się po drodze: zapasowy przycisk działa i nie kosztuje tury")


# ---- zgoda dotyczy jednej rzeczy ----
def zgoda_po(zmiana):
    """„Tak” pada dopiero po chwili, a w tym czasie na ekranie coś się dzieje."""
    def powiedz(z):
        if atrapa.czekaj(lambda: z.pytanie is not None or z.gotowe.is_set(), 5) and z.pytanie is not None:
            time.sleep(.6)
            zmiana()
            z.pytanie.put(("tak", True))
    return powiedz


def usuwanie(co_innego, linia="klik „Usuń”", *elementy):
    ek = Ekran(*(elementy or (el("Usunąć „raport.pdf”?", "AXStaticText", 200, 200, 300, 20, warstwa=2), el("Usuń", x=300, y=300, warstwa=2))), aplikacja="Safari")
    _, ak, _ = zadanie("wywal ten raport", ek, linia + "\n= Usunęłam.", "= Nie wyszło.", "= Nie wyszło.", w_trakcie=zgoda_po(lambda: co_innego(ek)))
    return [a for a in ak if a[0] in ("klik", "naciśnięte")], "Zanim przyszła zgoda" in tekst(1)


def podmien(tresc, **k):
    def zrob(ek): ek.elementy = [el(tresc, "AXStaticText", 200, 200, 300, 20, warstwa=2), el("Usuń", x=300, y=300, **{"warstwa": 2, **k})]
    return zrob


sprawdz(usuwanie(podmien("Usunąć „umowa.pdf”?")), ([], True), "okienko pyta już o inny plik: zgoda go nie dotyczy")
sprawdz(usuwanie(podmien("Usunąć „raport.pdf”?")), ([("klik", "Usuń")], False), "to samo okienko narysowane od nowa: zgoda jest ważna")


def zniknelo(gdzie):
    def zrob(ek):
        ek.usun("Usuń")
        setattr(ek, gdzie, [el("Usuń", x=300, y=4000, widoczny=False) if gdzie == "poza" else el("Usuń", x=900, y=60, aplikacja="Uwierzytelnianie", warstwa=-1)])
    return zrob


sprawdz([usuwanie(zniknelo(g), "klik „Usuń”", el("Usuń", x=300, y=300))[0] for g in ("poza", "obce")], [[], []], "przycisk zniknął: ten sam napis niżej na stronie albo w okienku systemu to coś innego")
wiersze = lambda *n: [x for i, t in enumerate(n) for x in (el(t, "AXStaticText", 20, 100 + 40 * i, w_wierszu=(0, i)), el("Usuń", x=300, y=100 + 40 * i, w_wierszu=(0, i)))]
sprawdz(usuwanie(lambda ek: setattr(ek, "elementy", wiersze("umowa.pdf")), "klik „Usuń”", *wiersze("raport.pdf")), ([], True), "w tym wierszu stoi już co innego")
sprawdz(usuwanie(lambda ek: setattr(ek, "elementy", wiersze("raport.pdf, 3 min temu")), "klik „Usuń”", *wiersze("raport.pdf, 2 min temu"))[0], [("klik", "Usuń")], "sam zegar w wierszu niczego nie zmienia")
def karta_osoby(kto, *obok, **k): return [el(kto, "AXHeading", 400, 40, 300, 30, sciezka=(0, 2, 0), **k), el("Usuń", x=300, y=300, sciezka=(0, 2, 1), **k), *(el(t, "AXStaticText", 20, 600, 100, 20, sciezka=(0, 1, i), **k) for i, t in enumerate(obok))]


def zmien_na(*elementy): return lambda ek: setattr(ek, "elementy", list(elementy))


sprawdz(usuwanie(zmien_na(*karta_osoby("Szef")), "klik „Usuń”", *karta_osoby("Tomek Nowak")), ([], True), "w czasie pytania otworzyła się karta innej osoby: zgoda jej nie dotyczy")
sprawdz(usuwanie(zmien_na(*karta_osoby("Tomek Nowak", "13 osób", warstwa=0)), "klik „Usuń”", *karta_osoby("Tomek Nowak", "12 osób"))[0], [("klik", "Usuń")], "okno straciło fokus i zmienił się licznik gdzie indziej, a karta jest ta sama: zgoda jest ważna")
czat = lambda *n: [*(el(t, "AXStaticText", 400, 100 + 40 * i, 200, 20, sciezka=(0, 2, i)) for i, t in enumerate(n)), el("Wyślij", x=300, y=300, sciezka=(0, 2, 9))]
sprawdz(usuwanie(zmien_na(*czat("Cześć", "Tomek pisze…")), "klik „Wyślij”", *czat("Cześć"))[0], [("klik", "Wyślij")], "przy wysyłaniu nowy napis w rozmowie nie unieważnia zgody")
s.ekran.clear()

# ---- menu: „albo” we własnej nazwie i jeden odczyt ----
ek, czytane = Ekran(el("Start")), []
ek.pozycje = [Pozycja(("Edycja", "Znajdź"), "", True), Pozycja(("Edycja", "Znajdź albo zamień…"), "", True)]
sprawdz(zadanie("znajdź albo zamień", ek, "menu Edycja > Znajdź albo zamień…\n", "= Już.")[1], [("menu", "Edycja > Znajdź albo zamień…")], "pozycja, która sama ma w nazwie „albo”")
ek.dziennik.clear()
stare_menu = ek.menu
ek.menu = lambda *a, **k: (czytane.append(1), stare_menu(*a, **k))[1]
sprawdz((zadanie("drukuj", ek, "menu Plik > Drukuj albo File > Print albo Edycja > Znajdź\n", "= Już.")[1], len(czytane)), ([("menu", "Edycja > Znajdź")], 1), "kilka ścieżek: menu czyta się raz")
s.ekran.clear()

# ---- menu programu, który dopiero się otwiera ----
class Wstaje(Ekran):
    """Pasek menu już jest, ale na pytania o pozycje program jeszcze nie odpowiada."""
    def menu(self, pid=0, tylko=None, limit_s=3.0):
        self._czas()
        return [p for p in self.pozycje if tylko is None or tylko(p.sciezka[0])] or [n for n in self.pasek if tylko and tylko(n)][:0]


def wstaje(pasek, po=.4, **k):
    ek = Wstaje(el("Bez nazwy", "AXStaticText"), **k)
    ek.pasek = pasek
    ek.za(po, lambda: (setattr(ek, "pozycje", [Pozycja(("TextEdit", "Zakończ TextEdit"), "cmd+q", True), Pozycja(("Plik", "Nowy"), "cmd+n", True)]), setattr(ek, "pasek", ["Apple", "TextEdit", "Plik"])))
    return ek


sprawdz(zadanie("nowy dokument", wstaje(["Apple", "TextEdit", "Plik"]), "menu Plik > Nowy\n", "= Już.")[1], [("menu", "Plik > Nowy")], "menu jest na pasku, ale jeszcze puste: chwilę czekamy")
s.widok_modelu = Ekran(el("Prompt"), aplikacja="Claude").przod()
PRZOD_MODELU, s.zrzuty_na_start = s.zrzuty_na_start, lambda *a, **k: (setattr(s, "widok_modelu", Ekran(el("Prompt"), aplikacja="Claude").przod()), PRZOD_MODELU(*a, **k), setattr(s, "widok_modelu", Ekran(el("Prompt"), aplikacja="Claude").przod()))[1]
sprawdz(zadanie("nowy dokument", wstaje(["Apple"], aplikacja="TextEdit"), "menu Plik > Nowy\n", "= Już.")[1], [("menu", "Plik > Nowy")], "program, którego model jeszcze nie widział: czekamy też na sam pasek")
s.zrzuty_na_start = PRZOD_MODELU
t = time.time()
zadanie("nowy dokument", wstaje(["Apple", "TextEdit"], po=9), "menu Format > Tekst\n", "= Nie ma.")
sprawdz(("Nie ma menu „Format”. Są: „Apple”, „TextEdit”." in tekst(1), silnik.kiedy[1] - silnik.kiedy[0] < 1), (True, True), "a menu, którego w znanym programie nie ma, zgłasza od razu", tekst(1))
zadanie("nowy dokument", wstaje(["Apple", "Plik"], po=9), "menu Plik > Nowy\n", "= Nie ma.")
sprawdz("Menu „Plik” jest na razie puste" in tekst(1), True, "menu dalej puste: model nie czyta, że go nie ma, choć jest na liście", tekst(1))
s.ekran.clear()

# ---- przycisk przesunął się między znalezieniem a klikiem ----
import copy  # noqa: E402
ek = Ekran(el("Pobierz", x=300, y=300))
guzik, ustap = ek.jest("Pobierz"), atrapa.sowa2.Pulpit.ustap
ek.przod = lambda *a, **k: (lambda w: (setattr(w, "elementy", [copy.copy(e) for e in w.elementy]), w)[1])(Ekran.przod(ek))   # jak prawdziwy odczyt: pamięta stare miejsce
ek.ten_sam, ek.ramka, ek.trafiony = lambda e: True, lambda e: guzik.ramka, lambda e, x, y: ek._pod(x, y) is guzik
atrapa.sowa2.Pulpit.ustap = lambda self, *a, **k: (setattr(guzik, "ramka", (300, 420, 80, 24)), ustap(self))[1]   # strona dograła coś nad nim
sprawdz(zadanie("pobierz ten plik", ek, "klik „Pobierz”\n", "= Już.")[1], [("klik", "Pobierz")], "klik idzie tam, gdzie przycisk jest teraz, a nie w puste miejsce po nim", tekst(1))
guzik.ramka, ek.ten_sam = (300, 300, 80, 24), lambda e: guzik.ramka[1] == 300
ek.dziennik.clear()
zadanie("pobierz ten plik", ek, "klik „Pobierz”\n", "= Nie ma.")
sprawdz((ek.dziennik, "BŁĄD" in tekst(1)), ([], True), "przesunięty uchwyt pokazuje już co innego: bez klikania", tekst(1))
atrapa.sowa2.Pulpit.ustap = ustap


# długa lista podstawia w stare wiersze nowe rzeczy, a „Usuń” z cudzego wiersza też nazywa się „Usuń”
def w_liscie(nazwa, czyj_potem, widoczny=True, podpis_widoczny=True, rola="AXButton", podpisany=True, odsloni=True, linia=""):
    """Rzecz w wierszu Tomka, który przesuwa się tuż przed klikiem: sam albo dlatego, że trzeba było do niej przewinąć."""
    ek = Ekran(el("Tomek", "AXStaticText", x=20, y=300, w_wierszu=(1,)), el(nazwa, rola, x=300, y=300, w_wierszu=(1,)))
    kto, co = ek.jest("Tomek"), ek.jest(nazwa)
    co.widoczny, kto.widoczny = widoczny, podpis_widoczny
    co.wartosc = "" if rola == "AXTextField" else None
    if not podpisany:
        kto.nazwa = czyj_potem = ""

    def przesun():
        co.ramka, kto.ramka, kto.nazwa, co.widoczny = (300, 420, 80, 24), (20, 420, 80, 24), czyj_potem, odsloni

    def przod(*a, **k):
        w = Ekran.przod(ek)
        w.elementy = [copy.copy(e) for e in w.elementy]
        for stary, nowy in zip(ek.elementy, w.elementy):
            nowy.el = stary   # uchwyt zostaje ten sam, choć pokazuje już co innego
        return w
    ek.przod, ek.ten_sam, ek.ramka, ek.trafiony = przod, lambda e: e.el.nazwa == e.nazwa, lambda e: e.el.ramka, lambda e, x, y: ek._pod(x, y) is e.el
    ek.pokaz = lambda e: (przesun(), True)[1]
    ek.nacisnij = lambda e: ek.dziennik.append(("naciśnięte", e.nazwa)) or True
    atrapa.sowa2.Pulpit.ustap = lambda self, *a, **k: (przesun() if widoczny else None, ustap(self))[1]
    zadanie(f"{nazwa.lower()} Tomka", ek, linia or f"klik „{nazwa}”\n", "= Już.", w_trakcie=odpowiedz("tak") if nazwa == "Usuń" else None)
    atrapa.sowa2.Pulpit.ustap = ustap
    return ek.dziennik, "dotyczy już czegoś innego" in tekst(1)


for nazwa in ("Usuń", "Odtwórz"):
    sprawdz(w_liscie(nazwa, "Tomek"), ([("klik", nazwa)], False), f"„{nazwa}” w wierszu, który się przesunął: klik idzie za nim")
    sprawdz(w_liscie(nazwa, "Ania"), ([], True), f"„{nazwa}” pokazuje teraz wiersz kogoś innego: bez klikania")
sprawdz(w_liscie("Usuń", "Tomek", widoczny=False), ([("klik", "Usuń")], False), "do przycisku trzeba było przewinąć: dalej ten sam wiersz")
sprawdz(w_liscie("Usuń", "Ania", widoczny=False), ([], True), "a gdy po przewinięciu to już inny wiersz, nie klika go ani myszą, ani bez niej")
sprawdz([w_liscie(n, "Ania", widoczny=False, podpis_widoczny=False) for n in ("Usuń", "Odtwórz")], [([], True)] * 2, "cały wiersz był poza widokiem: i tak wiadomo, czyj to przycisk")
sprawdz(w_liscie("Usuń", "Tomek", widoczny=False, podpis_widoczny=False), ([("klik", "Usuń")], False), "a gdy to dalej ten sam, klika")
sprawdz([w_liscie("Usuń", kto, widoczny=False, odsloni=False) for kto in ("Tomek", "Ania")], [([("naciśnięte", "Usuń")], False), ([], True)], "przewinięte, ale zasłonięte: bez myszy też tylko ten sam wiersz")
sprawdz([w_liscie("Usuń", kto, rola="AXStaticText") for kto in ("Tomek", "Ania")], [([("klik", "Usuń")], False), ([], True)], "„Usuń”, które jest zwykłym napisem, tak samo")
sprawdz([w_liscie(n, "", podpisany=False) for n in ("Usuń", "Odtwórz")], [([], True), ([("klik", "Odtwórz")], False)], "wiersz bez żadnego napisu: tego, co kasuje, po przesunięciu nie klika na słowo")
sprawdz([w_liscie("Ilość", kto, rola="AXTextField", linia="wpisz „Ilość” = 3\n")[1] for kto in ("Tomek", "Ania")], [False, True], "pole w wierszu: nie wpisuje komuś innemu")


def wiersze(*obok, linia="klik „Usuń”\n", rola="AXButton", w_czasie=lambda ek: None, rusz=False):
    """Wiersz, którego napisów nie widać w odczycie ekranu, bo są poza widokiem: zna je tylko program zapytany wprost."""
    co = el("Ilość" if rola == "AXTextField" else "Usuń", rola, x=300, y=300, w_wierszu=(1,), wartosc="" if rola == "AXTextField" else None, widoczny=not rusz and rola != "AXTextField")
    ek = Ekran(co)
    ek.wiersz = lambda e: None if obok[0].nazwa == "?" else [co, *obok]
    stare_ustaw, stare_pokaz = ek.ustaw_fokus, ek.pokaz
    ek.ustaw_fokus = lambda e: (w_czasie(ek) if not rusz else None, stare_ustaw(e))[1]
    ek.pokaz = lambda e: (w_czasie(ek), stare_pokaz(e))[1]

    def zgoda(z):
        if atrapa.czekaj(lambda: z.pytanie is not None or z.gotowe.is_set(), 5) and z.pytanie is not None:
            if not rusz:
                time.sleep(.6)
                w_czasie(ek)
            z.pytanie.put(("tak", True))
    zadanie("skasuj Tomka", ek, linia, "= Już.", w_trakcie=zgoda if rola == "AXButton" else None)
    return [a for a in ek.dziennik if a[0] in ("klik", "naciśnięte", "pisz", "wklej")], "dotyczy już czegoś innego" in tekst(1)


def podpis(kto): return el(kto, "AXStaticText", x=20, y=2300, w_wierszu=(1,), widoczny=False)
def zmien_na(e, kto): return lambda ek: setattr(e, "nazwa", kto)


kto = podpis("Tomek")
sprawdz(wiersze(kto), ([("klik", "Usuń")], False), "zgoda, a wiersz przez ten czas ten sam: klika")
kto = podpis("Tomek")
sprawdz(wiersze(kto, w_czasie=zmien_na(kto, "Ania")), ([], True), "w czasie pytania pod ten sam przycisk podstawił się czyjś inny wiersz, choć jego napisu nie widać: zgoda nie była na niego")
kto, dopisek = podpis("Tomek"), podpis("")
sprawdz(wiersze(kto, dopisek, w_czasie=zmien_na(dopisek, "Umowa")), ([], True), "przy kasowaniu wiersz ma się zgadzać co do słowa, a nie tylko zawierać tamto")
sprawdz(wiersze(el("Edytuj", x=20, y=300, w_wierszu=(1,)), rusz=True), ([], True), "sąsiednie „Edytuj” ma każdy wiersz, więc niczego nie dowodzi")
sprawdz(wiersze(el("?", "AXStaticText"), rusz=True), ([], True), "program nie odpowiedział do końca: po przewinięciu nie kasuje na słowo")
kto = podpis("Tomek")
sprawdz(wiersze(kto, linia="wpisz „Ilość” = 3\n", rola="AXTextField", w_czasie=zmien_na(kto, "Ania")), ([], True), "kursor postawiony bez myszy, a wiersz się podmienił: nic nie wpisuje")
kto = podpis("Tomek")
sprawdz(len(wiersze(kto, linia="wpisz „Ilość” = 3\n", rola="AXTextField")[0]), 1, "a gdy to dalej ten wiersz, wpisuje")
# zdjęcie z przyciskiem i bez żadnego napisu: wiersza nie da się nazwać, ale „tak” pada, gdy użytkownik na niego patrzy, a kursor na nim stoi
bez_napisu = lambda: el("", "AXImage", x=20, y=300, w_wierszu=(1,))  # noqa: E731
sprawdz(wiersze(bez_napisu()), ([("klik", "Usuń")], False), "wiersz bez napisu, widoczny i w tym samym miejscu: zgoda wystarcza")
nieznany = podpis("")
sprawdz(wiersze(nieznany, w_czasie=zmien_na(nieznany, "Umowa")), ([], True), "a gdy w czasie pytania pojawił się w nim napis, to może być już inny")


def samo_przycisk(nazwa, kto_potem, *obok, napis=""):
    """Lista, w której i osoba, i czynność są przyciskami. napis: to, co stoi przy każdym („Dostępny”)."""
    osoba = el("Anna Kowalska", x=20, y=300, w_wierszu=(1,)) if obok else None
    co = el(nazwa, x=300, y=300, w_wierszu=(1,), widoczny=False)
    ek = Ekran(co, *([osoba] if osoba else []), *([el(napis, "AXStaticText", x=200, y=300, w_wierszu=(1,))] if napis else []))
    stare_pokaz = ek.pokaz
    ek.pokaz = lambda e: (osoba and setattr(osoba, "nazwa", kto_potem), stare_pokaz(e))[1]
    zadanie(f"{nazwa} do Anny", ek, f"klik „{nazwa}”\n", "= Już.", w_trakcie=None)
    return [a for a in ek.dziennik if a[0] in ("klik", "naciśnięte")], "dotyczy już czegoś innego" in tekst(1)


sprawdz([samo_przycisk("Odtwórz", k, 1) for k in ("Anna Kowalska", "Jan Nowak")], [([("klik", "Odtwórz")], False), ([], True)], "gdy w wierszu są same przyciski, poznaje go po nich")
sprawdz([samo_przycisk("Zadzwoń", k, 1, napis="Dostępny") for k in ("Anna Kowalska", "Jan Nowak")], [([("klik", "Zadzwoń")], False), ([], True)], "napis wspólny dla wszystkich niczego nie dowodzi, gdy osoba jest przyciskiem i to już kto inny")
sprawdz([samo_przycisk(n, "") for n in ("Zadzwoń", "Odtwórz")], [([], True), ([("klik", "Odtwórz")], False)], "wiersz bez niczego: po przewinięciu nie dzwoni na słowo, a odtworzyć może")
s.ekran.clear()

# ---- zrzut, gdy szukanie widziało już, że ekran stoi ----
import types  # noqa: E402
from przebieg import USPOKOJ  # noqa: E402


def czas_zrzutu(odczekane, ruch=0):
    z = Zadanie("próba", time.time())
    pulpit = atrapa.sowa2.Pulpit(s, z, confirm=lambda k: True)
    pulpit.uspokoj = types.MethodType(USPOKOJ, pulpit)
    oko = pulpit.oko = atrapa.Oko()
    pulpit.klatka_dla_modelu()
    stara, oko.jasnosc = oko.klatka, 90

    def klatka(ekran=None):
        oko.jasnosc += ruch
        return stara()
    oko.klatka = klatka
    if odczekane is not None:
        pulpit.szukacz = types.SimpleNamespace(odczekane=lambda: odczekane)
    t = time.time()
    pulpit.odczekaj()
    return round(time.time() - t, 2)


t1, t2, t3, t4 = czas_zrzutu(True), czas_zrzutu(False), czas_zrzutu(None), czas_zrzutu(True, ruch=40)
sprawdz((t1 <= .2, t2 >= .3, t3 >= .3), (True, True, True), f"zrzut po odczekanym szukaniu od razu, inaczej jak dotąd ({t1}, {t2}, {t3} s)")
sprawdz(.2 <= t4 <= .5, True, f"obraz jest jeszcze w ruchu: chwilę czeka mimo to ({t4} s)")
z = Zadanie("próba", time.time())
pulpit = atrapa.sowa2.Pulpit(s, z, confirm=lambda k: True)
sprawdz(pulpit.szukacz, None, "bez pracy po nazwach zrzut czeka jak dotąd")
w = atrapa.sowa2.narzedzia.Wykonawca(s, z, pulpit, [])
sprawdz(pulpit.szukacz is w.po_nazwie.s, True, "zrzut pyta to samo szukanie, które przed chwilą patrzyło")

# ---- wyłącznik ----
linie.PO_NAZWACH = False
odp, _, ile = zadanie("chcę teraz zobaczyć swoje notatki", Ekran(), "otwórz Notatki\n= Otworzyłam Notatki.", "OK")
sprawdz((odp, ile), (["Otworzyłam Notatki."], 2), "SOWA_NAZWY=0: wszystko jak dotąd")
linie.PO_NAZWACH = True

sprawdz([x for x in atrapa.RUCHY if x not in ("open", "przesun")], [], "test niczego nie dotknął")
print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
