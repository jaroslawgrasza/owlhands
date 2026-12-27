"""Okna, których użytkownik nie widzi: Sowa bierze je na swój ekran i oddaje tak, jak były. Atrapa systemu: nic nie dotyka Maca."""
import contextlib
import sys
import time
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, str(Path(__file__).parent.parent))
import aplikacje as ap  # noqa: E402
import tlo  # noqa: E402

BLEDY = 0
U_NIEGO, U_SOWY = (100.0, 80.0, 900.0, 600.0), (1728, 1117, 1440, 900)


def sprawdz(co, warunek, szczegoly=""):
    global BLEDY
    print("PASS" if warunek else "FAIL", co, "" if warunek else szczegoly)
    BLEDY += not warunek


class Mac:
    """Jeden program z oknami. Zapisuje każdą chwilę, w której jego okno było na ekranie użytkownika albo przez niego leciało."""

    def __init__(self, okna, ukryty=False, przedni=1, dziala=True):
        self.okna = {w: {"ramka": U_NIEGO, "dok": False, "zamkniete": False} | o for w, o in okna.items()}
        self.ukryty, self.przedni, self.dziala, self.mignelo, self.otwarcia = ukryty, przedni, dziala, [], 0
        self.bez_okien, self.polecenia = [], []

    def widac(self, w):
        o = self.okna[w]
        return self.dziala and not self.ukryty and not o["dok"] and not o["zamkniete"]

    def u_niego(self, w):
        return self.widac(w) and self.okna[w]["ramka"][0] < U_SOWY[0]

    def zmien(self, w=None, **co):
        """Jedna zmiana. Wyjście z Docka i schowanie w nim widocznego okna to lot przez ekran użytkownika."""
        lot = w is not None and "dok" in co and co["dok"] != self.okna[w]["dok"] and not self.ukryty
        if w is None:
            self.ukryty = co["ukryty"]
        else:
            self.okna[w].update(co)
        self.mignelo += [x for x in self.okna if self.u_niego(x) or lot and x == w]

    def open(self, polecenie, **_):   # „open” pokazuje okno zamknięte, a nowy program swoje pierwsze
        self.otwarcia += 1
        self.polecenia.append(polecenie)
        self.dziala = True
        for w, o in self.okna.items():
            if o["zamkniete"]:
                o["zamkniete"] = False
        self.ukryty = False


