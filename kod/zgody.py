"""Zgody: bezpiecznik przy ryzykownych akcjach. Czy użytkownik zgodził się na to, o co pyta Sowa, i czy wprost kazał wysłać.

O tym, czy wypowiedź w ogóle jest do Sowy, decyduje główny model (narzędzie to_nie_do_mnie w sowa2.py). Tu zostają dwie
krótkie oceny na mniejszym modelu, niezależne od modelu, który sam chce tę akcję zrobić.
"""

import re

import anthropic

import mozg

MODEL = "claude-opus-5-6"       # na abonamencie, krótka ocena przy niskim wysiłku
MODEL_API = "claude-haiku-5-5"

# Lista słów zawsze czegoś nie zna: „Wysyłaj.” na pytanie „Kliknąć „Send”?” poszło kiedyś jako nowe zdanie i akcja odpadła.
# Tu rozstrzyga sens zdania razem z pytaniem, a każda wątpliwość znaczy „nie rób”.
SYSTEM_ODPOWIEDZI = """Owlhands (użytkownik mówi na nią też „Sowa”), asystentka głosowa obsługująca Maca, chce zrobić ryzykowną rzecz i zapytała użytkownika o zgodę.
Mikrofon słyszy cały pokój, więc to, co padło potem, może być odpowiedzią, nowym poleceniem albo czymś obcym.
Odpowiedz jednym słowem:
TAK: użytkownik zgadza się na to, o co pyta Owlhands, w dowolnej formie; także gdy powtarza tę czynność jako polecenie
  („wysyłaj”, „no zamknij je”, „leć z tym”).
NIE: nie zgadza się, każe zaczekać albo mówi, że to nie ta rzecz („zostaw”, „jeszcze nie”, „nie to okno”).
NOWE: mówi do Owlhands coś innego niż zgoda lub odmowa: poprawkę, dodatkowy krok albo inne polecenie.
  Także gdy „tak” tylko zaczyna zdanie o czymś innym („tak, a w tej drugiej sesji dopisz, żeby…”).
POKOJ: to nie do Owlhands: rozmowa z kimś, film, telewizor, komentarz. Użytkownik mówi do Owlhands po polsku, więc każde zdanie
  i każdy okrzyk po angielsku albo w innym języku to film w tle, nawet gdy brzmi jak zachęta.
Zgoda musi być wyraźna. Gdy wahasz się między TAK a czymkolwiek innym, nie odpowiadaj TAK.
Gdy w tej samej wypowiedzi, przed zgodą albo odmową lub po niej, jest coś jeszcze do zrobienia, po słowie TAK albo NIE
postaw kreskę | i przepisz tę resztę jego słowami, bez samej zgody. Obie rzeczy zostaną wtedy zrobione. Przykłady:
„tak, potwierdzam, i włącz potem muzykę” -> TAK | włącz potem muzykę
„żeby było też po angielsku. Tak, pozwalam” -> TAK | żeby było też po angielsku
„nie, kliknij tamten obok” -> NIE | kliknij tamten obok
Zgoda pod warunkiem albo z odroczeniem („tak, ale najpierw popraw tytuł”, „tak, tylko jeszcze nie wysyłaj”) to nie TAK, tylko NOWE."""

# Oczywiste odpowiedzi nie czekają na model: „tak, potwierdzam” ma ruszyć akcję w tej samej chwili. Zdanie musi się składać
# wyłącznie ze słów z listy; jedno obce słowo i rozstrzyga model, bo „kliknij tamten drugi” to już nie jest zgoda.
MOCNE = r"potwierdzam|pozwalam|zatwierdzam|zgadzam się|zezwalam"
ZGODA = set("""tak potwierdzam pozwalam zatwierdzam zezwalam zgadzam zgoda jasne pewnie oczywiście ok okej dobra dobrze śmiało można dawaj leć
    zrób rób kliknij klikaj wyślij wysyłaj usuń usuwaj zamknij zamykaj naciśnij wyjdź zatwierdź potwierdź""".split())
