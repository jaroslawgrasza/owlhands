"""Czekanie na zmianę w całej Owlhands: prawdziwa rozmowa z podstawionym silnikiem i podstawiony ekran, na którym ktoś się loguje."""
import os
import sys
import time

from przebieg import BLEDY, atrapa, el, obrazy, s, silnik, sowa2, sprawdz, tekst, zadanie
import czekanie
import widzi
from atrapa import czekaj
from drzewo import Widok
from udawany_ekran import Ekran

sowa2.WZNOWIENIE_S = sowa2.MILCZY_PO_STOP_S = .1
czekanie.PO_BLEDZIE_S, czekanie.PO_BLEDZIE_NAJWYZEJ_S, czekanie.ZAGLADA_S = .02, .2, .3
czekanie.ODSTEPY = {k: tuple(x / 20 for x in v) for k, v in czekanie.ODSTEPY.items()}
c = s.czekanie
RECE, TYTUL = [999.0], ["Logowanie"]
widzi.tytul_okna = lambda pid: TYTUL[0]
c.widok, c.tytul, c.przedni, c.od_ruchu, c.spi = lambda: s.drzewo.przod(), widzi.tytul_okna, lambda: 1, lambda: RECE[0], lambda: False
c.okna = lambda: [(1, (0.0, 0.0, 1728.0, 1117.0), 0, "Safari")]
c._zacznij = lambda teraz: True
c.inny_obraz = lambda o: False
import threading  # noqa: E402
threading.Thread(target=c.w_tle, args=(threading.Event(),), daemon=True).start()
PYTA = "Zaloguj mnie do sklepu i pobierz fakturę"
CZEKA = "klik „Zaloguj się”\nczekaj aż się zalogujesz\n= Zaloguj się, resztę zrobię sama."
DALEJ = "klik „Pobierz fakturę”\nsprawdź „Pobrano fakturę”\n= Pobrałam fakturę."


def napisy(*t): return [el(x, "AXStaticText", 100, 200 + 30 * i, 300, widoczny=True) for i, x in enumerate(t)]


def sklep():
    TYTUL[0] = "Sklep"
    ek = Ekran(el("Zaloguj się", "AXButton", widoczny=True), *napisy("Sklep", "Promocje", "Nowości", "Kontakt", "Regulamin", "Pomoc", "Koszyk", "Szukaj"), aplikacja="Safari")
    ek.adres = "https://sklep.pl/"
    ek.skutki["Zaloguj się"] = lambda: strona(ek, "Logowanie", "https://sklep.pl/login", "Adres e-mail", "Hasło", "Nie pamiętam hasła", "Załóż konto", "Pomoc", "Regulamin", "Google", "Apple", "Wróć")
    ek.skutki["Pobierz fakturę"] = lambda: ek.dodaj(*napisy("Pobrano fakturę"))
    return ek


def strona(ek, tytul, adres, *t, guzik=""):
    ek.elementy, ek.adres = [*napisy(*t), *([el(guzik, "AXButton", 600, 600, widoczny=True)] if guzik else [])], adres
    TYTUL[0] = tytul
    c.czekaja[1] += 20


def konto(ek): strona(ek, "Moje konto", "https://sklep.pl/konto", "Dzień dobry", "Zamówienia", "Zwroty", "Ulubione", "Ustawienia", "Wyloguj", "Koszyk", "Faktury", "Pomoc", guzik="Pobierz fakturę")
def zle_haslo(ek): strona(ek, "Logowanie", "https://sklep.pl/login", *[e.nazwa for e in ek.elementy], "Nieprawidłowe hasło")
def pokazane(t): return [d for n, d in s.ekran if n == t]
def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("odpowiedz")]
def wolna(): return s.zadanie is None and s.teksty.empty() and not s.mozg.pracuje
def widac(): return [n for n, _ in s.ekran if n != "agenci"]
def powiedz(t): s.ucho.put(("tekst", t, time.time(), 0.3, 0.0))


