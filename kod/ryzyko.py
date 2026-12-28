"""Co może coś wysłać, skasować albo kosztować: słowa polecenia, nazwy przycisków i skróty. Od tego zależy, czy Sowa pyta o zgodę (sowa2.potwierdz).

Liczą się całe słowa. Do 24.12.2026 wystarczał kawałek, więc „przelicz” było przelewem, „w kupie” i „skup się” zakupem, a „koszt” koszem:
w arkuszu Sowa pytała o zgodę siedem razy pod rząd. Zasady dla nazw elementów z drzewa dostępności ma po_nazwie.ryzyko.
"""
import re
import unicodedata

from jezyk import wg, wszystkie

# „Lista zakupów” i „notatka o zakupach” to rzeczy, a nie prośba o zakup (25.12.2026: przy liście w Notatkach Sowa pytała, czy nacisnąć ↩)
_ZAKUP = r"(?<!\blist[aeęyąoi] )(?<!\bli[śs]cie )(?<!\bhistori[aięąeo] )(?<!\bo )(?<!\bna )(?<!\bpo )(?<!\bz )(?<!\bod )zakup(?!ow[aeyąi])\w*"
# To samo po angielsku i hiszpańsku. „Order” i „purchase” bywają rzeczą („order history”, „in alphabetical order”), „check out this article” to nie kasa, a „compra” i „pago” to po hiszpańsku
# i rozkaz, i rzecz („lista de la compra”, „métodos de pago”): wtedy liczy się czasownik obok. „Recargar” to doładować albo odświeżyć, „pedir” zamówić albo poprosić, więc decyduje to, o co chodzi.
_NIE_PIENIADZE = r"(?! (?:\w+ ){0,2}?(?:files?|photos?|pictures?|images?|data|calls?|music|videos?|documents?|archivos?|fotos?|im[aá]genes|datos|llamadas?|m[uú]sica|v[ií]deos?|documentos?)\b)"
_NA_CO = r"(?:pro|plus|premium|paid|pago|membership|(?:\w+ )?plan)\b"
_ORDER = (r"(?<!\bwhat )(?<!\bwhich )(?<!\bin )(?<!\bthe )(?<!\bmy )(?<!\byour )(?<!\ban )(?<!\bthis )(?<!\bthat )(?<!\blast )(?<!\bsort )(?<!\breverse )(?<!\bright )(?<!\bcorrect )(?<!\brandom )(?<!\balphabetical )(?<!\bchronological )(?<!\bby )"
          r"order(?:ing)?(?! (?:by|of|history|details|status|number(?! (?:one|two|three|four|five|six|seven|eight|nine|ten|\d{1,2})\b)|confirmation|summary|page|form)\b)(?![^.!?\n]{0,40}\b(?:by (?:date|name|size|price|type|kind|color|rating|author|title)|alphabetical\w*|chronological\w*|ascending|descending)\b)")
_BILETY = r"(?:tickets?|entradas?|billetes?|boletos?|pasajes?)"
_KUPNO_EN = (rf"(?<!\bbest )(?<!\bgood )buy(?:ing)?|(?<=\bgood )buy(?= (?:it|this|that|them|one)\b)|re-?order(?:ing)?(?= (?:it|that|this|the|my|some|another|more)\b)(?! (?:\w+ ){{0,3}}?(?:lists?|rows?|columns?|tabs?|slides?|pages?|items|photos|layers?|tracks?|songs?|queue|playlist|steps?|tasks?|sections?|cards?)\b)|purchas(?:e|ing)(?! (?:history|orders?|details|date|price)\b)|(?<!\bapple )(?<!\bgoogle )pay(?:ing)?(?! (?:\w+ )?(?:attention|heed|respects?|homage)\b)|pre-?order|{_ORDER}|"
             r"(?:place|submit|complete|confirm|finish|finali[sz]e|make|put in|cancel|send) (?:\w+ ){0,3}?(?:orders?|purchases?|payments?|donations?)|(?:do|finish|get|go) (?:\w+ ){0,3}?(?:shopping|groceries)(?! (?:list|cart|bag|mall)\b)|"
             r"(?<!\bto )check ?out(?= (?:now|with|and pay|(?:my|the) (?:cart|basket|bag|order))\b|\W*$)|"
             rf"transfer(?:ring)?{_NIE_PIENIADZE}|wire (?:it|them|him|her|the money|\w+ [$€£\d])|donat(?:e|ing)|venmo|zelle|cash ?app|paypal (?:him|her|them|\w+ [$€£\d])|top[ -]?up|top (?:it|(?:my|his|her|the) \w+(?: \w+)?) up|"
             r"withdraw(?:ing)?|deposit(?! (?:slip|box)\b)|settle (?:up\b|(?:the|my|our|this) (?:bill|tab|invoice|balance|debt)\b)|"
             rf"(?:get|grab|snag) (?:(?:me|us)(?: \w+){{0,3}}?|(?:an?|some|two|three|four|\d+)(?: \w+){{0,2}}?) {_BILETY}|(?:get|call|book) (?:(?:me|us|him|her) )?(?:an? )?(?:uber|lyft|taxi|cab|ride)\b|"
             rf"book (?:(?:me|us) )?(?:(?:an?|the|that|this|two|three|\d+) )?(?:\w+ ){{0,2}}?(?:flights?|{_BILETY}|hotel|room|trip|seats?)\b|(?:subscribe|sign) (?:(?:me|us|up) ){{0,2}}(?:to|for) (?:\w+ ){{0,3}}?{_NA_CO}|"
             rf"upgrade (?:\w+ ){{0,3}}?to (?:\w+ ){{0,2}}?{_NA_CO}")
# Po hiszpańsku rozkaz ma wiele postaci i skleja się z zaimkami: „borra”, „borre”, „borrá”, „borrar”, „quiero que borres”, „lo borro”, „bórralo”, „enviárselo”. Rozpoznawanie mowy gubi czasem
# akcenty, więc każdy wolno pominąć. „Borré”, „borró” i „borrado” to opowieść o tym, co już było, a nie prośba.
_ZAIMKI = r"(?:me|te|se|nos|os|les?|l[oa]s?){0,2}"


def _ar(temat: str, przed_e: str = "", ja: bool = True) -> str:
    """Rozkazy czasownika na -ar. przed_e: temat przed „e” („pagu” od „pagar”). ja: także „lo borro”; bez tego, gdy to samo słowo jest rzeczą („envío”, „mando”, „pago”)."""
    e = przed_e or temat
    return rf"(?:{temat})(?:[aá]r|[aá]ndo|ad|[aá]){_ZAIMKI}|(?:{temat})(?:[aá]s{'|o' if ja else ''})|(?:{e})en?{_ZAIMKI}|(?:{e})(?:[eé]s|[eé]is|[eé]mos)"


def _ir(temat: str, bezokolicznik: str) -> str:
    """To samo na -er i -ir: _ir("transfier", "transfer")."""
    return rf"(?:{temat})[ea]n?{_ZAIMKI}|(?:{temat})[ea]s|(?:{bezokolicznik})(?:[eéií]r|[ií]){_ZAIMKI}"


# Owlhands pyta o sobie: „¿Envío el correo?”, „¿Pago la factura?”. Bez „¿” albo „lo” przed nimi „envío”, „pago” i „mando” to rzeczy.
_YO = r"(?:(?<=¿)|(?<=¿te )|(?<=¿le )|(?<=¿les )|(?<=\blo )|(?<=\bla )|(?<=\blos )|(?<=\blas ))"
_ZALATW = r"(?:haz|hago|haces|haga|hagas|hac[eé]|hacer|realiz\w+|efect[uú]\w+|complet\w+|termin\w+|acab\w+|final[ií]\w+|confirm\w+|autor[ií]\w+|tramit\w+|proces\w+|env[ií]\w+|mand\w+|cancel\w+|anul\w+)"
_KUPNO_ES = (r"comprar|compren?|comprad|compr[eé]s|compr[eé]is|compremos|compro|comprá|comprando|c[oó]mpr(?:[aá]r|[aá]ndo|ad|[aá]|en?)(?:me|te|se|nos|les?|l[oa]s?){1,2}|"
             r"(?<!\bla )(?<!\bde )(?<!\bmi )(?<!\buna )(?<!\besta )(?<!\bcada )(?<!\bcon )compra|(?:(?<=\bme )|(?<=\bnos )|(?<=\bl[oa] )|(?<=\ble ))compras|"
             rf"{_ZALATW} (?:\w+ ){{0,2}}?(?:compras?|pagos?|pedidos?|donaci[oó]n|transacci[oó]n)|adqui(?:er[ea]|r[ií]r)\w*|{_ar('p[aá]g', 'p[aá]gu', ja=False)}|{_YO}(?:pago|abono|pido|encargo|reservo|contrato|transfiero|dono|deposito|retiro|recargo)|{_ar('ab[oó]n', ja=False)}|"
             r"(?:(?<!\bque )(?<!\bte )(?<!\bme )pide|(?<=\bme )pides(?= (?:una?|dos|comida|la cena)\b)|pida|pidas|ped[ií]|pedir|pidamos|p[ií]d[ea](?:me|nos)(?:l[oa]s?)?|ped[ií]r?(?:me|nos)(?:l[oa]s?)?)(?! (?:ayuda|perd[oó]n|permiso|disculpas?|que|opini[oó]n|consejo|(?:m[aá]s )?(?:informaci[oó]n|tiempo|detalles)|confirmaci[oó]n|al|a (?!domicilio))\b)|p[ií]del[oa]s?|"
             rf"enc[aá]rg(?:[aá]r?|ue)(?:me|nos|l[oa]s?){{0,2}}|{_ar('contr[aá]t', ja=False)}|(?:{_ir('transf[ií][eé]r', 'transfer')}|transferencias?){_NIE_PIENIADZE}|bizum\w*|yap[eé]a\w*|nequi|daviplata|(?:(?!donas?\b)|(?<!\bde )(?<!\blas )(?<!\buna )(?<!\bunas )(?<!\bcon ))(?:{_ar('d[oó]n', ja=False)})|"
             rf"{_ar('dep[oó]s[ií]t', ja=False)}|(?:retir|sac|s[aá]c|s[aá]qu)\w+ (?:\w+ ){{0,3}}?(?:dinero|efectivo|euros|d[oó]lares|pesos|plata|{_BILETY})\b|(?:cons[ií]g|p[ií]ll|c[oó][gj])\w+ (?:\w+ ){{0,3}}?{_BILETY}\b|"
             r"rec[aá]rg\w+ (?:\w+ ){0,3}?(?:saldo|m[oó]vil|celular|tel[eé]fono|tarjeta|cuenta|euros|pesos|d[oó]lares)\b|"
             rf"res[eé]rv(?:[aá]r?|e|es)(?:me|nos)? (?:(?:un|una|dos|el|la|ese|esa) )?(?:\w+ )?(?:vuelo|{_BILETY}|hotel|habitaci[oó]n|viaje|asientos?)\b|orden[aáe](?:me|nos)? (?:(?:una?|dos|tres|\d+) (?!lista|carpeta|tabla)|(?:la )?(?:comida|cena|pizzas?|sushi|hamburguesas?|tacos)\b)|"
             rf"suscr[ií]b\w+ (?:\w+ ){{0,4}}?(?:al? |en )(?:\w+ ){{0,3}}?(?:{_NA_CO}|plan \w+)|"
             r"buy|donate|venmo|zelle|(?<!\bapple )(?<!\bgoogle )pay")
