"""Ucho: osobny proces, który słucha mikrofonu, wycina wypowiedzi i zamienia je na tekst.

Rozpoznaje Soniox w chmurze: dźwięk leci do niego na bieżąco od pierwszej chwili mowy. Już po 0,18 s ciszy prosimy o wszystko, co
padło, i na tym tekście model zaczyna pracę. Zdanie kończy dopiero cisza (CISZA_PELNE_S) albo Sowa, gdy widzi, że to całe polecenie
(dosc): pierwszą akcję model ma i tak później, a pauza na zastanowienie nie tnie wtedy zdania na dwa polecenia. Gdy ktoś w pokoju
mówi dalej, potrzebna cisza maleje, a cudzy głos po całym poleceniu kończy je od razu: Soniox mówi przy każdym słowie, kto je powiedział.
W hałasie bez przerw, w którym ciszy nie słychać, koniec zdania poznaje Soniox (znacznik <end>). Wypowiedź urwaną w pół zdania ucho trzyma
dłużej i skleja z dalszym ciągiem.

Wysyła do kolejki:
  ("gotowe", poziom_szumu)
  ("mowa", czas)                 gdy ktoś zaczyna mówić (oko może wtedy przygotować ekran)
  ("poziom", 0..1)               głośność w trakcie mówienia, co 90 ms (źrenica na wyspie)
  ("slychac", tekst, pelne)      co słychać do tej chwili; pelne: Soniox oddał już wszystko, co padło, choć to może nie koniec zdania
  ("cicho", tekst)               po tym tekście od pół sekundy nikt nic nie mówi: pewnie koniec, ale jeszcze czekamy
  ("cisza", po_zdaniu)           krótki dźwięk, w którym Soniox nie usłyszał słowa: stuknięcie. po_zdaniu: zaraz po oddanym tekście
  ("dalej",)                     tuż przed „tekst”: ktoś mówi dalej, więc może to być dopiero pół zdania
  ("tekst", tekst, koniec_mowy, czas_od_konca_mowy, dlugosc_s)   dlugosc_s: od pierwszego słowa do końca mowy
  ("puste", dlugosc_s, plik)     był dźwięk, ale bez słów; nagranie i odpowiedzi Soniox czekają w pliku do sprawdzenia
  ("blad", opis)                 rozpoznawanie zawiodło, wypowiedź przepadła cała albo od miejsca, w którym „tekst” ma dopisek NIE_DOTARL
"""

import asyncio
import collections
import json
import os
import queue
import re
import ssl
import threading
import time
import wave
from pathlib import Path

import numpy as np

import priorytet
import slowa_ucha
from imie import WOLACZ
from jezyk import J, t, wg

PROBKOWANIE = 16000
BLOK = 480  # 30 ms
BLOK_S = BLOK / PROBKOWANIE
SONIOX = "wss://stt-rt.soniox.com/transcribe-websocket"
# Odpowiada z Polski o ok. 0,09 s szybciej niż ten w USA. Soniox włącza go na prośbę (support@soniox.com) i daje do niego osobny klucz.
SONIOX_EU = "wss://stt-rt.eu.soniox.com/transcribe-websocket"
# Nazwy, które padają w poleceniach; Soniox dostaje je jako „terms”.
# Lokalny Whisper pisał w ich miejsce „Clodo”, „Clodda”, „koda” zamiast Claude, „Odpracu Spotify”, „trymu”.
SLOWNIK = ["Owlhands", "Sowa", "Claude", "Safari", "Spotify", "YouTube", "Finder", "Gmail", "ChatGPT", "Codex", "Sonnet", "Opus",
           *wg(pl=["Notatki", "Apple Music", "pełny ekran", "No folder", "zminimalizuj", "przewiń", "kartę", "zapauzuj", "włącz", "wyłącz"],
               en=["Notes", "Apple Music", "full screen", "No folder", "minimize", "scroll down", "new tab", "unpause", "unmute", "Wi-Fi"],
               es=["Notas", "Apple Music", "pantalla completa", "No folder", "minimiza", "desplázate", "pestaña", "pausa", "activa", "desactiva"])]
KONFIGURACJA = {
    "model": "stt-rt-v6", "audio_format": "pcm_s16le", "sample_rate": PROBKOWANIE, "num_channels": 1,
    "language_hints": [J],   # podpowiedź, a nie zakaz: tytuł albo zdanie w innym języku dalej przechodzi
    # Sam zdań nie zamyka: robił to na krótkich pauzach i gubił to, co padło tuż po nich („Zapisz to (0,3 s) na pulpicie” kończyło się na „Zapisz to.”
    # w 6 na 6 prób, a bez tego w żadnej ze stu, 25.12.2026). O końcu decyduje ucho
    "enable_endpoint_detection": False,
    # Czyj to głos. Bez dopłaty i bez opóźnienia (25.12.2026: tekst po 0,39 s z tym i po 0,40 s bez, w 16 na 16 prób te same słowa), a cudze zdanie poznaje po 0,8 s
    "enable_speaker_diarization": True,
    "context": {"terms": SLOWNIK, "general": [wg(pl={"key": "dziedzina", "value": "polecenia głosowe do sterowania komputerem Mac"},
                                                 en={"key": "domain", "value": "voice commands for controlling a Mac"},
                                                 es={"key": "domain", "value": "comandos de voz para controlar un Mac"})]},
}


def konfiguracja(slowa: list[str] | None) -> dict:
    """slowa: nazwy, które użytkownik ma teraz przed sobą i w pamięci (slowa_ucha.py); bez nich zostaje stała lista."""
    return KONFIGURACJA | {"context": KONFIGURACJA["context"] | {"terms": slowa}} if slowa else KONFIGURACJA


# W hałasie bez przerw ucho ciszy nie usłyszy, więc tam końca pilnuje Soniox: tekst jest po 0,5 s. Najniższa czułość rozcina mniej zdań niż zwykła
W_HALASIE = {"enable_endpoint_detection": True, "endpoint_sensitivity": -1.0}
PROG_MOWY = 0.005     # głośność, od której ucho się budzi; przy 0,012 cicha albo daleka mowa w ogóle nie docierała
NAD_SZUMEM = 2.2      # w głośniejszym pokoju: tyle razy ponad szum. Przy 3,5 zdania na mikrofonie MacBooka ginęły albo traciły
                      # początek (23.12.2026); sam szum przekracza ten próg przez 90 ms rzadziej niż raz na minutę
PRZED_S = 0.8         # tyle dźwięku sprzed obudzenia też leci do Soniox: początek zdania bywa cichszy od progu
BEZ_SLOW_S = 3.0      # tak długi dźwięk bez ani jednego słowa to nowy szum w pokoju, a nie mowa: ucho się do niego przyzwyczaja
GWAR_S = 1.5          # od tylu sekund nie było ani chwili ciszy: to hałas bez przerw. Między słowami cisza trafia się częściej
STOI_S = 0.6          # głośno, ale od tylu sekund nie przybyło ani jedno słowo: mowa się skończyła, a gra muzyka. W dwóch minutach ciągłej mowy
                      # hipoteza stała najdłużej 0,48 s, a w 99 na 100 przypadków do 0,36 s (25.12.2026)
PRZERWA_PO_BLEDZIE_S = 1.5
LIMIT_SONIOX_S = 3.0  # tyle czekamy na dokończenie tekstu, potem próbujemy jeszcze raz
CISZA_WCZESNA = 6      # bloków, czyli 0,18 s: prosimy o resztę tekstu, nie kończąc zdania. Ostatnie słowo przychodzi wtedy po 0,36 s
                       # zamiast po 0,51 s od końca mowy, a pomyłek nie przybywa (29 poleceń, 22.12.2026). Pojedyncze słowa po 0,33-0,45 s zamiast 0,54-0,76 (24.12)
KROTKIE_S = 0.14        # w szybkim „tak” i „stop” głośna jest tylko samogłoska, ok. 0,1 s, czyli tyle co stuknięcie. Do 23.12.2026 ucho
                        # wyrzucało takie dźwięki bez pytania i krótkie odpowiedzi ginęły, nawet głośne
