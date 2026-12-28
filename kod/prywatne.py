"""Na co Owlhands nie patrzy: hasła, banki, logowanie, zdrowie, okna prywatne. Jedna lista dla obserwatora ekranu (widzi.py), dla czekania i dla Astry (refleks_rece.py)."""
import re

from nazwy import norm

# Tu nie notuje nic, nawet nazwy.
PROGRAMY_NIE = re.compile(r"^(passwords|hasła|keychain access|dostęp do pęku kluczy|1password.*|bitwarden.*|dashlane.*|lastpass.*|keepass\w*|proton pass|nordpass|enpass|authy.*|"
                          r"securityagent|coreautha|loginwindow|wallet|portfel|universalaccessauthwarn|"
                          r"contrase[ñn]as|acceso a llaveros|cartera|billetera|keeper.*|roboform.*|strongbox.*|health|zdrowie|salud)$", re.I)
STRONY_NIE = re.compile(r"(^|\.)(mbank|ipko|pkobp|inteligo|ing|ingbank|santander|bzwbk|erstebank|pekao\w*|bankmillennium|millenet|aliorbank|bnpparibas|credit-agricole|velobank|nestbank|bosbank|"
                        r"citibank\w*|citi|revolut|wise|paypal|blik|przelewy24|payu|tpay|n26|chase|hsbc|barclays|binance|coinbase|kraken|zonda\w*|"
                        r"1password|bitwarden|lastpass|dashlane|pacjent|medicover|luxmed|enel|znanylekarz|podatki|login|accounts|konto|sso|auth|"
                       # Stany, Wielka Brytania, Kanada, Australia: banki i giełdy, zdrowie, podatki
                       r"bankofamerica|wellsfargo|capitalone|usbank|pnc|truist|ally|discover(?=\.com)|americanexpress|amex|schwab|fidelity|vanguard|robinhood|etrade|sofi|chime|navyfederal|usaa|td|tdbank|rbc\w*|scotiabank\w*|bmo|cibc|"
                       r"lloydsbank|halifax\w*|natwest|rbs|nationwide|monzo|starlingbank|tsb|firstdirect|commbank|westpac|nab|anz|venmo|cash|zellepay|"
                       r"mychart\w*|kaiserpermanente|nhs|nhsapp|healthcare|cvs|walgreens|zocdoc|teladoc|labcorp|questdiagnostics|cigna|aetna|medicare|patient\w*|irs|turbotax|creditkarma|experian|ssa|signin|account|myaccount|keepersecurity|"
                       # Hiszpania i Ameryka Łacińska
                       r"banc[oa]\w*|bbva\w*|caixabank\w*|bankinter|sabadell|bancsabadell|unicaja\w*|kutxabank|ibercaja|abanca|cajamar|openbank|evobanco|cajarural|ruralvia|banamex|citibanamex|banorte|bancoppel|inbursa|nubank|mercadopago|brubank|uala|"
                       r"naranjax|davivienda|nequi|daviplata|bci|itau|viabcp|interbank|yape|bizum|"
                       r"doctoralia|sanitas|adeslas|quironsalud|imss|issste|lamevasalut|misalud|saludresponde|osde|swissmedical|agenciatributaria|hacienda|afip|sat\.gob|clave|seg-social|acceso|cuentas?|ingresar)\.", re.I)
TYTULY_NIE = re.compile(r"\b(bank|banku|bankowo\w+|banking|banca|banco|credit union|passwords?|contrase[ñn]as?|inicia sesi[oó]n|acceder|ingresar|identif[ií]cate|two-factor|verificaci[oó]n en dos pasos|"
                        r"medical records?|(?:lab|blood|medical) (?:test )?results|patient portal|prescriptions?|tax return|resultados (?:m[eé]dicos|de (?:los |tus )?an[aá]lisis|de laboratorio)|histori(?:a|al) cl[ií]nic[oa]|receta (?:electr[oó]nica|m[eé]dica)|cita m[eé]dica|declaraci[oó]n de la renta|"
                        r"zaloguj|logowanie|log ?in|sign ?in|e-?recept\w*|wyniki badań|anmelden|einloggen|se connecter|connexion|iniciar sesi[oó]n|acced[ei]|iniciar sess[aã]o|"
                        r"inloggen|aanmelden|logga in|log ind|logg inn|přihlášení|přihlásit|войти|вход|увійти)\b|ログイン|サインイン|登录|登入|로그인", re.I)
PRYWATNE = re.compile(r"inc[oó]gnito|inkognito|инкогнито|інкогніто|inprivate|private browsing|przeglądanie prywatne|prywatne przeglądanie|okno prywatne|private window|"
                      r"navigation privée|privates? (?:surfen|fenster)|navegaci[oó]n privada|ventana privada|navega[cç][aã]o (?:privada|an[oó]nima)|navigazione (?:privata|anonima|in incognito)|privénavigatie|privat surfning|anonymní|"
                      r"シークレット|プライベートブラウズ|无痕|無痕|隐私浏览|시크릿|개인정보 보호 브라우징", re.I)