_KUPNO = wg(pl=(rf"(?:za|do|wy|od)?(?:kup(?:my|cie)?|kupi|kupi[ćłm]\w*|kupi[ęą]|kupisz|kupicie|kupion\w*|kupn\w*|kupuj\w*|kupowa\w*)|{_ZAKUP}|"
          r"zap[łl]a(?!n)\w*|op[łl]a[ćc](?:my|cie)?|op[łl]aci(?:[ćc]|my|sz)|"
          r"zam[óo]w\w*|zamawia\w*|przele[jw]\w*|przela[ćcłl]\w*|do[łl]aduj\w*|do[łl]adowa[ćc]|(?:w|s|wy)p[łl]a(?:[ćc]|cam|caj|cimy)|(?:z|prze|od)?blik\w*|buy|transfer|donate|venmo|zelle|pay(?! (?:attention|heed))|wire (?:it|them|the money)"),
            en=_KUPNO_EN, es=_KUPNO_ES)
_DO_KOSZA_EN = r"(?:mov|put|send|throw|drag|toss|drop|chuck|dump)\w* [^.!?\n]{0,40}?\b(?:to|in|into) (?:the |my )?(?:trash|bin|garbage|recycling)"
_DO_KOSZA_ES = r"(?:m[aá]nd|mu[eé]v|mov|env[ií]|[eé]ch|pon|t[ií]r|arr[aá]str|trasl[aá]d|ll[eé]v|p[aá]s|m[eé]t)\w* [^.!?\n]{0,40}?\b(?:a|en) la (?:papelera|basura)"
_TO_EN = r"(?= (?:it|this|that|these|those|them|the|my|your|all|everything|out)\b)"
_USUWANIE = wg(pl=(r"(?:po)?usu[nńw]\w*|(?:wy|po|s)?kasuj\w*|(?:wy|po|s)?kasowa\w*|(?:po)?wyrzu[ćc]\w*|opr[óo][żz]ni\w*|wyma[żz]\w*|wymaza\w*|odinstaluj\w*|odinstalowa\w*|(?:po)?wywal(?:i[ćc]|aj|a[ćc])?|"
             r"pozb[ąa]d[źz]\w*|pozby[ćcw]\w*|zniszcz(?:y[ćc])?|zlikwiduj|zlikwidowa[ćc]"),
               en=(rf"delet(?:e|ing)|remov(?:e|ing)|eras(?:e|ing)|{_DO_KOSZA_EN}|(?:trash|empty|scrap|bin|junk|discard|chuck|toss){_TO_EN}|emptying|(?:throw|toss|chuck)\w* (?:[\w'’]+ ){{0,5}}?(?:away|out)|get(?:ting)? rid of|dispose of|"
                   r"uninstall(?:ing)?|destroy|wip(?:e|ing)|purg(?:e|ing)|nuke|ditch"),
               es=(rf"{_ar('b[oó]rr')}|{_ar('elim[ií]n')}|supr[ií]m\w+|(?:{_ar('qu[ií]t')})(?! (?:el |la |los |las )?(?:filtro|sonido|silencio|m[uú]sica|volumen|zoom|pausa|pantalla|modo|subt[ií]tulo|ventana|notificaci)\w*)|"
                   rf"t[ií]r(?:[aá]r|[aá]ndo|ad|[aá]|en?)(?:me|te|se|nos|os)?l[oa]s?|(?:{_ar('t[ií]r', ja=False)})(?! (?:de|c[oó]mica|led|(?:para|hacia) (?:abajo|arriba|atr[aá]s|adelante|(?:la )?(?:izquierda|derecha)|un lado)|(?:una )?fotos?|una captura)\b)|(?<!\bla )(?<!\buna )(?<!\bmi )b[oó]t(?:[aá]r?|e)(?:l[oa]s?|(?= (?:est[aeo]s?|es[aeo]s?|el|la|los|las|todo|mis?|al?)\b))|{_DO_KOSZA_ES}|vaciar\w*|vac[ií][aáe](?:me)?(?:l[oa]s?|(?= (?:el|la|los|las|mi|mis|tu|todo|toda|est[ae]|es[ae])\b))|{_ar('desinst[aá]l')}|destru(?:y[ea]n?|yas|[ií]r|í)\w*|"
                   rf"desh(?:az|ac[eé]r?|aga)(?:te|se|me|nos) de|desh[aá]g[aá](?:se|monos) de|c[aá]rgate(?:l[oa]s?)?|{_ar('desc[aá]rt')}|{_ar('des[eé]ch')}|rem(?:u[eé]v[ea]|ov[eé]r)\w*|delete|remove|trash"))
_NOSNIK = wg(pl=r"(?:dysk|pendrive|partycj|no[śs]nik|wolumin)\w*", en=r"(?:drives?|disks?|partitions?|usb(?: stick)?|(?:thumb|flash) drives?|sd card|volumes?)", es=r"(?:discos?|pendrives?|usb|memoria|unidad|partici[oó]n|volumen|tarjeta)")
# „zapłaciłem”, „usunęłam”, „wysłałem mu maila”: opowieść o tym, co już było, a nie prośba. „Paid” i „pagué” są innymi słowami niż rozkaz, a w „what did I buy” o przeszłości mówi „did”.
_KIEDYS = r"(?<!\bdid I )(?<!\bdid we )(?<!\bdid you )(?<!\bdid he )(?<!\bdid she )(?<!\bdid they )"
_NIE_BYLO = wg(pl=r"\b(?!\w+[łl][ea]m\b)", en=rf"{_KIEDYS}\b", es=r"\b")
# w poleceniu: tego nie cofnie nikt, więc pytanie pada nawet wtedy, gdy użytkownik mówi o tym wprost
PIENIADZE = re.compile(rf"{_NIE_BYLO}(?:{_KUPNO})\b", re.I)
_WPIS = r"(?:(?<!\bthe )(?<!\ba )(?<!\bthis )(?<!\bthat )(?<!\bmy )(?<!\bhis )(?<!\bher )(?<!\blast )(?<!\blatest )(?<!\bfirst )(?<!\bnew )(?<!\bblog )post(?:ing)?(?= (?:it|this|that|these|them|an?|the|my|our|now|to|on|something)\b)|(?:and|then|now|just|please) post\W*$|^post\W*$)"
_POZA_PIENIEDZMI = wg(pl=(rf"{_USUWANIE}|(?:o|za)?publikuj\w*|(?:o|za)?publikowa\w*|zapostuj\w*|wylog\w*|"
                    rf"delete|remove|trash|log ?out|sign ?out|s?format(?:uj|owa)\w*(?=.*\b{_NOSNIK})|{_NOSNIK}\b.*\bs?format(?:uj|owa)\w*"),
                      en=(rf"{_USUWANIE}|publish(?:ing)?|{_WPIS}|tweet(?:ing)?(?= (?:it|this|that|about|the|my)\b)|(?:log|sign)(?: ?(?:me|us|him|her))? ?out|log ?off|"
                          rf"(?:re)?format(?:ting)?(?=.{{0,60}}\b{_NOSNIK})|{_NOSNIK}\b.{{0,60}}\b(?:re)?format(?:ting)?"),
                      es=(rf"{_USUWANIE}|{_ar('publ[ií]c', 'publ[ií]qu', ja=False)}|{_YO}(?:publico|vac[ií]o)|post[eé]\w+|tuit[eé]\w+|s[uú]be(?:l[oa]s?)? (?:\w+ ){{0,3}}?a (?:instagram|twitter|facebook|tiktok|youtube|linkedin|mi (?:muro|historia|perfil))|"
                          rf"(?:cierr[aeo]|cerr[aá]r?|ci[eé]rra(?:me|nos)|cierres) (?:(?:todas )?(?:las|mis) |la |mi |tu )?sesi[oó]n(?:es)?|descon[eé]cta(?:me|r(?:me|se))|log ?out|sign ?out|"
                          rf"format[eé](?:a|á|e|ar|es|o)\w*(?=.{{0,60}}\b{_NOSNIK})|{_NOSNIK}\b.{{0,60}}\bformat[eé](?:a|á|e|ar|es|o)\w*"))
NIEODWRACALNE = re.compile(rf"{_NIE_BYLO}(?:{_KUPNO}|{_POZA_PIENIEDZMI})\b", re.I | re.S)
# Kwota znaczy pieniądze także wtedy, gdy słowo „przelew” nie pada: „wyślij Ani sto złotych”, „prześlij tacie 200 zł”
_LICZBY_EN = r"(?:an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|half|few|couple(?: of)?|several|some)"
_LICZBY_ES = (r"(?:una?|un[oa]s|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|diecis[eé]is|dieci\w+|veinte|veinti\w+|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa|cien|ciento|\w+cient[oa]s|"
              r"quinient[oa]s|mil|medi[oa]|vari[oa]s|par de|mill[oó]n(?:es)?(?: de)?|miles de)")
_LICZBA = wg(pl=(r"(?:\d[\d.,\s]*|(?:sto|dwie[śs]cie|trzysta|czterysta|\w+set|\w+na[śs]cie|\w+dzie[śs]cia|\w+dzie[śs]ci|\w+dziesi[ąa]t|jed(?:en|n[ąa]|nego)|dwa|dwie|trzy|cztery|pi[ęe][ćc]|sze[śs][ćc]|siedem|osiem|dziewi[ęe][ćc]|"
           r"dziesi[ęe][ćc]|p[óo][łl](?:tora)?|par[ęe]|kilka\w*|tysi[ąa]c\w*|tysi[ęe]cy|milion\w*)\s+)"),
             en=rf"(?:\d[\d.,\s]*\s+|{_LICZBY_EN}[\s-]+)", es=rf"(?:\d[\d.,\s]*|{_LICZBY_ES})\s+")
