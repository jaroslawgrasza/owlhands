"""To, co gra na Macu, głośność i jasność ekranu: wprost przez system, jak klawisze u góry klawiatury.

„Zatrzymaj muzykę” znaczyło dotąd: otwórz Spotify, znajdź „Pause”, kliknij, obejrzyj zrzut. Trwało to 3-11 s i wyciągało program na wierzch. System ma na to
jedno polecenie. Trafia do tego, co ostatnio grało, w dowolnym programie i w dowolnej karcie, a „pauza” i „dalej” to dwa osobne polecenia, a nie przełącznik,
więc powtórzone niczego nie psuje. Skutek widać po tym, które procesy wydają dźwięk.
"""
import ctypes
import re
import struct
import time

import AppKit
import Quartz

import pamiec
from jezyk import t, wg

UCICHNIE_S = 1.5      # tyle program ma na to, żeby naprawdę przestać albo zacząć grać
KROK, MALO, DUZO = 12, 6, 25   # o tyle procent zmienia się głośność i jasność, gdy nikt nie podał liczby
POLECENIA = {"dalej": 0, "pauza": 1, "następny": 4, "poprzedni": 5}


class NieWyszlo(Exception):
    """Zdanie dla modelu: co było zrobione i dlaczego to nie wystarczyło."""


class _Adres(ctypes.Structure):
    _fields_ = [("co", ctypes.c_uint32), ("zakres", ctypes.c_uint32), ("element", ctypes.c_uint32)]


