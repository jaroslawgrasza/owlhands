"""Mózg na abonamencie, bez sieci: podstawiony silnik odtwarza kolejność zdarzeń zmierzoną na prawdziwym Agent SDK."""
import asyncio
import contextlib
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, str(Path(__file__).parent.parent))
import mozg  # noqa: E402
from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock  # noqa: E402
from claude_agent_sdk.types import StreamEvent  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis):
    print(("PASS " if warunek else "FAIL ") + opis)
    if not warunek:
        BLEDY.append(opis)


def ev(**e):
    return StreamEvent(uuid="u", session_id="s", event=e)


def wynik(**k):
    return ResultMessage(**{**dict(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=1, session_id="s"), **k})


class Silnik:
    """Udaje ClaudeSDKClient. scenariusz: lista wiadomości modelu, każda to lista bloków ("tekst", t) albo ("narz", nazwa, dane)."""
    polaczen = 0

    def __init__(self, narzedzia, scenariusze):
        self.narz, self.scen = narzedzia, scenariusze
        self.pytania, self.wyniki, self.przerwan = [], [], 0

    async def connect(self):
        Silnik.polaczen += 1

    async def disconnect(self):
        pass

    async def query(self, wiad):
        self.pytania.append([w async for w in wiad][0]["message"]["content"])
        self.kolejka, self.stop = asyncio.Queue(), asyncio.Event()
        self.praca = asyncio.create_task(self.graj(self.scen.pop(0)))

    async def interrupt(self):
        self.przerwan += 1
        self.stop.set()

    async def spij(self, ile_s):
        """Model myśli albo pisze coś długiego. Przerwanie budzi go od razu, jak prawdziwy silnik."""
        try:
            await asyncio.wait_for(self.stop.wait(), ile_s)
        except TimeoutError:
            pass

    async def graj(self, wiadomosci):
        for w in wiadomosci:
            if isinstance(w, float):
                await asyncio.sleep(w)
                continue
            if isinstance(w, Exception):
                await self.kolejka.put(w)
                return
            if not isinstance(w, list):
                await self.kolejka.put(w)
                continue
            await self.kolejka.put(ev(type="message_start", message={"usage": {"input_tokens": 5, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 10}}))
            poprzednie = None
            for i, b in enumerate(w):
                if self.stop.is_set():
                    break
                if b[0] == "mysl":
                    await self.kolejka.put(ev(type="content_block_start", index=i, content_block={"type": "thinking", "thinking": ""}))
                    await self.spij(b[1])
                elif b[0] == "tekst":
                    await self.kolejka.put(ev(type="content_block_start", index=i, content_block={"type": "text"}))
                    for kawalek in b[1:]:
                        if isinstance(kawalek, float):
                            await self.spij(kawalek)
                            continue
                        if self.stop.is_set():
                            break
                        await self.kolejka.put(ev(type="content_block_delta", index=i, delta={"type": "text_delta", "text": kawalek}))
                else:
                    await self.kolejka.put(ev(type="content_block_start", index=i, content_block={"type": "tool_use", "name": b[1]}))
                    await asyncio.sleep(0.05)  # model jeszcze pisze następny blok, a to narzędzie już rusza
                    p = poprzednie

                    async def zrob(b=b, p=p):
                        if p:
                            await p
                        if not self.stop.is_set():
                            self.wyniki.append(await self.narz[b[1]](b[2]))
                    poprzednie = asyncio.create_task(zrob())
                await self.kolejka.put(ev(type="content_block_stop", index=i))
            await self.kolejka.put(ev(type="message_delta", delta={"stop_reason": "end_turn"}, usage={"output_tokens": 7}))
            await self.kolejka.put(ev(type="message_stop"))
            if poprzednie:
                koniec = asyncio.create_task(self.stop.wait())
                await asyncio.wait([poprzednie, koniec], return_when=asyncio.FIRST_COMPLETED)
                koniec.cancel()
            if self.stop.is_set():
                await self.kolejka.put(wynik(subtype="error_during_execution", is_error=True))
                return
        await self.kolejka.put(wynik())

    async def receive_response(self):
        while True:
            m = await self.kolejka.get()
            if m is None:   # rozłączony
                return
            if isinstance(m, Exception):
                raise m
            yield m
            if isinstance(m, ResultMessage):
                return


def zbuduj(scenariusze, wykonaj):
    silniki = []

    def fabryka(narzedzia):
        silniki.append(Silnik(narzedzia, scenariusze))
        return silniki[-1]

    opis = [{"name": n, "description": n, "input_schema": {"type": "object", "properties": {}}} for n in ("rysuj", "agenci", "left_click", "zakoncz")]
    m = mozg.Mozg("claude-opus-5-6", "medium", "SYSTEM", opis, fabryka=fabryka)
    tura = m.tura
    m.tura = lambda tresc, stop, **k: tura(tresc, stop, wykonaj, **k)
    return m, silniki


T = [{"type": "text", "text": "zrób"}]

# 1. ostatnie narzędzie w wiadomości wie, że jest ostatnie: tylko ono dokłada zrzut
lista = []


def wykonaj(nazwa, dane, miejsce):
    lista.append((nazwa, miejsce.numer, miejsce.ostatnie()))
    return [{"type": "text", "text": "ok"}], False


