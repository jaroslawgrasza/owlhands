"""Potwierdzanie głosem: „tak” rusza akcję od razu, a to, co padło razem z nim, też zostaje zrobione. Atrapa modelu, zero kosztów."""
import time

from atrapa import RUCHY, czekaj, zbuduj

import zgody

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:700]}"))
    if not warunek:
        BLEDY.append(opis)


# ---- bez modelu: tylko to, co oczywiste ----
for t in ("Tak.", "Tak, potwierdzam.", "Potwierdzam.", "Tak, tak, pozwalam.", "Pozwalam.", "No, kliknij tak.", "Wysyłaj.", "No zamknij to.", "Sowa, tak.",
          "Tak, tak, potwierdzam, zrób to teraz.", "Okej, dawaj.", "Tak, śmiało."):
    sprawdz(zgody.od_razu(t) == ("tak", ""), f"zgoda od razu: {t}", zgody.od_razu(t))
for t in ("Nie.", "Nie, zostaw.", "Nie rób tego.", "Jeszcze nie.", "Anuluj to."):
    sprawdz(zgody.od_razu(t) == ("nie", ""), f"odmowa od razu: {t}", zgody.od_razu(t))
for t, reszta in (("Tak, potwierdzam, i otwórz Safari.", "otwórz Safari"), ("Potwierdzam i jeszcze włącz muzykę.", "jeszcze włącz muzykę"),
                  ("Tak, pozwalam, a potem wróć do Claude'a.", "potem wróć do Claude'a")):
    sprawdz(zgody.od_razu(t) == ("tak", reszta), f"zgoda i druga rzecz: {t}", zgody.od_razu(t))
# wątpliwość rozstrzyga model, nie lista słów
for t in ("Tak, i otwórz Safari.", "Tak, czemu nie.", "Kliknij tamten drugi.", "Potwierdzam, ale najpierw popraw tytuł.", "Potwierdzam, i nie zamykaj okna.",
          "Dobra, i wróćmy do optymalizacji.", "Potwierdzam rezerwację na piątek.", "Nie, otwórz Safari.", "Tak, a jeśli chodzi o podgląd, to dopisz.",
          "Żeby też przebadał różne modele. Tak, pozwalam.", "Podaj mi sól."):
    sprawdz(zgody.od_razu(t) is None, f"to oceni model: {t}", zgody.od_razu(t))

for surowe, wynik in (("TAK", ("tak", "")), ("Tak.", ("tak", "")), ("TAK | żeby też przebadał różne modele", ("tak", "żeby też przebadał różne modele")),
                      ("NIE | kliknij tamten obok.", ("nie", "kliknij tamten obok")), ("NOWE", ("nowe", "")), ("NOWE | otwórz", ("nowe", "")),
                      ("POKOJ", ("nic", "")), ("", ("nic", "")), ("TAK |", ("tak", "")), ("TAKSÓWKA", ("nic", "")), ("nie wiem", ("nic", ""))):
    sprawdz(zgody.odczytaj(surowe) == wynik, f"ocena modelu {surowe!r}", zgody.odczytaj(surowe))

# ---- cała Sowa ----
s = zbuduj()
m = s.mozg


def nowy(*tury):
    czekaj(lambda: s.zadanie is None and s.proba is None and not m.zamek.locked())
    m.scenariusz[:], m.wyslane[:], m.wyniki[:], s.ekran[:] = list(tury), [], [], []
    s.przypisy.clear()
    s.dialog.clear()
    s.zgody.odp = {}
    s.oko.jasnosc, s.po_probie, s.wyslany_ekran, s.zajete_do = 0, False, None, 0


def zdanie(t): s.ucho.put(("tekst", t, time.time(), 0.3, 0.0))   # pada w jednej chwili, gdy pytanie już widać
def bezczynna(): return s.zadanie is None and s.proba is None and s.teksty.empty() and s.ucho.empty() and not m.zamek.locked()
def cisza(ile=4): return czekaj(lambda: bezczynna() and (time.sleep(0.05) or bezczynna()), ile)
def pokazane(t): return [d for n, d in s.ekran if n == t]
def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("odpowiedz")]
def zrobione(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("dziala")]
def wyslane(): return " ".join(b.get("text", "") for w in m.wyslane for b in w) + " ".join(w[2] for w in m.wyniki)
def klik(x=100, y=100): return ("narz", "left_click", {"x": x, "y": y})
def zamknij(): return ("narz", "key", {"text": "cmd+q"})


