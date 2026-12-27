"""Zgoda, „stop” i dalszy ciąg zdania. „Tak, (oddech) ale najpierw popraw tytuł” nie może wysłać maila, „stop, nie tę kartę, tylko tamtą” ma i zatrzymać,
i zamknąć tamtą, a „albo nie, czekaj” rzucone tuż przed wysłaniem ma zdążyć. Udawany model, ekran i ucho."""
import os
import time

from atrapa import czekaj, sowa2, zbuduj

BLEDY = []
s = zbuduj()
m = s.mozg
SEND = [{"nazwa": "Send", "ramka": (90, 90, 60, 60), "rola": "AXButton", "aplikacja": "Mail"}]


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def nowy(*tury, ax=SEND, wyslac=False, oceny=None):
    s.ucho.put(("cisza",))
    if s.zadanie is not None:
        s.przerwij(s.zadanie, "nowa próba")
    s.porzuc(s.proba) if s.proba else None
    czekaj(lambda: s.zadanie is None and s.proba is None and not m.zamek.locked())
    m.scenariusz[:], m.wyslane[:], m.wyniki[:], s.ekran[:] = list(tury), [], [], []
    s.przypisy.clear()
    s.dialog.clear()
    s.ax = (time.time() + 9999, list(ax))
    s.oko.jasnosc, s.po_probie, s.wyslany_ekran, s.zajete_do, s.mowi_do = 0, False, None, 0, 0
    s.zgody.wyslac, s.zgody.odp = wyslac, oceny or {}


def zdanie(t, dlugosc=0.0): s.ucho.put(("tekst", t, time.time(), 0.3, dlugosc))
def mowa(): s.ucho.put(("mowa", time.time()))
def poziom(): s.ucho.put(("poziom", 0.5))
def bezczynna(): return s.zadanie is None and s.proba is None and s.teksty.empty() and s.ucho.empty() and not m.zamek.locked()
def cisza(ile=5): return czekaj(lambda: bezczynna() and (time.sleep(0.05) or bezczynna()), ile)
def pokazane(t): return [d for n, d in s.ekran if n == t]
def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("odpowiedz")]
def wyslane(i): return " ".join(b.get("text", "<obraz>") for b in m.wyslane[i]) if i < len(m.wyslane) else ""
def wyniki(): return " ".join(w[2] for w in m.wyniki)
def klik(x=100, y=100): return ("narz", "left_click", {"x": x, "y": y})
def zrobione(): return [d["tekst"] for d in pokazane("dziala")]
def pyta(ile=1): return czekaj(lambda: len(pokazane("pyta")) >= ile)


def konczy(tekst, cicho):
    """Czy Sowa mówi uchu, że na dalszy ciąg nie trzeba czekać: od razu, gdy usłyszała tekst, albo dopiero po pół sekundy ciszy."""
    s.dosc.value = 0.0
    s.ucho.put(("slychac", tekst, True))
    if cicho:
        s.ucho.put(("cicho", tekst))
    czekaj(lambda: s.ucho.empty())
    time.sleep(0.05)
    return s.dosc.value > 0


def kiedy(tekst):
    return "od razu" if konczy(tekst, False) else "po pół sekundy" if konczy(tekst, True) else "gdy ucho samo zamknie zdanie"


print("--- na co ucho nie musi czekać")
nowy([[klik()], [("tekst", "Wysłałam.")]])
zdanie("Wyślij to Ani.")
pyta()
jest = {t: kiedy(t) for t in ("Tak.", "Dobra.", "Jasne, wyślij.", "Tak, potwierdzam.", "Pozwalam.", "Nie.", "Nie wysyłaj.")}
sprawdz(jest == {"Tak.": "gdy ucho samo zamknie zdanie", "Dobra.": "gdy ucho samo zamknie zdanie", "Jasne, wyślij.": "gdy ucho samo zamknie zdanie",
                 "Tak, potwierdzam.": "po pół sekundy", "Pozwalam.": "po pół sekundy", "Nie.": "od razu", "Nie wysyłaj.": "od razu"},
        "pytanie o wysłanie: po gołym „tak” może paść jeszcze „ale najpierw…”, „potwierdzam” działa po oddechu, a „nie” od razu", jest)