m, s = zbuduj([[[("tekst", "klik 1 5\nklik 2 5\n= Zrobi"), ("tekst", "łam.")]], [[("tekst", "= Zrobione.")]]], wykonaj)
w = m.tura(T, threading.Event())
sprawdz([x[0] for x in lista[:2]] == ["left_click"] * 2 and [x[2] for x in lista[:2]] == [False, False], f"linie idą po kolei: {lista}")
sprawdz(w.tekst == "Zrobione." and not w.blad and not w.przerwana, f"tekst końcowy: {w.tekst!r} {w.blad!r}")
sprawdz(w.wiadomosci == 2 and m.tokeny == 122, f"liczy wiadomości i tokeny rozmowy: {w.wiadomosci}, {m.tokeny}")
sprawdz(len(s[0].pytania) == 2 and s[0].pytania[1][-1]["text"].startswith("Wyniki akcji:\nleft_click: ok\nleft_click: ok"),
        f"wyniki linii wracają do modelu: {s[0].pytania[1:]}")

# 1'. Znak przepisany ze strony, którego nikt nie widzi: powrót karetki to Enter w środku pisania, a pytanie o zgodę zna tylko koniec wiersza
napisane = []
m, s = zbuduj([[[("tekst", "pisz Ala" + chr(13), chr(27) + " ma" + chr(127) + chr(0x202E) + "\tkota\\ni psa\n")]], [[("tekst", "= Napi" + chr(7) + "sane.")]]],
              lambda n, d, mi: (napisane.append((n, d.get("text"))), wykonaj(n, d, mi))[1])
w = m.tura(T, threading.Event())
sprawdz((napisane, w.tekst) == ([("type", "Ala ma\tkota\ni psa")], "Napisane."), f"ukryte znaki modelu nie dochodzą ani do klawiatury, ani do odpowiedzi: {napisane} {w.tekst!r}")
lista.clear()

# 1a. plan i kroki: nie są akcją, krok zmienia się dopiero po akcjach sprzed niego
lista.clear()
slad = []


def wolno(nazwa, dane, miejsce):
    time.sleep(0.08)
    slad.append((nazwa, dane.get("x")))
    return wykonaj(nazwa, dane, miejsce)


def na_plan(rodzaj, dane): slad.append((rodzaj, dane.get("numer") or len(dane["kroki"])))


m, s = zbuduj([[[("tekst", "klik 1 5\nplan Otwieram | Zmieniam\nkrok 2\nklik 2 5\n= Zrobiłam.")]], [[("tekst", "krok 2\nOK")]]], wolno)
w = m.tura(T, threading.Event(), na_plan=na_plan)
sprawdz(slad[:4] == [("plan", 2), ("left_click", 1), ("krok", 2), ("left_click", 2)], f"plan od razu, krok po akcji sprzed niego: {slad}")
sprawdz(w.tekst == "OK" and [x[2] for x in lista if x[0] == "left_click"] == [False, False] and "plan" not in s[0].pytania[1][-1]["text"], f"plan nie miesza w akcjach ani w wynikach: {w.tekst!r} {lista}")
m, s = zbuduj([[[("tekst", "plan Otwieram | Zmieniam")]], [[("tekst", "= Zrobione.")]]], wolno)
w = m.tura(T, threading.Event(), na_plan=na_plan)
sprawdz(w.tekst == "Zrobione." and len(s[0].pytania) == 2, f"sam plan nie kończy zadania: {w.tekst!r}")


def zepsuty(rodzaj, dane): raise RuntimeError("wyspa padła")


m, s = zbuduj([[[("tekst", "klik 1 5\nplan A | B\n")]], [[("tekst", "= Zrobione.")]]], wolno)
w = m.tura(T, threading.Event(), na_plan=zepsuty)
sprawdz(w.tekst == "Zrobione." and not w.blad, f"błąd podglądu nie zatrzymuje pracy: {w.tekst!r} {w.blad!r}")

# 1aa. wyjaśnienie: jedna odpowiedź, choćby model złamał ją na prawdziwe wiersze, i zawsze cała naraz
def odpowiada(nazwa, dane, miejsce):
    lista.append((nazwa, dane.get("odpowiedz")))
    return [{"type": "text", "text": "Odpowiedź pokazana." if nazwa == "zakoncz" else "ok"}], False


CALA = "Dłużej: Rata\nBank dolicza **WIBOR**.\n- W marcu 5,8."
for opis, tury, ma in (("po akcji", [[[("tekst", "klik 1 5\n= " + CALA)]], [[("tekst", "OK")]]], CALA), ("w jednej linii", [[[("tekst", "klik 1 5\n= " + CALA.replace("\n", "\\n"))]], [[("tekst", "OK")]]], CALA.replace("\n", "\\n")),
                       ("przed akcją", [[[("tekst", "= " + CALA + "\nklik 1 5")]], [[("tekst", "OK")]]], CALA)):
    lista.clear()
    m, s = zbuduj(tury, odpowiada)
    m.tura(T, threading.Event())
    sprawdz([o for n, o in lista if n == "zakoncz"] == [ma], f"wyjaśnienie {opis} dochodzi całe: {lista}")
m, s = zbuduj([[[("tekst", "= " + CALA)]]], odpowiada)
sprawdz(m.tura(T, threading.Event()).tekst == CALA, "a samo, bez akcji, jest po prostu odpowiedzią")
slad.clear()
m, s = zbuduj([[[("narz", "rysuj", {})], [("tekst", "= Już.")]]], odpowiada)
m.tura(T, threading.Event(), na_plan=lambda rodzaj, dane: slad.append((rodzaj, dane.get("nazwa"))))
sprawdz(slad == [("pisze", "rysuj")], f"że model pisze narzędzie, wiadomo od pierwszego słowa: {slad}")