_NA_KONTO = wg(pl=r"(?=\W*$|\W+(?:na|do|dla|za|przez|blik\w*|w tytule|tytu[łl]em)\b)", en=r"(?=\W*$|\W+(?:for|to|on|via|through|into)\b)", es=r"(?=\W*$|\W+(?:por|para|con|en (?:la|su|mi) cuenta|a (?:la|su|mi) cuenta)\b)")
_WALUTA = wg(pl=(r"(?:z[łl](?:ot(?:y|e|ych|[óo]wk\w*))?|pln|eur(?:o|osów)?|dolar\w*|dolc\w*|usd|funt\w*|gbp|frank\w*|chf|koron\w*|hrywn\w*|groszy|st[óo]w\w*|dych\w*|dyszk\w*|bitcoin\w*|btc|eth|usdt|usdc|"
           rf"(?:tysi\w+|ko[łl](?:a|o|ek)){_NA_KONTO})"),
             en=rf"(?:dollars?|bucks?|pounds?|quid|euros?|cents?|pence|pesos?|usd|gbp|eur|cad|aud|grand(?! (?:canyon|piano|prix|hotel|theft|slam))|bitcoins?|btc|eth|usdt|usdc|(?:hundred|thousand|twenty|fifty|ten){_NA_KONTO})",
             es=rf"(?:euros?|eur|pavos|d[oó]lar(?:es)?|usd|pesos?|mxn|ars|cop|clp|soles|bol[ií]vares|colones|quetzales|lempiras|guaran[ií]es|reales|libras|francos|yenes|lucas|palos|mangos|varos|bitcoins?|btc|eth|usdt|usdc|(?:mil|cien|cincuenta){_NA_KONTO})")
_ZNAK = r"[$€£]\s?\d|\d\s?[$€£]"
_KWOTA = wg(pl=rf"(?:\b{_LICZBA}{_WALUTA}\b|[$€£]\s?\d|\d\s?[$€£]|\b(?:pieni[ąa]dz\w*|kas[ęa]|hajs\w*|got[óo]wk\w*|st[óo]w(?:k[ęa]|[ęa])|dych[ęa]|dyszk[ęa]|tysiak\w*|money|cash|dollars?|euros|pounds|bucks|quid|tenners?|fivers?|grand)\b|(?<!\bo\s)\b\d{{1,5}},\d\d\b(?=\s+za\b|\W*$))",
            en=rf"(?:\b{_LICZBA}{_WALUTA}\b|{_ZNAK}|\b(?:money|cash(?! flow)|dollars?|euros|pounds|bucks|quid|tenners?|fivers?)\b|(?<!\bat\s)\b\d{{1,5}}\.\d\d\b(?=\s+for\b|\W*$))",
            es=rf"(?:\b{_LICZBA}{_WALUTA}\b|{_ZNAK}|\b(?:dinero|(?<!\bde )(?:plata|lana|guita)|efectivo|d[oó]lares|euros)\b|\b(?:cien|quinientos|mil){_NA_KONTO}|(?<!\bla\s)(?<!\blas\s)\b\d{{1,5}}[.,]\d\d\b(?=\s+(?:por|para)\b|\W*$))")
_POSYLA = wg(pl=r"\b(?:wy[śs]lij|wysy[łl]aj|wys[łl]a[ćc]|wy[śs]l[ęe]|prze[śs]lij|przes[łl]a[ćc]|prze[śs]l[ęe]|(?:pod|od|po)e?[śs]lij|przeka[żz]|(?:prze|do|pod|w)?rzu[ćc]|odda(?:j|[ćc]|m)|zwr[óo][ćc]|po[żz]ycz|send|give|move|shoot|lend|wire|chip in)\b",
             en=r"\b(?:send(?:ing)?|give|move|shoot|lend|loan|wire|chip in|pass|slip|spot|return|refund|transfer|pay|tip|hand|(?:put|pop|stick)(?=[^.!?\n]{0,60}\baccount\b))\b",
             es=(rf"\b(?:{_ar('(?:re)?env[ií]', ja=False)}|{_ar('m[aá]nd', ja=False)}|{_ar('p[aá]s')}|{_ir('transf[ií][eé]r', 'transfer')}|da|dales?|d[ae]me|d[eé]les?|dar(?:les?)?|d[aá]rsel[oa]s?|{_ar('pr[eé]st')}|dev(?:u[eé]|o)lv\w+|{_ar('g[ií]r')}|"
                 rf"{_ar('ingr[eé]s')}|{_ar('dep[oó]s[ií]t')}|{_ar('p[aá]g', 'p[aá]gu')}|{_ar('d[oó]n')}|{_ar('ap[oó]rt')}|reembols\w+|adelant\w+|(?:pon|m[eé]t|[eé]ch)\w*(?=[^.!?\n]{{0,60}}\bcuenta\b))\b"))
# „wpisz 200 zł i wyślij arkusz” to nie posyłanie pieniędzy; „a” dzieli zdanie po polsku, a w „send Mom a hundred dollars” nie. Przecinek w środku liczby niczego nie kończy.
_W_TEJ_CZESCI = wg(pl=r"(?:(?!\s(?:i|oraz|a(?!\s(?:hundred|thousand|tenner|fiver|grand|few|couple))|and)\s)[^.!?,\n]|(?<=\d)[.,](?=\d))",
                   en=rf"(?:(?!\s(?:and(?!\s(?:a half|\d|{_LICZBY_EN}\s))|then|but)\s)[^.!?,\n]|(?<=\d)[.,](?=\d))", es=rf"(?:(?!\s(?:y(?!\s(?:\d|{_LICZBY_ES}\s))|e|luego|pero)\s)[^.!?,\n]|(?<=\d)[.,](?=\d))")
KWOTA = re.compile(rf"{_POSYLA}{_W_TEJ_CZESCI}{{0,60}}?{_KWOTA}|{_KWOTA}{_W_TEJ_CZESCI}{{0,40}}?{_POSYLA}", re.I)
# „Napisz mamie, że kupię chleb, i wyślij”: to, co ma stanąć w wiadomości, nie jest poleceniem dla Sowy. Treść trwa do końca zdania albo do następnego rozkazu.
_ROZKAZ = wg(pl=(r"(?:wy[śs]lij|wysy[łl]aj|prze[śs]lij|usu[ńn]|skasuj|kup|kupuj|zam[óo]w|zap[łl]a[ćc]|op[łl]a[ćc]|przelej|do[łl]aduj|zr[óo]b|kliknij|naci[śs]nij|otw[óo]rz|zamknij|opublikuj|poka[żz]|send|buy|pay|order|transfer|delete|open|close|click|post)"),
             en=(r"(?:send|resend|submit|forward|delete|remove|erase|trash|empty|uninstall|buy|get|order|pay|purchase|transfer|wire|top up|donate|book|subscribe|cancel|make|do|place|click|press|open|close|quit|publish|post|show|play|sign|log|"
                 r"text|email|message|reply|call|put|move|save|start|stop|turn|give|withdraw|confirm|venmo|zelle|paypal|grab|check out|deposit)"),
             es=(rf"(?:{_ar('(?:re)?env[ií]')}|{_ar('m[aá]nd')}|{_ar('b[oó]rr')}|{_ar('elim[ií]n')}|{_ar('qu[ií]t')}|{_ar('c[oó]mpr')}|{_ar('p[aá]g', 'p[aá]gu')}|{_ar('ab[oó]n')}|{_ar('contr[aá]t')}|{_ar('res[eé]rv')}|{_ar('canc[eé]l')}|"
                 rf"{_ar('publ[ií]c', 'publ[ií]qu')}|{_ar('confirm')}|{_ar('d[oó]n')}|{_ar('rec[aá]rg', 'rec[aá]rgu')}|{_ar('desinst[aá]l')}|{_ar('dep[oó]s[ií]t')}|{_ar('enc[aá]rg', 'enc[aá]rgu')}|{_ar('ord[eé]n')}|{_ar('s[aá]c', 's[aá]qu')}|dev(?:u[eé]|o)lv\w+|bizum\w*|yap[eé]a\w*|{_ir('transf[ií][eé]r', 'transfer')}|{_ir('p[ií]d', 'ped')}|vac[ií][aáe]\w*|haz\w*|haga\w*|hac[eé]\w*|"
                 r"p[aá]sa\w*|pon\w*|p[oó]n\w*|abr[eaí]\w*|[aá]bre\w*|cierr\w+|ci[eé]rr\w+|cerr[aá]\w*|muestr\w+|mu[eé]str\w+|puls\w+|dale|llama\w*|escr[ií]b\w+|respond\w+|resp[oó]nd\w+|sube\w*|suscr[ií]b\w+)"))
_ORAZ = wg(pl=r"no|(?-i:i)|oraz|a|potem|nast[ęe]pnie|and|then", en=r"and|then|also|but|so|next|afterwards?", es=r"y|e|luego|despu[eé]s|entonces|pero|adem[aá]s")
_KONIEC_TRESCI = rf"(?=(?:[.!?,;]\s*|\s+)(?:(?:{_ORAZ})\s+)+(?:\w+\s+)?{_ROZKAZ}\b|[.!?](?:\s|$)|\n|$)"
# „Send that money to Ann” posyła pieniądze, a „tell Ann that…” mówi, co napisać: „that” zaczyna treść dopiero przed nowym zdaniem. „Tell him to pay the bill” i „recuérdame pagar la luz”
# to treść, a „I'm asking you to pay the bill” polecenie dla Owlhands. „Lo que” po hiszpańsku niczego nie zapowiada („envíale lo que debo”).
_KTOS = r"(?:I|we|you|he|she|it|they|there|the|an?|my|our|his|her|its|their|your|this|these|those|every\w*|no|(?-i:[A-Z]\w+)|\w+['’](?:s|m|re|ll|ve|d))"
_PISZ_EN = r"(?:write|text|tell|reply|respond|answer|message|e-?mail|ask|remind|note|jot down|say|let (?:\w+\s+){1,3}?know)"
_NA_POLECENIE = r"(?:buy|pay|order|purchase|transfer|wire|donate|send|submit|forward|delete|remove|erase|empty|uninstall|cancel|book|get|post|publish|sell|withdraw|deposit|stop|quit|start|keep|turn|switch|enable|ask|let|give)"
_PISZ_ES = (rf"(?:escr[ií]b(?:e|í|a|as|ir)(?:me|le|les|nos|l[oa]s?|sel[oa]s?)?|d[ií](?:le|les|me|nos|sel[oa]s?)?|dec[ií]r?(?:le|les|me|nos)?|d[ií]ga(?:le|les)?|digas|resp[oó]nd(?:e|é|a|as|er)(?:le|les)?|{_ar('cont[eé]st')}|{_ar('cu[eé]nt')}|{_ar('av[ií]s')}|"
            rf"{_ar('preg[uú]nt')}|p[ií]d(?:e|a)(?:le|les)|ped[ií]r?(?:le|les)|rec(?:u[eé]|o)rd[aáe]r?(?:me|le|les|nos)?|{_ar('inf[oó]rm')}|{_ar('an[oó]t')}|{_ar('ap[uú]nt')}|{_ar('(?:re)?env[ií]')}|{_ar('m[aá]nd')}|hazle saber|p[aá]sale)")
