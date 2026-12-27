"""Pamięć w całej Sowie: nauka drogi z udanego zadania, przejście jej jedną linią, zatrzymanie w złym miejscu, fakty, dziennik, prywatność."""
import json
import os
import sys
import time

from przebieg import BLEDY, atrapa, linie, obrazy, s, silnik, sprawdz, sowa2, tekst, zadanie
from udawany_ekran import Ekran, el

import doswiadczenie  # noqa: E402
import pamiec  # noqa: E402

dosw = s.dosw
baza = dosw.baza
sprawdz(str(baza.plik).startswith("/private/tmp") or "/T/" in str(baza.plik) or "sowa-pamiec" in str(baza.plik), True, f"testy pracują na własnym pliku: {baza.plik}")


def aplikacje(*nazwy):
    """Otwieranie podstawionych aplikacji: program na ekranie zmienia nazwę."""
    sowa2.skroty.znajdz_aplikacje = lambda n: (n, f"/Applications/{n}.app") if n in nazwy else None
    sowa2.subprocess.run = lambda a, **k: (atrapa.RUCHY.append("open"), setattr(s.drzewo, "aplikacja", os.path.basename(a[-1])[:-4]))
    s.na_wierzchu = lambda sciezka: True


aplikacje("Notatki", "Safari")


def notatki(aplikacja="Notatki"):
    """Notatnik: „Nowa” otwiera pustą notatkę z fokusem, tekst z niej pojawia się na liście."""
    ek = Ekran(el("Nowa"), el("Szukaj", "AXSearchField", x=300), aplikacja=aplikacja)

    def nowa():
        ek.usun("Treść")
        ek.dodaj(el("Treść", "AXTextArea", y=300, w=300, h=200, wartosc=""))
        ek.fokus_na = ek.jest("Treść")
    ek.skutki["Nowa"] = nowa
    return ek


# ---- 1. zadanie po staremu: zostaje w dzienniku i czeka na naukę ----
ek = notatki()
zadanie("zapisz w notatkach kup mleko", ek, "klik „Nowa”\npisz kup mleko\n= Zapisałam.")
w = baza.dziennik(1)[0]
sprawdz((w.polecenie, w.odpowiedz, w.stan, w.akcje, w.aplikacja), ("zapisz w notatkach kup mleko", "Zapisałam.", "udane", ["klik „Nowa”", "pisz kup mleko"], "Notatki"), "wpis w dzienniku: słowa, odpowiedź i linie")
k = [x for _, x in baza.kolejka_nauki()]
sprawdz((len(k), [x["linia"] for x in k[0]["kroki"]], k[0]["kroki"][0]["aplikacja"]), (1, ["klik „Nowa”", "pisz kup mleko"], "Notatki"), "udane zadanie czeka na naukę")

# ---- 2. nauka ----
DROGA = {"nazwa": "Nowa notatka w Notatkach", "parametry": ["treść notatki"], "kroki": ["klik „Nowa”", "pisz {1}"], "odpowiedz": "Zapisałam: {1}.", "wartosci": ["kup mleko"]}
pytania = []


def nauczyciel(*odp):
    kolejne = list(odp)
    dosw.raz = lambda model, system, tresc, limit: (pytania.append((model, tresc)), kolejne.pop(0) if kolejne else "")[1]


nauczyciel(json.dumps([{"zadanie": 1, "droga": DROGA, "fakty": ["Notatki robi w aplikacji Notatki"]}]))
sprawdz((dosw.ucz_sie(), len(baza.drogi()), baza.kolejka_nauki(), pytania[0][0]), (1, 1, [], "claude-opus-5-6"), "jedno pytanie do Opusa i droga zapisana")
nr = baza.drogi()[0].numer
sprawdz([f.tekst for f in baza.fakty()], ["Notatki robi w aplikacji Notatki"], "przy okazji fakt")
sprawdz([z.wzor for z in baza.zdania()], ["zapisz w notatkach {1}"], "i słowa, którymi o to prosi")
sprawdz(dosw.ucz_sie(), 0, "nie ma czego się uczyć: nie pyta modelu")
sprawdz(len(pytania), 1, "naprawdę nie pytał")

