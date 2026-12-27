"""Zdanie urwane w połowie: Sowa czeka na dalszy ciąg i skleja je w jedno, zamiast zgadywać, pytać albo robić dwa osobne zadania.

Z dzienników 22-24.12.2026: 227 z 919 wypowiedzi Soniox zamknął, gdy mówiący już mówił dalej („Wejdź w wykaz.” i osobno „Pracy rządu.”). Czy zdanie
jest urwane, mówi model: odpisuje sam znak „…”. Listy słów tu nie ma, bo „puść jakąś” raz jest całe, a raz nie."""
import time

import atrapa
from atrapa import RUCHY, czekaj, sowa2, zbuduj

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


s = zbuduj()
m = s.mozg


def nowy(*tury):
    czekaj(lambda: s.zadanie is None and s.proba is None and not m.zamek.locked())
    m.scenariusz[:], m.wyslane[:], m.wyniki[:], s.ekran[:] = list(tury), [], [], []
    s.przypisy.clear()
    s.dialog.clear()
    s.oko.jasnosc, s.po_probie, s.wyslany_ekran, s.zajete_do, s.urwane = 0, False, None, 0, None


def zdanie(t, dlugosc=1.0, po=0.3): s.ucho.put(("tekst", t, time.time() - po, po, dlugosc))
def slychac(t, pelne=False): s.ucho.put(("slychac", t, pelne))
def bezczynna(): return s.zadanie is None and s.proba is None and s.teksty.empty() and s.ucho.empty() and not m.zamek.locked()
def cisza(ile=6): return czekaj(lambda: all(bezczynna() or time.sleep(0.02) for _ in range(12) if time.sleep(0.02) is None), ile)   # przez ćwierć sekundy nic się nie dzieje
def pokazane(t): return [d for n, d in s.ekran if n == t]
def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("odpowiedz")]
def wyslane(i): return " ".join(b.get("text", "<obraz>") for b in m.wyslane[i]) if i < len(m.wyslane) else ""
def klik(x=100, y=100): return ("narz", "left_click", {"x": x, "y": y})


# ---- model mówi „…”: nic nie odpowiada, tylko słucha dalej ----
nowy([[("tekst", "…")]], [[klik()], [("tekst", "Dopisałam adres.")]])
zdanie("Kliknij Allow i dopisz pełny adres do.")
czekaj(lambda: s.urwane)
sprawdz(cisza() and not odpowiedzi() and s.urwane, "urwane zdanie: żadnej odpowiedzi ani pytania", s.ekran)
sprawdz(pokazane("slychac") and pokazane("slychac")[-1]["tekst"].replace("\xa0", " ").endswith("adres do…"), "na wyspie zostają słowa z wielokropkiem: widać, że czeka na resztę", s.ekran)
sprawdz([d[1] for d in s.dialog] == ["uzytkownik"], "zdanie zostaje w rozmowie jako słowa użytkownika, a nie szum z pokoju", list(s.dialog))
zdanie("Tego drop-offu.")
cisza()
sprawdz("„Kliknij Allow i dopisz pełny adres do Tego drop-offu”" in wyslane(1) or "„Kliknij Allow i dopisz pełny adres do tego drop-offu”" in wyslane(1), "następne zdanie dochodzi do niego jako jedno", wyslane(1))
sprawdz(odpowiedzi() == ["Dopisałam adres."] and s.urwane is None, "i robi się całe", (odpowiedzi(), s.urwane))
sprawdz(len(m.wyslane) == 2, "bez dodatkowych pytań do modelu", len(m.wyslane))

# ---- reszta pada, zanim model odpisze „…” ----
nowy([[("pauza", 0.3), ("tekst", "…")]], [[klik()], [("tekst", "Otworzyłam wykaz prac rządu.")]])
zdanie("Chciałbym, żebyś wszedł w wykaz.")
czekaj(lambda: m.wyslane)
z = s.zadanie
zdanie("Prac rządu.")
cisza()
sprawdz(len(m.wyslane) == 2 and "wszedł w wykaz Prac rządu" in wyslane(1) and odpowiedzi() == ["Otworzyłam wykaz prac rządu."], "to samo zadanie idzie dalej z całym zdaniem", (wyslane(1), odpowiedzi()))
sprawdz(z.slowa().count("rządu") == 1 and z.polecenie.endswith("Prac rządu"), "całe zdanie liczy się też przy pytaniach o zgodę", (z.polecenie, z.dopowiedziane))

