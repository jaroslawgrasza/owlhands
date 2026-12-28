"""Własna myszka Sowy (myszka.py): którą drogą idzie klik i czy strzałka użytkownika zostaje na miejscu. Okna, zdarzenia i kursor są na niby,
nic nie dotyka Maca. Prawdziwe okno: wlasna-mysz/proby/na_zywo.py i chrome.py."""
import sys
import time
from pathlib import Path

import Quartz

sys.path.insert(0, str(Path(__file__).parent.parent))
import myszka
import rece
import tlo

BLEDY = []
NOTATKI, FINDER, DOCK = 10, 20, 30


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


class Swiat:
    """Jedno okno Notatek od (100, 50), a w nim to, co powie test."""

    def __init__(self, okno=(7, NOTATKI, 0, True), rola="AXButton", pid=NOTATKI, da=(), przod=NOTATKI, dostepne=True, chrome=False, ramka_el=(280, 240, 100, 30)):
        self.kursor, self.slad, self.okno, self.el, self.da, self.przod = (900, 600), [], okno, (rola, pid) if rola else None, da, przod
        self.obraz, self.naciska, self.reka, self.jest_okno = 0, True, None, True
        self.uwagi = []
        tlo.dostepne = lambda: dostepne
        tlo.chromium = lambda pid: chrome
        tlo._pod_punktem, tlo.element_pod = lambda x, y: self.okno, lambda x, y: self.el
        tlo.czyj, tlo._zwykly = lambda el: {el[1]}, lambda pid: pid != DOCK
        tlo.miejsce_elementu = lambda el: ramka_el
        tlo.da_sie, tlo.opisz = lambda el, co: co in self.da, lambda el: ("", el[0], "")
        tlo.przedni_pid, tlo.wyciagnij, tlo.jedno_okno = lambda: self.przod, lambda x, y: True, lambda *a: True
        tlo.ramka_okna, tlo.ustaw_kursor = self.ramka, lambda x, y: setattr(self, "kursor", (round(x), round(y)))
        tlo.klik = lambda pid, wid, x, y, przycisk, ile, flagi, z_przodu: self.slad.append(("okno", x, y, przycisk, ile, z_przodu))
        tlo.najedz = lambda pid, wid, x, y: self.slad.append(("ruch", x, y))
        tlo.kolko = lambda pid, wid, x, y, dy, w_pikselach: self.slad.append(("kółko", x, y, dy))
        tlo.przewin = lambda pid, wid, x, y, kierunek, ile, flagi: self.slad.append(("kółko", x, y, kierunek, ile))
        tlo.przeciagnij = lambda pid, wid, *a, z_przodu: self.slad.append(("suwak", *a[:4]))
        tlo.nacisnij = lambda el, co: self.slad.append(co) or self.naciska
        rece._wyslij = self.hid
        self.m = rece.swoja = myszka.Myszka(lambda x, y, wid: self.obraz, lambda a, b: a != b, self.uwagi.append)

    def ramka(self, wid):
        if not self.jest_okno:
            raise tlo.BrakOkna("nie ma")
        return 100, 50, 800, 600

    def hid(self, z):
        typ = Quartz.CGEventGetType(z)
        if typ == Quartz.kCGEventScrollWheel:
            return self.slad.append(("prawdziwe kółko", self.kursor))
        p = Quartz.CGEventGetLocation(z)
        self.kursor = round(p.x), round(p.y)
        if typ == Quartz.kCGEventLeftMouseDown:
            self.slad.append(("prawdziwy klik", self.kursor))
        elif typ == Quartz.kCGEventLeftMouseUp:
            self.slad.append(("puszczone", self.kursor))
            if self.reka:
                self.kursor = self.kursor[0] + self.reka[0], self.kursor[1] + self.reka[1]

    def wez(self):
        slad, self.slad = self.slad, []
        return slad


rece.pozycja_myszy = lambda: s.kursor
TU = (900, 600)

# ---- zwykłe okno ----
s = Swiat()
rece.klik(300, 250)
sprawdz((s.wez(), s.kursor), ([("okno", 200, 200, "lewy", 1, True)], TU), "klik idzie do okna, a strzałka użytkownika stoi")
s = Swiat(przod=FINDER)
rece.klik(300, 250, prawy=True)
rece.klik(300, 250, ile=2)
sprawdz((s.wez(), s.kursor), ([("okno", 200, 200, "prawy", 1, False), ("okno", 200, 200, "lewy", 2, False)], TU), "prawy i podwójny też, a program z tyłu jest do kliku przygotowany")
s = Swiat(rola=None)
rece.klik(300, 250)
sprawdz((s.wez(), s.kursor), ([("okno", 200, 200, "lewy", 1, True)], TU), "program, który nic o sobie nie mówi (Blender), też dostaje klik do okna")
s = Swiat()
s.jest_okno = False
try:
    rece.klik(300, 250)
    sprawdz("poszedł", "nie", "okno zniknęło")