def podstaw(m: Mac):
    def ramka(w, r):
        if w in m.okna:
            m.zmien(w, ramka=tuple(r))
        return True
    tlo.przedni_pid = lambda: m.przedni
    tlo.okna = lambda pid=None: [{"wid": w, "pid": 50, "aplikacja": "Notes", "tytul": f"okno {w}", "ramka": o["ramka"], "widoczne": m.widac(w)} for w, o in m.okna.items()] if m.dziala else []
    tlo.okna_ax = lambda pid: {w: w for w, o in m.okna.items() if not o["zamkniete"]} if m.dziala else {}
    tlo.okno_ax = lambda pid, w: tlo.okna_ax(pid).get(w)
    tlo.ramka_okna = lambda w: m.okna[w]["ramka"]
    tlo.pulpit_okna = lambda w: 1
    tlo.na_widoku = lambda pid: {w for w in m.okna if m.widac(w)}
    tlo.ukryty, tlo.w_docku = lambda pid: m.ukryty, lambda pid, w: m.okna[w]["dok"]
    tlo.ukryj, tlo.odkryj = lambda pid: m.zmien(ukryty=True) or True, lambda pid: m.zmien(ukryty=False)
    tlo.do_docka, tlo.z_docka = lambda pid, w: m.zmien(w, dok=True) or True, lambda pid, w: m.zmien(w, dok=False)
    tlo.przestaw = lambda el, x, y: ramka(el, (x, y, *m.okna[el]["ramka"][2:]))
    tlo.postaw = lambda pid, w, x, y, *_: ramka(w, (x, y, *m.okna[w]["ramka"][2:]))
    tlo.ustaw_ramke = lambda el, r: ramka(el, r)
    tlo.program, tlo.numer_okna = lambda pid: "program", lambda el: el
    tlo._atrybut = lambda el, co: (list(tlo.okna_ax(50)) if co == "AXWindows" else m.ukryty if co == "AXHidden" else next(iter(tlo.okna_ax(50)), None)) if el == "program" else \
        m.okna[el]["dok"] if co == "AXMinimized" else None
    tlo.okno_z_klawiatura, tlo.oddaj_klawiature, tlo.uspij, tlo.na_wierzch = lambda pid: None, lambda *_: True, lambda *_: None, lambda *_: None
    tlo.chromium_w = lambda s: False
    tlo.PilnujOkien = lambda poza=(): contextlib.nullcontext(N(poczekaj=lambda: None))
    tlo.StrazKursora = lambda: N(zakoncz=lambda: None, porwania=0)
    ap._ekran = N(numer=0)
    ap._ekran.wlacz, ap._ekran.wylacz = lambda: setattr(ap._ekran, "numer", 5) or U_SOWY, lambda: setattr(ap._ekran, "numer", 0)
    ap._zajete.clear(), ap._na_ekranie.clear()
    ap.skroty = N(znajdz_aplikacje=lambda n: ("Notes", "/A/Notes.app"), ta_sama=lambda *_: True)
    ap.subprocess, ap.paczka = N(run=m.open), lambda pid: ""
    ap.przegladarki, ap.zamknieta, ap.od_ruchu = lambda: set(), lambda n, *_: "", lambda: 99.0
    kroki = []
    w = ap.Warsztat(kroki.append)
    w._straz = lambda *_: contextlib.nullcontext()
    w._kopie = lambda s: [N(processIdentifier=lambda p=p: p) for p in ([50] if m.dziala else []) + m.bez_okien]
    ap.przod = N(bez_okna=lambda pid: pid in m.bez_okien)
    return w, kroki


def praca(m, nazwa, wid=1):
    """Otwiera, sprawdza, gdzie stoi okno, i odkłada."""
    przed = {w: (o["ramka"], o["dok"]) for w, o in m.okna.items()}, m.ukryty
    w, _ = podstaw(m)
    o = w.otworz("Notatki")
    sprawdz(f"{nazwa}: okno do pracy stoi na ekranie Sowy", o.wid == wid and m.widac(wid) and not m.u_niego(wid), m.okna)
    w.odloz()
    return w, przed


for nazwa, m in (("okno z Docka", Mac({1: {"dok": True}})), ("program ukryty", Mac({1: {}}, ukryty=True)), ("ukryty z dwoma oknami", Mac({1: {}, 2: {"ramka": (300.0, 200.0, 500.0, 400.0)}}, ukryty=True)),
                 ("dwa okna w Docku", Mac({1: {"dok": True}, 2: {"dok": True}}))):
    w, (okna, ukryty) = praca(m, nazwa)
    sprawdz(f"{nazwa}: nic nie mignęło u użytkownika", not m.mignelo, m.mignelo)
    sprawdz(f"{nazwa}: po pracy wszystko jest tak, jak było", ({w_: (o["ramka"], o["dok"]) for w_, o in m.okna.items()}, m.ukryty) == (okna, ukryty), (m.okna, m.ukryty))
    sprawdz(f"{nazwa}: programu nikt nie prosił o pokazanie okna", m.otwarcia == 0)

m = Mac({1: {"zamkniete": True}})
w, _ = praca(m, "zamknięte okno")
sprawdz("zamknięte okno: po pracy nie widać go, ma dawną ramkę", not m.u_niego(1) and m.okna[1]["ramka"] == U_NIEGO, m.okna)

