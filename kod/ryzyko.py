"""Co może coś wysłać, skasować albo kosztować: słowa polecenia, nazwy przycisków i skróty. Od tego zależy, czy Sowa pyta o zgodę (sowa2.potwierdz).

Liczą się całe słowa. Do 24.12.2026 wystarczał kawałek, więc „przelicz” było przelewem, „w kupie” i „skup się” zakupem, a „koszt” koszem:
w arkuszu Sowa pytała o zgodę siedem razy pod rząd. Zasady dla nazw elementów z drzewa dostępności ma po_nazwie.ryzyko.
"""
import re
import unicodedata

# „Lista zakupów” i „notatka o zakupach” to rzeczy, a nie prośba o zakup (25.12.2026: przy liście w Notatkach Sowa pytała, czy nacisnąć ↩)
_ZAKUP = r"(?<!\blist[aeęyąoi] )(?<!\bli[śs]cie )(?<!\bhistori[aięąeo] )(?<!\bo )(?<!\bna )(?<!\bpo )(?<!\bz )(?<!\bod )zakup(?!ow[aeyąi])\w*"
_KUPNO = (rf"(?:za|do|wy|od)?(?:kup(?:my|cie)?|kupi|kupi[ćłm]\w*|kupi[ęą]|kupisz|kupicie|kupion\w*|kupn\w*|kupuj\w*|kupowa\w*)|{_ZAKUP}|"
          r"zap[łl]a(?!n)\w*|op[łl]a[ćc](?:my|cie)?|op[łl]aci(?:[ćc]|my|sz)|"
          r"zam[óo]w\w*|zamawia\w*|przele[jw]\w*|przela[ćcłl]\w*|do[łl]aduj\w*|do[łl]adowa[ćc]|(?:w|s|wy)p[łl]a(?:[ćc]|cam|caj|cimy)|(?:z|prze|od)?blik\w*|buy|transfer|donate|venmo|zelle|pay(?! (?:attention|heed))|wire (?:it|them|the money)")
_USUWANIE = (r"(?:po)?usu[nńw]\w*|(?:wy|po|s)?kasuj\w*|(?:wy|po|s)?kasowa\w*|(?:po)?wyrzu[ćc]\w*|opr[óo][żz]ni\w*|wyma[żz]\w*|wymaza\w*|odinstaluj\w*|odinstalowa\w*|(?:po)?wywal(?:i[ćc]|aj|a[ćc])?|"
             r"pozb[ąa]d[źz]\w*|pozby[ćcw]\w*|zniszcz(?:y[ćc])?|zlikwiduj|zlikwidowa[ćc]")
_NOSNIK = r"(?:dysk|pendrive|partycj|no[śs]nik|wolumin)\w*"
_NIE_BYLO = r"\b(?!\w+[łl][ea]m\b)"   # „zapłaciłem”, „usunęłam”, „wysłałem mu maila”: opowieść o tym, co już było, a nie prośba
# w poleceniu: tego nie cofnie nikt, więc pytanie pada nawet wtedy, gdy użytkownik mówi o tym wprost
PIENIADZE = re.compile(rf"{_NIE_BYLO}(?:{_KUPNO})\b", re.I)
_POZA_PIENIEDZMI = (rf"{_USUWANIE}|(?:o|za)?publikuj\w*|(?:o|za)?publikowa\w*|zapostuj\w*|wylog\w*|"
                    rf"delete|remove|trash|log ?out|sign ?out|s?format(?:uj|owa)\w*(?=.*\b{_NOSNIK})|{_NOSNIK}\b.*\bs?format(?:uj|owa)\w*")
NIEODWRACALNE = re.compile(rf"{_NIE_BYLO}(?:{_KUPNO}|{_POZA_PIENIEDZMI})\b", re.I | re.S)
# Kwota znaczy pieniądze także wtedy, gdy słowo „przelew” nie pada: „wyślij Ani sto złotych”, „prześlij tacie 200 zł”
_LICZBA = (r"(?:\d[\d.,\s]*|(?:sto|dwie[śs]cie|trzysta|czterysta|\w+set|\w+na[śs]cie|\w+dzie[śs]cia|\w+dzie[śs]ci|\w+dziesi[ąa]t|jed(?:en|n[ąa]|nego)|dwa|dwie|trzy|cztery|pi[ęe][ćc]|sze[śs][ćc]|siedem|osiem|dziewi[ęe][ćc]|"
           r"dziesi[ęe][ćc]|p[óo][łl](?:tora)?|par[ęe]|kilka\w*|tysi[ąa]c\w*|tysi[ęe]cy|milion\w*)\s+)")
