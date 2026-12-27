"""Próby całej ścieżki bez mikrofonu, modelu, prawdziwych okien i klawiatury."""
import atrapa
import time
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image

import hamulec
import skroty
import sowa2
import zwinnosc as zw

BLEDY = []


def sprawdz(ok, opis):
    print(("PASS " if ok else "FAIL ") + opis)
    if not ok:
        BLEDY.append(opis)


def program(pid=15, pakiet="com.apple.Safari"):
    return SimpleNamespace(bundleIdentifier=lambda: pakiet, processIdentifier=lambda: pid, localizedName=lambda: "Safari")


skroty._APLIKACJE = {skroty._norm(n): f"/Applications/{n}.app" for n in ("Safari", "Spotify", "Przekrój", "Mail", "Notes")}
skroty._SPIS_OD = time.monotonic()
s = atrapa.zbuduj()
s.aktualny_program = program
for zdanie, co in [
    ("Otwórz nową kartę", "cmd+t"), ("Następna karta", "ctrl+tab"), ("Przejdź do poprzedniej karty", "ctrl+shift+tab"),
    ("Wróć do poprzedniej strony", "cmd+["), ("Strona do przodu", "cmd+]"), ("Zaznacz pasek adresu", "cmd+l"),
    ("Otwórz wyszukiwanie na stronie", "cmd+f"), ("Znajdź na stronie Kraków", "cmd+f"),
    ("Następne wystąpienie", "cmd+g"), ("Poprzedni wynik na stronie", "cmd+shift+g"),
    ("Powiększ stronę", "cmd+="), ("Pomniejsz stronę", "cmd+-"), ("Przywróć skalę strony", "cmd+0"),
    ("Przewiń na samą górę", "home"), ("Przewiń na sam dół", "end"),
    ("Na jednej połowie Safari, a na drugiej połowie Spotify", "okna"), ("Safari po lewej i Spotify po prawej", "okna"),
    ("I weź na full screen Safari", "okna"), ("Wyjdź z pełnego ekranu w Safari", "okna"),
    ("Powiększ okno Safari", "okna"), ("Ustaw Safari na prawej połowie ekranu", "okna"),
]:
    plan = s.plan_lokalny(zdanie) or {}
    sprawdz(plan.get("klawisz", plan.get("akcja")) == co, zdanie)

for tekst in ["Nie otwieraj nowej karty", "Nowa karta i wyślij", "Stara karta", "Zamknij kartę", "Czy otworzyć nową kartę?",
              "Safari po lewej i Safari po prawej", "Safari po lewej i Zmyślony po prawej", "Znajdź na stronie Wawel i kliknij",
              "Znajdź na stronie Wawel w tle", "Otwórz nową kartę w tle", "Kliknij tutaj", "Przewiń do faktury"]:
    sprawdz(s.plan_lokalny(tekst) is None, "model decyduje, " + tekst)
for tekst in ["Nie otwieraj Safari", "Proszę, nie odpalaj Spotify", "W Safari widziałem wczoraj fajny film, wiesz ten o kosmosie"]:
    sprawdz(zw.bez_dzialania(tekst) and s.wykonaj_zadanie(tekst, time.time()) is None, "bez działania, " + tekst)
for tekst in ["Nie otwieraj Safari, tylko włącz Spotify", "Widziałem film, znajdź go", "Wczoraj widziałem film, pamiętasz?", "Nie, jednak Kraków"]:
    sprawdz(not zw.bez_dzialania(tekst), "ważna wypowiedź, " + tekst)
sprawdz(not s.mozg.wyslane, "rozmowa obok nie trafia do silnika")
sprawdz(skroty.rozpoznaj("I odpal jeszcze raz aplikację Przekrój")["akcja"] == "otworz", "powtórka otwarcia")
sprawdz(skroty.rozpoznaj("Nie, odpal aplikację Przekrój") is None, "brak skrótu przy poprawce")
for tekst in ["Stop!", "Sowa, stop.", "Przestań to robić.", "Nie, stop, już wystarczy.", "Stop, nie rób tego"]:
    sprawdz(zw.ODWOLANIE.fullmatch(tekst), tekst)