# ---- 3. próbna: program idzie sam, Opus raz sprawdza ----
ek = notatki()
odp, ak, ile = zadanie("zapisz sobie kup chleb", ek, f"umiem {nr} | kup chleb", "OK")
sprawdz(f"{nr}. Nowa notatka w Notatkach | treść notatki" in tekst(0), True, "model dowiaduje się o nowej drodze przy najbliższym zdaniu")
sprawdz((odp, ak, ile, obrazy(1)), (["Zapisałam: kup chleb."], [("klik", "Nowa"), ("pisz", "kup chleb")], 2, 1), "próbna: model sprawdza na zrzucie i dopiero wtedy widać odpowiedź")
sprawdz((baza.droga(nr).stan, baza.droga(nr).udane), ("pewna", 1), "OK od modelu: droga pewna")
sprawdz({d["tekst"].replace("\xa0", " ") for n, d in s.ekran if n == "dziala"} - {"Klikam „Nowa”", "Piszę „kup mleko”"}, {"Nowa notatka w Notatkach", "Sprawdzam, czy wyszło"}, "na wyspie nazwa drogi, a nie migające kroki")
sprawdz(zadanie.z.akcje, ["Klikam „Nowa”", "Piszę „kup chleb”"], "w przebiegu zadania wszystkie kroki")
sprawdz(baza.kolejka_nauki(), [], "tego, co już umie, nie uczy się drugi raz")

# ---- 4. pewna: jedna tura ----
odp, ak, ile = zadanie("dopisz notatkę kup jajka", notatki(), f"umiem {nr} | kup jajka")
sprawdz((odp, ile), (["Zapisałam: kup jajka."], 1), "pewna: jedna linia modelu i koniec")
sprawdz(f"{nr}. Nowa" in tekst(0), False, "o tej samej drodze drugi raz nie mówi")
odp, ak, ile = zadanie("notatka: masło, i powiedz po angielsku", notatki(), f"umiem {nr} | masło\n= Saved.")
sprawdz((odp, ile), (["Saved."], 1), "własna odpowiedź modelu ma pierwszeństwo")
sprawdz(baza.droga(nr).udane, 3, "kolejne udane przebiegi się liczą")
zadanie("co teraz", Ekran(), "= Nic.")
sprawdz("udały" in tekst(0), True, "następne zdanie wie, że droga się udała")

# ---- 5. inna aplikacja na wierzchu ----
ek = notatki("Safari")
odp, ak, ile = zadanie("zapisz w notatkach kup ser", ek, f"umiem {nr} | kup ser")
sprawdz((odp, ek.aplikacja, atrapa.RUCHY[-1], ile), (["Zapisałam: kup ser."], "Notatki", "open", 1), "droga sama otwiera swoją aplikację")

# ---- 6. zła liczba wartości, nieznany numer ----
odp, ak, ile = zadanie("zapisz notatkę", notatki(), f"umiem {nr}", "= Co mam zapisać?")
sprawdz((ak, ile, "treść notatki" in tekst(1)), ([], 2, True), "brakuje wartości: nic nie rusza, model wie, czego brakuje")
odp, ak, ile = zadanie("zrób tamto", notatki(), "umiem 99", "= Nie umiem.")
sprawdz((ak, "Nie ma drogi 99" in tekst(1)), ([], True), "nieznany numer")

# ---- 7. droga staje w połowie ----
ek = notatki()
del ek.skutki["Nowa"]
ek.usun("Nowa")
odp, ak, ile = zadanie("zapisz w notatkach kup sól", ek, f"umiem {nr} | kup sól", "= Nie ma tu przycisku Nowa.")
sprawdz((odp, ak, ile, obrazy(1)), (["Nie ma tu przycisku Nowa."], [], 2, 1), "nic dalej nie robi, przejmuje model ze zrzutem")
sprawdz(all(x in tekst(1) for x in (f"Droga {nr} zatrzymała się na kroku 1 („klik „Nowa””)", "Nie ma „Nowa” na ekranie", "Zrobione wcześniej: nic")), True, "model wie, gdzie i czemu stanęła")
sprawdz((baza.droga(nr).pudla, baza.droga(nr).stan), (1, "pewna"), "jedno potknięcie")
zadanie("zapisz w notatkach kup sól", ek, f"umiem {nr} | kup sól", "= Dalej nie ma.")
sprawdz(baza.droga(nr).stan, "odstawiona", "drugie z rzędu: odstawiona")
odp, ak, ile = zadanie("zapisz w notatkach kup sól", notatki(), f"umiem {nr} | kup sól", "= Zrobię inaczej.")
sprawdz((ak, f"Nie ma drogi {nr}" in tekst(1)), ([], True), "odstawionej już nie wykona")

