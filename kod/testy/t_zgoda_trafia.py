"""Zgoda dotyczy tego, o co było pytanie: „tak” nie przechodzi na następne pytanie ani na to, co stanęło w tym miejscu później, a pytanie nie pada, gdy użytkownik już o tym mówił.
Atrapy: bez Maca, bez modelu i bez okien."""
import os
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent.parent))
from atrapa import czekaj, zbuduj  # noqa: E402
import nazwy  # noqa: E402
import po_nazwie  # noqa: E402
import sowa2  # noqa: E402

BLEDY = []
s = zbuduj()
m = s.mozg
POD = [lambda x, y: ""]           # co naprawdę leży pod punktem
PRZOD = [42]                      # który program jest z przodu
sowa2.dostepnosc.nazwa_pod = lambda x, y: POD[0](x, y)
sowa2.przod_mod.przedni_pid = lambda: PRZOD[0]
sowa2.przod_mod.nazwa = lambda pid: "Mail" if pid == 42 else "Blender"


def sprawdz(jest, ma, opis, co=""):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis + (f"   {co}" if jest != ma and co else ""), flush=True)
    if jest != ma:
        BLEDY.append(opis)


def ax(nazwa, x=90, y=90, rola="AXButton"): return {"nazwa": nazwa, "ramka": (x, y, 60, 60), "rola": rola, "aplikacja": "Mail"}
def klik(x=100, y=100, **k): return ("narz", "left_click", {"x": x, "y": y, **k})
def skrot(t): return ("narz", "key", {"text": t})
def zdanie(t, dl=0.0, koniec=None): s.ucho.put(("tekst", t, koniec or time.time(), 0.3, dl))
def bezczynna(): return s.zadanie is None and s.proba is None and s.teksty.empty() and s.ucho.empty() and not m.zamek.locked()
def cisza(ile=6): return czekaj(lambda: bezczynna() and (time.sleep(0.05) or bezczynna()), ile)
def pokazane(t): return [d for n, d in s.ekran if n == t]
def zrobione(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("dziala")]
def pytania(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("pyta")]
def pyta(ile=1, t=4): return czekaj(lambda: len(pokazane("pyta")) >= ile, t)
def wisi(): return s.zadanie is not None and s.zadanie.pytanie is not None
def wyniki(): return " | ".join(str(w[2]) for w in m.wyniki)


def nowy(*tury, lista=(), oceny=None):
    s.ucho.put(("cisza",))
    if s.zadanie is not None:
        s.przerwij(s.zadanie, "nowa próba")
    if s.proba is not None:
        s.porzuc(s.proba)
    czekaj(lambda: s.zadanie is None and s.proba is None and not m.zamek.locked())
    m.scenariusz[:], m.wyslane[:], m.wyniki[:], s.ekran[:] = list(tury), [], [], []
    s.przypisy.clear()
    s.dialog.clear()
    s.ax = (time.time() + 9999, list(lista))
    s.oko.jasnosc, s.po_probie, s.wyslany_ekran, s.zajete_do, s.mowi_do, s.bez_odpowiedzi, s.spokoj_do = 0, False, None, 0, 0, None, 0.0
    s.zamykanie, s.poprzednie = "", None
    s.zgody.wyslac, s.zgody.odp = False, oceny or {}
    POD[0], PRZOD[0] = (lambda x, y: ""), 42


# ---- które „tak” do którego pytania ----
nowy([[klik(100, 100), klik(300, 100)], [("tekst", "Usunęłam oba.")]], lista=[ax("Usuń"), ax("Usuń konto", 290)])
POD[0] = lambda x, y: "Usuń" if x < 200 else "Usuń konto"
zdanie("Usuń oba te pliki.")
pyta(1)
time.sleep(0.6)
zdanie("Tak.")
pyta(2)
zdanie("Tak.", 0.4, s.pytanie_od - 0.05)       # to samo „Tak.” powtórzone, skończone tuż przed pokazaniem drugiego pytania
time.sleep(0.5)
sprawdz((wisi(), zrobione().count("Klikam „Usuń konto”")), (True, 0), "„Tak.” powtórzone tuż przed drugim pytaniem ani go nie zatwierdza, ani nie zdejmuje", (pytania(), zrobione(), wyniki()))
time.sleep(0.6)
zdanie("Tak.")
cisza()
sprawdz(len(pokazane("pyta")), 2, "a „tak” powiedziane do niego działa od razu", (pytania(), wyniki()))

