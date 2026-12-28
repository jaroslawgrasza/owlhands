"""Zgody: bezpiecznik przy ryzykownych akcjach. Czy użytkownik zgodził się na to, o co pyta Sowa, i czy wprost kazał wysłać.

O tym, czy wypowiedź w ogóle jest do Sowy, decyduje główny model (narzędzie to_nie_do_mnie w sowa2.py). Tu zostają dwie
krótkie oceny na mniejszym modelu, niezależne od modelu, który sam chce tę akcję zrobić.
"""

import re

import anthropic

import mozg
from jezyk import J, wg

MODEL = "claude-opus-5-6"       # na abonamencie, krótka ocena przy niskim wysiłku
MODEL_API = "claude-haiku-5-5"

# Lista słów zawsze czegoś nie zna: „Wysyłaj.” na pytanie „Kliknąć „Send”?” poszło kiedyś jako nowe zdanie i akcja odpadła.
# Tu rozstrzyga sens zdania razem z pytaniem, a każda wątpliwość znaczy „nie rób”.
# Model dostaje przykłady w języku użytkownika. Po polsku obcy język w pokoju to film; po angielsku i hiszpańsku filmem nie jest nic tylko dlatego, że brzmi w tym właśnie języku.
_P = wg(
    pl={"tak": "„wysyłaj”, „no zamknij je”, „leć z tym”", "nie": "„zostaw”, „jeszcze nie”, „nie to okno”", "nowe": "„tak, a w tej drugiej sesji dopisz, żeby…”",
        "pokoj": "Użytkownik mówi do Owlhands po polsku, więc każde zdanie\n  i każdy okrzyk po angielsku albo w innym języku to film w tle, nawet gdy brzmi jak zachęta.",
        "reszta": "„tak, potwierdzam, i włącz potem muzykę” -> TAK | włącz potem muzykę\n„żeby było też po angielsku. Tak, pozwalam” -> TAK | żeby było też po angielsku\n„nie, kliknij tamten obok” -> NIE | kliknij tamten obok",
        "warunek": "„tak, ale najpierw popraw tytuł”, „tak, tylko jeszcze nie wysyłaj”",
        "wyslij": "„i wyślij”, „wyślij to”, „wyślij Ani, że będę później”, „dobra, wysyłaj”", "tylko": "„napisz do niej, ale jeszcze nie wysyłaj”, „pokaż mi, zanim wyślesz”, „znajdź to, co wysłałem wczoraj”", "samo pisz": "",
        "praca": "„to nie to”, „bez patrzenia na obrazek”, „ile ci to jeszcze zajmie”, „a, i dopisz jeszcze datę”", "o niej": "„musi się zastanowić”",
        "film": "Użytkownik mówi do Owlhands po polsku, więc zdanie w innym języku to film w tle."},
    en={"tak": "„send it”, „yeah, go ahead”, „sure, do it”, „close them”", "nie": "„no”, „leave it”, „not yet”, „hold on”, „not that window”", "nowe": "„yes, and in the other session add that…”",
        "pokoj": "Użytkownik mówi do Owlhands po angielsku. Zdania po angielsku\n  nigdy nie uznawaj za film tylko z powodu języka: liczy się to, co znaczy. Filmem w tle jest zdanie w innym języku, nawet gdy brzmi jak zachęta. „No” to po angielsku odmowa, a nie polskie wtrącenie.",
        "reszta": "„yes, I confirm, and then play some music” -> TAK | then play some music\n„make it work in Polish too. Yes, go ahead” -> TAK | make it work in Polish too\n„no, click the one next to it” -> NIE | click the one next to it",
        "warunek": "„yes, but fix the title first”, „yes, just don't send it yet”",
        "wyslij": "„and send it”, „send it”, „send Ann a message that I'll be late”, „okay, send it”, „reply that I'm coming and send it”", "tylko": "„write to her, but don't send it yet”, „show me before you send it”, „find what I sent yesterday”",
        "samo pisz": "\n  Samo „write to Ann that…”, „text Ann that…” albo „reply that…”, bez słowa o wysłaniu, to jeszcze tylko napisanie.",
        "praca": "„that's not it”, „don't look at the picture”, „how much longer will this take”, „oh, and add the date”", "o niej": "„it needs to think”",
        "film": "Użytkownik mówi do Owlhands po angielsku, więc zdania po angielsku nigdy nie uznawaj za film tylko z powodu języka; filmem w tle jest zdanie w innym języku."},
    es={"tak": "„envíalo”, „dale”, „claro, hazlo”, „sí, ciérralas”", "nie": "„no”, „déjalo”, „todavía no”, „espera”, „mejor no”, „esa ventana no”", "nowe": "„sí, y en la otra sesión añade que…”",
        "pokoj": "Użytkownik mówi do Owlhands po hiszpańsku. Zdania po hiszpańsku\n  nigdy nie uznawaj za film tylko z powodu języka: liczy się to, co znaczy. Filmem w tle jest zdanie w innym języku, nawet gdy brzmi jak zachęta. „No” to po hiszpańsku odmowa, a nie polskie wtrącenie.",
        "reszta": "„sí, confirmo, y luego pon música” -> TAK | luego pon música\n„que también funcione en inglés. Sí, adelante” -> TAK | que también funcione en inglés\n„no, haz clic en el de al lado” -> NIE | haz clic en el de al lado",
        "warunek": "„sí, pero antes corrige el título”, „sí, pero no lo envíes todavía”",
        "wyslij": "„y envíalo”, „mándalo”, „envíale a Ana un mensaje de que llego tarde”, „vale, envíalo”, „respóndele que voy y mándalo”", "tylko": "„escríbele, pero no lo envíes todavía”, „enséñamelo antes de enviarlo”, „busca lo que envié ayer”",
        "samo pisz": "\n  Samo „escríbele a Ana que…”, „dile a Ana que…” albo „respóndele que…”, bez słowa o wysłaniu, to jeszcze tylko napisanie.",
        "praca": "„eso no es”, „sin mirar la imagen”, „cuánto te falta”, „ah, y añade la fecha”", "o niej": "„tiene que pensar”",
        "film": "Użytkownik mówi do Owlhands po hiszpańsku, więc zdania po hiszpańsku nigdy nie uznawaj za film tylko z powodu języka; filmem w tle jest zdanie w innym języku."})