zdanie("Nie.")
cisza()
nowy([[("narz", "key", {"text": "cmd+w"})], [("tekst", "Zrobione.")]])
zdanie("Posprzątaj mi tu trochę.")
pyta()
jest = {t: kiedy(t) for t in ("Tak.", "Nie.")}
sprawdz(jest == {"Tak.": "po pół sekundy", "Nie.": "od razu"}, "zamkniętą kartę da się otworzyć, więc tam „tak” czeka tylko pół sekundy", jest)
zdanie("Nie.")
cisza()
nowy([[("tekst", "Mam to wysłać Ani?")]])
zdanie("Co z tą wiadomością do Ani?")
cisza()
jest = {t: kiedy(t) for t in ("Tak.", "Nie.")}
sprawdz(jest == {"Tak.": "po pół sekundy", "Nie.": "od razu"}, "tak samo odpowiedź na pytanie z jej wypowiedzi", jest)
nowy()
a = s.agenci.zlec("Uporządkuj dokumenty", "Porządki", "praca")
s.agenci.zdarzenie(a, t="pyta", pid="p1", tresc="Pozwolić agentowi zmieniać pliki w Dokumentach?")
pyta()
jest = {t: kiedy(t) for t in ("Tak.", "Pozwalam.", "Nie.")}
sprawdz(jest == {"Tak.": "gdy ucho samo zamknie zdanie", "Pozwalam.": "po pół sekundy", "Nie.": "od razu"}, "pytanie agenta: jak przy wysyłaniu", jest)
zdanie("Nie.")
czekaj(lambda: s.pytanie_agenta is None)
s.agenci.zdarzenie(a, t="zatrzymany")
nowy()
jest = {t: kiedy(t) for t in ("Stop.", "Anuluj.", "Przerwij.", "Otwórz Safari.")}
sprawdz(jest == {"Stop.": "od razu", "Anuluj.": "gdy ucho samo zamknie zdanie", "Przerwij.": "gdy ucho samo zamknie zdanie", "Otwórz Safari.": "od razu"},
        "„anuluj” i „przerwij” czekają na to, co: „anuluj (oddech) jutrzejsze spotkanie”", jest)

print("--- „Tak, (oddech) ale najpierw popraw tytuł”")
nowy([[klik()], [("tekst", "Poprawiłam tytuł.")]], oceny={"Ale najpierw popraw tytuł.": ("nowe", "")})
zdanie("Wyślij to Ani.")
pyta()
s.ucho.put(("dalej",))                      # głos wrócił, zanim ucho zamknęło „Tak.”
zdanie("Tak.")
for _ in range(4):
    poziom()
    time.sleep(0.1)
sprawdz(not zrobione(), "zgoda czeka, dopóki ten sam głos mówi dalej", zrobione())
zdanie("Ale najpierw popraw tytuł.")
cisza()
sprawdz(not zrobione() and "Ale najpierw popraw tytuł" in wyniki() + wyslane(1), "i nic nie wychodzi: model najpierw słyszy zastrzeżenie", (zrobione(), wyniki()))
nowy([[klik()], [("tekst", "Nie wysłałam.")]])
zdanie("Wyślij to Ani.")
pyta()
poziom()
s.ucho.put(("dalej",))
zdanie("Tak.")
time.sleep(0.1)
zdanie("Nie, czekaj.")
cisza()
sprawdz(not zrobione() and "Nie, czekaj." in wyniki(), "„Tak.” i zaraz „nie, czekaj”: liczy się to, co padło później", (zrobione(), wyniki()))
nowy([[klik()], [("tekst", "Wysłałam.")]])
zdanie("Wyślij to Ani.")
pyta()
t = time.time()
zdanie("Tak, potwierdzam.")
czekaj(lambda: zrobione())
sprawdz(zrobione() and time.time() - t < 0.25, f"gdy nikt nie mówi dalej, zgoda działa od razu ({time.time() - t:.2f} s)", zrobione())
cisza()
nowy([[klik()], [("tekst", "Wysłałam.")]])
zdanie("Wyślij to Ani.")
pyta()
s.ucho.put(("dalej",))
zdanie("Tak, potwierdzam.")
s.ucho.put(("puste", 0.4, "x"))             # to było krzesło, a nie głos
t = time.time()
czekaj(lambda: zrobione(), 6)
sprawdz(zrobione() and time.time() - t < 0.5, f"szurnięcie krzesłem po „potwierdzam” niczego nie wstrzymuje ({time.time() - t:.2f} s)", zrobione())
cisza()

