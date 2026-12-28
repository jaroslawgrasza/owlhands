"""Astra (GPT-6.3) przez Codeksa z aplikacji ChatGPT: jeden proces na całą Owlhands, do słuchania i do patrzenia. Bez klucza API, na zwykłym logowaniu ChatGPT.

Astra ogląda cudze ekrany i słucha cudzych nagrań, więc nie może mieć niczego, czym dałoby się coś zrobić. Każde pytanie dostaje nowy, odcięty wątek: bez plików,
terminala, sieci i serwerów MCP. Sama instrukcja „nie używaj narzędzi” nie wystarcza (27.12.2026 Astra odczytała w próbie plik z dysku i wyszła do internetu).
Nowy wątek kosztuje 3 ms, a napis z ekranu, który udaje polecenie, nie ma gdzie zostać na następne pytanie.
"""
import contextlib
import json
import os
import queue
import select
import subprocess
import threading
import time
from pathlib import Path

CODEX = [Path("/Applications/ChatGPT.app/Contents/Resources") / p for p in ("codex-cli/bin/codex", "codex")]  # od grudnia 2026 plik ma nowe miejsce
MODEL = os.environ.get("SOWA_SLUCH", "gpt-6.3-astra")
SRODOWISKO = ["PATH", "HOME", "TMPDIR", "USER", "LOGNAME", "LANG", "CODEX_HOME", "__CF_USER_TEXT_ENCODING"]   # klucze Owlhands i klucze API nie są tu potrzebne
ODCIETY = {"isolatedDynamicTools": True, "environments": [], "dynamicTools": []}
# Druga warstwa: nawet gdyby odcięcie wątku zawiodło, proces nie ma serwerów MCP, pamięci, haczyków ani internetu z ustawień użytkownika. Nazwy, których Codex nie zna, pomija.
BEZ = ["mcp_servers={}", 'web_search="disabled"', "notify=[]", *(f"features.{c}=false" for c in ("shell_tool", "unified_exec", "plugins", "hooks", "memories", "multi_agent", "browser_use", "computer_use", "image_generation"))]
WOLNO = {"agentMessage", "userMessage", "reasoning"}   # wszystko inne to narzędzie
START_S, PISZE_S, LIMIT_CO_S = 15.0, 5.0, 60.0
ZDANIA = {"nie ma": "Nie mam Astry: brakuje aplikacji ChatGPT z Codexem.", "padla": "Astra przestała działać. Powtórz za chwilę.", "czas": "Nie doczekałam się odpowiedzi Astry.",
          "dosc": "Przestałam pytać Astrę.", "pusto": "Astra nic nie odpowiedziała.", "narzedzie": "Astra sięgnęła po narzędzie, którego nie powinna mieć, więc jej już nie używam.",
          "nieodcieta": "Ta wersja aplikacji ChatGPT nie pozwala odciąć Astry od plików i narzędzi, więc jej nie używam."}


class BrakAstry(Exception):
    """co: jeden z kluczy ZDANIA albo „odmowa”. Tekst to zdanie dla użytkownika."""

    def __init__(self, co: str, tekst: str = ""):
        super().__init__(tekst or ZDANIA[co])
        self.co = co


class Zapas:
    """Ile pytań konto zniesie jeszcze teraz. Przy ok. 25 na minutę OpenAI wstrzymuje całe konto na 15-40 s, także świeży proces, a jedno na 3 s przechodzi bez końca (zmierzone
    28.12.2026, krok-2/proby/tempo.py). Lepiej więc pytać rzadziej niż stać: kto patrzy na grę, pyta najpierw tutaj. Słuch nie pyta, ale też się liczy."""
    POJEMNOSC, CO_ILE_S = 8.0, 3.0

    def __init__(self, zegar=time.monotonic):
        self.zegar, self.ile, self.o, self.zamek = zegar, self.POJEMNOSC, zegar(), threading.Lock()

    def _dolej(self):
        teraz = self.zegar()
        self.ile, self.o = min(self.POJEMNOSC, self.ile + (teraz - self.o) / self.CO_ILE_S), teraz

    def jest(self) -> bool:
        with self.zamek:
            self._dolej()
            return self.ile >= 1

    def wez(self):
        with self.zamek:
            self._dolej()
            self.ile = max(0.0, self.ile - 1)

    def pusty(self):
        """Konto właśnie stało: ma mniej, niż myśleliśmy."""
        with self.zamek:
            self._dolej()
            self.ile = 0.0


