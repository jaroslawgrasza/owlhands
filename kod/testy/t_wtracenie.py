"""Słowa rzucone w trakcie pracy: Sowa reaguje po paru sekundach, a nie dopiero, gdy skończy wszystko, co zapisał model.

25.12.2026, układanie puzzli: „ile by ci to zajęło?” dostało odpowiedź po 31 s, a „bez patrzenia na obrazek” dotarło do modelu po 17 s.
Dwa dni wcześniej „to nie to” czekało 41 s, bo Sowa słuchała, co gra. W dziennikach z trzech dni 29 z 507 takich zdań czekało co najmniej 10 s.
"""
import os
import threading
import time

os.environ["SOWA_SLUCH_ASTRY"] = "1"   # domyślnie wyłączony, bo wysyła dźwięk do OpenAI
from przebieg import BLEDY, PRAWDZIWY, s, silnik, sowa2, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el

sowa2.czas_czytania = lambda t: 1.2


def ekran(wolno_s=0.0):
    ek = Ekran(el("A"), el("B", y=200), el("C", y=300), aplikacja="Próbna")
    for n in "ABC":
        ek.skutki[n] = lambda: time.sleep(wolno_s)
    return ek


def powie(*co):
    """(po ilu sekundach od początku, co): mówi to w trakcie pracy."""
    def w_trakcie(z):
        start = time.time()
        for po, slowa in co:
            time.sleep(max(0, start + po - time.time()))
            if s.zadanie is z:
                s.wykonaj_zadanie(slowa, time.time())
    return w_trakcie


def progi(dluga=5.0, kolejka=2.0, odstep=10.0):
    sowa2.DLUGA_S, sowa2.KOLEJKA_S, sowa2.ODSTEP_WTRACEN_S = dluga, kolejka, odstep


def zrobione(ek): return "".join(x[1] for x in ek.dziennik if x[0] in ("klik", "naciśnięte"))
def widac(): return [(t, d.get("tekst", "").replace("\xa0", " ")) for t, d in s.ekran if t in ("dziala", "odpowiedz")]


print("--- długa wiadomość modelu")
progi(dluga=0.6)
ek, t0 = ekran(), time.time()
odp, _, ile = zadanie("poklikaj po kolei", ek, "klik „A”\nPAUZA 6\nklik „B”\n", "klik „C”\nsprawdź „C”\n= Zrobione, tylko C.", "OK", w_trakcie=powie((.3, "to nie to kliknij C")))
sprawdz((odp[-1:], zrobione(ek), silnik.przerwan), (["Zrobione, tylko C."], "AC", 1), "nie czeka na resztę wiadomości i robi po nowemu", (odp, ek.dziennik))
sprawdz(silnik.kiedy[1] - t0 < 2, True, "słowa docierają do modelu od razu", round(silnik.kiedy[1] - t0, 2))
sprawdz([w in tekst(1) for w in ("Wyniki akcji:", "to nie to kliknij C", "urwał", "To nie „stop”")], [True] * 4, "model wie, co zdążył zrobić i czemu jego wiadomość się urwała", tekst(1))

print("--- poprawka w trakcie wyszukiwania")
ek = Ekran(el("Szukaj", "AXTextField"), aplikacja="Próbna")
def po_skrocie(z):
    koniec = time.time() + 1
    while z.pierwsza_akcja is None and time.time() < koniec:
        time.sleep(.005)
    s.wykonaj_zadanie("Nie, jednak Kraków", time.time())

odp, ak, ile = zadanie("Znajdź Radom", ek, "skrót cmd+f\nPAUZA 2\npisz Radom\n", "pisz Kraków\n= Zmieniłam.", "OK", w_trakcie=po_skrocie)
sprawdz(ak, [("skrót", "cmd+f"), ("pisz", "Kraków")], "zmiana miasta nie przepuszcza starego tekstu")
sprawdz("Nie, jednak Kraków" in tekst(1) and silnik.kiedy[1] - silnik.kiedy[0] < 1, True, "poprawka nie czeka na zakończenie starej odpowiedzi")

print("--- jeszcze myśli i nic nie zrobił")
ek, t0 = ekran(), time.time()
odp, _, ile = zadanie("policz to dokładnie", ek, "PAUZA 6\nklik „A”\n", "= Policzyłam po swojemu.", w_trakcie=powie((.2, "licz bez patrzenia na obrazek")))
sprawdz((odp, zrobione(ek), silnik.przerwan), (["Policzyłam po swojemu."], "", 1), "przerwane myślenie to nie błąd", odp)
sprawdz((silnik.kiedy[1] - t0 < 2, "bez patrzenia na obrazek" in tekst(1), "urwał" in tekst(1)), (True, True, True), "a słowa idą w następnej wiadomości", tekst(1))

