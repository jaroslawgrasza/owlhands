"""Sowa w telefonie. iPhone jest drugim otworem tej samej dziupli: dostaje to samo co notch, a to, co na nim stukniesz albo powiesz, wraca tu tą samą drogą
co klik w notchu i słowo do mikrofonu. Nie ma więc drugiej Sowy ani drugiego zestawu zasad: zgody, hamulce i pamięć są jedne.

Z telefonem rozmawia „Łącznik Sowy.app” (sowa-iphone/lacznik): on trzyma sieć, szyfr, ekran i mysz, a tutaj przychodzi przez gniazdo na tym Macu.
Jedna linia JSON na wiadomość, w obie strony.

Do telefonu: to, co idzie na wyspę (pokaz), a do tego witaj {pid}, dziennik {wpisy}, widget_jest {jest} i odpowiedzi na „daj”.
Z telefonu: polecenie {tekst}, mow {stan: start|ciagle|koniec|porzuc}, glos {b: dźwięk 16 kHz s16le w base64}, daj {co, tekst}, zapomnij {rodzaj, numer},
wylacz, oraz wszystko z WOLNO, czyli to, co potrafi klik w notchu.

Nic stąd nie może opóźnić ani wywrócić Sowy: osobny wątek, własne bufory, a błąd zostawia jeden wiersz w zapisie."""

import base64
import ctypes
import json
import os
import queue
import selectors
import signal
import threading
import time
from pathlib import Path

import numpy as np

import jezyk
import pasek
import ucho
import wyspa
from jezyk import t

GNIAZDO = Path.home() / "Library/Application Support/Sowa/telefon.sock"
PEERTOKEN = 6   # LOCAL_PEERTOKEN z sys/un.h
LACZNIK, ZESPOL = "pl.sowa.lacznik", os.environ.get("OWLHANDS_ZESPOL", "")   # numer zespołu Apple, który podpisał łącznik; bez niego telefonu nie ma
NAJDLUZSZA_LINIA, NAJWIEKSZY_BUFOR = 1 << 20, 16 << 20
# to, co może klik w notchu. Reszty Sowa z tego gniazda nie przyjmuje
WOLNO = {"stop", "zgoda", "cofnij", "ustaw", "mikrofon", "kamera", "rozmowa", "agent_stop", "agent_pokaz", "plan_usun", "schowaj"}
TRWALE = ("mikrofon", "kamera", "rozmowa", "agenci", "podglad", "ustawienia")
POMIJA = {"rysuj", "celuje", "zmaz", "dlon", "panel"}   # pióro widać na przesyłanym ekranie, a panel telefon ma własny
Z_WIDGETU = ("nr", "rodzaj", "tytul", "nazwa", "sekundy", "schowana", "zamknij", "pokaz")   # kodu i zdjęć nie wozi: widget ogląda się na ekranie Maca
WPISOW, PO_ODPOWIEDZI_S = 40, 1.0
LIMIT_FIN_S = 3.0
CISZA_PRZED_KONCEM = 7     # bloków ciszy dokładanych po puszczeniu przycisku: bez nich Soniox gubi końcówkę ostatniego słowa
PORZUC = object()