m = Mac({1: {}})
w, _ = podstaw(m)
o = w.otworz("Notatki")
sprawdz("okno, na które użytkownik patrzy, zostaje na miejscu", m.u_niego(o.wid) and m.okna[1]["ramka"] == U_NIEGO and not w.pozyczone)
w.odloz()
sprawdz("i nie ląduje po pracy w Docku", not m.okna[1]["dok"])

# --- program uruchomiony przez Sowę, który nie słucha prośby o start w ukryciu ---
m = Mac({1: {"zamkniete": True}}, dziala=False)
w, _ = podstaw(m)
o = w.otworz("Blender")
sprawdz("nowy program: okno od razu u Sowy", not m.u_niego(1) and 1 in w.moje and 50 in w.uruchomione, m.okna)
m.mignelo.clear()
w.odloz()
sprawdz("nowy program: do Docka bez lotu przez ekran użytkownika", m.okna[1]["dok"] and not m.ukryty and not m.mignelo, (m.okna, m.mignelo))
m.mignelo.clear()
w.okno(1)
sprawdz("dopytanie po czasie: własne okno wraca na ekran Sowy", 1 in w.moje and not m.okna[1]["dok"] and not m.u_niego(1) and not m.mignelo, (m.okna, m.mignelo))
w.odloz()

# --- obok działa kopia bez okien (Chrome innej sesji) ---
m = Mac({1: {"zamkniete": True}}, dziala=False)
m.bez_okien = [77]
w, _ = podstaw(m)
o = w.otworz("Notatki")
sprawdz("kopia bez okien nie jest brana za program", o.pid == 50 and w.uruchomione == {50} and "-n" in m.polecenia[0], m.polecenia)
w.odloz()

# --- pożyczone, oddane i znów potrzebne ---
m = Mac({1: {"dok": True}})
w, _ = praca(m, "pożyczone")
w.okno(1)
sprawdz("dopytanie po czasie: pożyczone okno wraca na ekran Sowy", not m.okna[1]["dok"] and not m.u_niego(1) and 1 not in w.moje, m.okna)
w.odloz()
sprawdz("i drugi raz wraca do użytkownika na miejsce", m.okna[1]["dok"] and m.okna[1]["ramka"] == U_NIEGO and not m.mignelo, (m.okna, m.mignelo))
m.zmien(1, dok=False)   # użytkownik sam je wyjął
w.okno(1)
sprawdz("wyjętego przez użytkownika Sowa nie zabiera", m.u_niego(1) and m.okna[1]["ramka"] == U_NIEGO)
w.odloz()

# --- użytkownik sam przychodzi po okno w trakcie pracy ---
m = Mac({1: {"dok": True}})
w, kroki = podstaw(m)
w.otworz("Notatki")
m.przedni = 50
time.sleep(0.6)
sprawdz("użytkownik przeszedł do programu: okno jest u niego na dawnym miejscu", m.u_niego(1) and m.okna[1]["ramka"] == U_NIEGO and "Oddaję Ci okno" in kroki, (m.okna, kroki))
w.odloz()
sprawdz("i po pracy Sowa już go nie chowa", m.u_niego(1), m.okna)

