"""Astra: jeden proces, wiele odciętych wątków naraz. Serwer na niby (udawana_astra.py), bez sieci i bez aplikacji ChatGPT."""
import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import astra  # noqa: E402
import udawana_astra  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:600]}"), flush=True)
    if not warunek:
        BLEDY.append(opis)


def tekst(t): return [{"type": "text", "text": t}]


def brak(a, t, **k):
    od = time.time()
    try:
        return "odpowiedź", a.zapytaj(tekst(t), "rola", **k), time.time() - od
    except astra.BrakAstry as b:
        return b.co, str(b), time.time() - od


serwer, przyszlo = udawana_astra.postaw()
astra.CODEX = [serwer]
os.environ["SONIOX_API_KEY"] = "tajny"
a = astra.Astra()
sprawdz(a.zapytaj(tekst("0 co widać"), "Patrzysz.") == "odpowiedź na: 0 co widać", "pytanie i odpowiedź")
w = udawana_astra.przyszlo(przyszlo, "thread/start")[0]
sprawdz(w["isolatedDynamicTools"] is True and w["environments"] == [] and w["dynamicTools"] == [] and w["ephemeral"] and w["approvalPolicy"] == "never", "wątek jest odcięty i ulotny", w)
sprawdz(w["model"] == "gpt-6.3-astra", "zawsze najnowsza Astra", w["model"])
sprawdz(udawana_astra.przyszlo(przyszlo, "initialize")[0]["capabilities"]["experimentalApi"] is True, "serwer, który nie zna odciętych wątków, ma odmówić, a nie dać zwykły")
a.zapytaj(tekst("0 raz"), "r", ksztalt={"type": "object"})
sprawdz(udawana_astra.przyszlo(przyszlo, "turn/start")[-1]["outputSchema"] == {"type": "object"} and len(udawana_astra.przyszlo(przyszlo, "thread/start")) == 2, "każde pytanie w nowym wątku, z kształtem odpowiedzi")
pid = a.proces.pid
sprawdz(b"tajny" not in __import__("subprocess").run(["ps", "-E", "-p", str(pid), "-o", "command="], capture_output=True).stdout, "klucze Owlhands nie trafiają do procesu Codeksa")

# ---- wiele naraz ----
odp, od = {}, time.time()
watki = [threading.Thread(target=lambda i=i: odp.__setitem__(i, a.zapytaj(tekst(f"{0.5 - i * 0.1:.1f} nr {i}"), "r"))) for i in range(4)]
[t.start() for t in watki]
[t.join() for t in watki]
sprawdz(all(odp[i].endswith(f"nr {i}") for i in range(4)) and time.time() - od < 1.2, "cztery pytania naraz, każde dostaje swoją odpowiedź", (odp, time.time() - od))
sprawdz(a.proces.pid == pid, "wszystko w jednym procesie")

# ---- czas i przerwanie ----
co, _, ile = brak(a, "5 długo", limit_s=.4)
sprawdz(co == "czas" and ile < .8, "spóźniona odpowiedź przepada po limicie", (co, ile))
time.sleep(.1)
sprawdz(len(udawana_astra.przyszlo(przyszlo, "turn/interrupt")) == 1, "a Astra dostaje znak, żeby przestała: inaczej zjadałaby limit")
stop = threading.Event()
threading.Timer(.2, stop.set).start()
co, _, ile = brak(a, "5 długo", dosc=stop.is_set)
sprawdz(co == "dosc" and ile < .6 and a.proces.pid == pid, "przerwane kończy się od razu i nie zabiera procesu innym", (co, ile))
sprawdz(brak(a, "blad")[:2] == ("odmowa", "Astra nie odpowiedziała: limit wyczerpany"), "błąd tury to brak Astry, a nie odpowiedź", brak(a, "blad"))
sprawdz(brak(a, "pusto")[0] == "pusto", "pusta odpowiedź też")

# ---- limit ChatGPT ----
sprawdz(a.zuzyte() == 83.0, "zużycie limitu z najbardziej zużytego okna", a.zuzyte())
a.zuzyte()
sprawdz(len(udawana_astra.przyszlo(przyszlo, "account/rateLimits/read")) == 1, "pytane najwyżej raz na minutę")

# ---- Codex, który nie odcina ----
przyszlo.with_name("nieodcieta").touch()
b = astra.Astra()
try:
    b.zapytaj(tekst("0 tajne"), "r")
    sprawdz(False, "nieodcięty wątek nie dostaje pytania")
except astra.BrakAstry as e:
    ile = sum("tajne" in str(m) for m in udawana_astra.przyszlo(przyszlo, "turn/start"))
    sprawdz(e.co == "nieodcieta" and b.zlamana and not ile, "nieodcięty wątek nie dostaje pytania, a Astra jest wyłączona do końca sesji", (e.co, b.zlamana, ile))
b.zamknij()
przyszlo.with_name("nieodcieta").unlink()

# ---- zapas pytań ----
zegar = [0.0]
z, zadane = astra.Zapas(lambda: zegar[0]), []
for i in range(6000):       # patrzy co sekundę, gdy tylko wolno
    zegar[0] = i / 100
    if (not zadane or zegar[0] - zadane[-1] >= 1) and z.jest():
        z.wez()
        zadane.append(zegar[0])
sprawdz(sum(t < 11 for t in zadane) == 11 and 24 <= len(zadane) <= 28, "na początku co sekundę, potem jedno na trzy sekundy", (len(zadane), zadane))
zegar[0] += 60
sprawdz(z.jest() and (z.pusty() or not z.jest()), "po spokojnej minucie zapas wraca, a po wstrzymaniu konta jest pusty")
ile, a.zapas = 8.0, astra.Zapas()
a.zapytaj(tekst("0 raz"), "r")
sprawdz(a.zapas.ile < ile, "każde pytanie się liczy, także od słuchu", (ile, a.zapas.ile))

# ---- proces padł ----
kto = {}
t = threading.Thread(target=lambda: kto.__setitem__("obok", brak(a, "5 obok")))
t.start()
time.sleep(.2)
sprawdz(brak(a, "padnij")[0] == "padla", "padł proces: pytający dowiaduje się od razu")
t.join(2)
sprawdz(kto["obok"][0] == "padla" and kto["obok"][2] < 1, "i ten obok też", kto)
sprawdz(a.zapytaj(tekst("0 znowu"), "r") == "odpowiedź na: 0 znowu" and a.proces.pid != pid, "następne pytanie stawia nowy proces")

# ---- blokada zawiodła ----
for jak in ("narzedzie", "prosba"):
    b = astra.Astra()
    sprawdz(brak(b, jak)[0] == "narzedzie" and b.zlamana, f"{jak}: pytanie przepada", brak(b, jak))
    p = b.proces
    p.wait(2)
    sprawdz(p.poll() is not None and brak(b, "0 jeszcze raz")[0] == "narzedzie" and b.proces is p, f"{jak}: proces ginie i do końca sesji nikt go nie stawia")
a.zamknij()
astra.CODEX = [Path("/nie/ma")]
sprawdz(brak(astra.Astra(), "0 a")[0] == "nie ma" and astra.Astra().zuzyte() is None, "bez aplikacji ChatGPT: zdanie zamiast błędu")

print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
