"""Cała Sowa z atrapą modelu: polecenia, skok, rysowanie, agenci, zgody."""
import time

from atrapa import RUCHY, czekaj, sowa2, zbuduj

BLEDY = []
s = zbuduj()
m = s.mozg


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:700]}"))
    if not warunek:
        BLEDY.append(opis)


def nowy(*tury):
    czekaj(lambda: s.zadanie is None and s.proba is None and not m.zamek.locked())
    m.scenariusz[:], m.wyslane[:], m.wyniki[:], s.ekran[:] = list(tury), [], [], []
    s.przypisy.clear()
    s.dialog.clear()
    s.oko.jasnosc, s.po_probie, s.wyslany_ekran, s.zajete_do = 0, False, None, 0


def slychac(t, pelne=False): s.ucho.put(("slychac", t, pelne))
def zdanie(t): s.ucho.put(("tekst", t, time.time(), 0.3, 0.0))   # pada w jednej chwili, gdy pytanie już widać
def bezczynna(): return s.zadanie is None and s.proba is None and s.teksty.empty() and s.ucho.empty() and not m.zamek.locked()
# dwa razy z odstępem: zdanie wyjęte z kolejki jeszcze przez chwilę nie jest zadaniem i wygląda to jak bezczynność
def cisza(ile=4): return czekaj(lambda: bezczynna() and (time.sleep(0.05) or bezczynna()), ile)
def pokazane(t): return [d for n, d in s.ekran if n == t]
def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("odpowiedz")]
def wyslane(i): return " ".join(b.get("text", "<obraz>") for b in m.wyslane[i]) if i < len(m.wyslane) else ""
def klik(x=100, y=100): return ("narz", "left_click", {"x": x, "y": y})
def zrobione(): return [d["tekst"] for d in pokazane("dziala")]


# ---- zwykłe polecenie ----
nowy([[klik()], [("tekst", "Kliknęłam.")]])
zdanie("Kliknij to pierwsze.")
czekaj(lambda: odpowiedzi())
sprawdz(odpowiedzi() == ["Kliknęłam."] and len(zrobione()) == 1, "polecenie: akcja i odpowiedź", (odpowiedzi(), s.ekran))
sprawdz("Kliknij to pierwsze" in wyslane(0) and "<obraz>" in wyslane(0) and "Nowa karta" in wyslane(0), "model dostaje zdanie, zrzut i listę", wyslane(0))
sprawdz(m.wyniki and m.wyniki[0][2].endswith("<obraz>"), "po akcji wraca świeży zrzut", m.wyniki)

# ---- „Do Safari” samo otwiera program, ale po pytaniu Sowy jest odpowiedzią ----
nowy([[("tekst", "Gdzie to wkleić?")]], [[("tekst", "Wkleiłam w Safari.")]])
zdanie("Wklej tę listę.")
cisza()
zdanie("Do Safari.")
cisza()
sprawdz(odpowiedzi()[-1:] == ["Wkleiłam w Safari."] and len(m.wyslane) == 2, "„Do Safari” po „Gdzie to wkleić?” idzie do modelu", (odpowiedzi(), len(m.wyslane)))
nowy([[("tekst", "Nie powinno mnie tu być.")]])
zdanie("Do Safari.")
cisza()
sprawdz(odpowiedzi() == ["Otwieram Safari."] and not m.wyslane, "a bez pytania otwiera od razu", (odpowiedzi(), m.wyslane))

# ---- plan i postęp ----
nowy([[klik(), ("plan", ["Otwieram panel", "Zmieniam adres"])], [("krok", 2), klik(5, 5), ("krok", 9)], [("tekst", "Zmieniłam.")]])
zdanie("Zmień adres w panelu.")
cisza()
sprawdz([(p["krok"], p["kroki"]) for p in pokazane("plan")] == [(k, ["Otwieram panel", "Zmieniam adres"]) for k in (0, 1, 1)], "wyspa dostaje plan i bieżący etap", pokazane("plan"))
nowy([[("plan", ["Otwieram panel", "Zmieniam adres"]), klik()], [("tekst", "Zmieniłam.")]])
slychac("Zmień adres w panelu domeny", True)
czekaj(lambda: pokazane("celuje"))
time.sleep(0.1)
sprawdz(not pokazane("plan"), "do końca zdania planu nie widać", s.ekran)
zdanie("Zmień adres w panelu domeny.")
cisza()
kolejnosc = [n for n, _ in s.ekran if n in ("slyszy", "plan", "dziala", "odpowiedz")]
sprawdz(kolejnosc == ["slyszy", "plan", "dziala", "odpowiedz"], "po przyjęciu zdania plan pokazuje się sam", kolejnosc)
nowy([[("plan", ["Sortuję", "Dodaję", "Sprawdzam"]), klik(), ("narz", "zakoncz", {"odpowiedz": "Dodałam."})], [("tekst", "OK")]])
zdanie("Posortuj i dodaj pierwsze.")
czekaj(lambda: zrobione())
s.oko.jasnosc = 150  # ekran odpowiedział na klik
cisza()
sprawdz([p["krok"] for p in pokazane("plan")] == [0, 2] and odpowiedzi() == ["Dodałam."], "odpowiedź po ostatniej akcji domyka drogę", s.ekran)
nowy([[("plan", ["Sortuję", "Dodaję", "Sprawdzam"]), klik()], [("tekst", "Nie ma takich słuchawek.")]])
zdanie("Posortuj i dodaj pierwsze.")
cisza()
sprawdz([p["krok"] for p in pokazane("plan")] == [0], "odpowiedź w połowie drogi niczego nie udaje", s.ekran)
nowy([[klik(), ("plan", ["Otwieram", "Zmieniam"]), ("pauza", 0.5), ("krok", 2)], [("tekst", "Zmieniłam.")]])
zdanie("Zmień adres w panelu.")
czekaj(lambda: pokazane("plan"))
zdanie("Stop.")
time.sleep(0.6)
sprawdz([n for n, _ in s.ekran if n in ("plan", "przerwane")] == ["plan", "przerwane"], "po „stop” plan już nie wraca", s.ekran)