def _podpisany(paszport: bytes, warunek: str) -> bool:
    """Czy działający program o tym paszporcie (audit token) spełnia warunek podpisu. Przez Security, bo „codesign --verify +pid” na macOS 27 odrzuca każdy
    program, nawet Findera (26.12.2026: Sowa nie wpuszczała przez to własnego łącznika)."""
    import objc
    from Foundation import NSData, NSDictionary
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    sec = ctypes.CDLL("/System/Library/Frameworks/Security.framework/Security")
    wsk, u32 = ctypes.c_void_p, ctypes.c_uint32
    cf.CFStringCreateWithCString.restype, cf.CFStringCreateWithCString.argtypes = wsk, (wsk, ctypes.c_char_p, u32)
    cf.CFRelease.argtypes = (wsk,)
    sec.SecRequirementCreateWithString.argtypes = sec.SecCodeCopyGuestWithAttributes.argtypes = None
    kto = NSDictionary.dictionaryWithObject_forKey_(NSData.dataWithBytes_length_(paszport, len(paszport)), "audit")
    kod, wymog = wsk(), wsk()
    napis = wsk(cf.CFStringCreateWithCString(None, warunek.encode(), 0x08000100))
    try:
        return (sec.SecRequirementCreateWithString(napis, u32(0), ctypes.byref(wymog)) == 0
                and sec.SecCodeCopyGuestWithAttributes(None, wsk(objc.pyobjc_id(kto)), u32(0), ctypes.byref(kod)) == 0
                and sec.SecCodeCheckValidity(kod, u32(0), wymog) == 0)
    finally:
        for w in (napis, kod, wymog):
            if w:
                cf.CFRelease(w)


def z_lacznika(s) -> bool:
    """Łącznik wpuszcza do klawiatury i mikrofonu człowieka z telefonem. Agent ma terminal, więc sam identyfikator programu nie wystarczy: liczy się podpis."""
    return bool(ZESPOL) and _podpisany(s.getsockopt(pasek.LOCAL, PEERTOKEN, 32), f'identifier "{LACZNIK}" and anchor apple generic and certificate leaf[subject.OU] = "{ZESPOL}"')


class Klient:
    def __init__(self):
        self.reszta, self.wyjscie = b"", bytearray()


