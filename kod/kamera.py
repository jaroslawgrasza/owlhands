"""Kamera Sowy: osobny program patrzy (Swift, folder patrzenie/) rozpoznaje gesty i oddaje same ich nazwy jako wiersze JSON.
Obraz nie wychodzi poza tamten proces. Zgaszona kamera to brak procesu, więc nie ma czego pilnować: nie działa, to nie patrzy.
Kompiluje się sam, gdy nie ma programu albo źródła są nowsze, tak jak wyspa."""

import json
import os
import re
import subprocess
import threading
from pathlib import Path

from jezyk import t, wg

KATALOG = Path(__file__).parent
ZRODLA, PROGRAM = KATALOG / "patrzenie", KATALOG / "patrzy"
BUDOWA = threading.Lock()
NAZWY = {"dlon": "podniesiona dłoń", "kciukGora": "kciuk w górę", "kciukDol": "kciuk w dół", "machniecie": "machnięcie"}
GESTY = ("Podniesiona otwarta dłoń zatrzymuje pracę i chowa odpowiedź. Machnięcie ręką Cię woła, także gdy mikrofon jest wyciszony. "
         "Kciuk w górę albo w dół odpowiada na pytanie, ale na usuwanie, wysyłanie i kupowanie zgoda musi paść głosem.")

# Kciuk zatwierdza tylko to, co da się odkręcić. Lista mówi, co wolno, a nie czego nie wolno: nowe pytanie domyślnie czeka na głos.
# Pytania układają aplikacje.py i agenci_proces.py w języku użytkownika, więc przy zmianie ich tłumaczeń t_jezyk_zgody.py sprawdza, czy ten wzór dalej je zna. Czego nie zna, czeka na głos.
WYSTARCZY = re.compile(wg(pl=r"Pozwolić agentowi (zmieniać pliki|zapisać plik|zamknąć|otworzyć)\b",
                          en=r"(?:Let|Allow|Should I let|Should I allow|Can|May) the agent (?:to )?(?:(?:change|edit|modify|make changes to)(?: the)? files\b|save (?:the |a )?file\b|close\b|open\b)",
                          es=r"¿?(?:Dejo|Dejar|Dejas|Permito|Permitir|Permites|Autorizo|Autorizar|Puede)(?: que)?(?: al| el)? agente (?:que )?(?:(?:cambi|modifi[cq]|edit)\w+(?: los)? archivos\b|guard(?:e|ar) (?:el |un )?archivo\b|cierre\b|cerrar\b|abra\b|abrir\b)"))
# Pytanie stoi w języku użytkownika („¿Lo envío?”, „¿Elimino este archivo?”), a przycisk w nim w dowolnym, więc wszystkie języki naraz. „Borrow”, „borrador”, „comprobar” i „página” to co innego.
_NIGDY_EN = (r"uninstall|\bwipe|\bget rid|throw (?:\w+ ){0,3}?away|log ?out|sign ?out|log (?:me|you) out|sign (?:me|you) out|\btweet|\bforward (?:it|this|that|the|to)\b|\breply (?:to|with)\b|\b(?:e-?mail|text|message) (?:it|this|him|her|them)\b|purchas|"
             r"\bbook (?:it|this|the|a|now)\b|subscribe|donat|venmo|zelle|discard|\bempty\b|\bformat (?:the|this|your|my)\b|check ?out")
_NIGDY_ES = (r"\bb[oó]rr(?!ador|ow)|elim[ií]n|\b(?:re)?env[ií](?!di|r)|\bm[aá]nd(?:o|a|ar|e|as|es|[ae]l[oa]s?|[ae]rl[oa]s?|[ae]sel[oa]s?|[ae]les?)\b|\bcompr(?:a|o|ar|e|as|es|en|é|á|emos|amos)(?:l[oa]s?|me|te|se)?\b|\bc[oó]mpr[ae](?:l|me|se)|"
             r"\bp[aá]g(?:o|a|ar|as|ue|ues|u[eé]|al[oa]s?|arl[oa]s?)\b|\babon(?:o|a|ar)\b|\bpubl[ií](?:co|ca|car|cas|que|ques)(?:l[oa]s?)?\b|\bpost[eé](?:o|a|ar|e|al)\b|tuite|\bvac[ií](?:o|a|ar|e)|(?:cierr|ci[eé]rr|cerr)\w* (?:\w+ )?sesi[oó]n|papelera|basura|"
             r"\bp(?:ido|ida|ide|edir)\b|\bp[ií]d[ea](?:me|l[oa])|\bencarg|transfier|suscrib|suscr[ií]|contrat|\breserv(?:o|ar|a)\b|\bdon(?:o|ar)\b|descart|desech|suprim|desinstal|formate|\bquit(?:o|ar|e)\b|\btir(?:o|ar)\b|respond")
NIGDY = re.compile(r"wy[sś][lł](?!uch)|wysy[lł]|prze[sś][lł](?!uch)|przesy[lł]|usu[nń]|usuw|skasuj|kasuj|\bkup|zakup|zap[lł]a|zam[oó]w|publikuj|publikow|sformatuj|wyrzu|"
                   r"opr[oó][zż]ni|wyloguj|send|submit|delete|remove|erase|kosz|trash|\bbuy|\bpay|\border|publish|\bpost(?![eęaą])|transfer|" + f"{_NIGDY_EN}|{_NIGDY_ES}", re.I)