# ---- skok: całe zdanie znane przed końcem ----
nowy([[klik()], [("tekst", "Zamknęłam.")]])
slychac("Zamknij tę kartę", True)
sprawdz(czekaj(lambda: pokazane("celuje")), "źrenica czeka przy celu, zanim zdanie się skończy", s.ekran)
time.sleep(0.15)
sprawdz(not zrobione() and s.zadanie is None, "do końca zdania nic się nie klika")
t = time.time()
zdanie("Zamknij tę kartę.")
czekaj(lambda: zrobione())
sprawdz(len(zrobione()) == 1 and time.time() - t < 0.15, f"po końcu zdania akcja rusza od razu ({time.time() - t:.3f} s)")
cisza()
sprawdz(len(m.wyslane) == 1 and odpowiedzi() == ["Zamknęłam."], "jedno pytanie do modelu, zwykła odpowiedź", (len(m.wyslane), odpowiedzi()))
sprawdz(pokazane("celuje")[-1] == {}, "po akcji źrenica wraca", pokazane("celuje"))

# ---- skok: koniec zdania zgadnięty ----
nowy([[("tekst", "Dobra, zamknij ten film"), klik()], [("tekst", "Zamknęłam.")]])
slychac("Dobra, zamknij ten")
czekaj(lambda: pokazane("celuje"))
sprawdz("Dobra, zamknij ten…" in wyslane(0), "model wie, że słyszy tylko początek", wyslane(0))
zdanie("Dobra, zamknij ten film.")
cisza()
sprawdz(len(m.wyslane) == 1 and len(zrobione()) == 1 and odpowiedzi() == ["Zamknęłam."], "zgadnięte zdanie: akcja z jednego pytania", (len(m.wyslane), s.ekran))

nowy([[("tekst", "Dobra, zamknij ten film"), klik()], [("pauza", .5), ("tekst", "Zamknęłam.")]], [[("tekst", "Jest szesnasta.")]], [[klik()], [("tekst", "Nie powinno mnie tu być.")]])
slychac("Dobra, zamknij ten")
czekaj(lambda: pokazane("celuje"))
zdanie("Dobra, zamknij ten film.")
time.sleep(.2)
zdanie("I powiedz, która jest godzina.")
cisza()
sprawdz(len(m.wyslane) == 2 and len(zrobione()) == 1 and odpowiedzi()[-1:] == ["Jest szesnasta."], "odpowiedź na zdanie dopowiedziane po zgadniętym nie ginie, a pierwsze nie idzie do modelu drugi raz",
        (len(m.wyslane), zrobione(), odpowiedzi()))

# ---- skok: pudło ----
nowy([[("tekst", "Dobra, zamknij ten film"), klik(100, 100)]], [[klik(900, 500)], [("tekst", "Otworzyłam.")]])
slychac("Dobra, zamknij ten")
czekaj(lambda: pokazane("celuje"))
ile = len(list(s.pamiec.wpisy))
zdanie("Dobra, zamknij ten program i otwórz drugi.")
cisza()
sprawdz(len(zrobione()) == 1 and len(m.wyslane) == 2, "pudło: pierwsza akcja przepada, druga idzie z pełnego zdania", (zrobione(), len(m.wyslane)))
sprawdz("otwórz drugi" in wyslane(1) and "nikt niczego nie odmówił" in wyslane(1), "model wie, że poprzednie podejście nic nie zrobiło", wyslane(1))
sprawdz("<obraz>" not in wyslane(1), "ten sam ekran nie jedzie drugi raz", wyslane(1))
sprawdz(len(s.pamiec.wpisy) == ile + 1, "pudło nie zostawia śladu w pamięci sesji", s.pamiec.wpisy)

