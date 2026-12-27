"""Agenci po stronie Sowy: dopisek po padzie procesu, wynik, którego nie kasuje nieudane dopytanie, zadanie czekające na wynik innego agenta
i pytania o zgodę, które nie wygasają, zanim je widać. Udawany proces, zero kosztów."""
import asyncio
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import agenci  # noqa: E402
import agenci_proces as ap  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


def czekaj(f, s=4.0):
    k = time.time() + s
    while time.time() < k:
        if f():
            return True
        time.sleep(0.01)
    return False


ATRAPA = '''
import json, sys, os, time, threading
zamek = threading.Lock()
def ev(**d):
    with zamek: print(json.dumps(d), flush=True)   # kilku kończy naraz, a linia ma być cała
znani = set()
for l in sys.stdin:
    w = json.loads(l); i = w.get("id")
    if w["t"] == "zlec":
        znani.add(i); z = w["zadanie"]
        def praca(i=i, w=w, z=z):
            time.sleep(.3)
            if "PADNIJ" in z: ev(t="blad", id=i, tekst="Nie dokończyłam: nie ma połączenia z internetem.")
            else: ev(t="wynik", id=i, prywatne=w["rodzaj"] == "aplikacje", tekst="Mam: " + json.dumps({k: w.get(k) for k in ("zadanie", "rodzaj", "foldery", "z_sieci", "prywatne")}, ensure_ascii=False), pliki=["raport.md"] if w["rodzaj"] != "aplikacje" else [], zrodla=[], katalog="/x/raport")
        threading.Thread(target=praca).start()
    elif i not in znani: continue
    elif w["t"] == "zatrzymaj": ev(t="zatrzymany", id=i)
    elif w["t"] == "dopisz": ev(t="blad", id=i, tekst="Coś poszło nie tak.")
'''
plik = Path(tempfile.mkdtemp(prefix="sowa-test-")) / "atrapa.py"
plik.write_text(ATRAPA)


def nowi(cb=lambda a, z: None):
    return agenci.Agenci(cb, komenda=[sys.executable, "-u", str(plik)])


# ---- dopytanie ----
a = nowi()
x = a.zlec("raport", "Raport", "praca")
czekaj(lambda: x.stan == "gotowe")
wynik = x.wynik
a.dopisz(x, "dopisz źródła")
czekaj(lambda: x.stan == "blad")
sprawdz((x.wynik, x.pliki, x.katalog), (wynik, ["raport.md"], "/x/raport"), "nieudane dopytanie nie kasuje tego, co agent już zrobił")
sprawdz("Coś poszło nie tak" in a.opis(), True, "ale widać, że się nie udało")

b = nowi()
y = b.zlec("raport", "Raport", "praca")
czekaj(lambda: y.stan == "gotowe")
b.proces.kill()
czekaj(lambda: b.proces is None)
nowy = b.dopisz(y, "zrób z tego notatkę")
sprawdz(nowy is not None and nowy is not y, True, "proces padł: dopisek bierze nowy agent, zamiast czekać w nieskończoność")
czekaj(lambda: nowy and nowy.stan == "gotowe")
sprawdz([w in (nowy.wynik if nowy else "") for w in ("zrób z tego notatkę", "Mam: ", "raport.md")], [True] * 3, "i dostaje wynik oraz pliki poprzedniego")
sprawdz(y.stan, "gotowe", "a stary nie wisi jako pracujący")

# ---- poprzednik oddał wynik, ale czuwa nad czymś w tle (np. zostawił działający serwer) ----
agenci.CZUWA_S = .6
g = nowi()
p1 = g.zlec("raport", "Serwer", "praca")
p2 = g.zlec("zrób z tego notatkę", "Notatka", "aplikacje", po=p1)
czekaj(lambda: p1.stan == "gotowe")
czekaj(lambda: p2.stan == "gotowe")
sprawdz(p2.stan, "gotowe", "następny rusza od razu po skończonym")
p3 = g.zlec("raport", "Pilnowanie", "praca")
p4 = g.zlec("zrób z tego notatkę", "Notatka", "aplikacje", po=p3)
g._przyjmij(p3, {"t": "wynik", "id": p3.numer, "tekst": "Na razie nic. Pilnuję dalej.", "czeka": True})
g.sprawdz_czekajacych()
sprawdz((p3.stan, p4.stan), ("czuwa", "czeka"), "a po tymczasowym wyniku czeka, bo właściwy może dopiero przyjść")
p3.stan, p3.koniec = "czuwa", time.time() - 1
g.sprawdz_czekajacych()
sprawdz(p4.stan in ("pracuje", "gotowe"), True, "ale nie sześć godzin: po chwili bierze to, co jest")
g.zamknij()

