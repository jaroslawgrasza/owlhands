"""Rzeczy na później w całej Sowie: od linii modelu, przez zegar, po notch. Zegar przesuwa test, a nikt przy Macu to po prostu duże od_ruchu()."""
import os
import time
from datetime import datetime, timedelta

import przebieg
from przebieg import BLEDY, linie, s, silnik, sowa2, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el

TERAZ = datetime(2026, 12, 24, 16, 40, 30)
zegar, ruch, zamkniety, dzwonki, pokazy = [TERAZ], [1.0], [False], [], []
s.pory.teraz = lambda: zegar[0]
prawdziwe_od_ruchu = s.od_ruchu
s.od_ruchu = lambda: ruch[0]
s.zablokowany = lambda: zamkniety[0]
s.dzwonek = lambda: dzwonki.append(1)
stare_pokaz = s.pokaz
s.pokaz = lambda t, **d: (pokazy.append((t, d.get("tekst", ""))), stare_pokaz(t, **d))


def czekaj(co, limit=4):
    koniec = time.time() + limit
    while not co() and time.time() < koniec:
        time.sleep(0.02)
    return bool(co())


def na_wyspie(): return [" ".join(t.split()) for r, t in pokazy if r == "odpowiedz"]


def doczytaj():
    """Użytkownik zdążył przeczytać to, co wisi w notchu."""
    s.zajete_do = 0.0
    czekaj(lambda: not any(r.podana and not r.zrob for r in s.pory.rzeczy))


def minelo(**ile):
    """Mija tyle czasu, notch jest wolny, zegar robi jeden krok."""
    zegar[0] += timedelta(**ile)
    pokazy.clear()
    s.zajete_do = s.spokoj_do = 0.0
    s.krok_zegara()


def notatki():
    """Co program dopisze modelowi do następnego zdania."""
    return " ".join(s.przypisy)


print("--- linie modelu")
sprawdz([linie.rozbierz(l) for l in ("przypomnij za 10 min | Wyjmij pranie.", "zaplanuj w dni robocze 8:00 | Przejrzyj pocztę.", "odwołaj 3", "dziennik faktura wczoraj")],
        [("przypomnienie", {"kiedy": "za 10 min", "co": "Wyjmij pranie."}), ("zaplanuj", {"kiedy": "w dni robocze 8:00", "co": "Przejrzyj pocztę."}), ("odwolaj", {"numer": 3}), ("przypomnij", {"slowa": "faktura wczoraj"})], "zapis")
sprawdz([linie.rozbierz(l) for l in ("zaplanuj w dni robocze 8:00 | agent aplikacje | Poranna poczta | Przejrzyj nowe maile. Temat | nadawca.", "zaplanuj 22:00 | agent zasnął | sprawdź to")],
        [("zaplanuj", {"kiedy": "w dni robocze 8:00", "rodzaj": "aplikacje", "nazwa": "Poranna poczta", "co": "Przejrzyj nowe maile. Temat | nadawca."}), ("zaplanuj", {"kiedy": "22:00", "co": "agent zasnął | sprawdź to"})], "zadanie dla agenta w tle")
sprawdz(linie.nieczytelna("przypomnij jutro o praniu"), True, "przypomnienie bez kreski to błąd do poprawki, a nie odpowiedź dla użytkownika")