CISZA_KROTKIE_S = 0.3   # po takim dźwięku tyle ciszy i pytamy Soniox, czy to było słowo
CISZA_BEZ_SLOW_S = 0.6  # Soniox nie usłyszał żadnego słowa: pytamy ostatni raz i kończymy
CISZA_CICHO_S = 0.5   # tyle ciszy po pełnym tekście to już prawie na pewno koniec zdania
CISZA_PELNE_S = 0.9   # zdanie wygląda na całe i tyle nikt nic nie mówi: koniec. Pierwszą akcję model ma najwcześniej ok. 1,3 s po końcu mowy, więc nikt na to
                      # nie czeka, a krótsza pauza nie rozcina zdania: z 1639 tekstów co szósty miał ciąg dalszy po niecałej sekundzie (24.12.2026)
PO_PROSBIE_S = 1.0    # <end> tyle po odpowiedzi na wczesną prośbę to jej skutek: z nią Soniox zamykał 38 zdań na 20, bez niej 26
# Po poleceniu mówi dalej albo ten sam człowiek („Wejdź w Spotify. (oddech) I puść jakąś dobrą nutę”: 120 z 713 poleceń do 24.12.2026), albo ktoś obok.
# Im dłużej to trwa, tym częściej to drugie, więc między tymi chwilami od pierwszego całego zdania potrzebna cisza maleje.
CIERPLIWA_DO_S, NIECIERPLIWA_OD_S = 1.0, 5.0
KAZDY_ODDECH_OD_S = 8.0   # kto tyle mówi po całym zdaniu i nie robi nawet 0,3 s przerwy, temu wystarcza zwykły oddech
CISZA_NAJKROTSZA_S = 0.3
NA_ODDECHU_S, NAJDLUZEJ_S = 13, 15   # kto mówi bez przerwy, tego dzielimy na pierwszym oddechu po tylu sekundach, a w pół słowa dopiero po tylu
DLUGO_S = 12          # dłuższą wypowiedź <end> dzieli zawsze: sklejanie bez końca skończyłoby się cięciem w pół słowa
CISZA_KONCA_S = 1.2   # to samo, gdy po tekście nie widać, czy to już koniec
CISZA_URWANE_S = 2.0  # tyle czekamy na dalszy ciąg zdania urwanego w połowie
CO_TO_BYLO_S = 0.5     # głos wrócił w ostatniej chwili: tyle dłużej czekamy, aż Soniox powie, czy to było słowo
PAUZA = 4              # bloków, czyli 0,12 s: krótszy dołek w głosie to przerwa między sylabami, a muzyka bez przerw go nie ma
WROCIL_S = 1.0         # głos, który wrócił dawniej niż tyle temu, należy już do następnego zdania; do tego dochodzi czas, po jakim Soniox teraz odpowiada
ZERWAN = 5             # tyle razy z rzędu połączenie może paść, zanim się poddamy; gdy między zerwaniami przybywa słów, liczymy od nowa
BEZ_SIECI_S = 5        # tyle próbujemy się połączyć, gdy nie ma sieci: Mac się budzi albo Wi-Fi zmienia nadajnik, a nagranie na to poczeka
ZAPAS_S = 35          # Soniox zamyka nieużywane połączenie po 42 s
ZAPAS_CZYNNY_S = 300  # w pokoju cicho od pięciu minut: nie odnawiamy połączenia w nieskończoność
STANAL_S = 2           # tyle bez ani jednego bloku dźwięku: słuchawki zniknęły albo macOS zatrzymał strumień, więc otwieramy mikrofon od nowa
SAME_ZERA_S = 5        # prawdziwy mikrofon zawsze trochę szumi: tyle samych zer to zamknięta klapa, słuchawki z wyciszeniem albo brak zgody w systemie
PUSTE = Path(__file__).parent / "dziennik" / "ucho"
PUSTE_ILE = 30        # tyle ostatnich pustych nagrań zostaje na dysku

def _urwany(slowa: str, zaczyna: str = "") -> re.Pattern:
    """slowa: po nich musi coś paść. zaczyna: to samo, ale tylko od początku zdania: „I want” czeka na resztę, a „the one I want” nie."""
    return re.compile(r"(?:[\u2014\u2013,:\u2026-]|\.\.\.|(?<![\w'\u2019])(?:" + slowa + r")" + zaczyna + r")\W*$", re.I)


# Koniec, po którym zdanie musi mieć dalszy ciąg: pauza (Soniox pisze ją jako \u2014), wielokropek, przecinek,
# przeciągnięte „yyy” albo przyimek czy spójnik na samym końcu. „To”, „ten”, „nie” celowo tu nie ma: „zamknij to” to całość.
# Pomyłka w jedną stronę kosztuje sekundę czekania, a w drugą rozcina polecenie na dwa, więc w wątpliwych miejscach czekamy.
URWANE = wg(
    pl=_urwany(r"y+|e{2,}|m{2,}|hm+|yhm|i|a|oraz|albo|lub|ani|że|żeby|żebyś|aby|bo|ale|"
               r"więc|czyli|do|na|w|we|z|ze|od|dla|o|po|pod|nad|przez|przy|za|u|przed|między|który|która|które"),
    en=_urwany(
        r"u+h+m*|u+m+|e+r+m*|h+m+|m{2,}|"
        r"and|or|nor|but|because|cuz|if|unless|until|till|whether|than|although|as|(?<!a )while|the|an|a|my|your|our|their|its|whose|every|very|"
        # „it's”, „I'll”, „let's”: skrócone „is” i „will” nigdy nie stoją na końcu
        r"(?:i|you|we|they|he|she|it|that|there|here|what|where|who|how|when|let)['\u2019](?:m|re|ve|ll|d|s)|gonna|gotta|"
        # przyimki: ten sam przyimek bywa też całym końcem („what's this for”, „turn it on”), i to rozpoznaje MIMO_TO_CALE
        r"to|of|with|from|for|at|in|on|by|about|into|onto|near|against|between|without|"
        r"(?:turn|switch|shut)\W+off|(?:look|set|bring|pull|pick|open)\W+up|(?:fill|find|figure|check|print|send|try)\W+out|(?:write|note|jot|take)\W+down|"
        r"hover\W+over|(?:go|look|scroll|search|read|flip)\W+through|"
        r"(?:something|anything|stuff|things?|looks?|sounds?|feels?|it['\u2019]s|just)\W+like|"
        r"(?:and|but)\W+(?:then|also|just)|(?:play|add|find)\W+some|(?:a|the|my)\W+new|called|named|titled|saying|"
        r"(?:the\W+\w+|ones?)\W+(?:that|which|who|where)|(?:tell|text|remind)\W+\w+\W+that|(?:remind|tell|notify|ping|warn|wake|alert|let)\W+(?:\w+\W+){1,2}when|remind\W+me|"
        r"(?:if|when|because|before|after|until|till|while|unless|that|whether|since|once)\W+(?:i|you|we|they|he|she|it)|"
        r"(?<!, )(?:can|could|would|will|do|did|should|have)\W+(?:i|you|we|they)(?:\W+(?:please|just|also|maybe))*|(?:is|are)\W+there",
        r"|(?:^|[.!?;,]\s|\b(?:and|but|so|now|well|ok|okay|then|hey|because)\W)\W*"
        r"(?:so|(?:i|we)(?:\W+(?:want|need|mean|think)|(?:['\u2019]d|\W+would)\W+like)(?:\W+you)?|(?:what|where|who|how|when|why)\W+(?:is|are|was|were|does|if|many))"),
    es=_urwany(
        r"e{2,}h*|eh+m*|e+m+|m{2,}|h+m+|a+m+|este{2,}|"
        r"y|e|o|u|ni|que|pero|sino|porque|aunque|mientras|si|cuando|donde|como|quien(?:es)?|(?:el|la|lo|los|las)\W+cual(?:es)?|seg[uú]n|excepto|salvo|incluso|"
        r"a|al|de|del|en|con|sin|por|para|sobre|entre|hasta|desde|hacia|contra|tras|ante|durante|mediante|"
        r"el|la|los|las|lo|un|una|unos|unas|mi|mis|tu|tus|su|sus|(?:nuestr|vuestr|cuy)[oa]s?|"
        # zaimek przed czasownikiem i formy skrócone przed rzeczownikiem („buen”, „algún”, „un nuevo”) nigdy nie stoją na końcu
        r"me|te|se|le|les|nos|os|he|ha|hemos|han|alg[uú]n|ning[uú]n|buen|gran|primer|tercer|cualquier|cada|muy|tan|un\W+nuevo|"
        r"o\W+sea|es\W+decir|y\W+(?:luego|despu[eé]s|entonces|tambi[eé]n|adem[aá]s|pues)|"
        r"una?\W+(?:\w+\W+)+?(?:llamad|titulad)[oa]|que\W+(?:diga|se\W+llame)",
        r"|(?:^|[.!?;,]\s|\b(?:y|pero|pues|bueno|ahora|entonces|oye|vale|ok|luego|tambi[eé]n)\W)\W*"
        r"(?:pues|si\W+(?:no|es|hay|est[aá])|(?:(?:me|nos|lo|la)\W+)?(?:puedes?|pod[eé]s|podr[ií]as?|quieres|quer[eé]s)(?:\W+por\W+favor)?|me\W+gustar[ií]a|quisiera|quiero|necesito|"
        r"(?:qu[eé]|d[oó]nde|c[oó]mo|cu[aá]ndo)\W+(?:puedo|podemos|debo|tengo))"))