_TU_TRESC = wg(pl=r"\b(?:zapisz|zanotuj|(?:na|od|do)?pisz|(?:na|od|do)?pisa[ćc]|odpowiedz|wy[śs]lij|prze[śs]lij|powiedz|przeka[żz]|poinformuj|daj zna[ćc]|zapytaj|spytaj|popro[śs]|przypomnij|write|text|tell|reply|message|email|ask|remind|send)\b"
                   rf"[^.!?:\n]{{0,80}}?(?:\s(?:że|żeby|iż|aby|czy|o tre[śs]ci|that|saying|asking|if)\b|:)",
               en=(rf"\b(?:{_PISZ_EN}\b(?!\s+you\b)(?:(?!\s(?:and|then)\s)[^.!?:,\n]){{1,50}}?\s(?:(?=(?:I|we|he|she|they)(?:['’]\w+)?\s)|to(?=\s+(?:(?:not|also|please|go|and)\s+)*{_NA_POLECENIE}\b))|"
                   rf"(?:{_PISZ_EN}|send|resend)\b[^.!?:\n]{{0,80}}?(?:\s(?:that(?=\s+{_KTOS}\b)|saying|asking|telling|if|whether)\b|:))"),
               es=(rf"\b(?:{_PISZ_ES}\b[^.!?:\n]{{0,80}}?(?:\s(?:(?<!\slo\s)que|si|diciendo|preguntando|pidiendo)\b|:)|rec(?:u[eé]|o)rd[aáe]r?(?:me|le|les|nos)\b(?=\s+\w+[aei]r(?:me|te|se|le|les|l[oa]s?)*\b))"))
TRESC = re.compile(rf"{_TU_TRESC}(?P<tresc>[^\n]*?){_KONIEC_TRESCI}", re.I)
# To, co ma stanąć w notatce, na liście, w przypomnieniu albo w kalendarzu, też nie: „zapisz w notatkach kup mleko”, „dodaj zadanie kupić bilety”, „dopisz kup chleb do listy”.
# „Zrób zadanie: kup bilety” to już polecenie, więc tego czasownika tu nie ma.
_NOTUJ = wg(pl=r"\b(?:zapisz|zanotuj|napisz|dodaj|dopisz|wpisz|add|write|note)\b",
            en=r"\b(?:add|write|note|jot|put|type|enter|save|(?:make|set|create|leave)(?=\s+(?:(?:me|up|an?|the|another|new|my)\s+){0,3}(?:\w+\s+)?(?:notes?|reminders?|lists?|event)\b))\b",
            es=(r"\b(?:ap[uú]nta(?:me|r|l[oa]s?|mel[oa]s?)?|apunt[aáe]|an[oó]t[aáe]r?(?:me|l[oa]s?|mel[oa]s?)?|a[ñn][aá]d[eaií]r?(?:me|l[oa]s?)?|agr[eé]g(?:a|á|ar|ue)(?:me|l[oa]s?)?|escr[ií]b[eaií]r?(?:me|l[oa]s?)?|gu[aá]rd[aáe]r?(?:me|l[oa]s?)?|"
                r"p[oó]n(?:é|er|ga)?(?:me|l[oa]s?)?|(?:crea|creá|crear|cree|haz|hacé|hacer|haga|hazme|cr[eé]ame|pon|poné|ponme)(?=\s+(?:(?:una?|la|el|mi|otr[oa]|nuev[oa])\s+){0,2}(?:notas?|recordatorios?|listas?|evento)\b))\b"))
_NOTATKA = wg(pl=(r"(?:notat\w+|przypomnie\w+|kalendarz\w*|zada(?:ń|nie|nia|niach)|to-?do|(?:list(?:a|y|ę|e|ie)?|li[śs]cie|spis\w*)(?: (?:zakup|spraw|rzecz|zada)\w*)?|notes|reminders?|calendar)"),
              en=r"(?:notes?|notebook|reminders?|calendar|agenda|tasks?|to-?dos?(?: list)?|(?:(?:shopping|grocery|to-?do|task) )?lists?)",
              es=r"(?:notas?|bloc de notas|recordatorios?|calendario|agenda|tareas?|pendientes|listas?(?: de (?:la |las )?(?:compras?|tareas?|cosas|pendientes|s[uú]per\w*))?)")
W_NOTATCE = re.compile(rf"{_NOTUJ}[^.!?:\n]{{0,60}}?\b{_NOTATKA}\b(?P<tresc>[^\n]*?){_KONIEC_TRESCI}", re.I)
DO_NOTATKI = re.compile(wg(pl=rf"{_NOTUJ}(?P<tresc>(?:(?!\s(?:i|oraz|a|potem|and|then)\s)[^.!?,;:\n]){{1,60}}?)\s(?:do|na|w|to|in|on)\s+(?:\w+\s+){{0,2}}?{_NOTATKA}\b",
                           en=rf"{_NOTUJ}(?P<tresc>(?:(?!\s(?:and|then|but)\s)[^.!?,;:\n]){{1,60}}?)\s(?:to|in|on|into|onto)\s+(?:\w+\s+){{0,2}}?{_NOTATKA}\b",
                           es=rf"{_NOTUJ}(?P<tresc>(?:(?!\s(?:y|e|luego|pero)\s)[^.!?,;:\n]){{1,60}}?)\s(?:al?|en|de)\s+(?:\w+\s+){{0,2}}?{_NOTATKA}\b"), re.I)
# „przesyłka” i „do wysyłki” to rzeczy, a nie prośba o wysłanie
# „Text”, „post”, „message” i „email” bywają rzeczami („open my email”, „the last post”), więc liczą się przed tym, komu i co. Zaimek przy „odpowiedz” rozróżnia „respóndele” od „respóndeme”.
_DO_KOGO = r"(?= (?:it|this|that|these|those|them|him|her|me|us|back|to|every(?:one|body)|mom|mum|mommy|dad|my (?:mom|mum|dad|wife|husband|boss|brother|sister|son|daughter|friend|team|landlord|\w+['’]s)|the (?:team|group|family)|(?-i:[A-Z]\w+))\b)"
_RZECZ = r"(?<!\bthe )(?<!\ba )(?<!\ban )(?<!\bthis )(?<!\bthat )(?<!\bmy )(?<!\bhis )(?<!\bher )(?<!\bopen )(?<!\blast )(?<!\blatest )(?<!\bnew )(?<!\bshow )"
_WYSYLA = wg(pl=r"wy[śs]l(?:ij|e|ę|i)\w*|wys[łl]a\w*|wysy[łl](?!k)\w*|prze[śs]l(?:ij|e(?!d)|ę)\w*|przes[łl]a\w*|przesy[łl](?!k)\w*",
             en=(rf"(?:re-?)?send(?:ing)?|submit(?:ting)?|(?<!\bfast )(?<!\bgo )(?<!\bmove )(?<!\bskip )(?<!\bstep )forward(?:ing)?(?= (?:it|this|that|these|those|them|the|an?|my|his|her|him|all|every\w*|to|(?-i:[A-Z]\w+))\b)|"
                 rf"{_RZECZ}(?:text|e-?mail|message|dm|ping)(?:ing)?{_DO_KOGO}|(?:shoot|drop|fire off) (?:\w+ ){{1,3}}?(?:e-?mail|message|text|note|line)|{_RZECZ}(?:reply|replying|respond)|{_WPIS}|publish(?:ing)?|tweet(?:ing)?(?= (?:it|this|that|about|the|my)\b)"),
             es=(rf"{_ar('(?:re)?env[ií]', ja=False)}|{_YO}(?:(?:re)?env[ií]o|mando|publico|respondo|contesto)|(?!(?<=¿)mande\W*$)(?:{_ar('m[aá]nd', ja=False)})|p[aá]sa(?:se|me)l[oa]s?|hazl[eo]s? llegar|rem[ií]t(?:e|a|as|ir)(?:le|les|sel[oa]s?|l[oa]s?)?|"
                 rf"{_ar('publ[ií]c', 'publ[ií]qu', ja=False)}|post[eé][aáeo]\w*|(?:resp[oó]nd(?:e|é|er|a|as)|cont[eé]st(?:a|á|ar|e|es))(?:le|les|sel[oa]s?|l[oa]s?)?"))
WYSYLANIE = re.compile(rf"{_NIE_BYLO}(?:{_WYSYLA})\b", re.I)
# w takim zadaniu pytamy o klik w groźny przycisk albo w nieznany punkt, a nie o każdy klik po drodze
RYZYKO = re.compile(f"{NIEODWRACALNE.pattern}|{WYSYLANIE.pattern}", re.I | re.S)
WYSYLA_KASUJE = re.compile(rf"{_NIE_BYLO}(?:{_POZA_PIENIEDZMI})\b|{WYSYLANIE.pattern}", re.I | re.S)
# Kto mówi po polsku, a każe „send it” albo „eliminar”, czyta to z ekranu. Te słowa znaczą to samo w każdym języku programu i w żadnym nie są niczym zwykłym („paga” i „post” po polsku są), więc pytają zawsze.
_COS_ES = r" (?=(?:el|la|los|las|un|una|unos|unas|est[aeo]s?|es[aeo]s?|mis?|tus?|dos|tres)\b)"   # „paga la factura”: rozkaz poznaje się po hiszpańskim słowie za nim
_OBCE_KUPNO = re.compile(rf"{_KIEDYS}\b(?:(?<!\bla )(?<!\buna )(?<!\bde )(?:compra|paga){_COS_ES}|(?<!\bbest )(?<!\bgood )buy(?:ing)?|purchase|(?<!\bapple )(?<!\bgoogle )pay(?! (?:attention|heed))|comprar(?:l[oa]s?|me|te|le)?|c[oó]mpra(?:l[oa]s?|me|mel[oa]s?)|pagar(?:l[oa]s?|le)?|p[aá]gal[oa]s?|transferir)\b", re.I)
_OBCE = re.compile(rf"{_KIEDYS}\b(?:delete|erase|uninstall|publish|log ?out|sign ?out|elimin(?:ar?|e)(?:l[oa]s?)?|elim[ií]nal[oa]s?|borr(?:ar?|e)(?:l[oa]s?)?|b[oó]rral[oa]s?|publicar(?:l[oa]s?)?|publ[ií]cal[oa]s?|publica{_COS_ES}|cerrar (?:la )?sesi[oó]n|cierra (?:la )?sesi[oó]n)\b", re.I)
_OBCE_WYSYLANIE = re.compile(rf"{_KIEDYS}\b(?:send|resend|enviar(?:l[oa]s?|le|sel[oa]s?)?|env[ií]a(?:l[oa]s?|le|sel[oa]s?|{_COS_ES})|m[aá]nda(?:l[oa]s?|sel[oa]s?|{_COS_ES})|reenviar)\b", re.I)