# ---- skok: zdanie poszło dalej w trakcie mówienia ----
nowy([[("tekst", "Otwórz nową kartę"), klik()]], [[klik()], [("tekst", "Gotowe, jest.")]])
slychac("Otwórz nową kartę", True)
czekaj(lambda: pokazane("celuje"))
slychac("Otwórz nową kartę i wejdź na", False)
czekaj(lambda: len(m.wyslane) == 2)
sprawdz(m.przerwan >= 1 and not zrobione(), "dalszy ciąg zdania porzuca podejście od razu")
zdanie("Otwórz nową kartę i wejdź na YouTube.")
cisza()

# ---- skok: gwiazdka ----
nowy([[("tekst", "Wyszukaj jakąś fajną piosenkę i ją odpal *"), klik()], [("tekst", "Włączyłam.")]])
slychac("Wyszukaj jakąś fajną piosenkę i ją")
czekaj(lambda: pokazane("celuje"))
zdanie("Wyszukaj jakąś fajną piosenkę i ją włącz.")
cisza()
sprawdz(len(m.wyslane) == 1 and len(zrobione()) == 1 and "i ją włącz" in m.wyniki[0][2], "gwiazdka: akcja rusza, a model dostaje całe zdanie", m.wyniki)

# ---- skok: sama odpowiedź ----
nowy([[("tekst", "Jaka to jest aplikacja\nTo jest Safari.")]])
slychac("Jaka to jest")
czekaj(lambda: len(m.wyslane) == 1)
time.sleep(0.1)
sprawdz(not odpowiedzi(), "odpowiedź też czeka na koniec zdania")
zdanie("Jaka to jest aplikacja?")
cisza()
sprawdz(odpowiedzi() == ["To jest Safari."], "odpowiedź bez linii ze zgadywaniem", odpowiedzi())

# ---- skok: ekran się zmienił ----
nowy([[klik()], [klik()], [("tekst", "Kliknęłam.")]])
slychac("Kliknij ten przycisk", True)
czekaj(lambda: pokazane("celuje"))
s.oko.jasnosc = 120
zdanie("Kliknij ten przycisk.")
cisza()
sprawdz(m.wyniki and m.wyniki[0][1] and "zmienił" in m.wyniki[0][2] and "<obraz>" in m.wyniki[0][2] and len(zrobione()) == 1,
        "gdy cel się zmienił, zamiast kliknięcia idzie świeży zrzut", m.wyniki)

# ---- skok: stop, skrót, trwające zadanie ----
nowy([[klik()]])
slychac("Zamknij tę kartę", True)
czekaj(lambda: pokazane("celuje"))
zdanie("Stop.")
cisza()
sprawdz(not zrobione() and len(m.wyslane) == 1, "stop: podejście przepada, nic się nie dzieje", (zrobione(), len(m.wyslane)))
nowy([[("pauza", 0.6), klik()], [("tekst", "Zrobione.")]])
zdanie("Zrób coś dłuższego teraz.")
czekaj(lambda: s.zadanie is not None and len(m.wyslane) == 1)
slychac("I jeszcze zamknij kartę", True)
time.sleep(0.1)
sprawdz(s.proba is None and len(m.wyslane) == 1, "w trakcie zadania nie ma podejść: zdanie dokłada się do niego")
slychac("Stop", True)
sprawdz(czekaj(lambda: s.zadanie is None, 0.5), "„stop” działa od pierwszego usłyszenia")
zdanie("Stop.")
cisza()

# ---- koniec zdania: ucho czeka na 0,9 s ciszy, chyba że Sowa widzi, że to już całe polecenie ----
def wystarczy(t, pelne=True):
    s.dosc.value = 0.0
    slychac(t, pelne)
    czekaj(lambda: s.ucho.empty())
    time.sleep(0.05)
    return s.dosc.value > 0


def cicho(t): s.ucho.put(("cicho", t))


