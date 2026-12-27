"""Drogi, które działają wszędzie, uczciwe liczenie ich sukcesów i pudeł oraz to, co wolno zapamiętać. Każdy punkt to błąd z dzienników z 22-24.12.2026."""
import json
import os
import sys
import time

from przebieg import BLEDY, s, silnik, sowa2, sprawdz, zadanie, tekst

import doswiadczenie
import tajemnice
from drzewo import Pozycja
from udawany_ekran import Ekran, el

baza, dosw = s.dosw.baza, s.dosw


def czysto():
    for d in baza.drogi():
        baza.usun_droge(d.numer)
    baza.nauczone([n for n, _ in baza.kolejka_nauki(1000)])


def safari(strona):
    ek = Ekran(el("Strona", "AXStaticText", y=300), aplikacja="Safari")
    ek.strona = strona
    ek.skutki["cmd+t"] = lambda: ek.dodaj(el("Start Page", "AXStaticText", y=330))
    ek.skutki["cmd+w"] = lambda: (ek.usun("Strona"), ek.dodaj(el("Inna karta", "AXStaticText", y=300)))
    return ek


def ucz(**p):
    pytan = []
    dosw.raz = lambda *a: (pytan.append(1), json.dumps([{"zadanie": 1, "droga": None, "jak_droga": None, "wartosci": [], "fakty": [], **p}]))[1]
    dosw.ucz_sie()
    return len(pytan)


def przepis(nazwa, kroki, lagodna=False, wartosci=()):
    return {"nazwa": nazwa, "parametry": ["wartość"] * len(wartosci), "kroki": kroki, "odpowiedz": "Zrobione.", "wartosci": list(wartosci), "lagodna": lagodna}


baza.zapisz_menu("Safari", [("File > New Tab", "cmd+t"), ("File > Close Tab", "cmd+w")])

czysto()
zadanie("nowa karta", safari("a.pl"), "skrót cmd+t\n= Otworzyłam nową kartę.", "OK")
ucz(droga=przepis("Nowa karta w Safari", ["skrót cmd+t"], True))
sprawdz([(d.stan, d.udane) for d in baza.drogi()], [("pewna", 1)], "zadanie, z którego powstała droga, było jej potwierdzonym przejściem")
sprawdz(zadanie("nowa karta", safari("a.pl"))[2], 0, "drugi raz te same słowa: bez pytania modelu")

czysto()
zadanie("zamknij kartę", safari("a.pl"), "skrót cmd+w\n= Zamknęłam kartę.", "OK")
ucz(droga=przepis("Zamknięcie karty w Safari", ["skrót cmd+w"]))
nr = baza.drogi()[0].numer
_, ak, tur = zadanie("zamknij kartę", safari("b.pl"))
sprawdz((ak, tur), ([("skrót", "cmd+w")], 0), "skrót z menu programu działa na każdej stronie, a o zamknięcie karty nie trzeba pytać modelu")
_, ak, tur = zadanie("zamknij tę stronę z przepisem, bo już ugotowane", safari("c.pl"), f"umiem {nr}", "OK", "OK")
sprawdz((ak, tur), ([("skrót", "cmd+w")], 1), "innymi słowami drogę wybiera model, też na innej stronie")

czysto()
baza.dodaj_droge("Zamknięcie karty", [], ["skrót cmd+w"], "", "Safari", "a.pl", [["Safari", "a.pl"]])   # tak zapisana jest dziś droga 22
sprawdz("tylko na" in dosw.system(), False, "stara droga ze skrótem z menu: lista nie zawęża jej do strony")
zadanie("zamknij kartę", safari("b.pl"), "skrót cmd+w\n= Zamknęłam kartę.", "OK")
ucz(droga=przepis("Zamknięcie karty w Safari", ["skrót cmd+w"]))
sprawdz(([d.udane for d in baza.drogi()], [z.wzor for z in baza.zdania()]), ([1], ["zamknij karte"]), "ta sama droga zrobiona na innej stronie to jej drugie przejście, a nie druga droga")
baza.dodaj_droge("Zamknięcie karty", [], ["skrót cmd+w"], "", "Safari", "c.pl", [["Safari", "c.pl"]])
sprawdz((len(baza.drogi()), dosw.system().count("Zamknięcie karty")), (2, 1), "a dwie takie same sprzed tej zmiany model widzi jako jedną")