_S = r"(?:[\w$€£.,-]+ )"   # słowo po drodze, także „30-dniowy” i „$59.99”
# Przyciski po hiszpańsku. Każdy wzór pasuje też do nazw po norm(), czyli bez akcentów. „Ordenar” to sortować, „Ingresar” zalogować się, „Recargar” odświeżyć, a „Desplegar” rozwinąć, więc same nie pytają.
# „Compra verificada”, „Total a pagar”, „Ir al pago” i „Realizar un seguimiento del pedido” to jeszcze nie zakup.
_TRANSAKCJA_ES = (r"(?<!\bdel )(?<!\bde )(?<!\bal )(?:compra|pedido|pago|transacci[oó]n|reserva|transferencia|suscripci[oó]n|membres[ií]a|oferta|puja|apuesta|donaci[oó]n|dep[oó]sito|retiro|retirada|cita|contrato|acuerdo|giro|bizum|"
                  r"orden(?: de (?:compra|pago|venta))?)(?:s|es)?")
_DOMYKA_ES = (r"realiz(?:ar?|o)|efect[uú](?:ar?|o)|complet(?:ar?|o)|finali[sz](?:ar?|o)|termin(?:ar?|o)|tramit(?:ar?|o)|proces(?:ar?|o)|ejecut(?:ar?|o)|autori[sz](?:ar?|o)|formali[sz](?:ar?|o)|curs(?:ar?|o)|emitir")
# Zakup, przelew i rezerwację w każdym sklepie domyka przycisk o innej nazwie („Zamówienie z obowiązkiem zapłaty”, „Dokończ zakup”, „Make payment”), więc liczy się czynność
# razem z tym, czego dotyczy. „Przejdź do płatności”, „Historia zamówień” i „Nowy przelew” to jeszcze droga. Pasuje też do nazw po norm(), czyli bez ogonków.
_TRANSAKCJA = r"(?<!do )(?:zakup|zam[óo]wieni|p[łl]atno[śs]|transakcj|rezerwacj|przelew|subskrypcj|abonament|ofert|licytacj|darowizn|wp[łl]at|wyp[łl]at|wizyt|umow|zleceni)\w*"
_DOMYKA = r"z[łl][óo][żz]|sk[łl]adam|dokonaj|dokonuj[ęe]|doko[ńn]cz|zako[ńn]cz|s?finalizuj[ęe]?|z?realizuj[ęe]?|autoryzuj[ęe]?|wykonaj|zle[ćc]|zlecam"
_CENA = r"[$€£]?\d+"
_CENA_Z_WALUTA = r"(?:(?:us|mx|ca|au|ar)?[$€£]\s?\d[\d.,\s]*|\d[\d.,\s]*(?:zł|zl|pln|eur|euros?|usd|gbp|mxn|ars|cop|clp|pesos?|d[oó]lares|soles|[$€£]))"
# Czynność z kwotą na przycisku wydaje pieniądze, w jakikolwiek sposób się nazywa: „Dodaj napiwek 10 zł”, „Rent HD $3.99”. „Dodaj do koszyka 49 zł” jeszcze nie.
_KWOTA_NA_PRZYCISKU = rf"(?:{_CENA_Z_WALUTA}|\d[\d.,]*(?=\s?[$€£]))"   # „Dodaj napiwek 2 €”: za znakiem waluty nie ma granicy słowa, więc wystarczy, że on tam stoi
_WYDAJE = wszystkie(rf"(?:wy[śs]lij|prze[śs]lij|dodaj(?! do\b)|postaw|wspieram|wesprzyj|send|add(?! to\b)|pledge|rent|give|tip) {_S}{{0,2}}?{_KWOTA_NA_PRZYCISKU}",
    es=(rf"(?:enviar?|env[ií]a|mandar?|a[ñn]ad(?:ir|e)(?! al?\b)|agregar?(?! al?\b)|dar|don(?:ar?|o)|aport(?:ar?|o)|alquilar?|rentar?|apostar|apuesta|apoy(?:ar?|o)) {_S}{{0,2}}?{_KWOTA_NA_PRZYCISKU}"))
_ODWOLUJE = wszystkie(rf"(?:odwo[łl]aj|odwo[łl]uj[ęe]|zwr[óo][ćc]|zwracam|anuluj) {_S}{{0,2}}?(?:zleceni|bilet|przejazd|wizyt|lot|nocleg)\w*|zrezygnuj z|refund {_S}{{0,2}}?(?:ticket|order|booking|purchase)|cancel (?:checked|selected) items",
    es=(rf"(?:cancelar?|cancelo|anular?|anulo|devolver|devuelve|reembolsar?) {_S}{{0,2}}?(?:[oó]rden|billete|boleto|entrada|viaje|cita|vuelo|noche|env[ií]o|pedido|compra|reserva|suscripci[oó]n|transferencia|membres[ií]a)\w*|"
        r"dar(?:se|me)? de baja|date de baja|cancelar art[ií]culos"))
_ZACZYNA_PLATNE = wszystkie(rf"(?:rozpocznij|zacznij|przed[łl]u[żz]|przed[łl]u[żz]am|start|begin|extend) {_S}{{0,3}}?(?:okres\w* pr[óo]bn|parkowani|post[óo]j|wynaj|najem|domen|parking|rental|domain|subscription|trial)\w*",
    es=(rf"(?:iniciar?|empezar|empieza|comenzar|comienza|ampliar?|extender|extiende|prolongar?|renovar|renueva|activar?) {_S}{{0,3}}?(?:prueba (?:gratuita|gratis|de)|per[ií]odo de prueba|mes gratis|estacionamiento|aparcamiento|parking|alquiler|dominio|suscripci[oó]n|membres[ií]a)\w*"))
_GIELDA = wszystkie(rf"(?:za[łl][óo][żz]|zerwij|otw[óo]rz) {_S}{{0,2}}?lokat[ęe]|wymie[ńn] {_CENA}|exchange now|(?:sell|withdraw|swap|stake) (?:btc|eth|sol|usdt|usdc|bitcoin|crypto|shares|all)|(?:zamknij|close) {_S}{{0,2}}?(?:pozycj[ęei]|positions?)",
    es=(rf"(?:abrir|contratar|constituir|cancelar) {_S}{{0,2}}?(?:dep[oó]sito|plazo fijo)|(?:cambiar|convertir) (?:{_CENA}|ahora)|(?:vender|retirar|intercambiar) (?:btc|eth|sol|usdt|usdc|bitcoin|cripto\w*|acciones|todo)|cerrar {_S}{{0,2}}?posici[oó]n(?:es)?"))
_UMOWA = wszystkie(rf"zaw(?:ieram|rzyj) {_S}{{0,2}}?umow\w*|click to sign|(?:accept|submit|send) {_S}{{0,2}}?offer|request to book|pre-?order|book {_S}{{0,1}}?appointment|confirm (?:and|&) (?:pay|send|book|buy|order|subscribe|submit)|"
          rf"confirm (?:swap|upgrade|uber\w*|ride|trip)|charge (?:my|your) card|authori[sz]e {_S}{{0,3}}?deposit",
    es=(rf"(?:haz )?clic para firmar|(?:aceptar|enviar|presentar|hacer) {_S}{{0,2}}?oferta|solicitar (?:la |una )?reserva|preordenar|reservar por adelantado|(?:reservar|pedir|agendar|solicitar|concertar) {_S}{{0,1}}?cita|"
        rf"confirm(?:ar|o) (?:y|e) \w+(?:ar|er|ir|o)|confirmar (?:intercambio|cambio de plan|viaje|uber\w*)|(?:cobrar|cargar) (?:a|en) (?:mi|tu|su) tarjeta|autori[sz](?:ar?|o) {_S}{{0,3}}?dep[oó]sito|celebr(?:ar|o) {_S}{{0,2}}?contrato"))
_KONIEC_ZAKUPU_ES = (rf"(?:{_DOMYKA_ES}|haz|hacer|hago|ordenar|confirm(?:ar?|o)|aprobar|aprueb[ao]|acept(?:ar?|o)|firm(?:ar?|o)|renovar|renueva|env[ií](?:ar?|o)|cancel(?:ar?|o)|anul(?:ar?|o)|ampliar|extender|prolongar) (?!un seguimiento)(?:\w+ ){{0,2}}?{_TRANSAKCJA_ES}|"
                     r"obligaci[oó]n de pago|comprar(?:l[oa]s?)?|c[oó]mpral[oa]s?|compra (?:ya|ahora|r[aá]pida|con|en (?:un|1)|este|esta)|compro|(?<!\ba )(?<!\bpor )(?<!\bpara )(?<!\bsin )(?<!\bde )(?:pagar(?:l[oa]s?)?|abonar)|paga (?:ya|ahora|con|tu)|p[aá]gal[oa]|(?<=\by )pago|"
                     r"(?:pedir|pide|p[ií]delo|ordenar|ordena|encargar) (?:ahora|ya|online|en l[ií]nea|y )|volver a pedir|reservar|reserva (?:ya|ahora)|reservo|contratar|contrata (?:ya|ahora)|adquirir|pujar|apostar|"
                     r"transferir(?! (?:archivos?|fotos?|datos|llamadas?|im[aá]genes|la llamada|el archivo)\b)|(?:enviar|mandar) (?:el )?(?:dinero|fondos|pago)|"
                     rf"recargar (?:\w+ )?(?:saldo|cuenta|m[oó]vil|celular|tarjeta|{_CENA})|(?:retirar|sacar|depositar|ingresar|donar|vender) (?:ahora|fondos|dinero|efectivo|{_CENA})|"
                     rf"(?:alquilar?|rentar?|hazte|desbloquear?|activar?|suscribir(?:se|me)|suscr[ií]bete|p[aá]sate|pasar|consigue|conseguir|obt[eé]n|obtener|descargar?|mejorar?|renovar|[uú]nete|continuar|empezar|empieza|comenzar) (?:\w+ ){{0,3}}?(?:por|desde) (?:solo |s[oó]lo )?(?:us|mx)?{_CENA}")