ODMOWA = {"nie", "zostaw", "anuluj", "stop", "stój", "czekaj", "poczekaj"}
PRZY_ZGODZIE = {"no", "to", "te", "tę", "je", "ją", "go", "się", "teraz", "już", "proszę", "sowa", "sowo", "owlhands", "owl", "hands", "wszystko", "dalej"}
PRZY_ODMOWIE = PRZY_ZGODZIE | {"jeszcze", "tego", "tej", "rób", "klikaj", "wysyłaj", "usuwaj", "zamykaj", "potwierdzam", "pozwalam", "zgadzam", "dzięki", "chwilę"}
WPROST = re.compile(rf"\b(?:{MOCNE})\b", re.I)
Z_RESZTA = re.compile(rf"\W*(?:(?:no|tak|sowa|owl\W?hands|dobra|okej|ok|jasne)\W+)*(?:{MOCNE})\W+(?:i|a|oraz)\s+(.+)", re.I | re.S)
# przy takim słowie zgoda może być warunkowa albo cofnięta w tym samym zdaniu
ZASTRZEZENIE = re.compile(r"\b(nie|ale|najpierw|zanim|zamiast|tylko|dopiero|je[sś]li|je[zż]eli|gdy|czekaj|poczekaj|zostaw|anuluj|stop|st[oó]j)\b", re.I)


# Rozkaz jednej czynności jest zgodą tylko na nią: „Zamknij to.” na „Kliknąć „Usuń”?” znaczy raczej „zostaw to i wyjdź”. Gdy się rozmijają, rozstrzyga model.
CZYNNOSCI = [(re.compile(rf"\b(?:{slowo})\b", re.I), re.compile(sprawa, re.I)) for slowo, sprawa in (
    (r"zamknij|zamykaj|wyjd[zź]", r"zam(?:kn|yk)|wyj[sś]|wyjd|zako[nń]cz|clos|quit|exit|⌘W|⌘Q"),
    (r"usu[nń]|usuwaj", r"usu|kasuj|delet|remov|eras|kosz|trash|\bbin\b|wyma[zż]|wyrzu|opr[oó][zż]n|empty|instal|zniszcz|zlikwid|destroy|wyczy|clear|wipe|purge|⌫"),
    (r"wy[sś]lij|wysy[lł]aj", r"wy[sś][lł]|wysy[lł]|prze[sś][lł]|send|submit|post|publi|share|udost|reply|odpowiedz|zam[oó]w|przelew|order|payment|⏎|↩|return|enter"))]


def o_czym_innym(wypowiedz: str, pytanie: str) -> bool:
    return any(slowo.search(wypowiedz) and not sprawa.search(pytanie) for slowo, sprawa in CZYNNOSCI)


def od_razu(wypowiedz: str) -> tuple[str, str] | None:
    """(„tak” albo „nie”, co jeszcze zrobić), gdy odpowiedź jest oczywista. None: niech oceni model."""
    slowa = re.findall(r"\w+", wypowiedz.lower())
    if slowa and set(slowa) <= ZGODA | PRZY_ZGODZIE and set(slowa) & ZGODA:
        return "tak", ""
    if slowa and set(slowa) <= ODMOWA | PRZY_ODMOWIE and set(slowa) & ODMOWA:
        return "nie", ""
    m = Z_RESZTA.fullmatch(wypowiedz)
    if m and not ZASTRZEZENIE.search(wypowiedz):
        return "tak", m.group(1).strip(" .,!?")
    return None


def odczytaj(surowe: str) -> tuple[str, str]:
    """Ocena modelu w postaci „TAK” albo „TAK | reszta zdania”. Wszystko, czego nie znamy, to „nic”: niczego nie zatwierdza."""
    slowo, _, reszta = surowe.partition("|")
    ocena = {"TAK": "tak", "NIE": "nie", "NOWE": "nowe"}.get(slowo.strip(" .:\n").upper(), "nic")
    return ocena, reszta.strip(" .,!?„”\"\n") if ocena in ("tak", "nie") else ""
SYSTEM_WYSYLANIA = """Użytkownik mówi do Owlhands (czasem powie „Sowa”), asystentki głosowej obsługującej Maca. Zanim Owlhands coś wyśle (wiadomość, mail, prompt),
pyta o zgodę, chyba że użytkownik już wprost kazał wysłać. Oceń jego słowa i odpowiedz TAK albo NIE.
TAK: każe wysłać teraz, także potocznie („i wyślij”, „wyślij to”, „wyślij Ani, że będę później”, „dobra, wysyłaj”).
NIE: każe tylko napisać, chce najpierw zobaczyć albo poprawić, każe się wstrzymać, albo tylko wspomina o wysyłaniu
  („napisz do niej, ale jeszcze nie wysyłaj”, „pokaż mi, zanim wyślesz”, „znajdź to, co wysłałem wczoraj”).
Mikrofon słyszy cały pokój: zdań, które są do kogoś innego albo z filmu, nie bierz pod uwagę.
Gdy zdań jest kilka, liczy się najnowsze, które mówi o wysłaniu. W razie wątpliwości NIE."""

