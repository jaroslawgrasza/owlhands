"""W pokoju ktoś mówi albo gra telewizor. Odpowiedź wraca po cudzym zdaniu, ale nie w kółko, a przypomnienie na 18:00 pokazuje się o 18:00,
a nie wtedy, gdy telewizor umilknie. Udawany model, ekran i ucho."""
import os
import threading
import time
from datetime import timedelta

from atrapa import czekaj, sowa2, zbuduj

BLEDY = []
s = zbuduj()
m = s.mozg
DZWONKI = []
s.skacze, s.dzwonek = False, lambda: DZWONKI.append(1)
sowa2.czas_czytania = lambda tekst: 2.0
ODP = "Najbliższy pociąg do Gdańska jest o 17:42."


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def zdanie(t): s.ucho.put(("tekst", t, time.time(), 0.3, 0.5))
def pokazane(co): return [t for t, n, d in WIDAC if n == "odpowiedz" and co in d["tekst"].replace("\xa0", " ")]
def bezczynna(): return s.zadanie is None and s.proba is None and s.teksty.empty() and s.ucho.empty() and not m.zamek.locked()


def napis(d): return d.get("tekst", "").replace("\xa0", " ")
def pytania(): return [napis(d) for _, n, d in WIDAC if n == "pyta"]


WIDAC = []
wyspa = s.wyspa
s.wyspa = lambda n, **d: (WIDAC.append((time.time(), n, d)), wyspa(n, **d))[1]
ZASLANIA = ("slychac", "slyszy", "dziala", "pyta", "przerwane", "spoczynek", "odpowiedz")


def widac_przez(co, ktory=0):
    """Ile sekund napis stał na wyspie, zanim coś go zasłoniło (najwyżej tyle, ile wyspa sama go trzyma)."""
    gdzie = [i for i, (_, n, d) in enumerate(WIDAC) if n == "odpowiedz" and co in napis(d)]
    if len(gdzie) <= ktory:
        return 0.0
    od = WIDAC[gdzie[ktory]][0]
    return round(min(2.0, next((t for t, n, _ in WIDAC[gdzie[ktory] + 1:] if n in ZASLANIA), time.time()) - od), 2)


class Agent:
    numer, nazwa, stan, widok, etapy, etap, kroki, ile_krokow, pliki, katalog = 1, "Ceny lotów", "gotowy", {}, [], 0, [], 0, [], "."


def nowy(*tury):
    czekaj(bezczynna)
    m.scenariusz[:], m.wyslane[:], m.wyniki[:] = list(tury), [], []
    WIDAC.clear()
    s.zajete_do = s.mowi_do = s.przywolana_do = s.spokoj_do = 0.0
    s.ostatnia = ""


def wynik(): s.zanies(Agent, {"t": "wynik", "tekst": "Najtaniej 320 zł w piątek."})


def przypomnij(co):
    r = s.pory.dodaj("za 1 min", co)
    r.pora.pierwszy = r.termin = s.pory.teraz() - timedelta(seconds=1)
    s.krok_zegara()
    return r


class Telewizor:
    """Głos bez przerwy: ucho co chwilę zgłasza dźwięk, a żadne zdanie się nie kończy."""

    def __enter__(self):
        self.stop = threading.Event()
        threading.Thread(target=self.graj, daemon=True).start()
        time.sleep(0.1)

    def graj(self):
        s.ucho.put(("mowa", time.time()))
        while not self.stop.wait(0.05):
            s.ucho.put(("poziom", 0.5))

    def __exit__(self, *_):
        self.stop.set()
        s.ucho.put(("puste", 1.0, "x"))


print("--- rozmowa z przerwami")
nowy([[("tekst", ODP)]], *[[[("tekst", "-")]]] * 40)
zdanie("Kiedy mam pociąg?")
czekaj(lambda: pokazane("17:42"))
t0 = time.time()
wynik()
i = 0
while time.time() - t0 < 12 and not pokazane("Najtaniej"):
    zdanie(f"No i wtedy mówię mu numer {i}, że nie.")
    i += 1
    time.sleep(0.6)
ile = len(pokazane("17:42"))
sprawdz(ile == 3, "odpowiedź zasłonięta cudzym zdaniem wraca dwa razy, a potem daje spokój", ile)
sprawdz(pokazane("Najtaniej") and pokazane("Najtaniej")[0] - t0 < 7, "wynik agenta wychodzi, choć w pokoju dalej rozmawiają", [round(t - t0, 1) for t in pokazane("Najtaniej")])
nowy([[("tekst", ODP)]], [[("tekst", "-")]], [[("tekst", "Jutro też o 17:42.")]], [[("tekst", "-")]])
zdanie("Kiedy mam pociąg?")
czekaj(lambda: pokazane("17:42"))
zdanie("No i wtedy mówię mu, że nie.")
czekaj(lambda: len(pokazane("17:42")) == 2)
zdanie("A jutro?")
czekaj(lambda: pokazane("Jutro"))
zdanie("I on na to, że trudno.")
czekaj(lambda: len(pokazane("Jutro")) == 2, 2)
sprawdz(len(pokazane("Jutro")) == 2, "nowa odpowiedź ma swoje powroty od początku", [d for _, _, d in WIDAC][-6:])