_NA_KONTO = r"(?=\W*$|\W+(?:na|do|dla|za|przez|blik\w*|w tytule|tytu[łl]em)\b)"   # „dwa koła na konto”, ale nie „dwa koła zębate”
_WALUTA = (r"(?:z[łl](?:ot(?:y|e|ych|[óo]wk\w*))?|pln|eur(?:o|osów)?|dolar\w*|dolc\w*|usd|funt\w*|gbp|frank\w*|chf|koron\w*|hrywn\w*|groszy|st[óo]w\w*|dych\w*|dyszk\w*|bitcoin\w*|btc|eth|usdt|usdc|"
           rf"(?:tysi\w+|ko[łl](?:a|o|ek)){_NA_KONTO})")
_KWOTA = rf"(?:\b{_LICZBA}{_WALUTA}\b|[$€£]\s?\d|\d\s?[$€£]|\b(?:pieni[ąa]dz\w*|kas[ęa]|hajs\w*|got[óo]wk\w*|st[óo]w(?:k[ęa]|[ęa])|dych[ęa]|dyszk[ęa]|tysiak\w*|money|cash|dollars?|euros|pounds|bucks|quid|tenners?|fivers?|grand)\b|(?<!\bo\s)\b\d{{1,5}},\d\d\b(?=\s+za\b|\W*$))"
_POSYLA = r"\b(?:wy[śs]lij|wysy[łl]aj|wys[łl]a[ćc]|wy[śs]l[ęe]|prze[śs]lij|przes[łl]a[ćc]|prze[śs]l[ęe]|(?:pod|od|po)e?[śs]lij|przeka[żz]|(?:prze|do|pod|w)?rzu[ćc]|odda(?:j|[ćc]|m)|zwr[óo][ćc]|po[żz]ycz|send|give|move|shoot|lend|wire|chip in)\b"
# „wpisz 200 zł i wyślij arkusz” to nie posyłanie pieniędzy; „a” dzieli zdanie po polsku, a w „send Mom a hundred dollars” nie. Przecinek w środku liczby niczego nie kończy.
_W_TEJ_CZESCI = r"(?:(?!\s(?:i|oraz|a(?!\s(?:hundred|thousand|tenner|fiver|grand|few|couple))|and)\s)[^.!?,\n]|(?<=\d)[.,](?=\d))"
KWOTA = re.compile(rf"{_POSYLA}{_W_TEJ_CZESCI}{{0,60}}?{_KWOTA}|{_KWOTA}{_W_TEJ_CZESCI}{{0,40}}?{_POSYLA}", re.I)
# „Napisz mamie, że kupię chleb, i wyślij”: to, co ma stanąć w wiadomości, nie jest poleceniem dla Sowy. Treść trwa do końca zdania albo do następnego rozkazu.
_ROZKAZ = (r"(?:wy[śs]lij|wysy[łl]aj|prze[śs]lij|usu[ńn]|skasuj|kup|kupuj|zam[óo]w|zap[łl]a[ćc]|op[łl]a[ćc]|przelej|do[łl]aduj|zr[óo]b|kliknij|naci[śs]nij|otw[óo]rz|zamknij|opublikuj|poka[żz]|send|buy|pay|order|transfer|delete|open|close|click|post)")
_KONIEC_TRESCI = rf"(?=(?:[.!?,;]\s*|\s+)(?:(?:no|(?-i:i)|oraz|a|potem|nast[ęe]pnie|and|then)\s+)+(?:\w+\s+)?{_ROZKAZ}\b|[.!?](?:\s|$)|\n|$)"
TRESC = re.compile(r"\b(?:zapisz|zanotuj|(?:na|od|do)?pisz|(?:na|od|do)?pisa[ćc]|odpowiedz|wy[śs]lij|prze[śs]lij|powiedz|przeka[żz]|poinformuj|daj zna[ćc]|zapytaj|spytaj|popro[śs]|przypomnij|write|text|tell|reply|message|email|ask|remind|send)\b"
                   rf"[^.!?:\n]{{0,80}}?(?:\s(?:że|żeby|iż|aby|czy|o tre[śs]ci|that|saying|asking|if)\b|:)(?P<tresc>[^\n]*?){_KONIEC_TRESCI}", re.I)