nowy([[klik(100, 100), klik(300, 100)], [("tekst", "Zrobione.")]], lista=[ax("Usuń"), ax("Usuń konto", 290)])
POD[0] = lambda x, y: "Usuń" if x < 200 else "Usuń konto"
zdanie("Zrób porządek w ustawieniach.")
pyta(1)
time.sleep(0.8)
zdanie("Tak.")
pyta(2)
zdanie("Tak.", 0.3, s.pytanie_od + 0.35)       # zaczęte 0,05 s po pokazaniu drugiego pytania: nikt go jeszcze nie przeczytał
time.sleep(0.8)
sprawdz(wisi(), True, "„Tak.” zaczęte w tej samej chwili, w której pokazało się drugie pytanie, jest jeszcze o pierwszym", (pytania(), zrobione()))
zdanie("Tak.", 0.2)
cisza()
sprawdz(sum(t.startswith("Klikam") for t in zrobione()), 2, "a następne „Tak.” zatwierdza drugie", zrobione())

# ---- „Tak, anuluj.” ----
for t, ocena, klikniete in (("Tak, anuluj.", ("tak", ""), 1), ("Anuluj.", None, 0), ("Nie, anuluj.", None, 0), ("Stop.", None, 0)):
    nowy([[klik()], [("tekst", "Anulowałam.")]], lista=[ax("Anuluj rezerwację")], oceny={t: ocena} if ocena else {})
    zdanie("Odwołaj mój hotel w Gdańsku.")
    pyta(1, 2)
    time.sleep(0.5)
    zdanie(t)
    time.sleep(0.2)
    cisza(3)
    sprawdz(sum("Anuluj rezerwację" in x for x in zrobione()), klikniete, f"na „Kliknąć „Anuluj rezerwację”?” „{t}” {'jest zgodą' if klikniete else 'zatrzymuje'}", (pytania(), zrobione(), [n for n, _ in s.ekran][-3:]))

# ---- ekran zmienił się, zanim padło „tak” ----
nowy([[klik()], [("tekst", "OK")]], lista=[ax("Remove")])
POD[0] = lambda x, y: "Remove"
zdanie("Usuń tę kartę.")
pyta(1)
POD[0] = lambda x, y: "Erase All Content and Settings"
time.sleep(0.5)
zdanie("Tak.")
cisza()
sprawdz(("Klikam" in " ".join(zrobione()), "ekran się zmienił" in wyniki()), (False, True), "zgoda na „Remove” nie klika tego, co stanęło w tym miejscu, a model się o tym dowiaduje", (zrobione(), wyniki()))

nowy([[klik()], [("tekst", "OK")]], lista=[ax("Remove")])
POD[0] = lambda x, y: "Remove"
zdanie("Usuń tę kartę.")
pyta(1)
POD[0] = lambda x, y: ""
time.sleep(0.5)
zdanie("Tak.")
cisza()
sprawdz(("Klikam" in " ".join(zrobione()), "ekran się zmienił" in wyniki()), (False, True), "ani w puste miejsce po przycisku, który zniknął", (zrobione(), wyniki()))

for potem, klikniete, opis in (("Erase All Content", 0, "ani w coś, co pojawiło się w miejscu bez nazwy"), ("", 1, "a miejsce, które dalej nie ma nazwy, klika")):
    nowy([[klik()], [("tekst", "OK")]])
    zdanie("Usuń to.")
    pyta(1)
    time.sleep(0.4)
    POD[0] = lambda x, y, n=potem: n
    zdanie("Tak.")
    cisza()
    sprawdz((pytania(), sum("Klikam" in t for t in zrobione())), (["Kliknąć tutaj?"], klikniete), opis, (zrobione(), wyniki()))
for potem, klikniete, opis in (("Remove", 1, "program, który przy pytaniu milczał, a potem podał tę samą nazwę, niczego nie wstrzymuje"), ("Remove All Cards", 0, "ale nazwa tylko podobna już wstrzymuje")):
    nowy([[klik()], [("tekst", "OK")]], lista=[ax("Remove")])
    zdanie("Usuń tę kartę.")
    pyta(1)
    time.sleep(0.4)
    POD[0] = lambda x, y, n=potem: n
    zdanie("Tak.")
    cisza()
    sprawdz(sum("Remove" in t for t in zrobione()), klikniete, opis, (zrobione(), wyniki()))

nowy([[skrot("cmd+q")], [("tekst", "OK")]])
zdanie("Posprzątaj po sobie.")
pyta(1)
PRZOD[0] = 77
time.sleep(0.5)
zdanie("Tak.")
cisza()
sprawdz((any("⌘Q" in t for t in zrobione()), "ekran się zmienił" in wyniki()), (False, True), "zgoda na ⌘Q nie zamyka programu, na który ktoś się w tym czasie przełączył", (zrobione(), wyniki()))