# ---- 8. zgoda obowiązuje tak samo ----
nr = baza.dodaj_droge("Usuwanie notatki", ["która"], ["klik „{1}”", "klik „Usuń”"], "Usunęłam {1}.", "Notatki", "")
baza.wynik_drogi(nr, True)
pytania_o_zgode = []
s.potwierdz, prawdziwe = (lambda z, p, kontekst: (pytania_o_zgode.append(getattr(kontekst, "ryzyko", "")), not getattr(kontekst, "ryzyko", ""))[1]), s.potwierdz
ek = Ekran(el("Zakupy", "AXStaticText"), el("Usuń", x=300), aplikacja="Notatki")
odp, ak, ile = zadanie("usuń notatkę zakupy", ek, f"umiem {nr} | Zakupy", "= Zostawiłam.")
sprawdz((ak, pytania_o_zgode, "nie pozwolił" in tekst(1)), ([("klik", "Zakupy")], ["", "nieodwracalne"], True), "usuwanie w drodze pyta jak zawsze, odmowa zatrzymuje")
sprawdz((baza.droga(nr).pudla, baza.kolejka_nauki()), (0, []), "odmowa to nie wina drogi, a z odmowy niczego się nie uczy")
s.potwierdz = prawdziwe

# ---- 9. strona www ----
nr = baza.dodaj_droge("Szukanie filmu", ["czego"], ["wpisz „Szukaj” = {1}"], "Szukam: {1}.", "Safari", "youtube.com")
ek = Ekran(el("Szukaj", "AXSearchField"), aplikacja="Safari")
ek.strona = "wikipedia.org"
odp, ak, ile = zadanie("wyszukaj koty", ek, f"umiem {nr} | koty", "= Otworzę YouTube.")
sprawdz((ak, "youtube.com" in tekst(1), "wikipedia.org" in tekst(1), baza.droga(nr).pudla), ([], True, True, 0), "na innej stronie nie zaczyna, i to nie jest potknięcie")
ek.strona = "youtube.com"
sprawdz(zadanie("wyszukaj koty", ek, f"umiem {nr} | koty", "OK")[0], ["Szukam: koty."], "na właściwej stronie idzie")

# ---- 10. słowa w trakcie drogi ----
nr = baza.dodaj_droge("Dwa kroki", [], ["klik „Raz”", "klik „Dwa”"], "Zrobione.", "Notatki", "")
baza.wynik_drogi(nr, True)
ek = Ekran(el("Raz"), aplikacja="Notatki")
ek.skutki["Raz"] = lambda: ek.za(.5, lambda: ek.dodaj(el("Dwa", y=300)))
odp, ak, ile = zadanie("zrób dwa kroki", ek, f"umiem {nr}", "= Zatrzymałam się.", w_trakcie=lambda z: (time.sleep(.25), s.wykonaj_zadanie("nie, czekaj", time.time())))
sprawdz((ak, "nie, czekaj" in tekst(1), baza.droga(nr).pudla), ([("klik", "Raz"), ("klik", "Dwa")][:len(ak)], True, 0), f"nowe zdanie dochodzi do modelu, zanim padnie odpowiedź ({ak})")