sprawdz(zw.DOSLOWNIE.fullmatch("Wpisz słowo stop") and not zw.ODWOLANIE.fullmatch("wpisz stop"), "dyktowany stop")

a = np.zeros((104, 160), dtype=np.int16)
b = a.copy()
b[45:55, 75:85] = 50
film = b.copy()
film[:25, :] = 64
cel = (.5, .5)
sprawdz(zw.szybki_skutek(a, film, b, cel, .16), "film obok nie opóźnia oceny")
sprawdz(not zw.szybki_skutek(b, film, b, cel, .16), "film nie potwierdza kliknięcia")
sprawdz(not zw.szybki_skutek(a, b, a, cel, .16), "cel wciąż w ruchu")
p = zw.Postep()
sprawdz(not p.wynik(cel, b, b) and p.wynik(cel, b, film), "dwa chybienia przy tym samym celu")
p.odswiez(b, film)
sprawdz(p.ile == 2, "sam zrzut nie wystarcza do ponowienia")
p.odswiez(film, a)
sprawdz(p.ile == 0, "odsłonięty cel odblokowany")
obraz = Image.new("RGB", (800, 600))
zmiana = obraz.copy()
zmiana.paste("white", (200, 300, 240, 324))
sprawdz(zw.zmieniony_obszar(obraz, zmiana) == (136, 252, 304, 372), "wycinek ma margines i prawidłowy początek")
sprawdz(not zw.zmieniony_obszar(obraz, Image.new("RGB", obraz.size, "white")), "zmiana całego obrazu")
sprawdz(not zw.zmieniony_obszar(obraz, obraz), "brak różnicy")

pole = dict(nazwa="Szukaj", rola="AXTextField", aplikacja="Safari")
ruchy = []
for pola, anuluj, ile in [([pole], False, 1), ([pole, pole], False, 0), ([pole], True, 0), ([dict(pole, rola="AXButton")], False, 0)]:
    ruchy.clear()
    zw.przygotuj_pole("Safari", "plik", program, lambda *x: True, lambda **k: pola, lambda: anuluj,
                     lambda e, pid, stop: ruchy.append((e, pid)))
    sprawdz(len(ruchy) == ile, f"wstępny fokus, pól {len(pola)}, anulowano {anuluj}, ruchów {ile}")
plan = s.plan_lokalny("Znajdź na stronie Kraków")
ruchy.clear()
sprawdz(not zw.przegladarka(plan, lambda: program(99), ruchy.extend, lambda: None, lambda: a) and not ruchy, "przełączenie programu blokuje wpisanie")
sprawdz(zw.przegladarka(plan, program, ruchy.extend, lambda: None, lambda: a,
                        lambda pid, k, f, sprawdz: f == "Kraków" and pid == 15) and ruchy == ["cmd+f"], "polskie znaki i brak Enter")
s.aktualny_program = lambda: program(16, "com.apple.Terminal")
sprawdz(s.plan_lokalny("Nowa karta") is None, "nie wysyła klawiszy do terminala")
s.aktualny_program = program
plan = s.plan_lokalny("Nowa karta")
klatki = iter([a, film])
sprawdz(zw.przegladarka(plan, program, ruchy.extend, lambda: None, lambda: next(klatki)), "zmiana na pasku kart")
sprawdz(not zw.przegladarka(plan, program, ruchy.extend, lambda: None, lambda: a) and "uwaga" in plan, "brak efektu trafia do modelu")
okna = iter([1, 2])
ruchy.clear()
sprawdz(not zw.przegladarka(plan, program, ruchy.extend, lambda: None, lambda: a,
                            okno=lambda pid: next(okna)) and not ruchy, "przełączenie okna tej samej aplikacji")
