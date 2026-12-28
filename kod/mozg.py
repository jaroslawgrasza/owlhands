"""Mózg Sowy na abonamencie: jedna stała rozmowa z Claude przez Agent SDK, na zwykłym logowaniu Claude Code (bez klucza API).

Silnik pamięta rozmowę sam, więc wysyłamy tylko to, co nowe. Ręce zostają po naszej stronie: model widzi je jako narzędzia,
a każde wywołanie wraca tutaj do funkcji wykonaj(). Zmierzone na prawdziwym silniku (22.12.2026):
narzędzia idą po kolei, pierwsze rusza, zanim model skończy pisać następne; przerwanie wraca po ok. 10 ms, a rozmowa
zostaje cała i model wie, co się wykonało.
"""

import asyncio
import collections
import concurrent.futures
import contextlib
import os
import re
import shutil
import statistics
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

import jezyk
import linie
import priorytet
import siec
import wysilek
from jezyk import t, wg

BEZ_SKUTKU = 12   # tyle wiadomości z rzędu, z których nic nie wyszło, kończy polecenie. Ile ich jest razem, nie ma znaczenia: 27.12.2026 limit zatrzymał dema w połowie
SPRAWDZONA = "Odpowiedź pokazana i sprawdzona."  # wynik „= …”, po którym nie ma już o co pytać modelu
CZEKA = "Odpowiedź czeka: pokaże się, gdy zobaczysz, że cel jest osiągnięty, i odpiszesz samo OK."
UCISZ_S = 5       # tyle ma na zamilknięcie, gdy go przerywamy; potem uważamy, że padł
NASTEPNA_S = 10   # tyle ostatnia zapisana akcja czeka na to, czy model dopisze po niej następną; potem i tak bierze zrzut
LINIA_NAJWIEKSZA = 32 * 1024 * 1024  # silnik odsyła każdą wiadomość w jednej linii, razem ze zrzutami. Domyślny 1 MB to trzy zrzuty: 25.12.2026 zabrał całe zadanie
ZAPAS_S = 60      # tyle stoi silnik uruchomiony na zapas, zanim sam się położy
MILCZENIE_S = 45  # tyle bez żadnego znaku od silnika (i bez pracującego narzędzia) znaczy, że się zawiesił
URWANE = ("Twoją ostatnią wiadomość urwał program, żeby te słowa nie czekały, aż ją dopiszesz. To nie „stop”: z tamtej wiadomości zrobione jest tylko to, "
          "co widać w wynikach akcji. Gdy te słowa niczego nie zmieniają, zrób resztę teraz.")
DALEJ = "Pracuj dalej: zrób resztę polecenia."   # po linii „dalej”
NIC_NIE_ROBI = {"pomyśl", "plan", "widget", "zakoncz"}
ZAPETLONE = t("To zadanie się zapętliło, więc je przerwałam.")
JALOWE = 2        # tyle wiadomości z rzędu może się skończyć na „dalej” bez żadnej akcji
SAMO_OK = re.compile(r"\W*(?:ok)?\W*", re.I)  # zdanie dla programu, nie dla użytkownika: nie może zastąpić prawdziwej odpowiedzi
# Słowo, po którym następne zaczyna się wielką literą. Czy to koniec zdania, mówi dopiero konczy_zdanie(): razem w jednym wyrażeniu trwało to
# pół sekundy na każdym kawałku odpowiedzi, w której był adres na 800 znaków (24.12.2026).
PRZED_WIELKA = re.compile(r"""(?<!\S)(\S+)\s+(?=[^\sa-z""" + wg(pl="ąćęłńóśźż", en="", es="áéíóúüñ") + "])")
SKROTY = set(wg(pl="ok np nr ul al pl os godz tj tzn tzw m.in dr prof św im art ust pkt str min sek gen inż mgr tel zob por tys mln mld r w itd itp s wg ks",
                en="mr mrs ms dr prof st mt sr jr rev gen sen rep gov capt lt sgt vs e.g i.e eg ie etc approx dept est inc ltd corp co bros ave blvd rd apt fig vol p pp ed min sec hr hrs a.m p.m u.s u.k d.c ph.d nos jan feb mar apr jun jul aug sep sept oct nov dec",
                es="sr sra srta sres dr dra dres prof profa d dña ud uds vd vds av avda c ctra pza núm nº n.º n.ª pág págs p pp art cap vol fig ed tel ext aprox máx mín min seg h etc ej p.ej vs st sta sto gral ing lic arq cía s.a s.l ee.uu a.m p.m a.c d.c").split())


def konczy_zdanie(slowo: str) -> bool:
    """Kropka, pytajnik albo wykrzyknik na końcu, który nie należy do skrótu, liczby porządkowej ani inicjału."""
    bez = slowo.rstrip('”")»')
    rdzen = bez.rstrip(".!?…")
    if rdzen == bez or not re.search(r"[^\W_]", rdzen):
        return False
    rdzen, kropka = rdzen.lstrip('„"(“«¿¡'), bez[len(rdzen)] == "."
    return not (rdzen.lower() in SKROTY or kropka and re.fullmatch(r"\d{1,2}|[^\W\d_]", rdzen))


# Silnik używa tego, na co człowiek sam zalogował Claude Code (plan albo konto Console). Klucz odziedziczony przypadkiem po terminalu przestawiłby go na
# płatne API, więc własny klucz podaje się osobną zmienną.
SRODOWISKO = {"ANTHROPIC_API_KEY": os.environ.get("OWLHANDS_ANTHROPIC_API_KEY", ""), "ANTHROPIC_AUTH_TOKEN": "", "ANTHROPIC_BASE_URL": "", "ENABLE_TOOL_SEARCH": "false",
              "DISABLE_AUTOUPDATER": "1",
              "CLAUDE_CODE_MAX_RETRIES": "3"}   # domyślne 10 prób to bez sieci prawie 3 minuty ciszy; po trzech (ok. 4 s) Sowa sama próbuje jeszcze raz


def zrobione(akcje: list[str], ile: int = 8) -> str:
    """Ostatnie akcje do przypisu dla modelu. Nazwy i adresy są z ekranu, więc nie mogą wyglądać jak słowa programu."""
    reszta = f" (i jeszcze {len(akcje) - ile} wcześniejszych)" if len(akcje) > ile else ""
    return "; ".join(re.sub(r"[\[\]]", "", " ".join(a.split()))[:120] for a in akcje[-ile:]) + reszta


class Przerwano(Exception):
    """Zadanie zatrzymane; narzędzie nic nie zrobiło."""


@dataclass
class Wiadomosc:
    """Jedna wiadomość modelu: co napisał i po jakie narzędzia sięgnął."""
    tekst: str = ""
    narzedzia: list[str] = field(default_factory=list)
    wola: bool = False    # sięgnął po prawdziwe narzędzie, a nie tylko po linie tekstu
    plan: bool = False    # była linia „plan” albo „krok”: to zapowiedź dla użytkownika, nie akcja
    odpowiedz: str = ""   # linia „= …” napisana, zanim wiadomo było, czy po niej coś jeszcze będzie
    zaczeta: bool = False # pierwsze zdanie tej odpowiedzi już poszło na wyspę
    mysli: float = 0.0    # ile sekund model myślał, zanim coś napisał
    mysli_od: float = 0.0
    dluga: bool = False   # „= Dłużej: …”: dalsze zwykłe linie to jej ciąg dalszy, choć miały być w jednej
    widget: bool = False  # była linia widgetu (tablica.py): to też zapowiedź, ale sama wystarcza za odpowiedź
    wejscie: int = 0
    z_pamieci: int = 0
    wyjscie: int = 0