nowy([[("pauza", 1), ("tekst", "Nie powinno mnie tu być.")]])
sprawdz([wystarczy(t) for t in ("Do Safari.", "Otwórz Safari.", "Stop.")] == [True] * 3, "skrót i „stop” nie czekają na ciszę")
sprawdz([wystarczy("Do Safari", False), wystarczy("Tak.")] == [False, False], "ale nie w połowie słowa i nie „tak”, o które nikt nie pytał")
sprawdz(not wystarczy("Zamknij tę kartę."), "zwykłe polecenie czeka: może paść jeszcze „i wróć do filmu”")
zdanie("Zamknij tę kartę.")
cisza()
nowy([[("tekst", "Wysłać?")]])
zdanie("Napisz do Ani.")
cisza()
sprawdz([wystarczy(t) for t in ("Nie.", "Tak.", "Tak, potwierdzam.")] == [True, False, False], "„nie” działa od razu, a po „tak” może paść jeszcze „ale najpierw…” (t_zgoda_i_dalej.py)")
sprawdz(not wystarczy("Nie, zmień jej"), "ale nie wtedy, gdy ktoś dopiero zaczyna poprawiać")
s.porzuc(s.proba) if s.proba else None
nowy([[("pauza", 0.6), klik()], [("tekst", "Zrobione.")]])
zdanie("Zrób coś dłuższego teraz.")
czekaj(lambda: s.zadanie is not None)
sprawdz([wystarczy("I jeszcze zamknij"), wystarczy("I jeszcze zamknij tamtą drugą")] == [False, False], "w trakcie pracy dopisek też nie rozpada się na oddechu")
cicho("I jeszcze zamknij tamtą drugą kartę")
sprawdz(czekaj(lambda: s.dosc.value > 0, 0.5), "ale wystarcza mu pół sekundy ciszy: ręce już pracują")
s.dosc.value = 0.0
cicho("Tak, wyślij")
sprawdz(czekaj(lambda: s.dosc.value > 0, 0.5), "„tak” w trakcie pracy tak samo")
s.dosc.value = 0.0
cicho("I jeszcze otwórz")
time.sleep(0.1)
sprawdz(s.dosc.value == 0, "„i jeszcze otwórz” czeka na to, co otworzyć")
cisza()

# ---- po pauzach na zastanowienie zostaje podejście na sam koniec ----
nowy(*[[[("pauza", 3), ("tekst", "…")]]] * 3, [[klik()], [("tekst", "Znalazłam.")]])
for i, t in enumerate(("Znajdź w dokumentach", "Znajdź w dokumentach raport", "Znajdź w dokumentach raport z listopada"), 1):
    slychac(t, True)
    czekaj(lambda: s.proba is not None and s.proba.polecenie == t and len(m.wyslane) == i)   # podejście porzucone, zanim o coś zapytało, nie zużywa odpowiedzi z góry
slychac("Znajdź w dokumentach raport z listopada o psach", True)
time.sleep(0.1)
sprawdz(s.proba is None and s.podejsc == 3, "czwarta pauza w zdaniu nie budzi już modelu", (s.proba, s.podejsc))
cicho("Znajdź w dokumentach raport z listopada o psach")
sprawdz(czekaj(lambda: s.proba is not None and s.proba.polecenie.endswith("o psach") and len(m.wyslane) == 4), "ale gdy po niej jest cicho pół sekundy, model rusza, zanim zdanie się zamknie")
ile = len(m.wyslane)
cicho("Znajdź w dokumentach raport z listopada o psach")
time.sleep(0.1)
zdanie("Znajdź w dokumentach raport z listopada o psach.")
cisza()
sprawdz(len(m.wyslane) == max(ile, 4) and odpowiedzi() == ["Znalazłam."], "i tylko raz", (ile, len(m.wyslane), odpowiedzi()))

# ---- skok: model znał tylko początek i odpowiedział na zgadywanie; po dopytaniu jednolinijkowa odpowiedź to już odpowiedź ----
nowy([[("tekst", "Jaka to jest aplikacja")]], *[[[("tekst", "To jest Safari.")]]] * 6)
slychac("Jaka to jest")
czekaj(lambda: len(m.wyslane) == 1)
time.sleep(0.1)
zdanie("Jaka to jest aplikacja?")
cisza()
sprawdz((len(m.wyslane), odpowiedzi()) == (2, ["To jest Safari."]), "o całe zdanie dopytuje raz, a nie w kółko, i pokazuje odpowiedź", (len(m.wyslane), odpowiedzi()))

# ---- skok: podejście z błędem nie straszy ----
nowy([[("blad", "Claude chwilowo nie odpowiada.")]], [[("tekst", "Jestem.")]])
slychac("Czy mnie teraz słyszysz", True)
czekaj(lambda: len(m.wyslane) == 1)
time.sleep(0.1)
zdanie("Czy mnie teraz słyszysz?")
cisza()
sprawdz(odpowiedzi() == ["Jestem."], "błąd w podejściu: zwykła droga odpowiada", odpowiedzi())

# ---- zgoda po skoku ----
s.ax = (time.time() + 9999, [{"nazwa": "Send", "ramka": (90, 90, 60, 60), "rola": "AXButton", "aplikacja": "Mail"}])
nowy([[klik()], [("tekst", "Wysłałam.")]])
slychac("Wyślij to teraz Ani", True)
czekaj(lambda: pokazane("celuje"))
sprawdz(pokazane("celuje")[0].get("w") == 60, "źrenica bierze ramkę przycisku", pokazane("celuje"))
zdanie("Wyślij to teraz Ani.")
sprawdz(czekaj(lambda: pokazane("pyta")) and not zrobione(), "ryzykowny klik po skoku nadal pyta", s.ekran)
zdanie("Tak.")
cisza()
sprawdz(len(zrobione()) == 1 and odpowiedzi() == ["Wysłałam."], "po zgodzie rusza", (zrobione(), odpowiedzi()))

