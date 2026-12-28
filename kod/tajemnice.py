"""Czego Sowa nie zapisuje: haseł, kodów, kluczy, numerów kart i kont.

Tajemnicę widać na trzy sposoby: sama wygląda na klucz albo numer karty, stoi przy słowie („hasło do wifi to burek”) albo trafia do pola,
które się tak nazywa. Dwa ostatnie wychodzą na jaw dopiero, gdy obejrzy się całe zadanie naraz, dlatego oczysc() dostaje je w całości:
hasło wpisane w polu znika też ze zdania użytkownika i z odpowiedzi. Szeroko: niepotrzebnie ukryte słowo kosztuje tylko dziurę w dzienniku.
"""

import json
import re
from dataclasses import dataclass
from urllib.parse import unquote_plus

import linie
from jezyk import t, wg
from nazwy import norm

UKRYTE = t("[ukryte]")
_ZNAKI = {"[ukryte]", "[hidden]", "[oculto]"}   # w pamięci sprzed zmiany języka stoi jeszcze poprzedni

_SPOJKI = (r"(?:to|jest|brzmi|mam|przyszedł|z|ze|od|do|dla|w|na|sms\S*|esemes\S*|e-?maila|maila|telefonu|aplikacji|banku|weryfikacyjn\w+|autoryzacyjn\w+|jednorazow\w+|dostępu|logowania|"
           r"zabezpieczając\w+|bezpieczeństwa|blik\w*|pin\w*|is|was|for|from|verification|security|login|"
           r"my|the|your|it|on|at|one-time|two-factor|2fa|access|confirmation|sign-in|text|email|app|bank|phone|door|gate|es|era|de|del|la|el|en|para|mi|tu|su|un|[uú]nico|acceso|verificaci[oó]n|seguridad|confirmaci[oó]n|autorizaci[oó]n|"
           r"inicio|sesi[oó]n|banco|correo|tarjeta|puerta|cajero|din[aá]mica|token|wi-?fi)")   # każde słowo najwyżej raz: przy „to” wpisanym dwa razy „code to to to…” liczyło się 12 s
_JEDNOSTKA = wg(pl=r"(?:zł(?:ot\w*)?|pln|euro?|dolar\w*|usd|kg|km|[cm]?m|min(?:ut\w*)?|godz(?:in\w*)?|szt(?:uk\w*)?|proc(?:ent\w*)?|%|razy)(?!\w)",
                en=r"(?:dollars?|bucks|cents?|pounds?|quid|euros?|eur|usd|gbp|pln|kg|kilos?|km|[cm]?m|miles?|feet|ft|inch(?:es)?|lbs?|oz|grams?|min(?:ute)?s?|hours?|hrs?|seconds?|days?|weeks?|percent|%|times|pieces?|pcs|items?|units?|words?|people|steps?|calories)(?!\w)",
                es=r"(?:euros?|eur|d[oó]lares|usd|pesos?|mxn|libras|c[eé]ntimos|centavos|kg|kilos?|km|kil[oó]metros|[cm]?m|metros|gramos|min(?:uto)?s?|horas?|segundos?|d[ií]as?|semanas?|por ciento|%|veces|piezas|unidades|art[ií]culos|palabras|personas|pasos|calor[ií]as)(?!\w)")
# Hasła, kody i numery podyktowane i napisane po angielsku i hiszpańsku. Wzory ze wszystkich języków działają naraz: poczta i strony mówią każdym.
_S = r"[„“«\"'‘]?(?P<s>[^\s,;„”“«»\"]{4,})"
_Z_CYFRA = r"[„“«\"'‘]?(?P<s>(?=\S*(?:\d|(?-i:[a-z][A-Z])|[!@#$%^&*]))[^\s,;„”“«»\"]{4,})"
_NIC = (r"(?!(?:wrong|incorrect|right|correct|invalid|required|too|not|the|saved|stored|weak|strong|missing|hidden|expired|different|still|also|okay|fine|that|this|there|your|being|used|needed|going|"
        r"que|una?|muy|incorrecta|correcta|inv[aá]lida|obligatoria|demasiado|segura|d[eé]bil|necesaria|distinta)\b)")