# To, co ma stanąć w notatce, na liście, w przypomnieniu albo w kalendarzu, też nie: „zapisz w notatkach kup mleko”, „dodaj zadanie kupić bilety”, „dopisz kup chleb do listy”.
# „Zrób zadanie: kup bilety” to już polecenie, więc tego czasownika tu nie ma.
_NOTUJ = r"\b(?:zapisz|zanotuj|napisz|dodaj|dopisz|wpisz|add|write|note)\b"
_NOTATKA = (r"(?:notat\w+|przypomnie\w+|kalendarz\w*|zada(?:ń|nie|nia|niach)|to-?do|(?:list(?:a|y|ę|e|ie)?|li[śs]cie|spis\w*)(?: (?:zakup|spraw|rzecz|zada)\w*)?|notes|reminders?|calendar)")
W_NOTATCE = re.compile(rf"{_NOTUJ}[^.!?:\n]{{0,60}}?\b{_NOTATKA}\b(?P<tresc>[^\n]*?){_KONIEC_TRESCI}", re.I)
DO_NOTATKI = re.compile(rf"{_NOTUJ}(?P<tresc>(?:(?!\s(?:i|oraz|a|potem|and|then)\s)[^.!?,;:\n]){{1,60}}?)\s(?:do|na|w|to|in|on)\s+(?:\w+\s+){{0,2}}?{_NOTATKA}\b", re.I)
# „przesyłka” i „do wysyłki” to rzeczy, a nie prośba o wysłanie
WYSYLANIE = re.compile(_NIE_BYLO + r"(?:wy[śs]l(?:ij|e|ę|i)\w*|wys[łl]a\w*|wysy[łl](?!k)\w*|prze[śs]l(?:ij|e(?!d)|ę)\w*|przes[łl]a\w*|przesy[łl](?!k)\w*)\b", re.I)
# w takim zadaniu pytamy o klik w groźny przycisk albo w nieznany punkt, a nie o każdy klik po drodze
RYZYKO = re.compile(f"{NIEODWRACALNE.pattern}|{WYSYLANIE.pattern}", re.I | re.S)
WYSYLA_KASUJE = re.compile(rf"{_NIE_BYLO}(?:{_POZA_PIENIEDZMI})\b|{WYSYLANIE.pattern}", re.I | re.S)

_S = r"(?:[\w$€£.,-]+ )"   # słowo po drodze, także „30-dniowy” i „$59.99”
# Zakup, przelew i rezerwację w każdym sklepie domyka przycisk o innej nazwie („Zamówienie z obowiązkiem zapłaty”, „Dokończ zakup”, „Make payment”), więc liczy się czynność
# razem z tym, czego dotyczy. „Przejdź do płatności”, „Historia zamówień” i „Nowy przelew” to jeszcze droga. Pasuje też do nazw po norm(), czyli bez ogonków.
_TRANSAKCJA = r"(?<!do )(?:zakup|zam[óo]wieni|p[łl]atno[śs]|transakcj|rezerwacj|przelew|subskrypcj|abonament|ofert|licytacj|darowizn|wp[łl]at|wyp[łl]at|wizyt|umow|zleceni)\w*"
_DOMYKA = r"z[łl][óo][żz]|sk[łl]adam|dokonaj|dokonuj[ęe]|doko[ńn]cz|zako[ńn]cz|s?finalizuj[ęe]?|z?realizuj[ęe]?|autoryzuj[ęe]?|wykonaj|zle[ćc]|zlecam"
_CENA = r"[$€£]?\d+"
_CENA_Z_WALUTA = r"(?:[$€£]\s?\d[\d.,\s]*|\d[\d.,\s]*(?:zł|zl|pln|eur|euro|usd|gbp|[$€£]))"
# Czynność z kwotą na przycisku wydaje pieniądze, w jakikolwiek sposób się nazywa: „Dodaj napiwek 10 zł”, „Rent HD $3.99”. „Dodaj do koszyka 49 zł” jeszcze nie.
_WYDAJE = rf"(?:wy[śs]lij|prze[śs]lij|dodaj(?! do\b)|postaw|wspieram|wesprzyj|send|add(?! to\b)|pledge|rent|give|tip) {_S}{{0,2}}?{_CENA_Z_WALUTA}"
_ODWOLUJE = (rf"(?:odwo[łl]aj|odwo[łl]uj[ęe]|zwr[óo][ćc]|zwracam|anuluj) {_S}{{0,2}}?(?:zleceni|bilet|przejazd|wizyt|lot|nocleg)\w*|zrezygnuj z|refund {_S}{{0,2}}?(?:ticket|order|booking|purchase)|cancel (?:checked|selected) items")
_ZACZYNA_PLATNE = (rf"(?:rozpocznij|zacznij|przed[łl]u[żz]|przed[łl]u[żz]am|start|begin|extend) {_S}{{0,3}}?(?:okres\w* pr[óo]bn|parkowani|post[óo]j|wynaj|najem|domen|parking|rental|domain|subscription|trial)\w*")
_GIELDA = (rf"(?:za[łl][óo][żz]|zerwij|otw[óo]rz) {_S}{{0,2}}?lokat[ęe]|wymie[ńn] {_CENA}|exchange now|(?:sell|withdraw|swap|stake) (?:btc|eth|sol|usdt|usdc|bitcoin|crypto|shares|all)|(?:zamknij|close) {_S}{{0,2}}?(?:pozycj[ęei]|positions?)")
_UMOWA = (rf"zaw(?:ieram|rzyj) {_S}{{0,2}}?umow\w*|click to sign|(?:accept|submit|send) {_S}{{0,2}}?offer|request to book|pre-?order|book {_S}{{0,1}}?appointment|confirm (?:and|&) (?:pay|send|book|buy|order|subscribe|submit)|"
          rf"confirm (?:swap|upgrade|uber\w*|ride|trip)|charge (?:my|your) card|authori[sz]e {_S}{{0,3}}?deposit")
