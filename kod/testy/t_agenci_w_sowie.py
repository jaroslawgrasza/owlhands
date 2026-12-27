"""Agenci i sesje po stronie Sowy: wynik ogłoszony raz, „stop” naprawdę ucisza, zgoda sprzed pytania nią nie jest, a słowa z pokoju nie kasują odpowiedzi.
Każda z tych rzeczy zawiodła na żywo 23-24.12.2026."""
import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from atrapa import czekaj, zbuduj  # noqa: E402
import sesje_claude  # noqa: E402
import sowa2  # noqa: E402

BLEDY = []
sowa2.czas_czytania = lambda t: 0.4     # odpowiedź znika szybko, żeby test nie trwał minut
s = zbuduj()
m = s.mozg


def sprawdz(jest, ma, opis, co=""):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis + (f"   {co}" if jest != ma and co else ""), flush=True)
    if jest != ma:
        BLEDY.append(opis)


def bezczynna(): return s.zadanie is None and s.proba is None and s.teksty.empty() and s.ucho.empty() and not m.zamek.locked()
def cisza(ile=6): return czekaj(lambda: bezczynna() and (time.sleep(0.05) or bezczynna()), ile)
def zdanie(t, dlugosc=0.0, koniec=None): s.ucho.put(("tekst", t, koniec or time.time(), 0.3, dlugosc))
def pokazane(t): return [d for n, d in s.ekran if n == t]
def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("odpowiedz")]


def nowy(*tury):
    cisza()
    m.scenariusz[:], m.wyslane[:], m.wyniki[:], s.ekran[:] = list(tury), [], [], []
    s.przypisy.clear()
    s.dialog.clear()
    s.zgody.odp = {}
    s.oko.jasnosc, s.po_probie, s.wyslany_ekran, s.zajete_do, s.mowi_do = 0, False, None, 0, 0
    s.spokoj_do = 0.0
    s.agenci.odpowiedzi.clear()
    s.agenci.zatrzymane.clear()


# ---- słowa z pokoju w trakcie akcji ----
SCROLL = ("narz", "scroll", {"x": 734, "y": 400, "scroll_direction": "up", "scroll_amount": 30})
KONIEC = ("narz", "zakoncz", {"odpowiedz": "Przewinęłam czat na samą górę."})


def ekran_sie_ruszy(za=0.3): threading.Timer(za, lambda: setattr(s.oko, "jasnosc", 180)).start()


for ostatnie in ("OK", "-"):
    nowy([[SCROLL, ("pauza", 0.5), KONIEC], [("tekst", ostatnie)]])
    ekran_sie_ruszy()
    zdanie("Sowa, przewiń do góry.")
    time.sleep(0.25)
    zdanie("O Jezu.")
    cisza()
    sprawdz(odpowiedzi()[-1:], ["Przewinęłam czat na samą górę."], f"„O Jezu.” w trakcie akcji nie zamienia odpowiedzi w „Gotowe.” (model odpisuje {ostatnie!r})", odpowiedzi())
    nowy([[SCROLL, KONIEC], [("pauza", 0.5), ("tekst", "OK")]], [[("tekst", ostatnie)]])
    ekran_sie_ruszy()
    zdanie("Sowa, przewiń do góry.")
    time.sleep(0.4)
    zdanie("O Jezu.")
    cisza()
    sprawdz(odpowiedzi()[-1:], ["Przewinęłam czat na samą górę."], f"ani wtedy, gdy model sprawdza zrzut ({ostatnie!r})", odpowiedzi())

# ---- wynik agenta ----
ADRES = {"t": "wynik", "tekst": "Adres strony to kompas.pl.", "pliki": [], "zrodla": [], "katalog": ""}
nowy([[("tekst", "Kompsa sprawdzam w sieci.")]], [[("tekst", "Adres kompas.pl się potwierdził, wpisałam go w formularzu.")]])
a = s.agenci.zlec("Sprawdź adres strony Kompas", "Adres strony Kompas", "praca")
zdanie("Sowa, sprawdź adres.")
czekaj(odpowiedzi)
s.agenci.zdarzenie(a, **ADRES)
zdanie("Sowa, wpisz go w formularzu.")
czekaj(lambda: len(m.wyslane) == 2)
sprawdz("Adres strony to kompas.pl" in " ".join(b.get("text", "") for b in m.wyslane[1]), True, "model dostaje wynik razem z następnym zdaniem")
cisza()
time.sleep(1.2)
sprawdz([o for o in odpowiedzi() if o.startswith("Adres strony Kompas:")], [], "a gdy o nim powiedział, wyspa nie ogłasza go drugi raz")