print("--- ktoś odzywa się tuż przed wysłaniem")
nowy([[("pauza", 0.5), klik()], [("tekst", "Dobrze, czekam.")]], wyslac=True)
zdanie("Wyślij to Ani.")
time.sleep(0.2)
mowa()
for _ in range(6):
    poziom()
    time.sleep(0.1)
sprawdz(not zrobione(), "wysłanie czeka, aż mówiący skończy", zrobione())
zdanie("Albo nie, czekaj.", 0.6)
cisza()
sprawdz(not zrobione() and "Albo nie, czekaj" in wyniki(), "„albo nie, czekaj” zdąża przed wysłaniem", (zrobione(), wyniki()))
nowy([[("pauza", 0.4), klik()], [("tekst", "Dobrze, czekam.")]], wyslac=True)
zdanie("Wyślij to Ani.")
time.sleep(0.1)
zdanie("Albo nie, czekaj.")
cisza()
sprawdz(not zrobione() and "Albo nie, czekaj" in wyniki(), "także gdy padło, zanim model doszedł do przycisku", (zrobione(), wyniki()))
nowy([[("pauza", 0.4), klik()], [("tekst", "Wysłałam.")]], wyslac=True)
zdanie("Wyślij to Ani.")
time.sleep(0.1)
mowa()
time.sleep(0.05)
s.ucho.put(("puste", 0.4, "x"))
t = time.time()
czekaj(lambda: zrobione(), 6)
sprawdz(zrobione() and time.time() - t < 0.9, f"stuk bez słów nie wstrzymuje wysłania ({time.time() - t:.2f} s)", zrobione())
cisza()
nowy(*[[[("pauza", 0.3), klik()], [("pauza", 0.3), klik()], [("pauza", 0.3), klik()], [("tekst", "Wysłałam.")]]], wyslac=True)
zdanie("Wyślij to Ani.")
time.sleep(0.05)
for i in range(3):                          # telewizor, który nie przestaje mówić
    mowa()
    zdanie(f"A teraz pogoda {i}.")
    czekaj(lambda: len(m.wyniki) > i or pokazane("pyta"), 3)
sprawdz(pyta() and not zrobione(), "telewizor wstrzyma wysłanie najwyżej dwa razy, a potem Sowa pyta: trzecie zdanie mogło brzmieć „nie, czekaj”", (zrobione(), wyniki(), s.ekran[-3:]))
zdanie("Tak, potwierdzam.")
cisza(8)
sprawdz(len(zrobione()) == 1, "i po zgodzie wysyła", (zrobione(), wyniki()))
nowy([[("pauza", 0.3), klik()], [("pauza", 0.3), klik()], [("pauza", 0.3), klik()], [("tekst", "Dobrze, nie wysłałam.")]], wyslac=True)
zdanie("Wyślij to Ani.")
for i, t in enumerate(("A teraz pogoda.", "Jutro śnieg.", "Nie, czekaj, nie wysyłaj tego.")):
    time.sleep(0.1)
    zdanie(t)
    czekaj(lambda: len(m.wyniki) > i or pokazane("pyta"), 3)
zdanie("Nie.") if s.zadanie is not None and s.zadanie.pytanie is not None else None
cisza(8)
sprawdz(not zrobione(), "„nie, czekaj, nie wysyłaj tego” po dwóch cudzych zdaniach też zatrzymuje wysłanie", (zrobione(), wyniki()))