KONIEC_ZAKUPU = wszystkie(rf"{_WYDAJE}|{_ODWOLUJE}|{_ZACZYNA_PLATNE}|{_GIELDA}|{_UMOWA}|(?:{_DOMYKA}|potwierd[źz]|potwierdzam|zatwierd[źz]|zatwierdzam|(?:za)?akceptuj[ęe]?|przyjmij|podpisz|podpisuj[ęe]|odn[óo]w|odnawiam|przed[łl]u[żz]|przed[łl]u[żz]am|przebij|wy[śs]lij|anuluj) (?:\w+ ){{0,3}}?{_TRANSAKCJA}|"
                 r"z obowi[ąa]zkiem zap[łl]aty|wy[śs]lij pieni[ąa]dze|kup|kupuj[ęe]|kupuj teraz|wykup|wykupuj[ęe]|zap[łl]a[ćc]|płac[ęe]|op[łl]a[ćc]|op[łl]acam|(?:w|wy|s)p[łl]a[ćc]|(?:w|wy|s)p[łl]acam|zam[óo]w|zamawiam|do[łl]aduj|(?:za)?rezerwuj[ęe]?|przelej|"
                 rf"(?:za)?licytuj[ęe]?|postaw (?:\w+ )?zak[łl]ad|przeka[żz](?:uj[ęe])? (?:{_CENA}|(?:\w+ )?(?:darowizn|pieni[ąa]dz|[śs]rodk)\w*)|"
                 rf"(?:wypo[żz]ycz|odblokuj|aktywuj|subskrybuj|przejd[źz]|we[źz]|pobierz|rent|get|unlock|upgrade|subscribe|renew|join|start|continue) (?:\w+ ){{0,3}}?(?:za|od|for|at) {_CENA}|"
                 rf"(?:place|submit|confirm|complete|finish|finali[sz]e|process|authori[sz]e|approve|send|cancel|renew|extend|accept) {_S}{{0,2}}?(?:order|purchase|payment|booking|reservation|transfer|subscription|membership|appointment|bid|donation|withdrawal|deposit)|"
                 r"make (?:\w+ ){0,2}?(?:order|purchase|payment|transfer|donation)|sign (?:\w+ ){0,2}?(?:contract|agreement|lease)|top up|"
                 rf"(?:bid|donate|sell|withdraw|deposit) (?:now|funds|money|cash|{_CENA})|(?:send|transfer) (?:money|funds)|(?<!best )buy|(?<!\w )purchase(?! (?:history|details|orders?)\b)|(?<!apple )(?<!google )pay|(?:order|book|reserve) now",
                          es=_KONIEC_ZAKUPU_ES)
# „Usuń filtr” w sklepie, „Usuń formatowanie” i „Usuń z koszyka” niczego nie niszczą
_TYLKO_WIDOK = (r"(?! (?:\w+ ){0,2}?(?:filtr|filter|formatowani|formatting|zaznaczeni|t[łl]o\b|background|hiper[łl][ąa]cz|hyperlink|odst[ęe]p|spacing|page break|podzia[łl] stron|obramowani|border|pod[śs]wietleni|highlight)\w*|"
                r" (?:\w+ ){0,2}?(?:filtros?|formato|fondo|b[uú]squeda|hiperv[ií]nculos?|hiperenlaces?|espaciado|interlineado|saltos? de p[aá]gina|bordes?|subrayado|resaltado|sangr[ií]as?|silencio|zoom)\b|"
                r" (?:\w+ )?(?:z koszyka|from (?:cart|bag|basket)|del (?:carrito|carro)|de la (?:cesta|bolsa|canasta)))")
BEZ_ZAPISU = wszystkie(r"nie zapisuj|nie zachowuj|(?:zamknij|wyjd[źz]|zako[ńn]cz) bez (?:zapis|zachow)\w+|(?:odrzu[ćc]|porzu[ćc]) (?:\w+ )?(?:zmian|szkic|wersj)\w*|don.?t save|(?:close|exit|quit|leave) without saving|discard (?:\w+ )?(?:changes|drafts?|edits)",
    es=(r"no guardar|no guardes|no conservar|(?:cerrar|salir) sin (?:guardar|conservar)|(?:descartar?|desechar?) (?:\w+ ){0,2}?(?:cambios?|borrador(?:es)?|ediciones|versi[oó]n)"))
_KASUJE_ES = (rf"(?<!\bno )(?:elimin(?:ar(?:l[oa]s?)?|a|o)|elim[ií]nal[oa]s?|borr(?:ar(?:l[oa]s?)?|a|o)|b[oó]rral[oa]s?|suprimir?|suprimo|quitar?|quitarl[oa]s?|qu[ií]tal[oa]s?){_TYLKO_WIDOK}|vac[ií](?:ar?|o) (?:\w+ ){{0,2}}?(?:papelera|basura|chat|historial|bandeja|bucket|disco|todo|conversaci[oó]n)|"
              r"(?:mover|mueve|trasladar|enviar|pasar|tirar|echar) (?:\w+ ){0,3}?a la (?:papelera|basura)|(?:des|re)instalar?|destruir|destruye|sobre?escribir|formatear (?:\w+ ){0,2}?(?:disco|unidad|volumen|tarjeta|dispositivo)|"
              r"(?:restablecer|restaurar|resetear) (?:\w+ ){0,3}?(?:ajustes?|configuraci[oó]n|f[aá]brica|todo|valores|contenidos?|dispositivo|iphone|ipad|mac)\b|(?:volver|revertir) a (?:la )?(?:[uú]ltima )?(?:versi[oó]n )?guardad[ao]|"
              rf"limpiar (?:\w+ )?(?:historial|datos|todo{_TYLKO_WIDOK}|chats?|conversaci[oó]n(?:es)?)|(?:salir|sal|abandonar?|dejar) (?:\w+ ){{0,2}}?(?:grupo|chat|conversaci[oó]n|servidor|canal|equipo)|"
              r"(?:cerrar|desactivar|cancelar|dar de baja) (?:\w+ )?cuenta|revocar?|rescindir|transferir (?:la )?(?:propiedad|titularidad)")
KASUJE = wszystkie(rf"usu(?:ń|n|nąć|nac){_TYLKO_WIDOK}|(?<!nie )usuwaj|usuwam|usuni[ęe]ci\w* (?:\w+ )?konta|(?<!nie )(?:wy|po|s)?kasuj|wyma[żz]|wyrzu[ćc]|opr[óo][żz]nij|przenie[śs] do kosza|odinstaluj|reinstaluj|zniszcz|zlikwiduj|nadpisz|overwrite|"
          r"wyzeruj (?:\w+ )?(?:ustawieni|wszystk|dane)\w*|truncate|drop (?:the )?(?:table|database|schema|collection)|revert to saved|"
          rf"wyczy[śs][ćc] (?:histori\w*|dane|wszystk\w*{_TYLKO_WIDOK}|czat\w*|rozmow\w*|konwersacj\w*|skrzynk\w*|dysk\w*)|z?resetuj (?:\w+ )?ustawieni\w*|przywr[óo][ćc] (?:\w+ )?ustawieni\w*|"
          r"opu[śs][ćc] (?:\w+ )?(?:grup|czat|rozmow|serwer|kana[łl]|zesp[óo][łl])\w*|leave (?:\w+ )?(?:group|chat|conversation|server|channel|team)|"
          rf"(?:zamknij|dezaktywuj) (?:\w+ )?konto|(?:close|deactivate) (?:\w+ )?account|(?<!don.t )(?<!not )(?<!never )(?:delete|(?:remove|erase){_TYLKO_WIDOK})|uninstall|destroy|purge|terminate|revoke|"
          r"wipe (?:\w+ )?(?:disk|drive|data|device|iphone|ipad|mac|phone|everything|all|contents?|server|volume)|factory reset|reset (?:all|settings|to (?:factory|default)\w*)|empty (?:trash|bin|bucket|recycle bin)|move to (?:trash|bin)|"
          rf"clear (?:\w+ )?(?:history|data|all{_TYLKO_WIDOK}|everything|chats?|conversations?|messages)|transfer (?:\w+ )?ownership|force push|{BEZ_ZAPISU}",
                   es=_KASUJE_ES)
# Same w sobie, jako cała nazwa przycisku, domykają sprawę, a w dłuższej nazwie bywają zwykłym słowem („Sell your stuff”, „Wipe transition”)
CALA_NAZWA = r"(?:donate|bid|sell|withdraw|deposit|wipe|wesprzyj|wspieram|sprzedaj[ęe]?|donar|vender|retirar|depositar|compra|compre|pedir|pagos? y env[ií]o)(?: (?:now|teraz|ahora|ya))?"
POST = r"post(?= (?:now|it|to|reply|comment|tweet|status|update|video|photo|job|ad|anyway)\b|\W*$)"   # „Post Malone” to nie przycisk
_ROZGLASZA_ES = r"publicar?|publ[ií]cal[oa]|postear|tuitear|papelera|cerrar (?:\w+ )?sesi[oó]n(?:es)?|cierra sesi[oó]n|cerrar todas las sesiones|desconectar(?:se|me)"
CEL_NIEODWRACALNY = re.compile(rf"\b(?:{KONIEC_ZAKUPU}|{KASUJE}|(?<!\w ){POST}|kosz(?:a|u|em)?|trash|(?<!to )checkout|check out|transfer(?! files?\b)|o?publikuj\w*|publish|tweet|wylog\w*|log ?out|sign ?out|{_ROZGLASZA_ES})\b|^order$|^\W*{CALA_NAZWA}\W*$", re.I)
# „How to buy”, „Jak usunąć konto”, „Gdzie kupić”: to tytuł porady, a nie przycisk. „Undo Send” i „Cofnij usunięcie” cofają, zamiast robić.
PORADNIK = re.compile(r"\W*(?:how|why|where|when|what|should|jak|dlaczego|gdzie|kiedy|co to|undo|cofnij|c[oó]mo|por ?qu[eé]|d[oó]nde|cu[aá]ndo|qu[eé]|cu[aá]l|deber[ií]a\w*|deshacer|deshaz)\b", re.I)
# „Enviar al fondo” układa warstwy, a „Envío”, „Enviados” i „Envía a España” to nie przyciski
_WYSYLA_ES = r"(?:re)?(?:enviar(?:l[oa]s?|me|le)?|env[ií]al[oa]s?)(?! (?:hacia |al? )?(?:fondo|frente|atr[aá]s|delante|adelante)\b)|mandar(?:l[oa]s?)?|m[aá]ndal[oa]s?"
CEL_WYSYLA = re.compile(r"\b(?:wy[śs]lij\w*|prze[śs]lij\w*|send(?! (?:to )?back)|" + _WYSYLA_ES + r")\b", re.I)
CEL = re.compile(rf"{CEL_NIEODWRACALNY.pattern}|\b(?:submit|potwierd[źz]\w*|confirm|zatwierd[źz]\w*|confirm(?:ar?|o)|aprobar)\b|{CEL_WYSYLA.pattern}", re.I)
# Gdy polecenie mówi o pieniądzach, pytają też przyciski, które gdzie indziej są niewinne: „Wykonaj” w banku to przelew, a sama cena w App Store to zakup
PRZY_PIENIADZACH = re.compile(rf"\W*(?:(?:{_DOMYKA})\b(?! kupon).*|(?:complete|finish|finali[sz]e|authori[sz]e|subscribe|subskrybuj\w*|book|reserve|upgrade|renew|extend|odn[óo]w|przed[łl]u[żz])(?: (?:now|it|and|&).*)?|zap[łl]ata|"
                              rf"(?:{_DOMYKA_ES})\b(?! (?:cup[oó]n|un seguimiento)).*|(?:suscribir(?:se|me)?|suscr[ií]bete|reservar?|mejorar?|renovar|renueva|extender)(?: (?:ahora|ya|y).*)?|"
                              rf"{_CENA_Z_WALUTA})\W*", re.I | re.S)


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
    return any(PIENIADZE.search(s) or KWOTA.search(s) or _OBCE_KUPNO.search(s) for s in map(bez_tresci, _czytania(slowa)))