with patch.object(skroty.media, "gra", lambda p: True), patch.object(skroty.media, "pakiet", lambda p: "com.spotify.client"):
    muzyka = skroty.rozpoznaj("Następny utwór w Spotify")
    sprawdz(muzyka and muzyka["program"] == "com.spotify.client" and muzyka["co"] == "następny", "utwór we wskazanym odtwarzaczu")
with patch.object(skroty.media, "system", SimpleNamespace(gra=lambda: {1: "obcy"}, polecenie=ruchy.append)):
    try:
        skroty.media.zrob("odtwarzanie", "następny", "com.spotify.client")
    except skroty.media.NieWyszlo:
        pass
    sprawdz(not ruchy, "zmiana odtwarzacza nie zmienia utworu w innym programie")
n, pakiet, zdanie = zw.Nawyki(), "com.apple.Safari", "daj mi swieza karte"
for _ in range(4):
    n.wynik(pakiet, zdanie, ["cmd+t"], True)
sprawdz(not n.plan(pakiet, zdanie), "cztery powodzenia nie wystarczą")
n.wynik(pakiet, zdanie, ["cmd+t"], True)
sprawdz(n.plan(pakiet, zdanie)["klawisz"] == "cmd+t" and not n.plan("com.google.Chrome", zdanie), "pięć zgodnych prób tylko w tej aplikacji")
n.wynik(pakiet, zdanie, [], False)
sprawdz(not n.plan(pakiet, zdanie), "porażka cofa skrót")
for _ in range(6):
    n.wynik(pakiet, "wyslij strone", ["return"], True)
sprawdz(not n.liczniki, "żadnego uczonego wysyłania")
pam = zw.Przestrzen()
pam.zapamietaj(zw.Obiekt(21, "Safari", "karta", "Trasa", (100, 220, 520, 730)))
pam.zapamietaj(zw.Obiekt(21, "Safari", "przycisk", "Widok", (100, 120, 40, 30)))
k = pam.kontekst("Wracamy do poprzedniej karty")
sprawdz("Trasa" in k and "Widok" in k and "520" not in k and not pam.kontekst("Otwórz notatnik"), "pamięta obiekty bez starych współrzędnych")
sprawdz("(12, 24)" in zw.wskazanie("Właśnie to", (6, 12), lambda x,y: (2*x, 2*y, 2), lambda *p: "Mapa"), "wskazanie na ekranie Retina")
z = s.wykonaj_zadanie("Nowa karta", time.time())
sprawdz(z and z.gotowe.wait(2) and z.akcje and not s.mozg.wyslane and not s.zadanie, "skrót od polecenia do zakończenia bez modelu")

s.mozg.scenariusz = [[[("narz", "wait", {"duration": .03})]], [[("tekst", "Już.")]]]
z = s.wykonaj_zadanie("Poczekaj chwilę", time.time())
sprawdz(z and z.gotowe.wait(3) and any(t == "wait" and "<obraz>" in wynik for t, _, wynik in s.mozg.wyniki), "świeży zrzut po odczekaniu")
atrapa.czekaj(lambda: s.zadanie is None)
s.mozg.scenariusz = [[[("narz", "key", {"text": "cmd+f"}), ("pauza", .18), ("narz", "type", {"text": "Radom"})]],
                      [[("tekst", "Kraków.")]]]
z = s.wykonaj_zadanie("Znajdź Radom", time.time())
sprawdz(atrapa.czekaj(lambda: z.pierwsza_akcja is not None, 2), "pierwszy krok ruszył")
t0 = time.perf_counter()
nowe = s.wykonaj_zadanie("Nie, jednak Kraków", time.time())
czas = (time.perf_counter() - t0)*1000
sprawdz(z.stop.is_set() or z.korekta, "hamulec po poprawce")
print(f"Czas przekazania poprawki do hamulca {czas:.2f} ms")
sprawdz(nowe and nowe.gotowe.wait(3) and z.gotowe.wait(3) and "Radom" not in str(z.akcje), "nie wpisuje Radomia po zmianie na Kraków")
sprawdz("Kraków" in str(s.mozg.wyslane) + str(s.mozg.wyniki), "model dostał poprawkę")
sprawdz(not atrapa.RUCHY, "symulacja nie uruchamia rąk")

