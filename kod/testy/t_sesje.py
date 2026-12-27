"""Wieści z sesji aplikacji Claude: czytanie jej plików (tu zmyślonych) i droga do notcha. Prawdziwych sesji test nie czyta."""
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

from atrapa import czekaj, zbuduj
import sesje_claude
from sesje_claude import PROGRAM, Sesje, Wiesc, cale, razem, skroc, zdania

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


class Claude:
    """Folder z plikami takimi, jakie pisze aplikacja Claude."""

    def __init__(self):
        self.dom = Path(tempfile.mkdtemp(prefix="sowa-sesje-"))
        self.stany, self.opisy, self.rozmowy = self.dom / "stany", self.dom / "opisy", self.dom / "rozmowy"
        (self.opisy / "konto" / "org").mkdir(parents=True)
        self.stany.mkdir()
        (self.rozmowy / "projekt").mkdir(parents=True)
        self.przod, self.ruch, self.t, self.zegar = "com.apple.Safari", 0.0, 1_000_000.0, 0
        self.s = Sesje(print, self.dom / "wylacznik", lambda: self.przod, lambda: self.ruch, self.stany, self.opisy, self.rozmowy)

    def ms(self, za=0.0): return int((self.t + za) * 1000)

    def stan(self, nr, stan, **pola):
        self.zapisz(self.stany / f"{nr}.json", {"pid": nr, "sessionId": f"r{nr}", "hostSessionId": f"local_{nr}", "entrypoint": "claude-desktop",
                                                "status": stan, "statusUpdatedAt": self.ms()} | pola)

    def opis(self, nr, **pola):
        plik = self.opisy / "konto" / "org" / f"local_{nr}.json"
        d = json.loads(plik.read_text()) if plik.exists() else {"title": f"Sesja numer {nr}", "lastFocusedAt": self.ms(-500)}
        self.zapisz(plik, {k: v for k, v in (d | pola).items() if v is not None})

    def zapisz(self, plik, d):
        plik.write_text(json.dumps(d))
        self.zegar += 1
        os.utime(plik, ns=(int(self.t * 1e9) + self.zegar,) * 2)

    def koniec_tury(self, nr, opis=None, pyta=None, **pola):
        """Tak wygląda plik po podsumowaniu tury, ok. 3 s po jej końcu."""
        tura = {"description": opis, **({"needsUser": pyta} if pyta else {})} if opis is not None else None
        self.opis(nr, **({"turnOpenAt": None, "lastTurnEdgeAt": self.ms(), "lastAssistantUuid": f"u{self.t}", "postTurnSummaryFor": f"u{self.t}",
                          "turnWrapUp": tura, "postTurnSummary": {"status_category": "completed"}} | pola))

    def pytanie(self, nr, nazwa, dane, odpowiedz=False):
        linie = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "a0", "name": "Bash", "input": {"description": "stare"}}]}},
                 {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "a0"}]}},
                 {"type": "assistant", "message": {"content": [{"type": "text", "text": "Pytam."}, {"type": "tool_use", "id": "a1", "name": nazwa, "input": dane}]}}]
        linie += [{"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "a1"}]}}] if odpowiedz else []
        (self.rozmowy / "projekt" / f"r{nr}.jsonl").write_text("\n".join(json.dumps(x) for x in linie) + "\n")

    def odpowiedz(self, nr, tekst, potem=""):
        linie = [{"type": "assistant", "message": {"content": [{"type": "text", "text": "Zaczynam."}, {"type": "tool_use", "id": "a0", "name": "Bash", "input": {}}]}},
                 {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "a0"}]}},
                 {"type": "assistant", "message": {"content": [{"type": "text", "text": tekst}]}},
                 {"type": "assistant", "isSidechain": True, "message": {"content": [{"type": "text", "text": "Agent wewnątrz sesji."}]}}, {"type": "host-row"}]
        linie += [{"type": "user", "message": {"content": potem}}] if potem else []
        (self.rozmowy / "projekt" / f"r{nr}.jsonl").write_text("\n".join(json.dumps(x) for x in linie) + "\n")

    def krok(self, za=1.0):
        self.t += za
        return [w.tekst for w in self.s.krok(self.t)]

    def tura(self, nr, **koniec):
        """Sesja popracowała i skończyła. Zwraca, co Sowa o tym mówi."""
        self.stan(nr, "busy")
        self.opis(nr, turnOpenAt=self.ms())
        wynik = self.krok()
        self.t += 60
        self.stan(nr, "idle")
        wynik += self.krok()
        self.koniec_tury(nr, **koniec)
        return wynik + self.krok()