except rece.Zaslonil:
    sprawdz(s.wez(), [], "okno zniknęło tuż przed klikiem: nic nie klika w to, co pod nim")

# ---- menu, Dock, biurko ----
s = Swiat(okno=(8, NOTATKI, 101, True), rola="AXMenuItem", da=("AXPress",))
rece.klik(300, 250)
sprawdz((s.wez(), s.kursor), (["AXPress"], TU), "pozycja menu jest naciskana bez myszy")
s = Swiat(rola="AXDockItem", pid=DOCK, da=("AXPress", "AXShowMenu"))
rece.klik(300, 250)
rece.klik(300, 250, prawy=True)
sprawdz((s.wez(), s.kursor), (["AXPress", "AXShowMenu"], TU), "ikona w Docku nad oknem: naciśnięta, a klik nie trafia w okno pod nią")
s = Swiat(okno=None, rola="AXImage", pid=FINDER)
rece.klik(300, 250)
sprawdz((s.wez(), s.kursor), ([("prawdziwy klik", (300, 250)), ("puszczone", (300, 250))], TU), "ikona na biurku: pożyczony kursor klika i wraca")
s = Swiat(okno=(8, NOTATKI, 101, True), rola="AXMenuItem", da=("AXPress",))
s.naciska = False
rece.klik(300, 250)
sprawdz((s.wez(), s.kursor), (["AXPress", ("prawdziwy klik", (300, 250)), ("puszczone", (300, 250))], TU), "naciśnięcie się nie udało: kursor klika i wraca")
s = Swiat(okno=(8, NOTATKI, 101, True), rola="AXMenuItem", da=("AXPress",))
rece.klik(300, 250, ile=2)
sprawdz([x[0] for x in s.wez()], ["prawdziwy klik", "puszczone"] * 2, "podwójnego kliku naciśnięciem nie da się udawać")
s = Swiat(dostepne=False)
rece.klik(300, 250)
sprawdz((s.wez(), s.kursor), ([("prawdziwy klik", (300, 250)), ("puszczone", (300, 250))], TU), "system zabrał prywatne funkcje: wszystko idzie kursorem, który wraca")

s = Swiat(rola="AXPopUpButton", da=("AXPress",), chrome=True)
rece.klik(300, 250)
sprawdz((s.wez(), s.kursor), (["AXPress"], TU), "lista rozwijana na stronie w Chromie: naciśnięta, bo po kliku zaraz by się zamknęła")
s = Swiat(rola="AXPopUpButton", da=("AXPress",), chrome=True, ramka_el=(280, 900, 100, 30))
rece.klik(300, 250)
sprawdz([x[0] for x in s.wez()], ["okno"], "lista, która według Chrome'a leży gdzie indziej: klik, a nie naciśnięcie nie tego, co trzeba")
s = Swiat(rola="AXGroup", da=("AXPress",), chrome=True)
rola, tlo.element_pod = [("AXGroup", NOTATKI), ("AXPopUpButton", NOTATKI)], lambda x, y: rola.pop(0) if len(rola) > 1 else rola[0]
rece.klik(300, 250)
sprawdz(s.wez(), ["AXPress"], "Chrome najpierw odpowiada z pamięci, więc liczy się druga odpowiedź")
s = Swiat(rola="AXPopUpButton", da=("AXPress",))
rece.klik(300, 250)
sprawdz([x[0] for x in s.wez()], ["okno"], "w zwykłym programie lista dostaje klik")

# ---- pożyczony kursor ----
s = Swiat(okno=None)
s.reka = (15, -4)
rece.klik(300, 250)
sprawdz(s.kursor, (915, 596), "użytkownik ruszył myszą w trakcie: kursor wraca razem z tym ruchem")
s = Swiat(okno=None)
s.m.pozyczen = 0
wyslij = rece._wyslij
rece._wyslij = lambda z: (wyslij(z), 1 / 0)[0]
try:
    rece.klik(300, 250)
except ZeroDivisionError:
    pass