# ---- reszta nie przychodzi: kto powiedział „Napisz do Ani” i czeka, ten nie może zostać z niczym ----
sowa2.RESZTA_S = 0.5
nowy([[("tekst", "…")]], [[("tekst", "Co mam napisać do Ani?")]], [[klik()], [("tekst", "Napisałam.")]])
zdanie("Napisz do Ani.")
czekaj(lambda: s.urwane)
czekaj(lambda: len(m.wyslane) == 2, 3)
cisza()
sprawdz(len(m.wyslane) == 2 and "„Napisz do Ani”" in wyslane(1) and "nikt" in wyslane(1), "po chwili ciszy model dostaje sam początek i wie, że reszty nie będzie", wyslane(1)[-400:])
sprawdz(odpowiedzi() == ["Co mam napisać do Ani?"] and s.urwane is None, "i Sowa pyta o to, czego brakuje", (odpowiedzi(), s.urwane))
sprawdz([d[1:] for d in s.dialog] == [("uzytkownik", "Napisz do Ani."), ("sowa", "Co mam napisać do Ani?")], "w rozmowie to zdanie stoi raz", list(s.dialog))
zdanie("Że będę jutro.")
cisza()
sprawdz("„Że będę jutro”" in wyslane(2) and odpowiedzi()[-1] == "Napisałam.", "odpowiedź na to pytanie idzie zwykłą drogą", (wyslane(2)[-300:], odpowiedzi()))
nowy([[("tekst", "…")]], [[("tekst", "-")]], [[("tekst", "Otworzyłam.")]])
zdanie("Trybunał jest.")
czekaj(lambda: s.urwane)
czekaj(lambda: len(m.wyslane) == 2, 3)
cisza()
sprawdz(len(m.wyslane) == 2 and not odpowiedzi() and [n for n, _ in s.ekran][-1] == "spoczynek", "pół zdania z rozmowy w pokoju: ani słowa, wyspa się zwija", (s.ekran[-3:], len(m.wyslane)))
zdanie("Otwórz mapę pogody.")
cisza()
sprawdz("„Otwórz mapę pogody”" in wyslane(2), "zdanie po czasie jest osobne", wyslane(2))
nowy([[("tekst", "…")]], [[("tekst", "…")]], [[("tekst", "Za dużo.")]])
zdanie("Gdzie jest ta?")
czekaj(lambda: s.urwane)
czekaj(lambda: len(m.wyslane) == 2, 3)
cisza()
time.sleep(1)
sprawdz(len(m.wyslane) == 2 and s.urwane is None and not odpowiedzi() and [n for n, _ in s.ekran][-1] == "spoczynek", "drugie „…” kończy sprawę: Sowa nie pyta modelu w kółko", (len(m.wyslane), s.urwane, s.ekran[-3:]))
nowy([[klik()], [("tekst", "…")]], [[("tekst", "Jaką muzykę puścić?")]])
zdanie("Wejdź w Spotify i puść jakiś.")
czekaj(lambda: s.urwane)
czekaj(lambda: len(m.wyslane) == 2, 3)
cisza()
sprawdz(odpowiedzi() == ["Jaką muzykę puścić?"] and len(m.wyniki) == 1, "po pierwszym kroku też dopytuje i niczego nie robi drugi raz", (odpowiedzi(), m.wyniki))
nowy([[("tekst", "…")]], [[("tekst", "Nie powinnam tego mówić.")]])
sowa2.RESZTA_NAJDLUZEJ_S, najdluzej = 1.5, sowa2.RESZTA_NAJDLUZEJ_S
zdanie("I oni to wykryli w.")
czekaj(lambda: s.urwane)
for _ in range(20):   # telewizor gada dalej, ale nic z tego nie jest zdaniem
    s.ucho.put(("poziom", 0.4))
    s.mowi_do = time.time() + 0.5
    time.sleep(0.1)