print("--- model dawno skończył pisać, a ręce mają co robić")
progi()
ek, t0 = ekran(.3), time.time()
odp, _, ile = zadanie("poklikaj po kolei", ek, "klik „A”\n" * 12, "klik „B”\nsprawdź „B”\n= Zrobione, zmieniłam na B.", "OK", w_trakcie=powie((.4, "nie te kliknij B")))
sprawdz((odp[-1:], zrobione(ek)[-1], 1 <= zrobione(ek).count("A") <= 2, silnik.przerwan), (["Zrobione, zmieniłam na B."], "B", True, 0), "po poprawce zostaje najwyżej kliknięcie już w toku", (odp, zrobione(ek)))
sprawdz(("Nie zrobione: najpierw przeczytaj" in tekst(1), "nie te kliknij B" in tekst(1), silnik.kiedy[1] - t0 < 2.5), (True, True, True), "a model wie, których nie zrobiła", round(silnik.kiedy[1] - t0, 2))
ek = ekran(.3)
odp, _, ile = zadanie("poklikaj po kolei", ek, "klik „A”\nklik „A”\nklik „A”\n", "= Zrobione.", w_trakcie=powie((.2, "i napisz mi ile razy")))
sprawdz((zrobione(ek), "ile razy" in tekst(1)), ("AAA", True), "krótką serię kończy: przepisywanie jej od nowa trwałoby dłużej")

print("--- słucha, co gra")
progi()
slucha = []


def nagraj(sekundy, stop):
    t = time.time()
    while time.time() - t < 4:
        if stop.wait(.02):
            break
    slucha.append(time.time() - t)
    return None if stop.is_set() else __import__("pathlib").Path("/nie/ma/takiego.wav")


s.nagraj_dzwiek = nagraj
s.sluch = __import__("types").SimpleNamespace(posluchaj=lambda plik, pytanie, dosc=None: "To „Vaterland”.")
t0 = time.time()
odp, _, ile = zadanie("znajdź tę piosenkę", ekran(), "posłuchaj 15 co to za utwór\n", "klik „B”\n= Włączyłam następną.", "OK", w_trakcie=powie((.5, "to nie to")))
sprawdz((odp[-1:], slucha[0] < 1.2, "to nie to" in tekst(1), "przestałam słuchać" in tekst(1)), (["Włączyłam następną."], True, True, True), "„to nie to” przerywa słuchanie", (odp, slucha, tekst(1)))
odp, _, ile = zadanie("znajdź tę piosenkę", ekran(), "posłuchaj 15 co to za utwór\n", "= To „Vaterland”.", w_trakcie=powie((.5, "mhm")))
sprawdz((odp[-1:], slucha[1] > 3), (["To „Vaterland”."], True), "„mhm” go nie przerywa", (odp, slucha))

print("--- kiedy nie przerywać")
progi(dluga=0.6)
for slowa in ("dobra", "mhm", "no super"):
    odp, _, ile = zadanie("poklikaj po kolei", ekran(), "klik „A”\nPAUZA 1.5\nklik „B”\nsprawdź „B”\n= Zrobione.", "-", "-", w_trakcie=powie((.2, slowa)))
    sprawdz(silnik.przerwan, 0, f"„{slowa}” niczego nie zmienia, więc model pisze dalej")
progi()
odp, _, ile = zadanie("poklikaj po kolei", ekran(), "klik „A”\nPAUZA 1.0\nklik „B”\n", "= Zrobione.", w_trakcie=powie((.2, "i jeszcze powiedz mi ile to trwało")))
sprawdz((silnik.przerwan, "ile to trwało" in tekst(1), "urwał" in tekst(1)), (0, True, False), "krótka wiadomość kończy się sama, a słowa idą z jej wynikami", tekst(1))
progi(dluga=0.4)
s.pada, s.mowi_do = True, time.time() + 1.6
threading.Timer(1.6, lambda: setattr(s, "pada", False)).start()
odp, _, ile = zadanie("poklikaj po kolei", ekran(), "klik „A”\nPAUZA 6\n", "= Zrobione.", w_trakcie=powie((.2, "a ile")))
sprawdz(1.4 < silnik.kiedy[1] - silnik.kiedy[0] < 2.4, True, "gdy ktoś jeszcze mówi, Sowa czeka na koniec zdania, bo model usłyszałby pół", round(silnik.kiedy[1] - silnik.kiedy[0], 2))

print("--- rozmowa w pokoju nie zagłodzi pracy")
progi(dluga=0.3, odstep=1.0)
rundy = ["PAUZA 1.2\nklik „A”\n"] * 14 + ["= Zrobione."]
zadanie("rób to długo", ekran(), *rundy, w_trakcie=powie(*((.4 + .7 * i, f"no i wtedy ona mówi {i}") for i in range(13))))
sprawdz(3 <= silnik.przerwan <= 5, True, "przerwy między urwaniami rosną, więc praca idzie dalej", silnik.przerwan)

