"""Własny ekran samej Sowy: rozmowa z procesem agentów, pytania, „stop”, odpowiedź po obejrzeniu okna i powrót okien. Bez modelu, bez okien, bez Maca."""
import asyncio
import json
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace as N

from atrapa import PRAWDZIWI, RUCHY, czekaj, sowa2, zbuduj

import agenci_proces as proces
import aplikacje
import wlasny_ekran as we
from anthropic.tools import ToolError
from mozg import Przerwano

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


OBRAZ = {"type": "image", "data": "QUJD", "mimeType": "image/jpeg"}


def okno(tresc="Okno 7: Notatki", **k):
    return {"t": "okno", "bloki": [{"type": "text", "text": tresc}, OBRAZ], "blad": False, "udane": True, **k}


# ---- to samo, co umie proces ----
sprawdz(sorted(we.CO) == sorted(aplikacje.CO), "kroki w opisie narzędzia to dokładnie te, które umie warsztat", (we.CO, aplikacje.CO))
agent = proces.OknaSowy({"id": 0})
agent.apl, agent.warsztat = aplikacje, N(koniec=threading.Event(), lista_okien=lambda: "7 | Notatki", odloz=lambda: None)
w_procesie = {n.name: n.input_schema for n in agent.narzedzia_okien()}
sprawdz(set(w_procesie) == set(we.SCHEMAT["properties"]["co"]["enum"]), "te same narzędzia po obu stronach", w_procesie.keys())
kroki = w_procesie["zrob"]["properties"]["kroki"]["items"]["properties"]
sprawdz(set(kroki) == set(we.SCHEMAT["properties"]["kroki"]["items"]["properties"]), "krok ma te same pola", set(kroki) ^ set(we.SCHEMAT["properties"]["kroki"]["items"]["properties"]))
pola = {p for s in w_procesie.values() for p in s["properties"]}
sprawdz(pola == set(we.SCHEMAT["properties"]) - {"co"}, "i te same pola wywołania", pola ^ set(we.SCHEMAT["properties"]))

for a, b in (("Pozwolić agentowi wysłać w programie Wiadomości („Ania”): „Będę później”?", "Mogę wysłać w programie Wiadomości („Ania”): „Będę później”?"),
             ("Pozwolić agentowi na krok „Zapis” w programie Pages?", "Mogę zrobić krok „Zapis” w programie Pages?"),
             ("Blender nie mówi agentowi, co jest pod kursorem. Pozwolić mu klikać tam na podstawie samego obrazu?", "Blender nie mówi mi, co jest pod kursorem. Mogę klikać tam na podstawie samego obrazu?")):
    sprawdz(we.od_siebie(a) == b, f"pyta w swoim imieniu: {b[:45]}", we.od_siebie(a))