print("--- telewizor bez przerwy")
sowa2.PORA_CZEKA_S, sowa2.WIESC_CZEKA_S = 0.6, 2.0
nowy()
with Telewizor():
    t0 = time.time()
    przypomnij("Wyłącz piekarnik.")
    czekaj(lambda: pokazane("piekarnik"), 4)
sprawdz(pokazane("piekarnik") and pokazane("piekarnik")[0] - t0 < 1.5, "przypomnienie nie czeka, aż telewizor umilknie", [round(t - t0, 1) for t in pokazane("piekarnik")])
nowy()
with Telewizor():
    t0 = time.time()
    wynik()
    czekaj(lambda: pokazane("Najtaniej"), 5)
kiedy = pokazane("Najtaniej")[0] - t0 if pokazane("Najtaniej") else None
sprawdz(kiedy is not None and 1.5 < kiedy < 3, "wynik agenta czeka na ciszę dłużej, ale też nie bez końca", kiedy)
nowy()
with Telewizor():
    t0 = time.time()
    wynik()
    time.sleep(0.1)
    przypomnij("Zadzwoń do mamy.")
    czekaj(lambda: pokazane("mamy") and pokazane("Najtaniej"), 8)
sprawdz(pokazane("mamy") and pokazane("Najtaniej") and pokazane("mamy")[0] < pokazane("Najtaniej")[0] and pokazane("mamy")[0] - t0 < 1.5,
        "przypomnienie wyprzedza wynik, który już czeka w kolejce", [[round(t - t0, 1) for t in pokazane(x)] for x in ("mamy", "Najtaniej")])

print("--- czego nie wolno zasłonić")
nowy([[("tekst", ODP)]])
zdanie("Kiedy mam pociąg?")
czekaj(lambda: pokazane("17:42"))
t0 = time.time()
with Telewizor():
    przypomnij("Wyłącz pralkę.")
    czekaj(lambda: pokazane("pralkę"), 6)
sprawdz(pokazane("pralkę") and 1.8 < pokazane("pralkę")[0] - t0 < 3, "odpowiedź, którą właśnie czytasz, zostaje do końca", [round(t - t0, 1) for t in pokazane("pralkę")])
nowy([[("pauza", 1.5), ("tekst", ODP)]])
zdanie("Kiedy mam pociąg?")
czekaj(lambda: s.zadanie is not None)
with Telewizor():
    przypomnij("Podlej kwiaty.")
    time.sleep(1.2)
    w_trakcie = pokazane("kwiaty")
sprawdz(not w_trakcie, "i trwające zadanie też", w_trakcie)
czekaj(lambda: pokazane("kwiaty"), 8)
sprawdz(pokazane("kwiaty"), "a potem przypomnienie przychodzi")

print("--- pytanie agenta o zgodę")
nowy()
agent = s.agenci.zlec("Odpisz szefowi", "Poczta", "praca")
with Telewizor():
    s.agenci.zdarzenie(agent, t="pyta", pid="p1", tresc="Pozwolić agentowi wysłać maila do szefa?")
    wynik()
    czekaj(lambda: pokazane("Najtaniej"), 5)
    time.sleep(2.5)
    w_trakcie = pytania()
sprawdz(not w_trakcie, "nie wchodzi w środek rozmowy: „Tak.” rzucone do kogoś obok byłoby zgodą", w_trakcie)
sprawdz(pokazane("Najtaniej"), "i nie zatrzymuje wyniku, który czeka za nim")
sprawdz(czekaj(pytania, 6), "pokazuje się w pierwszej ciszy")
t0 = time.time()
przypomnij("Wyłącz piekarnik.")
czekaj(lambda: pokazane("piekarnik"), 4)
sprawdz(pokazane("piekarnik") and pokazane("piekarnik")[0] - t0 < 1, "przypomnienie nie czeka, aż ktoś na nie odpowie", [round(t - t0, 1) for t in pokazane("piekarnik")])
sprawdz(czekaj(lambda: len(pytania()) == 2, 5) and widac_przez("piekarnik") > 1.9, "a pytanie wraca, gdy przypomnienie da się już przeczytać", (pytania(), widac_przez("piekarnik")))
m.scenariusz[:] = [[[("tekst", "-")]]] * 2
s.zgody.odp = {"Otwórz Safari.": ("nowe", "")}
zdanie("Otwórz Safari.")
czekaj(lambda: pokazane("Safari"))
zdanie("Tak.")
time.sleep(0.6)
sprawdz(not s.agenci.odpowiedzi, "„Tak.” nie zatwierdza pytania, które coś zasłoniło", s.agenci.odpowiedzi)
sprawdz(czekaj(lambda: len(pytania()) == 3, 6), "zasłonięte wraca, gdy wyspa się zwolni", pytania())
time.sleep(0.6)
zdanie("Tak, pozwalam.")
sprawdz(czekaj(lambda: s.agenci.odpowiedzi == [(agent.numer, True)], 2), "i wtedy zgoda działa", s.agenci.odpowiedzi)
s.zgody.odp = {}