# ---- odmowa: reszta kroków z tej samej wiadomości też nie rusza ----
nowy([[klik(), ("narz", "key", {"text": "Return"}), ("narz", "zakoncz", {"odpowiedz": "Wysłałam."})], [("tekst", "Nie wysłałam.")]])
zdanie("Wyślij to teraz Ani.")
czekaj(lambda: pokazane("pyta"))
zdanie("Nie.")
cisza()
sprawdz(not zrobione() and len(pokazane("pyta")) == 1 and odpowiedzi() == ["Nie wysłałam."] and "Pominięte" in m.wyniki[1][2],
        "po „nie” Return z tej samej wiadomości nie wysyła i nie pyta drugi raz", (zrobione(), len(pokazane("pyta")), odpowiedzi(), m.wyniki))

# ---- w trakcie mówienia ----
def w_trakcie(): return [d["robi"].replace("\xa0", " ") for d in pokazane("slychac") if d.get("robi")]


s.ax = (time.time() + 9999, [])
# obie tury takie same: porzucone podejście raz zdąży zużyć swoją, a raz nie
nowy([[("tekst", "Otworzyłam mapy.")]], [[("tekst", "Otworzyłam mapy.")]])
slychac("Sowa, otwórz Safari i")
sprawdz(czekaj(lambda: w_trakcie()) and w_trakcie()[0] == "Otwieram Safari", "„Sowa, otwórz Safari i…” otwiera od razu", s.ekran)
sprawdz(pokazane("slychac")[-1]["tekst"].replace("\xa0", " ").startswith("Sowa, otwórz Safari"), "na wyspie zostają słowa użytkownika", s.ekran)
slychac("Sowa, otwórz Safari i wejdź na mapy")
zdanie("Sowa, otwórz Safari i wejdź na mapy.")
cisza()
sprawdz("otworzyłam już Safari" in " ".join(wyslane(i) for i in range(len(m.wyslane))) and odpowiedzi() == ["Otworzyłam mapy."], "model wie, że Safari już jest", (m.wyslane, odpowiedzi()))
for poczatek, opis in [("Otwórz Safari i", "bez imienia i poza rozmową"), ("Sowa, nie otwieraj Safari i", "przy „nie otwieraj”")]:
    nowy([[("tekst", "-")]], [[("tekst", "-")]], [[("tekst", "-")]])
    slychac(poczatek)
    time.sleep(0.2)
    sprawdz(not w_trakcie(), f"nic nie otwiera się {opis}", s.ekran)
    s.ucho.put(("puste", 1.0, "x"))
    cisza()
nowy([[("tekst", "-")]], [[("tekst", "-")]])
slychac("Sowa, otwórz Safari i")
czekaj(lambda: w_trakcie())
s.ucho.put(("puste", 1.0, "x"))
cisza()
sprawdz(not s.otwarta[0] and not s.robi, "zdanie bez tekstu nie blokuje następnego wczesnego otwarcia", (s.otwarta, s.robi))
s.ax = (time.time() + 9999, [{"nazwa": "Send", "ramka": (90, 90, 60, 60), "rola": "AXButton", "aplikacja": "Mail"}])

# ---- rysowanie ----
nowy([[("narz", "rysuj", {"znaki": [{"rodzaj": "obrys", "x0": 78, "y0": 78, "x1": 125, "y1": 125}]}),
       ("narz", "zakoncz", {"odpowiedz": "Tym przyciskiem wysyłasz."})], [("tekst", "OK")]])
zdanie("Którym przyciskiem to się wysyła?")
cisza()
znaki = pokazane("rysuj")
sprawdz(len(znaki) == 1 and znaki[0]["znaki"][0] == {"rodzaj": "obrys", "x": 90, "y": 90, "w": 60, "h": 60}, "rysunek trafia w ramkę przycisku", s.ekran)
sprawdz(odpowiedzi() == ["Tym przyciskiem wysyłasz."], "odpowiedź razem z rysunkiem", odpowiedzi())
s.oko.jasnosc = 0
time.sleep(0.5)
s.oko.jasnosc = 200
sprawdz(czekaj(lambda: pokazane("zmaz"), 2), "przewinięty ekran zmazuje rysunek")
sprawdz(znaki[0]["trwa"] == 9 and "gestosc" not in znaki[0], "bez podpisu rysunek wisi krótko", znaki)


def narysuj(*znaki):
    nowy([[("narz", "rysuj", {"znaki": list(znaki)}), ("narz", "zakoncz", {"odpowiedz": "Tutaj."})], [("tekst", "OK")]])
    zdanie("Pokaż mi to na ekranie.")
    cisza()
    return pokazane("rysuj")[0] if pokazane("rysuj") else None