# ---- koniec pracy ----
c = Claude()
c.stan(1, "idle"), c.koniec_tury(1, "Stara sprawa jest skończona.")
c.stan(2, "waiting", waitingFor="permission prompt"), c.opis(2)
sprawdz(c.krok() + c.krok(5), [], "na starcie nie mówi o tym, co już stało")
sprawdz(c.tura(1, opis="Mapa gotowa na gałęzi."), ["Sesja „Sesja numer 1” skończyła. Mapa gotowa na gałęzi."], "sesja skończyła: tytuł i zdanie o wyniku")
sprawdz(c.krok() + c.krok(30), [], "mówi o tym raz")
sprawdz(c.tura(1, opis="Kod sprawdzony, czeka na decyzję.", pyta="Zbudować węższą wersję?"), ["Sesja „Sesja numer 1” pyta: Zbudować węższą wersję?"], "sesja skończyła pytaniem")
sprawdz(c.tura(1, opis="Zmiana działa na kopii.", postTurnSummary={"status_category": "blocked", "asks_user": True, "needs_action": "Wgrać ją teraz do gry?"}),
        ["Sesja „Sesja numer 1” pyta: Wgrać ją teraz do gry?"], "pytanie jest tylko w ocenie tury")
sprawdz(c.tura(1, opis="Usunięto ok.", postTurnSummary={"asks_user": True, "needs_action": "35 GB?"}), ["Sesja „Sesja numer 1” czeka na Twoją odpowiedź."], "urywków zdań nie pokazuje")
sprawdz(c.tura(1, opis="Usunięto ok."), ["Sesja „Sesja numer 1” skończyła."], "urwany wynik: sam tytuł")
sprawdz(c.tura(1, opis="Buduje się.", postTurnSummary={"goes_on": True}), [], "sesja czeka na własną pracę w tle: cisza")
sprawdz(c.tura(1, opis="Coś tam zrobione.", interruptedAwaitingPerson=True), [], "zatrzymał ją użytkownik: cisza")
c.opis(1, interruptedAwaitingPerson=None)
sprawdz(c.tura(1, opis=None, postTurnSummary={"status_category": "failed", "status_detail": "Skończył się limit planu"}),
        ["Sesja „Sesja numer 1” stanęła na błędzie. Skończył się limit planu."], "błąd")

c.odpowiedz(1, "Usunąłem dwa archiwa i **zbędne** zdjęcia. Jest 39 GB.\n\n- Zdjęcia: ok. 13 GB.\n\nZamienić 8 kopii na klony, żeby zwolnić ok. 35 GB?")
sprawdz(c.tura(1, opis="Usunięto ok."), ["Sesja „Sesja numer 1” skończyła. Usunąłem dwa archiwa i zbędne zdjęcia."], "urwany wynik: pierwsze zdanie odpowiedzi")
sprawdz(c.tura(1, opis=None, postTurnSummary={"status_detail": "Two archives removed"}), ["Sesja „Sesja numer 1” skończyła. Usunąłem dwa archiwa i zbędne zdjęcia."],
        "notka po angielsku przegrywa z odpowiedzią po polsku")
sprawdz(c.tura(1, opis="Usunięto ok.", postTurnSummary={"asks_user": True, "needs_action": "35 GB?"}),
        ["Sesja „Sesja numer 1” pyta: Zamienić 8 kopii na klony, żeby zwolnić ok. 35 GB?"], "urwane pytanie: całe z odpowiedzi")
c.odpowiedz(1, "Gotowe, działa.", potem="a teraz zrób to samo w drugim folderze")
sprawdz(c.tura(1, opis=None), ["Sesja „Sesja numer 1” skończyła."], "starej odpowiedzi sprzed nowego polecenia nie bierze")
c.odpowiedz(1, "")