odp, _, pytan = zadanie("Przypomnij mi za dziesięć minut o praniu", Ekran(), "przypomnij za 10 min | Wyjmij pranie.")
sprawdz((odp, pytan), (["Przypomnę o 16:50."], 1), "potwierdza program, od razu i z policzoną godziną; model nie jest pytany drugi raz")
odp, _, pytan = zadanie("Codziennie w pracy o ósmej przejrzyj mi pocztę", Ekran(), "zaplanuj w dni robocze 8:00 | Przejrzyj nowe maile i powiedz, które są ważne.\n= Będę robić przegląd poczty.")
sprawdz((odp, pytan), (["Będę robić przegląd poczty."], 1), "gdy model sam odpowie, zostaje jego zdanie")
odp, _, pytan = zadanie("Przypomnij jutro i w sobotę", Ekran(), "przypomnij jutro 9:00 | Zadzwoń do banku.\nprzypomnij sobota 10:00 | Kup prezent.")
sprawdz((odp, pytan), (["Przypomnę jutro o 9:00. Przypomnę w sobotę 26 grudnia o 10:00."], 1), "dwie naraz: jedno potwierdzenie z obiema porami")
odp, _, pytan = zadanie("Przypomnij mi wieczorem o lekach", Ekran(), "przypomnij wieczorem | Weź leki.", "przypomnij 20:00 | Weź leki.")
sprawdz((odp, pytan, "Podaj dzień i godzinę" in tekst(1)), (["Przypomnę o 20:00."], 2, True), "niejasna pora wraca do modelu, a nie na chybił trafił")
odp, _, _ = zadanie("Jednak bez banku", Ekran(), "odwołaj 3")
sprawdz((odp, [r.numer for r in s.pory.rzeczy]), (["Odwołane: Zadzwoń do banku."], [1, 2, 4, 5]), "odwołanie")
odp, _, pytan = zadanie("Odwołaj siódme", Ekran(), "odwołaj 7", "= Nie mam takiego.")
sprawdz((odp, "1. " in tekst(1) and "Wyjmij pranie" in tekst(1)), (["Nie mam takiego."], True), "zły numer: model dostaje listę")

print("--- co model wie")
sprawdz("czwartek 24.12.2026" in s.dzis(TERAZ), True, "dzień tygodnia i data")
zadanie("Która godzina", Ekran(), "= Szesnasta.")
sprawdz(time.strftime("%d.%m.%Y, %H:%M") in tekst(0), True, "każda wiadomość mówi, jaki jest dzień: „jutro” i „w piątek” z samej godziny się nie wezmą")
sprawdz(("przypomnij KIEDY" in s.instrukcja(), "2. w dni robocze 8:00, polecenie: Przejrzyj nowe maile" in s.instrukcja()), (True, True), "nowa rozmowa zna zapis i listę")

print("--- przypomnienie o swojej porze")
dzwonki.clear()
minelo(minutes=9)
sprawdz((czekaj(na_wyspie, 0.4), dzwonki), (False, []), "przed czasem cisza")
s.przypisy.clear()
minelo(minutes=1, seconds=5)
sprawdz((czekaj(na_wyspie), na_wyspie(), dzwonki), (True, ["Wyjmij pranie."], [1]), "o czasie: zdanie w notchu i jeden dźwięk")
doczytaj()
sprawdz(("Wyjmij pranie." in notatki(), [r.numer for r in s.pory.rzeczy]), (True, [2, 4, 5]), "model wie, że użytkownik to zobaczył, a z listy znika")

zadanie("Przypomnij za pięć minut", Ekran(), "przypomnij za 5 min | Zadzwoń do mamy.")
zamkniety[0] = True
minelo(minutes=30)
sprawdz(czekaj(na_wyspie, 0.4), False, "na zablokowanym ekranie nie pokazuje: nikt by tego nie zobaczył")
zamkniety[0] = False
minelo(seconds=2)
sprawdz((czekaj(na_wyspie), na_wyspie()), (True, ["Miało być o 16:55: Zadzwoń do mamy."]), "po odblokowaniu mówi, z której to godziny")
doczytaj()

print("--- nikogo przy Macu")
zadanie("Przypomnij za pięć minut", Ekran(), "przypomnij za 5 min | Wyłącz piekarnik.")
ruch[0] = 400.0
minelo(minutes=5, seconds=1)
sprawdz((czekaj(na_wyspie), na_wyspie()), (True, ["Wyłącz piekarnik."]), "pokazuje o czasie, bo użytkownik może tylko patrzeć")
doczytaj()
minelo(minutes=20)
sprawdz(czekaj(na_wyspie, 0.4), False, "dalej nikogo: cisza")
ruch[0] = 1.0
minelo(seconds=1)
sprawdz((czekaj(na_wyspie), na_wyspie()), (True, ["Gdy Cię nie było: Wyłącz piekarnik."]), "po powrocie jeszcze raz")
minelo(seconds=1)
sprawdz(czekaj(na_wyspie, 0.4), False, "i tylko raz")