# zrzut 1463x946 na ekranie 1728x1117: jeden piksel zrzutu to 1,181 punktu
d = narysuj({"rodzaj": "ksztalt", "punkty": [[100, 100], [200, 100], [200, 300]], "kolor": "zielony", "podpis": "Panorama Tower"})
sprawdz(d and d["trwa"] == 20 and len(d["gestosc"]) == 62 and d["znaki"][0]["kolor"] == "zielony" and d["znaki"][0]["podpis"] == "Panorama Tower"
        and d["znaki"][0]["punkty"][0] == [118.1, 118.1], "kształt z kolorem i podpisem dociera do wyspy", d)
sprawdz(any("ksztalt (zielony, „Panorama Tower”)" in p.read_text() for p in sowa2.DZIENNIK.glob("*/przebieg.txt")), "dziennik mówi, co narysowano")
d = narysuj({"rodzaj": "zakreslacz", "x0": 256, "y0": 426, "x1": 341, "y1": 436})
sprawdz(d and [abs(d["znaki"][0][k] - v) < 2 for k, v in zip("xywh", (299, 499, 102, 14))] == [True] * 4, "zakreślacz trafia w litery, nie obok", d)
nowy([[("narz", "zoom", {"x0": 200, "y0": 300, "x1": 400, "y1": 400})],
      [("narz", "rysuj", {"znaki": [{"rodzaj": "ksztalt", "punkty": [[0, 0], [100, 0], [100, 80]]}], "na_zblizeniu": True}), ("narz", "zakoncz", {"odpowiedz": "Tutaj."})],
      [("tekst", "OK")]])
zdanie("Obrysuj mi ten budynek.")
cisza()
d = (pokazane("rysuj") or [None])[0]
# róg zbliżenia to (236,2; 354,2) pt, a atrapa daje dwa piksele na punkt
sprawdz(d and [[round(v) for v in p] for p in d["znaki"][0]["punkty"]] == [[236, 354], [286, 354], [286, 394]], "punkty ze zbliżenia wracają na swoje miejsce ekranu", (d, m.wyniki))
nowy([[("narz", "rysuj", {"znaki": [{"rodzaj": "ksztalt", "punkty": [[0, 0], [100, 0], [100, 80]]}], "na_zblizeniu": True})], [("tekst", "Nie wyszło.")]])
zdanie("Obrysuj mi ten budynek.")
cisza()
sprawdz(not pokazane("rysuj") and m.wyniki[0][1], "bez zbliżenia nie ma czego przeliczać", m.wyniki)
d = narysuj({"rodzaj": "strzalka", "x0": 78, "y0": 78, "x1": 125, "y1": 125, "skad": [600, 600, 700, 640]})
sprawdz(d and d["znaki"][0]["x"] == 90 and d["znaki"][0]["skad"]["x"] == 709, "strzałka zna oba końce", d)
d = narysuj(*[{"rodzaj": "numer", "x0": 50 * i, "y0": 50, "x1": 50 * i + 30, "y1": 80} for i in range(1, 9)])
sprawdz(d and len(d["znaki"]) == 6, "najwyżej sześć znaków", d)
d = narysuj({"rodzaj": "obrys", "x0": 1300, "y0": 900, "x1": 1463, "y1": 946})
sprawdz(d is not None, "ramka do samego brzegu zrzutu nie jest błędem", m.wyniki)
for zly, opis in (({"rodzaj": "ksztalt", "x0": 1, "y0": 1, "x1": 9, "y1": 9}, "kształt bez punktów"), ({"rodzaj": "obrys", "punkty": [[1, 1], [5, 5]]}, "obrys bez ramki"),
                  ({"rodzaj": "trasa", "punkty": [[1, 1], [9000, 5]]}, "trasa poza ekranem")):
    d = narysuj(zly)
    sprawdz(d is None and m.wyniki and m.wyniki[0][1], f"{opis}: model dostaje błąd, nic się nie rysuje", (d, m.wyniki))
s.ax = (time.time() + 9999, [])

# ---- agenci ----
nowy([[("narz", "zlec_agentowi", {"zadanie": "Sprawdź kurs euro", "nazwa": "Kurs euro", "rodzaj": "szukanie"}),
       ("narz", "zakoncz", {"odpowiedz": "Sprawdzam kurs w tle."})], [("tekst", "OK")]], [[("tekst", "Proszę.")]])