def zaczyna(*rundy, pierwsza=CZEKA, polecenie=PYTA):
    czekaj(wolna)
    c.skoncz()
    s.przypisy.clear()
    s.ekran.clear()
    s.zajete_do = s.spokoj_do = s.mowi_do = 0
    ek = sklep()
    wynik = zadanie(polecenie, ek, pierwsza, *rundy)
    return ek, wynik


# ---- logowanie ----
ek, (odp, reka, ile) = zaczyna(DALEJ)
sprawdz((odp, ile, reka), (["Zaloguj się, resztę zrobię sama."], 1, [("klik", "Zaloguj się")]), "klika, mówi, co ma zrobić użytkownik, i kończy bez drugiego pytania modelu", tekst(1))
wiersze = pokazane("agenci")[-1:] and pokazane("agenci")[-1]["opisy"]
sprawdz([(w["nazwa"], w["krok"]) for w in wiersze], [("Czekam", "aż się zalogujesz")], "w uchu notcha widać, na co czeka", pokazane("agenci"))
time.sleep(1.5)
sprawdz((len(silnik.pytania), s.zadanie), (1, None), "dopóki nic się nie dzieje, nie pyta i jest wolna")
s.ekran.clear()
od = time.time()
konto(ek)
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 6), True, "po zalogowaniu sama robi resztę polecenia", (s.ekran, tekst(1)))
print(f"     (od zmiany do odpowiedzi {time.time() - od:.2f} s)")
sprawdz(all(x in tekst(1) for x in ("aż się zalogujesz", PYTA, "„Moje konto”", "sam znak -")) and "Mikrofon usłyszał" not in tekst(1) and obrazy(1) == 1, True, "model dostaje polecenie, zmianę i świeży zrzut, a nie zmyślone zdanie z mikrofonu", tekst(1))
sprawdz(ek.dziennik[-1], ("klik", "Pobierz fakturę"), "klik poszedł na stronie po zalogowaniu", ek.dziennik)
sprawdz([d["tekst"].replace("\xa0", " ") for d in pokazane("dziala")][:1], ["Robię dalej"], "zanim ruszy, widać, że robi dalej", s.ekran)
sprawdz((c.cele, pokazane("agenci")[-1]["opisy"]), ([], []), "i już na nic nie czeka", pokazane("agenci"))
sprawdz("nic się nie zmieni" in tekst(1), False, "bez zbędnych słów")

# ---- jeszcze nie ----
for nie in ("-", "Jeszcze widać stronę logowania.", "czekaj aż się zalogujesz", "czekaj aż się zalogujesz\n= Zaloguj się, resztę zrobię sama.", "= -"):
    ek, _ = zaczyna(nie, DALEJ)
    czekaj(lambda: not s.wiesci.qsize() and wolna())
    s.ekran.clear()
    zle_haslo(ek)
    czekaj(lambda: len(silnik.pytania) == 2 and wolna(), 14)
    time.sleep(.3)
    jawne = widac()
    sprawdz((len(silnik.pytania), jawne, len(c.cele)), (2, [], 1), f"„{nie.splitlines()[-1]}”: nic nie widać i czeka dalej", (s.ekran, tekst(1), silnik.rundy))
    konto(ek)
    sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 6), True, "   a następną zmianę też zauważa", (s.ekran, tekst(2)))