print("--- polecenie o swojej porze")
for numer in (4, 5):
    s.pory.odwolaj(numer)
ruch[0] = 1.0
silnik.rundy, silnik.pytania = ["= Przeglądam pocztę, dam znać."], []
s.przypisy.clear()
minelo(hours=15)
sprawdz(czekaj(lambda: silnik.pytania, 0.5), False, "użytkownik właśnie pisze: czeka na przerwę, żeby nie wejść mu w słowo")
ruch[0] = 5.0
poprzednie = s.poprzednie
sprawdz((czekaj(na_wyspie), na_wyspie()), (True, ["Przeglądam pocztę, dam znać."]), "w pierwszej przerwie rusza samo")
czekaj(lambda: s.zadanie is None)
sprawdz(("Nadeszła pora" in tekst(0), "Przejrzyj nowe maile i powiedz, które są ważne." in tekst(0), "Mikrofon usłyszał" in tekst(0), "po imieniu" in tekst(0)), (True, True, False, False),
        "model wie, że to zegar, a nie głos")
sprawdz((s.poprzednie is poprzednie, [d for d in s.dialog if d[1] == "uzytkownik" and "maile" in d[2]]), (True, []), "nie udaje słów użytkownika ani tego, że siedzi przy Macu")
sprawdz([(r.numer, r.termin.strftime("%d.%m")) for r in s.pory.rzeczy if r.numer == 2], [(2, "28.12")], "powtarzane czeka na następny dzień roboczy")

s.pory.dodaj("za 1 min", "Włącz tryb ciemny.", zrob=True)
silnik.rundy, silnik.pytania = ["czekaj 1\n= Zrobione.", "OK", "= Ciemno."], []
sowa2.Pulpit.uspokoj = lambda self, *a, **k: time.sleep(0.8) or True
z = s.wykonaj_zadanie("Zrób porządek na biurku", time.time())
zegar[0] += timedelta(minutes=2)
s.krok_zegara()
time.sleep(0.3)
sprawdz(z.dopiski + z.dopowiedziane, [], "nie dokleja się do polecenia, które właśnie trwa")
czekaj(lambda: len(silnik.pytania) >= 2 and "Włącz tryb ciemny" in tekst(len(silnik.pytania) - 1), 25)
sprawdz("Włącz tryb ciemny" in tekst(len(silnik.pytania) - 1), True, "rusza, gdy tamto się skończy i odpowiedź zniknie z notcha")
czekaj(lambda: s.zadanie is None)

s.pory.dodaj("za 1 min", "Otwórz kalendarz.", zrob=True)
silnik.rundy, silnik.pytania = ["= Już za późno na to."], []
minelo(hours=3)
czekaj(lambda: silnik.pytania and s.zadanie is None)
sprawdz("Miało to być" in tekst(0) and "straciło to sens" in tekst(0), True, "spóźnione polecenie: model wie o ile i sam ocenia, czy to jeszcze ma sens")

s.pory.dodaj("za 1 min", "Otwórz kalendarz.", zrob=True)
silnik.rundy, silnik.pytania, skroty = ["= Otwarty."], [], []
sowa2.skroty.wykonaj = lambda plan: skroty.append(plan["opis"]) or True
s.na_wierzchu = lambda sciezka: True   # skrót jest podstawiony, więc kalendarz naprawdę się nie otwiera
minelo(minutes=1, seconds=1)
sprawdz((czekaj(lambda: skroty), silnik.pytania), (True, []), "o czasie proste polecenie robi skrót, bez modelu")