print("--- przypomnienie da się przeczytać")


def mowi(slowa, ile_s):
    """Zdanie na żywo: ucho co chwilę zgłasza coraz dłuższy początek."""
    slowa = slowa.split()
    s.ucho.put(("mowa", time.time()))
    for i in range(int(ile_s * 10)):
        s.ucho.put(("poziom", 0.5))
        if i % 2 == 0:
            s.ucho.put(("slychac", " ".join(slowa[:1 + int(i * len(slowa) / ile_s / 10)]), False))
        time.sleep(0.1)
    s.ucho.put(("tekst", " ".join(slowa) + ".", time.time(), 0.3, ile_s))


nowy([[("tekst", "Zapisałam.")]])
threading.Timer(0.3, przypomnij, ("Wyłącz piekarnik.",)).start()
mowi("zapisz w notatkach że w piątek jest przegląd samochodu a w sobotę jedziemy do rodziców i trzeba kupić prezent", 5.0)
sprawdz(widac_przez("piekarnik") > 1.9, "dyktowane słowa nie zasłaniają go po ćwierć sekundy", (widac_przez("piekarnik"), [(n, napis(d)[:30]) for _, n, d in WIDAC][:8]))
po = [n for t, n, _ in WIDAC if pokazane("piekarnik") and t > pokazane("piekarnik")[0]]
sprawdz("slychac" in po, "a po przeczytaniu znowu widać, co ktoś mówi", po[:5])
sprawdz(czekaj(lambda: pokazane("Zapisałam"), 3) and not s.pory.rzeczy, "polecenie zostaje zrobione, a przypomnienie znika z listy", s.pory.rzeczy)
nowy([[("pauza", 0.4), ("tekst", "-")]])
przypomnij("Wyłącz piekarnik.")
czekaj(lambda: pokazane("piekarnik"))
mowi("no i mówię mu że nie", 0.3)
czekaj(bezczynna)
time.sleep(2)
sprawdz((len(pokazane("piekarnik")), widac_przez("piekarnik") > 1.9) == (1, True), "cudze zdanie ani go nie gasi, ani nie pokazuje od nowa", (len(pokazane("piekarnik")), widac_przez("piekarnik")))
nowy()
DZWONKI.clear()
przypomnij("Wyłącz piekarnik.")
czekaj(lambda: pokazane("piekarnik"))
zdanie("Otwórz Safari.")
czekaj(lambda: pokazane("Safari"))
sprawdz(widac_przez("piekarnik") < 1.5 and czekaj(lambda: len(pokazane("piekarnik")) == 2, 5), "zasłonięte przez odpowiedź, zanim dało się je przeczytać, wraca po niej", (widac_przez("piekarnik"), len(pokazane("piekarnik"))))
time.sleep(2.5)
sprawdz(len(pokazane("piekarnik")) == 2 and not s.pory.rzeczy and DZWONKI == [1], "raz przeczytane już nie wraca, a dźwięk był jeden", (len(pokazane("piekarnik")), s.pory.rzeczy, DZWONKI))
nowy()
przypomnij("Wyłącz piekarnik.")
czekaj(lambda: pokazane("piekarnik"))
s.ucho.put(("slychac", "Stop.", True))
zdanie("Stop.")
czekaj(lambda: widac_przez("piekarnik") < 1, 0.5)
sprawdz(widac_przez("piekarnik") < 1, "„Stop.” gasi je od razu", widac_przez("piekarnik"))
time.sleep(3.5)
sprawdz(len(pokazane("piekarnik")) == 1 and not s.pory.rzeczy, "i drugi raz się nie pokazuje", (len(pokazane("piekarnik")), s.pory.rzeczy))

print("--- odpowiedź zbyta słowem „stop”")
nowy([[("tekst", ODP)]], [[("tekst", "-")]])
zdanie("Kiedy mam pociąg?")
czekaj(lambda: pokazane("17:42"))
s.ucho.put(("slychac", "Stop.", True))
zdanie("Stop.")
time.sleep(0.2)
zdanie("No i wtedy mówię mu, że nie.")
czekaj(lambda: len(m.wyslane) == 2)
czekaj(bezczynna)
time.sleep(0.3)
sprawdz(len(pokazane("17:42")) == 1, "nie wraca po cudzym zdaniu", [(n, napis(d)[:30]) for _, n, d in WIDAC])

print("BŁĘDY:", BLEDY or "brak", flush=True)
os._exit(bool(BLEDY))