ek, _ = zaczyna("czekaj aż się zalogujesz\n= Hasło było złe, wpisz je jeszcze raz.", DALEJ)
zle_haslo(ek)
sprawdz(czekaj(lambda: "Hasło było złe, wpisz je jeszcze raz." in odpowiedzi(), 14) and [x.na_co for x in c.cele], ["się zalogujesz"], "może coś dopowiedzieć i czekać dalej na to samo", (s.ekran, tekst(1)))
konto(ek)
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 6), True, "   i dalej to widzi", (s.ekran, tekst(2)))
ek, _ = zaczyna("czekaj aż wpiszesz kod z SMS-a\n= Wpisz kod z SMS-a.", DALEJ)
strona(ek, "Kod", "https://sklep.pl/kod", "Wpisz kod", "Wyślij ponownie", "Anuluj", "Pomoc", "Regulamin", "Kontakt", "Sklep", "Wróć")
sprawdz(czekaj(lambda: "Wpisz kod z SMS-a." in odpowiedzi(), 6) and [x.na_co for x in c.cele], ["wpiszesz kod z SMS-a"], "następny krok zastępuje poprzedni, a nie dokłada się do niego", [x.na_co for x in c.cele])
konto(ek)
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 6), True, "   i też kończy się resztą polecenia", (s.ekran, tekst(2)))
sprawdz("zapłacić" in tekst(2) or PYTA in tekst(2), True, "   z pierwotnym poleceniem", tekst(2))

# ---- samo „czekaj aż”, akcja za nim, koniec bez akcji ----
ek, (odp, _, ile) = zaczyna(pierwsza="klik „Zaloguj się”\nczekaj aż się zalogujesz")
sprawdz((odp, ile), (["Czekam, aż się zalogujesz."], 1), "samo „czekaj aż” wystarcza za odpowiedź")
ek, (odp, reka, ile) = zaczyna("= Zaloguj się.", pierwsza="czekaj aż się zalogujesz\nklik „Zaloguj się”\n")
sprawdz((reka, ile, len(c.cele)), ([], 2, 1), "akcji napisanej za „czekaj aż” nie robi, bo ona ma dopiero nadejść", tekst(1))
ek, _ = zaczyna("= Sklep ma awarię, więc dziś się nie zalogujesz.")
strona(ek, "Awaria", "https://sklep.pl/503", "Przerwa techniczna", "Wróć jutro", "Pomoc", "Kontakt", "Sklep", "Regulamin", "Status", "Blog")
sprawdz(czekaj(lambda: "Sklep ma awarię, więc dziś się nie zalogujesz." in odpowiedzi(), 6) and c.cele, [], "gdy to się już nie stanie, mówi to i przestaje czekać", s.ekran)

# ---- ktoś pracuje w innym programie ----
sowa2.PRZERWA_OBOK_S, sowa2.OBOK_NAJDLUZEJ_S, sowa2.PRZED_POWROTEM_S = 1.5, 3.0, .6
PRZOD = [1]
INNE = {2: ("Notatki", "Zakupy", ("Lista zakupów", "mleko", "chleb", "masło", "jajka", "ser", "Nowa notatka", "Foldery")), 3: ("1Password", "1Password", ("Bank", "hasło: tajne123", "Poczta", "Praca", "Dom", "Szukaj", "Nowy", "Skarbiec"))}
w_safari, okna_safari = c.widok, c.okna
c.przedni, c.z_tylu = lambda: PRZOD[0], lambda pid, okna: s.drzewo.przod()
c.widok = lambda: w_safari() if PRZOD[0] == 1 else Widok(napisy(*INNE[PRZOD[0]][2]), aplikacja=INNE[PRZOD[0]][0], pid=PRZOD[0])
c.tytul = widzi.tytul_okna = lambda pid: TYTUL[0] if pid == 1 else INNE[pid][1]
c.okna = lambda: ([(PRZOD[0], (0.0, 0.0, 1728.0, 1117.0), 0, INNE[PRZOD[0]][0])] if PRZOD[0] != 1 else []) + okna_safari()
NIE_TAM = "Z przodu jest już co innego niż na Twoim zrzucie"


def pisze(ile):
    """Użytkownik przechodzi do Notatek (pid 2) i pisze tam przez tyle sekund."""
    PRZOD[0], koniec = 2, time.time() + ile
    c.od_ruchu = lambda: max(.1, time.time() - koniec)


def patrzy():
    """Zauważyła zmianę i model właśnie na nią patrzy."""
    czekaj(lambda: len(silnik.pytania) == 2, 8)
    return time.time()