s.mowi_do = 0
sprawdz(czekaj(lambda: s.urwane is None, 2) and len(m.wyslane) == 1 and not odpowiedzi(), "gdy w pokoju ktoś wciąż mówi, Sowa odpuszcza bez pytania", (len(m.wyslane), odpowiedzi()))
sowa2.RESZTA_NAJDLUZEJ_S = najdluzej
nowy([[("tekst", "…")]], [[("tekst", "Jest.")]])
zdanie("Gdzie jest ta?")
czekaj(lambda: s.urwane)
s.ucho.put(("mowa", time.time()))
for _ in range(9):   # ktoś zaczął mówić na czas, ale kończy długo po nim
    s.ucho.put(("poziom", 0.4))
    time.sleep(0.1)
zdanie("Karta z pogodą.", dlugosc=1.2, po=0.3)
cisza()
sprawdz("„Gdzie jest ta Karta z pogodą”" in wyslane(1), "kto zaczął dalszy ciąg na czas, zdąży go dokończyć", wyslane(1))
sowa2.RESZTA_S = 12

# ---- „stop” zdejmuje czekanie ----
nowy([[("tekst", "…")]], [[("tekst", "Otworzyłam.")]])
zdanie("Napisz do niego, żeby.")
czekaj(lambda: s.urwane)
zdanie("Stop.")
czekaj(lambda: s.urwane is None)
cisza()
zdanie("Otwórz mapę pogody.")
cisza()
sprawdz("„Otwórz mapę pogody”" in wyslane(1), "po „stop” nic się nie dokleja", wyslane(1))
sowa2.RESZTA_S = 0.5
nowy([[("tekst", "…")]], [[("tekst", "Czego mam nie robić?")]])
zdanie("Napisz do niego, żeby.")
czekaj(lambda: s.urwane)
zdanie("Stop.")
time.sleep(1.2)
cisza()
sprawdz(len(m.wyslane) == 1 and not odpowiedzi(), "ani nie dopytuje", (len(m.wyslane), odpowiedzi()))
sowa2.RESZTA_S = 12

# ---- pierwszy krok zrobiony, reszta zdania dopiero padnie ----
nowy([[klik()], [("tekst", "…")]], [[klik(300, 200)], [("tekst", "Puściłam jazz.")]])
zdanie("Wejdź w Spotify i puść jakiś.")
czekaj(lambda: s.urwane)
sprawdz(cisza() and s.urwane and not odpowiedzi(), "po pierwszym kroku też może poczekać", (s.ekran, s.urwane))
zdanie("Jazz.")
cisza()
sprawdz("puść jakiś Jazz”" in wyslane(1) and odpowiedzi() == ["Puściłam jazz."], "i robi resztę", (wyslane(1), odpowiedzi()))

# ---- głos wrócił, zanim Soniox zamknął zdanie: „Zamknij kartę” może mieć jeszcze dalszy ciąg ----
def klawisz(skrot): return ("narz", "key", {"text": skrot})


nowy([[klawisz("cmd+w")], [klawisz("cmd+w")], [("tekst", "Zamknęłam kartę z pocztą.")]])
s.ucho.put(("dalej",))
s.ucho.put(("poziom", 0.4))
zdanie("Zamknij kartę.", po=0.03)
for _ in range(4):
    time.sleep(0.1)
    s.ucho.put(("poziom", 0.4))