czysto()
nr = baza.dodaj_droge("Pytanie na a.pl", [], ["klik „Wyślij”"], "Wysłane.", "Safari", "a.pl")
zadanie("wyślij to", safari("b.pl"), f"umiem {nr}", "= Nie wyszło.")
sprawdz(("tylko na a.pl" in dosw.system(), "stanęła" in (zadanie.z.katalog / "przebieg.txt").read_text()), (True, True), "model wie, gdzie droga działa, a w przebiegu stoi, czemu stanęła")

czysto()
nr = baza.dodaj_droge("Nowy folder", [], ["klik „New Folder”"], "Założyłam folder.", "Claude", "")
for _ in range(2):
    ek = Ekran(el("New Folder"), aplikacja="Claude")
    ek.skutki["New Folder"] = lambda: ek.dodaj(el("Trust", x=300))
    ek.skutki["Trust"] = lambda: (ek.usun("Trust"), ek.dodaj(el("Gotowy", "AXStaticText", y=300)))
    zadanie("załóż nowy folder i zaufaj", ek, f"umiem {nr}", "klik „Trust”\n= Założyłam folder.", "OK")
sprawdz((baza.droga(nr).stan, baza.droga(nr).pudla), ("probna", 0), "dalszy ciąg polecenia po całej drodze to nie jej pudło")

czysto()
sowa2.skroty.znajdz_aplikacje = lambda n: (n, f"/Applications/{n}.app")
otwarte = []
sowa2.subprocess.run = lambda a, **k: (otwarte.append(a[-1]), setattr(s.drzewo, "aplikacja", a[-1].rsplit("/", 1)[-1][:-4]))
s.na_wierzchu = lambda sciezka: True
zadanie("zobaczmy Notes", Ekran(el("X"), aplikacja="Finder"), "otwórz Notes\n= Jesteś w Notes.", "OK")
sprawdz(baza.kolejka_nauki(), [], "samo otwarcie aplikacji nie idzie do nauki")

nr = baza.dodaj_droge("Zamknięcie aplikacji {1}", ["aplikacja"], ["menu {1} > Quit {1}"], "Zamknęłam {1}.", "Notes", "", [["Notes", ""]])
ek = Ekran(el("5"), aplikacja="Calculator")
ek.pozycje = [Pozycja(("Calculator", "Quit Calculator"), "cmd+q", True)]
otwarte.clear()
s.potwierdz = lambda *a: True
zadanie("zamknij kalkulator", ek, f"umiem {nr} | Calculator", "OK", "OK")
sprawdz((otwarte, ("menu", "Calculator > Quit Calculator") in ek.dziennik), ([], True), "program z nazwy drogi, a nie ten, w którym powstała")

czysto()
nr = baza.dodaj_droge("Wpisanie zlecenia", [], ["klik „Prompt”"], "Wpisałam zlecenie. Wysłać?", "Claude", "")
baza.wynik_drogi(nr, True)
zadanie("wpisz to zlecenie w nowym czacie", Ekran(el("Prompt", "AXTextArea", wartosc=""), aplikacja="Claude"), f"umiem {nr}", "OK")
silnik.rundy, silnik.pytania = ["= Dobrze, czekam."], []
z = s.wykonaj_zadanie("Nie, jeszcze coś dopiszę", time.time())
z.gotowe.wait(5); time.sleep(.1)
sprawdz([x.wzor for x in baza.zdania()], ["wpisz to zlecenie w nowym czacie"], "odpowiedź na pytanie Sowy nie kasuje wyuczonych słów")

czysto()