# ---- 11. fakty ----
odp, ak, ile = zadanie("zapamiętaj, że Ania to moja siostra", Ekran(), "zapamiętaj Ania to siostra użytkownika\n= Zapamiętałam.")
f = baza.fakty()[-1]
sprawdz((odp, ile, f.tekst), (["Zapamiętałam."], 1, "Ania to siostra użytkownika"), "fakt zapisany, bez drugiej tury")
sprawdz(f"{f.numer}. Ania to siostra użytkownika" in dosw.system(), True, "fakt jest w instrukcji następnej rozmowy")
odp, ak, ile = zadanie("zapamiętaj hasło do wifi: Kotek123!", Ekran(), "zapamiętaj Hasło do wifi: Kotek123!\n= Zapamiętałam.", "= Haseł nie zapisuję.")
sprawdz((odp, any("Kotek" in x.tekst for x in baza.fakty())), (["Haseł nie zapisuję."], False), "hasła nie zapisze i nie udaje, że zapisała")
zadanie("zapomnij to o Ani", Ekran(), f"zapomnij {f.numer}\n= Zapomniałam.")
sprawdz(any(x.numer == f.numer for x in baza.fakty()), False, "zapomniane")

# ---- 12. dziennik na życzenie ----
baza.dopisz_dziennik("zmień DNS dla przyklad.pl", "Zmieniłam rekord.", "udane", ["klik „Zapisz”"], "Safari", "domeny.pl", time.time() - 86400)
odp, ak, ile = zadanie("co robiłam z domeną", Ekran(), "dziennik przyklad dns", "= Zmieniłaś rekord.")
sprawdz(("zmień DNS dla przyklad.pl" in tekst(1), obrazy(1), ile), (True, 0, 2), "dziennik: wpisy z dziennika, bez zbędnego zrzutu")
zadanie("zrób to samo co wczoraj z dns", Ekran(), "= Dobrze.")
sprawdz("zmień DNS dla przyklad.pl" in tekst(0), True, "gdy zdanie nawiązuje do przeszłości, wpisy przychodzą od razu")
zadanie("zmień dns", Ekran(), "= Dobrze.")
sprawdz("przyklad.pl" in tekst(0), False, "zwykłe zdanie bez starych wpisów")

# ---- 13. prywatność ----
ile_bylo = len(baza.dziennik(1000))
zadanie("a widziałeś ten mecz wczoraj", Ekran(), "-")
sprawdz(len(baza.dziennik(1000)), ile_bylo, "rozmowa w pokoju nie trafia do dziennika")

# ---- 14. przerwane i kliknięcia współrzędnymi ----
baza.nauczone([n for n, _ in baza.kolejka_nauki()])
ek = Ekran(el("Dalej", x=600, y=400), aplikacja="Notatki")
ek.skutki["Dalej"] = lambda: ek.dodaj(el("Krok drugi", "AXStaticText", y=700))
x, y = [round(v * a / b) for v, a, b in zip(ek.jest("Dalej").srodek, s.oko.rozmiar, s.oko.ekran_pt)]
zadanie("przejdź dalej", ek, f"klik {x} {y}\n= Przeszłam dalej.", "OK")
k = [z for _, z in baza.kolejka_nauki()][-1:]
sprawdz((k and [a["linia"] for a in k[0]["kroki"]], k and k[0]["nowe"]), (["klik „Dalej”"], ["Krok drugi"]), "klik w punkt zapisany pod nazwą, razem z tym, co się po nim pojawiło")
baza.nauczone([n for n, _ in baza.kolejka_nauki()])
ek = Ekran(el("Raz"), aplikacja="Notatki")
zadanie("klikaj powoli", ek, "klik „Raz”\nklik „Nie ma jeszcze”\n", "= Nic.", w_trakcie=lambda z: (time.sleep(.3), s.przerwij(z, "„stop”")))
sprawdz((baza.dziennik(1)[0].stan, baza.kolejka_nauki()), ("przerwane („stop”)", []), "przerwane zostaje w dzienniku, ale niczego nie uczy")