class Telefon(pasek.Pasek):
    def __init__(self, sowa, czy_wyciszony, gniazdo=GNIAZDO, wpusc=z_lacznika, ucho_telefonu=None):
        super().__init__(None, None, gniazdo)
        self.sowa, self.wpusc = sowa, wpusc
        self.skrzynka: queue.SimpleQueue = queue.SimpleQueue()
        self.zamek, self.trwale, self.scena, self.widget = threading.Lock(), {}, [], False
        self.sprawdz_dziennik, self.prob, self.ostatni_wpis, self.przeczytana_o = 0.0, 0, 0, 0.0
        self.pyt = time.time_ns() % (1 << 30)   # numery pytań: po ponownym uruchomieniu nie mogą się powtórzyć, bo telefon mógł zapamiętać stary
        self.ucho = ucho_telefonu or UchoTelefonu(sowa, czy_wyciszony)

    def _powiedz(self, tekst: str):
        if tekst != self.ostatni:
            self.ostatni = tekst
            print(f"  (telefon: {tekst})")

    # ---------- do telefonu ----------
    def oglos_wyspe(self, t: str, dane: dict):
        """To, co właśnie poszło do notcha. Wraca od razu i z każdego wątku."""
        try:
            if t in POMIJA:
                return
            if t in ("widget", "tablica", "aplikacja"):
                dane = {k: dane[k] for k in Z_WIDGETU if k in dane}
            zd = {"t": t, **dane}
            with self.zamek:
                if t == "pyta":   # dwa pytania mogą mieć tę samą treść, a zgoda dotyczy jednego
                    self.pyt += 1
                    zd["pyt"] = self.pyt
                    if jezyk.J != "pl" and zd.get("uwaga") == jezyk.t("Możesz pokazać kciuk."):   # dotyczy kamery Maca; aplikacja 2.0 pomija ją, ale poznaje po polskim zdaniu
                        del zd["uwaga"]
                if t in TRWALE:
                    self.trwale[t] = zd
                elif t in ("spoczynek", "cisza"):
                    self.scena = []
                elif t in ("slyszy", "przerwane"):
                    self.scena = [zd]
                elif t in ("plan", "dziala", "pyta", "odpowiedz"):   # odpowiedź zostaje sama, a plan i krok stoją razem
                    self.scena = [x for x in self.scena if x["t"] != t and t != "odpowiedz"] + [zd]
            if t == "odpowiedz":
                self.przeczytana_o = time.time() + wyspa.czas_czytania(dane.get("tekst") or "")
            if t in ("odpowiedz", "przerwane", "spoczynek", "cisza"):
                self.sprawdz_dziennik, self.prob = time.time() + PO_ODPOWIEDZI_S, 3
            if self.klienci:
                self.skrzynka.put(zd)
                self.oglos()
        except Exception as blad:  # noqa: BLE001
            self._powiedz(repr(blad))

    def wyslij(self, **zd):
        self.skrzynka.put(zd)
        self.oglos()

    def _na_start(self) -> list[dict]:
        with self.zamek:
            if self.scena and self.scena[0]["t"] == "odpowiedz" and time.time() > self.przeczytana_o:   # tę notch już schował; w śladzie i tak jest
                self.scena = []
            trwale, scena = list(self.trwale.values()), list(self.scena)
        return [{"t": "witaj", "pid": os.getpid()}, *trwale, *scena, self._dziennik(), {"t": "widget_jest", "jest": self.widget}]

    def _pytanie(self) -> int | None:
        with self.zamek:
            return next((x["pyt"] for x in self.scena if x["t"] == "pyta"), None)

    def _minutniki(self) -> list[dict]:
        w = self.sowa.widgety
        with w.zamek:
            chodza = [(nr, x, x["od"] + x["sekundy"] - time.time()) for nr, x in w.pokazane.items() if w._odlicza(x)]
        return [{"nr": nr, "tytul": x.get("tytul", ""), "ile": x["sekundy"], "zostalo": round(z, 1)} for nr, x, z in chodza if z > 0]

    # ---------- dane ----------
    def _baza(self):
        return self.sowa.dosw.baza if getattr(self.sowa, "dosw", None) else None

    @staticmethod
    def _wpis(w) -> dict:
        return {"nr": w.numer, "kiedy": w.kiedy, "polecenie": w.polecenie, "odpowiedz": w.odpowiedz, "stan": w.stan, "akcje": w.akcje, "aplikacja": w.aplikacja}

    def _dziennik(self) -> dict:
        baza = self._baza()
        wpisy = baza.dziennik(WPISOW) if baza else []
        self.ostatni_wpis = max([w.numer for w in wpisy], default=self.ostatni_wpis)
        return {"t": "dziennik", "wpisy": [self._wpis(w) for w in wpisy]}

    def _nowe_wpisy(self):
        self.prob -= 1   # wpis powstaje dopiero, gdy model obejrzy efekt, czyli czasem kilka sekund po odpowiedzi
        self.sprawdz_dziennik = time.time() + 2.5 if self.prob > 0 else 0.0
        baza = self._baza()
        nowe = [w for w in baza.dziennik(5) if w.numer > self.ostatni_wpis] if baza else []
        if nowe:
            self.ostatni_wpis = max(w.numer for w in nowe)
            self.skrzynka.put({"t": "dziennik_nowe", "wpisy": [self._wpis(w) for w in nowe]})

    def _widget(self):
        w = getattr(self.sowa, "widgety", None)
        jest = bool(w and w.na_wierzchu)
        if jest != self.widget:
            self.widget = jest
            self.skrzynka.put({"t": "widget_jest", "jest": jest})

    def daj(self, co: str, tekst: str = "") -> dict | None:
        s, baza = self.sowa, self._baza()
        if co == "dziennik":
            return self._dziennik()
        if co == "szukaj":
            return {"t": "znalezione", "tekst": tekst, "wpisy": [self._wpis(w) for w in (baza.szukaj(tekst, ile=30) if baza else [])]}
        if co == "pamiec":
            return {"t": "pamiec", "fakty": [{"nr": f.numer, "tekst": f.tekst, "kiedy": f.powstal} for f in (baza.fakty() if baza else [])],
                    "drogi": [{"nr": d.numer, "nazwa": d.nazwa, "aplikacja": d.aplikacja or "", "udane": d.udane, "kroki": d.kroki} for d in (baza.drogi() if baza else [])]}
        if co == "agenci":
            return {"t": "wszyscy_agenci", "agenci": [self._agent(a) for a in sorted(s.agenci.agenci.values(), key=lambda a: -a.start)[:30]]}
        if co == "plany":
            return {"t": "plany", "plany": self._plany(), "minutniki": self._minutniki()}
        if co == "sesje":
            return {"t": "sesje", "sesje": self._sesje()}
        return None

    @staticmethod
    def _agent(a) -> dict:
        return {"numer": a.numer, "nazwa": a.nazwa, "zadanie": a.zadanie, "stan": a.stan, "etapy": list(a.etapy), "etap": a.etap, "kroki": list(a.kroki),
                "start": a.start, "koniec": a.koniec, "wynik": a.wynik, "uwaga": a.uwaga, "pyta": a.pytanie[1] if a.pytanie else "", "pliki": [Path(p).name for p in a.pliki]}

    def _plany(self) -> list[dict]:
        from dziupla import kiedy_krotko, nazwa_rzeczy
        lista = self.sowa.pory
        with lista.zamek:
            teraz = lista.teraz()
            return [{"nr": r.numer, "kiedy": kiedy_krotko(r, teraz), "co": nazwa_rzeczy(r), "pelne": r.co, "zrob": r.zrob, "powtarza": r.pora.powtarzana}
                    for r in sorted(lista.rzeczy, key=lambda r: r.termin.timestamp())]

    def _sesje(self) -> list[dict]:
        sesje, wynik = self.sowa.sesje, []
        for nr, d in sesje.teraz_robia().items():
            o = sesje.opis(nr)
            wynik.append({"id": nr, "tytul": str(o.get("title") or t("Sesja")), "stan": str(d.get("status") or ""), "kiedy": d.get("statusUpdatedAt", 0) / 1000})
        return sorted(wynik, key=lambda w: -w["kiedy"])[:20]

    # ---------- z telefonu ----------
    def przyjmij(self, zd: dict):
        s, t = self.sowa, zd.get("t")
        if t == "glos":
            self.ucho.dzwiek(base64.b64decode(zd.get("b") or ""))
        elif t == "mow":
            self.ucho.mow(str(zd.get("stan")))
        elif t == "polecenie":
            if tekst := " ".join(str(zd.get("tekst") or "").split())[:4000]:
                self.ucho.napisane(tekst)
        elif t == "daj":
            threading.Thread(target=self._oddaj, args=(str(zd.get("co")), str(zd.get("tekst") or "")), daemon=True).start()   # szukanie w pamięci nie wstrzymuje głosu
        elif t == "zapomnij":
            baza, numer = self._baza(), zd.get("numer")
            if baza and isinstance(numer, int):
                (baza.usun_fakt if zd.get("rodzaj") == "fakt" else baza.usun_droge)(numer)
                self.skrzynka.put(self.daj("pamiec"))
        elif t == "wylacz":
            print("  (wyłączona z telefonu)")
            os.kill(os.getpid(), signal.SIGTERM)
        elif t == "zgoda":
            with s.zamek:   # pytanie zmienia się razem z numerem pod tym zamkiem, więc między sprawdzeniem a przyjęciem zgody nie wejdzie następne
                if aktualna := "pyt" not in zd or zd["pyt"] == self._pytanie():
                    s.od_wyspy(dict(zd))
            if not aktualna:   # palec trafił w poprzednie pytanie, zanim telefon zobaczył to
                self._powiedz("odpowiedź na pytanie, którego już nie ma")
                for x in self._na_start():
                    self.skrzynka.put(x)
        elif t in WOLNO:
            s.od_wyspy({k: v for k, v in zd.items()})

    def _oddaj(self, co: str, tekst: str):
        try:
            if (odp := self.daj(co, tekst)) is not None:
                self.wyslij(**odp)
        except Exception as blad:  # noqa: BLE001
            self._powiedz(repr(blad))

    # ---------- gniazdo ----------
    def _sluchaj(self):
        with selectors.DefaultSelector() as wybor:
            wybor.register(self.nasluch, selectors.EVENT_READ, self._przyjmij)
            wybor.register(self.budzony, selectors.EVENT_READ, lambda s, w: s.recv(4096))
            while not self.koniec.is_set():
                for klucz, co in wybor.select(0.5 if self.klienci else None):
                    if klucz.fileobj in self.klienci:
                        if co & selectors.EVENT_READ:
                            self._czytaj(klucz.fileobj, wybor)
                        continue
                    klucz.data(klucz.fileobj, wybor)
                if self.klienci:
                    self._widget()
                    if self.sprawdz_dziennik and time.time() > self.sprawdz_dziennik:
                        self._nowe_wpisy()
                self._rozeslij(wybor)

    def _przyjmij(self, nasluch, wybor):
        try:
            s, _ = nasluch.accept()
        except (BlockingIOError, ConnectionAbortedError):
            return
        try:
            nasz = pasek.uzytkownik(s) == os.getuid() and self.wpusc(s)
        except Exception as blad:  # noqa: BLE001
            self._powiedz(repr(blad))
            nasz = False
        if not nasz:
            s.close()
            return
        for stary in list(self.klienci):   # łącznik wstał od nowa: stare połączenie już nikomu nie służy
            self._rozlacz(stary, wybor)
        s.setblocking(False)
        k = self.klienci[s] = Klient()
        wybor.register(s, selectors.EVENT_READ, self._czytaj)
        while not self.skrzynka.empty():
            self.skrzynka.get()
        k.wyjscie += b"".join(self._linia(zd) for zd in self._na_start())

    def _rozlacz(self, s, wybor):
        super()._rozlacz(s, wybor)
        if not self.klienci:
            self.ucho.mow("porzuc")   # telefon zniknął w pół zdania: mikrofon Maca wraca do ucha

    @staticmethod
    def _linia(zd: dict) -> bytes:
        return json.dumps(zd, ensure_ascii=False, default=lambda o: float(o) if hasattr(o, "__float__") else str(o)).encode() + b"\n"   # punkty bywają liczbami numpy

    def _czytaj(self, s, wybor):
        k = self.klienci[s]
        try:
            kawalek = s.recv(1 << 16)
        except BlockingIOError:
            return
        except OSError:
            kawalek = b""
        *linie, k.reszta = (k.reszta + kawalek).split(b"\n")
        for linia in linie:
            try:
                zd = json.loads(linia)
                if isinstance(zd, dict) and isinstance(zd.get("t"), str):
                    self.przyjmij(zd)
            except Exception as blad:  # noqa: BLE001  (jedna zła wiadomość nie odbiera telefonu)
                self._powiedz(repr(blad))
        if not kawalek or len(k.reszta) > NAJDLUZSZA_LINIA:
            self._rozlacz(s, wybor)

    def _rozeslij(self, wybor):
        paczka = []
        while not self.skrzynka.empty():
            paczka.append(self._linia(self.skrzynka.get()))
        for s, k in list(self.klienci.items()):
            k.wyjscie += b"".join(paczka)
            try:
                while k.wyjscie and (ile := s.send(k.wyjscie[:1 << 16])):
                    del k.wyjscie[:ile]
            except BlockingIOError:
                pass
            except OSError:
                self._rozlacz(s, wybor)
                continue
            if len(k.wyjscie) > NAJWIEKSZY_BUFOR:
                self._rozlacz(s, wybor)
                continue
            wybor.modify(s, selectors.EVENT_READ | (selectors.EVENT_WRITE if k.wyjscie else 0), self._czytaj)