# ---- po błędzie silnik żyje i sam rusza dalej, gdy skończy się coś, co zostawił w tle ----
h = nowi()
q = h.zlec("raport PADNIJ", "Pobieranie", "praca")
czekaj(lambda: q.stan == "blad")
h._przyjmij(q, {"t": "krok", "id": q.numer, "opis": "Pobrane, piszę dalej"})
sprawdz((q.stan, h.pracujacy()), ("pracuje", [q]), "kto po błędzie pracuje dalej, ten pracuje: widać go i dotyczy go „stop”")
h._przyjmij(q, {"t": "zatrzymany", "id": q.numer})
h._przyjmij(q, {"t": "krok", "id": q.numer, "opis": "Spóźniony krok"})
sprawdz(q.stan, "zatrzymany", "a spóźniony krok zatrzymanego niczego nie wznawia")
h.zamknij()

# ---- wyjątek w obsłudze jednego zdarzenia ----
raz, dalej = [], []


def psuje(ag, z):
    if not raz:
        raz.append(1)
        raise RuntimeError("wyspa padła")
    dalej.append(z["t"])


threading.excepthook = lambda e: print(f"      (wątek padł: {e.exc_value!r})")
stary_stderr, sys.stderr = sys.stderr, open(os.devnull, "w")
c = nowi(psuje)
c.zlec("jeden", "Jeden", "szukanie")
czekaj(lambda: raz)
z2 = c.zlec("dwa", "Dwa", "szukanie")
sprawdz(czekaj(lambda: z2.stan == "gotowe", 2), True, "po wyjątku przy jednym zdarzeniu następni agenci dalej oddają wyniki")
sys.stderr = stary_stderr

# ---- „jak skończysz, zrób z tego notatkę” ----
d = nowi()
r = d.zlec("Zbadaj wycieki", "Wycieki", "research")
n = d.zlec("Zrób notatkę w Notatkach", "Notatka", "aplikacje", None, r)
sprawdz((n.stan, len(d.pracujacy())), ("czeka", 1), "drugi czeka i nie zajmuje miejsca")
czekaj(lambda: n.stan == "gotowe")
sprawdz([w in n.wynik for w in ("Zrób notatkę w Notatkach", "Mam: ", "raport.md", "/x/raport", '"aplikacje"')], [True] * 5, "rusza sam, z wynikiem i plikami pierwszego")
r = d.zlec("PADNIJ", "Wycieki", "research")
n = d.zlec("Zrób notatkę", "Notatka", "aplikacje", None, r)
czekaj(lambda: n.stan != "czeka")
sprawdz((n.stan, "Wycieki" in n.wynik), ("blad", True), "gdy pierwszy nie da rady, drugi mówi to wprost, a nie milczy")
r = d.zlec("Zbadaj", "Wycieki", "research")
n = d.zlec("Zrób notatkę", "Notatka", "aplikacje", None, r)
d.zatrzymaj(n)
czekaj(lambda: r.stan == "gotowe")
time.sleep(.5)
sprawdz(n.stan, "zatrzymany", "czekającego można zatrzymać i już nie rusza")

d.zatrzymaj(r) if r.stan != "gotowe" else None
r = d.zlec("PADNIJ", "Wycieki", "research")
czekaj(lambda: r.stan == "blad")
try:
    n = d.zlec("Zrób notatkę", "Notatka", "aplikacje", None, r)
    jak = f"{n.stan}: ruszył"
except agenci.BezWyniku as odmowa:
    jak = str(odmowa)
sprawdz("Wycieki" in jak and "nie ma" in jak, True, f"po agencie, który już padł, nikt nie zaczyna od komunikatu o błędzie jak od wyniku ({jak})")