# Znaczek przy pasku adresu bywa z rzeczownikiem: „Tryb incognito”, „Incognito mode”. Cały napis, bo „Otwórz link w oknie incognito” to tylko pozycja menu.
ZNACZEK = re.compile(rf"(?:(?:tryb|okno|karta|modo|mode|modus|navigation|navigazione|ventana|janela|finestra|fenêtre|режим|вікно|окно)\s+)?(?:{PRYWATNE.pattern})(?:[\s-](?:mode|modus|window|tab|fenster))?", re.I)
LICZNIK = re.compile(r"\s*\(\d+\)$")          # „Incognito (2)”: tyle jest takich okien
# Płatności: tylko gdy obraz miałby wyjść do kogoś jeszcze (Astra).
STRONY_PLATNE = re.compile(r"(^|\.)(stripe|paypal|payu|przelewy24|tpay|dotpay|blik|adyen|klarna|braintree\w*|paddle|checkout|pay|payments?|platnosc\w*|secure|worldpay|mollie|gumroad|wise|skrill|paysafecard|autopay|"
                           r"squareup|venmo|cash|afterpay|affirm|authorize|mercadopago|redsys|bizum|pagos?|conekta|openpay|webpay|transbank|wompi|epayco|culqi|oxxopay)\.|"
                           r"/(?:checkout|payments?|billing|place-?order|platnosc\w*|kasa|zamowienie|pagos?|pagar|caja|finalizar-(?:compra|pedido)|tramitar-pedido|realizar-pedido)(?:[/?#]|$)", re.I)
TYTULY_PLATNE = re.compile(r"\b(billing|(?:complete|place) (?:your )?(?:order|purchase)|pagos|finalizar (?:la |tu )?(?:compra|pedido)|tramitar (?:el |tu )?pedido|realizar (?:el )?pedido|p[łl]atno[śs]\w*|zap[łl]a[ćc]|zap[łl]at\w+|kasa|checkout|payments?|pay (?:with|now)|bezahl\w*|zahlung\w*|paiement|payer|pago|pagar|pagamento|betaling|betalen|оплата)\b|支払|付款|결제", re.I)
# Tu notuje sam fakt, że coś przyszło, bez słowa treści: rozmowy, poczta, terminale.
PROGRAMY_FAKT = re.compile(r"^(messages|wiadomości|whatsapp.*|telegram.*|signal|messenger.*|discord.*|slack|microsoft teams.*|teams|mail|poczta|microsoft outlook|outlook|spark.*|viber.*|skype.*|"
                           r"thunderbird|mimestream|superhuman|facetime|telefon|phone|zoom.*|webex.*|"
                           r"terminal|iterm2?|warp|ghostty|kitty|alacritty|wezterm|hyper|tabby|"
                           r"mensajes|correo|tel[eé]fono|google (?:chat|messages)|wechat|line|kakaotalk|threema|element|beeper|airmail.*|canary mail.*|proton mail.*|gmail)$", re.I)
STRONY_FAKT = re.compile(r"(^|\.)(web\.whatsapp|messenger|mail\.google|outlook\.\w+|poczta\.\w+|poczta|teams\.\w+|web\.telegram|discord|slack|meet\.google|mail\.proton|zoom|mail\.\w+|correo|chat\.google|voice\.google|messages\.google)\.|/(?:messages|direct|mensajes)(?:/|$)", re.I)
# Tu okno bez adresu to nie „gra poza internetem”, tylko strona, o której nic nie wiadomo.
PRZEGLADARKI = re.compile(r"^(safari.*|google chrome.*|chromium|firefox.*|microsoft edge.*|arc|brave.*|opera.*|vivaldi|orion.*|dia|comet|zen.*|duckduckgo|tor browser|librewolf|chatgpt atlas)$", re.I)
NIE, FAKT, TAK = "nie", "fakt", "tak"


def platnosc(adres: str, tytul: str) -> bool:
    return STRONY_PLATNE.search(re.sub(r"^\w+://", "", adres).split("?", 1)[0]) is not None or TYTULY_PLATNE.search(tytul) is not None


def strefa(program: str, adres: str, strona: str, tytul: str, haslo: bool, nazwy, pomijane) -> str:
    """NIE, FAKT albo TAK dla okna. haslo: czy jest w nim pole na hasło. nazwy: nazwy tego, co widać (okno prywatne poznaje się po znaczku). pomijane: na co kazał nie patrzeć użytkownik."""
    program, adres = program.strip(), re.sub(r"^\w+://", "", adres or strona)
    host = adres.split("/", 1)[0]
    if (haslo or PROGRAMY_NIE.match(program) or any(norm(program) == norm(p) or p and norm(p) in norm(strona) for p in pomijane) or host and STRONY_NIE.search(host)
            or TYTULY_NIE.search(tytul) or PRYWATNE.search(tytul) or any(len(n) < 40 and ZNACZEK.fullmatch(LICZNIK.sub("", n.strip())) for n in nazwy)):
        return NIE
    return FAKT if PROGRAMY_FAKT.match(program) or adres and STRONY_FAKT.search(adres) else TAK