def szukaj_na(napis):
    ek = Ekran(el("Szukaj", "AXSearchField", wartosc=""), aplikacja="Sklep")
    ek.skutki["enter"] = lambda: ek.dodaj(el(napis, "AXStaticText", y=300))
    ek.skutki["Otwórz listę"] = lambda: ek.dodaj(el(napis, "AXStaticText", y=300))
    ek.dodaj(el("Otwórz listę", y=200))
    return ek


def pierwsze(kroki, parametry, polecenie, linia, napis):
    """Ile razy trzeba było pytać model, gdy droga idzie pierwszy raz, i co usłyszał użytkownik."""
    czysto()
    nr = baza.dodaj_droge("Lista w Sklepie", parametry, kroki, "Znalazłam {1}." if parametry else "Otworzyłam listę.", "Sklep", "")
    odp, _, tur = zadanie(polecenie, szukaj_na(napis), linia.format(nr), "OK", "OK")
    return tur, odp[-1:], baza.droga(nr).stan


sprawdz(pierwsze(["klik „Otwórz listę”", "sprawdź „Faktury”"], [], "pokaż mi tę listę", "umiem {}", "Faktury"), (1, ["Otworzyłam listę."], "pewna"),
        "droga bez danych, która sama sprawdziła swój napis, nie czeka za pierwszym razem na „OK” modelu")
sprawdz(pierwsze(["klik „Otwórz listę”"], [], "pokaż mi tę listę", "umiem {}", "Faktury"), (2, ["Otworzyłam listę."], "pewna"), "a bez takiego napisu dalej ogląda ją model")
sprawdz(pierwsze(["wpisz „Szukaj” = {1}", "skrót enter", "sprawdź „{1}”"], ["czego"], "znajdź kawę mieloną", "umiem {} | kawa mielona", "kawa mielona"), (1, ["Znalazłam „kawa mielona”."], "pewna"),
        "z danymi: napis mówi o tej nowej wartości, więc wystarcza")
sprawdz(pierwsze(["wpisz „Szukaj” = {1}", "skrót enter", "sprawdź „Wyniki”"], ["czego"], "znajdź kawę mieloną", "umiem {} | kawa mielona", "Wyniki"), (2, ["Znalazłam „kawa mielona”."], "pewna"),
        "ogólny napis nie mówi, czy to wyniki dla tej wartości")
print("--- program po akcji przez chwilę nic nie pokazuje")


def nowa_karta(slepa_s, potem=("Privacy Report",), kroki=("skrót cmd+t", "sprawdź „Privacy Report”"), *rundy):
    """Safari po cmd+t: elementy już są, ale żaden nie jest jeszcze widoczny. 27.12.2026 droga stanęła tu z „Program nie pokazuje żadnych nazw”."""
    czysto()
    nr = baza.dodaj_droge("Nowa karta w Safari", [], list(kroki), "Otworzyłam nową kartę.", "Safari", "")
    baza.wynik_drogi(nr, True)
    ek = Ekran(el("Stara strona", "AXStaticText"), el("Podziel się", y=200), aplikacja="Safari")

    def skrot():
        ek.elementy = [el("Privacy Report", "AXStaticText", widoczny=False), el("Ulubione", "AXStaticText", y=200, widoczny=False)]
        if slepa_s is not None:
            ek.za(slepa_s, lambda: setattr(ek, "elementy", [el(n, "AXStaticText", y=100 + 60 * i) for i, n in enumerate(potem)]))
    ek.skutki["cmd+t"] = skrot
    odp, ak, tur = zadanie("otwórz mi nową kartę", ek, f"umiem {nr}", *(rundy or ("OK", "OK")))
    d = baza.droga(nr)
    return tur, odp[-1:], d.udane, d.pudla