for gdzie, ile, chce in ((2, 1.0, "czeka na przerwę"), (1, 1.0, "kończy słowo")):
    ek, _ = zaczyna("PAUZA .2\n" + DALEJ, DALEJ)
    konto(ek)
    od = patrzy()
    pisze(ile)
    PRZOD[0] = gdzie
    sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 9), True, f"{chce} i robi resztę", (s.ekran, tekst(1)))
    ile_minelo = time.time() - od
    sprawdz(2.4 < ile_minelo < 4.5 if gdzie == 2 else .5 < ile_minelo < 2.4, True, f"   w porę ({ile_minelo:.2f} s)")
    sprawdz((NIE_TAM in tekst(2), ek.dziennik.count(("klik", "Pobierz fakturę"))), (gdzie == 2, 1), "   kto przeszedł gdzie indziej, temu nie klika tam na ślepo, tylko patrzy jeszcze raz" if gdzie == 2 else "   bez drugiego patrzenia", (tekst(2), ek.dziennik))
    PRZOD[0], c.od_ruchu = 1, lambda: RECE[0]
ek, _ = zaczyna("klik „Pobierz fakturę”\nklik „Faktury”\n= Pobrałam fakturę.", "= Pobrałam fakturę.")
PRZOD[0], c.od_ruchu = 2, lambda: 0.0 if ("klik", "Pobierz fakturę") in ek.dziennik else 9.0   # po jej pierwszym ruchu system mówi „ktoś pisze”
strona(ek, "Moje konto", "https://sklep.pl/konto", "Dzień dobry", "Zamówienia", "Zwroty", "Ulubione", "Ustawienia", "Wyloguj", "Koszyk", "Pomoc", guzik="Pobierz fakturę")
ek.dodaj(el("Faktury", "AXButton", 700, 640, widoczny=True))
od = patrzy()
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 9) and time.time() - od < 2.5, True, f"po pierwszym kroku nie czeka sama na siebie ({time.time() - od:.2f} s)", (s.ekran, tekst(1)))
PRZOD[0], c.od_ruchu = 1, lambda: RECE[0]
ek, _ = zaczyna("PAUZA .2\n" + DALEJ, "= Faktura czeka. Kiedy mogę ją pobrać?")
konto(ek)
patrzy()
s.ekran.clear()
pisze(30)
sprawdz(czekaj(lambda: "Faktura czeka. Kiedy mogę ją pobrać?" in odpowiedzi(), 9), True, "kto pisze bez przerwy, temu okna nie zabiera, tylko pyta", (s.ekran, tekst(2)))
sprawdz(("klik", "Pobierz fakturę") in ek.dziennik, False, "   i niczego nie kliknęła", ek.dziennik)
sprawdz("nie zabrałam mu okna" in tekst(2) and "moj_ekran" in tekst(2), True, "   a model wie dlaczego", tekst(2))
PRZOD[0], c.od_ruchu = 1, lambda: RECE[0]
ek, _ = zaczyna("PAUZA .2\nzapamiętaj sklep: faktury są w Moje konto\nPAUZA .2\n" + DALEJ, DALEJ)   # zaczyna od czegoś, co okna nie zabiera: tak samo jest z moj_ekran i szukaniem w internecie
konto(ek)
od = patrzy()
czekaj(lambda: s.zadanie is not None and s.zadanie.sprawdza is None, 3)
pisze(1.0)
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 9), True, "krok bez okna robi od razu, a przed pierwszym klikiem też czeka na przerwę", (s.ekran, tekst(1)))
sprawdz((2.4 < time.time() - od < 4.8, NIE_TAM in tekst(2)), (True, True), f"   w porę ({time.time() - od:.2f} s) i patrzy jeszcze raz", tekst(2))
PRZOD[0], c.od_ruchu = 1, lambda: RECE[0]
ek, _ = zaczyna("PAUZA .5\n" + DALEJ, "PAUZA .5\n" + DALEJ)
konto(ek)
patrzy()
TYTUL[0] = "(1) Moje konto"
czekaj(lambda: len(silnik.pytania) == 3, 6)
TYTUL[0] = "Nowa wiadomość!"
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 6) and (len(silnik.pytania), ek.dziennik.count(("klik", "Pobierz fakturę"))), (3, 1), "tytuł, który miga, odsyła ją do świeżego zrzutu raz, a nie bez końca", (len(silnik.pytania), tekst(2)))