nowy([[klik()], [("tekst", "Usunęłam.")]], lista=[ax("Remove")])
POD[0] = lambda x, y: "Remove"
zdanie("Usuń tę kartę.")
pyta(1)
time.sleep(0.5)
zdanie("Tak.")
cisza()
sprawdz(sum("Remove" in t for t in zrobione()), 1, "gdy nic się nie zmieniło, „tak” klika", (zrobione(), wyniki()))

# ---- lista nazw sprzed chwili ----
nowy([[klik()], [("tekst", "Zrobione.")]], lista=[ax("Play")])
POD[0] = lambda x, y: "Delete account"
zdanie("Zrób porządek w ustawieniach.")
pyta(1, 1)
sprawdz(pytania(), ["Kliknąć „Delete account”?"], "gdy pod kursorem leży coś innego niż na liście, liczy się to groźniejsze", zrobione())
nowy([[klik()], [("tekst", "Zrobione.")]], lista=[ax("Anuluj")])
POD[0] = lambda x, y: "Wyślij"
zdanie("Skasuj szkic do Ani.")
pyta(1, 1)
sprawdz(pytania(), ["Kliknąć „Wyślij”?"], "także gdy lista mówi „Anuluj”, a pod kursorem jest „Wyślij”", zrobione())
nowy([[klik()], [("tekst", "Gra.")]], lista=[ax("Play")])
POD[0] = lambda x, y: "Play"
zdanie("Puść ten film.")
cisza()
sprawdz((pytania(), sum("Play" in t for t in zrobione())), ([], 1), "a zwykły klik dalej nie pyta", zrobione())

# ---- jedna zgoda, jedno usunięcie ----
nowy([[skrot("cmd+backspace"), skrot("down"), skrot("cmd+backspace")], [("tekst", "Zrobione.")]])
zdanie("Usuń ten plik.")
pyta(1)
time.sleep(0.4)
zdanie("Tak.")
sprawdz(pyta(2, 2), True, "zgoda na jedno ⌘⌫ nie usuwa następnych rzeczy bez pytania", (pytania(), zrobione()))
nowy([[skrot("cmd+w"), skrot("cmd+w")], [("tekst", "Zrobione.")]])
zdanie("Posprzątaj te dwie karty.")
pyta(1)
time.sleep(0.4)
zdanie("Tak.")
cisza()
sprawdz(len(pytania()), 1, "a zgoda na ⌘W starcza na obie karty", (pytania(), zrobione()))


# ---- pojedyncze pytania prosto do bramki ----
def bramka(slowa, kontekst, suwak=0.0, lista=(), przedtem=None, zamykanie=""):
    """Pytania, które padły, albo „bez pytania”."""
    nowy([[("pauza", 3)], [("tekst", "-")]], lista=lista)
    s.dziupla.u.d["ostroznosc"] = suwak
    s.poprzednie, s.zamykanie = przedtem, zamykanie
    zdanie(slowa)
    czekaj(lambda: s.zadanie is not None, 2)
    z, wynik = s.zadanie, []
    t = threading.Thread(target=lambda: wynik.append(s.potwierdz(z, SimpleNamespace(ustap=lambda *a, **k: None, _pt=lambda c: tuple(c)), kontekst)), daemon=True)
    t.start()
    t.join(0.7)
    s.dziupla.u.d["ostroznosc"] = 0.0
    return "bez pytania" if wynik == [True] else pytania()


def menu(nazwa, gdzie="Apple"): return SimpleNamespace(member="menu", input=SimpleNamespace(), cel=nazwa, ryzyko=po_nazwie.ryzyko(nazwa, gdzie), skrot="", oznaczony=False)
def klawisz(t): return SimpleNamespace(member="key", input=SimpleNamespace(to_dict=lambda: {"text": t}))


for slowa, nazwa, pyta_o in (("Wyłącz ten film.", "Restart…", True), ("Zamknij kartę z pocztą.", "Shut Down…", True), ("Wyłącz powiadomienia.", "Uruchom ponownie", True),
                             ("Sprawdź, ile pamięci ma ten komputer.", "Restart…", True), ("Wyłącz Bluetooth na komputerze.", "Shut Down…", True), ("Nie wyłączaj komputera.", "Shut Down…", True), ("Wyłącz komputer.", "Restart…", True),
                             ("Wyłącz komputer.", "Shut Down…", False), ("Wyłącz mi ten komputer.", "Shut Down…", False), ("Zrestartuj Maca.", "Restart…", False), ("Uruchom ponownie komputer.", "Uruchom ponownie", False),
                             ("Uruchom komputer ponownie.", "Restart…", False), ("Uśpij Maca.", "Sleep", False)):
    jest = bramka(slowa, menu(nazwa))
    sprawdz(jest != "bez pytania", pyta_o, f"„{slowa}” i menu Apple > {nazwa}: {'pyta' if pyta_o else 'nie pyta'}", jest)