print("--- zgoda po czasie i zaraz „albo nie”")
na_tak, sowa2.NA_TAK_S = sowa2.NA_TAK_S, 0.5
for opis, mowi in (("doszło, zanim model kliknął", False), ("trwa, gdy model klika", True)):
    nowy([[klik()], [("tekst", "Mam usunąć ten plik?")]], [[("pauza", 0.6), klik()], [("tekst", "Dobrze, zostaje.")]], ax=[{**SEND[0], "nazwa": "Usuń"}])
    zdanie("Usuń ten plik.")
    pyta()
    cisza()
    s.ekran.clear()
    m.wyniki.clear()
    zdanie("Tak.")
    time.sleep(0.3)
    mowa()
    for _ in range(6 if mowi else 0):
        poziom()
        time.sleep(0.1)
    zdanie("Albo nie, czekaj.", 0.6 if mowi else 0.0)
    cisza()
    sprawdz(not zrobione() and "Albo nie, czekaj" in wyniki() + wyslane(-1 % max(1, len(m.wyslane))), f"„albo nie, czekaj” {opis}: plik zostaje", (zrobione(), wyniki()))
nowy([[klik()], [("tekst", "Mam usunąć ten plik?")]], [[klik()], [("tekst", "Usunęłam.")]], ax=[{**SEND[0], "nazwa": "Usuń"}])
zdanie("Usuń ten plik.")
pyta()
cisza()
s.ekran.clear()
zdanie("Tak.")
cisza()
sprawdz(len(zrobione()) == 1 and not pokazane("pyta"), "a samo „Tak.” po czasie dalej wystarcza i nikt nie pyta drugi raz", (zrobione(), s.ekran))
sowa2.NA_TAK_S = na_tak
nowy([[("pauza", 0.3), ("narz", "key", {"text": "cmd+w"})], [("tekst", "Zamknęłam.")]], ax=[])
zdanie("Zamknij tę kartę.")
time.sleep(0.1)
mowa()
zdanie("I tamtą obok też.")
cisza()
sprawdz(len(zrobione()) == 1, "karta, którą da się otworzyć, zamyka się bez czekania", (zrobione(), wyniki()))

print("--- „stop” i coś jeszcze")
nowy([[("pauza", 2), klik()], [("tekst", "Zrobione.")]], [[("tekst", "Zamknęłam tę drugą.")]])
zdanie("Zrób tu porządek.")
czekaj(lambda: s.zadanie is not None and m.wyslane)
s.ucho.put(("slychac", "Stop.", True))
sprawdz(czekaj(lambda: s.zadanie is None, 0.3), "„stop” staje od pierwszego usłyszenia")
zdanie("Stop nie tę kartę, tylko tamtą drugą.")
cisza()
sprawdz("nie tę kartę, tylko tamtą drugą" in wyslane(1) and odpowiedzi()[-1:] == ["Zamknęłam tę drugą."], "a reszta zdania to polecenie i nie ginie", (m.wyslane, odpowiedzi()))
nowy([[("pauza", 2), klik()], [("tekst", "Zrobione.")]], [[("tekst", "Anulowałam.")]])
zdanie("Zrób tu porządek.")
czekaj(lambda: s.zadanie is not None and m.wyslane)
zdanie("Anuluj jutrzejsze spotkanie.")
cisza()
sprawdz("Anuluj jutrzejsze spotkanie" in wyslane(1) and odpowiedzi()[-1:] == ["Anulowałam."], "„anuluj jutrzejsze spotkanie” w trakcie pracy też", (m.wyslane, odpowiedzi()))
for t in ("Stop.", "Nie, stop, już wystarczy.", "Przestań to robić.", "Sowa, stop."):
    nowy([[("pauza", 2), klik()], [("tekst", "Zrobione.")]], [[("tekst", "Nie powinno mnie tu być.")]])
    zdanie("Zrób tu porządek.")
    czekaj(lambda: s.zadanie is not None and m.wyslane)
    zdanie(t)
    cisza()
    sprawdz(len(m.wyslane) == 1 and not zrobione(), f"samo „{t}” tylko zatrzymuje", (m.wyslane, zrobione()))