class Astra:
    def __init__(self, model: str = MODEL):
        self.zapas = Zapas()
        self.model, self.proces, self.numer = model, None, 0
        self.zamek, self.pisze = threading.RLock(), threading.Lock()
        self.odpowiedzi: dict[int, queue.SimpleQueue] = {}     # numer pytania -> kto na nie czeka
        self.watki: dict[str, queue.SimpleQueue] = {}          # wątek -> kto słucha, co się w nim dzieje
        self.uzyte_narzedzia: list[str] = []
        self.zlamana = False                                   # odcięty wątek jednak czegoś użył: do końca sesji nie pytamy jej o nic
        self.limit: tuple[float, float | None] = (-LIMIT_CO_S, None)

    # ---- rozmowa z app-serverem: jedna linia JSON na wiadomość, wiele pytań naraz ----
    def _start(self):
        with self.zamek:
            if self.zlamana:
                raise BrakAstry("narzedzie")
            if self.proces is not None and self.proces.poll() is None:
                return self.proces
            program = next((p for p in CODEX if p.is_file()), None)
            if program is None:
                raise BrakAstry("nie ma")
            p = self.proces = subprocess.Popen([str(program), "app-server", *(x for c in BEZ for x in ("-c", c))], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="/private/tmp",
                                               env={k: os.environ[k] for k in SRODOWISKO if k in os.environ})
            os.set_blocking(p.stdin.fileno(), False)
            threading.Thread(target=self._czytaj, args=(p,), daemon=True).start()
            # bez experimentalApi serwer odrzuca odcięte wątki, zamiast po cichu dać zwykły
            self._pytaj(p, "initialize", {"clientInfo": {"name": "sowa", "title": "Owlhands", "version": "1"}, "capabilities": {"experimentalApi": True}}, START_S)
            self._wyslij(p, {"method": "initialized"})
            return p

    def _czytaj(self, p):
        for l in p.stdout:
            try:
                m = json.loads(l)
            except ValueError:
                continue
            if "id" in m and "method" in m:        # prośba o zgodę albo narzędzie
                self._narzedzie(p, m["method"])
                return
            if "id" in m:
                if (k := self.odpowiedzi.get(m["id"])) is not None:
                    k.put(m)
                continue
            d = m.get("params") or {}
            el = d.get("item") or {}
            if str(m.get("method", "")).startswith("item/") and el.get("type", "agentMessage") not in WOLNO:
                self._narzedzie(p, el["type"])
                return
            if (k := self.watki.get(d.get("threadId"))) is not None:
                k.put(m)
        self._koniec(p, "padla")

    def _narzedzie(self, p, co: str):
        """Blokada zawiodła, np. po aktualizacji ChatGPT. Lepiej nie mieć Astry wcale niż mieć ją z dostępem do plików."""
        self.zlamana = True
        self.uzyte_narzedzia.append(co)
        print(f"  (Astra: odcięty wątek chciał użyć „{str(co)[:60]}”, więc do końca sesji jej nie używam)")
        self._koniec(p, "narzedzie")

    def _koniec(self, p, co: str):
        with contextlib.suppress(OSError):
            p.kill()
        for k in [*self.odpowiedzi.values(), *self.watki.values()]:
            k.put({"brak": co, "proces": p})

    def _wyslij(self, p, m: dict):
        dane, koniec = (json.dumps(m, ensure_ascii=False) + "\n").encode(), time.time() + PISZE_S
        with self.pisze:
            while dane:
                try:
                    dane = dane[os.write(p.stdin.fileno(), dane):]
                except BlockingIOError:
                    if time.time() > koniec:       # kawałek wiadomości już poszedł, więc ten proces jest do wymiany
                        p.kill()
                        raise BrakAstry("padla") from None
                    select.select([], [p.stdin], [], 0.05)
                except (OSError, ValueError):
                    raise BrakAstry("padla") from None

    @staticmethod
    def _odbierz(p, k: queue.SimpleQueue, koniec: float, dosc) -> dict:
        while True:
            if dosc():
                raise BrakAstry("dosc")
            if (zostalo := koniec - time.time()) <= 0:
                raise BrakAstry("czas")
            with contextlib.suppress(queue.Empty):
                m = k.get(timeout=min(0.05, zostalo))
                if "brak" not in m:
                    return m
                if m["proces"] is p:               # koniec poprzedniego procesu nikogo już nie dotyczy
                    raise BrakAstry(m["brak"])

    def _nastepny(self) -> int:
        with self.zamek:
            self.numer += 1
            return self.numer

    def _pytaj(self, p, metoda: str, dane: dict, limit_s: float, dosc=lambda: False) -> dict:
        n, k = self._nastepny(), queue.SimpleQueue()
        self.odpowiedzi[n] = k
        try:
            self._wyslij(p, {"id": n, "method": metoda, "params": dane})
            m = self._odbierz(p, k, time.time() + limit_s, dosc)
        finally:
            self.odpowiedzi.pop(n, None)
        if "error" in m:
            raise BrakAstry("odmowa", f"Astra odmówiła: {str((m['error'] or {}).get('message'))[:160]}")
        return m["result"]

    # ---- to, czego używa Owlhands ----
    def zapytaj(self, wejscie: list, rola: str, ksztalt: dict | None = None, limit_s: float = 60.0, effort: str = "low", dosc=lambda: False) -> str:
        """Jedno pytanie w nowym, odciętym wątku. ksztalt: schemat JSON odpowiedzi. dosc: sprawdzana na bieżąco; gdy prawda, pytanie kończy się od razu.
        Można pytać z wielu wątków naraz."""
        p, koniec = self._start(), time.time() + limit_s
        ile = lambda: max(0.05, koniec - time.time())  # noqa: E731
        nowy = self._pytaj(p, "thread/start", {"model": self.model, "cwd": "/private/tmp", "sandbox": "read-only", "approvalPolicy": "never", "ephemeral": True,
                                                "baseInstructions": rola, "developerInstructions": rola} | ODCIETY, ile(), dosc)
        if nowy.get("isolatedDynamicTools") is not True or nowy.get("instructionSources"):      # po aktualizacji ChatGPT pole może znaczyć co innego: wtedy nie wysyłamy nic
            self.zlamana = True
            print("  (Astra: Codex nie potwierdził, że wątek jest odcięty, więc do końca sesji jej nie używam)")
            raise BrakAstry("nieodcieta")
        watek = nowy["thread"]["id"]
        k, tura, skonczona, odp = queue.SimpleQueue(), None, False, []
        self.watki[watek] = k
        self.zapas.wez()
        try:
            tura = (self._pytaj(p, "turn/start", {"threadId": watek, "effort": effort, "input": wejscie} | ({"outputSchema": ksztalt} if ksztalt else {}), ile(), dosc).get("turn") or {}).get("id")
            while True:
                m = self._odbierz(p, k, koniec, dosc)
                d = m.get("params") or {}
                if m.get("method") == "item/completed" and (d.get("item") or {}).get("type") == "agentMessage":
                    odp.append(d["item"].get("text", ""))
                elif m.get("method") == "turn/completed":
                    t, skonczona = d.get("turn") or {}, True
                    break
        finally:
            self.watki.pop(watek, None)
            if not skonczona and tura and p.poll() is None:      # spóźniona odpowiedź tylko zjadałaby limit
                with contextlib.suppress(BrakAstry):
                    self._wyslij(p, {"id": self._nastepny(), "method": "turn/interrupt", "params": {"threadId": watek, "turnId": tura}})
        if t.get("status") not in (None, "completed"):
            raise BrakAstry("odmowa", f"Astra nie odpowiedziała: {str((t.get('error') or {}).get('message') or t.get('status'))[:200]}")
        if not odp or not odp[-1].strip():
            raise BrakAstry("pusto")
        return odp[-1].strip()

    def jest(self) -> bool:
        """Czy w ogóle jest kogo pytać."""
        return not self.zlamana and any(p.is_file() for p in CODEX)

    def ostatnio_zuzyte(self) -> float | None:
        """To samo co zuzyte(), ale bez czekania: bez sieci tamto stoi kilka sekund, a tu czeka gra. Świeża liczba przyjdzie w tle."""
        if time.monotonic() - self.limit[0] >= LIMIT_CO_S:
            threading.Thread(target=self.zuzyte, daemon=True).start()
        return self.limit[1]

    def zuzyte(self) -> float | None:
        """Ile procent limitu ChatGPT już poszło, z najbardziej zużytego okna. None: nie wiadomo. Pamiętane przez minutę."""
        kiedy, ile = self.limit
        if time.monotonic() - kiedy < LIMIT_CO_S:
            return ile
        self.limit = time.monotonic(), ile           # inne wątki nie pytają w tym czasie o to samo
        with contextlib.suppress(BrakAstry, AttributeError, TypeError, ValueError):
            r = self._pytaj(self._start(), "account/rateLimits/read", {}, 5.0)["rateLimits"]
            okna = [float(o["usedPercent"]) for o in (r.get("primary"), r.get("secondary")) if o and o.get("usedPercent") is not None]
            ile = 100.0 if r.get("rateLimitReachedType") or r.get("spendControlReached") else max(okna) if okna else None
            self.limit = time.monotonic(), ile
        return ile

    def zamknij(self):
        with self.zamek:
            p, self.proces = self.proces, None
        if p is not None and p.poll() is None:
            p.terminate()