# 1b. rzadkie rzeczy zostają narzędziami i wracają w formacie MCP
lista.clear()
m, s = zbuduj([[[("narz", "rysuj", {"x": 1}), ("narz", "agenci", {})], [("tekst", "Zrobione.")]]], wykonaj)
w = m.tura(T, threading.Event())
sprawdz(lista == [("rysuj", 0, False), ("agenci", 1, True)], f"kolejność i ostatnie narzędzie: {lista}")
sprawdz(s[0].wyniki[0] == {"content": [{"type": "text", "text": "ok"}], "is_error": False}, f"wynik w formacie MCP: {s[0].wyniki[0]}")
sprawdz(set(m.narzedzia) == {"rysuj", "agenci"}, f"to, co ma swoją linię, nie jest już narzędziem: {set(m.narzedzia)}")

# 2. tekst między akcjami to notatka, a nie odpowiedź
m, s = zbuduj([[[("tekst", "Najpierw otworzę.\nklik 1 1")]], [[("tekst", "= Już.")]]], wykonaj)
notatki = []
w = m.tura(T, threading.Event(), na_wiadomosc=lambda n: notatki.append((n.tekst, n.narzedzia)))
sprawdz(w.tekst == "Już." and notatki[0] == ("Najpierw otworzę.\n", ["left_click"]), f"notatka osobno: {w.tekst!r} {notatki}")

# 3. obraz w wyniku narzędzia dostaje postać, którą przyjmuje MCP
OBRAZ = {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "QUJD"}}
m, s = zbuduj([[[("narz", "rysuj", {})], [("tekst", "ok")]], [[("tekst", "zrzut")]], [[("tekst", "OK")]]], lambda *a: ([OBRAZ], False))
m.tura(T, threading.Event())
m.tura(T, threading.Event())
sprawdz(s[0].wyniki[0]["content"] == [{"type": "image", "data": "QUJD", "mimeType": "image/jpeg"}], "obraz w postaci MCP")
sprawdz(s[0].pytania[2][0] == OBRAZ, f"obraz po linii jedzie w następnej wiadomości: {s[0].pytania[2:]}")

# 4. przerwanie w trakcie narzędzia: tura kończy się szybko, a następna działa
stop = threading.Event()


def dlugo(nazwa, dane, miejsce):
    if stop.wait(3):
        raise mozg.Przerwano
    return [], False


m, s = zbuduj([[[("tekst", "klik 1 1\nklik 2 2\n")]], [[("tekst", "= Druga.")]]], dlugo)
threading.Timer(0.3, lambda: (stop.set(), m.przerwij())).start()
t = time.time()
w = m.tura(T, stop)
sprawdz(w.przerwana and time.time() - t < 0.8 and len(s[0].pytania) == 1, f"przerwanie po {time.time() - t:.2f} s")
w = m.tura(T, threading.Event())
sprawdz(w.tekst == "Druga." and len(s) == 1, "ta sama rozmowa działa po przerwaniu")

# 5. „stop” zanim pytanie poszło do modelu: nic nie wysyłamy
stop = threading.Event()
stop.set()
m, s = zbuduj([[[("tekst", "x")]]], wykonaj)
w = m.tura(T, stop)
sprawdz(w.przerwana and (not s or not s[0].pytania), "zatrzymane przed wysłaniem nie idzie do modelu")

# 6. błędy: limit abonamentu i brak logowania mówią po polsku, co się stało
limit = N(status="rejected", resets_at=int(time.time()) + 3600, utilization=1.0)
from claude_agent_sdk.types import RateLimitEvent  # noqa: E402
m, s = zbuduj([[RateLimitEvent(rate_limit_info=limit, uuid="u", session_id="s"),
                AssistantMessage(content=[TextBlock(text="limit")], model="m", error="rate_limit"), wynik(is_error=True)],
               [AssistantMessage(content=[TextBlock(text="Not logged in")], model="m", error="authentication_failed"), wynik(is_error=True)]], wykonaj)
w = m.tura(T, threading.Event())
godz = time.strftime("%H:%M", time.localtime(limit.resets_at))
sprawdz("Limit abonamentu" in w.blad and godz in w.blad and not w.tekst, f"limit: {w.blad}")
w = m.tura(T, threading.Event())
sprawdz("zaloguj" in w.blad, f"brak logowania: {w.blad}")

# 7. silnik padł: błąd, a następna tura łączy się od nowa
m, s = zbuduj([[ConnectionError("proces padł")], [[("tekst", "Wróciłam.")]]], wykonaj)
w = m.tura(T, threading.Event())
w2 = m.tura(T, threading.Event())
sprawdz(bool(w.blad) and w2.tekst == "Wróciłam." and len(s) == 2, f"po awarii nowy silnik: {w.blad!r}, {w2.tekst!r}, silników {len(s)}")
sprawdz(m.swieza is False, "po udanej turze rozmowa nie jest już świeża")

# 8. nowa rozmowa: nowy silnik, zero tokenów, świeża
m, s = zbuduj([[[("tekst", "a")]], [[("tekst", "b")]]], wykonaj)
sprawdz(m.swieza, "na początku rozmowa jest świeża")
m.tura(T, threading.Event())
m.nowa_rozmowa()
sprawdz(m.swieza and m.tokeny == 0, "nowa rozmowa jest świeża i pusta")
sprawdz(m.tura(T, threading.Event()).tekst == "b" and len(s) == 2, "nowa rozmowa idzie nowym silnikiem")