c.stan(1, "busy"), c.krok(), c.stan(1, "idle"), c.opis(1, turnOpenAt=c.ms())
sprawdz(c.krok() + c.krok(10), [], "bez podsumowania chwilę czeka")
sprawdz(c.krok(10), ["Sesja „Sesja numer 1” skończyła."], "nie doczekała się: mówi sam tytuł")
c.stan(1, "busy"), c.krok(), c.stan(1, "idle"), c.krok(), c.stan(1, "busy")
sprawdz(c.krok() + c.krok(40), [], "ruszyła dalej, zanim Sowa się odezwała: cisza")

# ---- pytania w środku pracy ----
c = Claude()
c.stan(1, "busy"), c.opis(1), c.krok()
c.stan(1, "waiting", waitingFor="input needed"), c.pytanie(1, "AskUserQuestion", {"questions": [{"question": "Który kolor?"}, {"question": "Jaki rozmiar?"}]})
sprawdz(c.krok(), [], "pytanie dopiero się pojawiło")
sprawdz(c.krok(2), ["Sesja „Sesja numer 1” pyta: Który kolor?"], "wybór w środku pracy: treść pytania")
sprawdz(c.krok(60), [], "nie powtarza go")
c.stan(1, "busy"), c.krok()
c.stan(1, "waiting", waitingFor="permission prompt"), c.pytanie(1, "Bash", {"command": "rm -rf build", "description": "Usuwa folder build"})
sprawdz(c.krok() + c.krok(2), ["Sesja „Sesja numer 1” prosi o zgodę: Usuwa folder build."], "zgoda: na co")
c.stan(1, "busy"), c.krok(), c.stan(1, "waiting", waitingFor="permission prompt"), c.pytanie(1, "Agent", {"description": "Szukanie plików"})
sprawdz(c.krok() + c.krok(2), ["Sesja „Sesja numer 1” czeka na Twoją zgodę."], "zgoda dla agenta wewnątrz sesji: bez zgadywania")
c.stan(1, "busy"), c.krok(), c.stan(1, "waiting", waitingFor="permission prompt"), c.pytanie(1, "ExitPlanMode", {"plan": "1. Mapa"})
sprawdz(c.krok() + c.krok(2), ["Sesja „Sesja numer 1” pyta: czy plan jest dobry?"], "plan do przyjęcia")
c.stan(1, "busy"), c.krok(), c.stan(1, "waiting", waitingFor="permission prompt"), c.krok(), c.stan(1, "busy")
sprawdz(c.krok() + c.krok(5), [], "zgoda, która rozstrzygnęła się sama: cisza")
c.pytanie(1, "Bash", {"description": "Usuwa folder build"}, odpowiedz=True)
sprawdz(c.s.o_co_pyta("r1"), ("", ""), "pytanie z odpowiedzią już nie czeka")

# ---- kiedy milczeć ----
c = Claude()
c.stan(1, "idle"), c.opis(1), c.stan(2, "idle"), c.opis(2, lastFocusedAt=c.ms(-9000)), c.krok()
c.przod = PROGRAM
sprawdz(c.tura(1, opis="Wszystko gotowe do wgrania."), [], "patrzy właśnie na tę sesję: cisza")
sprawdz(c.tura(2, opis="Wszystko gotowe do wgrania."), ["Sesja „Sesja numer 2” skończyła. Wszystko gotowe do wgrania."], "patrzy na inną sesję: mówi")
c.przod = "com.apple.Safari"
sprawdz(c.tura(1, opis="Wszystko gotowe do wgrania."), ["Sesja „Sesja numer 1” skończyła. Wszystko gotowe do wgrania."], "Claude nie jest z przodu: mówi")
c.stan(3, "busy", entrypoint="sdk-py"), c.stan(4, "busy", hostSessionId=None), c.krok(), c.stan(3, "idle", entrypoint="sdk-py"), c.stan(4, "idle", hostSessionId=None)
sprawdz(c.krok() + c.krok(30), [], "sama Sowa, jej agenci i wtyczki to nie sesje użytkownika")
c.s.wlacz(False)
sprawdz(c.tura(1, opis="Wszystko gotowe do wgrania."), [], "wyłączone")
c.s.wlacz(True)
sprawdz(c.krok(30), [], "po włączeniu nie wraca do starych")
(c.stany / "1.json").write_text('{"pid": 1, "sta')
sprawdz(c.krok(), [], "plik zapisany do połowy nie przeszkadza")
c.stan(1, "idle"), c.stan(5, "busy"), c.krok(), (c.stany / "5.json").unlink()
sprawdz(c.krok() + c.krok(60), [], "sesja zamknięta w trakcie pracy: cisza")
c.stan(6, "busy"), c.krok(), c.stan(6, "idle")
sprawdz(c.krok() + c.krok(21), ["Sesja „bez tytułu” skończyła."], "bez opisu z aplikacji też sobie radzi")