class System:
    """Dźwięk zna CoreAudio, odtwarzacze MediaRemote, a jasność DisplayServices. Dwie ostatnie to biblioteki systemowe bez dokumentacji:
    gdy Apple je zmieni, funkcja tylko powie, że się nie udało, i zrobi to model na ekranie."""

    def __init__(self):
        self._ca = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
        self._cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        self._cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
        self._cf.CFRelease.argtypes = [ctypes.c_void_p]
        self._mr = self._ds = None

    # ---- CoreAudio ----
    @staticmethod
    def _adres(co: str, zakres: str = "glob") -> _Adres:
        return _Adres(*(struct.unpack(">I", s.encode())[0] for s in (co, zakres)), 0)

    def _dane(self, obiekt: int, co: str, zakres: str = "glob") -> bytes:
        a, ile = self._adres(co, zakres), ctypes.c_uint32()
        if self._ca.AudioObjectGetPropertyDataSize(obiekt, ctypes.byref(a), 0, None, ctypes.byref(ile)) or not ile.value:
            return b""
        bufor = (ctypes.c_char * ile.value)()
        return b"" if self._ca.AudioObjectGetPropertyData(obiekt, ctypes.byref(a), 0, None, ctypes.byref(ile), bufor) else bytes(bufor[:ile.value])

    def _napis(self, obiekt: int, co: str) -> str:
        if len(d := self._dane(obiekt, co)) < 8 or not (wsk := struct.unpack("<Q", d[:8])[0]):
            return ""
        bufor = ctypes.create_string_buffer(512)
        ok = self._cf.CFStringGetCString(wsk, bufor, 512, 0x08000100)
        self._cf.CFRelease(wsk)
        return bufor.value.decode() if ok else ""

    def _ustaw(self, co: str, wartosc) -> bool:
        a, wyjscie = self._adres(co, "outp"), self._wyjscie()
        return bool(wyjscie) and not self._ca.AudioObjectSetPropertyData(wyjscie, ctypes.byref(a), 0, None, 4, ctypes.byref(wartosc))

    def _wyjscie(self) -> int:
        d = self._dane(1, "dOut")
        return struct.unpack("<I", d)[0] if d else 0

    def gra(self) -> dict[int, str]:
        """Procesy, które wydają teraz dźwięk: pid i identyfikator programu. Bez tych, które go nie mają, bo tak wyglądają programy samej Sowy."""
        d, wynik = self._dane(1, "prs#"), {}
        for p in struct.unpack(f"<{len(d) // 4}I", d):
            if self._dane(p, "piro") == b"\x01\0\0\0" and (pakiet_ := self._napis(p, "pbid")) and len(pid := self._dane(p, "ppid")) == 4:
                wynik[struct.unpack("<i", pid)[0]] = pakiet_
        return wynik

    def glosnosc(self) -> float | None:
        a, wolno, wyjscie = self._adres("vmvc", "outp"), ctypes.c_ubyte(), self._wyjscie()
        if not wyjscie or self._ca.AudioObjectIsPropertySettable(wyjscie, ctypes.byref(a), ctypes.byref(wolno)) or not wolno.value:
            return None
        d = self._dane(wyjscie, "vmvc", "outp")
        return struct.unpack("<f", d)[0] if len(d) == 4 else None

    def ustaw_glosnosc(self, x: float):
        self._ustaw("vmvc", ctypes.c_float(x))

    def wyciszone(self) -> bool:
        return self._dane(self._wyjscie(), "mute", "outp") == b"\x01\0\0\0"

    def wycisz(self, tak: bool):
        self._ustaw("mute", ctypes.c_uint32(tak))

    def wyjscie(self) -> str:
        return self._napis(self._wyjscie(), "lnam") or "dźwięku"

    # ---- odtwarzacze ----
    def _odtwarzacz(self):
        if self._mr is None:
            self._mr = ctypes.CDLL("/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote")
            self._mr.MRMediaRemoteSendCommand.argtypes = [ctypes.c_int, ctypes.c_void_p]
            self._mr.MRMediaRemoteSetElapsedTime.argtypes = [ctypes.c_double]
        return self._mr

    def polecenie(self, co: str):
        self._odtwarzacz().MRMediaRemoteSendCommand(POLECENIA[co], None)

    def przewin(self, sekunda: float):
        self._odtwarzacz().MRMediaRemoteSetElapsedTime(float(sekunda))

    # ---- ekran ----
    def _ekran(self) -> tuple:
        """Biblioteka i ekran, którym da się sterować: główny, a gdy to telewizor albo monitor bez sterowania, wbudowany."""
        if self._ds is None:
            self._ds = ctypes.CDLL("/System/Library/PrivateFrameworks/DisplayServices.framework/DisplayServices")
            self._ds.DisplayServicesGetBrightness.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_float)]
            self._ds.DisplayServicesSetBrightness.argtypes = [ctypes.c_uint32, ctypes.c_float]
            self._ds.DisplayServicesCanChangeBrightness.argtypes, self._ds.DisplayServicesCanChangeBrightness.restype = [ctypes.c_uint32], ctypes.c_bool
        _, ekrany, ile = Quartz.CGGetActiveDisplayList(16, None, None)
        glowny = Quartz.CGMainDisplayID()
        return self._ds, next((e for e in sorted(ekrany[:ile], key=lambda e: e != glowny) if self._ds.DisplayServicesCanChangeBrightness(e)), None)

    def jasnosc(self) -> float | None:
        ds, ekran = self._ekran()
        x = ctypes.c_float()
        return None if ekran is None or ds.DisplayServicesGetBrightness(ekran, ctypes.byref(x)) else x.value

    def ustaw_jasnosc(self, x: float):
        ds, ekran = self._ekran()
        ds.DisplayServicesSetBrightness(ekran, x)


class Niemy:
    """Mac bez dźwięku, dla testów i prób: „następny utwór” ze sztucznego Maca nie ma prawa trafić do prawdziwego Spotify."""
    def gra(self) -> dict: return {}
    def polecenie(self, co): pass
    def przewin(self, sekunda): pass
    def glosnosc(self): return None
    def ustaw_glosnosc(self, x): pass
    def wyciszone(self): return False
    def wycisz(self, tak): pass
    def wyjscie(self): return "próbne"
    def jasnosc(self): return None
    def ustaw_jasnosc(self, x): pass


system = System() if pamiec.to_sowa() else Niemy()


def pakiet(sciezka: str) -> str:
    b = AppKit.NSBundle.bundleWithPath_(sciezka)
    return str(b.bundleIdentifier() or "") if b else ""


def nalezy(proces: str, program: str) -> bool:
    """Czy ten proces należy do tego programu. Dźwięk Safari wydaje silnik stron, a w wielu programach osobny proces pomocniczy."""
    return bool(program) and (proces == program or proces.startswith(program + ".") or program == "com.apple.Safari" and proces.startswith("com.apple.WebKit."))


def gra(program: str = "") -> bool:
    """Czy coś teraz gra; program: czy gra właśnie ten."""
    return any(not program or nalezy(p, program) for p in system.gra().values())