_NIE_RADA = r"(?!(?:practicar|ser|estar|tener|hacer|saber|trabajar|escuchar|entender|encontrar|mantener|empezar|seguir|la|el|lo)\b)"   # „la clave es practicar”: klucz do sukcesu, a nie do sieci
_KOD_EN = r"(?<!\bzip )(?<!\bpostal )(?<!\barea )(?<!\bpromo )(?<!\berror )(?<!\bdiscount )(?<!\bcoupon )(?<!\bsource )(?<!\bcountry )(?<!\bproduct )(?<!\bstatus )(?<!\bclaude )(?<!\bvs )code"
_KOD_ES = r"c[oó]digo(?!\s+(?:postal|promocional|fuente|qr|penal|civil|abierto|de (?:descuento|error|barras|pa[ií]s|producto|[aá]rea|conducta|vestimenta|reserva|idioma|seguimiento|art[ií]culo))\b)"
_DRZWI_EN = r"(?:door|gate|building|alarm|safe|garage|lobby|locker|lock|elevator|entry|front door|office|suitcase|phone|apartment|house)"
_DRZWI_ES = r"(?:puerta|port[oó]n|portal|garaje|alarma|caja fuerte|edificio|oficina|taquilla|candado|casa|ascensor|maleta|tel[eé]fono|m[oó]vil|celular|departamento|piso)"
_WIFI_ES = r"(?:wi-?fi|router|red|banco|tarjeta|cuenta|correo|m[oó]vil|celular|tel[eé]fono|cajero|ordenador|computadora|acceso|usuario|netflix|gmail|instagram|facebook)"
_OBCE_WZORY = (
    # „my wifi password is…”, „change the password to…”, „la contraseña del wifi es…”, „cambia la contraseña a…”
    rf"\bpass ?(?:word|code|phrase|key)\b[^\n.:=]{{0,40}}?\s(?:is|was|will be|should be)\s+{_NIC}{_S}", rf"\b(?:change|set|reset|update|make)\b[^\n.]{{0,30}}?\bpass(?:word|code|phrase)\b[^\n.]{{0,30}}?\s(?:to|as)\s+{_NIC}{_S}",
    rf"\bpass(?:word|code|phrase)(?:['’]s|,)?\s+{_Z_CYFRA}", r"\bpass(?:word|code|phrase)\b[^\n:=]{0,30}[:=]\s*(?P<s>\S.*)",
    r"\b(?:contrase[ñn]a|(?<!\bpalabra )(?<!\bpalabras )clave)\b[^\n:=]{0,30}[:=]\s*(?P<s>\S.*)", rf"\bcontrase[ñn]a\b[^\n.]{{0,40}}?\s(?:es|era|ser[aá])\s+{_NIC}{_S}",
    rf"\b(?:cambi|pon|actuali[zc]|modific)\w*\b[^\n.]{{0,30}}?\b(?:contrase[ñn]a|clave)\b[^\n.]{{0,30}}?\s(?:a|por)\s+{_NIC}{_S}", rf"\b(?:contrase[ñn]a|(?<!\bpalabra )clave)\s+{_Z_CYFRA}",
    rf"(?<!\bpalabra )\bclave(?:\s+(?:(?:de|del|para)(?:\s+(?:la|el|mi|tu))?\s+)?{_WIFI_ES}(?:\s+\w+){{0,3}}?)?\s+(?:es|era|ser[aá])\s+{_NIE_RADA}{_NIC}{_S}",
    # „the code is 4821”, „el código de verificación es 482913”, „door code 2580”, „el código de la puerta es 2580”
    rf"\b{_KOD_ES}\b[^\d\n]{{0,40}}(?P<s>\d{{6}}|\d{{3}}[ -]\d{{3}}|\d\d[ -]\d\d[ -]\d\d)(?![\d-])", rf"\b(?:{_KOD_ES}|(?<!\bpalabra )clave)\b(?:\s+{_SPOJKI})*\W{{0,6}}(?P<s>\d(?:[\d -]{{2,}}\d))",
    rf"\b{_DRZWI_EN} code\b[^\d\n]{{0,60}}(?P<s>\d[\d ]{{1,}}\d)", rf"\bcode\s+(?:to|for)\s+(?:(?:the|my|our)\s+)?(?:\w+\s+)?{_DRZWI_EN}\b[^\d\n]{{0,60}}(?P<s>\d[\d ]{{1,}}\d)",
    rf"\b(?:c[oó]digo|clave)\s+(?:del?|para)\s+(?:(?:la|el|mi)\s+)?{_DRZWI_ES}\b[^\d\n]{{0,60}}(?P<s>\d[\d ]{{1,}}\d)", r"\bsecurity code\b[^\d\n]{0,30}(?P<s>\d{3,})", r"\bc[oó]digo de seguridad\b[^\d\n]{0,30}(?P<s>\d{3,})",
    # numery kart, kont i dokumentów
    r"\b(?:(?:credit |debit )?card|account|routing) (?:number|no\.?|#)[^\d\n]{0,20}(?P<s>\d[\d -]{2,}\d)", r"\b(?:sort code|social security(?: number)?|ssn)\b[^\d\n]{0,20}(?P<s>\d[\d -]{2,}\d)", r"(?<![\d-])(?P<s>\d{3}-\d{2}-\d{4})(?![\d-])",
    r"\bn[uú]mero de (?:(?:la|mi|tu|su) )?(?:tarjeta|cuenta|(?:la )?seguridad social)\b[^\d\n]{0,30}(?P<s>\d[\d -]{2,}\d)", r"\b(?:dni|nif)\b\W{0,4}(?:es\s+)?(?P<s>\d{1,2}\.?\d{3}\.?\d{3}(?:[- ]?[a-z])?)\b", r"\b(?:clabe|cbu|cvu)\b[^\d\n]{0,20}(?P<s>\d[\d ]{15,}\d)",
    r"\b(?P<s>[a-z]{4}\d{6}[hm][a-z]{5}[a-z0-9]\d)\b",
    # słowa odzyskiwania portfela i klucze
    r"\b(?:recovery|seed|secret|backup) phrase\b[^\n:=]{0,30}?(?::|=|\bis\b)\s*(?P<s>\S.*)", r"\bfrase (?:de recuperaci[oó]n|semilla|secreta)\b[^\n:=]{0,30}?(?::|=|\bes\b)\s*(?P<s>\S.*)", r"\bclave (?:api|privada|secreta)\b\W{0,3}(?:es\s+)?(?P<s>[a-z0-9_.-]{16,})")