s.pory.dodaj("za 1 min", "Sprawdź kurs euro.", zrob=True)
silnik.rundy, silnik.pytania = ["= Notatki są otwarte.", "= Euro po 4,31."], []
s.teksty.put(("tekst", "Sowa.", time.time(), 0.0, 0.5))
time.sleep(0.2)
minelo(minutes=1, seconds=1)
time.sleep(0.5)
sprawdz(silnik.pytania, [], "po samym „Sowa” polecenie z zegara nie wchodzi użytkownikowi w słowo")
s.teksty.put(("tekst", "Pokaż moje najnowsze notatki.", time.time(), 0.0, 1.0))
czekaj(lambda: len(silnik.pytania) >= 2, 15)
sprawdz(("najnowsze notatki" in tekst(0), "kurs euro" in tekst(0), "kurs euro" in tekst(1)), (True, False, True), "najpierw to, co powiedział, a potem zaplanowane")
czekaj(lambda: s.zadanie is None)

ostatnia = s.pory.dodaj("za 1 min", "Otwórz Safari.", zrob=True)
s.zajete_do = time.time() + 1.0
silnik.pytania = []
zegar[0] += timedelta(minutes=2)
s.krok_zegara()
s.pory.odwolaj(ostatnia.numer)
sprawdz(czekaj(lambda: silnik.pytania, 1.8), False, "odwołane w ostatniej chwili już nie rusza")

print("--- zadanie dla agenta w tle")
for r in list(s.pory.rzeczy):
    s.pory.odwolaj(r.numer)
odp, _, pytan = zadanie("Codziennie rano przejrzyj mi pocztę", Ekran(), "zaplanuj codziennie 8:00 | agent aplikacje | Poranna poczta | Przejrzyj nowe maile.")
sprawdz((odp, pytan), (["Będę to robić codziennie o 8:00, pierwszy raz jutro."], 1), "potwierdza program, jak każdą rzecz na później", odp)
poczta = s.pory.rzeczy[0]
sprawdz((poczta.rodzaj, poczta.nazwa, poczta.prosba), ("aplikacje", "Poranna poczta", "Codziennie rano przejrzyj mi pocztę"), "z rodzajem, nazwą i słowami użytkownika")
sprawdz("codziennie 8:00, agent aplikacje „Poranna poczta”: Przejrzyj nowe maile." in s.instrukcja(), True, "a nowa rozmowa wie, kto to robi")


def agenci(): return list(s.agenci.agenci.values())


def do_terminu(r, **pozniej):
    silnik.rundy, silnik.pytania = [], []
    minelo(seconds=(r.termin - zegar[0]).total_seconds() + 1, **pozniej)


bylo = len(agenci())
ruch[0] = 0.2
s.przypisy.clear()
do_terminu(poczta)
sprawdz((len(agenci()) - bylo, silnik.pytania), (1, []), "rusza od razu, choć użytkownik pisze: agent mu nie przeszkadza, a model nie jest potrzebny")
a = agenci()[-1]
sprawdz((a.rodzaj, a.nazwa, a.zadanie.startswith("Przejrzyj nowe maile.\n"), "Poprzednim razem" in a.zadanie), ("aplikacje", "Poranna poczta", True, False), "z całym zadaniem")
sprawdz(f"agent {a.numer}" in notatki() and "Poranna poczta" in notatki(), True, "model wie, kto pracuje i nad czym", notatki())
sprawdz(poczta.termin.date() > zegar[0].date(), True, "następny raz jutro")
s.agenci.zdarzenie(a, t="wynik", tekst="Trzy ważne: bank, Ania i kurier.")
sprawdz((czekaj(na_wyspie), na_wyspie()), (True, ["Poranna poczta: Trzy ważne: bank, Ania i kurier."]), "wynik pokazuje się jak każdy inny")
zamkniety[0] = True
do_terminu(poczta)
sprawdz(len(agenci()) - bylo, 1, "na zablokowanym ekranie w programach nie da się klikać, więc czeka")
ceny = s.pory.dodaj("za 1 min", "Sprawdź ceny lotów.", zrob=True, rodzaj="szukanie", nazwa="Ceny lotów")
do_terminu(ceny)
sprawdz([x.nazwa for x in agenci()[bylo + 1:]], ["Ceny lotów"], "a szukanie w internecie rusza, żeby wynik był gotowy po powrocie")
zamkniety[0] = False
minelo(seconds=1)
sprawdz([x.nazwa for x in agenci()[bylo + 2:]], ["Poranna poczta"], "po odblokowaniu rusza i tamto")
sprawdz(("„Trzy ważne: bank, Ania i kurier.”" in agenci()[-1].zadanie, a.z_sieci, agenci()[-1].z_sieci), (True, False, True), "z poprzednim wynikiem do porównania i ze znakiem, że to cudze słowa", agenci()[-1].zadanie)