# ---------- ucho ----------
class UchoTelefonu:
    """Mikrofon telefonu zamiast mikrofonu Maca. Dwa sposoby:

    start...koniec: trzymasz przycisk i mówisz. Koniec zdania wyznacza palec, a nie cisza, więc tekst jest gotowy szybciej niż przy Macu, a oddech w połowie
    niczego nie rozcina. Sowa i tak zaczyna myśleć w trakcie, na każdej pauzie, tak samo jak przy zwykłym uchu.
    ciagle...koniec: ręce wolne. Zdania dzieli to samo ucho co na Macu (ucho.przetwarzaj), tylko dźwięk przychodzi z telefonu.

    Mikrofon Maca na ten czas milknie, inaczej ktoś, kto stoi obok, byłby słyszany dwa razy."""

    def __init__(self, sowa, czy_wyciszony, rozpoznawanie=ucho.Rozpoznawanie):
        self.sowa, self.czy_wyciszony, self._rozpoznawanie = sowa, czy_wyciszony, rozpoznawanie
        self.kolejka, self.bloki, self.reszta, self.rozp, self.powiedziane = queue.Queue(), None, b"", None, None
        self.zamek = threading.Lock()
        threading.Thread(target=sowa.sluchacz, args=(self.kolejka, True), daemon=True, name="telefon-sluchacz").start()

    # ---- z gniazda ----
    def mow(self, stan: str):
        if stan in ("start", "ciagle"):
            with self.zamek:
                bylo = self.powiedziane if self.bloki is not None and stan == "ciagle" else None   # palec przesunął się na „zostań na linii” w pół zdania
                if self.bloki is not None:
                    self.bloki.put(PORZUC)
                self.bloki, self.reszta, self.powiedziane = queue.Queue(), b"", [] if stan == "start" else None
                for blok in bylo or ():
                    self.bloki.put(blok)
                self.sowa.wyciszona.value = True
                self.sowa.przywolana_do = time.time() + 3600   # kto trzyma przycisk, mówi do Sowy: jak „Sowa, …”
                threading.Thread(target=self._pilnuj, args=(self._jedno if stan == "start" else self._ciagle, self.bloki), daemon=True, name="telefon-ucho").start()
        elif self.bloki is not None and stan in ("koniec", "porzuc"):
            self.bloki.put(None if stan == "koniec" else PORZUC)

    def dzwiek(self, dane: bytes):
        bloki = self.bloki
        if bloki is None:
            return
        self.reszta += dane
        ile = ucho.BLOK * 2
        while len(self.reszta) >= ile:
            bloki.put(blok := np.frombuffer(self.reszta[:ile], dtype="<i2").astype(np.float32) / 32768)
            if self.powiedziane is not None:
                self.powiedziane.append(blok)
            self.reszta = self.reszta[ile:]

    def napisane(self, tekst: str):
        """Zdanie z klawiatury telefonu idzie tą samą drogą co wypowiedziane, razem ze „stop” i odpowiedzią na pytanie."""
        self.sowa.przywolana_do = (teraz := time.time()) + 1
        self.kolejka.put(("tekst", tekst, teraz, 0.0, 0.0))

    # ---- słuchanie ----
    def _pilnuj(self, slucha, bloki):
        try:
            self.rozp = self.rozp or self._rozpoznawanie()
            slucha(bloki)
        except Exception as blad:  # noqa: BLE001
            print(f"  (ucho telefonu: {blad!r})")
            self.kolejka.put(("blad", t("Nie usłyszałam: {powod}.", powod=ucho.czemu(blad))))
        finally:
            with self.zamek:
                if self.bloki is bloki:   # nowe naciśnięcie mogło już przejąć mikrofon
                    self.bloki = None
                    self.sowa.wyciszona.value = bool(self.czy_wyciszony() or self.sowa.na_glos.trwa)

    def _jedno(self, bloki):
        w, nagranie = self.rozp.zacznij(), []
        self.kolejka.put(("mowa", time.time()))
        zebrane = slyszane = ""
        prosby, cichych, proba, puszczone, bylo_pelne = 0, 0, 1, 0.0, ""
        zapytane, szczyt, start = False, 0.0, time.time()

        def dokoncz():
            nonlocal prosby
            prosby += 1
            w.dokoncz()

        while True:
            try:
                blok = bloki.get(timeout=0.02)
            except queue.Empty:
                blok = ()
            if blok is PORZUC:
                w.porzuc()
                self.sowa.przywolana_do = 0.0
                self.kolejka.put(("cisza", False))
                return
            if blok is None and not puszczone:
                puszczone = time.time()
                for _ in range(CISZA_PRZED_KONCEM):
                    w.dodaj(np.zeros(ucho.BLOK, np.float32))
                dokoncz()
            elif blok is not None and len(blok) and not puszczone:
                nagranie.append(blok)
                w.dodaj(blok)
                glosnosc = float(np.sqrt(np.mean(blok ** 2)))
                szczyt = max(0.995 * szczyt, glosnosc)
                cichych = cichych + 1 if glosnosc < max(ucho.PROG_MOWY, 0.12 * szczyt) else 0   # telefon jest blisko ust, więc ciszę mierzy się wobec głosu
                if not cichych:
                    zapytane = False
                if len(nagranie) % 3 == 0:
                    self.kolejka.put(("poziom", min(1.0, glosnosc / 0.08)))
                if cichych >= ucho.CISZA_WCZESNA and not zapytane and w.hipoteza:   # pauza: niech Sowa zacznie myśleć, zanim palec się podniesie
                    zapytane = True
                    dokoncz()
            pelne = False
            while not w.segmenty.empty():
                znak, tekst, *_ = w.segmenty.get()
                prosby -= znak == "<fin>"
                if not ucho.OBCY_ALFABET.fullmatch(tekst):
                    zebrane = ucho.sklej(zebrane, tekst)
                pelne = True
            razem = ucho.sklej(zebrane, w.hipoteza)
            if razem and not puszczone and (razem != slyszane or pelne and razem != bylo_pelne):
                slyszane, bylo_pelne = razem, razem if pelne else bylo_pelne
                self.kolejka.put(("slychac", razem, pelne and not w.hipoteza))
            if (blad := w.blad()) is not None:
                if proba >= 3 or isinstance(blad, ucho.BrakSieci):
                    raise blad
                proba, zebrane, prosby = proba + 1, "", 0
                w.porzuc()
                w = self.rozp.zacznij()
                for b in nagranie:
                    w.dodaj(b)
                if puszczone:
                    puszczone = time.time()
                    dokoncz()
                continue
            if puszczone and (prosby <= 0 or time.time() - puszczone > LIMIT_FIN_S):
                w.porzuc()
                if razem:
                    self.kolejka.put(("tekst", razem, puszczone, time.time() - puszczone, puszczone - start))
                else:
                    self.sowa.przywolana_do = 0.0
                    self.kolejka.put(("cisza", False))
                return

    def _ciagle(self, bloki):
        zostalo = -1   # ile bloków ciszy domyka jeszcze ostatnie zdanie; -1: telefon dalej słucha

        def nastepny():
            nonlocal zostalo
            if zostalo < 0:
                blok = bloki.get()
                if blok is PORZUC:
                    return None
                if blok is not None:
                    self.sowa.przywolana_do = time.time() + 3600   # każde zdanie z tej rozmowy jest do niej, a pętla gasi to po każdym
                    return blok
                zostalo = round(2.4 / ucho.BLOK_S)
            if not zostalo:
                return None
            zostalo -= 1
            time.sleep(ucho.BLOK_S)   # w tempie dźwięku: Soniox odpowiada w prawdziwym czasie, a nie w blokach
            return np.zeros(ucho.BLOK, np.float32)

        ucho.przetwarzaj(nastepny, self.kolejka, self.sowa.wyciszenie_do, self.rozp, dosc=self.sowa.dosc, strojenie=self.sowa.dziupla.strojenie)
        self.sowa.przywolana_do = 0.0
