"""Gesty w całej Sowie z atrapą modelu: co znaczy dłoń, kciuk i machnięcie w każdej chwili. Kamery test nie dotyka."""
import json
import sys
import threading
import time
from types import SimpleNamespace

from atrapa import czekaj, sowa2, zbuduj

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:700]}"))
    if not warunek:
        BLEDY.append(opis)


class Kamera:
    """Zamiast procesu z kamerą."""
    def __init__(self): self.patrzy, self.wynik, self.wlaczen = False, "patrzy", 0
    def wlacz(self): self.patrzy, self.wlaczen = self.wynik in ("patrzy", ""), self.wlaczen + 1
    def wylacz(self): self.patrzy = False
    def czekaj(self, sekundy): return self.wynik


s = zbuduj()
m = s.mozg
s.arg.na_sucho = False
s.kamera = k = Kamera()
sowa2.CHWILA_S = 0.6
PLIK = sowa2.DZIENNIK / "mikrofon-wyciszony"
def pokazane(t): return [d for n, d in s.ekran if n == t]
def gest(jaki, trwal=0.5): s.z_kamery({"t": "gest", "gest": jaki, "trwal": trwal})
def mow(tekst, dlugosc=0.1): s.ucho.put(("tekst", tekst, time.time(), 0.3, dlugosc))
def wolna(): return s.zadanie is None and not m.zamek.locked()
def dziennik(): return [json.loads(w) for w in (sowa2.DZIENNIK / "gesty.jsonl").read_text().splitlines()]


def zacznij(tury, polecenie="Kliknij to pierwsze."):
    czekaj(wolna)
    s.zajete_do = 0
    m.scenariusz[:] = tury
    s.ekran.clear()
    mow(polecenie)
    czekaj(lambda: s.zadanie is not None)
    return s.zadanie


PYTA_O_ZAMKNIECIE = [[("narz", "key", {"text": "cmd+q"})], [("tekst", "Gotowe.")]]

# ---- włączanie ----
s.od_wyspy({"t": "kamera", "patrzy": True, "nr": 3})
sprawdz(k.patrzy and pokazane("kamera") == [{"patrzy": True, "nr": 3}], "przycisk w notchu włącza kamerę i dostaje potwierdzenie", s.ekran)
s.od_wyspy({"t": "kamera", "patrzy": False, "nr": 4})
sprawdz(not k.patrzy and pokazane("kamera")[-1] == {"patrzy": False, "nr": 4}, "i wyłącza", s.ekran)
zacznij([[[("narz", "patrz_przez_kamere", {"wlacz": True})], [("tekst", "Patrzę.")]]], "Sowa, patrz na mnie.")
sprawdz(czekaj(lambda: pokazane("odpowiedz")) and k.patrzy and {"patrzy": True} in pokazane("kamera"), "„patrz na mnie” robi to samo", s.ekran)
sprawdz("dłoń" in m.wyniki[-1][2] and "Machnięcie" in m.wyniki[-1][2], "model wie, co powiedzieć o gestach", m.wyniki[-1:])
k.wynik = "nie mam zgody na kamerę"
zacznij([[[("narz", "patrz_przez_kamere", {"wlacz": True})], [("tekst", "Nie mogę.")]]], "Sowa, włącz kamerę.")
sprawdz(czekaj(lambda: pokazane("odpowiedz")) and "Owlhands.app" in m.wyniki[-1][2], "bez zgody model dostaje powód i radę", m.wyniki[-1:])
k.wynik = ""
zacznij([[[("narz", "patrz_przez_kamere", {"wlacz": True})], [("tekst", "Pytam o zgodę.")]]], "Sowa, włącz kamerę.")
sprawdz(czekaj(lambda: pokazane("odpowiedz")) and "zgod" in m.wyniki[-1][2], "macOS właśnie pyta o zgodę: model o tym mówi", m.wyniki[-1:])
k.wynik = "patrzy"
zacznij([[[("narz", "patrz_przez_kamere", {"wlacz": False})], [("tekst", "Nie patrzę.")]]], "Sowa, nie patrz.")
sprawdz(czekaj(lambda: pokazane("odpowiedz")) and not k.patrzy and pokazane("kamera")[-1] == {"patrzy": False}, "„nie patrz” wyłącza", s.ekran)