# ---- proces: prośby po kolei, „stop”, pytanie, odkładanie okien ----
async def w_procesie_():
    wypisane, zdarzenia = [], []
    proces.wypisz = lambda **d: wypisane.append(d)
    a = proces.OknaSowy({"id": 0})
    a.warsztat = N(koniec=threading.Event(), odloz=lambda: zdarzenia.append("odloz"))

    async def wolne(dane):
        while not a.warsztat.koniec.is_set():
            await asyncio.sleep(.01)
        return {"content": [{"type": "text", "text": "Zadanie zatrzymane."}], "is_error": True}

    async def pyta(dane):
        return {"content": [{"type": "text", "text": f"{await a.zapytaj('Pozwolić?')} {a.czemu_nie}"}]}

    async def zle(dane):
        raise KeyError("okno")

    async def dobre(dane):
        zdarzenia.append(("zrob", a.warsztat.koniec.is_set()))
        return {"content": [{"type": "text", "text": "ok"}], "udane": dane["ok"]}
    a.narzedzia_okien = lambda: [N(name=n, handler=h) for n, h in (("wolne", wolne), ("pyta", pyta), ("zle", zle), ("zrob", dobre))]
    proces.ODKLADAM_S = .15
    praca = asyncio.create_task(a.w_oknach())

    async def az(f):
        for _ in range(300):
            if f():
                return True
            await asyncio.sleep(.01)
        return False
    wyniki = lambda: [(d["nr"], d["blad"], d["udane"]) for d in wypisane if d["t"] == "okno"]  # noqa: E731
    a.prosby.put_nowait({"nr": 1, "co": "wolne", "dane": {}})
    a.prosby.put_nowait({"nr": 2, "co": "zrob", "dane": {"ok": True}})
    await asyncio.sleep(.05)
    a.przerwij()
    sprawdz(await az(lambda: len(wyniki()) == 2) and sorted(wyniki()) == [(1, True, False), (2, True, False)] and not zdarzenia, "„stop” kończy trwającą prośbę i nie rusza następnej", (wyniki(), zdarzenia))
    a.prosby.put_nowait({"nr": 3, "co": "zrob", "dane": {"ok": False}})
    sprawdz(await az(lambda: len(wyniki()) == 3) and wyniki()[-1] == (3, False, False) and zdarzenia == [("zrob", False)], "po „stop” następna prośba działa od nowa, a nieudany krok jest nazwany nieudanym", (wyniki(), zdarzenia))
    sprawdz(await az(lambda: zdarzenia[-1] == "odloz"), "po chwili ciszy okna same wracają", zdarzenia)
    a.prosby.put_nowait({"nr": 4, "co": "zle", "dane": {}})
    sprawdz(await az(lambda: len(wyniki()) == 4) and wyniki()[-1][1], "dziwna prośba to błąd, a nie koniec pracy", wypisane[-1])
    a.prosby.put_nowait({"nr": 5, "co": "pyta", "dane": {}})
    await az(lambda: a.pytania)
    a.czemu_nie = "Powiedział: jeszcze nie."
    next(iter(a.pytania.values())).set_result(False)
    sprawdz(await az(lambda: len(wyniki()) == 5) and wypisane[-1]["bloki"][0]["text"] == "False Powiedział: jeszcze nie.", "odmowa niesie to, co powiedział użytkownik", wypisane[-1])
    a.prosby.put_nowait({"nr": 6, "co": "pyta", "dane": {}})
    await az(lambda: a.pytania)
    a.przerwij()
    sprawdz(await az(lambda: len(wyniki()) == 6), "„stop” przy pytaniu też kończy prośbę", wyniki())
    zdarzenia.clear()
    a.prosby.put_nowait({"nr": 7, "co": "odloz", "dane": {}})
    sprawdz(await az(lambda: len(wyniki()) == 7) and zdarzenia == ["odloz"], "na prośbę okna wracają od razu", zdarzenia)
    praca.cancel()
asyncio.run(w_procesie_())