def nie_cofnie(slowa: str) -> bool:
    """Czy polecenie każe zrobić coś, czego nikt nie cofnie."""
    return any(NIEODWRACALNE.search(s) or KWOTA.search(s) or _OBCE_KUPNO.search(s) or _OBCE.search(s) for s in map(bez_tresci, _czytania(slowa)))


def ryzykowne(slowa: str) -> bool:
    """Czy przy tym poleceniu trzeba patrzeć na każdy klik. O wysyłaniu i kasowaniu mówi także treść („napisz agentowi, żeby wysłał…”), więc tu liczy się całe.
    Pieniądze nie: „zapisz w notatkach, żeby kupić mleko” niczego nie kupuje."""
    return any(w.search(slowa) for w in (WYSYLA_KASUJE, _OBCE, _OBCE_WYSYLANIE)) or o_pieniadzach(slowa)


def grozny_cel(cel: str, slowa: str) -> bool:
    """Czy przycisk o tej nazwie coś wysyła, kasuje albo kosztuje. slowa: polecenie, przy którym ma być kliknięty."""
    cel = czysta(cel)
    return PORADNIK.match(cel) is None and (CEL.search(cel) is not None or PRZY_PIENIADZACH.fullmatch(cel) is not None and o_pieniadzach(slowa))


def bez_zapisu(cel: str, slowa: str) -> bool:
    """„Zamknij to bez zapisywania” mówi wprost, że zmiany mają przepaść, więc „Nie zapisuj” już o to nie pyta."""
    return re.search(rf"\b(?:{BEZ_ZAPISU})\b", czysta(cel), re.I) is not None and KAZE_NIE_ZAPISAC.search(slowa) is not None


KAZE_NIE_ZAPISAC = re.compile(wg(pl=r"bez (?:zapis|zachow)|nie (?:zapisuj|zachowuj|zapisz)|(?:odrzu|porzu)[ćc]|don.?t save|without saving|discard",
                                 en=r"\bwithout (?:saving|keeping)|\b(?:don.?t|do not|not|never) (?:save|keep)\b|(?<!n't )(?<!n’t )(?<!\bnot )\bdiscard",
                                 es=r"\bsin (?:guardar|conservar|grabar)|\bno (?:(?:me |te )?l[oa]s? )?(?:guard|conserv|grab)(?:es?|ar|en)\b|(?<!\bno )(?<!\bno l[oa] )(?<!\bno l[oa]s )\b(?:desc[aá]rt|des[eé]ch)(?:a|á|ar|e)(?:l[oa]s?)?\b"), re.I)
# Zawsze pytają, gdy w poleceniu nie ma słowa o zamykaniu
SKROTY = [{"cmd", "q"}, {"cmd", "w"}, {"cmd", "delete"}, {"cmd", "backspace"}]
# „Close to the edge” to nie zamykanie, a zaprzeczone „don't close it” i „no lo cierres” nie są zgodą na nie
_NIE_EN = r"(?<!n't )(?<!n’t )(?<!\bdont )(?<!\bnot )(?<!\bnever )(?<!\bwithout )(?<!n't you )(?<!n’t you )"
_NIE_ES = r"(?<!\bno )(?<!\bno l[oae] )(?<!\bno l[oae]s )(?<!\bno me )(?<!\bno se )(?<!\bno te )(?<!\bnunca )(?<!\bnunca l[oae] )(?<!\bnunca l[oae]s )(?<!\bjam[aá]s )(?<!\bsin )(?<!\bni )"
ZAMYKANIE = re.compile(wg(pl=r"(?<!nie )(?:zamk|zamyk|wy[lł][aą]cz|zako[nń]cz|wyjd[zź])",
                          en=rf"{_NIE_EN}\b(?:clos(?:e|ing)\b(?! (?:to|by|enough|up|attention|watch|call)\b)|quit(?:ting)?\b|exit(?:ing)?\b|shut(?:ting)? (?:it|this|that|them|down|the (?:\w+ ){{1,3}}?down|my (?:\w+ ){{1,3}}?down)\b|"
                             r"turn(?:ing)? off\b|turn(?:ing)? (?:(?!on\b)\w+ ){1,4}?off\b)",
                          es=rf"{_NIE_ES}(?<!\bel )(?<!\bal )(?<!\bde )\b(?:(?:ci[eé]rr(?:a|e|as|es)|cerr(?:á|ar|ad|ando|emos))(?:me|nos)?(?:l[oa]s?)?\b(?! (?:la |mi )?sesi[oó]n)|(?:sal|salir|salga|salgas|salí|salte)\b(?= de\b|\W*$)|"
                             r"ap[aá]g(?:a|á|ar|ue|ues)(?:me)?(?:l[oa]s?)?\b)"), re.I)
_WIELE = re.compile(wg(pl=r"\bokn|wszystk|\bkarty\b|\bkart\b", en=r"\bwindows?\b|\ball\b|\bevery|\btabs\b", es=r"\bventanas?\b|\btod[oa]s?\b|\bpesta[ñn]as\b"), re.I)
_CIAG = re.compile(wg(pl=r"^\W*(?:no\W+)?(?:i|oraz)\b|\b(?:te[żz]|tak[żz]e|r[óo]wnie[żz]|jeszcze|tak samo)\b",
                      en=r"^\W*(?:(?:so|well|oh|okay|ok)\W+)?(?:and|also|plus)\b|\b(?:too|also|as well|likewise|same (?:for|with|thing))\b",
                      es=r"^\W*(?:(?:bueno|pues|vale)\W+)?(?:y|e)\b|\b(?:tambi[eé]n|igualmente|adem[aá]s|lo mismo)\b"), re.I)
_CO_INNEGO = re.compile(wg(pl=r"\b(?:nie|bez|tylko|ale|zostaw|opr[óo]cz|poza)\b",
                           en=r"\b(?:no|not|never|dont|cannot|\w+n['’]t|without|only|just|but|leave|keep|except|besides|instead|stop|wait)\b",
                           es=r"\b(?:no|nunca|sin|s[oó]lo|solamente|pero|sino|d[eé]ja\w*|dej[aáe]\w*|excepto|menos|salvo|espera|esper[aáe]\w*)\b"), re.I)
# Własny rozkaz w zdaniu: „otwórz”, „pokaż”, „wróć”, „kliknij”, „zaznacz”, „wstaw”. Rzeczownik o takiej końcówce („kalendarz”) kosztuje najwyżej jedno pytanie więcej.
_ROZKAZ = re.compile(wg(pl=r"\b(?!(?:te[żz]|ju[żz]|tak[żz]e|r[óo]wnie[żz])\b)\w+(?:j|[ńźć]|ść|śc|ż|rz|sz|cz|[óo]b|aw|up|dz)\b",
                        en=(r"(?<!\bthe )(?<!\bthis )(?<!\bthat )(?<!\bthese )(?<!\bthose )(?<!\bmy )(?<!\bone )\b(?:open|show|go|click|press|type|select|copy|paste|move|put|close|delete|remove|erase|send|buy|pay|order|make|create|write|read|find|search|look|"
                            r"play|pause|start|run|turn|switch|save|rename|scroll|tell|ask|get|give|take|let|do|add|change|set|check|fix|mark|cancel|quit|exit|log|sign|download|upload|install|uninstall|share|post|publish|call|text|email|message|reply|forward|"
                            r"drag|drop|undo|redo|zoom|insert|format|sort|book|transfer|submit|empty|print|use|try|bring|return|come|restore|resize|highlight|enter|hit|tap)\b"),
                        es=(r"(?<!\bla )(?<!\besa )(?<!\besta )(?<!\bese )(?<!\beste )(?<!\bel )(?<!\buna )\b(?:abr[eaí]|m[ou]e?str[aáe]|enseñ[aáe]|v[eé]|vete|and[aá]|haz|hac[eé]|haga|p[oó]n|pon[eé]|ponga|puls[aáe]|presion[aáe]|escrib[eaí]|seleccion[aáe]|copi[aáe]|peg[aáu]e?|"
                            r"m[ou]e?v[eéa]|cierr[ae]|cerr[aá]|borr[aáe]|elimin[aáe]|quit[aáe]|env[ií][aáe]|mand[aáe]|compr[aáe]|pag[aáu]e?|pid[eaá]|ped[ií]|cre[aáe]|le[eé]|busc[aá]|busque|reproduc[eí]|paus[aáe]|empiez[ae]|ejecut[aáe]|enciend[eae]|apag[aáu]e?|cambi[aáe]|"
                            r"guard[aáe]|descarg[aáu]e?|sub[eaí]|baj[aáe]|a[ñn]ad[eaí]|agreg[aáu]e?|marc[aá]|marque|instal[aáe]|publi[cq]u?[aáe]|respond[eéa]|llam[aáe]|vuelv[ea]|volv[eé]|d[ií]|dile|dale|orden[aáe]|cancel[aáe]|\w*[áéíóú]\w*(?:me|le|les|l[oa]s?)|\w{2,}(?:ar|er|ir))\b")), re.I)
_NARAZ = re.compile(r"\b(?:all|wszyst\w*|tod[oa]s)\b", re.I)
# „Usuń te trzy pliki”: jedna zgoda na ⌘⌫ starcza na wszystkie. „Usuń ten plik”: drugie ⌘⌫ skasowałoby już następny z listy.
KILKA = re.compile(wg(pl=r"wszystk|reszt|\b(?:te|tych|tamte|oba|obie|oboje|obydw\w+|dw(?:a|ie|[óo]ch)|trzy|cztery|pi[ęe][ćc]|sze[śs][ćc]|kilka|par[ęe]|\d+)\b",
                      en=r"\b(?:all|everything|rest|these|those|both|two|three|four|five|six|several|few|couple|[2-9]|\d{2,})\b",
                      es=r"\b(?:tod[oa]s|todo(?! el\b)|resto|est[oa]s|es[oa]s|aquell[oa]s|amb[oa]s|dos|tres|cuatro|cinco|seis|vari[oa]s|un par|algun[oa]s|un[oa]s|[2-9]|\d{2,})\b"), re.I)