# ---- gdy gaśnie sama ----
czekaj(wolna)
s.ekran.clear()
s.z_kamery({"t": "koniec", "powod": "klapa jest zamknięta", "zaczela": True, "s": 60, "zDlonia": 4})
sprawdz(pokazane("kamera") == [{"patrzy": False}] and pokazane("dlon") == [{}] and not pokazane("odpowiedz"), "zgasła sama: oko się zamyka, bez gadania", s.ekran)
sprawdz(dziennik()[-1]["zDlonia"] == 4 and dziennik()[-1]["powod"] == "klapa jest zamknięta", "dziennik wie, jak długo widziała dłoń", dziennik()[-1])
s.ekran.clear()
s.z_kamery({"t": "koniec", "powod": "kamery używa inny program", "zaczela": False})
sprawdz(pokazane("kamera") == [{"patrzy": False}] and "inny program" in pokazane("odpowiedz")[0]["tekst"], "nie dała się włączyć: mówi czemu", s.ekran)
s.ekran.clear()
s.z_kamery({"t": "dlon", "x": 0.4, "y": -0.2})
s.z_kamery({"t": "dlon"})
sprawdz(s.ekran == [("dlon", {"x": 0.4, "y": -0.2}), ("dlon", {})], "oczy idą za dłonią", s.ekran)
s.z_kamery({"t": "patrzy", "reakcje": False})

# ---- dłoń: stop ----
z = zacznij([[[("pauza", 5)]]])
gest("dlon")
sprawdz(z.stop.is_set() and pokazane("przerwane") and s.zadanie is None, "podniesiona dłoń przerywa pracę", s.ekran)
sprawdz(dziennik()[-1] | {"kiedy": 0} == {"kiedy": 0, "gest": "dlon", "trwal": 0.5, "co": "przerwane"}, "dziennik mówi, co gest zrobił", dziennik()[-1])
z = zacznij([PYTA_O_ZAMKNIECIE])
czekaj(lambda: pokazane("pyta"))
gest("dlon")
sprawdz(z.stop.is_set() and s.zadanie is None, "dłoń przy pytaniu znaczy „stop”, a nie samo „nie”")
czekaj(wolna)
s.ekran.clear()
s.odpowiedz("Długa odpowiedź, którą już znam.")
s.odpowiedz_od -= 2
gest("dlon")
sprawdz(s.ekran[-1] == ("spoczynek", {}) and s.zajete_do <= time.time(), "dłoń chowa odpowiedź", s.ekran)
s.ekran.clear()
gest("dlon")
sprawdz(not s.ekran and dziennik()[-1]["co"] == "nic", "gdy nic się nie dzieje, dłoń nic nie robi", s.ekran)
a = s.agenci.zlec("poukładaj", "Porządki", "aplikacje")
gest("dlon")
sprawdz(s.agenci.zatrzymane == [a.numer], "dłoń zatrzymuje też agenta, który klika w programach", s.agenci.zatrzymane)
a.stan = "zatrzymany"
s.zajete_do = 0


# Kto mówi, ten macha rękami. 23.12 o 23:29 dłoń podniesiona przy „Powiększ.” przerwała polecenie, które właśnie padło, a 24.12 schowała odpowiedź,
# zanim dało się ją przeczytać. Kto naprawdę chce „stop”, trzyma dłoń dalej: po 1,2 s działa zawsze.
def wypowiedz(polecenie, tury):
    """Zdanie tak, jak podaje je ucho: „poziom” leci do końca mowy, a tekst przychodzi zaraz po niej."""
    czekaj(wolna)
    s.zajete_do = 0
    m.scenariusz[:] = tury
    s.ekran.clear()
    s.ucho.put(("mowa",))
    s.ucho.put(("poziom", 0.5))
    time.sleep(0.05)
    mow(polecenie)
    czekaj(lambda: s.zadanie is not None)
    return s.zadanie


def dluga(): s.z_kamery({"t": "gest", "gest": "dlon", "trwal": 1.2, "dlugi": True})


z = wypowiedz("Powiększ to.", [[[("pauza", 5)]]])
time.sleep(0.6)
gest("dlon")
sprawdz(not z.stop.is_set() and dziennik()[-1]["co"] == "za wcześnie" and z.ruch > time.time(), "dłoń uniesiona przy mówieniu niczego nie przerywa, ręce Sowy tylko czekają", dziennik()[-1])
dluga()
sprawdz(z.stop.is_set() and pokazane("przerwane") and dziennik()[-1]["co"] == "przerwane", "trzymana dalej przerywa", dziennik()[-1])
z = wypowiedz("Powiększ to.", [[[("pauza", 5)]]])
s.slychac_do = 0   # od końca mowy minęły dwie sekundy
gest("dlon")
sprawdz(z.stop.is_set(), "chwilę po mowie przerywa od razu", dziennik()[-1])
z = zacznij([[[("pauza", 5)]]])
dluga()
sprawdz(not z.stop.is_set() and dziennik()[-1]["co"] == "nic", "ta sama dłoń nie przerwie potem następnego polecenia", dziennik()[-1])
s.przerwij(z, "test")
czekaj(wolna)
s.ekran.clear()
s.odpowiedz("Długa odpowiedź, której jeszcze nie znam.")
gest("dlon")
sprawdz(s.ekran[-1][0] == "odpowiedz" and s.zajete_do > time.time(), "odpowiedź, która właśnie się pokazała, zostaje", s.ekran)
dluga()
sprawdz(s.ekran[-1] == ("spoczynek", {}), "dłoń trzymana dalej ją chowa", s.ekran)
s.zajete_do = 0