# ---- rozmowa z procesem ----
ATRAPA = '''
import json, os, sys
def ev(**d): print(json.dumps(d), flush=True)
for l in sys.stdin:
    w = json.loads(l)
    if w["t"] == "okno":
        if w["co"] == "padnij": os._exit(3)
        ev(t="krok", id=0, nr=w["nr"], opis="Otwieram Notatki")
        ev(t="krok", id=0, nr=w["nr"] - 1, opis="spóźniony")
        if w["co"] == "pytaj": ev(t="pyta", id=0, pid="p1", tresc="Pozwolić agentowi wysłać?"); nr = w["nr"]
        elif w["co"] != "wisi": ev(t="okno", id=0, nr=w["nr"], bloki=[{"type": "text", "text": w["dane"].get("program", "")}, {"type": "image", "data": "QUJD", "mimeType": "image/jpeg"}], blad=False, udane=True)
    elif w["t"] == "odpowiedz": ev(t="okno", id=0, nr=nr, bloki=[{"type": "text", "text": f"{w['zgoda']} {w['czemu']}"}], blad=False, udane=w["zgoda"])
    elif w["t"] == "przerwij": ev(t="okno", id=0, nr=1000, bloki=[{"type": "text", "text": "przerwane"}], blad=True, udane=False)
'''
ATRAPA = ATRAPA.replace("        if w[\"co\"] == \"padnij\"", "        if w[\"co\"] == \"odmow\": ev(t=\"blad\", id=0, tekst=\"Nie dokończyłam: coś poszło nie tak.\", szczegoly=\"Sowa nie ma zgody na nagrywanie ekranu\"); continue\n        if w[\"co\"] == \"padnij\"")
plik = Path(sowa2.DZIENNIK) / "atrapa_okien.py"
plik.write_text(ATRAPA)
prawdziwi = PRAWDZIWI(lambda a, zd: None, komenda=[sys.executable, "-u", str(plik)])
e, nie = we.WlasnyEkran(prawdziwi), threading.Event()
opisy = []
bloki, blad, udane = e.popros("otworz", {"program": "Notatki"}, nie, opisy.append)
sprawdz(bloki == [{"type": "text", "text": "Notatki"}, {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "QUJD"}}] and not blad and udane, "wynik ze zrzutem w postaci dla modelu", bloki)
sprawdz(opisy == ["Otwieram Notatki"], "kroki widać, a spóźnionych z poprzedniej prośby nie", opisy)
bloki, _, udane = e.popros("pytaj", {}, nie, na_pytanie=lambda t: (False, f"[{t}]"))
sprawdz(bloki[0]["text"] == "False [Pozwolić agentowi wysłać?]" and not udane, "pytanie i odpowiedź przechodzą w obie strony", bloki)
stop = threading.Event()
threading.Timer(.2, stop.set).start()
t0 = time.time()
try:
    e.popros("wisi", {}, stop)
    sprawdz(False, "„stop” przerywa czekanie")
except Przerwano:
    sprawdz(time.time() - t0 < .6, "„stop” przerywa czekanie od razu", time.time() - t0)
sprawdz(e.popros("otworz", {"program": "Safari"}, nie)[0][0]["text"] == "Safari", "resztki po przerwanym nie mieszają się z następną prośbą")
try:
    e.popros("wisi", {}, nie, limit_s=.2)
    sprawdz(False, "milczenie nie wiesza Sowy")
except ToolError as b:
    sprawdz("nie odpowiada" in str(b), "milczenie nie wiesza Sowy", b)
try:
    e.popros("padnij", {}, nie)
    sprawdz(False, "śmierć procesu")
except ToolError as b:
    sprawdz("padł" in str(b), "śmierć procesu to zwykły błąd narzędzia", b)
sprawdz(e.popros("otworz", {"program": "Mail"}, nie)[0][0]["text"] == "Mail", "a następna prośba podnosi go od nowa")
try:
    e.popros("odmow", {}, nie)
    sprawdz(False, "błąd z powodem")
except ToolError as b:
    sprawdz("nagrywanie ekranu" in str(b), "model dowiaduje się, czemu ekran nie ruszył, a nie tylko, że „coś poszło nie tak”", b)
prawdziwi.zamknij()

# ---- cała Sowa ----
s = zbuduj()
s.arg.na_sucho = False
sowa2.Pulpit.uspokoj = lambda self, *a, **k: USPOKOJENIA.append(1) or False   # ekran użytkownika ani drgnie
USPOKOJENIA, PROSBY = [], []
m, odp = s.mozg, {}


def wyslij(**d):
    PROSBY.append(d)
    if d["t"] == "okno":
        for zd in odp.get(d["co"], lambda d: [okno()])(d):
            s.moj_ekran.zdarzenia.put({"id": 0, "nr": d["nr"], **zd})
    elif d["t"] == "odpowiedz":
        s.moj_ekran.zdarzenia.put({"id": 0, "nr": s.moj_ekran.nr, **(okno("Wysłane.") if d["zgoda"] else okno(d["czemu"], udane=False))})


s.agenci._wyslij = wyslij


def nowy(*tury):
    czekaj(lambda: s.zadanie is None and s.proba is None and not m.zamek.locked())
    for lista, co in ((m.scenariusz, tury), (m.wyslane, []), (m.wyniki, []), (s.ekran, []), (PROSBY, []), (RUCHY, []), (USPOKOJENIA, [])):
        lista[:] = list(co)
    s.dialog.clear()
    s.zajete_do = 0