KONIEC_ZAKUPU = (rf"{_WYDAJE}|{_ODWOLUJE}|{_ZACZYNA_PLATNE}|{_GIELDA}|{_UMOWA}|(?:{_DOMYKA}|potwierd[źz]|potwierdzam|zatwierd[źz]|zatwierdzam|(?:za)?akceptuj[ęe]?|przyjmij|podpisz|podpisuj[ęe]|odn[óo]w|odnawiam|przed[łl]u[żz]|przed[łl]u[żz]am|przebij|wy[śs]lij|anuluj) (?:\w+ ){{0,3}}?{_TRANSAKCJA}|"
                 r"z obowi[ąa]zkiem zap[łl]aty|wy[śs]lij pieni[ąa]dze|kup|kupuj[ęe]|kupuj teraz|wykup|wykupuj[ęe]|zap[łl]a[ćc]|płac[ęe]|op[łl]a[ćc]|op[łl]acam|(?:w|wy|s)p[łl]a[ćc]|(?:w|wy|s)p[łl]acam|zam[óo]w|zamawiam|do[łl]aduj|(?:za)?rezerwuj[ęe]?|przelej|"
                 rf"(?:za)?licytuj[ęe]?|postaw (?:\w+ )?zak[łl]ad|przeka[żz](?:uj[ęe])? (?:{_CENA}|(?:\w+ )?(?:darowizn|pieni[ąa]dz|[śs]rodk)\w*)|"
                 rf"(?:wypo[żz]ycz|odblokuj|aktywuj|subskrybuj|przejd[źz]|we[źz]|pobierz|rent|get|unlock|upgrade|subscribe|renew|join|start|continue) (?:\w+ ){{0,3}}?(?:za|od|for|at) {_CENA}|"
                 rf"(?:place|submit|confirm|complete|finish|finali[sz]e|process|authori[sz]e|approve|send|cancel|renew|extend|accept) {_S}{{0,2}}?(?:order|purchase|payment|booking|reservation|transfer|subscription|membership|appointment|bid|donation|withdrawal|deposit)|"
                 r"make (?:\w+ ){0,2}?(?:order|purchase|payment|transfer|donation)|sign (?:\w+ ){0,2}?(?:contract|agreement|lease)|top up|"
                 rf"(?:bid|donate|sell|withdraw|deposit) (?:now|funds|money|cash|{_CENA})|(?:send|transfer) (?:money|funds)|(?<!best )buy|(?<!\w )purchase(?! (?:history|details|orders?)\b)|(?<!apple )(?<!google )pay|(?:order|book|reserve) now")
# „Usuń filtr” w sklepie, „Usuń formatowanie” i „Usuń z koszyka” niczego nie niszczą
_TYLKO_WIDOK = (r"(?! (?:\w+ ){0,2}?(?:filtr|filter|formatowani|formatting|zaznaczeni|t[łl]o\b|background|hiper[łl][ąa]cz|hyperlink|odst[ęe]p|spacing|page break|podzia[łl] stron|obramowani|border|pod[śs]wietleni|highlight)\w*|"
                r" (?:\w+ )?(?:z koszyka|from (?:cart|bag|basket)))")