zdanie("Z pocztą.")
cisza()
sprawdz(m.wyniki and m.wyniki[0][1] and "wstrzymana" in m.wyniki[0][2] and "Z pocztą" in m.wyniki[0][2], "zanim zamknie, czeka na resztę zdania i model dostaje ją przed akcją", m.wyniki)
sprawdz(len(m.wyniki) == 2 and not m.wyniki[1][1] and odpowiedzi() == ["Zamknęłam kartę z pocztą."], "potem robi to, o co naprawdę chodziło", (m.wyniki, odpowiedzi()))
nowy([[klawisz("cmd+w")], [("tekst", "Zamknęłam.")]])
s.ucho.put(("dalej",))
s.ucho.put(("poziom", 0.4))
t = time.time()
zdanie("Zamknij kartę.", po=0.03)
cisza()
sprawdz(m.wyniki and not m.wyniki[0][1] and time.time() - t < 3, "gdy nic więcej nie pada, zamyka po chwili", (m.wyniki, time.time() - t))
nowy([[klawisz("cmd+w")], [("tekst", "Zamknęłam.")]])
s.ucho.put(("poziom", 0.4))
t = time.time()
zdanie("Zamknij kartę.")
czekaj(lambda: m.wyniki)
sprawdz(m.wyniki and not m.wyniki[0][1] and time.time() - t < 1.2, "zwykłe „zamknij” na nic nie czeka", (m.wyniki, time.time() - t))
cisza()

# ---- skok na dalszym ciągu zna całe zdanie ----
nowy([[("tekst", "…")]], [[("tekst", "Dopisałam.")]])
zdanie("Dopisz pełny adres do.")
czekaj(lambda: s.urwane)
cisza()
slychac("Tego drop-offu", True)
czekaj(lambda: len(m.wyslane) == 2)
sprawdz("„Dopisz pełny adres do Tego drop-offu”" in wyslane(1) or "„Dopisz pełny adres do tego drop-offu”" in wyslane(1), "podejście przed końcem zdania dostaje je całe", wyslane(1))
sprawdz("adres do" in pokazane("slychac")[-1]["tekst"].replace("\xa0", " "), "a na wyspie widać całe zdanie, a nie samą końcówkę", pokazane("slychac")[-1])
zdanie("Tego drop-offu.")
cisza()
sprawdz(len(m.wyslane) == 2 and odpowiedzi() == ["Dopisałam."], "i trafia bez drugiego pytania", (len(m.wyslane), odpowiedzi()))

# ---- reszta, która sama wygląda jak „przełącz na program” ----
sowa2.skroty._aplikacje = lambda: {n.lower(): f"/Applications/{n}.app" for n in ("Safari", "Claude", "Calendar", "Notes")}
sowa2.skroty._APLIKACJE = None
for pierwsza, druga in (("Dodaj to spotkanie", "Do kalendarza"), ("Prześlij ten plik", "Do Claude'a")):
    nowy([[("tekst", "…")]], [[("tekst", "Zrobione całe.")]])
    zdanie(pierwsza + ".")
    czekaj(lambda: s.urwane)
    zdanie(druga + ".")
    cisza()
    sprawdz(f"„{pierwsza} {druga}”".lower() in wyslane(1).lower() and odpowiedzi() == ["Zrobione całe."], f"„{pierwsza}” i „{druga}” to jedno polecenie, a nie otwarcie programu", (wyslane(1)[-300:], odpowiedzi()))
nowy([[("tekst", "…")]], [[("tekst", "Jest.")]])
zdanie("Gdzie jest ta?")
czekaj(lambda: s.urwane)
zdanie("Otwórz Safari.")
cisza()
sprawdz(odpowiedzi() == ["Otwieram Safari."] and len(m.wyslane) == 1, "całe, znane polecenie dalej jest osobne", (odpowiedzi(), len(m.wyslane)))

# ---- podejście odpisało „…”, zanim ucho uznało zdanie za skończone: nie pytamy o to samo drugi raz ----
nowy([[("tekst", "…")]], [[("tekst", "Jest.")]])
slychac("Gdzie jest ta druga", True)
czekaj(lambda: len(m.wyslane) == 1 and not m.zamek.locked())
time.sleep(0.1)
zdanie("Gdzie jest ta druga.")
czekaj(lambda: s.urwane, 1)
sprawdz(s.urwane and len(m.wyslane) == 1, "„…” z podejścia obowiązuje, gdy zdanie skończyło się tak samo", (s.urwane, len(m.wyslane)))

sprawdz(not RUCHY, "test niczego nie dotknął", RUCHY)
print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