print("--- rozmowa w pokoju nie urywa myślenia")
pytana, do_sowy = [], s.zgody.do_sowy


def ocen(polecenie, slowa):
    pytana.append(slowa)
    time.sleep(.3)
    return "to nie to" in slowa


s.zgody.do_sowy = ocen
progi(dluga=0.5, odstep=0.5)
namysl = "PAUZA 3\nklik „A”\nsprawdź „A”\n= Ułożone."
t0 = time.time()
odp, _, ile = zadanie("ułóż te puzzle", ekran(), namysl, "-", "-", w_trakcie=powie((.3, "Hej, Marto"), (1.6, "musi się zastanowić")))
sprawdz((silnik.przerwan, odp[:1], len(pytana)), (0, ["Ułożone."], 2), "25.12.2026 o 20:33 trzy takie zdania w minutę kasowały za każdym razem cały namysł, razem 20 s", (odp, pytana))
sprawdz("Hej, Marto" in tekst(1) or "Hej, Marto" in str(silnik.wyniki if hasattr(silnik, "wyniki") else ""), True, "model i tak je dostaje, tylko później", tekst(1))
pytana.clear()
t0 = time.time()
odp, _, ile = zadanie("ułóż te puzzle", ekran(), "PAUZA 6\nklik „A”\n", "= Dobrze, inne.", w_trakcie=powie((.2, "Hej, Marto"), (1.4, "to nie to weź inne")))
sprawdz((silnik.przerwan, odp[-1:], silnik.kiedy[1] - t0 < 3), (1, ["Dobrze, inne."], True), "a poprawka do Sowy dalej urywa", (odp, silnik.kiedy[1] - t0, pytana))
pytana.clear()
progi()
ek = ekran(.3)
zadanie("poklikaj po kolei", ek, "klik „A”\n" * 12, "klik „B”\nsprawdź „B”\n= Zmieniłam na B.", "OK", w_trakcie=powie((.4, "nie te kliknij B")))
sprawdz((pytana, zrobione(ek).count("A") <= 6), ([], True), "gdy ręce już klikają, na ocenę nie ma co czekać", (pytana, zrobione(ek)))
s.zgody.do_sowy = do_sowy

print("--- samo „mhm” na koniec")
progi()
for slowo in ("mhm", "dobra", "tak"):
    odp, _, ile = zadanie("policz to", ekran(), "PAUZA 1\n= Wyszło siedem.", "= To było niepotrzebne.", w_trakcie=powie((.3, slowo)))
    sprawdz((odp, ile), (["Wyszło siedem."], 1), f"„{slowo}” nie wstrzymuje gotowej odpowiedzi na jeszcze jedną turę")
odp, _, ile = zadanie("policz to", ekran(), "= Wyszło siedem. Zapisać?\nPAUZA 1\n", "= Zapisane.", w_trakcie=powie((.6, "tak")))
sprawdz((odp[-1:], ile), (["Zapisane."], 2), "ale „tak” na pytanie, które już widać, to odpowiedź", odp)

print("--- spóźnione słowa")
progi(dluga=0.8)
mozg = __import__("mozg")
mozg.NASTEPNA_S = 0.2
odp, _, ile = zadanie("poklikaj po kolei", ekran(), "klik „A”\nPAUZA 6\n", "= Już wiem.", w_trakcie=powie((.7, "to nie to okno")))
mozg.NASTEPNA_S = 10
sprawdz((silnik.przerwan, "to nie to okno" in tekst(1), "urwał" in tekst(1)), (1, True, True), "padły, gdy ostatnia akcja miała już swój wynik: idą razem z nim, a nie po następnej", tekst(1))

print("--- odpowiedź w środku pracy")
progi(dluga=0.5)
ek = ekran()
s.ekran.clear()
odp, _, ile = zadanie("poklikaj po kolei", ek, "klik „A”\nPAUZA 6\n", "= Zrobiłam połowę.\nklik „B”\nPAUZA 2\nklik „C”\nsprawdź „C”\n= Gotowe, wszystkie trzy.", "OK",
                      w_trakcie=powie((.2, "ile już zrobiłaś")))
sprawdz((odp, zrobione(ek)), (["Zrobiłam połowę.", "Gotowe, wszystkie trzy."], "ABC"), "odpowiada i pracuje dalej", (odp, ek.dziennik))
kolej = widac()
i = kolej.index(("odpowiedz", "Zrobiłam połowę."))
sprawdz(kolej[i + 1:i + 2], [("dziala", "Klikam „B”")], "po przeczytaniu odpowiedzi znowu widać, co robi", kolej)
sprawdz("= ZDANIE" in tekst(1) and "linia dalej" in tekst(1), True, "model wie, że na pytanie odpowiada w biegu", tekst(1))