# ---- kciuk ----
k.patrzy = True
z = zacznij([PYTA_O_ZAMKNIECIE])
czekaj(lambda: pokazane("pyta"))
sprawdz("kciuk" in pokazane("pyta")[0]["uwaga"], "pytanie o zamknięcie mówi, że wystarczy kciuk", pokazane("pyta"))
gest("kciukGora", trwal=30)
time.sleep(0.1)
sprawdz(z.pytanie is not None, "kciuk trzymany, zanim padło pytanie, niczego nie zatwierdza")
time.sleep(0.3)
gest("kciukGora", trwal=0.05)
sprawdz(czekaj(lambda: any("Gotowe" in d["tekst"] for d in pokazane("odpowiedz"))), "kciuk w górę zatwierdza", s.ekran)
z = zacznij([PYTA_O_ZAMKNIECIE])
czekaj(lambda: pokazane("pyta"))
time.sleep(0.3)
gest("kciukDol", trwal=0.05)
sprawdz(czekaj(lambda: any(b and "kciuk w dół" in t for _, b, t in m.wyniki[-1:])), "kciuk w dół odmawia, a model wie jak", m.wyniki[-1:])
z = zacznij([PYTA_O_ZAMKNIECIE], "Usuń ten projekt.")
czekaj(lambda: pokazane("pyta"))
sprawdz("uwaga" not in pokazane("pyta")[0], "przy usuwaniu pytanie nie zaprasza do kciuka", pokazane("pyta"))
time.sleep(0.3)
gest("kciukGora", trwal=0.05)
time.sleep(0.1)
sprawdz(z.pytanie is not None and "Kciuk" in pokazane("pyta")[-1]["uwaga"] and dziennik()[-1]["co"] == "tylko głosem", "kciuk w górę tu nie wystarcza i widać dlaczego", s.ekran)
gest("kciukDol", trwal=0.05)
sprawdz(czekaj(lambda: z.pytanie is None), "ale odmówić kciukiem można zawsze")
czekaj(wolna)
k.patrzy = False
z = zacznij([PYTA_O_ZAMKNIECIE])
czekaj(lambda: pokazane("pyta"))
sprawdz("uwaga" not in pokazane("pyta")[0], "gdy nie patrzy, o kciuku nie wspomina", pokazane("pyta"))
gest("dlon")
czekaj(wolna)
s.ekran.clear()
gest("kciukGora")
sprawdz(not s.ekran and dziennik()[-1]["co"] == "nic", "kciuk bez pytania nic nie znaczy", s.ekran)

# Pytanie zadane w zwykłej odpowiedzi: zadanie już się skończyło, więc kciuk idzie tą samą drogą co „tak” powiedziane głosem.
# 23.12 Sowa poprosiła o kciuk w górę i pięć razy go nie przyjęła.
def zapytala(tresc, polecenie="Poproś mnie o potwierdzenie czegoś."):
    zacznij([[[("tekst", tresc)]], [[("pauza", 0.4), ("tekst", "Zrobione.")]]], polecenie)
    czekaj(lambda: pokazane("odpowiedz"))
    czekaj(wolna)
    time.sleep(0.1)
    s.ekran.clear()


