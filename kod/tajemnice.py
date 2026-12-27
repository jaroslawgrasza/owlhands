"""Czego Sowa nie zapisuje: haseł, kodów, kluczy, numerów kart i kont.

Tajemnicę widać na trzy sposoby: sama wygląda na klucz albo numer karty, stoi przy słowie („hasło do wifi to burek”) albo trafia do pola,
które się tak nazywa. Dwa ostatnie wychodzą na jaw dopiero, gdy obejrzy się całe zadanie naraz, dlatego oczysc() dostaje je w całości:
hasło wpisane w polu znika też ze zdania użytkownika i z odpowiedzi. Szeroko: niepotrzebnie ukryte słowo kosztuje tylko dziurę w dzienniku.
"""

import re
from dataclasses import dataclass
from urllib.parse import unquote_plus

import linie
from nazwy import norm

UKRYTE = "[ukryte]"

_SPOJKI = (r"(?:to|jest|brzmi|mam|przyszedł|z|ze|od|do|dla|w|na|sms\S*|esemes\S*|e-?maila|maila|telefonu|aplikacji|banku|weryfikacyjn\w+|autoryzacyjn\w+|jednorazow\w+|dostępu|logowania|"
           r"zabezpieczając\w+|bezpieczeństwa|blik\w*|pin\w*|is|was|for|from|verification|security|login)")
_JEDNOSTKA = r"(?:zł(?:ot\w*)?|pln|euro?|dolar\w*|usd|kg|km|[cm]?m|min(?:ut\w*)?|godz(?:in\w*)?|szt(?:uk\w*)?|proc(?:ent\w*)?|%|razy)(?!\w)"
_WZORY = [re.compile(w, re.I) for w in (
    # hasła
    r"\bhas[łl]o\b[^\n:=]{0,30}[:=]\s*(?P<s>\S.*)",
    r"\bhas[łl]\w*\b[^\n.]{0,40}?\s(?:to|brzmi|jest)\s+(?P<s>[^\s,;„”\"]{4,})",
    r"\bhas[łl]\w*\s+na\s+(?P<s>[^\s,;„”\"]{4,})", r"\bhas[łl]\w*\b[^\n.]{0,40}?\sna\s+(?P<s>(?=\S*\d)[^\s,;„”\"]{4,})",
    r"\bhas[łl]o\s+(?P<s>(?=\S*(?:\d|[a-ząćęłńóśźż][A-ZĄĆĘŁŃÓŚŹŻ]|[!@#$%^&*]))[^\s,;„”\"]{4,})",
    r"\b(?:password|passcode|passwd|pwd)\b(?:\s*[:=]\s*|\s+is\s+)(?P<s>\S+)",
    # kody: po słowie „kod” liczy się sześć cyfr (kod z SMS-a), a cztery tylko wtedy, gdy między nimi nie ma innych rzeczy albo wiadomo, że to kod do drzwi
    r"\b(?:pin(?:u|em)?|otp|cvv2?|cvc2?|csc)\b[^\d\n]{0,30}?(?P<s>\d[\d ]{2,}\d|\d{3,})", r"\bblik\w*\b[^\d\n]{0,20}(?P<s>\d{3} ?\d{3})\b", r"\bpesel\b\W{0,4}(?P<s>\d{11})",
    r"\b(?:kod(?!\w*\s+pocztow)\w*|code)\b[^\d\n]{0,40}(?P<s>\d{6}|\d{3}[ -]\d{3}|\d\d[ -]\d\d[ -]\d\d)(?![\d-])",
    rf"\b(?:kod(?!\w*\s+pocztow)\w*|code)\b(?:\s+{_SPOJKI})*\W{{0,6}}(?P<s>\d(?:[\d -]{{2,}}\d))",
    r"\bkod\w*\s+do\s+(?:drzwi|bramy|bramki|domofonu|klatki|furtki|alarmu|sejfu|garażu|telefonu|szafki|windy|mieszkania|biura|bloku|kłódki|walizki)\b[^\d\n]{0,60}(?P<s>\d[\d ]{1,}\d)",
    # numery kart i kont
    r"\b(?:numer|nr) karty\b[^\d\n]{0,20}(?P<s>\d[\d -]{2,}\d)", r"\bcard number\b[^\d\n]{0,20}(?P<s>\d[\d -]{2,}\d)",
    r"\b(?P<s>[a-z]{2}\d{2}(?: ?\d{4}){4,7}(?: ?\d{1,4})?)\b", r"\b(?P<s>\d{2}(?: ?\d{4}){6})\b",
    # klucze
    r"\b(?P<s>(?:sk|pk|rk|ghp|gho|ghs|github_pat|xox[abps]|akia|aiza|glpat|hf)[-_]?[a-z0-9_-]{16,})", r"\b(?P<s>eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{6,})",
    r"\b(?:token|secret|api[_ -]?key|klucz(?: api)?|bearer)\b\W{0,3}(?P<s>[a-z0-9_.-]{16,})")]