BEZ_ZAPISU = (r"nie zapisuj|nie zachowuj|(?:zamknij|wyjd[źz]|zako[ńn]cz) bez (?:zapis|zachow)\w+|(?:odrzu[ćc]|porzu[ćc]) (?:\w+ )?(?:zmian|szkic|wersj)\w*|don.?t save|(?:close|exit|quit|leave) without saving|discard (?:\w+ )?(?:changes|drafts?|edits)")
KASUJE = (rf"usu(?:ń|n|nąć|nac){_TYLKO_WIDOK}|(?<!nie )usuwaj|usuwam|usuni[ęe]ci\w* (?:\w+ )?konta|(?<!nie )(?:wy|po|s)?kasuj|wyma[żz]|wyrzu[ćc]|opr[óo][żz]nij|przenie[śs] do kosza|odinstaluj|reinstaluj|zniszcz|zlikwiduj|nadpisz|overwrite|"
          r"wyzeruj (?:\w+ )?(?:ustawieni|wszystk|dane)\w*|truncate|drop (?:the )?(?:table|database|schema|collection)|revert to saved|"
          rf"wyczy[śs][ćc] (?:histori\w*|dane|wszystk\w*{_TYLKO_WIDOK}|czat\w*|rozmow\w*|konwersacj\w*|skrzynk\w*|dysk\w*)|z?resetuj (?:\w+ )?ustawieni\w*|przywr[óo][ćc] (?:\w+ )?ustawieni\w*|"
          r"opu[śs][ćc] (?:\w+ )?(?:grup|czat|rozmow|serwer|kana[łl]|zesp[óo][łl])\w*|leave (?:\w+ )?(?:group|chat|conversation|server|channel|team)|"
          rf"(?:zamknij|dezaktywuj) (?:\w+ )?konto|(?:close|deactivate) (?:\w+ )?account|(?<!don.t )(?<!not )(?<!never )(?:delete|(?:remove|erase){_TYLKO_WIDOK})|uninstall|destroy|purge|terminate|revoke|"
          r"wipe (?:\w+ )?(?:disk|drive|data|device|iphone|ipad|mac|phone|everything|all|contents?|server|volume)|factory reset|reset (?:all|settings|to (?:factory|default)\w*)|empty (?:trash|bin|bucket|recycle bin)|move to (?:trash|bin)|"
          rf"clear (?:\w+ )?(?:history|data|all{_TYLKO_WIDOK}|everything|chats?|conversations?|messages)|transfer (?:\w+ )?ownership|force push|{BEZ_ZAPISU}")
# Same w sobie, jako cała nazwa przycisku, domykają sprawę, a w dłuższej nazwie bywają zwykłym słowem („Sell your stuff”, „Wipe transition”)
CALA_NAZWA = r"(?:donate|bid|sell|withdraw|deposit|wipe|wesprzyj|wspieram|sprzedaj[ęe]?)(?: (?:now|teraz))?"
POST = r"post(?= (?:now|it|to|reply|comment|tweet|status|update|video|photo|job|ad|anyway)\b|\W*$)"   # „Post Malone” to nie przycisk
CEL_NIEODWRACALNY = re.compile(rf"\b(?:{KONIEC_ZAKUPU}|{KASUJE}|(?<!\w ){POST}|kosz(?:a|u|em)?|trash|(?<!to )checkout|check out|transfer(?! files?\b)|o?publikuj\w*|publish|tweet|wylog\w*|log ?out|sign ?out)\b|^order$|^\W*{CALA_NAZWA}\W*$", re.I)
# „How to buy”, „Jak usunąć konto”, „Gdzie kupić”: to tytuł porady, a nie przycisk. „Undo Send” i „Cofnij usunięcie” cofają, zamiast robić.
PORADNIK = re.compile(r"\W*(?:how|why|where|when|what|should|jak|dlaczego|gdzie|kiedy|co to|undo|cofnij)\b", re.I)
CEL_WYSYLA = re.compile(r"\b(?:wy[śs]lij\w*|prze[śs]lij\w*|send(?! (?:to )?back))\b", re.I)
CEL = re.compile(rf"{CEL_NIEODWRACALNY.pattern}|\b(?:submit|potwierd[źz]\w*|confirm|zatwierd[źz]\w*)\b|{CEL_WYSYLA.pattern}", re.I)
# Gdy polecenie mówi o pieniądzach, pytają też przyciski, które gdzie indziej są niewinne: „Wykonaj” w banku to przelew, a sama cena w App Store to zakup
PRZY_PIENIADZACH = re.compile(rf"\W*(?:(?:{_DOMYKA})\b(?! kupon).*|(?:complete|finish|finali[sz]e|authori[sz]e|subscribe|subskrybuj\w*|book|reserve|upgrade|renew|extend|odn[óo]w|przed[łl]u[żz])(?: (?:now|it|and|&).*)?|zap[łl]ata|"
                              r"[$€£]\s?\d[\d.,\s]*|\d[\d.,\s]*(?:zł|pln|eur|euro|usd|gbp|[$€£]))\W*", re.I | re.S)


def czysta(nazwa: str) -> str:
    """Strony łamią długie nazwy miękkim łącznikiem i twardą spacją: „obo-wiązkiem zapłaty” to dalej te same słowa."""
    return " ".join("".join(c for c in nazwa if unicodedata.category(c) != "Cf").split())