# ---- hasła na wierzchu, gdy model patrzy ----
for co in ("zrzut", "czekaj 1"):
    ek, _ = zaczyna(f"PAUZA .4\n{co}\n", DALEJ)
    s.ekran.clear()
    strona(ek, "Kod", "https://sklep.pl/kod", "Wpisz kod", "Wyślij ponownie", "Anuluj", "Pomoc", "Regulamin", "Kontakt", "Sklep", "Wróć")
    patrzy()
    PRZOD[0] = 3
    czekaj(wolna, 5)
    time.sleep(.6)
    sprawdz((len(silnik.pytania), widac(), len(c.cele)), (2, [], 1), f"menedżer haseł otwarty w trakcie („{co}”): zrzutu z nim model nie dostaje, a czekanie trwa", (s.ekran, tekst(2)))
    PRZOD[0] = 1
    konto(ek)
    sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 8) and "tajne123" not in str(silnik.pytania), True, "   gdy zniknie, patrzy znowu", (s.ekran, silnik.rundy))
c.przedni, c.widok, c.okna = lambda: 1, w_safari, okna_safari
c.tytul = widzi.tytul_okna = lambda pid: TYTUL[0]

# ---- „stop” zatrzymuje wszystko, co z czekania wynika ----
ek, _ = zaczyna("PAUZA 1\n" + DALEJ)
konto(ek)
patrzy()
s.dziupla.zdarzenie({"t": "agent_stop", "nr": c.cele[0].w_uchu})
czekaj(lambda: "Już nie czekam." in odpowiedzi(), 4)
time.sleep(1.6)
sprawdz((c.cele, ("klik", "Pobierz fakturę") in ek.dziennik, "Pobrałam fakturę." in odpowiedzi()), ([], False, False), "krzyżyk w chwili, gdy model już zobaczył, że to już: niczego nie klika", (s.ekran, ek.dziennik))


def zatrzymaj(z):
    czekaj(lambda: bool(c.cele), 6)
    time.sleep(.1)
    powiedz("Stop.")


czekaj(wolna)
s.ekran.clear()
ek = sklep()
zadanie(PYTA, ek, "klik „Zaloguj się”\nczekaj aż się zalogujesz\nPAUZA 2\n= Zaloguj się, resztę zrobię sama.", DALEJ, w_trakcie=zatrzymaj)
konto(ek)
time.sleep(1.5)
sprawdz((c.cele, len(silnik.pytania), ("klik", "Pobierz fakturę") in ek.dziennik), ([], 1, False), "„stop”, zanim skończyła się wiadomość z „czekaj aż”, odwołuje też to czekanie", (s.ekran, ek.dziennik))

# ---- gesty, gdy model po cichu patrzy ----
ek, _ = zaczyna("PAUZA 3\n-", DALEJ)
czekaj(wolna)
s.przywolana_do, s.chwila = 0, None
konto(ek)
patrzy()
time.sleep(.2)
sprawdz((s.gest("machniecie", .3), s.zadanie), ("woła", None), "machnięcie woła ją tak samo jak zawsze, choć model właśnie patrzył")
s.przywolana_do, s.chwila = 0, None
czekaj(wolna)
c.skoncz()