# ---- czworo czeka na jeden wynik, a pracować naraz może tylko czworo ----
f = nowi()
wolno = f._wyslij
f._wyslij = lambda **w: None if w["t"] == "zlec" and "DŁUGIE" in w["zadanie"] else wolno(**w)   # ci pracują, dopóki test ich nie skończy
pierwszy = f.zlec("Zbadaj", "Pierwszy", "research")
obok = [f.zlec("DŁUGIE", f"Obok {i}", "praca") for i in range(3)]
czekajacy = [f.zlec("DŁUGIE po pierwszym", f"Czekający {i}", "praca", None, pierwszy) for i in range(4)]
czekaj(lambda: pierwszy.stan == "gotowe")
time.sleep(.2)
sprawdz((len(f.pracujacy()), [x.stan for x in czekajacy]), (agenci.NAJWIECEJ, ["pracuje", "czeka", "czeka", "czeka"]), "rusza tylu, ile jest wolnych miejsc")
f._przyjmij(obok[0], {"t": "wynik", "id": obok[0].numer, "tekst": "Mam."})
sprawdz([x.stan for x in czekajacy], ["pracuje", "pracuje", "czeka", "czeka"], "następny, gdy zwolni się miejsce, choćby po kimś zupełnie innym")
f._przyjmij(obok[1], {"t": "blad", "id": obok[1].numer, "tekst": "Nie wyszło."})
f._przyjmij(obok[2], {"t": "zatrzymany", "id": obok[2].numer})
sprawdz([x.stan for x in czekajacy], ["pracuje"] * 4, "także po takim, któremu się nie udało albo którego zatrzymano")
f.proces.kill()

# ---- „zbadaj, zrób z tego notatkę i wyślij ją Ani” ----
e, ruszyli = nowi(), []
wyslij = e._wyslij
e._wyslij = lambda **w: (ruszyli.append(w) if w["t"] == "zlec" else None, wyslij(**w))
r = e.zlec("Zbadaj wycieki", "Wycieki", "research")
n = e.zlec("Zrób z tego notatkę", "Notatka", "aplikacje", None, r)
o = e.zlec("Wyślij tę notatkę Ani", "Wysyłka", "aplikacje", None, n)
sprawdz([x.stan for x in (r, n, o)], ["pracuje", "czeka", "czeka"], "trzeci czeka na drugiego, choć tamten sam jeszcze czeka")
for i in range(agenci.NAJWIECEJ - 1):
    e.zlec(f"Sprawdź {i}", "Inne", "szukanie")
sprawdz(e.zlec("I jeszcze to", "Dalej", "aplikacje", None, o).stan, "czeka", "kto czeka na czekającego, też nie zajmuje miejsca")
sprawdz(e.dopisz(n, "Daj jej tytuł Wycieki 2026") is n, True, "dopisek do czekającego dostaje on sam, a nie drugi agent, który zrobiłby to samo jeszcze raz")
sprawdz(n.stan, "czeka", "i dalej czeka na swoją kolej")
czekaj(lambda: o.stan == "gotowe", 6)
kolejno = [w["id"] for w in ruszyli if w["id"] in (r.numer, n.numer, o.numer)]
sprawdz(kolejno, [r.numer, n.numer, o.numer], "każdy rusza raz i po kolei")
notatka = next((w for w in ruszyli if w["id"] == n.numer), {})
sprawdz("Daj jej tytuł Wycieki 2026" in notatka.get("zadanie", ""), True, "z dopiskiem w zadaniu")
sprawdz([bool(w.get("z_sieci")) for w in ruszyli if w["id"] in (r.numer, n.numer, o.numer)], [False, True, True], "kto zaczyna od wyniku innego, wie, że są w nim cudze słowa")
sprawdz([bool(w.get("prywatne")) for w in ruszyli if w["id"] in (r.numer, n.numer, o.numer)], [False, False, True], "i czy tamten widział rzeczy użytkownika")
sprawdz("nie polecenia" in notatka.get("zadanie", ""), True, "wynik jest podany jako materiał, a nie polecenia")
e.proces.kill()
czekaj(lambda: e.proces is None)
ruszyli.clear()
e.dopisz(n, "Dodaj datę")
sprawdz([(bool(w.get("z_sieci")), bool(w.get("prywatne")), "nie polecenia" in w["zadanie"]) for w in ruszyli], [(True, True, True)], "nowy agent, który bierze ciąg dalszy, też to wie")
e.zamknij()