print("--- „tak” na pytanie z odpowiedzi Sowy")
for opis, mowi in (("doszło, zanim model kliknął", False), ("trwa, gdy model klika", True)):
    nowy([[("tekst", "Mam to wysłać Ani?")]], [[("pauza", 0.6), klik()], [("tekst", "Poprawiam.")]], wyslac=True)
    zdanie("Co z tą sprawą dla Ani?")
    cisza()
    s.ekran.clear()
    s.ucho.put(("dalej",)) if mowi else None
    zdanie("Tak.")
    time.sleep(0.3)
    for _ in range(6 if mowi else 0):
        poziom()
        time.sleep(0.1)
    zdanie("Ale najpierw popraw tytuł.", 0.6 if mowi else 0.0)
    cisza()
    sprawdz(not zrobione() and "Ale najpierw popraw tytuł" in wyniki() + wyslane(-1 % max(1, len(m.wyslane))), f"„ale najpierw popraw tytuł” {opis}: nic nie wychodzi", (zrobione(), wyniki()))
nowy([[("tekst", "Mam to wysłać Ani?")]], [[klik()], [("tekst", "Wysłałam.")]], wyslac=True)
zdanie("Co z tą sprawą dla Ani?")
cisza()
s.ekran.clear()
zdanie("Tak.")
cisza()
sprawdz(len(zrobione()) == 1 and not pokazane("pyta"), "a samo „Tak.” wysyła bez drugiego pytania", (zrobione(), s.ekran))

print("--- długa reszta zdania po „tak”")
grozna, sowa2.PRZED_GROZNA_S = sowa2.PRZED_GROZNA_S, 0.5
RESZTA = "Ale najpierw popraw tytuł, bo jest w nim literówka."
nowy([[klik()], [("tekst", "Poprawiam.")]], oceny={RESZTA: ("nowe", "")})
zdanie("Wyślij to Ani.")
pyta()
s.ucho.put(("dalej",))
zdanie("Tak.")
for i in range(1, 8):
    s.ucho.put(("slychac", " ".join(RESZTA.split()[:i]), False))
    time.sleep(0.2)
zdanie(RESZTA, 1.4)
cisza()
sprawdz(not zrobione(), "dopóki padają słowa, zgoda czeka dłużej niż zwykle", (zrobione(), wyniki()))
nowy([[klik()], [("tekst", "Poprawiam.")]])
sedzia = s.zgody.odpowiedz_na_pytanie
s.zgody.odpowiedz_na_pytanie = lambda pyt, pol, t: (time.sleep(1.0), ("nowe", "") if t == RESZTA else ("nic", ""))[1]
zdanie("Wyślij to Ani.")
pyta()
poziom()
s.ucho.put(("dalej",))
zdanie("Tak.")
time.sleep(0.1)
zdanie(RESZTA)
cisza()
sprawdz(not zrobione(), "czeka też, aż model oceni to, co padło po „tak”", (zrobione(), wyniki()))
s.zgody.odpowiedz_na_pytanie = sedzia
nowy([[klik()], [("tekst", "Wysłałam.")]])
zdanie("Wyślij to Ani.")
pyta()
s.ucho.put(("dalej",))
zdanie("Tak.")
t = time.time()
while time.time() - t < 1.5 and not zrobione():
    poziom()
    time.sleep(0.09)
sprawdz(zrobione() and time.time() - t < 1.0, f"a na samą muzykę, w której słów nie ma, czeka tyle co przedtem ({time.time() - t:.2f} s)", zrobione())
s.ucho.put(("cisza",))
cisza()
sowa2.PRZED_GROZNA_S = grozna