z = sowa2.Zadanie("pisz", time.time())
pulpit = sowa2.Pulpit(s, z, confirm=lambda *args: True)
pulpit.pilnuj_klawiatury = lambda: None
pulpit.wycinek = (0, 0, 10, 10)
try:
    pulpit._pt([5, 5])
    sprawdz(False, "brak ruchu bez pełnego obrazu")
except sowa2.ToolError:
    sprawdz(True, "brak ruchu bez pełnego obrazu")
pulpit.wycinek = None
def zatrzymaj():
    z.stop.set()
    return None

with patch.object(s.arg, "na_sucho", False), patch.object(sowa2.dostepnosc, "fokus", zatrzymaj):
    try:
        pulpit.type(None, SimpleNamespace(text="Stare polecenie"))
    except sowa2.Przerwane:
        pass
    sprawdz(z.stop.is_set() and not atrapa.RUCHY, "stop podczas sprawdzania fokusu blokuje pisanie i wklejanie")
try:
    with hamulec.pilnuj(pulpit._sprawdz):
        atrapa.RUCHY.append("nie wolno")
except sowa2.Przerwane:
    pass
hamulec.sprawdz()
sprawdz(not atrapa.RUCHY, "hamulec obowiązuje w kontekście pojedynczego ruchu")
z = sowa2.Zadanie("Nowa karta", time.time())
z.lokalny = s.plan_lokalny(z.polecenie)
przejete = []
def bez_skutku(plan, *args, **kwargs):
    plan["uwaga"] = "Próba wysłana, sprawdź wynik."
    return False

s.zadanie = z
with ExitStack() as stos:
    if hasattr(sowa2, "przod_mod"):
        stos.enter_context(patch.object(sowa2.przod_mod, "przedni_pid", lambda: 15))
    with patch.object(s.arg, "na_sucho", False), patch.object(zw, "przegladarka", bez_skutku), \
     patch.object(s, "pracuj_abonament", przejete.append):
        s.pracuj_lokalnie(z)
sprawdz(przejete == [z] and not z.lokalny and "Sprawdź efekt" in z.po_skrocie and not z.akcje,
        "przejęcie przez model bez potwierdzania niewykonanego kroku")
s.zadanie = None

if hasattr(s, "ustaw_okna"):
    cofnij = []
    plan = s.plan_lokalny("Safari po lewej i Spotify po prawej")["plan"]
    with patch.object(sowa2.okna_mod, "zapamietaj", lambda plan: ["wcześniej"]), \
         patch.object(sowa2.okna_mod, "uloz", lambda plan: [True, True]), \
         patch.object(sowa2.okna_mod, "przywroc", lambda przed: przed), \
         patch.object(s.dziupla, "cofnij", lambda tekst, fn, **kw: cofnij.append(fn)):
        sprawdz(s.ustaw_okna(plan) == [True, True] and len(cofnij) == 1 and cofnij[0]() == ["wcześniej"],
                "układ okien ze skrótu można cofnąć")
    with patch.object(type(s.dziupla.u), "ostroznosc", sowa2.ustawienia_mod.KAZDY_KROK):
        s.mozg.scenariusz = [[[("tekst", "Pytam o krok.")]]]
        z = s.wykonaj_zadanie("Nowa karta", time.time())
        sprawdz(z and z.gotowe.wait(2) and not z.lokalny and not z.akcje, "skrót nie omija trybu pytania o każdy krok")
print("BŁĘDY", BLEDY)
raise SystemExit(bool(BLEDY))