# krótki pomruk Soniox zapisuje czasem japońskim znakiem: tekst bez jednej łacińskiej litery i bez cyfry to nie słowa do Sowy
OBCY_ALFABET = re.compile(r"[^0-9A-Za-zÀ-ɏ]+")
IMIE_ANI = re.compile(r"\w\W+Ani\W*$")  # „Napisz do Ani.” to całe zdanie; spójnik w środku zdania Soniox pisze małą literą

# Po angielsku przyimek stoi na końcu, gdy to, czego dotyczy, padło wcześniej: w pytaniu („who is it from”) albo w zdaniu z „which” („the one I'm looking at”).
_ZDANIE = r"[^.!?;]*\b"   # tylko w tym samym zdaniu
_KTO = r"\bwho(?!(?:['\u2019]s|\W+is)\W+\w+ing\b|\W+(?:can|could|will|wants?|has|sent|wrote)\b)"   # „who's working on…” pyta, kto, a nie nad czym
_KTORY = (r"\b(?:the|this|that|these|those|my|your|our|all|ones?|(?:every|any|some)\w+)\b(?:\W+(?!(?:and|but|or|so|then|if|because|to)\b)\w+){0,3}?\W+"
          r"(?:(?:that|which|who|whom)\W+)?(?:i|you|we|they|he|she|it)\b")
_JEST = r"(?:['\u2019](?:m|re|s)|\W+(?:am|is|are|was|were))(?:\W+(?:just|still|already|now))?"
_Z_PRZYIMKIEM = (   # czasowniki, które same niosą swój przyimek
    r"(?:look(?:ed|ing)?\W+(?:at|for|into)|listen(?:ed|ing)?\W+to|(?:talk(?:ed|ing)|spoke|speaking)\W+(?:to|about|with)|thinking\W+(?:of|about)|work(?:ed|ing)\W+(?:on|with|for|at)|"
    r"wait(?:ed|ing)\W+(?:for|on)|ask(?:ed|ing)\W+(?:for|about)|search(?:ed|ing)\W+for|(?:come|comes|coming|came)\W+(?:from|with)|point(?:ed|ing)\W+(?:at|to)|click(?:ed|ing)\W+on|"
    r"(?:connected|linked|attached|belongs?|referring|replied|replying|subscribed|set|addressed|goes|up)\W+to|made\W+(?:of|by|from|with)|(?:written|sung|sorted|sent)\W+by|"
    r"(?:interested|logged|signed)\W+in|told\W+\w+\W+about)")
MIMO_TO_CALE = wg(
    pl=IMIE_ANI,
    en=re.compile(
        r"(?:(?-i:\w A)|\b(?:mm|uh|um)\W?h(?:m+|uh)|"   # „option A”, „mm-hmm”
        rf"(?:{_KTORY}|{_KTO}|\b(?:what|which|where|whom))\b{_ZDANIE}{_Z_PRZYIMKIEM}|"
        rf"{_KTORY}(?:{_JEST}\W+(?:in|on|at|from|with|about|by|for)|{_ZDANIE}(?:it|this|that|them)\W+(?:to|with|from|in|on|for|by))|"
        rf"(?:{_KTO}|\b(?:what(?!\W+time\b)|which|where|whom))\b{_ZDANIE}(?:(?:it|this|that|them)\W+(?:to|with|from|at|by|about|for)|it\W+on)|"
        rf"{_KTO}{_ZDANIE}(?:from|by|with|for|about)|{_KTO}{_ZDANIE}(?:send|sent|write|give|gave|forward|show|read){_ZDANIE}to|"
        rf"\bwhere\b{_ZDANIE}(?:from|at)|\bwhat\W+time\b{_ZDANIE}at|\bwhat\W+for|"
        rf"\b(?:what|which)\W+(?!(?:time|weather)\b)\w+\W+(?:is|are|was|were|am|did|does|do|should|can)\W+(?:i|you|we|they|he|she|it|this|that|these|those|the|my)\b(?:\W+\w+){{0,3}}\W+(?:in|on|at)|"
        # bez „in” i „on”: „what's this in Spanish”, „what's that on my screen” dopiero się zaczynają
        rf"\b(?:what|where)(?:['\u2019]s|\W+(?:is|are|was|were))\W+(?:this|that|it|these|those)\b(?:\W+\w+){{0,2}}\W+(?:for|about|from|of|by|with)|"
        rf"\bwhat(?:['\u2019]s|\W+(?:is|are|was|were))\W+(?:the|my|his|her|their)\b{_ZDANIE}about|\b(?:what|who|how)\b{_ZDANIE}(?:like|called|named)|"
        # „on” i „in” jako część czasownika: „turn it on”, „log in”
        r"\b(?:turn|switch)\w*\W+(?!on\b)(?:\w+\W+){1,5}on|\b(?:leave|keep)\W+(?:it|this|that|them|(?:the|my)\W+\w+)\W+on|"
        r"\b(?:put|play|have|with)\W+(?:(?:some|the|my)\W+)?(?:\w+\W+)?(?:music|radio|tv|news|song|podcast|movie|captions|subtitles|lights?|something|screen|sound)\W+on|"
        r"\b(?:go|going|carry|move|hold|hang|come|log|later|and\W+so|from\W+now|it['\u2019]s|it\W+is|is\W+it|they['\u2019]re|are\W+they)\W+on|"
        r"\b(?:log|logged|sign|signed|zoom|check|plug|tune|come)(?:\W+(?:me|us|it|back))*\W+in|\b(?:type|fill|key)\W+(?:it|this|that|them)\W+in|"
        r"\b(?:stop|swing|drop|come|close)\W+by|\bto\W+(?:start|begin)\W+with|"
        r"\byou\W+(?:don['\u2019]?t|do\W+not|didn['\u2019]?t)\W+(?:have|need)\W+to|\bif\W+you(?:['\u2019]d)?\W+(?:want|need|have|like)\W+to|\bi(?:['\u2019]d|\W+would)\W+love\W+to|\bwhat\W+else\W+is\W+there)\W*$", re.I),
    # Po hiszpańsku przyimek na końcu nie stoi nigdy. Zostają słowa, które bez akcentu wyglądają jak spójnik, i te, które znaczą dwie rzeczy: samo „para” to „stop”.
    es=re.compile(
        r"(?:(?-i:\w [AEIOUY])|[,.]\s*¿?eh\?|(?:^|[¿.!?,;]\s*)(?:(?:y|por|para|con|de|en|a|desde|hasta|el)\W+)?(?:que|como|cuando|donde|quien(?:es)?|cual(?:es)?|tu)\?|"
        rf"(?:^\W*(?:(?:no|ya|s[ií]|oye|eh|hey|ey|vale|bueno|ok|basta|stop|por\W+favor|{WOLACZ})\W+)*|¡\s*)para(?:\W+para)*|\bpara!|"
        r"\bde\W+vez\W+en\W+cuando|\b(?:tal|cada)\W+cual|\ben\W+contra|\b(?:el|del|al|un|este|ese)\W+sobre|\b(?:la|solo|sólo|cada|dame|elige|queda|ni)\W+una|"
        r"\b(?:el|la|los|las|lo|del|al)\W+[nv]uestr[oa]s?|\b(?:claro|creo|supongo|parece|espero)\W+que\W+si|\b(?:eso|ahora|yo)\W+si|\blo\W+se|"
        r"\bno\W+s[eé]\W+(?:que|como|cuando|donde|quien|cual))\W*$", re.I))