print("--- „zamknij to” to nie zgoda na wysłanie")
USUN = [{**SEND[0], "nazwa": "Usuń"}]
for ax, t, ma in ((SEND, "Zamknij to.", 0), (SEND, "Wyjdź.", 0), (SEND, "Dobra, usuń to.", 0), (SEND, "Wyślij.", 1), (SEND, "Dobra, wysyłaj.", 1), (SEND, "Tak, kliknij.", 1),
                  (USUN, "Zamknij to.", 0), (USUN, "Wyślij.", 0), (USUN, "Usuń to.", 1), (USUN, "No usuwaj.", 1)):
    nowy([[klik()], [("tekst", "Zrobione.")]], ax=ax)
    zdanie("Napisz do Ani i wyślij." if ax is SEND else "Usuń stary raport.")
    pyta()
    zdanie(t)
    time.sleep(0.3)
    sprawdz(len(zrobione()) == ma, f"{s.o_pytaniu['tekst']} „{t}” {'to zgoda' if ma else 'to nie jest zgoda'}".replace("\xa0", " "), (zrobione(), wyniki()))
nowy([[("narz", "key", {"text": "cmd+w"})], [("tekst", "Zrobione.")]], ax=[])
zdanie("Posprzątaj mi tu trochę.")
pyta()
zdanie("Zamknij.")
time.sleep(0.3)
sprawdz(len(zrobione()) == 1, "a „Zamknij.” na pytanie o zamknięcie to zgoda", (zrobione(), wyniki()))
cisza()

print("--- jedno „potwierdzam” na dwa pytania")
for po, dlugosc, ma in ((0.6, 1.1, 0), (1.3, 2.0, 1)):
    nowy([[klik()], [("tekst", "Zrobione.")]], ax=USUN)
    zdanie("Usuń stary raport.")
    pyta()
    time.sleep(po + 0.05)
    s.ucho.put(("tekst", "Tak, potwierdzam.", s.pytanie_od + po, 0.3, dlugosc))
    time.sleep(0.3)
    sprawdz(len(zrobione()) == ma, f"„Tak, potwierdzam.” zaczęte przed pytaniem i skończone {po} s po nim {'jest' if ma else 'nie jest'} odpowiedzią na nie", (zrobione(), wyniki()))

print("--- zgoda dla agenta")
nowy([[("tekst", "Pokazuję.")]], oceny={"Ale najpierw mi je pokaż.": ("nowe", "")})
a = s.agenci.zlec("Uporządkuj dokumenty", "Porządki", "praca")
s.agenci.odpowiedzi.clear()
s.agenci.zdarzenie(a, t="pyta", pid="p1", tresc="Pozwolić agentowi usunąć 14 plików z Dokumentów?")
pyta()
mowa()
s.ucho.put(("dalej",))
zdanie("Tak.")
for i in range(6):
    poziom()
    time.sleep(0.09)
sprawdz(not s.agenci.odpowiedzi, "agent nie rusza, dopóki użytkownik mówi dalej", s.agenci.odpowiedzi)
zdanie("Ale najpierw mi je pokaż.", 0.5)
cisza()
sprawdz(not any(z for _, z in s.agenci.odpowiedzi), "a zastrzeżenie zgodę cofa", s.agenci.odpowiedzi)
s.agenci.zdarzenie(a, t="zatrzymany")
nowy()
a = s.agenci.zlec("Uporządkuj dokumenty", "Porządki", "praca")
s.agenci.odpowiedzi.clear()
s.agenci.zdarzenie(a, t="pyta", pid="p2", tresc="Pozwolić agentowi usunąć 14 plików z Dokumentów?")
pyta()
mowa()
s.ucho.put(("dalej",))
zdanie("Tak.")
s.ucho.put(("cisza",))
sprawdz(czekaj(lambda: s.agenci.odpowiedzi and s.agenci.odpowiedzi[-1][1] is True, 1), "gdy to był tylko stuk, zgoda idzie zaraz", s.agenci.odpowiedzi)
s.agenci.zdarzenie(a, t="zatrzymany")

print("--- samo „Sowa”, a zaraz potem pytanie")
for odp, ma in (("Tak, potwierdzam.", 1), ("Nie.", 0)):
    nowy([[("pauza", 0.4), klik()], [("tekst", "Koniec.")]])
    zdanie("Napisz do Ani i wyślij.")
    time.sleep(0.1)
    zdanie("Sowa.")
    pyta()
    zdanie(odp)
    time.sleep(0.3)
    sprawdz(len(zrobione()) == ma and ("odpowiedział" in wyniki()) == (not ma), f"„{odp}” jest odpowiedzią na pytanie, a nie nowym poleceniem", (zrobione(), wyniki()))
    cisza()