@dataclass
class Tura:
    tekst: str = ""       # odpowiedź końcowa; tekst między akcjami trafia do na_wiadomosc
    blad: str = ""        # zdanie dla użytkownika
    przerwana: bool = False
    zerwana: bool = False # zawiódł silnik albo sieć: ta sama wiadomość wysłana jeszcze raz może się udać
    dluga: bool = False   # rozmowa urosła ponad miarę i program urwał ją przed następną wiadomością: resztę zadania weźmie nowa
    urwana: bool = False  # program urwał wiadomość, zanim cokolwiek z niej ruszyło: rozmowa czeka na słowa użytkownika
    wiadomosci: int = 0
    wprost: bool = False  # ta odpowiedź przyszła linią „= …”, a nie luźnym zdaniem
    cicho: bool = False   # samo „nie czekaj” i „-”: nie ma o co pytać modelu drugi raz
    widget: bool | None = None   # None: nie było linii widgetu; prawda: jest w nim już coś do zobaczenia, a nie sam tytuł


class Miejsce:
    """Gdzie w wiadomości modelu stoi to narzędzie. Zrzut ekranu dokłada tylko ostatnie: wcześniejsze zaraz i tak się zdezaktualizują."""

    def __init__(self, mozg: "Mozg", numer: int):
        self.mozg, self.numer, self.wiadomosc = mozg, numer, mozg.numer_wiadomosci

    def ostatnie(self) -> bool:
        """Czeka, aż model zacznie następne narzędzie albo skończy wiadomość; zwykle to już wiadomo."""
        m = self.mozg
        with m.zmiana:
            m.zmiana.wait_for(lambda: m.zaczete > self.numer + 1 or m.cala or m.numer_wiadomosci != self.wiadomosc, timeout=NASTEPNA_S)
            return m.zaczete <= self.numer + 1


def do_mcp(bloki: list[dict]) -> list[dict]:
    """Treść w postaci API na treść w postaci MCP: różnią się tylko zapisem obrazu."""
    return [{"type": "image", "data": b["source"]["data"], "mimeType": b["source"]["media_type"]} if b["type"] == "image" else
            {"type": "text", "text": b["text"]} for b in bloki]


NIE_POMOZE = {"authentication_failed", "rate_limit", "billing_error"}   # przy tych błędach druga próba skończyłaby się tak samo


def opis_bledu(rodzaj: str | None, limit=None) -> str:
    if rodzaj == "authentication_failed":
        return t("Nie mam dostępu do Claude. Wpisz w Terminalu: claude, i zaloguj się.")
    if rodzaj in ("rate_limit", "billing_error"):
        kiedy = getattr(limit, "resets_at", None)
        if not kiedy:
            return t("Limit abonamentu Claude się skończył.")
        return t("Limit abonamentu Claude się skończył. Wróci o {kiedy}.", kiedy=wg(pl=(d := datetime.fromtimestamp(kiedy)).strftime("%H:%M"), en=jezyk.godzina(d), es=("a la " if d.hour == 1 else "a las ") + jezyk.godzina(d)))
    if rodzaj == "invalid_request":
        return t("Claude nie przyjął tej rozmowy. Zaczynam ją od nowa, powtórz.")
    return t("Claude chwilowo nie odpowiada. Powtórz za chwilę.")


def opcje(model: str, effort: str, system: str, tools=(), **reszta):
    from claude_agent_sdk import ClaudeAgentOptions
    return ClaudeAgentOptions(model=model, effort=effort, system_prompt=system, tools=list(tools), setting_sources=[], strict_mcp_config=True,
                              cli_path=shutil.which("claude"), cwd="/private/tmp", env=SRODOWISKO,
                              extra_args={"no-session-persistence": None},  # zrzuty ekranu nie zostają w historii Claude Code
                              verbatim_prompts=True,  # „@/plik” przeczytane z cudzej strony nie dołącza tego pliku, a „/polecenie” nie uruchamia polecenia
                              max_buffer_size=LINIA_NAJWIEKSZA, **reszta)