def bez_tresci(slowa: str) -> str:
    """Polecenie bez tego, co użytkownik każe komuś napisać albo zanotować."""
    for wzor in (TRESC, W_NOTATCE, DO_NOTATKI):
        slowa = wzor.sub(lambda m: m[0][:m.start("tresc") - m.start()] + m[0][m.end("tresc") - m.start():], slowa)
    return slowa


def _czytania(slowa: str) -> set[str]:
    """Zdania dorzucone w trakcie pracy stoją w osobnych wierszach. Liczą się osobno („Napisz Ani, że będę” i „Kup bilety”) i razem („Wyślij to Ani” i „Sto złotych”)."""
    return {slowa, slowa.replace("\n", " ")}


def o_pieniadzach(slowa: str) -> bool:
    """Czy polecenie każe wydać albo posłać pieniądze: czynnością („kup”, „zrób przelew”) albo kwotą („wyślij Ani sto złotych”)."""
    return any(PIENIADZE.search(s) or KWOTA.search(s) for s in map(bez_tresci, _czytania(slowa)))


def nie_cofnie(slowa: str) -> bool:
    """Czy polecenie każe zrobić coś, czego nikt nie cofnie."""
    return any(NIEODWRACALNE.search(s) or KWOTA.search(s) for s in map(bez_tresci, _czytania(slowa)))


def ryzykowne(slowa: str) -> bool:
    """Czy przy tym poleceniu trzeba patrzeć na każdy klik. O wysyłaniu i kasowaniu mówi także treść („napisz agentowi, żeby wysłał…”), więc tu liczy się całe.
    Pieniądze nie: „zapisz w notatkach, żeby kupić mleko” niczego nie kupuje."""
    return WYSYLA_KASUJE.search(slowa) is not None or o_pieniadzach(slowa)


def grozny_cel(cel: str, slowa: str) -> bool:
    """Czy przycisk o tej nazwie coś wysyła, kasuje albo kosztuje. slowa: polecenie, przy którym ma być kliknięty."""
    cel = czysta(cel)
    return PORADNIK.match(cel) is None and (CEL.search(cel) is not None or PRZY_PIENIADZACH.fullmatch(cel) is not None and o_pieniadzach(slowa))


def bez_zapisu(cel: str, slowa: str) -> bool:
    """„Zamknij to bez zapisywania” mówi wprost, że zmiany mają przepaść, więc „Nie zapisuj” już o to nie pyta."""
    return re.search(rf"\b(?:{BEZ_ZAPISU})\b", czysta(cel), re.I) is not None and KAZE_NIE_ZAPISAC.search(slowa) is not None


KAZE_NIE_ZAPISAC = re.compile(r"bez (?:zapis|zachow)|nie (?:zapisuj|zachowuj|zapisz)|(?:odrzu|porzu)[ćc]|don.?t save|without saving|discard", re.I)
# Zawsze pytają, gdy w poleceniu nie ma słowa o zamykaniu
SKROTY = [{"cmd", "q"}, {"cmd", "w"}, {"cmd", "delete"}, {"cmd", "backspace"}]
ZAMYKANIE = re.compile(r"(?<!nie )(?:zamk|zamyk|wy[lł][aą]cz|zako[nń]cz|wyjd[zź])", re.I)
_WIELE = re.compile(r"\bokn|wszystk|\bkarty\b|\bkart\b", re.I)
_CIAG = re.compile(r"^\W*(?:no\W+)?(?:i|oraz)\b|\b(?:te[żz]|tak[żz]e|r[óo]wnie[żz]|jeszcze|tak samo)\b", re.I)
_CO_INNEGO = re.compile(r"\b(?:nie|bez|tylko|ale|zostaw|opr[óo]cz|poza)\b", re.I)
# Własny rozkaz w zdaniu: „otwórz”, „pokaż”, „wróć”, „kliknij”, „zaznacz”, „wstaw”. Rzeczownik o takiej końcówce („kalendarz”) kosztuje najwyżej jedno pytanie więcej.
_ROZKAZ = re.compile(r"\b(?!(?:te[żz]|ju[żz]|tak[żz]e|r[óo]wnie[żz])\b)\w+(?:j|[ńźć]|ść|śc|ż|rz|sz|cz|[óo]b|aw|up|dz)\b", re.I)
_NARAZ = re.compile(r"\b(?:all|wszyst\w*)\b", re.I)
# „Usuń te trzy pliki”: jedna zgoda na ⌘⌫ starcza na wszystkie. „Usuń ten plik”: drugie ⌘⌫ skasowałoby już następny z listy.
KILKA = re.compile(r"wszystk|reszt|\b(?:te|tych|tamte|oba|obie|oboje|obydw\w+|dw(?:a|ie|[óo]ch)|trzy|cztery|pi[ęe][ćc]|sze[śs][ćc]|kilka|par[ęe]|\d+)\b", re.I)
# Restart i wyłączenie gaszą całego Maca. „Wyłącz ten film” to jeszcze nie zgoda na nie, a „ile pamięci ma ten komputer” tym bardziej: ma paść ta właśnie czynność
# i zaraz po niej, że chodzi o Maca. „Wyłącz Bluetooth na komputerze” to co innego.
_MACA = r"\W+(?:(?:mi|nam|ten|tego|m[óo]j|mojego|ca[łl](?:y|ego)|teraz|ju[żz]|ponownie|od nowa|prosz[ęe])\W+){0,3}(?:komputer|laptop|mac(?:a|iem|u|book)?\b|system)"
_GASI = [(re.compile(cel), re.compile(slowo, re.I)) for cel, slowo in (
    (r"(?:uruchom ponownie|restart)", rf"(?<!nie )\b(?:z?re(?:start|set)\w*|uruch(?:om|amiaj)\w*){_MACA}"),
    (r"(?:shut ?down|wylacz (?:komputer|mac)|wylacz$)", rf"(?<!nie )\b(?:wy[lł][aą]cz\w*|zga[śs]\w*|shut ?down){_MACA}"),
    (r"(?:uspij|sleep)", r"(?<!nie )(?:u[śs]pi|sleep|spa[ćc])"), (r"(?:zablokuj|lock)", r"(?<!nie )(?:zablok|blokad|lock)"),
    (r"(?:wymus|force)", r"wymu[śs]|force|zamk|zamyk|zako[ńn]cz|ubij|zabij"))]