nowy([[("tekst", "Szukam.")]], [[("tekst", "Kliknęłam Allow.")]])
a = s.agenci.zlec("Sprawdź adres strony Kompas", "Adres strony Kompas", "praca")
zdanie("Sowa, sprawdź adres.")
czekaj(odpowiedzi)
s.agenci.zdarzenie(a, **ADRES)
zdanie("Sowa, kliknij Allow.")
czekaj(lambda: any(o.startswith("Adres strony Kompas:") for o in odpowiedzi()), 4)
sprawdz(any(o.startswith("Adres strony Kompas:") for o in odpowiedzi()), True, "gdy model o nim nie wspomniał, użytkownik jednak go zobaczy", odpowiedzi())
czekaj(lambda: any("już zobaczył" in p for p in s.przypisy), 2)
sprawdz(any("Adres strony Kompas" in p and "już zobaczył" in p for p in s.przypisy), True, "a model się o tym dowiaduje i nie opowiada tego drugi raz", s.przypisy)

# Zdanie modelu wspomina samą nazwę agenta („Porównanie laptopów trwa”), a nie to, co znalazł: wynik nie może przez to zniknąć.
nowy([[("tekst", "Porównuję laptopy.")]], [[("tekst", "Otworzyłam porównanie laptopów z wczoraj.")]])
a = s.agenci.zlec("Porównaj laptopy do trzech tysięcy", "Porównanie laptopów", "praca")
zdanie("Sowa, porównaj laptopy.")
czekaj(odpowiedzi)
s.agenci.zdarzenie(a, t="wynik", tekst="Najlepszy jest MacBook Neo za 2900 zł.", pliki=[], zrodla=[], katalog="")
zdanie("Sowa, otwórz plik z wczoraj.")
czekaj(lambda: any("MacBook Neo" in o for o in odpowiedzi()), 4)
sprawdz(any("MacBook Neo" in o for o in odpowiedzi()), True, "sama nazwa agenta w odpowiedzi modelu to jeszcze nie jego wynik", odpowiedzi())
for odp, wynik, temat, ma in (("Schowałam raport o wyciekach.", "Raport o wyciekach: w maju było ich 14.", "Raport o wyciekach", False), ("W maju było 14 wycieków.", "Raport o wyciekach: w maju było ich 14.", "Raport o wyciekach", True),
                              ("Najtaniej jest w piątek, za 320 zł.", "Najtaniej 320 zł w piątek.", "Ceny lotów do Rzymu", True), ("Zamknęłam kartę z lotami do Rzymu.", "Najtaniej 320 zł w piątek.", "Ceny lotów do Rzymu", False),
                              ("Adres kompas.pl się potwierdził.", "Adres strony to kompas.pl.", "Adres strony Kompas", True), ("Gotowe.", "Raport gotowy.", "Raport", False), ("Gotowe.", "Tak.", "Raport", False)):
    sprawdz(sowa2.o_tym_samym(odp, wynik, temat), ma, f"„{odp}” {'mówi' if ma else 'nie mówi'}, że „{wynik}”")

nowy()
a = s.agenci.zlec("Raport", "Raport", "praca")
s.agenci.zdarzenie(a, t="wynik", tekst="Raport gotowy. W pliku raport.md są trzy tabele, a polecenie osascript zawiodło z kodem (-2741).", skrot="Raport gotowy.", pliki=["raport.md"], zrodla=[], katalog="/x")
czekaj(odpowiedzi)
sprawdz(odpowiedzi(), ["Raport: Raport gotowy."], "na wyspę idzie krótka, ludzka część wyniku")
sprawdz(any("osascript" in p for p in s.przypisy), True, "a całość zna model")

# ---- „stop” ----
nowy([[("tekst", "Zrobione.")]])
s.zajete_do = time.time() + 30
b = s.agenci.zlec("Raport", "Raport", "praca")
s.agenci.zdarzenie(b, t="wynik", tekst="Raport gotowy.", pliki=[], zrodla=[], katalog="")
time.sleep(0.3)
s.odpowiedz_od = s.slychac_do = 0.0     # odpowiedź wisi już dłużej, nikt nie mówi: dłoń znaczy „schowaj”
t0 = time.time()
s.gest("dlon", 0.4)
czekaj(odpowiedzi, 5)
sprawdz(time.time() - t0 > 2, True, "po dłoni „stop” przez chwilę nic samo nie wyskakuje", f"{time.time() - t0:.2f} s, {odpowiedzi()}")
sprawdz(odpowiedzi(), ["Raport: Raport gotowy."], "a potem wieść jednak dochodzi")

nowy()
c = s.agenci.zlec("Pilnuj sesji", "Pilnowanie", "aplikacje")
s.agenci.zdarzenie(c, t="wynik", tekst="Pilnuję dalej i sprawdzę ją znowu za cztery minuty.", czeka=True, pliki=[], zrodla=[], katalog="")
czekaj(odpowiedzi)
zdanie("Sowa, stop.")
czekaj(lambda: s.agenci.zatrzymane, 2)
sprawdz(s.agenci.zatrzymane, [c.numer], "„stop” zatrzymuje też agenta, który po pierwszym wyniku dalej czuwa i klika")
s.agenci.zdarzenie(c, t="zatrzymany")