NIE_DOTARL = t("(dalszy ciąg nie dotarł)")   # dopisek do zdania, którego reszta przepadła razem z połączeniem


def urwane(tekst: str) -> bool:
    return bool(URWANE.search(tekst.strip())) and not MIMO_TO_CALE.search(tekst)


# „y” to po polsku odgłos namysłu, a po hiszpańsku „i”: tam ma zostać
WYPELNIACZ = wg(pl=r"y+|e{2,}|m{2,}|hm+|yhm", en=r"u+h+m*|u+m+|e+r+m*|m{2,}|h+m+", es=r"e{2,}h*|eh+m*|e+m+|m{2,}|h+m+|a+m+|este{2,}")


def sklej(poczatek: str, ciag: str) -> str:
    """Zdanie rozcięte pauzą z powrotem w jedno: bez znaku urwania i przeciągniętego „yyy” w środku."""
    if not poczatek or not ciag:
        return poczatek or ciag
    if J != "pl" and urwane(poczatek):   # „Can you open the?”: znak zapytania Soniox stawia tam już po pierwszej połowie
        poczatek = poczatek.rstrip("? ")
    poczatek = re.sub(rf"(?:[\s.,:\u2014\u2013\u2026-]|\b(?:{WYPELNIACZ})\b)+$", "", poczatek, flags=re.I)
    pierwsze = ciag.split()[0].strip(".,").lower()
    if poczatek.lower().split()[-1:] == [pierwsze]:  # „wpisz prompta do, yyy.” i „Do Claude'a”: jedno „do” wystarczy
        ciag = ciag.split(maxsplit=1)[1] if len(ciag.split()) > 1 else ""
    elif pierwsze in MALE:
        ciag = ciag[0].lower() + ciag[1:]
    return f"{poczatek} {ciag}".strip()


# słowa, które Soniox pisze wielką literą tylko dlatego, że zaczął od nich nowy kawałek
MALE = wg(pl={"i", "a", "do", "na", "w", "we", "z", "ze", "od", "dla", "o", "po", "pod", "nad", "przez", "przy", "za", "oraz", "że",
              "żeby", "żebyś", "żebym", "ale", "bo", "czyli", "albo", "lub", "to", "który", "która", "które"},
          en={"and", "or", "but", "because", "if", "when", "then", "so", "that", "which", "who", "than", "as", "to", "of", "with", "from", "for", "at", "in", "on", "by", "about", "into",
              "the", "a", "an", "my", "it", "this"},
          es={"y", "e", "o", "u", "ni", "que", "pero", "porque", "si", "cuando", "como", "donde", "a", "al", "de", "del", "en", "con", "sin", "por", "para", "sobre", "entre", "hasta", "desde",
              "el", "la", "los", "las", "lo", "un", "una", "mi", "tu", "su", "me", "te", "se", "le"})


def serwer() -> tuple[str, str]:
    """Adres Soniox i klucz do niego: w Europie, gdy ktoś wpisał klucz europejski."""
    if klucz := os.environ.get("SONIOX_API_KEY_EU"):
        return SONIOX_EU, klucz
    return SONIOX, os.environ.get("SONIOX_API_KEY", "")


def pcm(blok: np.ndarray) -> bytes:
    return (np.clip(blok, -1, 1) * 32767).astype(np.int16).tobytes()


def zloz(kawalki: list[tuple[str, str]]) -> tuple[str, str]:
    """Tekst i ten, kto powiedział go najwięcej."""
    ile = collections.Counter()
    for tekst, kto in kawalki:
        ile[kto] += len(tekst.strip()) if kto else 0
    return "".join(t for t, _ in kawalki).strip(), max(ile, key=ile.get, default="") if any(ile.values()) else ""


class Wypowiedz:
    """Jeden strumień do Soniox. Dźwięk dokładamy z wątku ucha, wysyła pętla asyncio w tle, a gotowe kawałki tekstu
    czekają w kolejce segmenty: ("<end>" albo "<fin>", tekst, w której milisekundzie dźwięku padło pierwsze słowo, kto mówi). Ucho nigdy
    nie stoi w miejscu, czekając na sieć."""

    def __init__(self, rozp: "Rozpoznawanie", gwar: bool = False):
        self.petla, self.gwar = rozp.petla, gwar
        self.kolejka: asyncio.Queue = asyncio.Queue()
        self.segmenty: queue.Queue = queue.Queue()
        self.hipoteza = ""  # bieżący kawałek razem ze słowami, których Soniox nie jest jeszcze pewny
        self.mowca = ""     # czyj to głos: Soniox numeruje mówiących w ramach jednego połączenia
        self.otwarte = False   # dopóki połączenie się otwiera, Soniox nie ma na co odpowiadać
        self.przerobione = 0.0  # tyle sekund dźwięku Soniox już przesłuchał; mówi o tym co najmniej co 1,1 s, także w ciszy i w hałasie (25.12.2026)
        self.surowe: collections.deque = collections.deque(maxlen=60)  # do sprawdzenia, czemu wynik był pusty
        self.wynik = asyncio.run_coroutine_threadsafe(self._sesja(rozp), self.petla)

    def dodaj(self, blok: np.ndarray):
        self.petla.call_soon_threadsafe(self.kolejka.put_nowait, pcm(blok))

    def dokoncz(self, wczesnie: bool = False):
        """Prosi o resztę tekstu teraz; odpowiedzią jest segment „<fin>”. Strumień działa dalej. wczesnie: zdanie może jeszcze trwać
        (dla Soniox to ta sama prośba, różnicę zna tylko ucho)."""
        self.petla.call_soon_threadsafe(self.kolejka.put_nowait, json.dumps({"type": "finalize"}))

    def porzuc(self):
        self.wynik.cancel()

    def blad(self) -> BaseException | None:
        if not self.wynik.done():
            return None
        return ConnectionError("porzucony") if self.wynik.cancelled() else self.wynik.exception()

    async def _sesja(self, rozp: "Rozpoznawanie"):
        ws = await rozp.polaczenie()
        self.otwarte = True
        try:
            await ws.send(json.dumps(konfiguracja(rozp.slowa()) | (W_HALASIE if self.gwar else {})))

            async def wysylaj():
                while True:
                    await ws.send(await self.kolejka.get())

            nadawca = asyncio.create_task(wysylaj())
            pewne: list[tuple[str, str]] = []   # kawałki słów i kto je powiedział
            najdluzsza, od = ("", ""), None
            try:
                async for wiad in ws:
                    o = json.loads(wiad)
                    self.surowe.append(o)
                    if o.get("error_code"):
                        raise RuntimeError(f"{o['error_code']} {o.get('error_message', '')}")
                    self.przerobione = max(self.przerobione, o.get("total_audio_proc_ms", 0) / 1000)
                    niepewne: list[tuple[str, str]] = []
                    for t in o.get("tokens", []):
                        if t["text"] in ("<end>", "<fin>"):
                            # słowa, które były w hipotezie, a z wyniku zniknęły, są lepsze niż nic
                            slowa, kto = zloz(pewne)
                            slowa, kto = (slowa, kto) if slowa else najdluzsza
                            self.segmenty.put((t["text"], slowa, od, kto))
                            pewne, najdluzsza, od = [], ("", ""), None
                            continue
                        if not zloz(pewne + niepewne)[0]:   # pierwsze słowo; w następnej wiadomości Soniox potrafi je przesunąć
                            od = t.get("start_ms")
                        (pewne if t.get("is_final") else niepewne).append((t["text"], str(t.get("speaker") or "")))
                    self.hipoteza, self.mowca = zloz(pewne + niepewne)
                    najdluzsza = (self.hipoteza, self.mowca) if self.hipoteza else najdluzsza
            finally:
                nadawca.cancel()
            raise ConnectionError("połączenie zamknięte przed końcem tekstu")
        finally:
            # zamykanie połączenia trwa nawet ponad sekundę; wynik nie może na nie czekać
            w_tle(zamknij(ws))


async def zamknij(ws):
    try:
        await ws.send("")
        await ws.close()
    except Exception:  # noqa: BLE001  (połączenie mogło już paść; i tak je porzucamy)
        pass