SYSTEM_ODPOWIEDZI = f"""Owlhands (użytkownik mówi na nią też „Sowa”), asystentka głosowa obsługująca Maca, chce zrobić ryzykowną rzecz i zapytała użytkownika o zgodę.
Mikrofon słyszy cały pokój, więc to, co padło potem, może być odpowiedzią, nowym poleceniem albo czymś obcym.
Odpowiedz jednym słowem:
TAK: użytkownik zgadza się na to, o co pyta Owlhands, w dowolnej formie; także gdy powtarza tę czynność jako polecenie
  ({_P["tak"]}).
NIE: nie zgadza się, każe zaczekać albo mówi, że to nie ta rzecz ({_P["nie"]}).
NOWE: mówi do Owlhands coś innego niż zgoda lub odmowa: poprawkę, dodatkowy krok albo inne polecenie.
  Także gdy „tak” tylko zaczyna zdanie o czymś innym ({_P["nowe"]}).
POKOJ: to nie do Owlhands: rozmowa z kimś, film, telewizor, komentarz. {_P["pokoj"]}
Zgoda musi być wyraźna. Gdy wahasz się między TAK a czymkolwiek innym, nie odpowiadaj TAK.
Gdy w tej samej wypowiedzi, przed zgodą albo odmową lub po niej, jest coś jeszcze do zrobienia, po słowie TAK albo NIE
postaw kreskę | i przepisz tę resztę jego słowami, bez samej zgody. Obie rzeczy zostaną wtedy zrobione. Przykłady:
{_P["reszta"]}
Zgoda pod warunkiem albo z odroczeniem ({_P["warunek"]}) to nie TAK, tylko NOWE."""

# Oczywiste odpowiedzi nie czekają na model: „tak, potwierdzam” ma ruszyć akcję w tej samej chwili. Zdanie musi się składać
# wyłącznie ze słów z listy; jedno obce słowo i rozstrzyga model, bo „kliknij tamten drugi” to już nie jest zgoda.
# Każdy język ma własne listy: polskie wtrącenie „no” jest po angielsku i hiszpańsku odmową, więc tam stoi w ODMOWA i nigdzie indziej.
# „I'm fine”, „it's okay”, „no problem”, „why not” i „está bien” bywają zgodą i odmową, a „I agree” mówi się ludziom w pokoju: takie rzeczy ocenia model.
# Tak samo „quit it” (przestań), „sal” (wyjdź albo sól) i „okay, so…”, po którym dopiero coś padnie.
MOCNE = wg(pl=r"potwierdzam|pozwalam|zatwierdzam|zgadzam się|zezwalam",
           en=r"I confirm|(?<!\bnot )confirmed|I approve|(?<!\bnot )approved|I authori[sz]e|I allow (?:it|this|that)|you have my permission|permission granted",
           es=r"(?<!\bno )(?<!\bno l[oa] )(?:confirmo|confirmado|autorizo|autorizado|apruebo|aprobado)|(?<!\bno )lo permito|(?<!\bno )(?:te )?doy (?:mi )?permiso|(?<!\bno )tienes (?:mi )?permiso")