def powiedz(t):
    s.ucho.put(("tekst", t, time.time(), 0.3, 1.0))
    czekaj(lambda: s.zadanie is not None, 2)
    czekaj(lambda: s.zadanie is None and s.proba is None and s.teksty.empty() and not m.zamek.locked(), 8)


def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for n, d in s.ekran if n == "odpowiedz"]
def zrobione(): return [d["tekst"].replace("\xa0", " ") for n, d in s.ekran if n == "dziala"]
def moj(**d): return ("narz", "moj_ekran", d)
def koniec(t): return ("narz", "zakoncz", {"odpowiedz": t})


odp["otworz"] = lambda d: [{"t": "krok", "opis": "Otwieram Notatki"}, okno()]
nowy([[moj(co="otworz", program="Notatki"), koniec("Otworzyłam Notatki w tle.")], [("tekst", "OK")]])
powiedz("Sowa, otwórz w tle notatki.")
sprawdz(odpowiedzi() == ["Otworzyłam Notatki w tle."], "odpowiedź po obejrzeniu okna", (odpowiedzi(), m.wyniki))
sprawdz([w[0] for w in m.wyniki] == ["moj_ekran", "zakoncz"] and "<obraz>" in m.wyniki[0][2] and "moj_ekran" in m.wyniki[1][2] and "<obraz>" not in m.wyniki[1][2], "zrzut okna tak, ekranu użytkownika nie", m.wyniki)
sprawdz(not USPOKOJENIA and not RUCHY, "nie czeka na ekran użytkownika i niczego u niego nie rusza", (USPOKOJENIA, RUCHY))
sprawdz("Otwieram Notatki w tle" in zrobione(), "w notchu widać, że to w tle", zrobione())

odp["zrob"] = lambda d: [okno("1. klik: nie udało się.", udane=False)]
nowy([[moj(co="zrob", okno=7, kroki=[{"co": "klik", "e": 3}]), koniec("Dopisałam.")], [("tekst", "Nie udało się dopisać.")]])
powiedz("Sowa, dopisz w tle mleko.")
sprawdz(odpowiedzi() == ["Nie udało się dopisać."] and "Nie pokazałam" in m.wyniki[1][2], "nieudany krok nie daje gotowej odpowiedzi", (odpowiedzi(), m.wyniki))

odp["zrob"] = lambda d: [{"t": "pyta", "pid": "p1", "tresc": "Pozwolić agentowi wysłać w programie Wiadomości („Ania”): „Będę”?"}]
for slowo, zgoda in (("Tak.", True), ("Nie.", False)):
    nowy([[moj(co="zrob", okno=7, kroki=[{"co": "klawisze", "tekst": "Return"}])], [("tekst", "Dobrze.")]])
    s.ucho.put(("tekst", "Sowa, wyślij w tle Ani, że będę.", time.time(), 0.3, 1.0))
    sprawdz(czekaj(lambda: any(n == "pyta" for n, _ in s.ekran), 4), f"wysłanie w tle zawsze pyta ({slowo})", s.ekran)
    pyt = next((d for n, d in s.ekran if n == "pyta"), {"tekst": ""})
    sprawdz(pyt["tekst"].replace("\xa0", " ").startswith("Mogę wysłać w programie Wiadomości („Ania”)") and "kciuk" not in pyt.get("podpis", ""), "i mówi, co i do kogo", pyt)
    time.sleep(0.35)   # zgoda zaczyna się, gdy pytanie już widać
    s.ucho.put(("tekst", slowo, time.time(), 0.1, 0.3))
    czekaj(lambda: any(d["t"] == "odpowiedz" for d in PROSBY), 4)
    odpowiedz = next((d for d in PROSBY if d["t"] == "odpowiedz"), {})
    sprawdz(odpowiedz.get("zgoda") is zgoda and (zgoda or "Nie." in odpowiedz["czemu"]), f"odpowiedź „{slowo}” trafia do procesu", odpowiedz)
    czekaj(lambda: s.zadanie is None, 4)