W_TLE: set = set()  # zadania w tle, trzymane, żeby nie zniknęły przed końcem


def w_tle(praca):
    zadanie = asyncio.ensure_future(praca)
    W_TLE.add(zadanie)
    zadanie.add_done_callback(W_TLE.discard)
    return zadanie


class BrakSieci(Exception):
    """Nie udało się połączyć mimo kilku prób: następna od razu po nich nic nie da."""


def czemu(blad: BaseException) -> str:
    """Co jest nie tak, słowami. Kod przychodzi w wiadomości („402 …”) albo, gdy Soniox odmawia już przy łączeniu, w odpowiedzi serwera."""
    kod = str(getattr(getattr(blad, "response", None), "status_code", "") or str(blad)[:3])
    return {"402": t("na koncie Soniox skończyły się środki"), "401": t("Soniox nie przyjmuje mojego klucza")}.get(kod, t("brak połączenia z rozpoznawaniem mowy"))


class Rozpoznawanie:
    """Połączenia z Soniox. Samo łączenie trwa 0,4-1,8 s, czyli dłużej niż krótkie „tak”, więc jedno połączenie czeka
    w zapasie. Nic przez nie nie leci, dopóki ktoś nie zacznie mówić."""

    def __init__(self, slowa=lambda: None):
        self.slowa = slowa   # pytane przy każdej wypowiedzi, więc nazwy z okna otwartego przed chwilą też tu są
        self.adres, self.klucz = serwer()
        if not self.klucz:
            raise RuntimeError("brak SONIOX_API_KEY w środowisku")
        self.tls = ssl.create_default_context()
        self.zapas: asyncio.Task | None = None
        self.zapas_od = 0.0
        self.uzyte = time.time()
        self.petla = asyncio.new_event_loop()
        threading.Thread(target=self.petla.run_forever, name="soniox", daemon=True).start()
        self.petla.call_soon_threadsafe(priorytet.wazny)
        asyncio.run_coroutine_threadsafe(self._pilnuj_zapasu(), self.petla)

    def zacznij(self, gwar: bool = False) -> Wypowiedz:
        """gwar: w pokoju nie ma ani chwili ciszy, więc koniec zdania niech poznaje Soniox."""
        self.uzyte = time.time()
        return Wypowiedz(self, gwar)

    async def _polacz(self):
        import websockets
        return await websockets.connect(self.adres, additional_headers={"Authorization": f"Bearer {self.klucz}"},
                                        ssl=self.tls, open_timeout=3)

    def _przygotuj(self):
        self.zapas, self.zapas_od = asyncio.ensure_future(self._polacz()), time.time()
        self.zapas.add_done_callback(lambda z: z.cancelled() or z.exception())  # błąd wyjdzie przy użyciu

    async def polaczenie(self):
        zapas, self.zapas = self.zapas, None
        try:
            if zapas is not None and time.time() - self.zapas_od < ZAPAS_S + 5:   # starsze przespało sen Maca i Soniox je dawno zamknął
                ws = await zapas
                if ws.close_code is None:
                    return ws
            elif zapas is not None:
                self._zamknij_zapas(zapas)
        except Exception:  # noqa: BLE001  (zapas się nie otworzył: zwykłe połączenie pokaże prawdziwy błąd)
            pass
        finally:
            self._przygotuj()
        do = time.time() + BEZ_SIECI_S
        while True:
            try:
                return await self._polacz()
            except OSError as blad:
                if time.time() > do:
                    raise BrakSieci(f"{type(blad).__name__} {blad}") from blad
                await asyncio.sleep(0.3)

    def _zamknij_zapas(self, zapas: asyncio.Task):
        if zapas.done() and not zapas.cancelled() and zapas.exception() is None:
            w_tle(zapas.result().close())

    async def _pilnuj_zapasu(self):
        while True:
            czynne = time.time() - self.uzyte < ZAPAS_CZYNNY_S
            if self.zapas is None and czynne:
                self._przygotuj()
            elif self.zapas is not None and time.time() - self.zapas_od > ZAPAS_S:
                stary, self.zapas = self.zapas, None
                if czynne:
                    self._przygotuj()
                self._zamknij_zapas(stary)
            await asyncio.sleep(1)


def zapisz_puste(nagranie: list[np.ndarray], surowe) -> str:
    """Nagranie i surowe odpowiedzi Soniox, żeby dało się sprawdzić, czy naprawdę nie było tam słów."""
    try:
        PUSTE.mkdir(parents=True, exist_ok=True)
        nazwa = f"{time.strftime('%y%m%d-%H%M%S')}{int(time.time() * 1000) % 1000:03d}"   # z rokiem, bo sprzątanie idzie po nazwach
        with wave.open(str(PUSTE / f"{nazwa}.wav"), "wb") as plik:
            plik.setnchannels(1)
            plik.setsampwidth(2)
            plik.setframerate(PROBKOWANIE)
            plik.writeframes(b"".join(pcm(b) for b in nagranie))
        (PUSTE / f"{nazwa}.json").write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in surowe), encoding="utf-8")
        for stary in sorted(PUSTE.glob("*.wav"))[:-PUSTE_ILE]:
            stary.unlink(missing_ok=True)
            stary.with_suffix(".json").unlink(missing_ok=True)
        return nazwa
    except OSError:
        return ""


WYCISZONA = object()  # zamiast bloku dźwięku: mikrofon właśnie zgasł


class Mikrofon:
    """Dźwięk z mikrofonu, który da się naprawdę wyłączyć. Wyciszony mikrofon jest zamknięty, a nie pomijany: macOS gasi
    pomarańczową kropkę, a słuchawki Bluetooth wracają do pełnej jakości dźwięku."""

    def __init__(self, wyciszony, otworz, na_zmiane):
        self.wyciszony, self.otworz, self.na_zmiane = wyciszony, otworz, na_zmiane
        self.strumien, self.bloki, self.ostatni = None, queue.Queue(), 0.0
        self.slucha = None  # ostatnio zgłoszone; None: jeszcze nic

    def _zglos(self, slucha: bool):
        if slucha != self.slucha:
            self.slucha = slucha
            self.na_zmiane(slucha)

    def blok(self):
        """Następne 30 ms. Wyciszona oddaje raz WYCISZONA, a potem czeka, aż ktoś ją odciszy."""
        while True:
            if self.wyciszony.value:
                grala, self.strumien = self.strumien, None
                if grala is not None:
                    grala.close()
                self._zglos(False)
                if grala is not None:
                    return WYCISZONA
                time.sleep(0.02)
                continue
            if self.strumien is None:
                self.bloki = queue.Queue()  # spóźniony dźwięk ze starego strumienia trafi do starej kolejki
                self.strumien, self.ostatni = self.otworz(self.bloki.put), time.monotonic()   # ten zegar stoi, gdy Mac śpi
                self.slucha = True
            try:
                blok = self.bloki.get(timeout=0.1)
                self.ostatni = time.monotonic()
                return blok
            except queue.Empty:
                if time.monotonic() - self.ostatni > STANAL_S:
                    print("  (ucho: mikrofon zamilkł, otwieram go jeszcze raz)")
                    self.strumien.close()
                    self.strumien = None