c = Claude()
for nr in (1, 2):
    c.stan(nr, "busy"), c.opis(nr)
c.krok()
c.t += 60
c.stan(1, "idle"), c.koniec_tury(1)
c.opis(1, turnWrapUp="Mapa gotowa.")   # po aktualizacji aplikacji: napis tam, gdzie był słownik
c.stan(2, "idle"), c.koniec_tury(2, "Testy przechodzą bez błędów.")
powiedziane = []
for _ in range(30):
    try:
        powiedziane += c.krok()
    except Exception as blad:  # noqa: BLE001  (w_tle robi to samo: wypisuje raz i próbuje za sekundę)
        ostatni = blad
sprawdz([t for t in powiedziane if "numer 2" in t], ["Sesja „Sesja numer 2” skończyła. Testy przechodzą bez błędów."], "plik jednej sesji w nowym kształcie nie ucisza pozostałych")
c = Claude()
c.stan(1, "busy"), c.opis(1), c.stan(2, "busy"), c.opis(2, spawnedFrom={"sessionId": "local_1", "sideSession": True, "wakeParent": True}), c.krok()
c.t += 60
c.stan(2, "idle"), c.koniec_tury(2, "Zbadane.")
sprawdz(c.krok(), [], "sesja pomocnicza, której wynik zbiera pracująca sesja główna, nie zawraca głowy")
c.stan(1, "idle"), c.koniec_tury(1, "Mapa gotowa na gałęzi.")
sprawdz(c.krok(), ["Sesja „Sesja numer 1” skończyła. Mapa gotowa na gałęzi."], "za to główna mówi sama")

# ---- nie było go przy Macu ----
c = Claude()
for nr in (1, 2, 3, 4, 5):
    c.opis(nr), c.stan(nr, "busy")
c.krok()
w = [Wiesc(f"local_{nr}", f"Praca {nr}", "pyta" if nr == 3 else "koniec", "", c.s.sesje[f"local_{nr}"].kiedy) for nr in (1, 2, 3, 4, 5)]
c.s.pokazane(w[:1])
sprawdz(c.s.przegapione, [], "siedzi przy Macu: nie ma czego powtarzać")
c.ruch = 300
c.s.pokazane(w), c.s.pokazane(w[:1])
sprawdz(c.s.po_powrocie(), [], "dalej go nie ma")
c.ruch = 1
sprawdz(razem(c.s.po_powrocie()), "Gdy Cię nie było: „Praca 3” o coś pyta, „Praca 1” skończyła, „Praca 2” skończyła i jeszcze 2.", "po powrocie: najpierw to, co czeka")
sprawdz(c.s.po_powrocie(), [], "tylko raz")
c.ruch = 300
c.s.pokazane(w[:2])
c.t += 100
c.opis(1, lastFocusedAt=c.ms())
c.ruch = 1
sprawdz([x.tytul for x in c.s.po_powrocie()], ["Praca 2"], "co już obejrzał, tego nie powtarza")

# ---- słowa ----
sprawdz(skroc("Ultra realistyczna mapa dużego miasta", 20), "Ultra realistyczna…", "tytuł cięty na całym słowie")
sprawdz([bool(cale(x)) for x in ("Mapa jest gotowa.", "Usunięto ok.", "Zmierzono m.in.", "", None)], [True, False, False, False, False], "urywki")

sprawdz(zdania("## Wynik\n1. Sowa [działa](http://a.pl/x) od 19:27. Reszta m.in. czeka.\n```bash\nls. Tak\n```\nWgrać?"),
        ["Wynik", "Sowa działa od 19:27.", "Reszta m.in. czeka.", "Wgrać?"], "zdania bez formatowania i kodu")

# ---- droga do notcha ----
c = Claude()
c.stan(1, "idle"), c.opis(1), c.krok()
s = zbuduj()
s.arg.na_sucho = False
s.sesje.stany, s.sesje.opisy, s.sesje.rozmowy, s.sesje.z_przodu, s.sesje.od_ruchu = c.stany, c.opisy, c.rozmowy, lambda: c.przod, lambda: c.ruch
s.sesje.krok(c.t)