# ---- 15. nauka odrzuca zmyślone, milczenie modelu nie gubi zadań ----
baza.do_nauki({"polecenie": "x", "dopowiedziane": [], "kroki": [{"linia": "klik „A”", "aplikacja": "P", "strona": ""}], "nowe": [], "odpowiedz": "", "aplikacja": "P", "strona": "", "kiedy": time.time()})
ile = len(baza.drogi())
nauczyciel("", "[to nie json", json.dumps([{"zadanie": 1, "droga": {"nazwa": "B", "parametry": [], "kroki": ["klik „B”"], "odpowiedz": "", "wartosci": []}}]))
sprawdz((dosw.ucz_sie(), len(baza.kolejka_nauki())), (0, 1), "model nie odpowiedział: zadanie czeka")
sprawdz((dosw.ucz_sie(), len(baza.kolejka_nauki())), (0, 1), "nieczytelna odpowiedź: zadanie czeka")
sprawdz((dosw.ucz_sie(), len(baza.kolejka_nauki()), len(baza.drogi())), (0, 0, ile), "zmyślona droga odpada i nie wraca")

# ---- 16. to samo co znana droga: tylko nowe słowa ----
nr = baza.dodaj_droge("Karta", [], ["klik „A”"], "Jest.", "P", "")
baza.do_nauki({"polecenie": "dawaj kartę", "dopowiedziane": [], "kroki": [{"linia": "klik „A”", "aplikacja": "P", "strona": ""}], "nowe": [], "odpowiedz": "", "aplikacja": "P", "strona": "", "kiedy": time.time()})
nauczyciel(json.dumps([{"zadanie": 1, "droga": None, "jak_droga": nr, "wartosci": [], "fakty": []}]))
ile = len(baza.drogi())
dosw.ucz_sie()
sprawdz((len(baza.drogi()), [z.wzor for z in baza.zdania() if z.droga == nr]), (ile, ["dawaj karte"]), "znana droga dostaje nowe zdanie, dubel nie powstaje")

# ---- 17. nowe uruchomienie ----
p = sowa2.Pamiec()
dosw.przywroc(p)
sprawdz("przejdź dalej" in " ".join(b["text"] for b in p.bloki()), True, "po ponownym uruchomieniu Sowa pamięta ostatnie polecenia")

# ---- 18. pokaż pamięć ----
otwarte = []
sowa2.subprocess.run = lambda a, **k: otwarte.append(a)
odp, ak, ile = zadanie("pokaż, co pamiętasz", Ekran(), "pokaż pamięć\n= Proszę.")
plik = otwarte[0][-1] if otwarte else ""
tresc = open(plik, encoding="utf-8").read() if plik else ""
sprawdz((odp, ile, "Notatki robi w aplikacji Notatki" in tresc, "Karta" in tresc, oct(os.stat(plik).st_mode & 0o777) if plik else ""), (["Proszę."], 1, True, True, "0o600"), "czytelna lista dróg i faktów, tylko dla właściciela")

# ---- 19. mapa aplikacji ----
from drzewo import Pozycja  # noqa: E402

dzien = ["2026-12-20"]
doswiadczenie.mapa.dzis = lambda: dzien[0]
ek = Ekran(el("Nowa"), el("Kup mleko i chleb", y=200, w_wierszu=(0, 3)), el("Szukaj", "AXSearchField", x=300), el("Dzisiejszy baner", x=500), aplikacja="Notatki")
ek.pozycje = [Pozycja(("Plik", "Nowa notatka"), "cmd+n", True), Pozycja(("Plik", "Otwórz ostatnie", "Tajny plan.txt"), "", True), Pozycja(("Historia", "Wczorajsza strona"), "", True),
              Pozycja(("Okno", "Tytuł listu"), "", True), Pozycja(("Format", "Tekst", "Pogrubienie"), "cmd+b", False)]