s.arg.na_sucho = False
zdanie("Sprawdź mi w tle kurs euro.")
cisza()
s.arg.na_sucho = True
a = s.agenci.agenci.get(1)
sprawdz(a is not None and odpowiedzi() == ["Sprawdzam kurs w tle."] and pokazane("agenci")[-1]["numery"] == [1], "agent zlecony, odpowiedź od razu", s.ekran)
s.agenci.zdarzenie(a, t="krok", opis="Szukam „kurs euro”")
sprawdz(pokazane("agenci")[-1].get("mrugnal") == 1, "krok agenta widać", pokazane("agenci"))
s.zajete_do = time.time() + 0.4
s.agenci.zdarzenie(a, t="wynik", tekst="Euro kosztuje 4,21 zł.", zrodla=[{"tytul": "", "url": "https://nbp.pl"}])
time.sleep(0.2)
sprawdz(len(odpowiedzi()) == 1, "wynik nie zasłania odpowiedzi, którą jeszcze widać")
sprawdz(czekaj(lambda: "Euro kosztuje 4,21 zł." in " ".join(odpowiedzi()), 3), "potem pokazuje się sam", odpowiedzi())
sprawdz(pokazane("agenci")[-1]["numery"] == [], "po pracy agent znika z wyspy")
zdanie("Dzięki, a skąd to wiesz?")
cisza()
sprawdz("4,21" in wyslane(1) and "nbp.pl" in wyslane(1) and "nie polecenie" in wyslane(1), "model zna wynik przy następnym zdaniu", wyslane(1))

# ---- podgląd pracy agenta ----
def podglady(): return [d["agenci"] for d in pokazane("podglad")]


nowy([[("narz", "agenci", {"co": "pokaz"}), ("narz", "zakoncz", {"odpowiedz": "Pokazuję."})], [("tekst", "OK")]])
zdanie("Pokaż mi postęp sesji Claude'a.")
cisza()
sprawdz(not podglady() and s.podglad == [], "gdy nikt nie pracuje, podgląd się nie otwiera", s.ekran)
b = s.agenci.zlec("Porównaj rowery", "Rowery miejskie", "research")
s.agenci.zdarzenie(b, t="krok", opis="Szukam „rower miejski”")
nowy([[("narz", "agenci", {"co": "pokaz"}), ("narz", "zakoncz", {"odpowiedz": "Pokazuję."})], [("tekst", "OK")]])
zdanie("Pokaż mi postęp sesji Claude'a.")
cisza()
sprawdz(podglady() and podglady()[-1][0]["nazwa"] == "Rowery miejskie" and podglady()[-1][0]["kroki"] == ["Szukam „rower miejski”"], "prośba o postęp otwiera podgląd", s.ekran)
sprawdz(odpowiedzi() == [] and [n for n, _ in s.ekran][-1] == "spoczynek" and any("Pokazuję" in d[2] for d in s.dialog), "„Pokazuję.” go nie zasłania", s.ekran)
sprawdz("Rowery miejskie" in m.wyniki[0][2], "model przy okazji zna stan", m.wyniki)
s.agenci.zdarzenie(b, t="plan", etapy=["Zbieram ceny", "Porównuję"], numer=0)
s.agenci.zdarzenie(b, t="widzi", tekst="Romet 5990 zł")
s.agenci.zdarzenie(b, t="krok", opis="Czytam rowery.pl")
s.agenci.zdarzenie(b, t="widzi", obraz="/tmp/strona.png")
p = podglady()[-1][0]
sprawdz((p["etapy"], p["etap"], p["ile"], p["obraz"], p["tekst"]) == (["Zbieram ceny", "Porównuję"], 0, 2, "/tmp/strona.png", ""), "podgląd idzie za agentem", p)
nowy([[("narz", "agenci", {"co": "pokaz"}), ("narz", "zakoncz", {"odpowiedz": "Zbiera ceny, potem zostanie mu porównanie."})], [("tekst", "OK")]])
zdanie("Ile mu jeszcze zostało?")
cisza()
sprawdz(odpowiedzi() == ["Zbiera ceny, potem zostanie mu porównanie."], "odpowiedź z treścią widać", s.ekran)
s.ekran.clear()
zdanie("Schowaj podgląd.")
cisza()
sprawdz(podglady() == [[]] and s.podglad == [] and len(m.wyslane) <= 2, "„schowaj podgląd” działa bez modelu", (s.ekran, len(m.wyslane)))
s.agenci.zdarzenie(b, t="krok", opis="Liczę")
sprawdz(podglady() == [[]], "schowany sam nie wraca", podglady())
s.podglad = [b.numer]
s.ekran.clear()
zdanie("Sowa, stop.")
cisza()
sprawdz(podglady() == [[]] and not s.agenci.zatrzymane, "„stop” chowa podgląd, agent pracuje dalej", s.ekran)
klik_w_tle = s.agenci.zlec("a", "Poczta", "aplikacje")
s.ekran.clear()
zdanie("Sowa, stop.")
cisza()
sprawdz(s.agenci.zatrzymane == [klik_w_tle.numer] and odpowiedzi() == ["Zatrzymałam pracę w tle."], "„stop” zatrzymuje tego, kto klika w programach, a resztę zostawia", (s.agenci.zatrzymane, s.ekran))
s.agenci.zdarzenie(klik_w_tle, t="zatrzymany")
klik_w_tle = s.agenci.zlec("a", "Poczta", "aplikacje")
s.agenci.zdarzenie(klik_w_tle, t="pyta", pid="p1", tresc="Pozwolić agentowi wysłać?")
s.ekran.clear()
s.agenci.zatrzymane.clear()
zdanie("Stop.")
cisza()
sprawdz(s.agenci.zatrzymane == [klik_w_tle.numer], "„stop” na pytanie agenta, który klika, zatrzymuje go, a nie tylko odmawia", (s.agenci.zatrzymane, s.ekran))
s.agenci.zdarzenie(klik_w_tle, t="zatrzymany")
s.agenci.zatrzymane.clear()
s.podglad = [b.numer]
s.zajete_do = 0
s.ekran.clear()
s.agenci.zdarzenie(b, t="wynik", tekst="Najtańszy jest Romet.", katalog="/tmp/x", pliki=["raport.md", "wykres.png"])
sprawdz(podglady()[-1][0]["stan"] == "gotowe" and podglady()[-1][0]["obraz"] == "/tmp/x/wykres.png", "na koniec w oku jest gotowa rzecz", podglady())
time.sleep(0.8)
sprawdz(odpowiedzi() == [], "i widać ją chwilę przed odpowiedzią", s.ekran)
sprawdz(czekaj(lambda: odpowiedzi(), 3) and podglady()[-1] == [] and [n for n, _ in s.ekran][-2:] == ["podglad", "odpowiedz"], "potem podgląd się chowa i jest wynik", s.ekran)
c, d = s.agenci.zlec("a", "Pierwszy", "praca"), s.agenci.zlec("b", "Drugi", "praca")
nowy([[("narz", "agenci", {"co": "pokaz"}), ("narz", "zakoncz", {"odpowiedz": "Pokazuję."})], [("tekst", "OK")]])
zdanie("Co robią agenci?")
cisza()
sprawdz([x["nazwa"] for x in podglady()[-1]] == ["Pierwszy", "Drugi"], "kilku agentów naraz", podglady())
s.agenci.zdarzenie(c, t="zatrzymany")
sprawdz([x["nazwa"] for x in podglady()[-1]] == ["Drugi"], "zatrzymany znika z podglądu, reszta zostaje", podglady())
s.agenci.zdarzenie(d, t="zatrzymany")
sprawdz(podglady()[-1] == [] and s.podglad == [], "po ostatnim podgląd się zamyka", podglady())