# ---- zgody i zakazy przechodzą, a stare „tak” nie ----
a, b = sowa2.Zadanie("Wyślij raport", time.time()), sowa2.Zadanie("Wyślij raport", time.time())
a.z_widgetu, a.kciukiem, a.z_sieci, a.kontekst, a.cudze, a.odmowy, a.akcje = True, True, True, "Wysłać?", "nie jej tekst", ["wyślij"], ["Klikam „Wyślij”"]
a.zgody.add("⌘Q Blender")
b.po_przerwie(a)
sprawdz((b.z_widgetu, b.kciukiem, b.z_sieci, b.kontekst, b.cudze, b.odmowy, b.przedtem), (True, True, True, "Wysłać?", "nie jej tekst", ["wyślij"], ["Klikam „Wyślij”"]), "dalszy ciąg wie, skąd jest polecenie i czego mu nie wolno")
sprawdz(b.zgody, set(), "   a zgód sprzed czekania nie ma")

# ---- drobny krok, a potem „jeszcze nie” ----
ek, _ = zaczyna("skrót cmd+r\n", "-", DALEJ)
czekaj(wolna)
s.ekran.clear()
strona(ek, "Kod", "https://sklep.pl/kod", "Wpisz kod", "Wyślij ponownie", "Anuluj", "Pomoc", "Regulamin", "Kontakt", "Sklep", "Wróć")
czekaj(lambda: len(silnik.pytania) == 3 and wolna(), 8)
sprawdz((set(odpowiedzi()) - {"Zaloguj się, resztę zrobię sama."}, [x.na_co for x in c.cele]), (set(), ["się zalogujesz"]), "odświeżyła stronę i to jeszcze nie to: czeka dalej, zamiast mówić „Gotowe.”", (s.ekran, tekst(2)))   # tamto zdanie wraca, gdy nikt go nie doczytał
konto(ek)
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 8), True, "   i dalej to widzi", (s.ekran, silnik.rundy))

# ---- polecenie skończone wcześniej, niż się tego doczekała ----
def uprzedza(z):
    czekaj(lambda: bool(c.cele), 6)
    konto(ek)
    powiedz("Już się zalogowałam.")


czekaj(wolna)
c.skoncz()
s.ekran.clear()
ek = sklep()
zadanie(PYTA, ek, "klik „Zaloguj się”\nczekaj aż się zalogujesz\nPAUZA 1\n= Zaloguj się, resztę zrobię sama.", DALEJ, "nie czekaj\n-", w_trakcie=uprzedza)
sprawdz(("Pobrałam fakturę." in odpowiedzi(), "czekasz jeszcze, aż się zalogujesz" in tekst(1)), (True, True), "„już” powiedziane, zanim skończyła pisać: robi resztę od razu", (s.ekran, tekst(1)))
czekaj(lambda: len(silnik.pytania) == 3 and wolna(), 10)
time.sleep(.5)
sprawdz(("Klikam „Pobierz fakturę”" in tekst(2) and "Nie rób tego drugi raz" in tekst(2), c.cele, ek.dziennik.count(("klik", "Pobierz fakturę")), len(silnik.pytania), odpowiedzi()[-1]), (True, [], 1, 3, "Pobrałam fakturę."),
        "   a przy następnej zmianie wie, że reszta jest zrobiona, i przestaje czekać bez słowa i bez drugiego pytania", (tekst(2), c.cele, ek.dziennik, silnik.pytania[3:]))

# ---- przepis na jajka to nie czekanie ----
for odp_modelu in ("= Włóż jajka do zimnej wody.\nCzekaj, aż woda się zagotuje.\nGotuj jeszcze cztery minuty.", "Włóż jajka do zimnej wody.\nCzekaj, aż woda się zagotuje.\nGotuj jeszcze cztery minuty."):
    ek, (odp, _, _) = zaczyna(pierwsza=odp_modelu, polecenie="Jak ugotować jajka na miękko?")
    sprawdz(("Czekaj, aż woda się zagotuje. Gotuj jeszcze cztery minuty." in " ".join(odp), c.cele), (True, []), "zdanie „Czekaj, aż woda się zagotuje.” w odpowiedzi zostaje zdaniem", odp)