# „zamknąć” w treści wiadomości albo w tytule okna to nie zamykanie: o wysłanie i usunięcie Sowa pyta zawsze
for zdanie, tresc in (("Sowa, napisz w tle Ani, że musimy zamknąć temat.", "Pozwolić agentowi wysłać w programie Wiadomości („Ania”): „Musimy zamknąć temat”?"),
                      ("Sowa, usuń w tle tego maila o zamknięciu konta.", "Pozwolić agentowi kliknąć „Usuń” w programie Mail („Jak zamknąć konto”)?")):
    odp["zrob"] = lambda d, tresc=tresc: [{"t": "pyta", "pid": "p1", "tresc": tresc}]
    nowy([[moj(co="zrob", okno=7, kroki=[{"co": "klawisze", "tekst": "Return"}])], [("tekst", "Dobrze.")]])
    s.ucho.put(("tekst", zdanie, time.time(), 0.3, 1.0))
    czekaj(lambda: any(n == "pyta" for n, _ in s.ekran) or any(d["t"] == "odpowiedz" for d in PROSBY), 4)
    sprawdz(any(n == "pyta" for n, _ in s.ekran) and not any(d["t"] == "odpowiedz" for d in PROSBY), f"pyta mimo słowa „zamknąć”: {tresc[20:60]}", (PROSBY, s.ekran))
    time.sleep(0.35)
    s.ucho.put(("tekst", "Nie.", time.time(), 0.1, 0.3))
    czekaj(lambda: s.zadanie is None, 4)
odp["zrob"] = lambda d: [{"t": "pyta", "pid": "p1", "tresc": "Pozwolić agentowi zamknąć okno „Lista” w programie Notatki?"}]
nowy([[moj(co="zamknij", okno=7)], [("tekst", "Zamknięte.")]])
odp["zamknij"] = odp["zrob"]
powiedz("Sowa, zamknij w tle okno notatek.")
sprawdz([d.get("zgoda") for d in PROSBY if d["t"] == "odpowiedz"] == [True] and not any(n == "pyta" for n, _ in s.ekran), "a o okno, które kazano zamknąć, dalej nie pyta", (PROSBY, s.ekran))

# tryb auto: sędzia dostaje przycisk i całą treść z procesu, a bez nich pyta człowiek
FAKTY = []
s.sedzia = N(przygotuj=lambda: None, ocen=lambda fakty, obraz=None: (FAKTY.append(dict(fakty)), (True, "kazał wysłać"))[1])
s.dziupla.u.d["auto"] = True
P = {"t": "pyta", "pid": "p1", "tresc": "Pozwolić agentowi wysłać w programie Slack („Ania”): „Będę…”?"}
for co, ma in (({"cele": ["Wyślij teraz"], "calosc": "Będę później niż zwykle", "enter": False, "wazny": False}, (1, False)), ({}, (0, True))):
    FAKTY.clear()
    odp["zrob"] = lambda d, co=co: [{**P, **co}]
    nowy([[moj(co="zrob", okno=7, kroki=[{"co": "klik", "e": 3}])], [("tekst", "Dobrze.")]])
    s.ucho.put(("tekst", "Sowa, odpisz w tle Ani, że będę później niż zwykle.", time.time(), 0.3, 1.0))
    czekaj(lambda: any(n == "pyta" for n, _ in s.ekran) or any(d["t"] == "odpowiedz" for d in PROSBY), 4)
    sprawdz((len(FAKTY), any(n == "pyta" for n, _ in s.ekran)) == ma, "tryb auto na własnym ekranie: " + ("ocenia sędzia" if co else "bez nazwy przycisku pyta człowieka"), (FAKTY, s.ekran))
    if co:
        sprawdz((FAKTY[0].get("Przycisk"), FAKTY[0].get("Pójdzie treść")) == ("Wyślij teraz", "Będę później niż zwykle"), "i widzi to, czego w pytaniu nie ma", FAKTY)
    else:
        time.sleep(0.35)
        s.ucho.put(("tekst", "Nie.", time.time(), 0.1, 0.3))
    czekaj(lambda: s.zadanie is None, 4)