_WZORY = [re.compile(w, re.I) for w in (
    # hasła
    r"\bhas[łl]o\b[^\n:=]{0,30}[:=]\s*(?P<s>\S.*)",
    r"\bhas[łl]\w*\b[^\n.]{0,40}?\s(?:to|brzmi|jest)\s+(?P<s>[^\s,;„”\"]{4,})",
    r"\bhas[łl]\w*\s+na\s+(?P<s>[^\s,;„”\"]{4,})", r"\bhas[łl]\w*\b[^\n.]{0,40}?\sna\s+(?P<s>(?=\S*\d)[^\s,;„”\"]{4,})",
    r"\bhas[łl]o\s+(?P<s>(?=\S*(?:\d|[a-ząćęłńóśźż][A-ZĄĆĘŁŃÓŚŹŻ]|[!@#$%^&*]))[^\s,;„”\"]{4,})",
    r"\b(?:password|passcode|passwd|pwd)\b(?:\s*[:=]\s*|\s+is\s+)(?P<s>\S+)",
    # kody: po słowie „kod” liczy się sześć cyfr (kod z SMS-a), a cztery tylko wtedy, gdy między nimi nie ma innych rzeczy albo wiadomo, że to kod do drzwi
    r"\b(?:pin(?:u|em)?|otp|cvv2?|cvc2?|csc)\b[^\d\n]{0,30}?(?P<s>\d[\d ]{2,}\d|\d{3,})", r"\bblik\w*\b[^\d\n]{0,20}(?P<s>\d{3} ?\d{3})\b", r"\bpesel\b\W{0,4}(?P<s>\d{11})",
    rf"\b(?:kod(?!\w*\s+pocztow)\w*|{_KOD_EN})\b[^\d\n]{{0,40}}(?P<s>\d{{6}}|\d{{3}}[ -]\d{{3}}|\d\d[ -]\d\d[ -]\d\d)(?![\d-])",
    rf"\b(?:kod(?!\w*\s+pocztow)\w*|{_KOD_EN})\b(?:\s+{_SPOJKI})*\W{{0,6}}(?P<s>\d(?:[\d -]{{2,}}\d))",
    r"\bkod\w*\s+do\s+(?:drzwi|bramy|bramki|domofonu|klatki|furtki|alarmu|sejfu|garażu|telefonu|szafki|windy|mieszkania|biura|bloku|kłódki|walizki)\b[^\d\n]{0,60}(?P<s>\d[\d ]{1,}\d)",
    # numery kart i kont
    r"\b(?:numer|nr) karty\b[^\d\n]{0,20}(?P<s>\d[\d -]{2,}\d)", r"\bcard number\b[^\d\n]{0,20}(?P<s>\d[\d -]{2,}\d)",
    r"\b(?P<s>[a-z]{2}\d{2}(?: ?\d{4}){4,7}(?: ?\d{1,4})?)\b", r"\b(?P<s>\d{2}(?: ?\d{4}){6})\b",
    # klucze
    r"\b(?P<s>(?:sk|pk|rk|ghp|gho|ghs|github_pat|xox[abps]|akia|aiza|glpat|hf)[-_]?[a-z0-9_-]{16,})", r"\b(?P<s>eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{6,})",
    r"\b(?:token|secret|api[_ -]?key|klucz(?: api)?|bearer)\b\W{0,3}(?P<s>[a-z0-9_.-]{16,})", *_OBCE_WZORY, *wg(pl=(), en=(), es=(r"\bnip\b[^\d\n]{0,30}?(?P<s>\d[\d ]{2,}\d|\d{3,})",)))]   # NIP to w Meksyku PIN, a po polsku numer firmy, który nie jest tajny