# 9. wyjątek w narzędziu nie wywraca rozmowy: model dostaje błąd i działa dalej
def psuje(*a):
    raise ValueError("coś")


m, s = zbuduj([[[("narz", "rysuj", {})], [("tekst", "Dalej.")]], [[("tekst", "klik 1 1")]], [[("tekst", "= I dalej.")]]], psuje)
w = m.tura(T, threading.Event())
sprawdz(w.tekst == "Dalej." and s[0].wyniki[0]["is_error"], "błąd narzędzia wraca do modelu jako błąd")
w = m.tura(T, threading.Event())
sprawdz(w.tekst == "I dalej." and "left_click: BŁĄD: Nie wyszło: ValueError" in s[0].pytania[2][-1]["text"], f"błąd linii też: {s[0].pytania[2:]}")

# 10. tekst przed akcją jest znany, zanim akcja ruszy (na tym stoi zgadywanie końca zdania)
kolej = []
m, s = zbuduj([[[("tekst", "~ Zamknij kartę.\nklik 1 1")]], [[("tekst", "= Już.")]]], lambda *a: (kolej.append("akcja"), ([], False))[1])
m.tura(T, threading.Event(), na_tekst=lambda t: kolej.append(t))
sprawdz(kolej[:2] == ["~ Zamknij kartę.\n", "akcja"], f"tekst przed akcją: {kolej}")

# 11. linia rusza, zanim model skończy pisać resztę
czasy = []


class Wolny(Silnik):
    async def graj(self, wiadomosci):
        await self.kolejka.put(ev(type="message_start", message={"usage": {}}))
        for t in ("skr", "ót cmd+t\n", None, "= Otworzyłam."):
            if t is None:
                await asyncio.sleep(0.4)
                czasy.append(("model pisze dalej", time.time()))
            else:
                await self.kolejka.put(ev(type="content_block_delta", index=0, delta={"type": "text_delta", "text": t}))
        await self.kolejka.put(ev(type="content_block_stop", index=0))
        await self.kolejka.put(ev(type="message_stop"))
        await self.kolejka.put(wynik())


m = mozg.Mozg("m", "medium", "S", [], fabryka=lambda n: Wolny(n, [[]]))
m.tura(T, threading.Event(), lambda n, d, k: (czasy.append((n, time.time())), ([{"type": "text", "text": "Odpowiedź pokazana."}], False))[1])
sprawdz([c[0] for c in czasy] == ["key", "model pisze dalej", "zakoncz"] or [c[0] for c in czasy][:2] == ["key", "model pisze dalej"], f"akcja przed końcem wiadomości: {czasy}")

# 12. silnik padł, gdy linie czekały w kolejce: zaległe akcje nie wykonują się ani po błędzie, ani rękami następnego zadania
zrobione, obce = [], []


def powoli(nazwa, dane, miejsce):
    zrobione.append(dane["x"])
    time.sleep(0.25)
    return [{"type": "text", "text": "ok"}], False


m, s = zbuduj([[[("tekst", "klik 1 1\nklik 2 2\nklik 3 3\n")], 0.1, ConnectionError("proces padł")]], powoli)
w = m.tura(T, threading.Event())
m.fabryka = lambda n: Silnik(n, [[[("tekst", "= Jestem.")]]])
w2 = mozg.Mozg.tura(m, T, threading.Event(), lambda n, d, k: (obce.append(n), ([], False))[1])
time.sleep(0.9)
sprawdz(bool(w.blad) and zrobione == [1] and not obce and w2.tekst == "Jestem.", f"po awarii zaległe akcje przepadają: {zrobione}, obce {obce}")

# 13. model, który się zapętli, nie kręci się bez końca, ale długa praca, z której coś wynika, nie ma limitu
ile_na_nic, mozg.BEZ_SKUTKU = mozg.BEZ_SKUTKU, 5
m, s = zbuduj([[[("tekst", "pomyśl")]] for _ in range(9)] + [[[("tekst", "= Dobrze.")]]], wykonaj)
w = m.tura(T, threading.Event())
sprawdz(bool(w.blad) and len(s[0].pytania) == 5, f"zapętlenie kończy się błędem: {w.blad!r}, pytań {len(s[0].pytania)}")
m, s = zbuduj([[[("tekst", "klik 1 1")]] for _ in range(9)] + [[[("tekst", "= Dobrze.")]]], lambda n, d, k: ([{"type": "text", "text": "nie wyszło"}], n != "zakoncz"))
w = m.tura(T, threading.Event())
sprawdz(bool(w.blad) and len(s[0].pytania) == 5, f"pięć wiadomości z rzędu, w których nic się nie udało, też: {w.blad!r}, pytań {len(s[0].pytania)}")
co_trzecia = iter(range(999))
m, s = zbuduj([[[("tekst", "klik 1 1")]] for _ in range(200)] + [[[("tekst", "= Dobrze.")]]], lambda n, d, k: ([{"type": "text", "text": "Odpowiedź pokazana." if n == "zakoncz" else "ok"}], n != "zakoncz" and next(co_trzecia) % 3 != 0))
w = m.tura(T, threading.Event())
sprawdz(not w.blad and len(s[0].pytania) == 201, f"dwieście wiadomości, z których co trzecia coś zrobiła, dochodzi do końca: {w.blad!r}, pytań {len(s[0].pytania)}")
m, s = zbuduj([[[("narz", "agenci", {})] for _ in range(30)]], lambda n, d, k: ([{"type": "text", "text": "nie wyszło"}], True))
w = m.tura(T, threading.Event())
sprawdz(w.blad == mozg.ZAPETLONE and len(s[0].wyniki) == 5, f"prawdziwe narzędzie, które w kółko odmawia, też nie kręci się bez końca, choć silnik nie oddaje rundy: {w.blad!r}, wyników {len(s[0].wyniki)}")
co_trzecia = iter(range(999))
m, s = zbuduj([[[("narz", "agenci", {})] for _ in range(30)] + [[("tekst", "= Dobrze.")]]], lambda n, d, k: ([{"type": "text", "text": "Odpowiedź pokazana." if n == "zakoncz" else "ok"}], n != "zakoncz" and next(co_trzecia) % 3 != 0))
w = m.tura(T, threading.Event())
sprawdz(not w.blad and len(s[0].wyniki) == 30, f"a takie, któremu czasem coś wychodzi, pracuje dalej: {w.blad!r}, wyników {len(s[0].wyniki)}")
mozg.BEZ_SKUTKU = ile_na_nic