s.dziupla.u.d["auto"], s.sedzia = False, None

odp["zrob"] = lambda d: []
nowy([[moj(co="zrob", okno=7, kroki=[{"co": "klik", "e": 3}])], [("tekst", "Kliknęłam.")]])
s.ucho.put(("tekst", "Sowa, kliknij to w tle.", time.time(), 0.3, 1.0))
czekaj(lambda: PROSBY, 4)
s.ucho.put(("tekst", "Stop.", time.time(), 0.3, 1.0))
sprawdz(czekaj(lambda: any(d["t"] == "przerwij" for d in PROSBY), 3) and odpowiedzi() == [], "„stop” zatrzymuje pracę na jej ekranie", (PROSBY, s.ekran))

for dane, czego in ((dict(co="otworz"), "program"), (dict(co="zobacz"), "okno"), (dict(co="zrob", okno=7), "kroki"), (dict(co="tancz"), "otworz")):
    nowy([[moj(**dane)], [("tekst", "Dobrze.")]])
    powiedz("Sowa, zrób coś w tle.")
    sprawdz(m.wyniki[0][1] and czego in m.wyniki[0][2] and not PROSBY, f"bez „{czego}” od razu mówi, czego brakuje", m.wyniki)

for t, skrotem in (("otwórz ustawienia systemowe w tle", False), ("otwórz ustawienia systemowe", True), ("w tle otwórz notatki", False), ("odpal mi na boku Safari", False)):
    sprawdz((sowa2.skroty.rozpoznaj(t) is not None) is skrotem, f"„{t}” {'idzie skrótem' if skrotem else 'rozumie model, a nie skrót'}")
s.dosw = N(odruch=lambda t: N(doslowny=True, zamyka=False))
sprawdz(s.odruch_na("dopisz mleko do listy", "", True) is not None and s.odruch_na("dopisz w tle mleko do listy", "", True) is None, "znana droga nie rusza u użytkownika, gdy mówi „w tle”")
s.dosw = None
odp["odloz"] = lambda d: [okno()]
sowa2.okna_mod.czekaj = lambda *a: True
sowa2.skroty.znajdz_aplikacje = lambda n: ("Notatki", "/System/Applications/Notes.app") if n.lower() == "notatki" else None
for zdanie, reka in (("Sowa, otwórz notatki.", "skrót"), ("Sowa, daj mi tu na wierzch te notatki z wczoraj.", "open")):   # skrót bez modelu i narzędzie modelu
    s.moj_ekran.zajety = True
    nowy([[("narz", "otworz_aplikacje", {"nazwa": "Notatki"})], [("tekst", "Otworzyłam Notatki.")]])
    powiedz(zdanie)
    sprawdz([d["co"] for d in PROSBY] == ["odloz"] and RUCHY == [reka] and not s.moj_ekran.zajety, f"zanim pokaże program u użytkownika, oddaje jego okna ({reka})", (PROSBY, RUCHY))
nowy([[("narz", "otworz_aplikacje", {"nazwa": "Notatki"})], [("tekst", "Otworzyłam Notatki.")]])
powiedz("Sowa, daj mi tu na wierzch te notatki z wczoraj.")
sprawdz(not PROSBY, "a gdy nic tam nie stoi, o nic nie prosi", PROSBY)
odp["zobacz"] = lambda d: [okno()]
for co, stoi in (("lista", False), ("zobacz", True)):   # samo obejrzenie okna z Docka też przenosi je na jej ekran
    s.moj_ekran.zajety, odp[co] = False, lambda d: [okno()]
    nowy([[moj(co=co, okno=7)], [("tekst", "Są tam zakupy.")]])
    powiedz("Sowa, sprawdź w tle, co jest w notatkach.")
    sprawdz(s.moj_ekran.zajety is stoi, f"po „{co}” {'pamięta, że okno stoi u niej' if stoi else 'nie ma czego oddawać'}", s.moj_ekran.zajety)

print("\n" + ("WSZYSTKO DOBRZE" if not BLEDY else f"BŁĘDY: {len(BLEDY)}"))
sys.exit(bool(BLEDY))