_WZORY.append(re.compile(r"\b(?P<s>(?=[\w-]*\d)(?=[\w-]*[a-z])(?=[\w-]*[A-Z])[A-Za-z0-9_-]{28,})\b"))
# „wpisz 4821”: bez słowa „kod”, ale i bez żadnego innego opisu
_WPISZ = re.compile(rf"\b(?:wpisz|wklep|wstukaj|wprowad[źz]|enter|type)\b(?:\s+[^\W\d]+){{0,3}}\s+(?P<s>(?!(?:19|20)\d\d(?!\d))\d(?:[ -]?\d){{3,7}})(?![ -]?\d)(?![.,:/]\d)(?!\s*{_JEDNOSTKA})", re.I)
_PESEL = re.compile(r"(?<![\d-])(?P<s>\d(?:[ -]?\d){10})(?![\d-])")
_KARTA = re.compile(r"(?<![\d-])(?P<s>\d(?:[ -]?\d){12,18})(?![\d-])")
_LICZEBNIK = (r"(?:zero|jed(?:en|na|no|nego)|dw(?:a|ie|óch|ieście)|trzy\w*|cztery|czterna\w*|czterdzie\w*|czterysta|pięć\w*|pięt\w*|sześć\w*|szes\w*|siedem\w*|osiem\w*|dziewięć\w*|dziewięt\w*|dziesięć|"
              r"jedena\w*|dwana\w*|dwadzie\w*|sto|tysiąc\w*|tysięc\w*)")
_SLOWNIE = {n: re.compile(rf"\b(?P<s>{_LICZEBNIK}(?:[\s,-]+{_LICZEBNIK}){{{n},}})\b", re.I) for n in (1, 2)}
_O_ROKU = re.compile(r"\b(?:rok\w*|rocz\w*|dat\w*|year|date|birth)\b", re.I)
_PRZY_LICZBACH = re.compile(r"\b(?:kod\w*|pin(?:u|em)?|has[łl]\w*|cvv2?|blik\w*|pesel|(?:numer|nr) (?:karty|konta))\b", re.I)

# Po norm(). W takim polu tajne jest wszystko, co się w nie wpisze.
_ZWYKLY_KOD = r"(?! (?:poczt|rabat|promo|zrodl|kresk|qr|produkt|kraju|jezyk|kreskow|towar|zamowien|przesylk|sledzen|lotu|lotnisk))"
_POLE = re.compile(rf"\b(?:hasl\w*|password\w*|passcode\w*|passphrase|pin(?:u|em)?|otp|cvv2?|cvc2?|csc|blik\w*|pesel|kod{_ZWYKLY_KOD}|(?<!zip )(?<!postal )(?<!promo )(?<!discount )(?<!source )(?<!country )(?<!coupon )(?<!area )code(?! of)|"
                   r"(?:numer|nr) (?:karty|konta|rachunku)|card number|account number|iban|fraza odzyskiwania|seed phrase|recovery (?:key|phrase)|klucz (?:odzyskiwania|prywatny|api)|api key|private key)\b")
_ZDANIE = re.compile(r"\b(?:hasl\w*|password\w*|passcode|pin(?:u|em)?|otp|cvv2?|cvc2?|blik\w*|pesel\w*|kod\w* (?:\w+ ){0,3}?(?:sms\w*|esemes\w*|weryfik\w*|autoryz\w*|jednoraz\w*|logowan\w*|dostepu)|(?:verification|security|login) code|"
                     r"(?:numer|nr)\w* (?:karty|konta|rachunku)|card number|iban|klucz\w* (?:odzyskiwania|prywatn\w*|api)|api key|private key)\b")


def _luhn(cyfry: str) -> bool:
    d = [int(z) for z in cyfry if z.isdigit()][::-1]
    return (sum(d[::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2])) % 10 == 0