class Mozg:
    def __init__(self, model: str, effort: str, system: str | Callable[[], str], narzedzia: list[dict], fabryka: Callable | None = None):
        """narzedzia: name, description, input_schema. system: tekst albo funkcja czytana na początku każdej rozmowy, bo pamięć rośnie."""
        self.model, self.effort, self.system = model, effort, system
        self.wysilek = self.ustawiony = effort            # jaki ma być przy następnej wiadomości i jaki silnik ma teraz
        self.podniesiony = ""                             # czemu wzrósł w tej turze
        self.trudny = wysilek.TRUDNY                      # do ilu rośnie sam, gdy zadanie okaże się długie; zależy od suwaka „Namysł”
        self.fabryka = fabryka or self._silnik
        self.opisy = [n for n in narzedzia if n["name"] not in linie.NAZWY]  # reszta to linie tekstu
        self.narzedzia = {n["name"]: self._obsluga(n["name"]) for n in self.opisy}
        self.bufor = ""                                   # niedokończona linia
        self.zbiera: tuple[str, list[str]] | None = None  # rzeczy i dotychczasowe kroki serii, której „koniec” jeszcze nie padł
        self.linie_w_toku: list = []                      # zadania wykonujące linie bieżącej wiadomości
        self.czasy_linii: collections.deque = collections.deque(maxlen=5)   # ile sekund trwały ostatnie z nich
        self.wyniki_linii: list[tuple[str, list, bool]] = []
        self.rece = None                                  # jedna akcja naraz, w kolejności linii (asyncio.Lock jest sprawiedliwy)
        self.na_plan = self.kolej_planu = None            # komu pokazać plan i kolejność, w jakiej do niego trafia
        self.klient = None
        self.swieza, self.tokeny = True, 0
        self.podstawa = 0           # ile tokenów miała ta rozmowa na początku: sama instrukcja, narzędzia i pierwsza wiadomość
        self.pamieta_s = 300        # ile sekund silnik trzyma ją w pamięci podręcznej; na abonamencie godzinę, ale mówi to dopiero przy odpowiedzi
        self.limit = None           # ostatnia wiadomość silnika o limicie abonamentu
        self.zmiana = threading.Condition()
        self.numer_wiadomosci = self.zaczete = self.wywolane = 0
        self.cala = False
        self.pisana: Wiadomosc | None = None   # wiadomość, która właśnie przychodzi
        self.pisana_od = 0.0
        self.za_dluga: Callable[[int], bool] | None = None   # czy resztę zadania ma wziąć nowa, krótsza rozmowa
        self.skraca: asyncio.Future | None = None            # urywa właśnie wiadomość z tego powodu
        self.na_nic = 0             # ile wiadomości z rzędu niczego nie zrobiło
        self.wtracenie = False      # ostatnią urwał program, bo użytkownik coś powiedział; rozmowa idzie dalej
        self.dalej = False          # skończyła się linią „dalej”: odpowiedź w niej jest dla użytkownika na teraz, a praca trwa
        self.biezaca: tuple[Tura, threading.Event, Callable] | None = None  # razem z rękami: spóźnione narzędzie starej tury nie trafi do nowej
        self.pracuje = 0            # ile narzędzi teraz działa
        self.w_sieci: set = set()   # szukania i strony, na które silnik teraz czeka (siec.py)
        self.ruch: concurrent.futures.Future | None = None   # wątek, w którym ręce ruszyły ostatnio
        self.watki = concurrent.futures.ThreadPoolExecutor(4, "rece", initializer=priorytet.wazny)
        self.znak = time.time()     # kiedy silnik ostatnio się odezwał
        self.bledy: collections.deque = collections.deque(maxlen=20)  # stderr silnika, do dziennika po awarii
        self.tury = 0               # ile razy ktoś się tu odezwał; po tym widać, czy rozmowa w międzyczasie poszła dalej
        self.porzucane: set = set()   # silniki, które właśnie się domykają
        self.petla = asyncio.new_event_loop()
        self.zamek = asyncio.Lock()
        threading.Thread(target=self.petla.run_forever, name="mozg", daemon=True).start()
        self.petla.call_soon_threadsafe(priorytet.wazny)

    # ---- silnik ----
    def _silnik(self, narzedzia: dict):
        from claude_agent_sdk import ClaudeSDKClient, create_sdk_mcp_server, tool
        serwer = create_sdk_mcp_server("mac", tools=[tool(n["name"], n["description"], n["input_schema"])(narzedzia[n["name"]]) for n in self.opisy])
        czyj = []
        klient = ClaudeSDKClient(options=opcje(self.model, self.effort, self.system() if callable(self.system) else self.system, tools=siec.NARZEDZIA, mcp_servers={"mac": serwer},
                                               include_partial_messages=True, allowed_tools=["mcp__mac__" + n["name"] for n in self.opisy] + list(siec.NARZEDZIA),
                                               hooks=self._haki(czyj) if siec.NARZEDZIA else None, stderr=self.bledy.append))
        czyj.append(klient)
        return klient

    # ---- internet (siec.py): narzędzia silnika, więc zamiast je wykonywać, dostajemy słowo przed każdym i po nim ----
    def _haki(self, czyj: list) -> dict:
        from claude_agent_sdk import HookMatcher

        def hak(obsluga):
            async def wolaj(dane, _numer, _kontekst):
                return await obsluga(czyj[0] if czyj else None, dane)
            return [HookMatcher(matcher="|".join(siec.NARZEDZIA), hooks=[wolaj], timeout=siec.CZEKA_S)]
        return {"PreToolUse": hak(self.przed_siecia), "PostToolUse": hak(self.po_sieci), "PostToolUseFailure": hak(self.po_sieci)}

    async def przed_siecia(self, klient, dane: dict) -> dict:
        """Zgoda na wyjście do sieci albo powód, czemu nie. Ma ją tylko rozmowa, która trwa, i tylko w środku polecenia."""
        biezaca, powod = self.biezaca, "Teraz tylko tekst, bez narzędzi."
        if klient is self.klient and biezaca is not None:
            self.w_sieci.add(dane.get("tool_use_id"))
            pyta = getattr(biezaca[2], "przed_siecia", None)
            try:
                powod = await asyncio.to_thread(pyta, dane["tool_name"], dane["tool_input"]) if pyta else ""
            except Exception as b:  # noqa: BLE001  (bez sprawdzenia nic nie wychodzi)
                powod = f"Nie wyszło: {type(b).__name__}: {b}"
            if self.biezaca is not biezaca:
                powod = "Przerwane, nic się nie stało."
        self.znak = time.time()
        if not powod:
            return {}
        self.w_sieci.discard(dane.get("tool_use_id"))
        if klient is self.klient and self.biezaca is biezaca is not None and not biezaca[1].is_set():   # po odmowie silnik też od razu pyta model dalej
            powod = "\n".join(filter(None, (powod, await self._co_obok(biezaca, dane["tool_name"], None))))
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": powod}}

    async def po_sieci(self, klient, dane: dict) -> dict:
        """Z wynikiem jedzie to, co stało się obok. Silnik zaraz pyta model dalej."""
        self.w_sieci.discard(dane.get("tool_use_id"))
        self.znak, biezaca = time.time(), self.biezaca
        if klient is not self.klient or biezaca is None:
            return {}
        self._wyszlo(dane["tool_name"], dane.get("tool_response") is None)
        tekst = await self._co_obok(biezaca, dane["tool_name"], dane.get("tool_response"))
        return {"hookSpecificOutput": {"hookEventName": dane["hook_event_name"], "additionalContext": tekst}} if tekst else {}

    async def _co_obok(self, biezaca, nazwa: str, wynik) -> str:
        """Wyniki linii napisanych przed szukaniem, zwłaszcza błędy, i słowa, które padły w trakcie: bez nich model pisałby następne akcje na ślepo.
        Hak przenosi sam tekst, więc zrzuty czekają na koniec rundy."""
        async with self.rece:
            pass
        if self.biezaca is not biezaca:   # w tym czasie padł silnik: słowa mają trafić do następnej rozmowy
            return ""
        bloki, linie_przed = [], self.wyniki_linii
        if linie_przed:
            self.wyniki_linii = [(n, [{"type": "text", "text": "to zrzut po tej akcji, jej wynik już znasz"}, *zrzuty], False)
                                 for n, tresc, _ in linie_przed if (zrzuty := [b for b in tresc if b["type"] == "image"])]
            bloki = self.tresc_wynikow(linie_przed)
            if self.wyniki_linii:
                bloki.append({"type": "text", "text": "Zrzut po tych akcjach dostaniesz osobno, zaraz po tej wiadomości."})
        if po := getattr(biezaca[2], "po_sieci", None):
            bloki += await asyncio.to_thread(po, nazwa, wynik)
        return "\n".join(b["text"] for b in bloki if b["type"] == "text")

    async def _rekami(self, wykonaj: Callable, nazwa: str, dane: dict, miejsce):
        self.ruch = self.watki.submit(wykonaj, nazwa, dane, miejsce)
        return await asyncio.wrap_future(self.ruch)

    async def _az_skoncza(self, stop):
        """Wątku nie da się przerwać, a może właśnie czekać na „tak”. To, co ruszyło przed awarią, kończy się, zanim cokolwiek ruszy ekran znowu."""
        while self.ruch is not None and not self.ruch.done() and not stop.is_set():
            await asyncio.sleep(.02)

    async def _zrob_linie(self, nazwa: str, dane: dict, miejsce, wykonaj: Callable):
        async with self.rece:
            self.pracuje += 1
            od = time.time()
            try:
                bloki, blad = await self._rekami(wykonaj, nazwa, dane, miejsce)
            except Przerwano:
                bloki, blad = [{"type": "text", "text": "Przerwane, nic się nie stało."}], True
            except Exception as b:  # noqa: BLE001
                bloki, blad = [{"type": "text", "text": f"Nie wyszło: {type(b).__name__}: {b}"}], True
            finally:
                self.pracuje -= 1
                self.znak = time.time()
                self.czasy_linii.append(self.znak - od)
            self.wyniki_linii.append((nazwa, bloki, blad))
            self._wyszlo(nazwa, blad)

    def _wyszlo(self, nazwa: str, blad: bool):
        if not blad and nazwa not in NIC_NIE_ROBI:
            self.na_nic = 0

    def podnies(self, powod: str, do: str = wysilek.TRUDNY):
        if wysilek.wyzszy(self.wysilek, do) != self.wysilek:
            self.wysilek, self.podniesiony = do, powod

    async def _ustaw_wysilek(self):
        """Zmiana poziomu myślenia w trwającej rozmowie. Gdy silnik jej nie zna, zostaje dotychczasowy."""
        if self.wysilek == self.ustawiony or not hasattr(self.klient, "_query"):
            return
        try:
            await self.klient._query._send_control_request({"subtype": "apply_flag_settings", "settings": {"effortLevel": self.wysilek}})
            self.ustawiony = self.wysilek
        except Exception as b:  # noqa: BLE001
            self.bledy.append(f"poziom myślenia: {type(b).__name__}: {b}")

    def _linia(self, linia: str, b: Wiadomosc, na_tekst):
        """Skończona linia: akcja rusza od razu, zwykłe zdanie trafia do tekstu wiadomości."""
        if self.zbiera is not None:
            if linie.KONIEC_SERII.fullmatch(linia.strip()):
                self._rusz_serie(b)
                return
            if not linia.lstrip().startswith("="):
                self.zbiera[1].append(linia.strip())
                return
            self._rusz_serie(b)   # zapomniane „koniec”: odpowiedź i tak należy już do tego, co po serii
        akcja = ("nieczytelne", {"linia": linia.strip()}) if linie.nieczytelna(linia) else linie.rozbierz(linia)
        if akcja is not None and akcja[0] == "pomysl":
            b.narzedzia.append("pomysl")
            self.podnies("model poprosił")
            self.wyniki_linii.append(("pomyśl", [{"type": "text", "text": "Masz czas. Rozważ to dokładnie, a potem działaj dalej."}], False))
            return
        if akcja is not None and akcja[0] == "seria":   # kroki stoją w następnych liniach; ruszy jako jedna akcja, gdy dojdzie „koniec”
            self._pokaz_odpowiedz(b)
            b.narzedzia.append("seria")
            with self.zmiana:   # już policzona, więc akcja sprzed niej nie jest ostatnia
                self.zaczete += 1
                self.zmiana.notify_all()
            self.dalej, self.zbiera = False, (akcja[1]["rzeczy"], [])
            return
        if akcja is not None and akcja[0] == "dalej" and not (b.odpowiedz or b.narzedzia or linia.strip() == "dalej"):
            akcja = None   # „Dalej.” jako cała odpowiedź to zdanie dla użytkownika
        if akcja is not None and akcja[0] in linie.CZEKANIA and linia.strip()[0].isupper() and (
                linia.rstrip().endswith(".") or b.dluga or b.odpowiedz or any(t.strip() for t in b.tekst.split("\n") if not t.startswith("~"))):
            akcja = None   # „Czekaj, aż woda się zagotuje.” to krok przepisu, a nie linia dla programu
        if akcja is not None and akcja[0] == "dalej":   # „= Około pół minuty.” i dopiero w następnej wiadomości namysł nad resztą
            self._pokaz_odpowiedz(b)
            b.narzedzia.append("dalej")
            with self.zmiana:   # coś po tej odpowiedzi będzie, więc nie jest końcem zadania
                self.zaczete += 1
                self.wywolane += 1
                self.zmiana.notify_all()
            self.dalej = True
            return
        if akcja is not None and akcja[0] in ("wiersz", "ustaw") and b.dluga and not b.widget:
            akcja = None   # w wyjaśnieniu kreska na początku linii to zwykły tekst
        if akcja is not None and akcja[0] in ("plan", "krok", *linie.TABLICY):
            if akcja[0] in linie.TABLICY:
                b.widget, tura = True, self.biezaca[0]
                tura.widget = bool(tura.widget or akcja[0] != "widget" or akcja[1]["tekst"])
            else:
                b.plan = True
            if self.na_plan:
                self.linie_w_toku.append(asyncio.ensure_future(self._pokaz_plan(*akcja)))
            return
        if akcja is None and b.dluga and b.odpowiedz:
            b.odpowiedz += "\n" + linia
            if b.narzedzia:
                return
        elif akcja is not None and akcja[0] == "zakoncz" and linie.DLUZEJ.match(akcja[1]["odpowiedz"]):
            b.dluga = True
            if b.narzedzia:   # pokaże się cała, gdy przyjdzie ostatnia linia
                b.odpowiedz = akcja[1]["odpowiedz"]
                return
        if akcja is None or akcja[0] == "zakoncz" and not b.narzedzia:  # odpowiedź bez akcji przed nią to po prostu koniec
            b.tekst += (akcja[1]["odpowiedz"] if akcja else linia) + "\n"
            if akcja:
                b.odpowiedz = akcja[1]["odpowiedz"]
            if na_tekst and b.tekst.strip() and not b.narzedzia:
                na_tekst(b.tekst)
            return
        self._pokaz_odpowiedz(b)
        self._rusz(akcja, b)

    def _zacznij(self, b: Wiadomosc):
        """Pierwsze zdanie dłuższej odpowiedzi wychodzi od razu: użytkownik czyta je, gdy model pisze resztę (108 tokenów na sekundę).
        Tylko gdy w tej wiadomości nie było akcji, bo tamta odpowiedź czeka na sprawdzenie skutku."""
        if b.zaczeta or b.narzedzia or not self.na_poczatek or not self.bufor.startswith("=") or b.tekst.strip() and not b.tekst.startswith("~"):
            return
        tekst = self.bufor[1:].lstrip()
        if linie.DLUZEJ.match(tekst):
            return   # „Dłużej: TYTUŁ” to znacznik, a nie pierwsze zdanie: takie wyjaśnienie notch składa z całości
        for m in PRZED_WIELKA.finditer(tekst):
            if konczy_zdanie(m[1]):
                b.zaczeta = True
                self.linie_w_toku.append(asyncio.ensure_future(self._pokaz_poczatek(tekst[:m.end()].rstrip())))
                return

    async def _pokaz_poczatek(self, tekst: str):
        async with self.rece:   # ta sama kolejka co akcje: reszta odpowiedzi nie wyprzedzi początku
            try:
                await asyncio.to_thread(self.na_poczatek, tekst)
            except Exception as b:  # noqa: BLE001  (całość i tak przyjdzie na końcu)
                self.bledy.append(f"początek odpowiedzi: {type(b).__name__}: {b}")

    async def _pokaz_plan(self, rodzaj: str, dane: dict):
        """Plan i widget widać od razu, bo mówią o tym, co będzie. Krok czeka w kolejce za akcjami sprzed niego: ma zmienić się wtedy, gdy naprawdę się zaczyna."""
        async with self.rece if rodzaj == "krok" else contextlib.nullcontext():
            async with self.kolej_planu:
                try:
                    return await asyncio.to_thread(self.na_plan, rodzaj, dane)
                except Exception as b:  # noqa: BLE001  (podgląd postępu nie może zatrzymać pracy)
                    self.bledy.append(f"plan: {type(b).__name__}: {b}")

    def _pokaz_odpowiedz(self, b: Wiadomosc):
        """Po odpowiedzi idzie jeszcze akcja (np. zaznaczenie na ekranie): odpowiedź ma się pokazać teraz, bo na końcu przyjdzie samo „OK”."""
        if b.odpowiedz:
            tekst, b.odpowiedz, b.dluga = b.odpowiedz, "", False
            self._rusz(("zakoncz", {"odpowiedz": tekst}), b)

    def _rusz_serie(self, b: Wiadomosc):
        (rzeczy, kroki), self.zbiera = self.zbiera, None
        self._wyslij(("seria", {"rzeczy": rzeczy, "kroki": kroki}))

    def _rusz(self, akcja: tuple[str, dict], b: Wiadomosc):
        b.narzedzia.append(akcja[0])
        self.dalej = False
        with self.zmiana:
            self.zaczete += 1
            self.zmiana.notify_all()
        self._wyslij(akcja)

    def _wyslij(self, akcja: tuple[str, dict]):
        miejsce = Miejsce(self, self.wywolane)
        self.wywolane += 1
        self.linie_w_toku.append(asyncio.ensure_future(self._zrob_linie(*akcja, miejsce, self.biezaca[2])))

    def _obsluga(self, nazwa: str):
        async def obsluz(dane: dict) -> dict:
            miejsce, biezaca, rece = Miejsce(self, self.wywolane), self.biezaca, self.rece
            self.wywolane += 1
            if biezaca is None:
                return {"content": [{"type": "text", "text": "Przerwane, nic się nie stało."}], "is_error": True}
            async with rece:   # linie napisane przed narzędziem kończą się przed nim: to jedne ręce i jedna kolejność
                self.pracuje += 1
                try:
                    if self.biezaca is not biezaca:
                        raise Przerwano
                    bloki, blad = await self._rekami(biezaca[2], nazwa, dane, miejsce)
                except Przerwano:
                    bloki, blad = [{"type": "text", "text": "Przerwane, nic się nie stało."}], True
                except Exception as b:  # noqa: BLE001  (model ma się o tym dowiedzieć i spróbować inaczej)
                    bloki, blad = [{"type": "text", "text": f"Nie wyszło: {type(b).__name__}: {b}"}], True
                finally:
                    self.pracuje -= 1
                    self.znak = time.time()
                self._wyszlo(nazwa, blad)
                if self.biezaca is biezaca and self.wyniki_linii:
                    # Silnik zaraz po narzędziu pyta model dalej. Wyniki linii sprzed niego muszą pojechać razem z jego wynikiem: wysłane
                    # osobno przychodziły już po odpowiedzi modelu, a jego „OK” na nie ją zastępowało.
                    linie_przed, self.wyniki_linii = self.wyniki_linii, []
                    bloki = self.tresc_wynikow(linie_przed) + bloki
            return {"content": do_mcp(bloki), "is_error": blad}
        return obsluz

    async def _nowy_klient(self):
        """Ręce ma tylko rozmowa, która trwa: ta, która dopiero się rozgrzewa, i ta porzucona niczego nie ruszą."""
        czyje = []

        def dla(obsluga):
            async def obsluz(dane: dict) -> dict:
                if not czyje or czyje[0] is not self.klient:
                    return {"content": [{"type": "text", "text": "Teraz tylko tekst, bez narzędzi."}], "is_error": True}
                return await obsluga(dane)
            return obsluz

        klient = self.fabryka({n: dla(o) for n, o in self.narzedzia.items()})
        czyje.append(klient)
        await klient.connect()
        return klient

    async def _polacz(self):
        if self.klient is None:
            self.klient, self.ustawiony, self.podstawa = await self._nowy_klient(), self.effort, 0

    @staticmethod
    async def _porzuc(klient):
        if klient is not None:
            try:
                await asyncio.wait_for(klient.disconnect(), 3)
            except Exception:  # noqa: BLE001  (i tak go porzucamy)
                pass

    async def _rozlacz(self, czekaj: bool = False):
        """Następna wiadomość zacznie nową rozmowę. Martwy silnik domyka się w tle: trwa to do 10 s, a 25.12.2026 użytkownik czekał na to w ciszy."""
        klient, self.klient = self.klient, None
        self.swieza, self.tokeny = True, 0
        porzucanie = asyncio.ensure_future(self._porzuc(klient))
        self.porzucane.add(porzucanie)
        porzucanie.add_done_callback(self.porzucane.discard)
        if czekaj:
            await porzucanie

    def _w_petli(self, praca):
        return asyncio.run_coroutine_threadsafe(praca, self.petla)

    def przygotuj(self):
        """Uruchamia silnik zawczasu, żeby pierwsze zdanie na to nie czekało."""
        async def zrob():
            async with self.zamek:
                await self._polacz()
        return self._w_petli(zrob())

    def nowa_rozmowa(self):
        async def zrob():
            async with self.zamek:
                await self._rozlacz()
                await self._polacz()
        self._w_petli(zrob()).result(20)

    def zamknij(self):
        async def zrob():
            await self._rozlacz(czekaj=True)
        try:
            self._w_petli(zrob()).result(4)
        except Exception:  # noqa: BLE001
            pass

    # ---- przejście do krótszej rozmowy (ciaglosc.py) ----
    @staticmethod
    async def _sam_tekst(klient, tresc: list[dict], dosc: Callable[[], bool] | None = None) -> tuple[str, int]:
        """Pytanie od programu. Linie akcji w odpowiedzi to tu zwykły tekst. Pusty napis: przerwane albo błąd. Druga wartość: długość rozmowy."""
        async def wiad():
            yield {"type": "user", "message": {"role": "user", "content": tresc}}

        async def pilnuj():
            while not dosc():
                await asyncio.sleep(0.03)
            przerwane.append(True)
            await klient.interrupt()

        przerwane, tekst, tokeny, blad = [], "", 0, False
        straz = asyncio.create_task(pilnuj()) if dosc else None
        try:
            await klient.query(wiad())
            if przerwane:  # przyszło w trakcie wysyłania, a wtedy nie było jeszcze czego zatrzymać
                await klient.interrupt()
            async for m in klient.receive_response():
                rodzaj = type(m).__name__
                if rodzaj == "StreamEvent":
                    e, t = m.event, m.event["type"]
                    if t == "message_start":
                        u = e["message"]["usage"]
                        tokeny = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                    elif t == "content_block_delta" and e["delta"]["type"] == "text_delta":
                        tekst += e["delta"]["text"]
                    elif t == "message_delta":
                        tokeny += (e.get("usage") or {}).get("output_tokens") or 0
                elif rodzaj == "AssistantMessage" and m.error or rodzaj == "ResultMessage" and m.is_error:
                    blad = True
        finally:
            if straz:
                straz.cancel()
        return "" if przerwane or blad else tekst.strip(), tokeny

    @staticmethod
    async def _ucisz(klient) -> bool:
        """Kończy odpowiedź, na którą nikt już nie czeka: brak sieci przy notatce nie może skasować całej rozmowy. Fałsz: silnik nie reaguje."""
        try:
            async with asyncio.timeout(UCISZ_S):
                await klient.interrupt()
                async for _ in klient.receive_response():
                    pass
            return True
        except Exception:  # noqa: BLE001
            return False

    def zapytaj(self, pytanie: str, dosc: Callable[[], bool]) -> tuple[str, int]:
        """Pyta trwającą rozmowę. Gdy dosc() mówi, że ktoś czeka, oddaje mu ją po kilkudziesięciu milisekundach.
        Zwraca odpowiedź i numer, po którym zamien() pozna, czy rozmowa poszła potem dalej."""
        async def zrob():
            async with self.zamek:
                if self.klient is None or self.swieza:
                    return "", -1
                try:
                    async with asyncio.timeout(MILCZENIE_S):
                        tekst, tokeny = await self._sam_tekst(self.klient, [{"type": "text", "text": pytanie}], dosc)
                except Exception as b:  # noqa: BLE001
                    self.bledy.append(f"{type(b).__name__}: {b}")
                    if not await self._ucisz(self.klient):   # silnik padł: następne zdanie zacznie nową rozmowę od przebiegu sesji
                        await self._rozlacz()
                    return "", -1
                self.tokeny = tokeny or self.tokeny
                return tekst, self.tury
        return self._w_petli(zrob()).result()

    def obok(self, tresc: list[dict]) -> tuple[object, int]:
        """Nowa rozmowa z pierwszą wiadomością już za sobą. Trwająca o niej nie wie i na nią nie czeka. (None, 0), gdy nie wstała."""
        async def zrob():
            klient = None
            try:
                async with asyncio.timeout(MILCZENIE_S):
                    klient = await self._nowy_klient()
                    tekst, tokeny = await self._sam_tekst(klient, tresc)
                if tekst:
                    return klient, tokeny
            except Exception as b:  # noqa: BLE001
                self.bledy.append(f"{type(b).__name__}: {b}")
            await self._porzuc(klient)
            return None, 0
        return self._w_petli(zrob()).result()

    def zamien(self, klient, tokeny: int, tura: int) -> bool:
        """Przechodzi do rozmowy z obok(), chyba że w trwającej ktoś się od tamtej pory odezwał."""
        async def zrob():
            async with self.zamek:
                zmiana = self.tury == tura
                if zmiana:
                    klient_, self.klient = self.klient, klient
                    self.swieza, self.tokeny, self.podstawa, self.ustawiony = False, tokeny, tokeny, self.effort
            await self._porzuc(klient_ if zmiana else klient)
            return zmiana
        return self._w_petli(zrob()).result()

    # ---- rozmowa ----
    def przerwij(self):
        """Zatrzymuje bieżącą turę, jeśli jej hamulec jest zaciągnięty. Wraca od razu, można wołać z każdego wątku."""
        async def zrob():
            if self.biezaca and self.biezaca[1].is_set() and self.klient is not None:
                await self.klient.interrupt()
        self._w_petli(zrob())

    def pisze(self) -> float:
        """Od ilu sekund model pisze wiadomość z akcjami albo się nad nią zastanawia. 0, gdy nie ma czego urwać: nic nie pisze, pisze już odpowiedź
        dla użytkownika albo ruszyło prawdziwe narzędzie, a bez jego wyniku zleciłby agentowi to samo drugi raz."""
        b = self.pisana
        if self.biezaca is None or b is None or self.cala or b.wola or self.bufor.lstrip().startswith("=") or b.tekst.strip() and not b.narzedzia:
            return 0.0
        return time.time() - self.pisana_od

    def wtrac(self):
        """Urywa wiadomość, którą model właśnie pisze, żeby od razu usłyszał, co powiedział użytkownik. Akcje, które już ruszyły, kończą się,
        a ich wyniki idą do niego jak zawsze. Zmierzone na prawdziwym silniku (25.12.2026): wraca po 10 ms, a model pamięta urwaną wiadomość co do znaku."""
        async def zrob():
            if self.pisze() and not self.biezaca[1].is_set() and self.klient is not None:
                self.wtracenie = True
                try:
                    await self.klient.interrupt()
                except Exception as b:  # noqa: BLE001  (słowa dojdą wtedy z końcem tej wiadomości)
                    self.bledy.append(f"wtrącenie: {type(b).__name__}: {b}")
        self._w_petli(zrob())

    async def _urwij_na_poczatku(self):
        """Długość rozmowy silnik podaje, zanim model napisze pierwsze słowo, więc urwana w tej chwili wiadomość nie zdąży niczego zlecić."""
        try:
            await self.klient.interrupt()
        except Exception as b:  # noqa: BLE001  (zadanie idzie wtedy dalej w tej samej rozmowie)
            self.wtracenie = False
            self.bledy.append(f"skracanie: {type(b).__name__}: {b}")

    def zostalo(self) -> float:
        """Ile sekund zajmą jeszcze rękom zapisane już linie, w tempie ostatnich. Tej, która właśnie trwa, nie liczy."""
        czekaja = sum(not linia.done() for linia in list(self.linie_w_toku)) - 1
        return max(0, czekaja) * statistics.median(list(self.czasy_linii) or [0.0])

    def tura(self, tresc: list[dict] | Callable[[bool], list[dict]], stop: threading.Event, wykonaj: Callable, na_wiadomosc: Callable[[Wiadomosc], None] | None = None,
             na_tekst: Callable[[str], None] | None = None, na_plan: Callable[[str, dict], None] | None = None,
             na_poczatek: Callable[[str], None] | None = None, dopowiedziane: Callable[[], list[dict]] | None = None,
             za_dluga: Callable[[int], bool] | None = None) -> Tura:
        """Wysyła treść i czeka na koniec odpowiedzi razem ze wszystkimi akcjami po drodze.
        tresc może być funkcją (czy rozmowa jest świeża) -> bloki: składa wiadomość dopiero, gdy poprzednia tura się skończyła.
        wykonaj(nazwa, dane, miejsce) -> (bloki treści, czy błąd), w osobnym wątku. na_tekst: gotowy kawałek tekstu, zanim ruszy akcja po nim.
        na_poczatek: pierwsze zdanie dłuższej odpowiedzi, w osobnym wątku; całość i tak przychodzi na końcu.
        dopowiedziane: słowa użytkownika, które nie zdążyły dołączyć do wyniku żadnej akcji; pytana tuż przed wysłaniem wyników.
        za_dluga(ile tokenów): czy resztę zadania ma już wziąć nowa rozmowa; pytana na początku każdej wiadomości poza pierwszą."""
        return self._w_petli(self._tura(tresc, stop, wykonaj, na_wiadomosc, na_tekst, na_plan, na_poczatek, dopowiedziane, za_dluga)).result()

    async def _tura(self, tresc, stop, wykonaj, na_wiadomosc, na_tekst, na_plan=None, na_poczatek=None, dopowiedziane=None, za_dluga=None) -> Tura:
        async with self.zamek:  # poprzednia, przerwana tura musi najpierw oddać swój koniec
            w = Tura()
            if stop.is_set():
                w.przerwana = True
                return w
            self.tury += 1
            if callable(tresc):
                tresc = await asyncio.to_thread(tresc, self.swieza)
            self.znak, self.biezaca = time.time(), (w, stop, wykonaj)
            straz = asyncio.create_task(self._pilnuj(w))
            try:
                await self._polacz()

                async def wiad():
                    yield {"type": "user", "message": {"role": "user", "content": tresc}}

                self.rece, self.linie_w_toku, self.wyniki_linii = asyncio.Lock(), [], []
                self.na_plan, self.kolej_planu, self.na_poczatek = na_plan, asyncio.Lock(), na_poczatek
                self.za_dluga, self.skraca = za_dluga, None
                self.podniesiony, runda, odpowiedz, jalowe, klopoty, self.na_nic = "", 0, "", 0, 0, 0
                while True:
                    runda += 1
                    await self._ustaw_wysilek()
                    self.pisana, self.pisana_od, self.wtracenie, self.dalej = None, time.time(), False, False
                    self.w_sieci.clear()   # przerwane nie melduje, że się skończyło
                    await self.klient.query(wiad())
                    if stop.is_set():  # „stop” przyszedł w trakcie wysyłania, a wtedy przerwij() nie miało jeszcze czego zatrzymać
                        await self.klient.interrupt()
                    w_toku = Wiadomosc()
                    async for m in self.klient.receive_response():
                        self.znak = time.time()
                        w_toku = self._przyjmij(m, w, w_toku, na_wiadomosc, na_tekst)
                    self.swieza = self.klient is None   # zawieszony silnik odłączył _pilnuj(): następny niczego nie pamięta
                    if w.blad == opis_bledu("invalid_request"):   # odrzuconej wiadomości nie da się z rozmowy wyjąć
                        await self._rozlacz()
                    await asyncio.gather(*self.linie_w_toku)
                    if w.widget is not None and self.na_plan and (uwagi := await self._pokaz_plan("uwagi", {})):   # np. wzór, który się nie liczy: model poprawi go od razu
                        self.wyniki_linii.append(("widget", [{"type": "text", "text": uwagi}], True))
                    wyniki, self.linie_w_toku, self.wyniki_linii = self.wyniki_linii, [], []
                    if SAMO_OK.fullmatch(w.tekst) is None:
                        odpowiedz = w.tekst
                    elif odpowiedz:   # „OK” na wyniki, które przyszły już po odpowiedzi
                        w.tekst = odpowiedz
                    if self.skraca is not None:
                        await self.skraca
                        self.skraca = None
                        # Z tej wiadomości zwykle nic nie ruszyło, a wyniki poprzednich rozmowa już zna. Gdyby coś jednak zdążyło, najpierw dostanie wynik, a skróci się przy następnej.
                        if self.wtracenie and not wyniki and not w_toku.wola and not stop.is_set() and not w.blad:
                            w.dluga = True
                            break
                    jalowe = jalowe + 1 if self.dalej and all(n == "zakoncz" for n, _, _ in wyniki) else 0
                    if stop.is_set() or w.blad or w.cicho and not any(blad for *_, blad in wyniki) or self._koniec(wyniki) and not (self.dalej and jalowe <= JALOWE):
                        break
                    if self.na_nic >= BEZ_SKUTKU:
                        w.blad = ZAPETLONE
                        break
                    if any(blad for nazwa, _, blad in wyniki if nazwa != "widget"):   # literówka we wzorze nie wymaga dłuższego namysłu
                        klopoty += 1
                        self.podnies("akcja nie wyszła", self.trudny if klopoty == 1 else wysilek.TRUDNY)   # jedna nietrafiona nazwa to jeszcze nic, druga już tak
                    elif runda >= wysilek.DUZO_KROKOW:
                        self.podnies("dużo kroków", self.trudny)
                    tresc = self.tresc_wynikow(wyniki) if wyniki else []  # wyniki linii idą jako następna wiadomość tej samej rozmowy
                    if dopowiedziane:
                        tresc += await asyncio.to_thread(dopowiedziane)
                    if self.wtracenie or self.dalej:
                        tresc.append({"type": "text", "text": URWANE if self.wtracenie else DALEJ})
            except Exception as b:  # noqa: BLE001  (padł proces silnika: następna tura uruchomi nowy)
                if not w.blad:
                    w.blad, w.zerwana = opis_bledu(None), True
                self.bledy.append(f"{type(b).__name__}: {b}")
                await self._rozlacz()
            finally:
                straz.cancel()
                for linia in self.linie_w_toku:  # tura się skończyła przez awarię: to, co czekało w kolejce, nie może ruszyć w trakcie następnej
                    linia.cancel()
                self.biezaca = None   # narzędzie, które czekało za ruszającą akcją, zobaczy to i nie ruszy
                await self._az_skoncza(stop)
            w.przerwana = stop.is_set()
            w.dluga = w.dluga and not w.przerwana and not w.blad
            w.urwana = self.wtracenie and not w.przerwana and not w.blad and not w.dluga
            if w.blad:
                w.tekst = ""
            return w

    @staticmethod
    def _koniec(wyniki) -> bool:
        """Nie ma czego oddawać modelowi: nic się nie działo albo odpowiedź już widać i nic po niej nie zostało do sprawdzenia.
        Drugi blok przy odpowiedzi to zdanie, które użytkownik powiedział w ostatniej chwili: ono musi dojść.
        „umiem” bez niczego po nim pokazuje odpowiedź samo, a zapisanego faktu model nie musi oglądać."""
        def zamyka(n, bloki, blad, poczatek): return n in {"zakoncz", "umiem", "media", "czekaj_az"} | linie.POR and not blad and len(bloki) == 1 and bloki[0]["text"].startswith(poczatek)
        wazne = [w for w in wyniki if w[0] not in linie.CICHE or w[2] or zamyka(*w, "Odpowiedź pokazana")]
        return not wyniki or bool(wazne) and (all(zamyka(*w, "Odpowiedź pokazana") for w in wazne) or zamyka(*wazne[-1], SPRAWDZONA))

    @staticmethod
    def tresc_wynikow(wyniki) -> list[dict]:
        tekst, reszta = [], []
        for nazwa, bloki, blad in wyniki:
            opis = " ".join(b["text"] for b in bloki if b["type"] == "text")
            if nazwa != "zakoncz" or blad or not opis.startswith(("Odpowiedź pokazana.", CZEKA)):
                tekst.append(f"{nazwa}: {'BŁĄD: ' if blad else ''}{opis}")
            else:
                tekst.append(opis)
            reszta += [b for b in bloki if b["type"] == "image"]
        return reszta + [{"type": "text", "text": "Wyniki akcji:\n" + "\n".join(tekst)}]

    async def _pilnuj(self, w: Tura):
        while True:
            await asyncio.sleep(1)
            ile = siec.CZEKA_S if self.w_sieci else MILCZENIE_S
            if not self.pracuje and time.time() - self.znak > ile:
                w.blad, w.zerwana = opis_bledu(None), True
                self.bledy.append(f"silnik milczy od {ile} s")
                klient, self.klient = self.klient, None
                await klient.disconnect()  # kończy też receive_response
                return

    def _przyjmij(self, m, w: Tura, b: Wiadomosc, na_wiadomosc, na_tekst) -> Wiadomosc:
        rodzaj = type(m).__name__
        if rodzaj == "StreamEvent":
            e, t = m.event, m.event["type"]
            if t == "message_start":
                b, u = Wiadomosc(), e["message"]["usage"]
                if self.pisana is not None:   # następna w tej samej rundzie, po narzędziu
                    self.pisana_od = time.time()
                self.pisana = b
                w.wiadomosci += 1
                b.z_pamieci = u.get("cache_read_input_tokens") or 0
                b.wejscie = (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
                self.podstawa = self.podstawa or b.wejscie + b.z_pamieci
                if any((zapis := u.get("cache_creation") or {}).values()):
                    self.pamieta_s = 3600 if zapis.get("ephemeral_1h_input_tokens") else 300
                with self.zmiana:
                    self.numer_wiadomosci += 1
                    self.zaczete = self.wywolane = 0
                    self.cala = False
                self.bufor, self.zbiera = "", None
                if self.skraca is None and w.wiadomosci > 1 and not self.wtracenie and not self.biezaca[1].is_set():
                    if petla := self.na_nic >= BEZ_SKUTKU:   # narzędzia silnika robią całą rundę bez wracania do pętli w _tura
                        w.blad = ZAPETLONE
                    if petla or self.za_dluga is not None and self.za_dluga(b.wejscie + b.z_pamieci):
                        self.wtracenie = True   # od razu, żeby z tego, co zdąży jeszcze przyjść, nic nie ruszyło
                        self.skraca = asyncio.ensure_future(self._urwij_na_poczatku())
                self.na_nic += 1
            elif t == "content_block_start" and e["content_block"]["type"] == "thinking":
                b.mysli_od = time.perf_counter()
            elif t == "content_block_start" and e["content_block"]["type"] == "tool_use":
                self._pokaz_odpowiedz(b)
                b.narzedzia.append(e["content_block"]["name"].removeprefix("mcp__mac__"))
                b.wola = True
                if b.narzedzia[-1] in siec.NARZEDZIA:   # nie przechodzi przez ręce: liczone jak ich akcja kazałoby ostatniej czekać na następną
                    return b
                if self.na_plan:   # samo pisanie argumentów potrafi trwać kilka sekund
                    self.linie_w_toku.append(asyncio.ensure_future(self._pokaz_plan("pisze", {"nazwa": b.narzedzia[-1]})))
                with self.zmiana:
                    self.zaczete += 1
                    self.zmiana.notify_all()
            elif t == "content_block_delta" and e["delta"]["type"] == "text_delta":
                self.bufor += linie.bez_ukrytych(e["delta"]["text"])
                while "\n" in self.bufor:
                    linia, self.bufor = self.bufor.split("\n", 1)
                    if linia.strip():
                        self._linia(linia, b, na_tekst)
                self._zacznij(b)
            elif t == "content_block_stop" and b.mysli_od:
                b.mysli, b.mysli_od = b.mysli + time.perf_counter() - b.mysli_od, 0.0
            elif t == "content_block_stop":
                linia, self.bufor = self.bufor, ""
                if linia.strip() and not self.wtracenie:   # urwana w połowie: „klik 9” zamiast „klik 99 5”
                    self._linia(linia, b, na_tekst)
                if self.zbiera is not None and not self.wtracenie:
                    self._rusz_serie(b)
                if b.dluga and b.narzedzia and not self.wtracenie:
                    self._pokaz_odpowiedz(b)
            elif t == "message_delta":
                b.wyjscie = (e.get("usage") or {}).get("output_tokens") or 0
                if (e.get("delta") or {}).get("stop_reason") == "refusal":
                    b.tekst = jezyk.t("Nie mogę tego zrobić.")   # t to tutaj rodzaj zdarzenia
            elif t == "message_stop":
                self.tokeny = b.wejscie + b.z_pamieci + b.wyjscie
                if b.widget and self.na_plan:
                    self.linie_w_toku.append(asyncio.ensure_future(self._pokaz_plan("gotowe", {})))
                if b.plan and not b.narzedzia and not b.widget and not b.tekst.strip():  # sam plan i nic więcej: bez tego rozmowa skończyłaby się pustą odpowiedzią
                    b.narzedzia.append("plan")
                    self.wyniki_linii.append(("plan", [{"type": "text", "text": "Użytkownik go widzi. Rób teraz bieżący etap."}], False))
                w.cicho = b.narzedzia == ["nie_czekaj"] and b.tekst.strip() == "-"   # przestała czekać i nie ma nic do zrobienia ani do powiedzenia
                if not b.narzedzia or w.cicho:
                    w.tekst = b.tekst.strip() or (w.tekst if b.widget else "")   # poprawka samego widgetu nie kasuje zdania, które padło obok niego
                    w.wprost = bool(b.odpowiedz)
                if na_wiadomosc:
                    na_wiadomosc(b)
                with self.zmiana:
                    self.cala = True
                    self.zmiana.notify_all()
        elif rodzaj == "RateLimitEvent":
            self.limit = m.rate_limit_info
        elif rodzaj == "AssistantMessage" and m.error:
            w.blad, w.zerwana = opis_bledu(m.error, self.limit), m.error not in NIE_POMOZE
        elif rodzaj == "ResultMessage" and m.is_error and not self.biezaca[1].is_set() and not self.wtracenie:
            self.bledy.append(f"silnik: {m.result or m.subtype}")
            if not w.blad:
                w.blad, w.zerwana = opis_bledu(None), True
        return b


async def z_obrazem(bloki: list[dict]):
    yield {"type": "user", "message": {"role": "user", "content": bloki}}


def raz(model: str, system: str, tresc: "str | list[dict] | concurrent.futures.Future", limit_s: float = 8.0, effort: str = "low") -> str:
    """Jedno krótkie pytanie poza rozmową (ok. dwóch sekund, z czego połowa to uruchomienie silnika). Pusty napis przy błędzie.
    tresc może przyjść dopiero, gdy silnik już stoi (Zapas); None w niej znaczy, że nie będzie już o co pytać."""
    from claude_agent_sdk import ClaudeSDKClient, ResultMessage

    async def zapytaj():
        async with asyncio.timeout(limit_s) as limit, ClaudeSDKClient(options=opcje(model, effort, system, max_turns=1)) as klient:
            pytanie = tresc
            if isinstance(tresc, concurrent.futures.Future):
                limit.reschedule(None)
                async with asyncio.timeout(ZAPAS_S):
                    pytanie = await asyncio.wrap_future(tresc)
                limit.reschedule(asyncio.get_running_loop().time() + limit_s)
            if pytanie is None:
                return ""
            await klient.query(pytanie if isinstance(pytanie, str) else z_obrazem(pytanie))
            wynik = [m async for m in klient.receive_response() if isinstance(m, ResultMessage)]
            return "" if not wynik or wynik[0].is_error else (wynik[0].result or "").strip()

    try:
        return asyncio.run(zapytaj())
    except Exception as b:  # noqa: BLE001
        if not isinstance(tresc, concurrent.futures.Future):
            print(f"  (ocena: błąd {type(b).__name__})")
        return ""


class Zapas:
    """Silnik do jednego krótkiego pytania, uruchomiony, zanim wiadomo, jak ono brzmi. Samo wstawanie trwa sekundę, a użytkownik powiedział już swoje i czeka."""

    def __init__(self, model: str, system: str):
        self.model, self.system, self.stoi, self.zamek = model, system, None, threading.Lock()

    def przygotuj(self):
        """Można wołać przy każdym zdaniu: stoi najwyżej jeden, a niepotrzebny sam się kładzie."""
        with self.zamek:
            if self.stoi is None or self.stoi[1].done():
                tresc, wynik = concurrent.futures.Future(), concurrent.futures.Future()
                threading.Thread(target=lambda: wynik.set_result(raz(self.model, self.system, tresc)), daemon=True).start()
                self.stoi = tresc, wynik

    def zapytaj(self, tresc: "str | list[dict]") -> str:
        od = time.time()
        with self.zamek:
            stoi, self.stoi = self.stoi, None
        if stoi is not None and not stoi[1].done():
            try:
                stoi[0].set_result(tresc)
            except concurrent.futures.InvalidStateError:   # właśnie się położył, bo za długo czekał
                stoi = None
        if stoi is not None and (wynik := stoi[1].result()):
            return wynik
        return raz(self.model, self.system, tresc, limit_s=max(2.0, 8.0 - time.time() + od))   # nikt go nie przygotował albo padł, czekając