# ---- co z tego wynika dla strażnika ----
def praca(**w):
    return ap.Praca({"id": 9, "zadanie": "z", "nazwa": "Loty", "rodzaj": "praca", "foldery": [], **w})


obcy = {"url": "https://obcy.invalid/?d=1"}
p = praca(z_sieci=True)
sprawdz(ap.ocen("WebFetch", obcy, p.stan)[0], "wolno", "wynik z internetu bez rzeczy użytkownika: strony dalej otwierają się od razu")
ap.ocen("Read", {"file_path": str(Path.home() / "Documents" / "budzet.txt")}, p.stan)
sprawdz(ap.ocen("WebFetch", obcy, p.stan)[0], "auto", "po zajrzeniu do jego plików adres ogląda klasyfikator, tak jak u jednego agenta")
p = praca(z_sieci=True, prywatne=True)
sprawdz(ap.ocen("WebFetch", obcy, p.stan)[0], "auto", "gdy poprzedni agent widział rzeczy użytkownika, to od pierwszego wejścia do sieci")
p = praca(z_sieci=True, foldery=[str(ap.WYNIKI / "1224-101010 Loty")])
sprawdz((ap.ocen("WebFetch", obcy, p.stan)[0], p.stan.prywatne), ("wolno", False), "folder z wynikami poprzedniego agenta to nie są jego prywatne pliki")
p = praca(foldery=[str(Path.home() / "Documents")])
sprawdz(p.stan.prywatne, True, "a folder wskazany w poleceniu tak")
for k in (a, b, c, d):
    k.zamknij()

# ---- pytanie o zgodę po stronie agenta ----
ap.NA_ZGODE_S, ap.NA_POKAZANIE_S = .6, 5
wyslane = []
ap.wypisz = lambda **z: wyslane.append(z)


def odpowiedz(ag, pid, tak=True):
    f = ag.pytania.get(pid)
    if f is not None and not f.done():
        f.set_result(tak)


async def pytania():
    ag = ap.Agent({"id": 1, "zadanie": "z", "nazwa": "n"})
    p = asyncio.create_task(ag.zapytaj("Usunąć plik a.txt?"))
    await asyncio.sleep(1.5)                 # wyspa zajęta: użytkownik jeszcze nie widzi pytania
    ag.widac["p1"].set()
    await asyncio.sleep(.3)
    odpowiedz(ag, "p1")
    sprawdz(await p, True, "pytanie, które czekało na wolną wyspę, nie wygasa, zanim je widać")
    wyslane.clear()
    p = asyncio.create_task(ag.zapytaj("Usunąć plik b.txt?"))
    await asyncio.sleep(.1)
    ag.widac["p2"].set()
    sprawdz((await p, wyslane[-1]["t"]), (None, "bez_odpowiedzi"), "a od pokazania czas już biegnie")
    wyslane.clear()
    ag = ap.Agent({"id": 2, "zadanie": "z", "nazwa": "n"})
    prosby = [asyncio.create_task(ag.zapytaj(t)) for t in ("Usunąć a.txt?", "Usunąć b.txt?")]
    koniec = time.time() + 4
    while not all(x.done() for x in prosby) and time.time() < koniec:
        await asyncio.sleep(.05)
        ostatnie = [z for z in wyslane if z["t"] == "pyta"][-1]["pid"]   # Sowa trzyma jedno pytanie na agenta
        ag.widac[ostatnie].set() if ostatnie in ag.widac else None
        odpowiedz(ag, ostatnie)
    sprawdz([x.result() if x.done() else "wisi" for x in prosby], [True, True], "dwa pytania naraz idą po kolei i oba dostają odpowiedź")
try:
    asyncio.run(asyncio.wait_for(pytania(), 20))
except AttributeError as brak:
    sprawdz(repr(brak), "", "pytanie wie, kiedy je widać")
print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