# ---- pytania ----
nowy([[("pauza", 1.2), ("tekst", "Gotowy tekst.")]])
d = s.agenci.zlec("Porządki", "Porządki", "praca")
e = s.agenci.zlec("Raport", "Raport", "praca")
zdanie("Sowa, napisz tekst.")
czekaj(lambda: s.zadanie is not None)
s.agenci.zdarzenie(e, t="wynik", tekst="Raport gotowy.", pliki=[], zrodla=[], katalog="")
s.agenci.pokazane_pytania = 0
s.agenci.zdarzenie(d, t="pyta", pid="p1", tresc="Pozwolić agentowi usunąć plik a.txt?")
time.sleep(0.6)
sprawdz(s.agenci.pokazane_pytania, 0, "agent wie, że jego pytania jeszcze nie widać")
cisza()
czekaj(lambda: pokazane("pyta"), 3)
sprawdz((len(pokazane("pyta")), s.agenci.pokazane_pytania), (1, 1), "a od pokazania liczy mu się czas")
kolejnosc = [n for n, x in s.ekran if n == "pyta" or n == "odpowiedz" and x["tekst"].startswith("Raport")]
sprawdz(kolejnosc[:1], ["pyta"], "pytanie, na którym stoi praca, wyprzedza zwykłe wieści", kolejnosc)
s.zgody.odp = {}
zdanie("Tak.")
czekaj(lambda: s.agenci.odpowiedzi, 3)
sprawdz(s.agenci.odpowiedzi, [(d.numer, True)], "i dostaje odpowiedź")

# Dwa kroki agenta naraz proszą o zgodę. Pierwsze pytanie gaśnie bez odpowiedzi, a drugie przychodzi w tej samej chwili: „tak” szło wtedy na drugie, którego nikt nie widział.
nowy()
d = s.agenci.zlec("Porządki", "Porządki", "praca")
s.agenci.zdarzenie(d, t="pyta", pid="p1", tresc="Pozwolić agentowi usunąć plik a.txt?")
czekaj(lambda: pokazane("pyta"), 3)
pierwsze = s.pytanie_agenta
s.agenci.zdarzenie(d, t="bez_odpowiedzi", pid="p1")
s.agenci.zdarzenie(d, t="pyta", pid="p2", tresc="Pozwolić agentowi wysłać maila do Jana?")
s.przekaz_agentowi(pierwsze, True, "Tak.")
sprawdz(s.agenci.odpowiedzi, [], "„tak” powiedziane do pierwszego pytania nie zatwierdza drugiego")
czekaj(lambda: len(pokazane("pyta")) == 2, 2)
sprawdz([x["tekst"].replace("\xa0", " ") for x in pokazane("pyta")][1:], ["Pozwolić agentowi wysłać maila do Jana?"], "drugie pytanie pojawia się w notchu")
zdanie("Tak.")
czekaj(lambda: s.agenci.odpowiedzi, 2)
sprawdz(s.agenci.odpowiedzi, [(d.numer, True)], "i dopiero teraz da się na nie odpowiedzieć")

# Program wyspy kończy się przy zmianie rozdzielczości i wstaje pusty, a Sowa dalej czekała na „tak” do pytania, którego nie widać.
s.agenci.zdarzenie(d, t="pyta", pid="p3", tresc="Pozwolić agentowi opróżnić kosz?")
czekaj(lambda: s.pytanie_agenta is not None, 3)
s.ekran.clear()
s.nowa_wyspa(1)
sprawdz([x["tekst"].replace("\xa0", " ") for x in pokazane("pyta")], ["Pozwolić agentowi opróżnić kosz?"], "nowa wyspa pokazuje pytanie, na które Sowa czeka")
s.agenci.zdarzenie(d, t="zatrzymany")
czekaj(lambda: s.pytanie_agenta is None, 2)
s.ekran.clear()
s.nowa_wyspa(2)
sprawdz(pokazane("pyta"), [], "a gdy na nic nie czeka, nie pokazuje pytania")

