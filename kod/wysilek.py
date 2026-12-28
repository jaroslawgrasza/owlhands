"""Ile myślenia dostaje polecenie. Proste ma iść od razu, wieloetapowe albo z liczeniem i porównywaniem ma prawo potrwać.

Poziom zmienia się w trwającej rozmowie w 2-4 ms i nie kasuje pamięci podręcznej (narzedzia/sonda_wysilku.py, 22.12.2026).
Trzy drogi w górę: słowa polecenia (tu), linia „pomyśl” od samego modelu, kłopoty po drodze (błąd akcji albo długa seria kroków).
"""
import os
import re

from imie import WOLACZ
from jezyk import wg

ZWYKLY = "medium"
TRUDNY = os.environ.get("SOWA_TRUDNE", "high")
KOLEJNOSC = ["low", "medium", "high", "xhigh", "max"]
DUZO_KROKOW = 5      # od tej rundy zadanie samo pokazało, że nie jest proste

SLADY = [re.compile(w, re.I) for w in wg(pl=(
    r"\bsprawd[źz]|\bprzejrzyj|\bprzeczytaj|\bdoczytaj", r"\bpor[óo]wna|\br[óo][żz]nic|\bprzewag", r"\bpolicz|\boblicz|\bile\b|\bprocent",
    r"\bdlaczego|\bczemu|\bwyja[śs]nij|\bczym ryzykuj", r"\bkt[óo]r(y|a|e|ych|ego|ej)\b|\bczy\b", r"\bnaj(ni[żz]|wy[żz]|szybc|szybsz|wcze[śs]n|p[óo][źz]n|ta[ńn]|lep|wi[ęe]k|mniej)",
    r"\bwszystk|\bka[żz]d|\b[żz]adn", r"\braport|\bpodsumuj|\bzbierz|\bprzeanalizuj|\bzaplanuj|\bu[łl][óo][żz] (w|z|plan|list)",
    r"\bzanim\b|\bje[śs]li\b|\bje[żz]eli\b|\bza[łl][óo][żz]my|\bgdyby", r"\bnajpierw\b|\bna koniec\b|\bpotem\b|\bnast[ęe]pnie\b|\ba jak ju[żz]"), en=(
    r"\b(?:double.?)?check\b(?! ?out)|\bverify|\breview\b|\bread\b|\b(?:go|look) (?:through|over|into)\b", r"\bcompar|\bdifferences?\b|\bdiffer\b|\bversus\b|\bvs\b|\bpros and cons|\badvantage",
    r"\bcount\b|\bcalculat|\badd up\b|\bhow (?:much|many|long|far)\b|\bpercent", r"\bwhy\b|\bhow come\b|\bexplain|\brisk",
    # „czy” to po angielsku sam szyk pytania; „can you” to prośba, a nie pytanie
    r"\bwhich\b|\bwhether\b|^\W*(?:(?:and|so|ok|okay|hey|" + WOLACZ + r")\W+)*(?:is|are|was|were|do|does|did|has|have(?! an? | the ))\b",
    # bez „latest” i „newest”: „open the latest email” to zwykłe „najnowszy”
    r"\b(?:cheap|low|high|fast|quick|slow|earli|larg|bigg|small|short|long|clos|near)est\b|\b(?:best|worst)\b|(?<!at )\b(?:most|least)\b",
    r"\ball\b|\bevery(?:thing|one)?\b|\beach\b|\bnone\b", r"\breport\b|\bsummar|\bgather|\bcollect\b|\banaly[sz]|\bplan (?:a|an|the|my|our|out|for)\b|\bput together\b|\bcome up with\b",
    r"\bbefore\b|\bif\b|\bunless\b|\bassum|\bsuppos(?:e|ing)\b|\bin case\b",
    # „the first result” i „next song” to przymiotniki, a nie kolejność kroków
    r"(?<!the )(?<!my )\bfirst\b|\bthen\b|\bafter that\b|\bafterwards?\b|\bat the end\b|\bfinally\b|\bonce (?:you|it|that|they)"), es=(
    r"\b(?:comprueb|comprob|verific|revis)|\brep[aá]s[aáe]|\bl[eé][eé]r?(?:me|te)?(?:l[oa]s?)?\b|\bmira (?:si|a ver)\b", r"\bcompar[aáeé](?!t)|\bdiferencias?\b|\bventajas?\b|\bpros y contras",
    r"(?<!la )(?<!mi )(?<!tu )(?<!una )\bcuent[ae]\b|\bcu[eé]ntal[oa]s\b|\bcont[aá]r?\b|\bcalcul|\bc[aá]lcul|\bcu[aá]nt[oa]s?\b|\bpor ?ciento\b|\bporcentaje|\bsuma\b", r"\bpor qu[eé]\b|\bexpl[ií]|\briesgo",
    r"\bcu[aá]l(?:es)?\b|\bqu[eé] (?:archivo|correo|mensaje|opci[oó]n|p[aá]gina)|¿\W*(?:hay|es|son|est[aá]n?|tengo|tiene|tienen|ha|han|se|ya)\b|\bsi (?:hay|es|son|est[aá]n?|tengo|tiene|ha|han|ya)\b",
    r"\bm[aá]s (?:barat|car|baj|alt|r[aá]pid|lent|tempran|tard|grand|peque[nñ]|cort|larg|cerca)|\b(?:el|la|lo|los|las) (?:mejor|peor|menor|mayor)(?:es)?\b|\b(?:el|la|los|las) que (?:m[aá]s|menos)\b",
    r"\btod[oa]s?\b|\bcada\b|\bning[uú]n", r"\binforme\b|\breporte\b|\bresum[eií]|\bresumen\b|\brecopil|\bre[uú]n|\banali[zc]|\bplanific|\bplanea|\belabora|\borganiza\b",
    r"\bantes de\b|\bsi\b(?! (?:hay|es|son|est[aá]n?|tengo|tiene|ha|han|ya)\b)|\ba menos que\b|\bsupon|\ben caso de\b", r"(?<!la )\bprimero\b|\bal final\b|\bdespu[eé]s\b|\bluego\b|\ba continuaci[oó]n\b|\buna vez que\b|\bcuando (?:termines|acabes|est[eé])\b"))]