prawdziwe_zlec, prob = s.agenci.zlec, []


def bez_miejsca(*a, **k):
    prob.append(1)
    raise sowa2.agenci_mod.ZaDuzo("Pracuje już 4 agentów.")


s.agenci.zlec = bez_miejsca
do_terminu(poczta)
minelo(seconds=1)
sprawdz((len(prob), poczta.termin <= zegar[0]), (1, True), "nie ma wolnego agenta: zadanie nie przepada i nie próbuje w kółko")
s.agenci.zlec = prawdziwe_zlec
poczta.nie_przed = 0.0
ile = len(agenci())
minelo(minutes=1)
sprawdz((len(agenci()) - ile, poczta.termin > zegar[0]), (1, True), "rusza, gdy zwolni się miejsce")


def padl(*a, **k): raise OSError(35, "Resource temporarily unavailable")


s.agenci.zlec = padl
do_terminu(poczta)
s.agenci.zlec = prawdziwe_zlec
poczta.nie_przed, ile = 0.0, len(agenci())
minelo(minutes=1)
sprawdz(len(agenci()) - ile, 1, "proces agentów nie wstał: zadanie wraca, a zegar idzie dalej")

s.krok_o = time.time() - 3000      # Mac spał
ile = len(agenci())
do_terminu(poczta)
sprawdz(len(agenci()) - ile, 0, "zaraz po przebudzeniu Maca nie ma jeszcze sieci, a bez niej agent poddałby się od razu")
s.siec_od = 0.0
minelo(seconds=1)
sprawdz(len(agenci()) - ile, 1, "rusza chwilę później")

euro = s.pory.dodaj("codziennie 9:00", "Sprawdź kurs euro.", zrob=True)
z = sowa2.Zadanie("Sprawdź kurs euro.", s, 0.0)
z.pora, s.arg.na_sucho = euro, False
next(f for f in s.narzedzia_agentow(z) if f.name == "zlec_agentowi").call({"zadanie": "Sprawdź kurs euro.", "nazwa": "Kurs euro", "rodzaj": "szukanie"})
s.arg.na_sucho = True
s.agenci.zdarzenie(agenci()[-1], t="wynik", tekst="4,31 zł.")
sprawdz((euro.wynik, "„4,31 zł.”" in euro.dla_modelu(zegar[0])), ("4,31 zł.", True), "gdy polecenie dostała Sowa, a zleciła je agentowi, jego wynik też czeka na następny raz")
for r in list(s.pory.rzeczy):
    s.pory.odwolaj(r.numer)
for x in agenci():
    x.stan = "gotowe"
s.pokaz_agentow()

print("--- wynik agenta, gdy nikogo nie ma")
agent = sowa2.types.SimpleNamespace(numer=1, nazwa="Ceny lotów", stan="gotowy") if hasattr(sowa2, "types") else type("A", (), {"numer": 1, "nazwa": "Ceny lotów", "stan": "gotowy"})()
ruch[0] = 500.0
pokazy.clear()
s.zajete_do = 0.0
s.zanies(agent, {"t": "wynik", "tekst": "Najtaniej 320 zł w piątek."})
sprawdz((czekaj(na_wyspie), na_wyspie()), (True, ["Ceny lotów: Najtaniej 320 zł w piątek."]), "pokazuje od razu")
ruch[0] = 0.5
minelo(seconds=1)
sprawdz((czekaj(na_wyspie), na_wyspie()), (True, ["Gdy Cię nie było: Ceny lotów: Najtaniej 320 zł w piątek."]), "i jeszcze raz po powrocie")

