"""Sowa po swojej stronie rury: zlecanie, wyniki, pytania, śmierć procesu. Atrapa procesu zamiast agentów, zero kosztów."""
import sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import agenci

BLEDY = 0


def sprawdz(nazwa, warunek, co=""):
    global BLEDY
    BLEDY += not warunek
    print("PASS" if warunek else "FAIL", nazwa, "" if warunek else co)


def czekaj(f, s=5.0):
    k = time.time() + s
    while time.time() < k:
        if f():
            return True
        time.sleep(0.01)
    return False


ATRAPA = '''
import json, sys, os
def ev(**d): print(json.dumps(d), flush=True)
print("śmieć, który nie jest JSON-em", flush=True)
for l in sys.stdin:
    w = json.loads(l); i = w.get("id")
    if w["t"] == "zlec":
        z = w["zadanie"]
        if z == "padnij": os._exit(3)
        ev(t="krok", id=i, opis="Szukam")
        if z == "pytaj": ev(t="pyta", id=i, pid="p1", tresc="Zmieniać pliki w Desktop?")
        elif z != "długie": ev(t="wynik", id=i, tekst="Mam: " + z, pliki=["a.md"], zrodla=[], katalog="/x")
    elif w["t"] == "odpowiedz": ev(t="wynik", id=i, tekst="zgoda=" + str(w["zgoda"]) + " " + w["pid"], pliki=[], zrodla=[], katalog="")
    elif w["t"] == "zatrzymaj": ev(t="zatrzymany", id=i)
    elif w["t"] == "dopisz": ev(t="wynik", id=i, tekst="dopisane: " + w["tekst"], pliki=[], zrodla=[], katalog="")
'''
plik = Path(tempfile.mkdtemp()) / "atrapa.py"
plik.write_text(ATRAPA)
zdarzenia = []
a = agenci.Agenci(lambda ag, zd: zdarzenia.append((ag.numer, zd["t"])), komenda=[sys.executable, "-u", str(plik)])

x = a.zlec("ile to 2+2", "Rachunek", "szukanie")
sprawdz("numeruje od 1", x.numer == 1)
sprawdz("wynik wraca do agenta", czekaj(lambda: x.stan == "gotowe") and x.wynik == "Mam: ile to 2+2", (x.stan, x.wynik))
sprawdz("zdarzenia po kolei", [z for _, z in zdarzenia] == ["krok", "wynik"], zdarzenia)
sprawdz("nic już nie pracuje", a.pracujacy() == [])

q = a.zlec("pytaj", "Pliki", "praca")
sprawdz("pytanie czeka na odpowiedź", czekaj(lambda: q.pytanie is not None) and q.pytanie == ("p1", "Zmieniać pliki w Desktop?"))
sprawdz("pytający nadal pracuje", a.pracujacy() == [q])
a.odpowiedz(q, True)
sprawdz("odpowiedź dociera i zdejmuje pytanie", czekaj(lambda: q.stan == "gotowe") and q.wynik == "zgoda=True p1" and q.pytanie is None, q.wynik)

d = a.zlec("długie", "Długie", "praca")
sprawdz("stan wymienia pracującego z ostatnim krokiem", czekaj(lambda: "Szukam" in a.opis()) and "Długie" in a.opis(), a.opis())
a.dopisz(d, "jeszcze to")
sprawdz("dopisek idzie do tego samego agenta", czekaj(lambda: d.wynik == "dopisane: jeszcze to"))
d2 = a.zlec("długie", "Drugie", "praca")
a.zatrzymaj(d2)
sprawdz("zatrzymany", czekaj(lambda: d2.stan == "zatrzymany"))

w = [a.zlec("długie", f"n{i}", "praca") for i in range(agenci.NAJWIECEJ)]
try:
    a.zlec("długie", "za dużo", "praca")
    sprawdz("limit pracujących naraz", False)
except agenci.ZaDuzo:
    sprawdz("limit pracujących naraz", True)
for ag in w:
    a.zatrzymaj(ag)
czekaj(lambda: not a.pracujacy())

p = a.zlec("padnij", "Pada", "praca")
sprawdz("śmierć procesu kończy agenta błędem", czekaj(lambda: p.stan == "blad"), p.stan)
sprawdz("i Sowa się o tym dowiaduje", czekaj(lambda: (p.numer, "blad") in zdarzenia))
n = a.zlec("po awarii", "Nowy", "szukanie")
sprawdz("następne zlecenie podnosi proces", czekaj(lambda: n.stan == "gotowe"), n.stan)
sprawdz("numery się nie powtarzają", n.numer > p.numer)
t = time.time()
a.zamknij()
sprawdz("zamyka się od razu", time.time() - t < 3 and a.proces is None)
print("BŁĘDÓW:", BLEDY)
sys.exit(BLEDY > 0)