ZGODA = set(wg(pl="""tak potwierdzam pozwalam zatwierdzam zezwalam zgadzam zgoda jasne pewnie oczywiście ok okej dobra dobrze śmiało można dawaj leć
    zrób rób kliknij klikaj wyślij wysyłaj usuń usuwaj zamknij zamykaj naciśnij wyjdź zatwierdź potwierdź""",
               en="""yes yeah yep yup sure ok okay alright absolutely definitely certainly course agree agreed confirm confirmed approve approved authorize authorise allow fine go do proceed
    click press send submit delete remove erase close exit""",
               es="""sí claro vale ok okay okey dale adelante acuerdo supuesto confirmo confirmado autorizo autorizado apruebo aprobado permito confirma aprueba autoriza hazlo hacelo hagalo procede clic pulsa pulsalo presiona presionalo
    envia envialo enviala envialos envialas enviaselo enviasela manda mandalo mandala mandalos mandalas mandaselo mandasela borra borralo borrala borralos borralas elimina eliminalo eliminala eliminalos eliminalas
    cierra cierralo cierrala cierralos cierralas""").split())
ODMOWA = wg(pl={"nie", "zostaw", "anuluj", "stop", "stój", "czekaj", "poczekaj"},
            en=set("no nope nah not never don't dont doesn't won't leave cancel abort stop wait hold hang nevermind".split()),
            es=set("no nunca tampoco deja dejalo dejala dejalos dejalas cancela cancelalo cancelala anula anulalo anulala stop alto para detente espera esperate aguarda".split()))
PRZY_ZGODZIE = wg(pl={"no", "to", "te", "tę", "je", "ją", "go", "się", "teraz", "już", "proszę", "sowa", "sowo", "owlhands", "owl", "hands", "wszystko", "dalej"},
                  en=set("i it that this these those them him her the now please ahead for of on let's lets then all everything already sowa owlhands owl hands".split()),
                  es=set("lo la los las le eso esto esta este esos esas todo todos todas ya ahora por favor de que haz en sowa owlhands owl hands".split()))
PRZY_ODMOWIE = PRZY_ZGODZIE | wg(pl={"jeszcze", "tego", "tej", "rób", "klikaj", "wysyłaj", "usuwaj", "zamykaj", "potwierdzam", "pozwalam", "zgadzam", "dzięki", "chwilę"},
                                 en=set("yet do click press send submit delete remove erase close confirm approve allow agree want thanks thank you mind alone a an second sec minute moment just absolutely definitely certainly course be later".split()),
                                 es=set("todavia aun mejor gracias nada luego despues asi un momento momentito segundo minuto quiero hagas haga envies mandes borres elimines cierres pulses presiones toques confirmo autorizo apruebo acepto claro supuesto".split()))