s.drzewo = ek
dosw.poznaj()
sprawdz(baza.menu("Notatki"), [("Plik > Nowa notatka", "cmd+n"), ("Format > Tekst > Pogrubienie", "cmd+b")], "menu bez historii, ostatnich plików i tytułów okien")
sprawdz(baza.nazwy("Notatki"), [], "po jednym dniu nie wiadomo, co jest stałe")
dzien[0] = "2026-12-21"
ek.usun("Dzisiejszy baner")
dosw.poznaj()
sprawdz(baza.nazwy("Notatki"), ["Nowa", "Szukaj"], "stałe to te z różnych dni, bez wierszy listy")
dosw.system(), dosw.zacznij()   # nowa rozmowa: niczego jeszcze nie słyszała
t = " ".join(dosw.do_wiadomosci("zrób tu nową notatkę", ("Notatki", "")))
sprawdz(("Plik: Nowa notatka (cmd+n)" in t, "Format: Tekst > Pogrubienie (cmd+b)" in t, "Szukaj" in t), (True, True, False), f"aplikacja na wierzchu: menu tak, a przyciski model i tak widzi ({t[:200]})")
sprawdz(" ".join(dosw.do_wiadomosci("a teraz drugą", ("Notatki", ""))), "", "ta sama mapa raz na rozmowę")
dosw.system(), dosw.zacznij()
t = " ".join(dosw.do_wiadomosci("zapisz mi w notatkach kup mleko", ("Safari", "")))
sprawdz(("Nowa notatka" in t, "„Szukaj”" in t), (True, True), "aplikacja tylko wspomniana: menu i stałe przyciski")
sprawdz(" ".join(dosw.do_wiadomosci("jaka jest pogoda", ("Safari", ""))), "", "bez związku: bez mapy")
sprawdz([bool(doswiadczenie.WSPOMINA.search(x)) for x in ("co robiłam wczoraj", "pamiętasz ten przepis", "otwórz to, co kiedyś", "co mówiłem w środę", "to z poniedziałku", "jak ostatnio", "tak jak wcześniej")], [True] * 7, "o czymś sprzed tej rozmowy: dokłada wpisy z dziennika")
sprawdz([x for x in ("zamknij ostatnią kartę", "zrób to jeszcze raz", "kliknij w środku okna", "poprzednia piosenka", "piąta karta od końca", "znowu to samo", "wcześniejsza wersja pliku", "o piątej") if doswiadczenie.WSPOMINA.search(x)], [],
        "o tym, co jest na ekranie albo padło przed chwilą: nie")
ek.aplikacja, ek.strona = "Safari", "youtube.com"
dosw.poznaj()
dzien[0] = "2026-12-22"
dosw.poznaj()
sprawdz("youtube.com" in " ".join(dosw.do_wiadomosci("znajdź na youtubie koty", ("Claude", ""))), True, "strona ma własną mapę")

# ---- 20. praca w wolnej chwili ----
zrobione, cisza = [], [3]
dosw.cisza, dosw.ucz_sie, dosw.poznaj = lambda: cisza[0], lambda: zrobione.append("nauka") or 1, lambda: zrobione.append("mapa")
baza.do_nauki({"polecenie": "y", "dopowiedziane": [], "kroki": [], "nowe": [], "odpowiedz": "", "aplikacja": "P", "strona": "", "kiedy": time.time()})
dosw.w_wolnej_chwili()
sprawdz(zrobione, [], "tuż po poleceniu nic nie przeszkadza")
cisza[0] = 10
dosw.w_wolnej_chwili()
dosw.w_wolnej_chwili()
sprawdz(zrobione, ["mapa"], "chwila ciszy: mapa aplikacji, raz na polecenie")
cisza[0] = 70
dosw.w_wolnej_chwili()
dosw.w_wolnej_chwili()
sprawdz(zrobione, ["mapa", "nauka"], "minuta ciszy: nauka, i nie za często")
s.zadanie, prawdziwa = object(), doswiadczenie.Doswiadczenie.cisza
sprawdz(prawdziwa(dosw), 0, "w trakcie pracy ciszy nie ma")
s.zadanie = None

# ---- 21. wyłącznik ----
sprawdz(doswiadczenie.Doswiadczenie.zaloz(s, wlaczone=False), None, "SOWA_PAMIEC=0: pamięci nie ma")
s.dosw = None
odp, ak, ile = zadanie("kliknij A", Ekran(el("A")), "klik „A”\n= Kliknęłam.", "OK")
sprawdz((odp, ile), (["Kliknęłam."], 2), "i wszystko działa bez niej")

sprawdz(set(atrapa.RUCHY) - {"open", "przesun"}, set(), "test niczego nie dotknął")
print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