# Po kciuku nie ma już słów, które kazałyby wysłać, więc Enter pyta, gdy rozmowa była o pisaniu do kogoś.
DO_KOGOS = re.compile(wg(pl=r"wiadomo[sś][cć]|\bmail|\be-mail|odpisz|odpisa|napisz do|napisa[cć] do|komentarz|prompt|czat|\bchat|sms",
                         en=r"\bmessage|\be-?mail|\bmail\b|\brepl(?:y|ies)|\brespond|\bwrit(?:e|ing) (?:back )?to\b|\bwrote to\b|\bcomment|\bprompt|\bchat|\bsms|\bdms?\b|\btext(?:ing)?\b(?! (?:field|box|area|file|size|editor|style|color))|\bsend|\bsubmit|\bpost(?:ing)?\b|\bforward (?:it|this|that|the)\b",
                         es=r"\bmensaj|\bcorreo|\be-?mail|\bmail|\brespond|\brespuesta|\bcontest|\bescr[ií]b\w*le|\bescrib\w* a\b|\bcomentario|\bprompt|\bchat|\bsms|whatsapp|\b(?:re)?env[ií](?!di)|\bm[aá]nd(?:o|a|ar|e|as|[ae]l|[ae]s?e)|\bpublic(?:o|ar|a)\b"), re.I)
# To samo mówi program do patrzenia (patrzenie/*.swift): tam zostaje po polsku, a tłumaczy się tutaj
POWODY = ("nie widzę kamery Maca", "klapa jest zamknięta", "kamery używa inny program", "kamera nie chce się włączyć", "od godziny nie było żadnego gestu", "ekran zgasł", "nie da się odczytać filmu", "koniec filmu")


def kciuk_wystarczy(tresc: str) -> bool:
    return WYSTARCZY.match(tresc) is not None and NIGDY.search(tresc) is None


def czemu_nie(powod: str) -> str:
    """Dla użytkownika. Bez Sowa.app macOS nie ma kogo zapytać o zgodę, bo Sowa działa wtedy jako część innego programu."""
    if powod in ("nie mam zgody na kamerę", "padła"):
        if not os.environ.get("SOWA_APLIKACJA"):
            return t("Kamery mogę używać tylko wtedy, gdy uruchomisz mnie jako Owlhands.app.")
        return t("Kamera nie chce się włączyć.") if powod == "padła" else t("Nie mam zgody na kamerę. Dasz mi ją w Ustawieniach: Prywatność i ochrona, Kamera.")
    return t("Nie mogę patrzeć: {powod}.", powod=t(powod))  # t: POWODY


def zbuduj():
    with BUDOWA:
        zrodla = sorted(ZRODLA.glob("*.swift"))
        if PROGRAM.exists() and PROGRAM.stat().st_mtime >= max(p.stat().st_mtime for p in [*zrodla, ZRODLA / "Info.plist"]):
            return
        opis = [x for a in ("-sectcreate", "__TEXT", "__info_plist", str(ZRODLA / "Info.plist")) for x in ("-Xlinker", a)]
        subprocess.run(["swiftc", "-O", *map(str, zrodla), "-o", str(PROGRAM), *opis], check=True)


class Kamera:
    def __init__(self, na_zdarzenie):
        self.na_zdarzenie = na_zdarzenie
        self.proces: subprocess.Popen | None = None
        self.zamek = threading.Lock()
        self.wiadomo, self.wynik = threading.Event(), ""  # czy się zapaliła: „patrzy” albo powód, dla którego nie

    @property
    def patrzy(self) -> bool:
        p = self.proces
        return p is not None and p.poll() is None

    def wlacz(self):
        with self.zamek:
            if self.patrzy:
                return
            self.wiadomo, self.wynik = threading.Event(), ""
            try:
                zbuduj()
                p = self.proces = subprocess.Popen([str(PROGRAM)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1)
            except (OSError, subprocess.CalledProcessError) as blad:
                print(f"  (kamera: {blad!r})")
                self.proces = p = None
        if p is None:
            self._koniec({"t": "koniec", "powod": "padła"}, False)
        else:
            threading.Thread(target=self._czytaj, args=(p,), daemon=True).start()

    def wylacz(self):
        with self.zamek:
            p, self.proces = self.proces, None
        if p is None:
            return
        try:
            p.stdin.close()   # koniec wejścia to dla niej znak, żeby zgasnąć
            p.wait(timeout=0.8)
        except Exception:  # noqa: BLE001
            p.kill()
            p.wait(timeout=2)

    def czekaj(self, sekundy: float) -> str:
        """„patrzy”, powód, dla którego nie patrzy, albo pusty napis, gdy jeszcze nie wiadomo (macOS właśnie pyta o zgodę)."""
        self.wiadomo.wait(sekundy)
        return self.wynik

    def _powiedz(self, zd: dict):
        try:
            self.na_zdarzenie(zd)
        except Exception as blad:  # noqa: BLE001  (jeden błąd nie może oślepić Sowy na resztę dnia)
            print(f"  (kamera: {blad!r})")

    def _koniec(self, zd: dict, zaczela: bool):
        self.wynik = zd["powod"]
        self.wiadomo.set()
        self._powiedz({**zd, "zaczela": zaczela})

    def _czytaj(self, p):
        koniec, zaczela = {"t": "koniec", "powod": "padła"}, False
        for linia in p.stdout:
            try:
                zd = json.loads(linia)
            except ValueError:
                continue
            if not isinstance(zd, dict) or p is not self.proces and zd.get("t") != "czas":   # po wyłączeniu liczy się już tylko, ile patrzyła
                continue
            if zd.get("t") == "koniec":
                koniec = zd
                continue
            if zd.get("t") == "patrzy":
                zaczela, self.wynik = True, "patrzy"
                self.wiadomo.set()
            self._powiedz(zd)
        p.wait()
        with self.zamek:
            if self.proces is not p:
                return
            self.proces = None
        self._koniec(koniec, zaczela)