# pytanie Sowy: zgoda i druga rzecz w jednym zdaniu
for t, odp in (("Tak, potwierdzam, i otwórz potem Safari.", None), ("Otwórz potem Safari. Tak, pozwalam.", ("tak", "Otwórz potem Safari"))):
    nowy([[zamknij()], [klik()], [("tekst", "Zamknęłam i otworzyłam.")]])
    s.zgody.odp = {t: odp} if odp else {}
    zdanie("Skończ z tym programem.")
    czekaj(lambda: pokazane("pyta"))
    zdanie(t)
    cisza()
    sprawdz(len(pokazane("pyta")) == 1 and m.wyniki and not m.wyniki[0][1], f"„{t}”: akcja rusza po jednym pytaniu", (s.ekran, m.wyniki))
    sprawdz("otwórz potem safari" in wyslane().lower() and len(zrobione()) == 2, "a reszta zdania trafia do tego samego zadania", (wyslane()[-500:], zrobione()))

nowy([[zamknij()], [klik()], [("tekst", "Kliknęłam obok.")]])
s.zgody.odp = {"Nie to, kliknij tamten obok.": ("nie", "kliknij tamten obok")}
zdanie("Skończ z tym programem.")
czekaj(lambda: pokazane("pyta"))
zdanie("Nie to, kliknij tamten obok.")
cisza()
sprawdz(m.wyniki[0][1] and len(zrobione()) == 1 and "kliknij tamten obok" in wyslane(), "odmowa i poprawka: pierwsza akcja odpada, druga rusza", (m.wyniki, zrobione()))

# pytanie agenta: zgoda i osobne polecenie
nowy([[klik()], [("tekst", "Dopisałam.")]])
b = s.agenci.zlec("Zrób grafikę", "Grafika", "praca")
s.agenci.zdarzenie(b, t="pyta", pid="p1", tresc="Pozwolić agentowi usunąć plik a.txt?")
czekaj(lambda: pokazane("pyta"))
t = "Żeby też przebadał różne modele. Tak, pozwalam."
s.zgody.odp = {t: ("tak", "Żeby też przebadał różne modele")}
zdanie(t)
czekaj(lambda: m.wyslane)
cisza()
sprawdz(s.agenci.odpowiedzi == [(1, True)], "agent dostaje zgodę", s.agenci.odpowiedzi)
sprawdz("przebadał różne modele" in wyslane() and len(zrobione()) == 1, "a reszta zdania staje się poleceniem", (wyslane()[-600:], s.ekran))
sprawdz("już przekazana" in wyslane(), "model wie, że zgoda jest załatwiona", wyslane()[-600:])
s.agenci.zdarzenie(b, t="pyta", pid="p2", tresc="Pozwolić agentowi usunąć plik b.txt?")
s.zajete_do = 0
czekaj(lambda: len(pokazane("pyta")) == 2, 6)
ile = len(m.wyslane)
zdanie("Tak, potwierdzam.")
czekaj(lambda: len(s.agenci.odpowiedzi) == 2)
cisza()
sprawdz(s.agenci.odpowiedzi[-1] == (1, True) and len(m.wyslane) == ile, "samo „tak” nie zaczyna zadania", (s.agenci.odpowiedzi, m.wyslane[ile:]))

# pytanie nie gaśnie w pół słowa
import sowa2
sowa2.NA_TAK_S = 0.4
nowy([[zamknij()], [("tekst", "Zamknęłam.")]])
zdanie("Skończ z tym programem.")
czekaj(lambda: pokazane("pyta"))
for _ in range(8):  # ktoś mówi dłużej, niż wisi pytanie
    s.ucho.put(("poziom", 0.5))
    time.sleep(0.1)
zdanie("Tak, potwierdzam.")
cisza()
sprawdz(m.wyniki and not m.wyniki[0][1], "kto zaczął odpowiadać na czas, zdąży dokończyć", (m.wyniki, s.ekran))

# spóźnione „tak”: bez drugiego pytania o to samo
nowy([[zamknij()], [("tekst", "Mam zamknąć ten program?")]], [[zamknij()], [("tekst", "Zamknęłam.")]])
s.mowi_do = 0
zdanie("Skończ z tym programem.")
czekaj(lambda: odpowiedzi(), 6)
sprawdz(m.wyniki[0][1] and "nie odpowiedział" in m.wyniki[0][2], "bez odpowiedzi nic się nie dzieje", m.wyniki)
cisza()
zdanie("Tak, potwierdzam.")
cisza()
sprawdz(len(pokazane("pyta")) == 1 and not m.wyniki[-1][1] and len(m.wyniki) == 2, "„tak” po czasie wykonuje akcję bez drugiego pytania", (s.ekran, m.wyniki))
nowy([[zamknij()], [("tekst", "Mam zamknąć ten program?")]], [[zamknij()], [("tekst", "Nie zamknęłam.")]])
s.mowi_do = 0
zdanie("Skończ z tym programem.")
czekaj(lambda: odpowiedzi(), 6)
cisza()
s.mowi_do = 0
zdanie("A pokaż mi najpierw zakładki.")
czekaj(lambda: len(pokazane("pyta")) == 2)
sprawdz(len(pokazane("pyta")) == 2, "inne polecenie po czasie nie jest zgodą", s.ekran)
cisza(6)

sprawdz(not RUCHY, "test niczego nie dotknął", RUCHY)
print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