DLUGIE = wg(pl=(16, 28), en=(20, 35), es=(20, 35))   # po ilu słowach punkt i drugi: to samo zdanie ma po angielsku i hiszpańsku więcej słów, bo dochodzą „the” i „de”


# dyktowany tekst bywa długi i pełen „jeśli” i „wszystkich”, ale dla Sowy to jedno wpisanie
DYKTANDO = re.compile(wg(
    pl=r"^\W*(?:(?:i|a|no|to|tak|okej|dobra|teraz|sowa|sowo|owl\W?hands|y+)\W+)*(?:dopisz|napisz|wpisz|zlec|zleć|odpisz|przeka[żz]|powiedz mu)\b",
    en=rf"^\W*(?:(?:and|so|now|then|ok|okay|yes|yeah|alright|hey|please|just|go ahead|(?:can|could|would|will) you|i(?:['’]d like| want| need) you to|{WOLACZ}|u+h+m*|u+m+)\W+)*"
       # samo „add” to „dodaj” (wydarzenie, konto), a dyktowaniem jest dopiero „add that…”
       r"(?:write|type|add(?=\W+(?:that|this)\b)|append|reply|respond|answer|jot down|note down|dictate|delegate|text|message|email|(?:tell|ask) (?:him|her|them)|have (?:an|the) agent|pass (?:it|this|that) on)\b",
    es=rf"^\W*(?:(?:y|pues|bueno|ahora|luego|ok|vale|s[ií]|oye|por favor|(?:me )?(?:puedes|podr[ií]as|puede|podr[ií]a)|(?:quiero|necesito) que|{WOLACZ}|e+h+|e+m+)\W+)*"
       r"(?:escr[ií]b(?:e|[ií]|a|as|ir)|tecl[eé](?:a|[aá]|e|es)|(?:a[nñ][aá]d(?:e|[ií]|a)|agr[eé]g(?:a|[aá]|ue))(?=(?:le)?\W+(?:que|esto)\b)|resp[oó]nd(?:e|[eé]|a|as|er)|cont[eé]st(?:a|[aá]|e|es|ar)|an[oó]t(?:a|[aá]|e|es|ar)|"
       r"ap[uú]nt(?:a|[aá]|e|es|ar)|red[aá]ct(?:a|[aá]|e|es|ar)|enc[aá]rg(?:a|[aá]|ue|ues|ar)|del[eé]g(?:a|[aá]|ue|ues|ar)|d[ií](?=l)|d[ií]ga(?=l)|p[aá]sa(?=l))(?:me|te|se)?(?:l[oae]s?)?\b"), re.I)


def punkty(polecenie: str) -> int:
    if DYKTANDO.match(polecenie):
        return 0
    ile = len(re.findall(r"\w+", polecenie))
    return sum(w.search(polecenie) is not None for w in SLADY) + (ile >= DLUGIE[0]) + (ile >= DLUGIE[1])


def ocen(polecenie: str, zwykly: str = ZWYKLY) -> str:
    """zwykly: ile myśli nad prostym, z suwaka „Namysł”. Trudne dostaje więcej niż proste, a nigdy mniej, niż ustawił użytkownik."""
    return zwykly if punkty(polecenie) < 2 else trudny(zwykly)


def trudny(zwykly: str) -> str:
    """Ile dostaje trudne przy tym ustawieniu suwaka. Tyle samo ma dostać zadanie, które okazało się długie: przy „Namyśle” na najniższym skakało dotąd od razu o dwa
    stopnie, na high, a to ok. 0,4 s na każdy z kilkudziesięciu kroków i ta sama trafność (pomiar z 27.12.2026)."""
    return ZWYKLY if zwykly == KOLEJNOSC[0] else wyzszy(zwykly, TRUDNY)


def wyzszy(a: str, b: str) -> str:
    return max(a, b, key=KOLEJNOSC.index)