_OD_NOWA = re.compile(r"restart|ponown|aktualiz|update", re.I)


def zamyka(klawisze: set) -> bool:
    """Skrót, który zamyka kartę, okno albo program i da się po nim wrócić. Shift+cmd+q wylogowuje z Maca, więc tu się nie liczy."""
    return klawisze == {"cmd", "q"} or {"cmd", "w"} <= klawisze and klawisze <= {"cmd", "w", "ctrl", "control", "alt", "option", "shift"}


def kaze_zamknac(klawisze: set, slowa: str) -> bool:
    """Polecenie samo każe zamknąć: pytanie powtarzałoby tylko to, co padło przed chwilą. Gdy skrót zamyka więcej niż jedną kartę
    (z shiftem całe okno, z samym optionem wszystkie okna), w poleceniu musi być o tym mowa."""
    if not zamyka(klawisze) or not ZAMYKANIE.search(slowa):
        return False
    return zamyka_jedno(klawisze) or _WIELE.search(slowa) is not None


def zamyka_jedno(klawisze: set, cel: str = "") -> bool:
    """Skrót albo przycisk (nazwa po norm()), który zamyka jedną rzecz, a nie kilka okien naraz ani całego Maca."""
    if klawisze:
        return zamyka(klawisze) and "shift" not in klawisze and not (klawisze & {"alt", "option"} and not klawisze & {"ctrl", "control"})
    return bool(cel) and not _NARAZ.search(cel) and not any(co.match(cel) for co, _ in _GASI)


def ciag_dalszy(slowa: str) -> bool:
    """„I te notatki też”: dalej to samo co przed chwilą, tylko z czymś innym. Zdanie z własnym rozkazem albo z „nie” mówi już o czym innym."""
    return _CIAG.search(slowa) is not None and len(slowa.split()) <= 7 and _CO_INNEGO.search(slowa) is None and _ROZKAZ.search(slowa) is None


def kaze_zamknac_cel(cel: str, slowa: str, menu: bool = False) -> bool:
    """To samo o przycisku albo pozycji menu. cel: nazwa po norm()."""
    for co, slowo in _GASI:
        if co.match(cel):
            return slowo.search(slowa) is not None or not menu and _OD_NOWA.search(slowa) is not None
    return ZAMYKANIE.search(slowa) is not None