_BLIZNIAK = re.compile(wg(pl=r"(?!)", en=r"\b(?:do ?n.?t|do not|never|not)\W+(?:stop|wait|cancel|hold|leave|abort)\b", es=r"(?!)"), re.I)   # „Don't stop” to zachęta, choć oba słowa odmawiają: niech oceni model
# Złożone z samych słów zgody, a zgodą nie są: „I do” i „sí, acepto” mówi się na ślubie, „let's go” do ludzi w pokoju. „¡Ya vale!” znaczy „dość!”.
_NIE_ZGODA = re.compile(wg(pl=r"(?!)", en=r"\W*(?:let['’]?s go|(?:of course\W+)?i do|do (?:i|it i|the|that i)|(?:on the |then |please )?go(?:\W+go)*|go on|come on)\W*", es=r"\W*(?:s[ií]\W+)?acepto\W*"), re.I)
_DOSC = re.compile(wg(pl=r"(?!)", en=r"(?!)", es=r"\W*(?:ya\W+vale|vale\W+ya|ya\W+est[aá]\W+bien)\W*"), re.I)
WPROST = re.compile(rf"\b(?:{MOCNE})\b", re.I)
Z_RESZTA = re.compile(rf"\W*(?:(?:{wg(pl='no|tak|sowa|owl\\W?hands|dobra|okej|ok|jasne', en='so|well|yes|yeah|yep|sure|ok|okay|alright|sowa|owl\\W?hands', es='pues|bueno|sí|claro|vale|ok|okey|dale|lo|sowa|owl\\W?hands')})\W+)*(?:{MOCNE})\W+(?:{wg(pl='i|a|oraz', en='and|also', es='y|e')})\s+(.+)", re.I | re.S)
# przy takim słowie zgoda może być warunkowa albo cofnięta w tym samym zdaniu
ZASTRZEZENIE = re.compile(wg(pl=r"\b(nie|ale|najpierw|zanim|zamiast|tylko|dopiero|je[sś]li|je[zż]eli|gdy|czekaj|poczekaj|zostaw|anuluj|stop|st[oó]j)\b",
                             en=r"\b(no|not|never|\w+n['’]?t|but|first|before|until|unless|instead|only|just|if|when|once|after|except|rather|wait|hold|hang|leave|cancel\w*|abort|stop|nope|nah|nevermind)\b",
                             es=r"\b(no|nunca|pero|primero|antes|hasta|sino|en vez|en lugar|s[oó]lo|solamente|si|cuando|salvo|excepto|menos|esp[eé]ra\w*|d[eé]ja\w*|canc[eé]la\w*|an[uú]la\w*|para|stop|alto|tampoco|detente|aguarda)\b"), re.I)


def _slowa(wypowiedz: str) -> list[str]:
    """Słowa odpowiedzi, małymi literami. „Don't” to jedno słowo. Po hiszpańsku akcenty odpadają, poza „sí”, bo „si” znaczy „jeśli”."""
    w = wypowiedz.lower().replace("’", "'")
    if J == "es":
        w = re.sub(r"\bsí\b|[áéíóú]", lambda m: m[0] if len(m[0]) == 2 else "aeiou"["áéíóú".index(m[0])], w)
    w = re.sub(wg(pl=r"^(?!)", en=r"^\W*(?:well|so)\W+", es=r"^\W*(?:pues|bueno)\W+"), "", w)   # „bueno, sí” i „well, no”; na końcu („vale, pues…”) takie słowo zapowiada coś jeszcze
    return re.findall(r"\w+(?:'\w+)?" if J == "en" else r"\w+", w)


def _z_akcentem(wypowiedz: str) -> str:
    """Rozpoznawanie mowy gubi akcent: „si” na końcu, przed przecinkiem albo przed drugim słowem zgody to „sí”. „Si quieres…” zostaje warunkiem."""
    return re.sub(r"\bsi\b(?=\W*$|\s*[,.!;]|\s+(?:s[ií]|claro|vale|dale|adelante|confirmo|autorizo|hazlo|por favor|env[ií]al[oa]|m[aá]ndal[oa]|b[oó]rral[oa])\b)", "sí", wypowiedz, flags=re.I) if J == "es" else wypowiedz


# Rozkaz jednej czynności jest zgodą tylko na nią: „Zamknij to.” na „Kliknąć „Usuń”?” znaczy raczej „zostaw to i wyjdź”. Gdy się rozmijają, rozstrzyga model.
# Pytanie stoi w języku użytkownika, a nazwa przycisku w nim w dowolnym, więc sprawę poznajemy we wszystkich trzech naraz. „Quitar” to po hiszpańsku usunąć, a nie „quit”.
CZYNNOSCI = [(re.compile(rf"\b(?:{slowo})\b", re.I), re.compile(sprawa, re.I)) for slowo, sprawa in (
    (wg(pl=r"zamknij|zamykaj|wyjd[zź]", en=r"close|quit|exit", es=r"c[ie]+[eé]?rr[aeá]\w*|sal"),
     r"zam(?:kn|yk)|wyj[sś]|wyjd|zako[nń]cz|clos|quit(?!ar|o\b|a\b|e\b)|exit(?!o)|cerr|ci[eé]rr|\bsal(?:ir|go|e|ga)?\b|⌘W|⌘Q"),
    (wg(pl=r"usu[nń]|usuwaj", en=r"delete|remove|erase", es=r"b[oó]rr[aeá]\w*|elim[ií]n[aeá]\w*"),
     r"usu|kasuj|delet|remov|eras|kosz|trash|\bbin\b|wyma[zż]|wyrzu|opr[oó][zż]n|empty|instal|zniszcz|zlikwid|destroy|wyczy|clear|wipe|purge|get rid|throw|elim[ií]n|b[oó]rr(?!ador)|suprim|quit(?:ar|o\b|a\b|e\b)|papelera|basura|vac[ií]|destru|limpi|⌫"),
    (wg(pl=r"wy[sś]lij|wysy[lł]aj", en=r"send|submit", es=r"env[ií][aeá]\w*|m[aá]nd[aeá]\w*"),
     r"wy[sś][lł]|wysy[lł]|prze[sś][lł]|send|submit|post|publi|share|udost|reply|odpowiedz|zam[oó]w|przelew|order|payment|env[ií]|m[aá]nd|respond|compart|pedido|transfer|⏎|↩|return|enter"))]