k.patrzy = True
PYTANIE = "Pokaż kciuk w górę albo powiedz „tak”: czy mam zamknąć kartę z „Wrogiem publicznym” w Safari?"
zapytala(PYTANIE)
gest("kciukGora", trwal=30)
sprawdz(s.zadanie is None and dziennik()[-1]["co"] == "za wcześnie", "kciuk sprzed pytania w odpowiedzi niczego nie zatwierdza", dziennik()[-1])
gest("kciukGora", trwal=0.05)
sprawdz(czekaj(lambda: s.zadanie is not None, 2) and s.zadanie.polecenie == "Tak" and s.zadanie.kontekst == PYTANIE, "kciuk w górę odpowiada „tak” na pytanie z odpowiedzi Sowy", (s.ekran, dziennik()[-1]))
sprawdz(dziennik()[-1]["co"] == "zgoda" and czekaj(lambda: pokazane("odpowiedz")), "i Sowa robi, o co pytała", s.ekran)
czekaj(wolna)
s.arg.tylko_slowo = True
s.dialog.append((time.time() - 1, "sowa", "Szukać dalej?"))
gest("kciukDol", trwal=0.05)
sprawdz(czekaj(lambda: pokazane("slyszy")[-1:] == [{"tekst": "Nie"}], 2), "kciuk w dół odpowiada „nie”, także gdy Sowa słucha tylko po imieniu", s.ekran)
czekaj(lambda: s.ekran[-1][0] == "odpowiedz")
s.arg.tylko_slowo = False
czekaj(wolna)
zapytala("Gotowe. Mam wysłać?", "Napisz do Ani, że będę później.")
gest("kciukGora", trwal=0.05)
time.sleep(0.2)
sprawdz(s.zadanie is None and dziennik()[-1]["co"] == "tylko głosem" and "Kciuk" in pokazane("odpowiedz")[-1]["tekst"], "wysłania z odpowiedzi kciuk nie zatwierdzi i widać dlaczego", (s.ekran, dziennik()[-1]))
sprawdz(s.odpowiada_sowie("Tak") == "Gotowe. Mam wysłać?", "a głosem dalej można odpowiedzieć na to samo pytanie")
zapytala("Chodzi o te trzy z biurka?", "Usuń stare pliki.")
gest("kciukGora", trwal=0.05)
time.sleep(0.2)
sprawdz(s.zadanie is None and dziennik()[-1]["co"] == "tylko głosem", "liczy się też to, o co prosił użytkownik", dziennik()[-1])
s.dialog.append((time.time(), "sowa", "Jesteś w Claude."))
gest("kciukGora", trwal=0)
sprawdz(s.zadanie is None and dziennik()[-1]["co"] == "nic", "po zdaniu, które o nic nie pyta, kciuk nic nie znaczy", dziennik()[-1])


def po_kciuku(nazwa, dane, kontekst, **cechy):
    """Czy akcja w zadaniu zaczętym kciukiem pyta jeszcze raz."""
    z = sowa2.Zadanie("Tak", time.time())
    z.kciukiem, z.kontekst = True, kontekst
    w = threading.Thread(target=s.potwierdz, args=(z, None, SimpleNamespace(member=nazwa, input=SimpleNamespace(to_dict=lambda: dane), **cechy)), daemon=True)
    s.ekran.clear()
    w.start()
    w.join(0.6)
    pyta, z.stop = w.is_alive(), z.stop
    z.stop.set()
    if z.pytanie is not None:
        z.pytanie.put(("stop", False))
    w.join(3)
    return pyta


sprawdz(po_kciuku("klik_nazwa", {}, "Puścić to dalej?", cel="Wyślij", rola="AXButton"), "zadanie zaczęte kciukiem pyta przed „Wyślij”")
sprawdz(po_kciuku("key", {"text": "Return"}, "Wiadomość dla Ani gotowa. Puścić?"), "i przed Enterem, gdy chodziło o wiadomość")
sprawdz(not po_kciuku("key", {"text": "Return"}, "Szukać dalej?"), "ale nie przed zwykłym Enterem")
sprawdz(not po_kciuku("klik_nazwa", {}, "Szukać dalej?", cel="Następna", rola="AXButton"), "ani przed zwykłym przyciskiem")
s.zajete_do = 0


def pytanie_agenta(tresc):
    czekaj(lambda: s.wolna_wyspa())
    s.ekran.clear()
    a = s.agenci.zlec("raport", "Raport", "praca")
    s.agenci.zdarzenie(a, t="pyta", pid="1", tresc=tresc)
    czekaj(lambda: pokazane("pyta"))
    time.sleep(0.3)
    return a


k.patrzy = True
a = pytanie_agenta("Pozwolić agentowi zapisać plik „plan.md”?")
sprawdz("kciuk" in pokazane("pyta")[0]["uwaga"], "agent też może dostać kciuk", s.ekran)
gest("kciukGora", trwal=0.05)
sprawdz(s.agenci.odpowiedzi[-1:] == [(a.numer, True)] and s.pytanie_agenta is None, "kciuk w górę zgadza się na pytanie agenta", s.agenci.odpowiedzi)
s.zajete_do = 0
a = pytanie_agenta("Pozwolić agentowi na polecenie: rm -rf build")
gest("kciukGora", trwal=0.05)
sprawdz(s.agenci.odpowiedzi[-1][0] != a.numer and s.pytanie_agenta is not None, "polecenia w terminalu kciuk nie zatwierdzi")
gest("kciukDol", trwal=0.05)
sprawdz(s.agenci.odpowiedzi[-1] == (a.numer, False), "a odmówi", s.agenci.odpowiedzi)
s.zajete_do = 0
a = pytanie_agenta("Pozwolić agentowi na polecenie: git push")
gest("dlon", trwal=0.05)
sprawdz(s.agenci.odpowiedzi[-1] == (a.numer, False), "podniesiona dłoń też jest odmową", s.agenci.odpowiedzi)
s.zajete_do = 0