_WZORY.append(re.compile(r"\b(?P<s>(?=[\w-]*\d)(?=[\w-]*[a-z])(?=[\w-]*[A-Z])[A-Za-z0-9_-]{28,})\b"))
# „wpisz 4821”: bez słowa „kod”, ale i bez żadnego innego opisu
_WPISZ_SLOWO = wg(pl=r"wpisz|wklep|wstukaj|wprowad[źz]|enter|type", en=r"enter|type|input|key in|punch in|put in|fill in", es=r"escr[ií]b[aeí](?:me|l[oa])?|introdu(?:ce|c[ií]|zca|zcas|cir)|intr[oó]d[uú]cel[oa]|ingres[aáe]r?|tecle[aáe]r?|digit[aáe]r?")
_WPISZ = re.compile(rf"\b(?:{_WPISZ_SLOWO})\b(?:\s+[^\W\d]+){{0,3}}\s+(?P<s>(?!(?:19|20)\d\d(?!\d))\d(?:[ -]?\d){{3,7}})(?![ -]?\d)(?![.,:/]\d)(?!\s*{_JEDNOSTKA})", re.I)
_PESEL = re.compile(r"(?<![\d-])(?P<s>\d(?:[ -]?\d){10})(?![\d-])")
_KARTA = re.compile(r"(?<![\d-])(?P<s>\d(?:[ -]?\d){12,18})(?![\d-])")
_LICZEBNIK = wg(pl=(r"(?:zero|jed(?:en|na|no|nego)|dw(?:a|ie|óch|ieście)|trzy\w*|cztery|czterna\w*|czterdzie\w*|czterysta|pięć\w*|pięt\w*|sześć\w*|szes\w*|siedem\w*|osiem\w*|dziewięć\w*|dziewięt\w*|dziesięć|"
              r"jedena\w*|dwana\w*|dwadzie\w*|sto|tysiąc\w*|tysięc\w*)"),
                en=r"(?:and\s+)?(?:zero|oh|one|two|three|four(?:teen)?|five|six(?:teen|ty)?|seven(?:teen|ty)?|eight(?:een|y)?|nine(?:teen|ty)?|ten|eleven|twelve|thirteen|thirty|fifteen|twenty|forty|fifty|hundred|thousand|double|triple)",
                es=r"(?:y\s+)?(?:cero|un[oa]?|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|dieci\w+|veint\w+|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa|cien(?:to)?|\w+cient[oa]s|quinient[oa]s|mil)")