def _czekaj(warunek) -> bool:
    koniec = time.time() + UCICHNIE_S
    while not warunek():
        if time.time() > koniec:
            return False
        time.sleep(.04)
    return True


def zrob(czego: str, co: str, program: str = "") -> str:
    """Robi i sprawdza. Zwraca zdanie dla użytkownika. program: tylko to, co gra w nim."""
    return {"odtwarzanie": _odtwarzanie, "głośność": _glosnosc, "jasność": _jasnosc}[czego](co, program)


def _odtwarzanie(co: str, program: str) -> str:
    if co.startswith("od "):
        czas = co[3:].strip()
        system.przewin(sum(int(c) * 60 ** i for i, c in enumerate(reversed(czas.split(":")))))
        return t("Od {czas}.", czas=czas)
    przed = system.gra()
    if program and (not przed or any(not nalezy(b, program) for b in przed.values())):
        raise NieWyszlo("Nie można jednoznacznie ustalić odtwarzacza. Sprawdź właściwy program.")
    system.polecenie(co)
    if co == "pauza":
        if not przed:
            raise NieWyszlo("Żaden program nie wydaje teraz dźwięku. Pauza wysłana, więc jeśli na ekranie coś dalej się odtwarza, zatrzymaj to tam.")
        ucichly = {}
        if not _czekaj(lambda: ucichly.update({p: b for p, b in przed.items() if p not in system.gra()}) or ucichly):
            raise NieWyszlo(f"Pauza wysłana, ale dźwięk dalej wydaje: {', '.join(sorted(set(przed.values())))}. Jeśli to nadal gra, zatrzymaj to na ekranie.")
        if program and not any(nalezy(b, program) for b in ucichly.values()):
            system.polecenie("dalej")   # ucichło co innego, niż miało
            raise NieWyszlo(f"System zatrzymał nie to, co trzeba ({', '.join(ucichly.values())}), więc puściłam to z powrotem. Zatrzymaj właściwe na ekranie.")
        global _pauza_o
        _pauza_o = time.time()
        return t("Zatrzymane.")
    if co == "dalej":
        if not _czekaj(lambda: system.gra().keys() - przed.keys()):
            raise NieWyszlo("Nic nie zaczęło grać. Włącz to na ekranie.")
        return t("Gra dalej.")
    if not _czekaj(system.gra):
        raise NieWyszlo(f"Polecenie „{co}” wysłane, ale nic nie gra. Włącz to na ekranie.")
    return t("Następny utwór.") if co == "następny" else t("Poprzedni utwór.")