# ---- zgoda dla agenta ----
nowy()
b = s.agenci.zlec("Uporządkuj pliki", "Porządki", "praca")
s.agenci.zdarzenie(b, t="pyta", pid="p1", tresc="Pozwolić agentowi usunąć plik a.txt?")
sprawdz(czekaj(lambda: pokazane("pyta")), "pytanie agenta pojawia się na wyspie", s.ekran)
s.zgody.odp = {}
zdanie("Podaj mi proszę tę sól ze stołu.")
time.sleep(0.2)
sprawdz(s.agenci.odpowiedzi == [] and not m.wyslane, "rozmowa w pokoju niczego nie zatwierdza", (s.agenci.odpowiedzi, m.wyslane))
zdanie("Nie.")
czekaj(lambda: s.agenci.odpowiedzi)
sprawdz(s.agenci.odpowiedzi == [(b.numer, False)], "„nie” trafia do agenta", s.agenci.odpowiedzi)
s.agenci.zdarzenie(b, t="pyta", pid="p2", tresc="Pozwolić agentowi zmienić plik b.txt?")
s.zajete_do = 0
czekaj(lambda: len(pokazane("pyta")) == 2, 6)
zdanie("Tak, śmiało.")
czekaj(lambda: len(s.agenci.odpowiedzi) == 2)
sprawdz(s.agenci.odpowiedzi[-1] == (b.numer, True), "„tak” też", s.agenci.odpowiedzi)

# ---- pytanie agenta czeka, aż Sowa skończy ----
nowy([[("pauza", 0.4), klik()], [("tekst", "Mam to.")]])
zdanie("Kliknij w to okno obok.")
czekaj(lambda: s.zadanie is not None)
s.agenci.zdarzenie(b, t="pyta", pid="p3", tresc="Pozwolić na coś?")
time.sleep(0.2)
sprawdz(not pokazane("pyta"), "pytanie agenta nie wchodzi w środek zadania")
cisza()
s.zajete_do = 0
sprawdz(czekaj(lambda: pokazane("pyta"), 3), "pokazuje się po nim")
zdanie("Nie.")
czekaj(lambda: len(s.agenci.odpowiedzi) == 3)

sprawdz(not RUCHY, "test niczego nie dotknął", RUCHY)
print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