# ---- machnięcie ----
czekaj(wolna)
s.ekran.clear()
gest("machniecie")
sprawdz(pokazane("slucha") == [{}] and not s.wyciszona.value, "machnięcie: Sowa nastawia uszu", s.ekran)
s.arg.tylko_slowo = True
m.scenariusz[:] = [[[("tekst", "Jest siedemnasta.")]]]
mow("Która godzina?")
sprawdz(czekaj(lambda: pokazane("odpowiedz")), "następne zdanie jest do niej, nawet bez „Sowa”", s.ekran)
czekaj(wolna)
s.ekran.clear()
mow("A jutro?")
time.sleep(0.2)
sprawdz(not pokazane("slyszy"), "ale tylko następne", s.ekran)
gest("machniecie")
time.sleep(0.9)
s.ekran.clear()
mow("Rozmowa w pokoju.")
time.sleep(0.2)
sprawdz(not pokazane("slyszy"), "po chwili ciszy wołanie przepada", s.ekran)
s.arg.tylko_slowo = False
s.zajete_do = 0
s.ekran.clear()
gest("machniecie")
sprawdz(czekaj(lambda: pokazane("cisza"), 2), "nikt się nie odezwał: notch wraca do spoczynku", s.ekran)

s.wycisz(True)
s.ekran.clear()
gest("machniecie")
sprawdz(not s.wyciszona.value and pokazane("mikrofon") == [{"wyciszony": False}] and PLIK.exists(), "machnięcie budzi śpiącą, ale tylko na chwilę: na dysku dalej śpi", s.ekran)
sprawdz(czekaj(lambda: s.wyciszona.value, 3) and pokazane("mikrofon")[-1] == {"wyciszony": True}, "bez słowa zasypia z powrotem", s.ekran)
s.ekran.clear()
gest("machniecie")
m.scenariusz[:] = [[[("pauza", 1.0), ("tekst", "Jest siedemnasta.")]]]
mow("Która godzina?")
czekaj(lambda: s.zadanie is not None)
time.sleep(0.8)
sprawdz(not s.wyciszona.value and s.zadanie is not None, "w trakcie pracy nie zasypia")
czekaj(lambda: pokazane("odpowiedz"))
s.zajete_do = time.time() + 0.3
time.sleep(0.4)
sprawdz(not s.wyciszona.value, "po odpowiedzi jest jeszcze chwila na następne zdanie")
gest("machniecie")
sprawdz(czekaj(lambda: s.wyciszona.value, 3) and PLIK.exists(), "gdy rozmowa ucichnie, wraca do snu, także po drugim machnięciu", s.ekran)
gest("machniecie")
s.od_wyspy({"t": "mikrofon", "wyciszony": True, "nr": 1})
s.od_wyspy({"t": "mikrofon", "wyciszony": False, "nr": 2})
time.sleep(1.2)
sprawdz(not s.wyciszona.value and not PLIK.exists(), "obudzona przyciskiem nie zasypia sama")
z = zacznij([[[("pauza", 0.6), ("tekst", "Gotowe.")]]])
s.ekran.clear()
gest("machniecie")
sprawdz(not pokazane("slucha") and dziennik()[-1]["co"] == "nic", "w trakcie pracy machnięcie nic nie zmienia", s.ekran)
czekaj(wolna)
gest("machniecie", trwal=0)
s.z_kamery({"t": "gest", "gest": "dlon", "trwal": 0.35, "prawie": True})
sprawdz(dziennik()[-1]["prawie"] is True and dziennik()[-1]["co"] == "nic", "niedokończony gest trafia tylko do dziennika", dziennik()[-1])
s.ekran.clear()
s.z_kamery({"t": "reka", "s": 1.8, "klatek": 27, "otwarta": 9, "zwroty": 1, "rozmach": 0.5, "pion": 0.2})
sprawdz(dziennik()[-1]["co"] == "bez gestu" and dziennik()[-1]["zwroty"] == 1 and not s.ekran, "ręka, z której nic nie wyszło, zostawia w dzienniku liczby", dziennik()[-1])

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
raise SystemExit(bool(BLEDY))