# ---- kiedy „czekaj aż” nie miałoby sensu ----
sowa2.Pulpit.uspokoj, zwykle_uspokoj = (lambda self, *a, **k: False), sowa2.Pulpit.uspokoj
ek, (odp, _, ile) = zaczyna("= Przycisk nie zadziałał.")
sprawdz((odp, ile), (["Przycisk nie zadziałał."], 2), "klik bez skutku przed „czekaj aż”: model dowiaduje się o tym od razu, a nie po 20 minutach", tekst(1))
sowa2.Pulpit.uspokoj = zwykle_uspokoj
c.skoncz()

# ---- odpowiedź, którą ktoś czyta ----
ek, _ = zaczyna("= Paryż ma dwa miliony mieszkańców, a cała aglomeracja dwanaście.", DALEJ)
czekaj(wolna)
powiedz("Ilu ludzi mieszka w Paryżu?")
czekaj(lambda: any("Paryż" in o for o in odpowiedzi()), 6)
wisi_do = s.zajete_do
konto(ek)
czekaj(lambda: pokazane("dziala")[1:], 12)
sprawdz(wisi_do - time.time() < 1.2, True, f"odpowiedzi na inne pytanie nie zasłania w połowie (zostało jej {max(0, wisi_do - time.time()):.1f} s)", s.ekran)
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 6), True, "   a potem robi resztę", s.ekran)

# ---- rozmowa w pokoju ----
import threading as _w  # noqa: E402
ek, _ = zaczyna(*["PAUZA 1.5\n" + DALEJ] * 8)
czekaj(wolna)
koniec_rozmowy = _w.Event()


def pokoj():
    while not koniec_rozmowy.is_set():
        s.ucho.put(("mowa", time.time()))
        for _ in range(6):
            s.ucho.put(("slychac", "no i wtedy on mówi że jutro", False))
            time.sleep(.2)
        time.sleep(1.2)


_w.Thread(target=pokoj, daemon=True).start()
time.sleep(.5)
konto(ek)
gotowe = czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 25)
koniec_rozmowy.set()
sprawdz((gotowe, len(silnik.pytania) <= 4), (True, True), f"rozmowa w pokoju nie przerywa jej bez końca (spojrzeń: {len(silnik.pytania) - 1})", s.ekran)
time.sleep(1.5)
s.mowi_do = 0

# ---- ktoś się odzywa ----
ek, _ = zaczyna("PAUZA 5\n-", "= Szesnasta.", DALEJ)
konto(ek)
czekaj(lambda: len(silnik.pytania) == 2, 6)
s.ekran.clear()
s.ucho.put(("mowa", time.time()))
powiedz("Która jest godzina?")
sprawdz(czekaj(lambda: "Szesnasta." in odpowiedzi(), 6), True, "zdanie wypowiedziane, gdy model patrzył, ma pierwszeństwo", (s.ekran, silnik.rundy))
sprawdz("Która jest godzina" in tekst(2) and "czekasz jeszcze, aż się zalogujesz" in tekst(2) and "przerwałam Ci sprawdzanie" in tekst(2), True, "a model wie, że na coś jeszcze czeka", tekst(2))
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 12), True, "potem wraca do sprawdzania i kończy tamto polecenie", (s.ekran, tekst(3)))
ek, _ = zaczyna("nie czekaj\nklik „Pobierz fakturę”\nsprawdź „Pobrano fakturę”\n= Pobrałam fakturę.")
c.zajeta = lambda: True   # sama jeszcze tego nie zauważyła
konto(ek)
powiedz("Już się zalogowałam.")
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 6) and c.cele, [], "„już” wypowiedziane na głos też wystarcza", (s.ekran, tekst(1)))
c.zajeta = lambda: s.zadanie is not None or not s.teksty.empty()