# --- zamknięte okno zostaje jeszcze na liście systemu, choć program już o nim nie wie ---
m = Mac({1: {"zamkniete": True}}, dziala=False)
w, _ = podstaw(m)
stary_atrybut, konczone = tlo._atrybut, []
tlo._atrybut = lambda e, co: ("guzik", e) if co == "AXCloseButton" else stary_atrybut(e, co)
tlo.nacisnij = lambda g, *a: m.zmien(g[1], zamkniete=True) or True
ap.AppKit = N(NSRunningApplication=N(runningApplicationWithProcessIdentifier_=lambda pid: N(terminate=lambda: konczone.append(pid))))
o, t = w.otworz("Notatki"), time.time()
sprawdz("zamknięte okno: mówi to od razu, a program, który sama włączyła, nie zostaje w Docku", (w.zamknij(o.wid), konczone, time.time() - t < 1) == ("Okno zamknięte.", [50], True), (konczone, time.time() - t))
w.odloz()
m = Mac({1: {"dok": True}})
w, _ = podstaw(m)
tlo._atrybut = lambda e, co: ("guzik", e) if co == "AXCloseButton" else stary_atrybut(e, co)
tlo.nacisnij = lambda g, *a: True   # pyta o zapisanie, okno stoi
o = w.otworz("Notatki")
sprawdz("okno, które o coś pyta, dalej jest", w.zamknij(o.wid).startswith("Okno dalej jest"))
w.odloz()
m = Mac({1: {"zamkniete": True}}, dziala=False)
w, _ = podstaw(m)
o = w.otworz("Notatki")
tlo._atrybut = lambda e, co: ("guzik", e) if co == "AXCloseButton" else None   # program zajęty: o oknach nie mówi nic
tlo.okno_ax, konczone[:] = (lambda pid, wid: wid if not m.okna[wid].get("nacisniete") else None), []
tlo.nacisnij = lambda g, *a: m.okna[g[1]].update(nacisniete=True) or True
sprawdz("program, który nie odpowiada, to nie dowód, że okno zniknęło: nie jest kończony", (w.zamknij(o.wid).startswith("Okno dalej jest"), konczone) == (True, []), konczone)
m = Mac({1: {"zamkniete": True}, 2: {"zamkniete": True}}, dziala=False)   # drugie okno użytkownik otworzył w tym programie sam, na innym pulpicie
w, _ = podstaw(m)
o = w.otworz("Notatki")
m.okna[2]["zamkniete"] = False
stary_okno_ax = tlo.okno_ax
tlo.okno_ax = lambda pid, wid: None if wid == 2 else stary_okno_ax(pid, wid)   # program o nim nie mówi, a szukanie po numerach nie zdążyło
tlo.okna_ax = lambda pid: {x: x for x, k in m.okna.items() if not k["zamkniete"] and x != 2}
tlo._atrybut, konczone[:] = (lambda e, co: ("guzik", e) if co == "AXCloseButton" else list(tlo.okna_ax(50)) if co == "AXWindows" and e == "program" else None), []
tlo.nacisnij = lambda g, *a: m.zmien(g[1], zamkniete=True) or True
sprawdz("okno użytkownika na innym pulpicie: swoje zamyka, a program zostaje", (w.zamknij(o.wid), konczone) == ("Okno zamknięte.", []), konczone)

# --- skrót z menu powtórzony kilka razy ---
import contextlib  # noqa: E402
cofniec, pytan = [], []
tlo.oddaj_klawiature, tlo.fokus, tlo.pozycja_skrotu, tlo._czynne = lambda *_: True, lambda pid: None, lambda *_: "Cofnij", lambda *_: True
w._klawiatura, w._zgoda = lambda o: contextlib.nullcontext(), lambda *a: pytan.append(1)
klaw = lambda tekst="cmd+z", zgoda="": w._zrob(ap.Okno(7, 50, "Notes", "x"), "klawisze", {"co": "klawisze", "tekst": tekst, "ile": 5}, None, None, zgoda)  # noqa: E731
tlo.nacisnij = lambda *a: cofniec.append(1) or True
sprawdz("cmd+z pięć razy cofa pięć razy", (klaw(), len(cofniec)) == ("skrót wybrany z menu 5 razy", 5), len(cofniec))
cofniec.clear()
tlo.nacisnij = lambda *a: len(cofniec) < 3 and (cofniec.append(1) or True)
sprawdz("a gdy po trzech nie ma już czego cofać, mówi, ile się udało", (klaw(), len(cofniec)) == ("skrót wybrany z menu 3 razy z 5, dalej nie: program go nie przyjął", 3), len(cofniec))