przelacznik = sorted(nazwy.PRZELACZNIKI)[0]
WSP = SimpleNamespace(member="left_click", input=SimpleNamespace(to_dict=lambda: {"coordinate": [100, 100]}))
sprawdz(bramka("Wyłącz Bluetooth.", WSP, 0.5, [ax("Bluetooth", rola=przelacznik)]), ["Kliknąć „Bluetooth”?"], "suwak „pyta przy zmianach” działa też, gdy model klika w punkt, a nie w nazwę")
sprawdz(bramka("Wyłącz Bluetooth.", WSP, 0.0, [ax("Bluetooth", rola=przelacznik)]), "bez pytania", "a na najniższym nie pyta")

# O zamykaniu użytkownik powiedział przed chwilą, a teraz tylko wylicza dalej: w dziennikach padło tak 6 z 12 zbędnych pytań
nowy([[skrot("cmd+w")], [("tekst", "Zamknęłam.")]], [[skrot("cmd+w")], [("tekst", "Zamknęłam.")]], [[skrot("cmd+q")], [("tekst", "Zamknęłam.")]], [[skrot("cmd+q")], [("tekst", "Zamknęłam.")]])
zdanie("Zamknij tę kartę.")
cisza()
zdanie("I tę obok też.")
cisza()
zdanie("Notatki też.")
cisza()
sprawdz((pytania(), sum("⌘W" in t for t in zrobione()), sum("⌘Q" in t for t in zrobione())), ([], 2, 1), "„Zamknij tę kartę”, „I tę obok też”, „Notatki też”: pyta raz albo wcale", zrobione())
zdanie("Zrób tu porządek.")
pyta(1, 2)
sprawdz(pytania(), ["Nacisnąć ⌘Q w programie Mail?"], "nowe polecenie bez słowa o zamykaniu dalej pyta i mówi, który program zniknie")
teraz = time.time()
niedawno, dawno = (teraz - 20, "Zamknij okienka z mailami", "Zamknęłam."), (teraz - 600, "Zamknij okienka z mailami", "Zamknęłam.")
sprawdz(bramka("I platformę Campus też.", klawisz("cmd+w"), przedtem=niedawno), "bez pytania", "to samo, gdy poprzednie okna zamknął przycisk, a nie skrót")
sprawdz(bramka("I platformę Campus też.", klawisz("cmd+w"), przedtem=dawno) != "bez pytania", True, "po dziesięciu minutach to już inna sprawa")
sprawdz(bramka("I to obok też.", klawisz("cmd+shift+w"), przedtem=niedawno) != "bez pytania", True, "zamknięcie wszystkiego naraz musi paść w tym poleceniu")
sprawdz(bramka("I to usuń też.", klawisz("cmd+backspace"), przedtem=niedawno) != "bez pytania", True, "a usuwanie pyta zawsze")
for slowa in ("I komputer też.", "I te notatki też."):
    sprawdz(bramka(slowa, menu("Restart…"), przedtem=niedawno) != "bez pytania", True, f"„{slowa}”: restart Maca nie jest dalszym ciągiem zamykania okien")
for slowa in ("I nie ruszaj tej z pocztą też.", "I otwórz też Gmaila.", "I pokaż jeszcze wczorajsze zdjęcia z Gdańska.", "I odśwież tę obok też."):
    sprawdz(bramka(slowa, klawisz("cmd+w"), przedtem=niedawno) != "bez pytania", True, f"„{slowa}” to nowe polecenie, a nie dalszy ciąg zamykania")
sprawdz(bramka("I notatki też.", klawisz("cmd+q"), przedtem=(teraz - 20, "Otwórz Safari", "Otworzyłam."), zamykanie="Zamknij tę kartę") != "bez pytania", True, "„Otwórz Safari”, „I notatki też” znaczy otwórz, choć przedtem coś zamykała")
sprawdz(bramka("Nie zamykaj tej karty, tylko przejdź dalej.", klawisz("cmd+w")) != "bez pytania", True, "„nie zamykaj” to nie zgoda na zamknięcie")
sprawdz(bramka("Nie zamykaj tej, zamknij tamtą.", klawisz("cmd+w")), "bez pytania", "a „zamknij tamtą” już tak")

print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(1 if BLEDY else 0)