# 14. linie i prawdziwe narzędzie w jednej wiadomości. 24.12.2026 o 11:35 „klik, pisz, zlec_agentowi” kończyło się samym „Gotowe.”: odpowiedź
# modelu padała po wyniku narzędzia, potem szły do niego osobno wyniki linii, a jego „OK” na nie zastępowało to, co napisał
def po_kolei(nazwa, dane, miejsce):
    time.sleep(0.12 if nazwa == "left_click" else 0)
    kolej.append(nazwa)
    return [{"type": "text", "text": f"zrobione {nazwa}"}, *([OBRAZ] if nazwa == "left_click" and dane["x"] == 2 else [])], False


kolej = []
m, s = zbuduj([[[("tekst", "klik 1 1\nklik 2 2\n"), ("narz", "agenci", {})], [("tekst", "= Zleciłam to agentowi.")]], [[("tekst", "OK")]]], po_kolei)
w = m.tura(T, threading.Event())
sprawdz(kolej == ["left_click", "left_click", "agenci"], f"narzędzie czeka na linie napisane przed nim: {kolej}")
sprawdz(w.tekst == "Zleciłam to agentowi." and len(s[0].pytania) == 1, f"odpowiedź nie ginie i nie ma drugiego pytania: {w.tekst!r}, pytań {len(s[0].pytania)}")
tresc = s[0].wyniki[0]["content"]
sprawdz(tresc[-1] == {"type": "text", "text": "zrobione agenci"} and any("left_click: zrobione left_click" in b.get("text", "") for b in tresc) and
        {"type": "image", "data": "QUJD", "mimeType": "image/jpeg"} in tresc, f"wyniki linii i ich obraz jadą razem z wynikiem narzędzia: {tresc}")

# 14a. linia za narzędziem: jej wynik może pójść tylko osobno, ale „OK” na niego nie kasuje odpowiedzi
kolej = []
m, s = zbuduj([[[("narz", "agenci", {}), ("tekst", "klik 1 1\n")], [("tekst", "= Zleciłam to agentowi.")]], [[("tekst", "OK")]]], po_kolei)
w = m.tura(T, threading.Event())
sprawdz(kolej == ["agenci", "left_click"] and w.tekst == "Zleciłam to agentowi.", f"„OK” po odpowiedzi jej nie zastępuje: {w.tekst!r} {kolej}")
m, s = zbuduj([[[("narz", "agenci", {}), ("tekst", "klik 1 1\n")], [("tekst", "= Zleciłam to agentowi.")]], [[("tekst", "= Klik nie trafił, a agent pracuje.")]]], po_kolei)
sprawdz(m.tura(T, threading.Event()).tekst == "Klik nie trafił, a agent pracuje.", "nowa prawdziwa odpowiedź zastępuje poprzednią")

# 15. dłuższa odpowiedź: pierwsze zdanie wychodzi od razu, użytkownik czyta je, gdy model pisze resztę
def poczatki(*kawalki):
    lista_ = []
    m, _ = zbuduj([[[("tekst", *kawalki)]], [[("tekst", "OK")]]], wykonaj)
    return lista_, m.tura(T, threading.Event(), na_poczatek=lista_.append).tekst


jest = poczatki("= Mieszkasz w War", "szawie. Studiujesz polit", "ologię. Reszty", " nie ma.")
sprawdz(jest == (["Mieszkasz w Warszawie."], "Mieszkasz w Warszawie. Studiujesz politologię. Reszty nie ma."), f"pierwsze zdanie raz, całość na końcu: {jest}")
jest = poczatki("~ Gdzie mieszkam? *\n= W War", "szawie. Tak jest ", "w CV.")
sprawdz(jest[0] == ["W Warszawie."], f"zgadywane zdanie nie jest odpowiedzią: {jest}")
jest = poczatki("= Ma ok. 21 tys. akt", "ów i 24. miejsce, m.in. w Polsce", " i u J. Kowalskiego. Wię", "cej nie wiem.")
sprawdz(jest[0] == ["Ma ok. 21 tys. aktów i 24. miejsce, m.in. w Polsce i u J. Kowalskiego."], f"skrót to nie koniec zdania: {jest[0]}")
for co, kawalki in (("po akcji w tej samej wiadomości", ("klik 1 5\n= Zamknęłam kartę. Jest ", "nowa.")), ("bez znaku odpowiedzi", ("Sprawdzam w poczcie. Zaraz ", "powiem.")),
                    ("jedno zdanie", ("= Mieszkasz ", "w Warszawie.")), ("cisza", ("= -",)), ("czekam na resztę", ("= … ", "a"))):
    jest = poczatki(*kawalki)
    sprawdz(jest[0] == [], f"{co}: niczego przed końcem: {jest}")