def _nowa(jest: float, co: str, najmniej: int = 0) -> int:
    """Nowa wartość w procentach. Przy cichym „ciszej” zostaje połowa: ma być ciszej, a nie wcale."""
    jest, ile = round(jest * 100), int(co.strip("+-% "))
    return max(najmniej, min(100, jest + ile if co[0] == "+" else max(jest - ile, jest // 2) if co[0] == "-" else ile))


def _glosnosc(co: str, program: str) -> str:
    jest = system.glosnosc()
    if co == "wycisz":
        system.wycisz(True)
        if not system.wyciszone():   # część wyjść nie zna wyciszenia, a samą głośność tak
            if jest is None:
                raise NieWyszlo(f"Wyjścia „{system.wyjscie()}” nie da się wyciszyć z Maca. Powiedz to użytkownikowi albo wycisz program, który gra.")
            system.ustaw_glosnosc(0)
        return t("Dźwięk wyciszony.")
    if jest is None:
        raise NieWyszlo(f"Głośności wyjścia „{system.wyjscie()}” nie da się ustawić z Maca. Powiedz to użytkownikowi albo użyj suwaka w programie, który gra.")
    if co == "włącz":
        if jest >= .01 and not system.wyciszone():
            raise NieWyszlo(f"Dźwięk Maca jest włączony, głośność {round(jest * 100)}%. Wyciszone jest więc coś w programie albo na stronie: włącz to na ekranie.")
        system.wycisz(False)
        if jest < .01:
            system.ustaw_glosnosc(DUZO / 100)
        return t("Dźwięk włączony, głośność {ile}%.", ile=round(max(jest, 0 if jest >= .01 else DUZO / 100) * 100))
    ma = _nowa(jest, co)
    system.ustaw_glosnosc(ma / 100)
    if ma and system.wyciszone():
        system.wycisz(False)
    return t("Głośność {ile}%.", ile=ma)


def _jasnosc(co: str, program: str) -> str:
    jest = system.jasnosc()
    if jest is None:
        raise NieWyszlo("Jasnością tego ekranu nie da się sterować z Maca. Powiedz to użytkownikowi.")
    ma = _nowa(jest, co, najmniej=3)   # na zerze ekran gaśnie i nie widać, jak to cofnąć
    system.ustaw_jasnosc(ma / 100)
    return t("Jasność {ile}%.", ile=ma)


# ---- zdania, które nie potrzebują modelu ----
ILE = wg(pl={**dict.fromkeys(("troche", "troszke", "troszeczke", "odrobine", "lekko", "ciut"), MALO), **dict.fromkeys(("duzo", "znacznie", "mocno", "sporo"), DUZO)},
         en={**dict.fromkeys(("slightly", "little", "bit", "tad", "touch"), MALO), **dict.fromkeys(("much", "lot", "way", "significantly", "considerably"), DUZO)},
         es={**dict.fromkeys(("poco", "poquito", "pelin", "tantito", "ligeramente"), MALO), **dict.fromkeys(("mucho", "bastante", "harto"), DUZO)})
_MIARY = wg(pl=None, en=re.compile(r"\b(?:just )?a (little|lot|bit|tad|touch)(?: bit)?\b"), es=re.compile(r"\bun (poco|poquito|pelin|tantito)\b"))   # „a little bit”, „un poquito”: kilka słów na jedną miarę
_CO_GRA = wg(pl=r"(?:(?:te|ta|ten|to) )?(?:muzyk[ea]|piosenk[ea]|utwor|kawalek|film(?:ik)?|wideo|odtwarzanie|podcast|co (?:leci|gra))(?: w tle)?",
             en=r"(?:(?:the|this|that|my) )?(?:music|song|track|tune|video|movie|film|clip|podcast|playback|audio|what(?: is|ever is|ever)? playing)(?: in the background)?",
             es=r"(?:(?:la|el|esta|este|esa|ese|mi) )?(?:musica|cancion|tema|pista|video|pelicula|podcast|reproduccion|audio|lo que (?:suena|esta sonando|se esta reproduciendo|esta puesto))(?: de fondo| en segundo plano)?")
_GDZIE = wg(pl=r"(?: (?:na|w|ze?) (?P<program>.+))?", en=r"(?: (?:on|in|from) (?P<program>.+))?", es=r"(?: (?:en|de) (?P<program>.+))?")
_UTWOR = wg(pl=r"(?:utwor\w{0,2}|piosenk[aei]|kawalek|kawalka)", en=r"(?:song|track|tune)", es=r"(?:cancion|tema|pista)")
_PUSC = wg(pl=r"(?:(?:pusc|wlacz|daj|przelacz|przewin|wroc)\w{0,2} (?:(?:na|do) )?)?", en=r"(?:(?:play|put on|skip|go|jump|move|switch|change)(?: (?:back |forward |ahead |on )?to)? )?(?:the )?",
           es=r"(?:(?:pon(?:er|me|ga)?|pas(?:a|ar|e)|salt(?:a|ar|e)|ve|vuelve|volver|cambi(?:a|ar|e)|reproduc(?:e|ir)|toca)(?: a)? )?(?:(?:la|el) )?")
_DZWIEK = wg(pl=r"(?:(?:te|ten|to) )?(?:muzyke|dzwiek|glosnosc|film|wideo|piosenke|to)", en=r"(?:it|this|that|(?:(?:the|this|my) )?(?:music|song|video|movie|tv|podcast))", es=r"(?:(?:la|el|esta|este) )?(?:musica|cancion|video|pelicula|podcast)")
_CISZEJ, _GLOSNIEJ = wg(pl=(r"(?:ciszej|scisz\w{0,3}|przycisz\w{0,3})", r"(?:glosniej|podglosnij\w{0,3}|podglos\w{0,3}|poglosnij)"), en=(r"(?:quieter|softer)", r"louder"),
                        es=(r"mas (?:bajo|bajito|bajita|baja|suave|flojo)", r"mas (?:alto|alta|fuerte)"))
_CIEMNIEJ, _JASNIEJ = wg(pl=(r"(?:przyciemnij|sciemnij)", r"(?:rozjasnij|podjasnij)"), en=(r"(?:dim|darken)", r"brighten(?: up)?"), es=(r"(?:oscurec(?:e|er)|atenua(?:r)?)", r"(?:aclara(?:r)?|ilumina(?:r)?)"))
_EKRAN, _MACA = wg(pl=(r"(?:ekran\w{0,2}|monitor\w{0,2})", r"(?:dzwiek|glosniki|maca|macbooka|komputera?)"),
                   en=(r"(?:(?:the|my|this) )?(?:screen|display|monitor)", r"(?:(?:the|my|this|all) )?(?:sound|audio|volume|speakers?|mac|macbook|computer)"),
                   es=(r"(?:(?:la|el|mi|esta|este) )?(?:pantalla|monitor)", r"(?:(?:el|la|los|las|mi|todo el) )?(?:sonido|audio|volumen|altavoces|altavoz|parlantes?|bocinas?|mac|macbook|ordenador|computadora?|compu)"))
_NA = wg(pl=r"(?:do|na) (?P<na>\d{1,3})(?: procent\w{0,2})?", en=r"(?:to|at) (?P<na>\d{1,3})(?: ?per ?cent)?", es=r"(?:al?|en|hasta)(?: el)? (?P<na>\d{1,3})(?: ?por ?ciento)?")
SLOWNIE = wg(pl={**dict.fromkeys(("pol", "polowe"), "50"), **dict.fromkeys(("maks", "maksa", "max", "maxa", "maksimum", "full", "fulla"), "100"), "zero": "0", "cwierc": "25"},
             en={**dict.fromkeys(("half", "halfway"), "50"), **dict.fromkeys(("max", "maximum", "full", "the max", "the maximum"), "100"), "zero": "0", "a quarter": "25"},
             es={**dict.fromkeys(("la mitad", "mitad", "medio"), "50"), **dict.fromkeys(("maximo", "tope"), "100"), "cero": "0", "un cuarto": "25"})
_NA_POL = wg(pl=rf"(?:(?:ustaw|zmien|daj) )?%s na (?P<na>{'|'.join(SLOWNIE)})",   # „ścisz do połowy” to co innego: połowa tego, co jest, więc ocenia to model
             en=rf"(?:(?:set|put|change) )?%s (?:to|at) (?P<na>{'|'.join(SLOWNIE)})", es=rf"(?:(?:pon(?:er|me|ga)?|ajusta(?:r)?|cambia(?:r)?|deja(?:r)?) )?%s al? (?P<na>{'|'.join(SLOWNIE)})")
# ---- to samo po angielsku i po hiszpańsku; miary („a bit”, „un poco”) są tu już wyjęte ----
_VOLUME, _BRIGHTNESS = r"(?:(?:the|my|this) )?(?:(?:mac|computer|system|sound) )?(?:volume|sound level)", rf"(?:(?:the|my) )?(?:(?:screen|display|monitor) brightness|brightness (?:of|on) {_EKRAN})"
_LESS, _MORE = r"(?:turn down|lower|reduce|decrease|bring down)", r"(?:turn up|raise|increase|crank up|bring up|boost)"
_VOLUMEN, _BRILLO = r"(?:(?:el|mi) )?volumen(?: (?:del?|de la) (?:mac|macbook|ordenador|computadora?|sistema|compu))?", rf"(?:el )?brillo (?:de|en|del) {_EKRAN}"
_MENOS, _MAS = r"(?:baj(?:a|ar|e|es|ame|ale|arle)|reduc(?:e|ir)|disminu(?:ye|ir))", r"(?:sub(?:e|ir|a|as|eme|ele|irle|i)|aument(?:a|ar|e|es))"
_PON = r"(?:pon(?:er|me|ga|gas|le)?|ajust(?:a|ar|e)|cambi(?:a|ar)|dej(?:a|ar)|fij(?:a|ar))"
_WZORY_EN = (
    (rf"(?:pause|stop|halt) {_CO_GRA}{_GDZIE}", "odtwarzanie", "pauza", True),
    (rf"stop playing(?: {_CO_GRA})?{_GDZIE}", "odtwarzanie", "pauza", True),
    (rf"(?:turn|shut|switch) off (?:(?:the|this|that) )?(?:music|song){_GDZIE}|(?:turn|shut|switch) (?:(?:the|this|that) )?(?:music|song) off", "odtwarzanie", "pauza", True),
    (r"pause(?: (?:it|this|that))?", "odtwarzanie", "pauza", True),
    (rf"{_PUSC}next {_UTWOR}{_GDZIE}", "odtwarzanie", "następny", True),
    (rf"skip (?:(?:the|this|that) )?(?:current )?{_UTWOR}{_GDZIE}", "odtwarzanie", "następny", True),
    (rf"{_PUSC}previous {_UTWOR}{_GDZIE}", "odtwarzanie", "poprzedni", True),
    (rf"go back (?:a|one) {_UTWOR}", "odtwarzanie", "poprzedni", True),
    (r"(?:resume|unpause|(?:keep|continue) playing)(?: (?:(?:the|this|that|my) )?(?:music|song|track|playback|podcast|video|audio))?|play on|play", "odtwarzanie", "dalej", False),
    (rf"(?:(?:set|change|put|bring|turn|{_LESS}|{_MORE}) )?{_VOLUME}(?: (?:up|down))? {_NA}|{_VOLUME} (?P<na3>\d{{1,3}})(?: ?per ?cent)?|turn (?:it|(?:(?:the|this) )?(?:music|sound)) (?:up|down) {_NA.replace('<na>', '<na2>')}", "głośność", "", False),
    (_NA_POL % _VOLUME, "głośność", "", False),
    (_NA_POL % _BRIGHTNESS, "jasność", "", False),
    (rf"{_LESS} (?:{_VOLUME}|(?:the )?sound)|(?:turn|bring) (?:{_VOLUME}|(?:the )?sound) down|volume down", "głośność", "-", False),
    (rf"{_MORE} (?:{_VOLUME}|(?:the )?sound)|(?:turn|bring|crank) (?:{_VOLUME}|(?:the )?sound) up|volume up", "głośność", "+", False),
    (rf"(?:make {_DZWIEK} )?{_CISZEJ}|(?:turn|bring) {_DZWIEK} down|turn down {_DZWIEK}", "głośność", "-", True),
    (rf"(?:make {_DZWIEK} )?{_GLOSNIEJ}|(?:turn|crank) {_DZWIEK} up|(?:turn|crank) up {_DZWIEK}", "głośność", "+", True),
    (rf"mute {_MACA}|(?:turn|switch|shut) off (?:the )?(?:sound|audio)|(?:turn|switch|shut) (?:the )?(?:sound|audio) off", "głośność", "wycisz", False),
    (rf"unmute {_MACA}|(?:turn|switch) (?:back )?on (?:the )?(?:sound|audio|speakers)|(?:turn|switch) (?:the )?(?:sound|audio|speakers) (?:back )?on", "głośność", "włącz", False),
    (rf"(?:(?:set|change|put|bring|turn|{_LESS}|{_MORE}) )?{_BRIGHTNESS}(?: (?:up|down))? {_NA}", "jasność", "", False),   # sama „brightness” to też suwak w edytorze zdjęć
    (rf"{_CIEMNIEJ} {_EKRAN}|{_LESS} {_BRIGHTNESS}|turn {_BRIGHTNESS} down|make {_EKRAN} (?:darker|dimmer|less bright)", "jasność", "-", False),
    (rf"{_JASNIEJ} {_EKRAN}|{_MORE} {_BRIGHTNESS}|turn {_BRIGHTNESS} up|make {_EKRAN} brighter", "jasność", "+", False),
    (r"pause (?P<program>.+)", "odtwarzanie", "pauza", True))
_WZORY_ES = (
    (rf"(?:paus(?:a|ar|e|es|ame)|par(?:a|ar|e|es|ame)|det(?:en|ener|enga|engas|enme)|(?:pon(?:er|ga|gas)?|deja) en pausa|pon(?:er|le)? pausa a) {_CO_GRA}{_GDZIE}", "odtwarzanie", "pauza", True),
    (rf"(?:apag(?:a|ar|ue|ues|ame)|quit(?:a|ar|e|es|ame)|cort(?:a|ar)) (?:(?:la|esta|esa) )?(?:musica|cancion){_GDZIE}", "odtwarzanie", "pauza", True),
    (r"pausa|pausa(?:lo|la)|(?:pon(?:er|le)?|dale|hazle|haz) (?:una )?(?:a la )?pausa|pon(?:lo|la)? en pausa", "odtwarzanie", "pauza", True),
    (rf"{_PUSC}(?:siguiente|proxim[ao]) {_UTWOR}{_GDZIE}", "odtwarzanie", "następny", True),
    (rf"{_PUSC}{_UTWOR} siguiente|salt(?:a|ar|ate|e) (?:la|el|esta|este|esa|ese) {_UTWOR}|(?:pasa|cambia)(?:r)? de {_UTWOR}", "odtwarzanie", "następny", True),
    (rf"{_PUSC}(?:anterior {_UTWOR}|{_UTWOR} anterior){_GDZIE}", "odtwarzanie", "poprzedni", True),
    (r"reanud(?:a|ar|e|ala|alo)(?: (?:(?:la|el) )?(?:musica|cancion|tema|reproduccion|podcast|video|audio))?|(?:sigue|seguir|continua|continuar)(?: con)? (?:la|el) (?:musica|cancion|tema|reproduccion|podcast|video)|sigue (?:reproduciendo|tocando)|"
     r"quita(?:r|le)? la pausa|dale (?:al )?play", "odtwarzanie", "dalej", False),
    (rf"(?:(?:{_PON}|{_MENOS}|{_MAS}) )?{_VOLUMEN} {_NA}|{_VOLUMEN} (?P<na3>\d{{1,3}})(?: ?por ?ciento)?|(?:{_MENOS}|{_MAS}) (?:la musica|el sonido) {_NA.replace('<na>', '<na2>')}", "głośność", "", False),
    (_NA_POL % _VOLUMEN, "głośność", "", False),
    (_NA_POL % _BRILLO, "jasność", "", False),
    (rf"{_MENOS} (?:al? )?(?:{_VOLUMEN}|el sonido)|menos volumen", "głośność", "-", False),
    (rf"{_MAS} (?:al? )?(?:{_VOLUMEN}|el sonido)|mas volumen", "głośność", "+", False),
    (rf"(?:pon(?:lo|la|er|erlo|erla)? )?(?:{_DZWIEK} )?{_CISZEJ}|{_MENOS} (?:a )?{_DZWIEK}|bajale", "głośność", "-", True),
    (rf"(?:pon(?:lo|la|er|erlo|erla)? )?(?:{_DZWIEK} )?{_GLOSNIEJ}|{_MAS} (?:a )?{_DZWIEK}|subele", "głośność", "+", True),
    (rf"(?:silenci(?:a|ar|e|es)|mute(?:a|ar)|enmudece(?:r)?) {_MACA}|(?:quit(?:a|ar|e|es|ame)|apag(?:a|ar|ue)|desactiv(?:a|ar|e)|cort(?:a|ar)) (?:el )?(?:sonido|audio)", "głośność", "wycisz", False),
    (r"(?:(?:re)?activ(?:a|ar|e|es|ame)|encien(?:de|da)|encender|vuelve a (?:activar|poner)|devuelve(?:me)?|pon(?:er|me)?) (?:el (?:sonido|audio)|los (?:altavoces|parlantes)|las bocinas)|quita(?:r)? el silencio", "głośność", "włącz", False),
    (rf"(?:(?:{_PON}|{_MENOS}|{_MAS}) )?{_BRILLO} {_NA}", "jasność", "", False),   # samo „brillo” to też suwak w edytorze zdjęć
    (rf"(?:{_CIEMNIEJ} {_EKRAN}|{_MENOS} {_BRILLO})|pon(?:er)? {_EKRAN} mas oscur[ao]", "jasność", "-", False),
    (rf"(?:{_JASNIEJ} {_EKRAN}|{_MAS} {_BRILLO})|pon(?:er)? {_EKRAN} mas (?:clar[ao]|brillante)", "jasność", "+", False),
    (r"pausa(?:r)? (?P<program>.+)", "odtwarzanie", "pauza", True))
WZORY = [(re.compile(w), czego, co, gdy_gra) for w, czego, co, gdy_gra in wg(en=_WZORY_EN, es=_WZORY_ES, pl=(   # gdy_gra: w ciszy to zdanie mogło być do kogoś w pokoju, więc ocenia je model
    (rf"(?:zatrzymaj|zapauzuj|spauzuj|wstrzymaj|zastopuj) {_CO_GRA}{_GDZIE}", "odtwarzanie", "pauza", True),
    (rf"wylacz (?:(?:te|ta) )?(?:muzyke|piosenke){_GDZIE}", "odtwarzanie", "pauza", True),
    (r"pauza", "odtwarzanie", "pauza", True),
    (rf"{_PUSC}(?:nastepn|kolejn)\w{{1,3}} {_UTWOR}{_GDZIE}", "odtwarzanie", "następny", True),
    (rf"{_PUSC}poprzedni\w{{0,3}} {_UTWOR}{_GDZIE}", "odtwarzanie", "poprzedni", True),
    (r"(?:wznow|odtwarzaj dalej|graj dalej|pusc dalej)(?: (?:muzyke|piosenke|odtwarzanie|utwor|podcast))?", "odtwarzanie", "dalej", False),
    (rf"(?:(?:ustaw|zmien|daj|zmniejsz|zwieksz) )?(?:{_CISZEJ}|{_GLOSNIEJ}|glosnosc)(?: {_DZWIEK})? {_NA}", "głośność", "", False),
    (_NA_POL % "glosnosc", "głośność", "", False),
    (_NA_POL % f"jasnosc {_EKRAN}", "jasność", "", False),
    (rf"zmniejsz glosnosc|{_CISZEJ} (?:dzwiek|glosnosc)", "głośność", "-", False),
    (rf"zwieksz glosnosc|{_GLOSNIEJ} (?:dzwiek|glosnosc)", "głośność", "+", False),
    (rf"(?:(?:zrob|daj) )?{_CISZEJ}(?: {_DZWIEK})?", "głośność", "-", True),
    (rf"(?:(?:zrob|daj) )?{_GLOSNIEJ}(?: {_DZWIEK})?", "głośność", "+", True),
    (rf"(?:wycisz|wylacz) {_MACA.replace('maca|macbooka|komputera?', 'glos')}|wycisz {_MACA}", "głośność", "wycisz", False),
    (rf"wlacz (?:dzwiek|glosniki)|odcisz {_MACA}", "głośność", "włącz", False),
    (rf"(?:(?:ustaw|zmien|daj|zmniejsz|zwieksz) )?jasnosc {_EKRAN} {_NA}", "jasność", "", False),   # sama „jasność” to też suwak w edytorze zdjęć
    (rf"(?:{_CIEMNIEJ}|zmniejsz jasnosc) {_EKRAN}", "jasność", "-", False),
    (rf"(?:{_JASNIEJ}|zwieksz jasnosc) {_EKRAN}", "jasność", "+", False),
))]
_pauza_o = 0.0         # kiedy Sowa sama coś zatrzymała: tylko wtedy wiadomo, co zacznie grać po „wznów”


def rozpoznaj(zdanie: str, znajdz) -> dict | None:
    """Co zrobić bez modelu. zdanie: małymi literami, bez ogonków i wypełniaczy; znajdz: program o tej nazwie, (nazwa, ścieżka) albo None."""
    if _MIARY:
        zdanie = _MIARY.sub(r"\1", zdanie)
    slowa = zdanie.split()
    miary = [ILE[s] for s in slowa if s in ILE]
    reszta = " ".join(s for s in slowa if s not in ILE)
    for wzor, czego, co, gdy_gra in WZORY:
        if (m := wzor.fullmatch(reszta)) is None:
            continue
        dane, program = m.groupdict(), ""
        na = dane.get("na") or dane.get("na2") or dane.get("na3")
        if miary and co not in ("+", "-") or len(miary) > 1:
            return None
        if nazwa := dane.get("program"):
            if not (apl := znajdz(nazwa)) or not (program := pakiet(apl[1])):
                return None
        if gdy_gra and not gra(program) or co == "dalej" and (time.time() - _pauza_o > 3600 or gra()):
            return None
        return {"akcja": "media", "aplikacja": None, "czego": czego, "co": SLOWNIE.get(na, na) if na else f"{co}{miary[0] if miary else KROK}" if co in ("+", "-") else co, "program": program, "opis": ""}
    return None