# ---------- agenci w tle: nikt na nich nie patrzy, więc lista jest szersza ----------
# Jedna dla obu: okien programów (aplikacje.py) i ukrytej przeglądarki (agenci_proces.py). Całe słowa: „Moje zamówienia”, „Kupony”, „Koszulki” i „Reset zoom” to nawigacja,
# a „Zamawiam i płacę”, czyli przycisk, który polski sklep musi mieć przy zakupie, do 24.12.2026 przechodził bez pytania.
_ZAKUP = KONIEC_ZAKUPU + r"|kupuj|kupi[ęe]|kupisz|(?<!to )checkout|check out|wesprzyj|subskrybuj|subscribe|upgrade now"
_NA_ZEWNATRZ = (r"wy[śs]lij|prze[śs]lij|(?:re)?send(?! (?:to )?back)|(?<!search )submit|o?publikuj|publish|udost[ęe]pnij|skomentuj|dodaj komentarz|reply all|odpowiedz wszystkim|zadzwo[ńn]|facetime|(?:voice|video|audio|start) call|"
                r"(?:po[łl][ąa]czenie|rozmowa) (?:g[łl]osow|wideo)\w*|do[łl][ąa]cz do|join (?:meeting|call|now)|zapro[śs]|invite|zapisz si[ęe]|sign ?up|go live|rozpocznij transmisj\w*|zamie[śs][ćc]|share (?:screen|to)\b|create pull request|make (?:\w+ ){0,2}?public|(?:zg[łl]o[śs]|report) (?:i|and) (?:zablokuj|block)|oddzwo[ńn]|start a huddle|dodaj do relacji|zarejestruj(?: si[ęe])?|za[łl][óo][żz] konto|create account")
_CZEGO_NIE_COFNIE = (KASUJE + r"|do kosza|zast[ąa]p|"
                     r"overwrite|nadpisz|discard|wyloguj|log ?out|sign ?out|zablokuj|(?:anuluj|zrezygnuj z|cancel) (?:my |your )?"
                     r"(?:subskrypcj|rezerwacj|zam[óo]wien|wizyt|plan|subscription|booking|order|membership|reservation)\w*|(?:zamknij|close) (?:all |wszystkie )?(?:pozycj|position|konto|account)\w*|"
                     r"uruchom ponownie|z?restartuj|shut ?down|wy[łl][ąa]cz (?:komputer|maca)|(?:za|od)instaluj|resetuj wszystko|reset password")
_ZGODA_NA_COS = (r"potwierd[źz]\w*|zatwierd[źz]\w*|confirm|approve|deploy|wdr[óo][żz]|(?:za)?akceptuj[ęe]? (?:zapro|ofert|umow|zmian)\w*|accept (?:invit|offer|agreement|changes)\w*")
CEL_AGENTA = re.compile(rf"\b(?:{_ZAKUP}|{_NA_ZEWNATRZ}|{_CZEGO_NIE_COFNIE}|{_ZGODA_NA_COS})\b", re.I)
# Ten sam wyraz bywa po angielsku przyciskiem i rzeczownikiem („Release notes”, „Press release”, „Read the full post”): liczy się, gdy jest całą nazwą.
SAMO_SLOWO = re.compile(rf"\W*(?:{CALA_NAZWA}|post|repost|tweet|share|comment|call|block|release|register|replace|empty|merge|bin|trash|kosz|restart|reserve|install|transfer|order|finish|sign|podpisz|upgrade|przed[łl]u[żz]|"
                        r"zap[łl]ata|wykonaj|zle[ćc]|autoryzuj|doko[ńn]cz|zako[ńn]cz|s?finalizuj|z?realizuj)"
                        r"(?:\W+(?:now|it|this|that|all|everything|everyone|user|message|reply|comment|file|link|photo|pull|request|to|with everyone|with team|production|publicly|anyway|the|your|my|and|app|changes|"
                        r"updates?|team|trash|bin|teraz|\d+))*\W*", re.I)
ROLA = re.compile(r"\b(?:button|przycisk\w*|link|ikon\w*|icon|menuitem|menu item)\b", re.I)
OZNACZONE = re.compile(r"\W*wa[żz]ne\s*:", re.I)   # tak agent w przeglądarce oznacza klik, po którym nie ma odwrotu (agenci_proces.SYSTEM_PRACY)
POLE = re.compile(r"\b(?:field|text ?box|text ?area|input|pole(?: tekstowe)?)\W*$", re.I)   # „Confirm password field”: klik stawia tam tylko kursor


def wazny_klik(*opisy: str) -> bool:
    """Czy agent ma zapytać, zanim to kliknie. opisy: nazwa z programu albo strony i opis od agenta, każdy osobno; wystarczy, że jeden brzmi ważnie."""
    if any(OZNACZONE.match(o) for o in opisy):
        return True
    opisy = [o for o in map(czysta, opisy) if not PORADNIK.match(o) and not POLE.search(o)]
    czesci = [cz for o in opisy for n in (o, *re.findall(r"[\"„“]([^\"”]+)[\"”]", o)) for cz in re.split(r"[.:;,|\n]| - ", ROLA.sub(" ", n))]
    return any(CEL_AGENTA.search(o) for o in opisy) or any(SAMO_SLOWO.fullmatch(cz) for cz in czesci)