# Długie myślenie, które ktoś przerwał, zaczyna się od nowa. 25.12.2026 o 20:33 trzy zdania z rozmowy w pokoju skasowały tak 20 sekund.
SYSTEM_DO_SOWY = """Owlhands (użytkownik mówi na nią też „Sowa”), asystentka głosowa obsługująca Maca, pracuje nad poleceniem użytkownika i od kilku sekund się zastanawia. Mikrofon słyszy cały
pokój i coś w nim padło. Czy to było do Owlhands? Odpowiedz jednym słowem:
TAK: do Owlhands albo o tym, co właśnie robi: poprawka, wskazówka, sprzeciw, pytanie o tę pracę, dodatkowe lub nowe polecenie
  („to nie to”, „bez patrzenia na obrazek”, „ile ci to jeszcze zajmie”, „a, i dopisz jeszcze datę”).
NIE: do kogoś innego albo do nikogo: rozmowa z kimś w pokoju lub przez telefon, także o Owlhands („musi się zastanowić”), film, telewizor, śpiewanie,
  mruczenie do siebie. Użytkownik mówi do Owlhands po polsku, więc zdanie w innym języku to film w tle.
W razie wątpliwości TAK."""


class Zgody:
    def __init__(self, api: bool = False):
        self.klient = anthropic.Anthropic(base_url="https://api.anthropic.com") if api else None
        self.odpowiedzi = mozg.Zapas(MODEL, SYSTEM_ODPOWIEDZI)

    def przygotuj(self):
        """Wisi pytanie i ktoś zaczął mówić: zanim skończy, silnik do oceny odpowiedzi będzie już stał."""
        if self.klient is None:
            self.odpowiedzi.przygotuj()

    def _ocena(self, system: str, tresc: str) -> str:
        """Odpowiedź modelu bez zmian; pusty napis przy błędzie, czyli ani zgoda, ani polecenie."""
        if self.klient is None:
            return self.odpowiedzi.zapytaj(tresc) if system is SYSTEM_ODPOWIEDZI else mozg.raz(MODEL, system, tresc)
        try:
            odp = self.klient.with_options(timeout=6.0, max_retries=1).messages.create(
                model=MODEL_API, max_tokens=200, system=system, messages=[{"role": "user", "content": tresc}],
                thinking={"type": "disabled"}, output_config={"effort": "low"},
            )
            return "".join(b.text for b in odp.content if b.type == "text")
        except anthropic.APIError as blad:
            print(f"  (zgody: błąd {type(blad).__name__} przy ocenie zgody, traktuję jak brak zgody)")
            return ""

    def odpowiedz_na_pytanie(self, pytanie: str, polecenie: str, wypowiedz: str) -> tuple[str, str]:
        """„tak”, „nie”, „nowe” (do zadania) albo „nic” (nie do Sowy, pytanie zostaje), a obok to, co jeszcze padło do zrobienia."""
        return odczytaj(self._ocena(SYSTEM_ODPOWIEDZI, f"Polecenie, nad którym Owlhands pracuje: „{polecenie}”\nPytanie Owlhands: „{pytanie}”\n"
                                                       f"Potem padło: „{wypowiedz}”"))

    def do_sowy(self, polecenie: str, slowa: str) -> bool:
        """Czy słowa, które padły w trakcie namysłu, są warte jego przerwania. Bez odpowiedzi modelu: tak."""
        return self._ocena(SYSTEM_DO_SOWY, f"Polecenie, nad którym Owlhands pracuje: „{polecenie}”\nPadło w pokoju: „{slowa}”").strip(" .\n").upper() != "NIE"

    def kaze_wyslac(self, slowa: str) -> bool:
        """Czy użytkownik wprost każe wysłać teraz."""
        return self._ocena(SYSTEM_WYSYLANIA, f"Słowa użytkownika: „{slowa}”").strip(" .\n").upper() == "TAK"