cofniec.clear(), pytan.clear()
tlo.nacisnij = lambda *a: cofniec.append(1) or True
sprawdz("na co trzeba było zgody, robi się raz, a nie pięć", (klaw("cmd+w", "Pozwolić agentowi zamknąć okno?"), len(cofniec)) == ("skrót wybrany z menu 1 razy z 5, dalej nie: na każdy następny raz trzeba osobnej zgody", 1), len(cofniec))
sprawdz("i po zrobionym kroku nikt już o tę zgodę nie pyta: drugie „tak” zrobiłoby go jeszcze raz", len(pytan) == 1, len(pytan))
cofniec.clear(), pytan.clear()
tlo._czynne = lambda *_: len(cofniec) < 2
sprawdz("gdy w trakcie wyskoczy inne okno, następne powtórzenia już nie idą", (klaw(), len(cofniec)) == ("skrót wybrany z menu 2 razy z 5, dalej nie: okno się zmieniło", 2), len(cofniec))


def odmowa(*a):
    pytan.append(1)
    if len(pytan) > 2:
        raise ap.TrzebaZgody("Pozwolić?")


cofniec.clear(), pytan.clear()
tlo._czynne, w._zgoda = lambda *_: True, odmowa
sprawdz("trzecie powtórzenie wymaga zgody: dwa pierwsze zostają policzone, a nie do powtórki", (klaw(), len(cofniec)) == ("skrót wybrany z menu 2 razy z 5, dalej nie: na następny raz trzeba zgody", 2), len(cofniec))
cofniec.clear()
tlo._czynne, w._zgoda = lambda *_: False, lambda *a: None
try:
    klaw()
    sprawdz("klawisze trafiłyby do innego okna: nic nie naciska", False)
except ap.ZlyKrok:
    sprawdz("klawisze trafiłyby do innego okna: nic nie naciska", not cofniec, cofniec)
klawisze = []
tlo.pozycja_skrotu, tlo._czynne, tlo.klawisze = lambda *_: None, lambda *_: True, lambda pid, tekst: klawisze.append(tekst)
sprawdz("tak samo zwykłe klawisze: strzałka pięć razy, a kasowanie za zgodą raz", (klaw("down"), len(klawisze), klaw("delete", "Pozwolić agentowi usunąć zaznaczoną rzecz?").split(",")[0], len(klawisze)) ==
        ("naciśnięte 5 razy", 5, "naciśnięte 1 razy z 5", 6), klawisze)

# --- porwany kursor ---
import importlib  # noqa: E402
tlo = importlib.reload(tlo)
s = N(kursor=(500.0, 400.0), ustawiony=[])
tlo.kursor, tlo.na_ekranie_sowy = lambda: s.kursor, lambda x, y: x > U_SOWY[0] and y > U_SOWY[1]


def ustaw(x, y):
    s.kursor = (x, y)
    s.ustawiony.append((x, y))


tlo.ustaw_kursor = ustaw
straz = tlo.StrazKursora(0.002)
time.sleep(0.05)
s.kursor = (520.0, 410.0)   # użytkownik rusza myszą
time.sleep(0.05)
sprawdz("zwykłego ruchu straż nie dotyka", not s.ustawiony and straz.porwania == 0)
s.kursor = (2780.0, 1313.0)   # Blender ściąga ją do siebie
time.sleep(0.05)
sprawdz("porwany kursor wraca tam, gdzie był", s.kursor == (520.0, 410.0) and straz.porwania == 1, (s.kursor, straz.porwania))
straz.koniec.set(), straz.watek.join()
s.kursor = (2780.0, 1313.0)
straz.zakoncz()
sprawdz("także tuż przed zgaszeniem ekranu", s.kursor == (520.0, 410.0))

print("WSZYSTKO DOBRZE" if not BLEDY else f"BŁĘDÓW: {BLEDY}")
sys.exit(BLEDY > 0)