def przetwarzaj(nastepny_blok, wyjscie, wyciszenie_do, rozp: Rozpoznawanie, cisza_konca_s: float = CISZA_KONCA_S, dosc=None, strojenie=None):
    """Wycinanie wypowiedzi z ciągłego dźwięku. nastepny_blok() zwraca kolejne 30 ms (z mikrofonu albo z pliku w teście)
    albo WYCISZONA, gdy mikrofon właśnie zgasł. dosc.value: kiedy Sowa ostatnio dała znać, że to, co usłyszała, wystarczy.
    strojenie: trzy liczby z suwaków w notchu (próg, ile razy ponad szum, cierpliwość), czytane co blok, więc suwak działa od razu, bez restartu ucha."""
    prog_mowy, nad_szumem, pelne_s, urwane_s = PROG_MOWY, NAD_SZUMEM, CISZA_PELNE_S, CISZA_URWANE_S
    cierpliwa = False                     # suwak przesunięty: ma poczekać dłużej, więc ani Soniox, ani „to już całe polecenie” nie kończą zdania wcześniej
    # Pierwsza sekunda: poziom szumu w pokoju.
    probki, pierwsze = [], collections.deque()
    while len(probki) < PROBKOWANIE // BLOK:
        if (blok := nastepny_blok()) is WYCISZONA:   # jak niżej: to, co padło przed wyciszeniem, przepada
            probki.clear()
            pierwsze.clear()
            continue
        probki.append(np.sqrt(np.mean(blok ** 2)))
        pierwsze.append(blok)
    szum = float(np.median(probki))
    if szum > prog_mowy:   # kto klika notch, mówi od razu: szum to najcichsze chwile tej sekundy, a jej dźwięk jest początkiem zdania
        szum = min(float(np.percentile(probki, 20)), prog_mowy)
    else:
        pierwsze.clear()
    zera = 0                              # ile bloków z rzędu to same zera
    wyjscie.put(("gotowe", szum))

    przed = collections.deque(maxlen=round(PRZED_S / BLOK_S))
    zapas = 0                             # ile bloków sprzed startu mowy jest w nagraniu
    bez_slow = 0                          # bloki, odkąd Soniox nie słyszy żadnego słowa
    nagranie: list[np.ndarray] = []       # od początku bieżącego kawałka, na wypadek zerwanego połączenia
    strumien: Wypowiedz | None = None     # None: nikt nie mówi
    glosnych = cichych = 0                # bloki pod rząd
    dokanczam = 0                         # ile bloków czekamy na <fin>; 0, gdy o nie nie prosiliśmy
    krotkie = False                       # dźwięk był krótki jak stuknięcie i Soniox już o niego zapytany
    slyszane = ""                         # ostatnio zgłoszone „slychac”
    proba = 1
    wstrzymane = ""                       # początek zdania urwanego w połowie
    czeka = 0                             # ile bloków minęło od wstrzymania
    odpoczynek = 0                        # po nieudanej wypowiedzi: bez sieci hałas w pokoju łączyłby się w kółko
    zapytane = 0                          # w tej ciszy: 0 jeszcze nie, 1 w ciemno, 2 gdy słychać już słowa
    od_prosby: int | None = None          # ile bloków temu była ostatnia wczesna prośba
    zgloszone = 0.0                       # kiedy Sowa dowiedziała się o pełnym tekście, który tu trzymamy
    cicho = False                         # czy wie też, że od tamtej pory jest cicho
    od_calego: int | None = None          # ile bloków temu padło pierwsze zdanie, które brzmiało na całe
    mowil = ""                            # czyim głosem padło wstrzymane
    # trzy chwile na zegarze strumienia: kiedy umilkł głos, o którego słowa pytają kolejne wczesne prośby, kiedy padło ostatnie słowo
    # wstrzymanego i dokąd sięga ostatnia prośba. Dźwięku po niej Soniox nie odda, dopóki ktoś o niego nie zapyta.
    prosby: collections.deque = collections.deque()
    koniec_slow = zapytano_do = 0
    pytane = 0                            # kiedy umilkł głos, o którego słowa pyta prośba kończąca zdanie
    ucichl = 0                            # kiedy umilkł, zanim ostatnio wrócił
    oddane = False                        # czy z tego strumienia wyszło już jakieś zdanie
    nadrabia = False                      # nowe połączenie przerabia nagranie sprzed zerwania: jego <end> to pauzy w środku, a nie koniec
    uratowane, uratowane_do = "", 0       # początek zdania sprzed zerwanego połączenia, na wypadek drugiego, i koniec jego ostatniego słowa
    bylo = 0                              # ile znaków było słychać do zerwania: gdy nowe połączenie odda więcej, naprawa się udała
    zywa = ""                             # ostatnia hipoteza: dopóki się zmienia, Soniox odpowiada
    zwloka = 7                            # po ilu blokach Soniox odpowiedział na ostatnią wczesną prośbę
    stoi = 0                              # od ilu bloków hipoteza się nie zmienia
    spokoj = od_ciszy = 0                 # ile bloków trwa cisza i ile temu ostatnio trwała 0,18 s: liczone zawsze, także gdy nikt nie mówi
    gwar = False                          # w tym strumieniu końca zdań pilnuje Soniox, bo ciszy w pokoju nie ma
    wrocil = 0                            # ile bloków temu głos wrócił po pauzie; 0, gdy od ostatniego zdania pauzy nie było
    wyslane = 0                           # ile bloków dostał ten strumień: jego zegar
    od_slowa: int | None = None           # kiedy na tym zegarze padło pierwsze słowo zdania, w ms

    def ile(bloki: int) -> float:
        return bloki * BLOK_S

    def niecierpliwa() -> float:
        """0: pierwsze całe zdanie dopiero padło, 1: minęło już tyle, że dalszy ciąg to raczej rozmowa w pokoju."""
        return min(1.0, max(0.0, (ile(od_calego or 0) - CIERPLIWA_DO_S) / (NIECIERPLIWA_OD_S - CIERPLIWA_DO_S)))

    def wszystko() -> bool:
        """O każdy dźwięk ktoś już zapytał i na żadną odpowiedź nie czekamy: można zamykać."""
        return not prosby and wyslane - cichych <= zapytano_do

    def popros(mowa_do: int, slow: int | None = None):
        """Wczesna prośba o tekst: jej <fin> nie kończy zdania. mowa_do: kiedy na zegarze strumienia umilkł głos, o ile Soniox nie odda więcej
        słów, niż było słychać (slow): wtedy stanęła sieć, a nie mowa."""
        nonlocal od_prosby, zapytano_do
        od_prosby, zapytano_do = 0, wyslane
        prosby.append((mowa_do, wyslane, slow))
        strumien.dokoncz(wczesnie=True)

    def od_nowa():
        """Nowe połączenie dostaje całe nagranie jeszcze raz."""
        nonlocal strumien, gwar, wyslane, od_slowa, zapytane, zapytano_do
        gwar = ile(od_ciszy) > GWAR_S
        strumien = rozp.zacznij(gwar)
        for b in nagranie:
            strumien.dodaj(b)
        wyslane, od_slowa, zapytane, zapytano_do = len(nagranie), None, 0, 0
        prosby.clear()

    def ktos_inny(kto: str | None) -> bool:
        """Po całym zdaniu odezwał się cudzy głos. Zdania urwanego w połowie to nie zamyka: jego autor zaraz dokończy."""
        return bool(kto and mowil and kto != mowil and wstrzymane) and not urwane(wstrzymane)

    def trzymaj(tekst: str, kto: str | None, do: int):
        nonlocal wstrzymane, czeka, slyszane, zgloszone, od_calego, mowil, koniec_slow
        wstrzymane, czeka, slyszane, zgloszone = tekst, 0, tekst, time.time()
        mowil, koniec_slow = mowil or kto or "", do
        if od_calego is None and not urwane(tekst):
            od_calego = 0
        wyjscie.put(("slychac", tekst, True))

    def oddaj(tekst: str, do: int, dalej: bool = False):
        """do: kiedy na zegarze strumienia padło ostatnie słowo tekstu. dalej: ktoś mówi dalej. Bez tego znaku „Tak. Czekaj!” byłoby dla Sowy
        samym „Tak.”, więc idzie też wtedy, gdy głos po pauzie wrócił, a Soniox jeszcze nie powiedział, czy to były słowa."""
        nonlocal wrocil, od_slowa, uratowane, od_calego, mowil, proba, bylo, oddane
        glos = wyslane - cichych
        nieznane = wrocil and glos > do and (prosby or glos > zapytano_do)
        nieprzesluchane = strumien.przerobione < ile(wyslane - wrocil) + STOI_S   # stanęła sieć; w muzyce Soniox przesłuchał już dość, żeby wiedzieć, że słów nie ma
        if dalej or nieznane and (ile(cichych) >= 0.15 or ile(wrocil - zwloka) <= WROCIL_S or nieprzesluchane):
            wyjscie.put(("dalej",))
        dlugosc = ile(len(nagranie)) if od_slowa is None else max(0.0, ile(do) - od_slowa / 1000)
        wrocil, od_slowa, uratowane, od_calego, mowil = 0, None, "", None, ""
        proba, bylo, oddane = 1, 0, True   # następne zdanie ma swoje próby
        wyjscie.put(("tekst", tekst, time.time() - ile(wyslane - do), ile(wyslane - do), dlugosc))

    def oddaj_przed_cudzym():
        """Polecenie skończyło się przed cudzym głosem: razem z nim nie idą ani jego słowa, ani czas."""
        nonlocal wstrzymane, slyszane, nagranie
        cudze = max(0, wyslane - koniec_slow)
        # po zerwanym połączeniu poleci jeszcze raz tylko to, co cudze: od chwili tuż za ostatnim słowem polecenia
        nagranie, reszta = nagranie[:len(nagranie) - cudze], nagranie[-max(1, cudze - CISZA_WCZESNA + 1):]
        oddaj(wstrzymane, koniec_slow, dalej=True)   # gdyby Soniox się pomylił i to był dalszy ciąg, groźny krok na niego poczeka
        wstrzymane, slyszane, nagranie = "", "", reszta

    while True:
        blok = pierwsze.popleft() if pierwsze else nastepny_blok()
        if blok is None:  # koniec pliku w teście
            return
        if blok is WYCISZONA:  # zdanie urwane wyciszeniem przepada: kto wycisza, nie chce być słyszany
            if strumien is not None:
                strumien.porzuc()
                strumien = None
            glosnych = od_ciszy = 0
            przed.clear()
            continue
        if time.time() < wyciszenie_do.value:  # agent właśnie mówi przez głośnik
            if strumien is not None:
                strumien.porzuc()
                strumien = None
            glosnych = 0
            continue
        rms = float(np.sqrt(np.mean(blok ** 2)))
        zera = 0 if rms else zera + 1
        if zera == round(SAME_ZERA_S / BLOK_S):
            wyjscie.put(("blad", t("Mikrofon oddaje samą ciszę, więc nic nie słyszę: zamknięta klapa, wyciszone słuchawki albo brak zgody na mikrofon.")))
        if strojenie is not None:
            prog_mowy, nad_szumem, cisza_konca_s = strojenie[:]
            dluzej = cisza_konca_s - CISZA_KONCA_S
            pelne_s, urwane_s, cierpliwa = max(0.5, CISZA_PELNE_S + dluzej), max(1.2, CISZA_URWANE_S + dluzej), dluzej > 0.1
        glosno = rms >= max(szum * min(2.0, nad_szumem / 1.1), prog_mowy * 0.6)
        spokoj = 0 if glosno else spokoj + 1
        od_ciszy = 0 if spokoj >= CISZA_WCZESNA else od_ciszy + 1

        if strumien is None:
            przed.append(blok)
            prog = max(szum * nad_szumem, prog_mowy)
            glosnych = glosnych + 1 if rms > prog else 0
            if odpoczynek:
                odpoczynek -= 1
                glosnych = 0
            if rms < prog:
                szum = 0.995 * szum + 0.005 * rms
            if glosnych >= 3:
                cichych, dokanczam, proba, wstrzymane = 0, 0, 1, ""
                slyszane, krotkie, wrocil, oddane = "", False, 0, False
                zapytane, od_prosby, zgloszone, cicho, uratowane, od_calego = 0, None, 0.0, False, "", None
                mowil, koniec_slow, nadrabia, bylo, zywa, stoi = "", 0, False, 0, "", 0
                nagranie = list(przed)
                zapas, bez_slow = len(przed) - glosnych, 0
                od_nowa()
                wyjscie.put(("mowa", time.time()))
            continue

        nagranie.append(blok)
        strumien.dodaj(blok)
        wyslane += 1
        if len(nagranie) % 3 == 0:
            wyjscie.put(("poziom", min(1.0, rms / 0.08)))
        bez_slow = 0 if strumien.hipoteza or wstrzymane or not strumien.otwarte else bez_slow + 1   # bez połączenia nikt nie wie, czy to słowa
        if ile(bez_slow) > BEZ_SLOW_S:  # bez tego po otwarciu klapy albo włączeniu wiatraka „mowa” nie kończyłaby się nigdy
            szum = 0.99 * szum + 0.01 * rms
            if not gwar and ile(od_ciszy) > GWAR_S and not dokanczam and not prosby:   # a następne polecenie padnie już w tym hałasie
                strumien.porzuc()
                od_nowa()
        if glosno and cichych >= PAUZA:
            wrocil, ucichl = 1, wyslane - 1 - cichych
        else:
            wrocil += bool(wrocil)
        cichych = 0 if glosno else cichych + 1
        czeka += 1
        dokanczam += bool(dokanczam)
        od_prosby = None if od_prosby is None else od_prosby + 1
        od_calego = None if od_calego is None else od_calego + 1
        koniec = False

        stoi += 1
        if strumien.hipoteza != zywa or not strumien.segmenty.empty():
            zywa, stoi, dokanczam = strumien.hipoteza, 0, min(dokanczam, 1)   # tekst przychodzi, więc nie ma na co się niecierpliwić
        elif not strumien.otwarte:
            dokanczam = min(dokanczam, 1)   # na otwarcie połączenia jest osobny limit (BEZ_SIECI_S)
        # połączenie padło albo nie odpowiada: całe nagranie jeszcze raz nowym, Soniox przyjmuje je szybciej niż w tempie mowy
        blad = strumien.blad() or (TimeoutError("brak odpowiedzi") if ile(dokanczam) > LIMIT_SONIOX_S else None)
        if blad is not None:
            strumien.porzuc()
            ponow = proba < (1 if isinstance(blad, BrakSieci) else 2 if isinstance(blad, (TimeoutError, RuntimeError)) else ZERWAN)
            print(f"  (ucho: Soniox {type(blad).__name__} {str(blad)[:80]}"
                  f"{', próbuję jeszcze raz' if ponow else ', wypowiedź przepadła'})")
            if ponow:
                proba, bylo, zywa = proba + 1, max(bylo, len(sklej(wstrzymane, strumien.hipoteza))), ""
                if len(wstrzymane) > len(uratowane):
                    uratowane, uratowane_do = wstrzymane, koniec_slow - (wyslane - len(nagranie))
                wstrzymane, od_prosby = "", 0   # całe nagranie idzie jeszcze raz, więc i ten początek przyjdzie drugi raz
                # nowe połączenie numeruje głosy i liczy czas od nowa, i o resztę trzeba je zapytać jeszcze raz
                mowil, od_calego, nadrabia = "", None, True
                od_nowa()
                if dokanczam:
                    dokanczam, zapytano_do, pytane = 1, wyslane, wyslane - cichych
                    strumien.dokoncz()
            else:
                # Początek zdania mamy. Gdy ktoś mówił dalej, Sowa musi to wiedzieć: „Tak. (oddech) Ale najpierw popraw tytuł.” to nie zgoda.
                poczatek, do, przepadlo = max((uratowane, uratowane_do, wyslane - cichych > uratowane_do),
                                              (wstrzymane, koniec_slow, nadrabia or wyslane - cichych > koniec_slow), key=lambda x: len(x[0]))
                if poczatek:
                    oddaj(poczatek + f" {NIE_DOTARL}" * przepadlo, do)
                if przepadlo or not poczatek:
                    wyjscie.put(("blad", t("Nie usłyszałam: {powod}.", powod=czemu(blad))))
                strumien, glosnych, odpoczynek = None, 0, int(PRZERWA_PO_BLEDZIE_S / BLOK_S)
                przed.clear()
            continue

        while not koniec and not strumien.segmenty.empty():
            znak, nowy, *reszta = strumien.segmenty.get()
            od, kto = (*reszta, None, None)[:2]
            if OBCY_ALFABET.fullmatch(nowy):
                nowy = ""
            wczesny = znak == "<fin>" and bool(prosby)
            # do której chwili sięgają te słowa: <fin> do głosu sprzed prośby, a <end> do pauzy, po której głos mógł już wrócić
            objete = zapytano_do   # <fin> obejmuje wszystko do swojej prośby
            if wczesny:
                do, objete, slow = prosby.popleft()
                if slow and len(nowy.split()) > slow:
                    do, slow = objete, None   # stała sieć, a nie mowa
                zwloka = wyslane - objete
            else:
                do = pytane if znak == "<fin>" else ucichl if wrocil and ile(wrocil - zwloka) <= WROCIL_S else wyslane - cichych
            do = do if nowy else koniec_slow
            if nowy and ktos_inny(kto):
                oddaj_przed_cudzym()
            if nowy:
                bez_slow = 0
                od_slowa = od if od_slowa is None else od_slowa
            tekst = sklej(wstrzymane, nowy)
            nadrabia = nadrabia and znak != "<fin>"
            nieoddane = max(1, wyslane - objete) if znak == "<fin>" else 17   # po zerwaniu tylko tyle ostatnich bloków leci drugi raz: <end> przychodzi pół sekundy po słowie
            if wczesny and not (nowy and ile(od_calego or 0) >= KAZDY_ODDECH_OD_S and not urwane(tekst)):
                if nowy:  # wszystko, co padło do tej chwili; o końcu zdania zdecyduje cisza
                    trzymaj(tekst, kto, do)
                    czeka = wyslane - do if slow else 0   # w hałasie cisza to czas bez nowych słów, a część już minęła
                elif krotkie and not tekst and not strumien.hipoteza and ile(cichych) >= CISZA_KROTKIE_S and wszystko():
                    wyjscie.put(("cisza", oddane))  # to naprawdę było stuknięcie
                    koniec = True
                    break
                continue
            if znak == "<fin>":
                dokanczam *= wczesny
            elif tekst and (nadrabia or od_prosby is not None and ile(od_prosby - zwloka) < PO_PROSBIE_S and ile(len(nagranie)) < DLUGO_S and niecierpliwa() < 1):
                if nowy:
                    trzymaj(tekst, kto, do)
                continue   # sami wywołaliśmy ten znacznik albo to dopiero początek nagrania po zerwaniu: o końcu zdecyduje cisza
            if nowy and urwane(tekst):
                wstrzymane, czeka, mowil, koniec_slow = tekst, 0, mowil or kto or "", do
                continue
            if cierpliwa and znak == "<end>" and tekst and ile(cichych) < pelne_s:
                if nowy:   # Soniox uznał, że to koniec, a użytkownik prosił, żeby poczekać jeszcze chwilę
                    trzymaj(tekst, kto, do)
                continue
            if nowy or znak == "<end>" and tekst and not urwane(tekst):
                oddaj(tekst, do, dalej=znak == "<fin>" and wyslane - cichych > objete)   # po podziale długiej mowy też ktoś mówi dalej
                wstrzymane = slyszane = ""
                koniec = ile(cichych) >= 0.15 and wszystko()
                nagranie = nagranie[-nieoddane:]  # ktoś mówi dalej: strumień zostaje, a kawałek liczymy od nowa
            elif znak == "<fin>" and not tekst:
                koniec = ile(cichych) >= 0.15 and wszystko()
                if koniec and oddane:   # po zdaniu był jeszcze jakiś dźwięk, ale bez słów
                    wyjscie.put(("cisza", True))
                elif koniec:
                    wyjscie.put(("puste", ile(len(nagranie)), zapisz_puste(nagranie, strumien.surowe)))
                else:
                    nagranie = nagranie[-nieoddane:]
        if proba > 1 and len(sklej(wstrzymane, strumien.hipoteza)) > bylo:
            proba = 1   # nowe połączenie zaszło dalej niż poprzednie: naprawa się udała, a następne zerwanie to nowa sprawa

        if not koniec and not dokanczam:
            hipoteza = strumien.hipoteza
            cudza = ktos_inny(strumien.mowca)
            if cudza and len(hipoteza.split()) > 1:   # po jednym słowie Soniox jeszcze zmienia zdanie
                oddaj_przed_cudzym()
                cudza = False
            razem = sklej(wstrzymane, hipoteza)
            if hipoteza and razem != slyszane and not cudza:
                slyszane = razem
                wyjscie.put(("slychac", razem, False))
            if wyslane - cichych > zapytano_do:   # od ostatniej prośby ktoś coś powiedział
                zapytane = 0
            if cichych < CISZA_WCZESNA:
                cicho = False
                if hipoteza and ile(stoi) >= STOI_S and not prosby:
                    popros(wyslane - stoi, len(hipoteza.split()))
            elif zapytane < (2 if hipoteza and not prosby else 1):
                # krótkie słowo („Dalej”, „Zapisz”) trafia do hipotezy dopiero po tej chwili, więc pytamy i bez niej, a gdy się pokaże, jeszcze raz
                zapytane = 2 if hipoteza else 1
                popros(wyslane - cichych)
            if wstrzymane and not hipoteza:
                if not cicho and ile(cichych) >= CISZA_CICHO_S:
                    cicho = True
                    wyjscie.put(("cicho", wstrzymane))
                # dalszego ciągu nie będzie. Drugi czas liczy się od tekstu, bo przy stukaniu w klawisze albo muzyce w tle cisza może nigdy nie nadejść;
                # słowa, które padły przed upływem pierwszego, widać już wtedy w hipotezie
                pelna = pelne_s - (pelne_s - CISZA_NAJKROTSZA_S) * niecierpliwa()
                cisza, najdluzej = (urwane_s, urwane_s + 1) if urwane(wstrzymane) else (pelna, pelna + 0.1)
                # Głos wrócił, a jeszcze nie wiadomo, co powiedział: „Tak. (0,3 s) Ale najpierw popraw tytuł”, „Wyślij to Ani. (0,8 s) Jutro.”
                nieznane = bool(prosby) or wrocil > 0 and wyslane - cichych > zapytano_do
                od_razu = not cierpliwa and dosc is not None and dosc.value >= zgloszone > 0 and cichych >= CISZA_WCZESNA and not nieznane
                if od_razu or ile(cichych) >= cisza + nieznane * CO_TO_BYLO_S or ile(czeka) >= najdluzej + nieznane * CO_TO_BYLO_S:
                    zostaje = max(1, wyslane - koniec_slow - CISZA_WCZESNA + 1)   # głos mógł już wrócić, a to początek następnego zdania
                    oddaj(wstrzymane, koniec_slow)
                    wstrzymane, koniec = "", cichych >= CISZA_WCZESNA and not nieznane
                    nagranie = nagranie[-zostaje:]
            else:
                if not hipoteza and not krotkie and not prosby and ile(cichych) >= CISZA_KROTKIE_S and ile(len(nagranie) - zapas - cichych) < KROTKIE_S:
                    krotkie = True  # stuknięcie albo szybkie „tak”: po samej długości nie do odróżnienia, więc rozstrzyga Soniox
                    popros(wyslane - cichych)
                elif (ile(cichych) >= cisza_konca_s or ile(len(nagranie)) > (NA_ODDECHU_S if cichych >= PAUZA else NAJDLUZEJ_S)
                      or ile(cichych) >= pelne_s and not urwane(hipoteza)
                      or ile(cichych) >= CISZA_BEZ_SLOW_S and not hipoteza):
                    dokanczam, zapytano_do, pytane = 1, wyslane, wyslane - cichych
                    strumien.dokoncz()
        if koniec:
            strumien.porzuc()
            strumien, glosnych = None, 0
            przed.clear()