def w_notchu(): return [d["tekst"].replace(chr(160), " ") for t, d in s.ekran if t == "odpowiedz"]


def wiesc(rodzaj="koniec", tresc="Mapa gotowa."): return Wiesc("local_1", "Mapa miasta", rodzaj, tresc, s.sesje.sesje["local_1"].kiedy)


s.sesje.na_wiesc([wiesc()])
sprawdz(czekaj(lambda: w_notchu() == ["Sesja „Mapa miasta” skończyła. Mapa gotowa."]), True, "wieść jest w notchu")
sprawdz(s.zajete_do > time.time() + 2, True, "notch jest zajęty, aż da się ją przeczytać")
s.sesje.na_wiesc([wiesc("pyta", "Wgrać ją teraz?")])
time.sleep(.3)
sprawdz(len(w_notchu()), 1, "następna czeka, aż poprzednia zniknie")
s.zajete_do = 0
sprawdz(czekaj(lambda: w_notchu()[-1] == "Sesja „Mapa miasta” pyta: Wgrać ją teraz?"), True, "potem się pokazuje")
sprawdz(czekaj(lambda: [p for p in s.przypisy if "Mapa miasta" in p] == [wiesc("pyta", "Wgrać ją teraz?").dla_modelu]), True, "model dostaje tylko najnowszą wieść o sesji")
sprawdz(s.odpowiada_sowie("tak"), "", "„tak” rzucone w pokoju nie jest odpowiedzią dla sesji")
s.zajete_do, s.mowi_do = 0, time.time() + .6
s.sesje.na_wiesc([wiesc(tresc="Trzecia sprawa gotowa.")])
time.sleep(.3)
sprawdz(len(w_notchu()), 2, "gdy ktoś mówi, Sowa się nie wtrąca")
sprawdz(czekaj(lambda: len(w_notchu()) == 3), True, "odzywa się, gdy skończy")
s.zajete_do = time.time() + .4
s.sesje.na_wiesc([wiesc(tresc="Czwarta sprawa gotowa.")])
c.opis(1, lastFocusedAt=c.ms(60))
time.sleep(.8)
sprawdz(len(w_notchu()), 3, "obejrzał ją sam, zanim notch się zwolnił: cisza")
c.opis(1, lastFocusedAt=0)
s.mozg.scenariusz[:] = [[[("narz", "wiesci_z_sesji", {"wlacz": False})], [("tekst", "Nie będę już o nich mówić.")]]]
z = s.wykonaj_zadanie("nie mów mi o sesjach", time.time())
z.gotowe.wait(5)
sprawdz((s.sesje.wlaczone, s.mozg.wyniki[-1][1]), (False, False), "wyłącza się głosem")
sprawdz("Trzecia sprawa gotowa." in str(s.mozg.wyslane), True, "przypis dotarł do modelu razem z poleceniem")
s.zajete_do = 0
ile = len(w_notchu())
s.sesje.na_wiesc([wiesc()])
time.sleep(.3)
sprawdz(len(w_notchu()), ile, "wyłączone: nic nie pokazuje")
s.sesje.wlacz(True)

# ---- wątek ----
koniec, dostane = threading.Event(), []
sesje_claude.CO_ILE_S = .02
s.sesje.na_wiesc = dostane.append
s.sesje.krok = lambda t: 1 / 0
threading.Thread(target=s.sesje.w_tle, args=(koniec,), daemon=True).start()
time.sleep(.2)
del s.sesje.krok
c.t = time.time()
c.stan(1, "busy")
time.sleep(.2)
c.t += 1
c.stan(1, "idle"), c.koniec_tury(1, "Wątek przeżył błąd.")
sprawdz(czekaj(lambda: [w.tekst for x in dostane for w in x] == ["Sesja „Sesja numer 1” skończyła. Wątek przeżył błąd."]), True, "błąd w jednym spojrzeniu nie kończy pilnowania")
koniec.set()

print(f"\n{'WSZYSTKO DOBRZE' if not BLEDY else 'BŁĘDY: ' + '; '.join(BLEDY)}")
sys.stdout.flush()
os._exit(bool(BLEDY))