kiedy = []
stara = s.wyspa
s.wyspa = lambda t, **d: (kiedy.append((time.time(), t, d)), stara(t, **d))


def przeslonieta(odpowiedz):
    """Po ilu sekundach od pokazania tej odpowiedzi wyspa pokazała pracę albo inną odpowiedź."""
    i = next(i for i, (_, r, d) in enumerate(kiedy) if r == "odpowiedz" and odpowiedz in d["tekst"].replace("\xa0", " "))
    return next(((t - kiedy[i][0], r, d) for t, r, d in kiedy[i + 1:] if r in ("dziala", "plan", "odpowiedz")), None)


odp, _, _ = zadanie("poklikaj po kolei", ekran(), "klik „A”\nPAUZA 6\n", "= Zrobiłam połowę.\nklik „B”\nPAUZA 2\nklik „C”\n", "OK", w_trakcie=powie((.2, "ile już zrobiłaś")))
po, co, dane = przeslonieta("Zrobiłam połowę.")
sprawdz((1.0 < po < 1.8, co, "punkt" in dane), (True, "dziala", False), "„Klikam…” nie zasłania odpowiedzi, zanim da się ją przeczytać, i nie wskazuje po fakcie, gdzie kliknęła", round(po, 2))
sprawdz(odp, ["Zrobiłam połowę.", "Gotowe."], "odpowiedź ze środka nie wraca na koniec jako wynik całości")
kiedy.clear()
zadanie("poklikaj po kolei", ekran(), "klik „A”\nPAUZA 6\n", "= Zrobiłam połowę.\nklik „B”\n", "PAUZA 2\n= Gotowe.", w_trakcie=powie((.2, "ile już zrobiłaś")))
sprawdz(przeslonieta("Zrobiłam połowę.")[1:2] + (przeslonieta("Zrobiłam połowę.")[2]["tekst"].replace("\xa0", " "),), ("dziala", "Klikam „B”"), "gdy model myśli dalej, po odpowiedzi wraca to, co robi")

kiedy.clear()
odp, _, ile = zadanie("rozwiąż to sudoku", ekran(), "PAUZA 6\n", "= Około pół minuty.\ndalej", "PAUZA 2\nklik „B”\nsprawdź „B”\n= Rozwiązałam.", "OK", w_trakcie=powie((.2, "a ile ci to zajmie")))
sprawdz(odp, ["Około pół minuty.", "Rozwiązałam."], "odpowiada od razu, a do pracy wraca w następnej wiadomości", odp)
i = next(i for i, k in enumerate(kiedy) if k[1] == "odpowiedz")
sprawdz([(1.0 < k[0] - kiedy[i][0] < 1.8, k[1], k[2]["tekst"]) for k in kiedy[i + 1:i + 2]], [(True, "slyszy", "rozwiąż to sudoku")], "a gdy jeszcze nic nie zrobiła, po odpowiedzi wraca polecenie, nad którym myśli", [k[1:] for k in kiedy])

print("--- zwykła odpowiedź z zaznaczeniem na ekranie")
kiedy.clear()
odp, _, _ = zadanie("o której mam spotkanie", ekran(), "= O piętnastej.\nklik „A”\n", "OK")
sprawdz((odp, [r for _, r, _ in kiedy if r in ("dziala", "odpowiedz")]), (["O piętnastej."], ["odpowiedz"]), "zostaje na wyspie przez cały czas i nie pokazuje się drugi raz", [k[1:] for k in kiedy])
kiedy.clear()
odp, _, _ = zadanie("o której mam spotkanie i otwórz resztę", ekran(), "= O piętnastej.\nklik „A”\nPAUZA 2\nklik „B”\n", "OK")
sprawdz((odp, [r for _, r, _ in kiedy if r in ("dziala", "odpowiedz")]), (["O piętnastej.", "O piętnastej."], ["odpowiedz", "dziala", "dziala", "odpowiedz"]), "a gdy praca trwa dłużej, wraca na koniec, jak dotąd", [k[1:] for k in kiedy])

print("--- następne polecenie nie czeka na poprzednią odpowiedź")
kiedy.clear()
zadanie("o której mam spotkanie", ekran(), "= O piętnastej.\nklik „A”\n", "OK")
zadanie("kliknij B", ekran(), "klik „B”\nsprawdź „B”\n= Kliknęłam.", "OK")
sprawdz([d["tekst"].replace("\xa0", " ") for _, r, d in kiedy if r in ("dziala", "odpowiedz")][:2], ["O piętnastej.", "Klikam „B”"], "nowa praca od razu widoczna")
s.wyspa = stara

print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