def _pesel(numer: str) -> bool:
    """Zgadza się i data, i cyfra kontrolna. Numer telefonu z 48 na początku odpada już na miesiącu."""
    d = [int(z) for z in numer if z.isdigit()]
    miesiac, dzien = d[2] * 10 + d[3], d[4] * 10 + d[5]
    return miesiac < 40 and 1 <= miesiac % 20 <= 12 and 1 <= dzien <= 31 and sum(a * b for a, b in zip(d, (1, 3, 7, 9, 1, 3, 7, 9, 1, 3, 1))) % 10 == 0


def _lista_liczb(tekst: str) -> set[str]:
    """Podyktowana tabela, a nie coś do ukrycia: co najmniej trzy różne liczby, między nimi słowa albo przecinki, i nigdzie nie ma mowy o kodzie ani o haśle.
    „1234 5678 9012” to jedna liczba."""
    liczby = {re.sub(r"[ -]", "", x) for x in re.findall(r"(?<![\d.,])\d+(?:[ -]\d+)*", tekst)}
    liczby = {x for x in liczby if 3 <= len(x) <= 8}
    return liczby if len(liczby) >= 3 and not _PRZY_LICZBACH.search(tekst) and not zdanie_tajne(tekst) else set()


def _wszystkie(tekst: str, znaczniki: bool = True):
    """Kolejne tajemnice w tekście: (od, do). znaczniki: także długie ciągi, o których wiadomo tylko tyle, że wyglądają na klucz."""
    for w in _WZORY[:None if znaczniki else -1] if _lista_liczb(tekst) else (*_WZORY[:None if znaczniki else -1], _WPISZ):
        yield from (m.span("s") for m in w.finditer(tekst))
    yield from (m.span("s") for m in _KARTA.finditer(tekst) if _luhn(m["s"]))
    yield from (m.span("s") for m in _PESEL.finditer(tekst) if _pesel(m["s"]))
    if _PRZY_LICZBACH.search(tekst):
        yield from (m.span("s") for m in _SLOWNIE[2].finditer(tekst))


def znajdz(tekst: str) -> set[str]:
    return {tekst[a:b].strip() for a, b in _wszystkie(tekst)} - {UKRYTE}


def ukryj(tekst: str) -> str:
    """Tekst bez haseł, kodów, kluczy, numerów kart i kont."""
    wynik, koniec = "", 0
    for a, b in sorted(_wszystkie(tekst)):
        if b > koniec:
            wynik += tekst[koniec:a] + UKRYTE if a >= koniec else ""
            koniec = b
    return wynik + tekst[koniec:]


def tajne(tekst: str) -> bool:
    return bool(znajdz(tekst))


def w_adresie(adres: str) -> bool:
    """Czy adres strony wyniósłby coś tajnego. Długi znacznik bez spacji to zwykły odnośnik do dokumentu albo filmu."""
    for kawalek in re.split(r"[/?&#;]", re.sub(r"^\w+://", "", adres))[1:]:
        kawalek = unquote_plus(kawalek)
        nazwa, _, wartosc = (x.strip() for x in kawalek.partition("="))
        if wartosc and pole_tajne(nazwa) or any(next(_wszystkie(t, znaczniki=" " in kawalek), None) for t in (nazwa, wartosc, f"{nazwa}: {wartosc}")):
            return True
    return False


def pole_tajne(nazwa: str) -> bool:
    return bool(nazwa) and _POLE.search(norm(nazwa)) is not None


def zdanie_tajne(tekst: str) -> bool:
    """Czy mowa w nim o haśle albo kodzie: wtedy tajne jest wszystko, co się przy tym wpisuje."""
    return _ZDANIE.search(norm(tekst)) is not None


# ---- całe zadanie ----
@dataclass
class Czyste:
    polecenie: str
    odpowiedz: str
    linie: list[str]
    nowe: list[str]
    tajne: bool      # coś trzeba było ukryć: z takiego zadania niczego się nie uczymy
    akcje: list[str]


def _wszedzie(sekret: str) -> re.Pattern:
    """Ten sam sekret w innym tekście: cyfry także pogrupowane, słowa bez względu na wielkość liter."""
    cyfry = re.sub(r"[ -]", "", sekret)
    if cyfry.isdigit():
        return re.compile(r"(?<!\d)" + r"[ -]?".join(cyfry) + r"(?!\d)")
    return re.compile(rf"(?<!\w){re.escape(sekret)}(?!\w)", re.I)