_SLOWNIE = {n: re.compile(rf"\b(?P<s>{_LICZEBNIK}(?:[\s,-]+{_LICZEBNIK}){{{n},}})\b", re.I) for n in (1, 2)}
_O_ROKU = re.compile(r"\b(?:rok\w*|rocz\w*|dat\w*|year|date|birth|fecha|a[ñn]o|nacimiento)\b", re.I)
_PRZY_LICZBACH = re.compile(wg(pl=r"\b(?:kod\w*|pin(?:u|em)?|has[łl]\w*|cvv2?|blik\w*|pesel|(?:numer|nr) (?:karty|konta))\b",
                               en=rf"\b(?:{_KOD_EN}s?|pins?|otp|pass ?(?:word|code|phrase)s?|cvv2?|cvc|ssn|social security|(?:card|account|routing) numbers?)\b",
                               es=rf"\b(?:{_KOD_ES}|c[oó]digos|pins?|nip|otp|contrase[ñn]as?|(?<!\bpalabra )claves?|cvv2?|cvc|dni|n[uú]meros? de (?:(?:la|mi|tu|su) )?(?:tarjeta|cuenta))\b"), re.I)

# Po norm(). W takim polu tajne jest wszystko, co się w nie wpisze.
_ZWYKLY_KOD = r"(?! (?:poczt|rabat|promo|zrodl|kresk|qr|produkt|kraju|jezyk|kreskow|towar|zamowien|przesylk|sledzen|lotu|lotnisk))"
_CLAVE = r"(?<!palabra )(?<!palabras )(?<!punto )(?<!puntos )(?<!idea )(?<!ideas )clave(?! del? (?:exito|busqueda|problema))"
_NUMERY = (r"(?:credit |debit )?card number|(?:account|routing) number|sort code|social security(?: number)?|ssn|numero de (?:(?:la|mi|tu|su) )?(?:tarjeta|cuenta|seguridad social|dni)|clabe|cbu|"
           r"(?:recovery|seed|secret|backup) phrase|frase (?:de recuperacion|semilla|secreta)")
_POLE = re.compile(rf"\b(?:{wg(pl='', en='', es='nip|')}hasl\w*|password\w*|passcode\w*|passphrase|pin(?:u|em)?|otp|cvv2?|cvc2?|csc|blik\w*|pesel|kod{_ZWYKLY_KOD}|(?<!zip )(?<!postal )(?<!promo )(?<!discount )(?<!source )(?<!country )(?<!coupon )(?<!area )(?<!error )(?<!claude )(?<!vs )code(?! of)|"
                   rf"contrasena\w*|{_CLAVE}|codigo(?! (?:postal|promocional|fuente|qr|de (?:descuento|barras|pais|producto|area|error|reserva|idioma|seguimiento|articulo)))|{_NUMERY}|"
                   r"(?:numer|nr) (?:karty|konta|rachunku)|card number|account number|iban|fraza odzyskiwania|seed phrase|recovery (?:key|phrase)|klucz (?:odzyskiwania|prywatny|api)|api key|private key)\b")
_ZDANIE = re.compile(rf"\b(?:{wg(pl='', en='', es='nip|')}contrasena\w*|{_CLAVE}|passphrase|{_NUMERY}|codigos? (?:\w+ ){{0,3}}?(?:sms|verificacion|autorizacion|seguridad|acceso|confirmacion|unico|sesion|whatsapp|banco|puerta|alarma)|"
                     r"(?:access|one time|confirmation|sms|two factor|2fa|door|gate|alarm|backup|recovery|sign in) code|hasl\w*|password\w*|passcode|pin(?:u|em)?|otp|cvv2?|cvc2?|blik\w*|pesel\w*|kod\w* (?:\w+ ){0,3}?(?:sms\w*|esemes\w*|weryfik\w*|autoryz\w*|jednoraz\w*|logowan\w*|dostepu)|(?:verification|security|login) code|"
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
    return {tekst[a:b].strip() for a, b in _wszystkie(tekst)} - _ZNAKI


def ukryj(tekst: str, znane=()) -> str:
    """Tekst bez haseł, kodów, kluczy, numerów kart i kont. znane: hasła wpisane w tym zadaniu, które same z siebie na hasło nie wyglądają."""
    for z in sorted(filter(None, tuple(znane)), key=len, reverse=True):
        for x in (z, repr(z)[1:-1]):
            tekst = tekst.replace(json.dumps(x, ensure_ascii=False)[1:-1], UKRYTE).replace(x, UKRYTE)      # w danych dla modelu cudzysłów z hasła stoi po ukośniku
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