sprawdz(s.kursor, TU, "awaria w środku kliku też oddaje kursor")
s = Swiat()
rece.przeciagnij(200, 100, 500, 400)
sprawdz((s.wez(), s.kursor), ([("prawdziwy klik", (200, 100)), ("puszczone", (500, 400))], TU), "przeciąganie idzie pożyczonym kursorem, który potem wraca")
s = Swiat(rola="AXSlider")
rece.przeciagnij(200, 100, 500, 100)
sprawdz((s.wez(), s.kursor), ([("suwak", 100, 50, 400, 50)], TU), "a suwak jedzie bez niego")
s = Swiat()
rece.wcisnij_lewy(200, 100)
rece.przesun(300, 100)
trzyma = s.kursor
rece.wcisnij_lewy(300, 100, puszczony=True)
sprawdz((trzyma, s.kursor), ((300, 100), TU), "przycisk trzymany między akcjami: kursor wraca dopiero po puszczeniu")

# ---- klik, który nic nie dał ----
s = Swiat()
rece.klik(300, 250)
rece.klik(302, 251)
sprawdz(([x[0] for x in s.wez()], s.kursor, len(s.uwagi)), (["okno", "prawdziwy klik", "puszczone"], TU, 1), "drugi raz w to samo miejsce, a okno bez zmian: teraz prawdziwym kursorem")
rece.klik(500, 300)
sprawdz([x[0] for x in s.wez()], ["okno"], "jeden taki klik jeszcze o niczym nie świadczy")
rece.klik(500, 300)
rece.klik(600, 300)
sprawdz([x[0] for x in s.wez()], ["prawdziwy klik", "puszczone"] * 2, "po drugim ten program dostaje kursor od razu")
s = Swiat()
for i in range(4):
    rece.klik(300, 250)
    s.obraz += 1
sprawdz([x[0] for x in s.wez()], ["okno"] * 4, "„plus” klikany cztery razy, który za każdym razem działa, idzie bez kursora")
s = Swiat()
s.obraz = None
rece.klik(300, 250)
rece.klik(300, 250)
sprawdz([x[0] for x in s.wez()], ["okno"] * 2, "gdy nie wiadomo, czy coś się zmieniło, kursor zostaje u użytkownika")

# ---- najechanie ----
s = Swiat()
rece.najedz(300, 250)
stoi = s.kursor
rece.klik(310, 280)
sprawdz((stoi, s.kursor, s.wez()), ((300, 250), TU, [("okno", 210, 230, "lewy", 1, True)]), "najechanie pożycza kursor do następnej akcji")
rece.najedz(300, 250)
time.sleep(0.05)
s.kursor = (304, 252)
do = time.time() + 1   # na zajętej maszynie wątek, który pilnuje, budzi się później
while s.kursor == (304, 252) and time.time() < do:
    time.sleep(0.01)
sprawdz(s.kursor, (904, 602), "użytkownik ruszył myszą: ma ją z powrotem od razu, tam, gdzie ją zostawił")
myszka.ODDAJE_PO_S = 0.15
rece.najedz(300, 250)
time.sleep(0.3)
sprawdz(s.kursor, (904, 602), "nikt nic nie robi: kursor wraca sam")
s = Swiat()
rece.najedz(300, 250)
s.m.oddaj()
rece.najedz(400, 250)
time.sleep(0.05)
sprawdz(s.kursor, (400, 250), "pilnujący poprzedniego najechania nie zabiera kursora następnemu")
s.m.oddaj()

# ---- kółko ----
s = Swiat()
rece.przesun(300, 250)
rece.przewin(-240)
rece.przewin_kierunek("up", 3)
sprawdz((s.wez(), s.kursor), ([("ruch", 200, 200), ("kółko", 200, 200, -240), ("kółko", 200, 200, "up", 3)], TU), "kółko kręci tam, gdzie Sowa ma swoją myszkę")
s = Swiat(okno=(8, NOTATKI, 101, True))
rece.przesun(300, 250)
rece.przewin(-240)
sprawdz((s.wez(), s.kursor), ([("prawdziwe kółko", (300, 250))], TU), "a długie menu przewija pożyczonym kursorem nad menu, a nie nad tym, na czym stoi użytkownik")

# ---- czy trzeba czekać, aż użytkownik odłoży mysz ----
s = Swiat()
sprawdz(s.m.bez_kursora(300, 250), True, "do zwykłego kliku nie")
rece.klik(300, 250)
sprawdz((s.m.bez_kursora(300, 250), s.m.bez_kursora(600, 250)), (False, True), "do powtórzonego, który nic nie dał, tak")
sprawdz(Swiat(okno=None, rola=None).m.bez_kursora(300, 250), False, "do biurka tak")

# ---- bez własnej myszki ----
s = Swiat()
rece.swoja = None
rece.klik(300, 250)
sprawdz((s.wez(), s.kursor), ([("prawdziwy klik", (300, 250)), ("puszczone", (300, 250))], (300, 250)), "wyłączona: wszystko jak dawniej")

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