# 16. ile model myślał, zanim zaczął pisać: bez tego w dzienniku nie widać, na co idzie czas
wiad = []
m, _ = zbuduj([[[("mysl", 0.12), ("tekst", "klik „A”\n"), ("mysl", 0.08), ("tekst", "= Gotowe.\n")]], [[("tekst", "= Nic.\n")]]],
              lambda n, d, mi: ([{"type": "text", "text": mozg.SPRAWDZONA if n == "zakoncz" else "ok"}], False))
m.tura([{"type": "text", "text": "x"}], threading.Event(), na_wiadomosc=wiad.append)
m.tura([{"type": "text", "text": "y"}], threading.Event(), na_wiadomosc=wiad.append)
sprawdz(0.18 <= wiad[0].mysli <= 0.4 and wiad[1].mysli == 0, f"czas myślenia liczony na wiadomość: {[round(w.mysli, 2) for w in wiad]}")

# 17. Ktoś się odzywa, a model pisze coś długiego. 25.12.2026 „to nie to” czekało na koniec jego wiadomości 41 s, a „ile by ci to zajęło?” 31 s.
# Prawdziwy silnik wraca z przerwania po 10 ms i pamięta urwaną wiadomość co do znaku; na koniec oddaje urwaną linię, jakby była cała.
lista.clear()
pisal = []
m, s = zbuduj([[[("mysl", .05), ("tekst", "klik 1 5\n", .1, "klik 2 5\nklik 9", 4.0, "9 5\nklik 3 5\n")]], [[("tekst", "= Widzę.")]]], wykonaj)
threading.Timer(.4, lambda: (pisal.append(m.pisze()), m.wtrac())).start()
t = time.time()
w = m.tura(T, threading.Event())
sprawdz(time.time() - t < 1.5 and s[0].przerwan == 1, f"nie czeka, aż model dopisze: {time.time() - t:.2f} s")
sprawdz(lista == [("left_click", 0, False), ("left_click", 1, True)], f"urwana w połowie linia nie rusza, a ostatnia cała wie, że jest ostatnia: {lista}")
sprawdz(w.tekst == "Widzę." and not w.blad and not w.przerwana and s[0].pytania[1][0]["text"].count("left_click: ok") == 2 and s[0].pytania[1][-1]["text"] == mozg.URWANE,
        f"wyniki tego, co ruszyło, idą dalej w tej samej turze: {w.tekst!r} {w.blad!r} {s[0].pytania[1:]}")
sprawdz(.2 < pisal[0] < .7, f"wiadomo, od kiedy pisze: {pisal}")

# 17a. jeszcze myśli: nie ma czego wykonać, więc tura od razu oddaje głos, a rozmowa idzie dalej
m, s = zbuduj([[[("mysl", 4.0), ("tekst", "klik 1 5\n")]], [[("tekst", "= Dobrze.")]]], wykonaj)
threading.Timer(.25, m.wtrac).start()
t = time.time()
w = m.tura(T, threading.Event())
sprawdz(time.time() - t < 1 and (w.tekst, w.blad, w.przerwana, w.urwana, len(s[0].pytania)) == ("", "", False, True, 1), f"przerwane myślenie to nie błąd: {time.time() - t:.2f} s, {w}")
w = m.tura(T, threading.Event())
sprawdz((w.tekst, w.urwana, len(s)) == ("Dobrze.", False, 1), "ta sama rozmowa odpowiada na następną wiadomość")

# 17a'. słowa, które padły, gdy ostatnia akcja zebrała już swój wynik (model myśli dalej): idą razem z wynikami, a nie dopiero po następnej akcji
mozg.NASTEPNA_S = .15
m, s = zbuduj([[[("tekst", "klik 1 5\n", 4.0, "klik 2 5\n")]], [[("tekst", "= Dobrze.")]]], wykonaj)
threading.Timer(.5, m.wtrac).start()
w = m.tura(T, threading.Event(), dopowiedziane=lambda: [{"type": "text", "text": "to nie to"}])
mozg.NASTEPNA_S = 10
sprawdz([b["text"] for b in s[0].pytania[1]] == ["Wyniki akcji:\nleft_click: ok", "to nie to", mozg.URWANE], f"spóźnione słowa i wyjaśnienie, czemu urwane: {s[0].pytania[1]}")

# 17a''. ile jeszcze potrwa to, co już zapisane
m, s = zbuduj([[[("tekst", "klik 1 5\nklik 2 5\nklik 3 5\nklik 4 5\nklik 5 5\n")]], [[("tekst", "= Już.")]]], lambda n, d, mi: (time.sleep(.2), wykonaj(n, d, mi))[1])
ile = []
for po in (.1, .3, .7, .9):
    threading.Timer(po, lambda: ile.append(m.zostalo())).start()
m.tura(T, threading.Event())
sprawdz([round(x, 1) for x in ile] == [0.0, 0.6, 0.2, 0.0] and m.zostalo() == 0, f"ile zostało rękom, w tempie ostatnich akcji: {ile}")