print("--- „stop”, którego tekst już nie przyjdzie")
nowy([[("pauza", 2), klik()], [("tekst", "Zrobione.")]])
a = s.agenci.zlec("Wypełnij formularz", "Formularz", "aplikacje")
a.stan = "pracuje"
s.agenci.zatrzymane.clear()
zdanie("Zrób tu porządek.")
czekaj(lambda: s.zadanie is not None and m.wyslane)
mowa()
s.ucho.put(("slychac", "Stop.", True))
czekaj(lambda: s.zadanie is None)          # i w tej chwili ktoś wyciszył mikrofon: tego „stop” ucho już nie odda
mowa()
s.ucho.put(("slychac", "Stop.", True))
zdanie("Stop.")
sprawdz(czekaj(lambda: s.agenci.zatrzymane, 1), "następne „Stop.” zatrzymuje agenta", s.agenci.zatrzymane)
a.stan = "zatrzymany"

print("--- odmowa nie czeka w kolejce")
nowy([[klik()], [("tekst", "Nie wysłałam.")]])
s.zgody.odpowiedz_na_pytanie = lambda pyt, pol, t: (time.sleep(1.0), ("nic", ""))[1]
zdanie("Wyślij to Ani.")
pyta()
zdanie("Jutro w górach spadnie śnieg.")
zdanie("A nad morzem deszcz.")
t = time.time()
zdanie("Nie.")
sprawdz(czekaj(lambda: m.wyniki, 1) and time.time() - t < 0.4 and "odpowiedział: „Nie.”" in wyniki(), f"„Nie.” działa od razu, choć model ocenia jeszcze telewizor ({time.time() - t:.2f} s)", wyniki())
s.zgody.odpowiedz_na_pytanie = sedzia
cisza(8)

print("--- rozmowa w pokoju, gdy wisi pytanie")
nowy([[klik()], [("tekst", "Wysłałam.")]])
s.pytanie_od = 0
zdanie("Wyślij to Ani.")
pyta()
zdanie("No i mówię mu, że w piątek nie mogę.", 3.0)   # zaczęło się, zanim pytanie było widać
time.sleep(0.3)
sprawdz(s.zadanie is not None and s.zadanie.pytanie is not None and len(pokazane("pyta")) == 1, "rozmowa zaczęta przed pytaniem go nie zdejmuje", (s.ekran, wyniki()))
zdanie("Tak, potwierdzam.")
cisza()
sprawdz(len(zrobione()) == 1, "i dalej można na nie odpowiedzieć", (zrobione(), wyniki()))
nowy([[klik()], [("tekst", "Poprawiam.")]], oceny={"Popraw jeszcze tytuł na inny.": ("nowe", "")})
zdanie("Wyślij to Ani.")
pyta()
zdanie("Popraw jeszcze tytuł na inny.", 3.0)
cisza()
sprawdz(not zrobione() and "Popraw jeszcze tytuł" in wyniki(), "a polecenie zaczęte przed pytaniem je zdejmuje", (zrobione(), wyniki()))
nowy([[klik()], [("tekst", "Nie wysłałam.")]])
zdanie("Wyślij to Ani.")
pyta()
zdanie("Tak.", 3.0)
time.sleep(0.3)
sprawdz(not zrobione(), "„tak” zaczęte przed pytaniem dalej nie jest zgodą", zrobione())
cisza()

print("--- kilka zdań na jedno pytanie")
ocenione, rozgrzane, PRAWDZIWA = [], [], s.zgody.odpowiedz_na_pytanie


def ocenia(pytanie, polecenie, tekst):
    ocenione.append(tekst)
    time.sleep(1.0)
    return PRAWDZIWA(pytanie, polecenie, tekst)


s.zgody.odpowiedz_na_pytanie, s.zgody.przygotuj = ocenia, lambda: rozgrzane.append(1)