def ze_wspolnej(pamiec):
    """Lista nazw od programu głównego. Zapis w połowie: zostaje poprzednia."""
    ostatnia = None

    def slowa():
        nonlocal ostatnia
        ostatnia = slowa_ucha.odczytaj(pamiec) or ostatnia
        return ostatnia
    return slowa


def sluchaj(wyjscie, wyciszenie_do, wyciszony, dosc=None, strojenie=None, slowa=None, cisza_konca_s: float = CISZA_KONCA_S):
    import signal

    import sounddevice as sd

    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl+C obsługuje program główny i to on zamyka ucho
    priorytet.wazny()
    rozp = Rozpoznawanie(ze_wspolnej(slowa)) if slowa is not None else Rozpoznawanie()
    mikrofon = Mikrofon(wyciszony, otworz_mikrofon(sd), lambda slucha: wyjscie.put(("mikrofon", slucha)))
    przetwarzaj(mikrofon.blok, wyjscie, wyciszenie_do, rozp, cisza_konca_s, dosc, strojenie)


def otworz_mikrofon(sd):
    drugi_raz = False

    def otworz(odbierz):
        nonlocal drugi_raz
        if drugi_raz:  # PortAudio zna tylko urządzenia ze startu, a słuchawki mogły w tym czasie dojść albo zniknąć
            sd._terminate()
            sd._initialize()
        drugi_raz = True
        strumien = sd.InputStream(samplerate=PROBKOWANIE, channels=1, blocksize=BLOK, dtype="float32",
                                  callback=lambda dane, *_: odbierz(dane[:, 0].copy()))
        strumien.start()
        return strumien

    return otworz