sprawdz(nowa_karta(1.6), (1, ["Otworzyłam nową kartę."], 2, 0), "czeka, aż program znowu coś pokaże, i nie pyta modelu")
sprawdz(nowa_karta(None), (2, ["Otworzyłam nową kartę."], 2, 0), "dalej nic nie pokazuje: wynik ocenia model na zrzucie, a droga nie dostaje pudła")
sprawdz(nowa_karta(None, (), ("skrót cmd+t", "sprawdź „Privacy Report”"), "= Karta się nie otworzyła.", "OK")[2:], (1, 1), "a gdy model widzi, że nie wyszło, to jest pudło")
sprawdz(nowa_karta(.3, ("Brak połączenia",), ("skrót cmd+t", "sprawdź „Privacy Report”"), "= Nie ma internetu.", "OK")[2:], (1, 1), "napisu nie ma, a program pokazuje coś innego: pudło jak dotąd")
sprawdz(nowa_karta(None, (), ("skrót cmd+t", "sprawdź „Privacy Report”", "skrót cmd+w"), "= Zatrzymałam się.", "OK")[2:], (1, 1), "sprawdzenie w środku drogi dalej ją zatrzymuje: następny krok poszedłby w ciemno")
for dalej, co in (("klik „Podziel się”", "następna linia"), ("sprawdź „Zapisane”", "następne sprawdzenie")):
    czysto()
    nr = baza.dodaj_droge("Nowa karta w Safari", [], ["skrót cmd+t", "sprawdź „Privacy Report”"], "Otworzyłam nową kartę.", "Safari", "")
    ek = Ekran(el("Stara strona", "AXStaticText"), aplikacja="Safari")
    ek.skutki["cmd+t"] = lambda: setattr(ek, "elementy", [el("Podziel się", y=200, widoczny=False)])
    odp, ak, tur = zadanie("nowa karta i udostępnij", ek, f"umiem {nr}\n{dalej}", "= Zatrzymałam się.", "OK")
    sprawdz(([a for a in ak if a[0] == "klik"], "zatrzymała się na kroku 2" in tekst(1)), ([], True), f"po drodze idzie jeszcze {co}: w ciemno nie rusza dalej")
czysto()
nr = baza.dodaj_droge("Nowa karta w Safari", [], ["skrót cmd+t", "sprawdź „Privacy Report”"], "Otworzyłam nową kartę.", "Safari", "", [["Safari", ""]] * 2, True)
baza.wynik_drogi(nr, True)
baza.zdanie(nr, "otwórz mi nową kartę", [])
ek = Ekran(el("Stara strona", "AXStaticText"), aplikacja="Safari")
ek.skutki["cmd+t"] = lambda: setattr(ek, "elementy", [el("Privacy Report", "AXStaticText", widoczny=False)])
odp, ak, tur = zadanie("otwórz mi nową kartę", ek, "= Otworzyłam nową kartę.", "OK")
sprawdz((ak, tur >= 1, baza.droga(nr).pudla, [z.droga for z in baza.zdania()]), ([("skrót", "cmd+t")], True, 0, [nr]), "odruch, po którym nic nie widać: resztę ocenia model, a droga dalej może ruszać sama")
print("--- wartość w zdaniu")
for szablon, wart, ma in (("Wyszukałam {1} w Safari.", ["pogoda w Krakowie"], "Wyszukałam „pogoda w Krakowie” w Safari."), ("Zatrzymałam „{1}”.", ["Aria"], "Zatrzymałam „Aria”."), ("Zapisałam: {1}.", ["kup chleb"], "Zapisałam: kup chleb."),
                          ("Otworzyłam {1}.", ["sklep%2Fbuty"], "Otworzyłam „sklep/buty”."), ("Zrobione w 100% {1}", ["5% zniżki"], "Zrobione w 100% „5% zniżki”"), ("Bez danych.", [], "Bez danych.")):
    sprawdz(doswiadczenie._wstaw(szablon, wart), ma, f"„{ma}”")

czysto()
zle = [l for l in (f"przeciągnij {a} {b} {c} {d}" for a in range(1000, 1010) for b in range(100, 110) for c in range(1100, 1110) for d in (143, 512)) if tajemnice.oczysc("przesuń", "", [(l, "")], []).tajne]
sprawdz(zle[:1], [], "cztery współrzędne to nie numer karty")
sprawdz(tajemnice.oczysc("zapisz kartę", "", [("wpisz „Uwagi” = 4111 1111 1111 1111", "Uwagi")], []).tajne, True, "a wpisany numer karty dalej jest tajny")

print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))