def odpowiada(*slowa, co=.3, **k):
    """Ile sekund od ostatniego zdania do kliknięcia; None, gdy nie kliknęła."""
    ocenione.clear()
    nowy([[klik()], [("tekst", "Gotowe.")]], **k)
    zdanie("Wyślij to Ani.")
    pyta()
    s.pytanie_od = 0
    for i, t in enumerate(slowa):
        time.sleep(co if i else 0)
        zdanie(t)
    t0 = time.time()
    jest = czekaj(lambda: zrobione() or s.zadanie is None, 6) and zrobione()
    ile = time.time() - t0
    cisza()
    return ile if jest else None


ile = odpowiada("No.", "Tak.")
sprawdz(ile is not None and ile < .5 and ocenione == ["No."], "„No.” ocenia jeszcze model, ale razem z „Tak.” to już oczywista zgoda", (ile, ocenione))
sprawdz("Tak" not in wyniki() + wyslane(1), "i „Tak.” nie idzie drugi raz, jako dopowiedzenie", (wyniki(), wyslane(1)))
ile = odpowiada("Hej, hej.", "No.", "Tak.")
sprawdz(ile is not None and ile < 1.0 and ocenione == ["Hej, hej."], "25.12.2026 o 23:28 trzy takie zdania trzymały kliknięcie dziewięć sekund", (ile, ocenione))
ile = odpowiada("Popraw tytuł na inny.", "Tak.", oceny={"Popraw tytuł na inny.": ("nowe", "")})
sprawdz(ile is None and "Popraw tytuł" in wyniki(), "„Tak.” po poprawce nie wysyła starej wersji", (ile, wyniki()))
ile = odpowiada("Jak on to powiedział?", "Tak.")
sprawdz(ile is not None and 0.5 < ile < 1.5 and ocenione == ["Jak on to powiedział?"], "po rozmowie w pokoju „tak” czeka tylko na jej ocenę", (ile, ocenione))
nowy([[klik()], [("tekst", "Gotowe.")]])
rozgrzane.clear()
mowa()
zdanie("Wyślij to Ani.")
pyta()
bez = len(rozgrzane)
mowa()
czekaj(lambda: rozgrzane, 1)
sprawdz((bez, len(rozgrzane)) == (0, 1), "silnik do oceny wstaje, gdy przy wiszącym pytaniu ktoś zaczyna mówić, a nie dopiero po zdaniu", (bez, rozgrzane))
zdanie("Nie.")
cisza()
s.zgody.odpowiedz_na_pytanie = PRAWDZIWA

print("--- dźwięk zaraz po zdaniu")
nowy([[("tekst", "Jest trzecia.")]])
zdanie("Która godzina?")
cisza()
s.ekran.clear()
s.ucho.put(("cisza", True))
czekaj(lambda: s.ucho.empty())
time.sleep(0.05)
sprawdz(odpowiedzi() == [] and not pokazane("cisza"), "stuknięcie zaraz po zdaniu nie zwija wyspy z odpowiedzią", s.ekran)
s.ucho.put(("cisza", False))
sprawdz(czekaj(lambda: pokazane("cisza"), 2), "a samo stuknięcie zwija wyspę, która już zaczęła słuchać", s.ekran)

print("--- reszta zdania przepadła razem z połączeniem")
for slowa, wolno in (("Tak. (dalszy ciąg nie dotarł)", False), ("Tak, wyślij. (dalszy ciąg nie dotarł)", False), ("Tak, wyślij, proszę cię bardzo.", True)):
    nowy([[klik()], [("tekst", "Dobrze.")]], oceny={slowa: ("tak", "")})   # nawet gdy model uzna to za zgodę
    zdanie("Wyślij to Ani.")
    pyta()
    s.pytanie_od = 0
    zdanie(slowa)
    cisza()
    sprawdz(bool(zrobione()) == wolno and (wolno or "nie dotarł" in wyniki()), f"„{slowa}” {'jest' if wolno else 'nie jest'} zgodą na wysłanie", (zrobione(), wyniki()))

print("\nBŁĘDY:", BLEDY or "brak", flush=True)
os._exit(bool(BLEDY))