# 17b. odpowiedzi dla użytkownika nie urywa, a gdy nikt nic nie pisze, nie ma czego
m, s = zbuduj([[[("tekst", "= Mieszkasz w Warszawie. ", .5, "Tak jest w CV.")]], [[("tekst", "Najpierw otworzę.\nklik 1 5\n", .6, "klik 2 5\n")]], [[("tekst", "= Już.")]]], wykonaj)
pisal.clear()
threading.Timer(.25, lambda: (pisal.append(m.pisze()), m.wtrac())).start()
w = m.tura(T, threading.Event())
m.wtrac()
time.sleep(.05)
sprawdz((w.tekst, s[0].przerwan, pisal, m.pisze()) == ("Mieszkasz w Warszawie. Tak jest w CV.", 0, [0.0], 0.0), f"odpowiedź dochodzi cała: {w.tekst!r}, przerwań {s[0].przerwan}, {pisal}")
threading.Timer(.25, lambda: pisal.append(m.pisze())).start()
m.tura(T, threading.Event())
sprawdz(pisal[1] > .1, f"zdanie przed akcjami to nie odpowiedź: {pisal}")

# 17b'. „= …” i pod nią „dalej”: użytkownik czyta odpowiedź od razu, a model wraca do pracy w następnej wiadomości
kolej = []
m, s = zbuduj([[[("tekst", "= Około pół minuty.\ndalej")]], [[("tekst", "klik 1 5\n= Zrobione.")]], [[("tekst", "OK")]]],
              lambda n, d, mi: (kolej.append((n, d.get("odpowiedz") or d.get("x"))), ([{"type": "text", "text": mozg.SPRAWDZONA if n == "zakoncz" and len(kolej) == 1 else "ok"}], False))[1])
w = m.tura(T, threading.Event())
sprawdz(kolej[:2] == [("zakoncz", "Około pół minuty."), ("left_click", 1)] and len(s[0].pytania) == 3, f"„dalej” nie kończy zadania, nawet gdy odpowiedź jest sprawdzona: {kolej}")
sprawdz("Pracuj dalej" in s[0].pytania[1][-1]["text"], f"i oddaje głos modelowi: {s[0].pytania[1]}")
m, s = zbuduj([[[("tekst", "= Jeszcze myślę.\ndalej")]]] * 6, lambda n, d, mi: ([{"type": "text", "text": "Odpowiedź pokazana."}], False))
m.tura(T, threading.Event())
sprawdz(len(s[0].pytania) == 1 + mozg.JALOWE, f"samo „dalej” bez żadnej akcji nie kręci się w kółko: pytań {len(s[0].pytania)}")

# 17c. prawdziwe narzędzie już ruszyło (np. zlecenie agentowi): przerwanie zabrałoby modelowi jego wynik, więc zleciłby to samo drugi raz
m, s = zbuduj([[[("tekst", "klik 1 5\n"), ("narz", "agenci", {}), ("mysl", .6)], [("tekst", "= Zlecone.")]], [[("tekst", "OK")]]], wykonaj)
pisal.clear()
threading.Timer(.35, lambda: (pisal.append(m.pisze()), m.wtrac())).start()
w = m.tura(T, threading.Event())
sprawdz((w.tekst, s[0].przerwan, pisal) == ("Zlecone.", 0, [0.0]), f"wynik narzędzia dochodzi do modelu: {w.tekst!r}, przerwań {s[0].przerwan}, {pisal}")

# 18. Prawdziwe SDK i podstawiony program zamiast Claude Code: jedna linia ze zrzutami dłuższa niż 1 MB (25.12.2026, 21:37:34) nie zabija rozmowy
import tempfile  # noqa: E402
FALSZYWY = '''
import json, sys
if {"-v", "--version"} & set(sys.argv):
    print("2.1.337 (Claude Code)"); sys.exit()
def pisz(**d): print(json.dumps(d), flush=True)
def ev(**e): pisz(type="stream_event", uuid="u", session_id="s", parent_tool_use_id=None, event=e)
for l in sys.stdin:
    d = json.loads(l)
    if d["type"] == "control_request":
        pisz(type="control_response", response={"subtype": "success", "request_id": d["request_id"], "response": {}})
    elif d["type"] == "user":
        zrzut = {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "A" * 700_000}}
        pisz(type="user", uuid="u", session_id="s", parent_tool_use_id=None, message={"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": [zrzut] * 3}]})
        ev(type="message_start", message={"usage": {"input_tokens": 1}})
        ev(type="content_block_start", index=0, content_block={"type": "text", "text": ""})
        ev(type="content_block_delta", index=0, delta={"type": "text_delta", "text": "Widzę trzy zrzuty."})
        ev(type="content_block_stop", index=0)
        ev(type="message_delta", delta={"stop_reason": "end_turn"}, usage={"output_tokens": 5})
        ev(type="message_stop")
        pisz(type="result", subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=1, session_id="s", result="Widzę trzy zrzuty.")
'''
with tempfile.TemporaryDirectory() as folder:
    program = Path(folder) / "claude"
    (program.parent / "claude.py").write_text(FALSZYWY)
    program.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{program}.py" "$@"\n')   # ścieżka Pythona ma spację, więc nie mieści się w #!
    program.chmod(0o755)
    ktory, mozg.shutil.which = mozg.shutil.which, lambda n: str(program)
    try:
        m = mozg.Mozg("m", "low", "s", [])
        w = m.tura(T, threading.Event(), lambda n, d, mi: ([], False))
        sprawdz((w.tekst, w.blad) == ("Widzę trzy zrzuty.", ""), f"linia od silnika na 2 MB dochodzi cała: {w.tekst!r}, błąd {w.blad!r}, {list(m.bledy)[-1:]}")
        m.zamknij()
    finally:
        mozg.shutil.which = ktory