def o_czym_innym(wypowiedz: str, pytanie: str) -> bool:
    return any(slowo.search(wypowiedz) and not sprawa.search(pytanie) for slowo, sprawa in CZYNNOSCI)


def od_razu(wypowiedz: str) -> tuple[str, str] | None:
    """(„tak” albo „nie”, co jeszcze zrobić), gdy odpowiedź jest oczywista. None: niech oceni model."""
    wypowiedz = _z_akcentem(wypowiedz)
    slowa = _slowa(wypowiedz)
    if _DOSC.fullmatch(wypowiedz):
        return "nie", ""
    if _NIE_ZGODA.fullmatch(wypowiedz):
        return None
    if slowa and set(slowa) <= ZGODA | PRZY_ZGODZIE and set(slowa) & ZGODA:
        return "tak", ""
    if slowa and set(slowa) <= ODMOWA | PRZY_ODMOWIE and set(slowa) & ODMOWA and not _BLIZNIAK.search(wypowiedz):
        return "nie", ""
    m = Z_RESZTA.fullmatch(wypowiedz)
    if m and not ZASTRZEZENIE.search(wypowiedz):
        return "tak", m.group(1).strip(" .,!?¡¿")
    return None


def odczytaj(surowe: str) -> tuple[str, str]:
    """Ocena modelu w postaci „TAK” albo „TAK | reszta zdania”. Wszystko, czego nie znamy, to „nic”: niczego nie zatwierdza."""
    slowo, _, reszta = surowe.partition("|")
    ocena = {"TAK": "tak", "NIE": "nie", "NOWE": "nowe"}.get(slowo.strip(" .:\n").upper(), "nic")
    return ocena, reszta.strip(" .,!?¡¿„”“«»\"\n") if ocena in ("tak", "nie") else ""
SYSTEM_WYSYLANIA = f"""Użytkownik mówi do Owlhands (czasem powie „Sowa”), asystentki głosowej obsługującej Maca. Zanim Owlhands coś wyśle (wiadomość, mail, prompt),
pyta o zgodę, chyba że użytkownik już wprost kazał wysłać. Oceń jego słowa i odpowiedz TAK albo NIE.
TAK: każe wysłać teraz, także potocznie ({_P["wyslij"]}).
NIE: każe tylko napisać, chce najpierw zobaczyć albo poprawić, każe się wstrzymać, albo tylko wspomina o wysyłaniu
  ({_P["tylko"]}).{_P["samo pisz"]}
Mikrofon słyszy cały pokój: zdań, które są do kogoś innego albo z filmu, nie bierz pod uwagę.
Gdy zdań jest kilka, liczy się najnowsze, które mówi o wysłaniu. W razie wątpliwości NIE."""

# Długie myślenie, które ktoś przerwał, zaczyna się od nowa. 25.12.2026 o 20:33 trzy zdania z rozmowy w pokoju skasowały tak 20 sekund.
SYSTEM_DO_SOWY = f"""Owlhands (użytkownik mówi na nią też „Sowa”), asystentka głosowa obsługująca Maca, pracuje nad poleceniem użytkownika i od kilku sekund się zastanawia. Mikrofon słyszy cały
pokój i coś w nim padło. Czy to było do Owlhands? Odpowiedz jednym słowem:
TAK: do Owlhands albo o tym, co właśnie robi: poprawka, wskazówka, sprzeciw, pytanie o tę pracę, dodatkowe lub nowe polecenie
  ({_P["praca"]}).
NIE: do kogoś innego albo do nikogo: rozmowa z kimś w pokoju lub przez telefon, także o Owlhands ({_P["o niej"]}), film, telewizor, śpiewanie,
  mruczenie do siebie. {_P["film"]}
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