# ---- stop ----
ek, _ = zaczyna()
time.sleep(.2)
s.zajete_do = 0
powiedz("Stop.")
sprawdz(czekaj(lambda: "Już nie czekam." in odpowiedzi(), 4) and c.cele, [], "„stop” kończy czekanie", s.ekran)
sprawdz(any("zatrzymał czekanie, aż się zalogujesz" in p for p in s.przypisy), True, "i model się o tym dowie", s.przypisy)
ek, _ = zaczyna("PAUZA 5\n-")
konto(ek)
czekaj(lambda: len(silnik.pytania) == 2, 6)
powiedz("Stop.")
sprawdz(czekaj(lambda: "Już nie czekam." in odpowiedzi(), 4) and (c.cele, s.zadanie), ([], None), "także wtedy, gdy model właśnie patrzy", s.ekran)
ek, _ = zaczyna()
s.dziupla.zdarzenie({"t": "agent_stop", "nr": c.cele[0].w_uchu})
sprawdz(czekaj(lambda: "Już nie czekam." in odpowiedzi(), 4) and c.cele, [], "i krzyżyk przy tym wierszu w notchu", s.ekran)
ek, _ = zaczyna()
s.zajete_do = s.odpowiedz_od = 0
sprawdz((s.gest("dlon", .6), c.cele), ("nie czeka", []), "i podniesiona dłoń", s.ekran)

# ---- awaria, koniec czasu, agent ----
ek, _ = zaczyna("BEZ SIECI", DALEJ)
s.ekran.clear()
konto(ek)
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 8) and odpowiedzi(), ["Pobrałam fakturę."], "chwilowy brak sieci przy sprawdzaniu niczego nie psuje i nic o nim nie widać", (s.ekran, silnik.rundy))
ek, _ = zaczyna(*["BEZ SIECI"] * 12)
s.ekran.clear()
konto(ek)
sprawdz(czekaj(lambda: odpowiedzi(), 20) and (odpowiedzi(), c.cele, len(silnik.pytania)), (["Straciłam połączenie i już nie czekam, aż się zalogujesz."], [], 1 + czekanie.BLEDOW), "a gdy nie wraca, mówi, że przestała", (s.ekran, len(silnik.pytania)))
ek, _ = zaczyna("= Nie doczekałam się zalogowania. Powiedz, kiedy spróbować jeszcze raz.", pierwsza="klik „Zaloguj się”\nczekaj aż się zalogujesz | 5 s\n= Zaloguj się.")
sprawdz(czekaj(lambda: any("Nie doczekałam się" in o for o in odpowiedzi()), 12) and ("Minął czas" in tekst(1), c.cele), (True, []), "gdy minie czas, mówi, że się nie doczekała", (s.ekran, tekst(1)))
ek, _ = zaczyna("= Raport jest gotowy: 12 stron.", pierwsza="czekaj aż agent skończy raport", polecenie="Jak agent skończy raport, powiedz mi, ile ma stron")
a = s.agenci.zlec("raport", "Raport", "research")
s.agenci.zdarzenie(a, t="wynik", tekst="Raport ma 12 stron.")
sprawdz(czekaj(lambda: "Raport jest gotowy: 12 stron." in odpowiedzi(), 12) and "Raport ma 12 stron." in tekst(1) and "agent „Raport” skończył" in tekst(1), True, "doczekuje się też agenta i od razu zna jego wynik", (s.ekran, tekst(1)))

# ---- awaria w środku dalszej pracy ----
ek, _ = zaczyna("klik „Pobierz fakturę”\n", "AWARIA", "= Pobrałam fakturę.", "OK")
konto(ek)
sprawdz(czekaj(lambda: "Pobrałam fakturę." in odpowiedzi(), 8) and ek.dziennik.count(("klik", "Pobierz fakturę")), 1, "awaria po powrocie do pracy: nic nie dzieje się drugi raz", (s.ekran, ek.dziennik))
sprawdz(PYTA in tekst(3) and "Klikam „Zaloguj się”" in tekst(3) and "Klikam „Pobierz fakturę”" in tekst(3), True, "bo model wie, co zrobiła przed czekaniem i po nim", tekst(3))

# ---- po wszystkim ----
czekaj(wolna)
sprawdz([p for p in sowa2.DZIENNIK.rglob("*.jpg") if p.parent.name and not (p.parent / "przebieg.txt").exists()], [], "po samym patrzeniu nie zostają zrzuty bez opisu")
print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