# ---- zgoda, która padła przed pytaniem ----
CMD_Q = ("narz", "key", {"text": "cmd+q"})
for tekst, start, koniec, wolno, opis in (
        ("Yyy, tak skalkuluj budżet.", -3.0, -0.2, False, "zdanie dokończone przed pytaniem nie jest zgodą (23.12.2026, 17:43:14)"),
        ("Tak.", -0.8, -0.3, False, "nawet gdy brzmi jak zgoda"),
        ("Tak, dobrze.", -0.6, 0.4, False, "ani zaczęte przed nim, a skończone tuż po"),
        ("Tak, potwierdzam.", -0.3, 1.0, True, "wyraźne „potwierdzam” dopowiedziane już przy pytaniu jest"),
        ("Tak.", 0.4, 0.8, True, "a zwykłe „tak” po pytaniu wystarcza jak dotąd")):
    nowy([[CMD_Q], [("tekst", "Dobrze.")]], [[("tekst", "Dobrze.")]])
    s.zgody.odp = {"Yyy, tak skalkuluj budżet.": ("tak", "")}   # tak naprawdę ocenił to wtedy model
    zdanie("Sowa, zrób porządek z tym programem.")
    czekaj(lambda: s.zadanie is not None and s.zadanie.pytanie is not None, 5)
    time.sleep(max(0.05, koniec + 0.05))
    zdanie(tekst, dlugosc=koniec - start, koniec=s.pytanie_od + koniec)
    time.sleep(0.8)
    sprawdz(any("⌘Q" in str(x.get("tekst")) for x in pokazane("dziala")), wolno, opis, m.wyniki)
    if s.zadanie is not None:
        s.przerwij(s.zadanie, "koniec próby")

for tekst, start, koniec, ma, opis in (
        ("Yyy, tak skalkuluj budżet.", -3.0, -0.2, [], "tak samo przy pytaniu agenta"),
        ("Tak.", 0.4, 0.8, [True], "a „tak” po nim do niego trafia")):
    nowy([[("tekst", "Dobrze.")]])
    s.zgody.odp = {"Yyy, tak skalkuluj budżet.": ("tak", "")}
    f = s.agenci.zlec("Porządki", "Porządki", "praca")
    s.agenci.zdarzenie(f, t="pyta", pid="p1", tresc="Pozwolić agentowi usunąć plik a.txt?")
    czekaj(lambda: s.pytanie_agenta is not None, 5)
    time.sleep(max(0.05, koniec + 0.05))
    zdanie(tekst, dlugosc=koniec - start, koniec=s.pytanie_od + koniec)
    time.sleep(0.6)
    sprawdz([z for _, z in s.agenci.odpowiedzi], ma, opis)
    s.agenci.zdarzenie(f, t="zatrzymany")

# ---- sesje w aplikacji Claude ----
nowy()
bez_klawiszy = lambda: 90.0  # noqa: E731
if s.sesje.od_ruchu is sesje_claude.od_ruchu:
    s.sesje.od_ruchu = bez_klawiszy
sesje_claude.od_ruchu = bez_klawiszy
s.poprzednie = (time.time() - 3, "która godzina", "Siedemnasta.")
s.sesje.pokazane([sesje_claude.Wiesc("local_1", "Mapa", "koniec", "Mapa gotowa na gałęzi.", 1)])
sprawdz(s.sesje.przegapione, [], "kto przed chwilą mówił do Sowy, ten jest przy Macu, choć nie dotyka myszy")
s.sesje.przegapione = []
nowy()
s.sesje.aktualna = lambda w: True
for nr in (1, 2, 3):
    s.sesje.na_wiesc([sesje_claude.Wiesc(f"local_{nr}", f"Sesja numer {nr}", "koniec", "Zmiana jest na gałęzi, testy przechodzą i czeka na Twoje obejrzenie w aplikacji.", nr)])
    time.sleep(0.1)
czekaj(lambda: len(odpowiedzi()) >= 3, 3)
sprawdz(0 < len(odpowiedzi()) <= 2, True, "trzy sesje kończące naraz to najwyżej dwie wieści", odpowiedzi())
sprawdz("Gdy Cię nie było" in " ".join(odpowiedzi()), False, "i nie udają, że nikogo nie było")

# ---- wyjątek przy jednej wieści ----
threading.excepthook = lambda e: print(f"      (wątek padł: {e.exc_value!r})", flush=True)
nowy()
stara, raz = s.na_glos.wiadomosc, []


def pada(t):
    if not raz:
        raz.append(1)
        raise RuntimeError("połączenie głosu właśnie się zamknęło")
    return stara(t)


s.na_glos.wiadomosc = pada
e = s.agenci.zlec("Jeden", "Jeden", "szukanie")
s.agenci.zdarzenie(e, t="wynik", tekst="Pierwszy wynik.", pliki=[], zrodla=[], katalog="")
czekaj(lambda: raz, 3)
f = s.agenci.zlec("Dwa", "Dwa", "szukanie")
s.agenci.zdarzenie(f, t="wynik", tekst="Drugi wynik.", pliki=[], zrodla=[], katalog="")
czekaj(lambda: any("Drugi" in o for o in odpowiedzi()), 4)
sprawdz(any("Drugi" in o for o in odpowiedzi()), True, "po wyjątku przy jednym wyniku następny jest ogłaszany", odpowiedzi())

print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