print("--- ekran zablokowany w chwili, gdy rzecz czeka na swoją kolej")
sowa2.Pulpit.uspokoj = lambda self, *a, **k: True
for r in list(s.pory.rzeczy):
    s.pory.odwolaj(r.numer)
s.pory.dodaj("za 1 min", "Sprawdź pocztę w Mailu.", zrob=True)
silnik.rundy, silnik.pytania = ["= Sprawdzam pocztę."], []
ruch[0] = 0.3
minelo(minutes=1, seconds=1)
sprawdz(czekaj(lambda: silnik.pytania, 0.4), False, "użytkownik pisze: polecenie czeka")
zamkniety[0], ruch[0] = True, 5.0
sprawdz(czekaj(lambda: silnik.pytania, 1.0), False, "zablokował ekran: ręce Sowy nie ruszą na oknie z hasłem")
zamkniety[0] = False
minelo(seconds=1)
sprawdz(czekaj(lambda: silnik.pytania, 2), True, "po odblokowaniu rusza")
czekaj(lambda: s.zadanie is None)

s.pory.dodaj("za 1 min", "Weź leki.")
zegar[0] += timedelta(minutes=1, seconds=1)
pokazy.clear()
dzwonki.clear()
s.zajete_do = time.time() + 0.6      # w notchu wisi jeszcze poprzednia odpowiedź
s.krok_zegara()
zamkniety[0] = True
sprawdz((czekaj(na_wyspie, 1.3), dzwonki), (False, []), "przypomnienie, które czekało na wolny notch, nie wyskakuje na zablokowanym ekranie")
zamkniety[0] = False
minelo(minutes=20)
sprawdz((czekaj(na_wyspie), "Weź leki." in " ".join(na_wyspie())), (True, True), "tylko po odblokowaniu", na_wyspie())

zamkniety[0] = True
sowa2.obecnosc.od_ruchu = lambda: 0.2
sprawdz(prawdziwe_od_ruchu() > 60, True, "na zablokowanym ekranie nikt niczego nie czyta, choć ostatni klawisz padł przed chwilą: wynik agenta wróci po odblokowaniu")
zamkniety[0] = False
sprawdz(prawdziwe_od_ruchu(), 0.2, "a na odblokowanym liczy się ostatni klawisz")

print("--- ktoś jest w połowie zdania")
for r in list(s.pory.rzeczy):
    s.pory.odwolaj(r.numer)
pora_czeka, sowa2.PORA_CZEKA_S = sowa2.PORA_CZEKA_S, 0.2
s.pory.dodaj("za 1 min", "Sprawdź kurs dolara.", zrob=True)
silnik.rundy, silnik.pytania = ["= Dolar po 3,90."], []
ruch[0] = 60.0
s.mowi_do = time.time() + 1.2
minelo(minutes=1, seconds=1)
sprawdz(czekaj(lambda: silnik.pytania, 1.0), False, "polecenie z zegara nie wchodzi mu w słowo: jego własne zdanie dokleiłoby się do cudzej pracy")
sprawdz(czekaj(lambda: silnik.pytania, 2), True, "rusza, gdy skończy")
czekaj(lambda: s.zadanie is None)
przerwy, sowa2.PRZERWY_NAJDLUZEJ_S = sowa2.PRZERWY_NAJDLUZEJ_S, 0.6
s.pory.dodaj("za 1 min", "Sprawdź kurs funta.", zrob=True)
silnik.rundy, silnik.pytania = ["= Funt po 5,10."], []
s.mowi_do = time.time() + 60     # telewizor
minelo(minutes=1, seconds=1)
sprawdz(czekaj(lambda: silnik.pytania, 3), True, "a telewizor nie wstrzyma go na zawsze")
czekaj(lambda: s.zadanie is None)
s.mowi_do, sowa2.PRZERWY_NAJDLUZEJ_S, sowa2.PORA_CZEKA_S = 0.0, przerwy, pora_czeka