def _zwykla(cyfry: str, polecenie: str, odpowiedz: str, pola: list[str]) -> bool:
    """Wpisana liczba, o której wiadomo, czym jest: kwota, miara, pozycja z podyktowanej tabeli albo rok nazwany rokiem. Inne same cyfry mogą być kodem."""
    ta = r"(?<!\d)" + r"[ -]?".join(cyfry) + r"(?!\d)"
    rok = re.fullmatch(r"(?:19|20)\d\d", cyfry) and any(_O_ROKU.search(t) for t in (polecenie, odpowiedz, *pola))
    return bool(rok) or cyfry in _lista_liczb(polecenie) or any(re.search(rf"[$€£]\s*{ta}|{ta}(?:[.,]\d+)?\s*{_JEDNOSTKA}", t, re.I) for t in (polecenie, odpowiedz))


def oczysc(polecenie: str, odpowiedz: str, kroki: list[tuple[str, str]], nowe: list[str], proby=(), akcje=()) -> Czyste:
    """Zadanie bez tajemnic. kroki: linia i pole, do którego poszedł z niej tekst; nowe: napisy, które pojawiły się po ostatnim kroku;
    proby: wszystko, co model chciał kliknąć i wpisać, bo hasło, którego wpisać się nie dało, dalej stoi w zdaniu; akcje: opisy dla użytkownika."""
    wpisane, pola = [], []
    for (nazwa, dane), pole in [*((linie.rozbierz(linia) or ("", {}), pole) for linia, pole in kroki), *((p, "") for p in proby)]:
        if nazwa in ("type", "wpisz", "zmien"):
            wpisane += [dane[k].strip() for k in ("text", "tekst", "nowe", "stare") if k in dane]   # stare: hasło usunięte z notatki dalej jest hasłem
        if nazwa == "otworz_strone":
            wpisane.append(unquote_plus(dane["adres"]))
        pola += [pole] if nazwa == "type" else [dane["nazwa"], *(dane.get("albo") or ()), dane.get("przy") or ""] if nazwa in ("wpisz", "klik_nazwa") else []
    wszystko = bool(wpisane) and (zdanie_tajne(polecenie) or any(map(pole_tajne, pola)))
    ekran = any(zdanie_tajne(n) or pole_tajne(n) for n in nowe)
    sekrety = {s for t in (polecenie, odpowiedz, *wpisane, *nowe) for s in znajdz(t)}
    for t, cyfry in ((t, re.sub(r"[ -]", "", t)) for t in wpisane):
        if wszystko or re.fullmatch(r"\d{12,}", cyfry) or re.fullmatch(r"\d{4,8}", cyfry) and not _zwykla(cyfry, polecenie, odpowiedz, pola):
            sekrety.add(t)
    sekrety |= {n for n in nowe if ekran and re.fullmatch(r"[\d -]{4,}", n)}
    sekrety.discard("")
    wzory = [_wszedzie(s) for s in sorted(sekrety, key=len, reverse=True) if len(s) >= 3]
    slownie = _SLOWNIE[1] if any(any(z.isdigit() for z in s) for s in sekrety) else None

    def czysc(t: str) -> str:
        for w in wzory:
            t = w.sub(UKRYTE, t)
        return ukryj(slownie.sub(UKRYTE, t) if slownie else t)

    def linia(l: str) -> str:
        nazwa, dane = linie.rozbierz(l) or ("", {})
        if "x" in dane and not dane.get("text"):
            return l   # same współrzędne: cztery liczby z rzędu potrafią udawać numer karty
        if nazwa == "otworz_strone":   # spacje i polskie litery są w nim zakodowane, więc tajemnicy szukamy w tym, co znaczy
            czytelny = unquote_plus(dane["adres"])
            return l if czytelny not in sekrety and czysc(czytelny) == czytelny else linie.zapisz(nazwa, {"adres": f"{re.match(r'https?://[^/?#]*', dane['adres'])[0]}/{UKRYTE}"})
        k = {"type": "text", "wpisz": "tekst"}.get(nazwa)
        return linie.zapisz(nazwa, {**dane, k: UKRYTE}) if k and dane[k].strip() in sekrety else czysc(l)
    wynik = Czyste(czysc(polecenie), czysc(odpowiedz), [linia(l) for l, _ in kroki], [n for n in nowe if not re.fullmatch(r"[\d\s:.,/%+-]+", n) and czysc(n) == n], bool(sekrety),
                   [linia(a) for a in akcje])
    wynik.tajne = wynik.tajne or (wynik.polecenie, wynik.odpowiedz, wynik.linie) != (polecenie, odpowiedz, [l for l, _ in kroki])
    return wynik