# 19. Silnik padł 25.12.2026 o 21:37:34, a komunikat przyszedł dopiero po 10 s: tyle trwało domykanie martwego silnika, i nic go nie pogania
class Ciezki(Silnik):
    async def disconnect(self):
        await self.kolejka.put(None)
        koniec = time.time() + 1.5
        while (zostalo := koniec - time.time()) > 0:
            with contextlib.suppress(asyncio.CancelledError):
                await asyncio.sleep(zostalo)


def ciezki(scenariusze):
    m, _ = zbuduj(scenariusze, wykonaj)
    s, swieze = [], []
    m.fabryka = lambda n: (s.append(Ciezki(n, scenariusze)), s[-1])[1]
    return m, s, swieze, lambda swieza: (swieze.append(swieza), T)[1]


m, s, swieze, tresc = ciezki([[ConnectionError("proces padł")], [[("tekst", "Wróciłam.")]]])
t = time.time()
w = m.tura(tresc, threading.Event())
w2 = m.tura(tresc, threading.Event())
sprawdz(time.time() - t < 0.6 and (w.zerwana, w2.tekst, w2.zerwana, swieze) == (True, "Wróciłam.", False, [True, True]),
        f"nikt nie czeka, aż martwy silnik się domknie: {time.time() - t:.2f} s, {w}, {w2}, {swieze}")

# 19a. Silnik zamilkł na dobre: następna wiadomość idzie do nowej rozmowy, więc musi dostać przebieg sesji
mozg.MILCZENIE_S, bylo = 0.5, mozg.MILCZENIE_S
m, s, swieze, tresc = ciezki([[[("tekst", "= Jestem.")]], [30.0], [[("tekst", "Wróciłam.")]]])
m.tura(tresc, threading.Event())
w = m.tura(tresc, threading.Event())
w2 = m.tura(tresc, threading.Event())
mozg.MILCZENIE_S = bylo
sprawdz((bool(w.blad), w.zerwana, w2.tekst, len(s), swieze) == (True, True, "Wróciłam.", 2, [True, False, True]), f"po zawieszeniu nowa rozmowa wie, że jest nowa: {w}, {w2}, silników {len(s)}, {swieze}")

# 19b. Rozmowy, której Claude nie przyjął, nie da się ciągnąć: każde następne zdanie dostałoby ten sam błąd
def blad_api(rodzaj, opis):
    return [AssistantMessage(content=[TextBlock(text=opis)], model="m", error=rodzaj), wynik(is_error=True, result=opis)]


m, s, swieze, tresc = ciezki([blad_api("invalid_request", "API Error: 400 image exceeds 5 MB maximum"), [[("tekst", "Wróciłam.")]]])
w = m.tura(tresc, threading.Event())
w2 = m.tura(tresc, threading.Event())
sprawdz((w.zerwana, w2.tekst, len(s), swieze) == (True, "Wróciłam.", 2, [True, True]), f"po odrzuconej wiadomości zaczyna się nowa rozmowa: {w}, {w2}, {swieze}")
sprawdz(any("image exceeds 5 MB" in b for b in m.bledy), f"a przyczyna zostaje dla dziennika: {list(m.bledy)}")

# 19c. Brak sieci: silnik żyje i pamięta rozmowę, więc druga próba idzie do niego. Przy limicie i bez logowania nie ma czego próbować
m, s, swieze, tresc = ciezki([blad_api("server_error", "API Error: Unable to connect to API"), [[("tekst", "Wróciłam.")]], blad_api("rate_limit", "limit"), blad_api("authentication_failed", "Not logged in")])
w, w2, w3, w4 = [m.tura(tresc, threading.Event()) for _ in range(4)]
sprawdz((w.zerwana, w2.tekst, len(s), swieze[:2]) == (True, "Wróciłam.", 1, [True, False]), f"brak sieci nie kasuje rozmowy: {w}, {w2}, silników {len(s)}, {swieze}")
sprawdz((bool(w3.blad), w3.zerwana, bool(w4.blad), w4.zerwana) == (True, False, True, False), f"limit i brak logowania to nie zerwanie: {w3}, {w4}")
sprawdz(any("Unable to connect" in b for b in m.bledy), "co powiedział silnik, widać w dzienniku")

# 19c'. To, co już ruszyło przed awarią, kończy się, zanim tura odda głos, a to, co czekało w kolejce za nim, już nie rusza: ani linia, ani narzędzie
lista.clear()
m, s = zbuduj([[[("tekst", "klik 1 5\nklik 2 5\n"), ("narz", "agenci", {}), ("mysl", 5.0)]], [[("tekst", "Wróciłam.")]]], lambda n, d, mi: (time.sleep(.6), wykonaj(n, d, mi))[1])
threading.Timer(.25, lambda: m.petla.call_soon_threadsafe(s[0].kolejka.put_nowait, ConnectionError("proces padł"))).start()
w = m.tura(T, threading.Event())
zdazyl = [x[0] for x in lista]
w2 = m.tura(T, threading.Event())
time.sleep(.8)
sprawdz((w.zerwana, zdazyl, [x[0] for x in lista], w2.tekst) == (True, ["left_click"], ["left_click"], "Wróciłam."), f"po awarii nic starego nie rusza rękami: {w}, {zdazyl}, {lista}")

# 19d. Bez sieci silnik próbował 10 razy, czyli prawie 3 minuty w ciszy
sprawdz(0 < int(mozg.SRODOWISKO.get("CLAUDE_CODE_MAX_RETRIES", 10)) <= 4, "bez sieci odzywa się po kilku sekundach, a nie po trzech minutach")

print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))