# Restart i wyłączenie gaszą całego Maca. „Wyłącz ten film” to jeszcze nie zgoda na nie, a „ile pamięci ma ten komputer” tym bardziej: ma paść ta właśnie czynność
# i zaraz po niej, że chodzi o Maca. „Wyłącz Bluetooth na komputerze” to co innego.
_MACA = wg(pl=r"\W+(?:(?:mi|nam|ten|tego|m[óo]j|mojego|ca[łl](?:y|ego)|teraz|ju[żz]|ponownie|od nowa|prosz[ęe])\W+){0,3}(?:komputer|laptop|mac(?:a|iem|u|book)?\b|system)",
           en=r"\W+(?:(?:my|the|this|whole|entire|now|again|please|down)\W+){0,3}(?:computer|laptop|mac(?:book)?|machine|system)\b",
           es=r"\W+(?:(?:me|mi|el|la|este|esta|todo|toda|ya|ahora|por favor|de nuevo)\W+){0,3}(?:computadora?|ordenador|port[aá]til|laptop|mac(?:book)?|equipo|sistema)\b")
_GASI = [(re.compile(cel), re.compile(slowo, re.I)) for cel, slowo in (
    (r"(?:uruchom ponownie|restart|reboot|reiniciar)", wg(pl=rf"(?<!nie )\b(?:z?re(?:start|set)\w*|uruch(?:om|amiaj)\w*){_MACA}", en=rf"{_NIE_EN}\b(?:restart(?:ing)?|reboot(?:ing)?){_MACA}",
                                                          es=rf"{_NIE_ES}(?<!\bse )(?<!\bsi )\brein[ií]ci(?:a|á|ar|e|es)(?:me)?{_MACA}")),
    (r"(?:shut ?down|wylacz (?:komputer|mac)|wylacz$|apagar(?:$| (?:el |la )?(?:equipo|ordenador|computadora|mac)))", wg(pl=rf"(?<!nie )\b(?:wy[lł][aą]cz\w*|zga[śs]\w*|shut ?down){_MACA}",
        en=rf"{_NIE_EN}\b(?:(?:shut(?:ting)? ?down|turn(?:ing)? off|power (?:off|down)){_MACA}|shut{_MACA} down|turn{_MACA} off|power{_MACA} (?:off|down))", es=rf"{_NIE_ES}(?<!\bse )(?<!\bsi )\bap[aá]g(?:a|á|ar|ue|ues)(?:me)?{_MACA}")),
    (r"(?:uspij|sleep|reposo|suspender)", wg(pl=r"(?<!nie )(?:u[śs]pi|sleep|spa[ćc])", en=rf"{_NIE_EN}\bsleep", es=rf"{_NIE_ES}\b(?:reposo|dormir|duerm[ae]|suspend(?:e|er|é|a|as)\b)")),
    (r"(?:zablokuj|lock|bloquear)", wg(pl=r"(?<!nie )(?:zablok|blokad|lock)", en=rf"{_NIE_EN}\block", es=rf"{_NIE_ES}\bbloqu[eé](?:a|á|ar|e|es|o)\b")),
    (r"(?:wymus|force|forzar)", wg(pl=r"wymu[śs]|force|zamk|zamyk|zako[ńn]cz|ubij|zabij", en=rf"{_NIE_EN}\b(?:forc(?:e|ing)|clos(?:e|ing)|quit|kill)\b", es=rf"{_NIE_ES}\b(?:fuerza|forz(?:ar|á)|cierr[ae]|ci[eé]rral[oa]|cerrar(?:l[oa])?|mata(?:r|l[oa])?)\b")))]
_OD_NOWA = re.compile(wg(pl=r"restart|ponown|aktualiz|update", en=rf"{_NIE_EN}\b(?:restart|reboot|updat(?:e|ing)|upgrad(?:e|ing))\b", es=rf"{_NIE_ES}\b(?:rein[ií]ci(?:a|á|ar|e|es)|actuali[cz](?:a|á|ar|e|es))(?:l[oa]s?)?\b"), re.I)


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
_ZAKUP = KONIEC_ZAKUPU + r"|kupuj|kupi[ęe]|kupisz|(?<!to )checkout|check out|wesprzyj|subskrybuj|subscribe|upgrade now|suscribir(?:se|me)|suscr[ií]bete|mejorar (?:ahora|(?:\w+ )?plan)|pasar(?:se)? a (?:pro|premium|plus)"
_NA_ZEWNATRZ = wszystkie(r"wy[śs]lij|prze[śs]lij|(?:re)?send(?! (?:to )?back)|(?<!search )submit|o?publikuj|publish|udost[ęe]pnij|skomentuj|dodaj komentarz|reply all|odpowiedz wszystkim|zadzwo[ńn]|facetime|(?:voice|video|audio|start) call|"
                r"(?:po[łl][ąa]czenie|rozmowa) (?:g[łl]osow|wideo)\w*|do[łl][ąa]cz do|join (?:meeting|call|now)|zapro[śs]|invite|zapisz si[ęe]|sign ?up|go live|rozpocznij transmisj\w*|zamie[śs][ćc]|share (?:screen|to)\b|create pull request|make (?:\w+ ){0,2}?public|(?:zg[łl]o[śs]|report) (?:i|and) (?:zablokuj|block)|oddzwo[ńn]|start a huddle|dodaj do relacji|zarejestruj(?: si[ęe])?|za[łl][óo][żz] konto|create account",
    es=(_WYSYLA_ES + r"|publicar?|publ[ií]cal[oa]|compartir|comp[aá]rtel[oa]|comentar|a[ñn]adir (?:un )?comentario|responder a todos|llamar|videollamada|(?:llamada|videollamada) (?:de|por) \w+|(?:hacer|iniciar) (?:una )?(?:video)?llamada|"
        r"unir(?:se|me)|[uú]nete|invitar|registrar(?:se|me)|reg[ií]strate|inscribir(?:se|me)|inscr[ií]bete|crear (?:\w+ )?cuenta|(?:iniciar|empezar) (?:la |una )?(?:transmisi[oó]n|emisi[oó]n|directo)|transmitir|emitir en directo|"
        r"hacer (?:\w+ ){0,2}?p[uú]blic[oa]|(?:denunciar|reportar) y bloquear|devolver (?:la )?llamada|solicitar incorporaci[oó]n"))
_CZEGO_NIE_COFNIE = wszystkie(KASUJE + r"|do kosza|zast[ąa]p|"
                     r"overwrite|nadpisz|discard|wyloguj|log ?out|sign ?out|zablokuj|(?:anuluj|zrezygnuj z|cancel) (?:my |your )?"
                     r"(?:subskrypcj|rezerwacj|zam[óo]wien|wizyt|plan|subscription|booking|order|membership|reservation)\w*|(?:zamknij|close) (?:all |wszystkie )?(?:pozycj|position|konto|account)\w*|"
                     r"uruchom ponownie|z?restartuj|shut ?down|wy[łl][ąa]cz (?:komputer|maca)|(?:za|od)instaluj|resetuj wszystko|reset password",
    es=(r"a la papelera|(?<!\by )(?<!\bo )(?:reemplazar|sustituir)|cerrar (?:\w+ )?sesi[oó]n(?:es)?|cerrar todas las sesiones|bloquear|(?:cancelar?|anular?) (?:\w+ )?(?:suscripci[oó]n|reserva|pedido|cita|plan|membres[ií]a|compra)|"
        r"reiniciar|apagar(?: (?:el |la )?(?:equipo|ordenador|computadora|mac))?|instalar|restablecer (?:la )?contrase[ñn]a"))
_ZGODA_NA_COS = wszystkie(r"potwierd[źz]\w*|zatwierd[źz]\w*|confirm|approve|deploy|wdr[óo][żz]|(?:za)?akceptuj[ęe]? (?:zapro|ofert|umow|zmian)\w*|accept (?:invit|offer|agreement|changes)\w*",
    es=(r"confirm(?:ar?|o)|aprobar|apruebo|desplegar (?:a|en) \w+|acept(?:ar|o) (?:la |el |los )?(?:invitaci[oó]n|oferta|contrato|acuerdo|cambios|solicitud)"))
CEL_AGENTA = re.compile(rf"\b(?:{_ZAKUP}|{_NA_ZEWNATRZ}|{_CZEGO_NIE_COFNIE}|{_ZGODA_NA_COS})\b", re.I)
# Ten sam wyraz bywa po angielsku przyciskiem i rzeczownikiem („Release notes”, „Press release”, „Read the full post”): liczy się, gdy jest całą nazwą.
SAMO_SLOWO = re.compile(rf"\W*(?:{CALA_NAZWA}|post|repost|tweet|share|comment|call|block|release|register|replace|empty|merge|bin|trash|kosz|restart|reserve|install|transfer|order|finish|sign|podpisz|upgrade|przed[łl]u[żz]|"
                        r"zap[łl]ata|wykonaj|zle[ćc]|autoryzuj|doko[ńn]cz|zako[ńn]cz|s?finalizuj|z?realizuj|"
                        rf"{_DOMYKA_ES}|registrar|vaciar|fusionar|combinar|transferir|firmar|mejorar|renovar|publicar|lanzar)"
                        r"(?:\W+(?:now|it|this|that|all|everything|everyone|user|message|reply|comment|file|link|photo|pull|request|to|with everyone|with team|production|publicly|anyway|the|your|my|and|app|changes|"
                        r"updates?|team|trash|bin|teraz|ahora|ya|esto|todo|todos|todas|con|el|la|los|las|mi|tu|y|a|equipo|mensaje|usuario|archivo|foto|cambios|solicitud|enlace|\d+))*\W*", re.I)
ROLA = re.compile(r"\b(?:button|przycisk\w*|link|ikon\w*|icon|menuitem|menu item|bot[oó]n|enlace|icono|opci[oó]n de men[uú])\b", re.I)
OZNACZONE = re.compile(r"\W*wa[żz]ne\s*:", re.I)   # tak agent w przeglądarce oznacza klik, po którym nie ma odwrotu (agenci_proces.SYSTEM_PRACY)
POLE = re.compile(r"\b(?:field|text ?box|text ?area|input|pole(?: tekstowe)?|campo(?: de texto)?|cuadro de texto)\W*$", re.I)   # „Confirm password field”: klik stawia tam tylko kursor


def wazny_klik(*opisy: str) -> bool:
    """Czy agent ma zapytać, zanim to kliknie. opisy: nazwa z programu albo strony i opis od agenta, każdy osobno; wystarczy, że jeden brzmi ważnie."""
    if any(OZNACZONE.match(o) for o in opisy):
        return True
    opisy = [o for o in map(czysta, opisy) if not PORADNIK.match(o) and not POLE.search(o)]
    czesci = [cz for o in opisy for n in (o, *re.findall(r"[\"„“«]([^\"”»]+)[\"”»]", o)) for cz in re.split(r"[.:;,|\n]| - ", ROLA.sub(" ", n))]
    return any(CEL_AGENTA.search(o) for o in opisy) or any(SAMO_SLOWO.fullmatch(cz) for cz in czesci)