print("--- podane o czasie, ale notch był długo zajęty")
s.pory.dodaj("za 1 min", "Wyjdź na pociąg o 17:20.")
pokazy.clear()
s.zajete_do = time.time() + 0.5
zegar[0] += timedelta(minutes=1, seconds=1)
mialo = s.pory.rzeczy[0].termin
s.krok_zegara()
zegar[0] += timedelta(minutes=30)
sprawdz((czekaj(na_wyspie), na_wyspie()), (True, [f"Miało być o {mialo:%-H:%M}: Wyjdź na pociąg o 17:20."]), "przypomnienie mówi, na kiedy było")
doczytaj()
s.pory.dodaj("za 1 min", "Otwórz kalendarz.", zrob=True)
silnik.rundy, silnik.pytania = ["= Już za późno na to."], []
s.zajete_do = time.time() + 0.5
zegar[0] += timedelta(minutes=1, seconds=1)
s.krok_zegara()
zegar[0] += timedelta(minutes=30)
czekaj(lambda: silnik.pytania and s.zadanie is None)
sprawdz(silnik.pytania and "Miało to być" in tekst(0), True, "a o poleceniu decyduje model, bo mogło już stracić sens", silnik.pytania and tekst(0)[-400:])
czekaj(lambda: s.zadanie is None)

print("--- powtarzane")
r = s.pory.dodaj("co 45 min", "Przejrzyj nowe maile.", zrob=True)
for raz in ("pierwszy", "drugi"):
    silnik.rundy, silnik.pytania = ["= Przejrzane."], []
    ruch[0] = 0.3
    minelo(seconds=(r.termin - zegar[0]).total_seconds() + 1)
    sprawdz(czekaj(lambda: silnik.pytania, 0.5), False, f"{raz} raz nie wchodzi w środek pisania")
    ruch[0] = 5.0
    czekaj(lambda: silnik.pytania and s.zadanie is None)
    if r.czeka:
        r.czeka -= 45 * 60     # do następnego razu mija prawdziwe 45 minut, a w teście tylko chwila
s.pory.odwolaj(r.numer)
r = s.pory.dodaj("codziennie 9:00", "Przejrzyj nowe maile.", zrob=True)
mialo_byc = r.termin
silnik.rundy, silnik.pytania = ["= Przejrzane."], []
minelo(seconds=(r.termin - zegar[0]).total_seconds() + 3600)
czekaj(lambda: silnik.pytania and s.zadanie is None)
sprawdz((f"Miało to być dziś o {mialo_byc:%-H:%M}" in tekst(0), r.termin > mialo_byc), (True, True), "spóźnione powtarzane mówi o tym razie, a nie o następnym", tekst(0)[:600])
s.pory.odwolaj(r.numer)

print("--- rozmowa na głos w czasie polecenia o ustalonej porze")
# Dwa zadania klikały na zmianę, a „stop” zatrzymywało tylko to z rozmowy.
s.pory.dodaj("za 1 min", "Posprzątaj zakładki.", zrob=True)
silnik.rundy, silnik.pytania = ["czekaj 1\n= Zrobione.", "OK"], []
sowa2.Pulpit.uspokoj = lambda self, *a, **k: time.sleep(1.2) or True
minelo(minutes=1, seconds=1)
czekaj(lambda: s.zadanie is not None and s.zadanie.pora is not None)
zaplanowane, blad = s.zadanie, ""
try:
    s.zadanie_z_rozmowy("Kliknij Safari", "")
except sowa2.ToolError as b:
    blad = str(b)
sprawdz((s.zadanie is zaplanowane, "Wait" in blad), (True, True), "Omnio czeka, aż tamto się skończy, więc „stop” trafia w to, co klika", blad)
s.przerwij(s.zadanie, "„stop”")
z, _ = s.zadanie_z_rozmowy("Kliknij Safari", "")
sprawdz(s.zadanie is z, True, "a po „stop” klika od razu")
s.po_zadaniu_z_rozmowy(z, "")

print("\nBŁĘDY:", BLEDY or "brak", flush=True)
os._exit(bool(BLEDY))
