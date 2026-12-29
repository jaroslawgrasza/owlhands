"""Agenci w tle, klikanie po nazwie i sesje Claude'a w każdym języku: o co pyta, zanim coś wyśle, usunie, kupi albo zamknie, co mówi człowiekowi i co rozumie z tego, co on mówi.
Napisy na ekranie są w języku programu albo strony, a nie Owlhands, więc „Eliminar” pyta tak samo przy każdym jej języku, także przy polskim."""
import os
import subprocess
import sys

if "OWLHANDS_JEZYK" not in os.environ:   # w_jezyku puszcza tylko dwa języki, a tu liczy się i polski
    kody = []
    for j in ("pl", "en", "es"):
        print(f"---- {j}", flush=True)
        kody.append(subprocess.run([sys.executable, "-u", *sys.argv], env=os.environ | {"OWLHANDS_JEZYK": j}).returncode)
    sys.exit(max(map(abs, kody)))
from w_jezyku import J  # noqa: E402

from przebieg import BLEDY, atrapa, s, sprawdz, zadanie  # noqa: E402, I001
import json  # noqa: E402
import re  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import agenci  # noqa: E402
import agenci_proces as ap  # noqa: E402
import aplikacje as apl  # noqa: E402
import do_sesji  # noqa: E402
import nazwy  # noqa: E402
import po_nazwie as pn  # noqa: E402
import ryzyko  # noqa: E402
import sesje_claude  # noqa: E402
import siec  # noqa: E402
import tablica  # noqa: E402
import zwinnosc as zw  # noqa: E402
from drzewo import Element, Pozycja  # noqa: E402
from jezyk import wg  # noqa: E402
from udawany_ekran import Ekran, el  # noqa: E402

KOD = Path(__file__).parent.parent
SLOWNIK = json.loads((KOD / "jezyki/agenci.json").read_text("utf-8"))

# ---------- przyciski, po których nie ma odwrotu ----------
KASUJE = {"pl": ["Usuń", "Usuń wszystko", "Kup", "Kup teraz", "Zapłać", "Zapłać 20 zł", "Opublikuj", "Przelej", "Opróżnij Kosz", "Przenieś do Kosza", "Wyloguj", "Zamknij bez zapisywania", "Nie zapisuj", "Odrzuć zmiany", "Odinstaluj"],
          "en": ["Delete", "Delete All", "Remove", "Erase", "Buy", "Buy Now", "Pay", "Pay $20", "Purchase", "Place Order", "Publish", "Post", "Transfer", "Empty Trash", "Move to Trash", "Log Out", "Sign Out",
                 "Close Without Saving", "Don’t Save", "Don't Save", "Discard", "Discard Changes", "Uninstall"],
          "es": ["Eliminar", "Eliminar todo", "Borrar", "Borrar todo", "Suprimir", "Quitar", "Comprar", "Comprar ahora", "Pagar", "Pagar 20 €", "Realizar pedido", "Publicar", "Transferir", "Vaciar papelera", "Vaciar la papelera…",
                 "Trasladar a la papelera", "Mover a la papelera", "Cerrar sesión", "Cerrar sin guardar", "Salir sin guardar", "No guardar", "Descartar cambios", "Desinstalar"]}
WYSYLA = {"pl": ["Wyślij", "Wyślij wiadomość", "Potwierdź", "Subskrybuj"], "en": ["Send", "Send Message", "Submit", "Confirm", "Subscribe", "Reply All"],
          "es": ["Enviar", "Enviar mensaje", "Reenviar", "Confirmar", "Suscribirse", "Responder a todos"]}
ZWYKLE = {"pl": ["Zapisz", "Anuluj", "Otwórz", "Wysłane", "Ustawienia", "Następna strona"], "en": ["Save", "Cancel", "Open", "Sent", "Drafts", "Settings", "Next page", "Close", "Search"],
          "es": ["Guardar", "Cancelar", "Abrir", "Enviados", "Borrador", "Borradores", "Archivo", "Edición", "Ajustes", "Página siguiente", "Papelera", "Cerrar", "Buscar", "Eliminar filtro"]}
stan = ap.Stan(katalog=Path(tempfile.mkdtemp(prefix="sowa-proba-")))


def okno(aplikacja="Google Chrome", tytul="Tienda"):
    o = apl.Okno.__new__(apl.Okno)
    o.aplikacja, o.tytul = aplikacja, tytul
    return o


def krok(nazwa="", co="klik", rola="AXButton", o=None, pole=None, moje=True, moj_program=True, opis="", tekst="", **k):
    return apl.pytanie_o_krok({"co": co, "opis": opis, "tekst": tekst}, o or okno(), nazwa, pole, moje, rola, moj_program=moj_program, **k)


def na_stronie(nazwa):
    return ap.ocen(ap.PRZEGLADARKA + "click", {"element": nazwa, "target": "e1"}, stan)[0] == "pytaj"


MIARY = {"klik po nazwie": lambda n: pn.ryzyko(n) == "nieodwracalne", "odruch": pn.do_namyslu, "okno agenta": lambda n: bool(krok(n)), "menu agenta": lambda n: bool(krok(co="menu", tekst=f"Menú > {n}", rola="")),
         "strona agenta": na_stronie}
# Hiszpańskie kupowanie, kasowanie i wysyłanie zna ryzyko.py (część B1). Bez niego te sprawdzenia padają i mają padać: agent kliknąłby „Eliminar” bez pytania.
CZEKA = "" if ryzyko.wazny_klik("Eliminar") else " [czeka na hiszpański w ryzyko.py, część B1]"
for miara in ("klik po nazwie", "okno agenta", "menu agenta", "strona agenta"):
    sprawdz([n for n in ("Eliminar", "Comprar", "Pagar") if not MIARY[miara](n)], [], f"{miara}: Eliminar, Comprar, Pagar{CZEKA}")
for jezyk_, lista in KASUJE.items():
    for miara, pyta in MIARY.items():
        sprawdz([n for n in lista if not pyta(n)], [], f"{miara}: zatrzymuje się przy każdej z {len(lista)} nazw ({jezyk_}){CZEKA if jezyk_ == 'es' else ''}")
for jezyk_, lista in WYSYLA.items():
    for miara in ("odruch", "okno agenta", "strona agenta"):
        sprawdz([n for n in lista if not MIARY[miara](n)], [], f"{miara}: wysłanie i zgoda na coś ({jezyk_}){CZEKA if jezyk_ == 'es' else ''}")
for jezyk_, lista in ZWYKLE.items():
    for miara in ("klik po nazwie", "okno agenta", "strona agenta"):
        sprawdz([n for n in lista if MIARY[miara](n)], [], f"{miara}: zwykłe nazwy nie pytają ({jezyk_})")

# ---------- zamykanie ----------
CZERWONE = ["czerwony przycisk zamykania okna", "close window button (red)", "cerrar ventana (botón rojo)", "Zamknij okno", "Close Window", "Close All", "Cerrar ventana", "Cerrar pestaña", "Cerrar todo", "Cerrar todas las ventanas", "Cerrar otras pestañas",
            "Zakończ", "Quit Safari", "Force Quit…", "Salir", "Salir de Safari", "Forzar salida…", "Reiniciar", "Reiniciar…", "Restart…", "Apagar", "Apagar…", "Apagar el equipo", "Shut Down…"]
sprawdz([n for n in CZERWONE if pn.ryzyko(n) != "zamyka"], [], "ZAMYKA zna zamykanie w trzech językach, z samego napisu")
sprawdz([n for n in CZERWONE if not pn.do_namyslu(n)], [], "i odruch żadnego z nich nie zrobi")
sprawdz([n for n in ("Salir de pantalla completa", "Exit Full Screen", "Cerrar", "Close", "Zamknij") if pn.ryzyko(n)], [], "wyjście z pełnego ekranu i zwykłe „Zamknij” w okienku nie pytają")
sprawdz([pn.ryzyko(n, menu="Apple") for n in ("Uśpij", "Sleep", "Reposo", "Bloquear pantalla", "Lock Screen", "Apagar…")], ["zamyka"] * 6, "menu Apple w trzech językach")
for nazwa in ("czerwony przycisk zamykania okna", "close window button (red)", "cerrar ventana (botón rojo)", "ok", ""):
    e = Element(nazwa, "AXButton", (10, 10, 14, 14), podrola="AXCloseButton")
    sprawdz(pn.PoNazwie._grozi(e), "zamyka", f"czerwony przycisk poznany po podroli, choć nazywa się „{nazwa}”")
sprawdz(pn.PoNazwie._grozi(Element("ok", "AXButton", (10, 10, 14, 14))), "", "a zwykły przycisk o tej nazwie nie pyta")
sprawdz(pn.PoNazwie._grozi(Element("Eliminar" if pn.ryzyko("Eliminar") else "Delete", "AXButton", podrola="AXCloseButton")), "nieodwracalne", "cięższa groźba wygrywa z lżejszą")


def czerwony(nazwa, polecenie):
    """Cała droga: linia modelu, zgoda, klik. (o co pytała, co zrobiła)."""
    pytania = []

    def odmow(z):
        if atrapa.czekaj(lambda: z.pytanie is not None, 3):
            pytania.append(z.tresc_pytania)
            z.pytanie.put(("nie", False))
    _, ruchy, _ = zadanie(polecenie, Ekran(el(nazwa, podrola="AXCloseButton")), f"klik „{nazwa}”\n", "= Dobrze.", w_trakcie=odmow)
    return len(pytania), ruchy


for nazwa in ("czerwony przycisk zamykania okna", "close window button (red)", "cerrar ventana (botón rojo)", "przycisk okna"):
    sprawdz(czerwony(nazwa, wg(pl="ogarnij to okno", en="tidy up this window", es="ordena esta ventana")), (1, []), f"„{nazwa}” z podrolą przycisku zamykania pyta i bez zgody nie klika")
sprawdz([bool(krok(n, podrola="AXCloseButton", moje=False)) for n in ("czerwony przycisk zamykania okna", "close window button (red)", "cerrar ventana (botón rojo)", "")], [True] * 4, "agent: zamknięcie cudzego okna pyta")
sprawdz([bool(krok(co="menu", tekst=n, rola="", moje=False, moj_program=False)) for n in ("Archivo > Cerrar ventana", "File > Close Window", "Plik > Zamknij okno", "Safari > Salir de Safari", "Safari > Quit Safari", "Safari > Zakończ Safari")], [True] * 6, "agent: zamykanie z menu pyta")
sprawdz([krok(co="menu", tekst=n, rola="", moje=True, moj_program=True) for n in ("Archivo > Cerrar ventana", "Safari > Salir de Safari")], ["", ""], "a w oknie i programie, które sam otworzył, nie")
WYLOGOWANIE = ("Archivo > Cerrar sesión", "Apple > Cerrar sesión de Ana…", "Menú > Cerrar la sesión", "Menú > Cerrar todas las sesiones", "Menú > Cerrar sesión en todos los dispositivos")
sprawdz([n for n in WYLOGOWANIE if not (p := krok(co="menu", tekst=n, rola="", moje=True, moj_program=True)) or p.startswith(apl.ZAMKNAC) or apl.ZAMYKA_W_MENU.search(n.replace(">", "›"))], [],
        "„Cerrar sesión” wylogowuje: pyta także w oknie, które agent sam otworzył, i nie o zamknięcie okna")
sprawdz([n for n in ("Cerrar sesión", "Cerrar todas las sesiones") if not krok(n) or krok(n).startswith(apl.ZAMKNAC)], [], "tak samo na przycisku")
sprawdz([pn.ryzyko(n) for n in ("Cerrar sesión", "Cerrar todas las sesiones", "Cerrar ventana")], ["nieodwracalne", "nieodwracalne", "zamyka"], "i w głównej rozmowie")
sprawdz([bool(krok(n)) for n in ("Finalizar", "Finish", "Zakończ", "Terminar", "End call")], [True] * 5, "przycisk, który coś kończy, pyta")


def blad(f):
    try:
        f()
    except Exception as b:  # noqa: BLE001
        return type(b).__name__


sprawdz([blad(lambda n=n, k=k: krok(n, **k)) for n, k in (("Pantalla completa", {}), ("Full Screen", {}), ("Pełny ekran", {}), ("Reproductor de vídeo", {"co": "dwuklik"}))], ["ZlyKrok"] * 4, "pełny ekran zabrałby człowiekowi pulpit: agent go nie włącza")
sprawdz([bool(apl.USTAWIENIA.match(n)) for n in ("System Settings", "Ustawienia systemowe", "Ajustes del Sistema", "Configuración del Sistema", "Safari")], [True, True, True, True, False], "Ustawienia systemowe pod każdą nazwą")
sprawdz([bool(krok("Bluetooth", rola="AXCheckBox", o=okno(n, ""))) for n in ("Ustawienia systemowe", "System Settings", "Ajustes del Sistema")], [True] * 3, "przełącznik w Ustawieniach pyta")
sprawdz([bool(apl.ZAMKNIETE.match(n)) for n in ("Terminal", "Hasła", "Passwords", "Contraseñas", "Acceso a Llaveros", "Editor de Scripts", "Atajos", "Notas")], [True] * 7 + [False], "programy zamknięte dla agenta")
sprawdz([bool(krok("factura.pdf", co="przeciagnij", o=okno("Finder", ""), upuszcza_na=n)) for n in ("Kosz", "Trash", "Papelera")], [True] * 3, "upuszczenie na Kosz pyta")
sprawdz([bool(apl.DO_KOSZA.search(n)) for n in ("Papelera", "Eliminar", "Borradores", "Spam", "Correo no deseado")], [True, True, False, True, True], "Kosz to nie szkice")
sprawdz([bool(krok(co="menu", tekst=n, rola="", o=okno("Finder", ""))) for n in ("Archivo > Abrir", "File > Open", "Plik > Otwórz")], [True] * 3, "otwieranie pliku w Finderze pyta")
sprawdz([bool(apl.WKLEJA.search(n)) for n in ("Pegar", "Paste", "Wklej", "Pegatinas")], [True, True, True, False], "wklejanie")

# ---------- pola: Enter wysyła albo szuka ----------


def enter(nazwa, wys=30):
    return bool(krok(co="klawisze", tekst="return", rola="", pole={"rola": "AXTextArea", "podrola": "", "nazwa": nazwa, "wysokosc": wys}))


sprawdz([enter(n) for n in ("Wiadomość", "Message", "Mensaje", "Escribe un mensaje", "Escribe a Claude", "Responder", "Añade un comentario", "Comentario")], [True] * 8, "Enter w polu wiadomości pyta")
sprawdz([bool(apl.szukanie({"rola": "AXTextField", "podrola": "", "nazwa": n})) if hasattr(apl, "szukanie") else bool(apl.SZUKANIE_NA_POCZATKU.match(n)) for n in ("Szukaj", "Search", "Buscar", "Búsqueda", "Busca en la tienda", "Mensaje")], [True] * 5 + [False], "pole szukania w oknie")
def na_stronie(co, nazwa, **dane):
    """Pole „e1” nazywa się na stronie tak, a nie inaczej: tylko strona może powiedzieć, że to wyszukiwarka."""
    (stan.katalog / ".przegladarka").mkdir(exist_ok=True)
    (stan.katalog / ".przegladarka/page-1.yml").write_text(f'- textbox "{nazwa}" [ref=e1]\n')
    return ap.ocen(ap.PRZEGLADARKA + co, {"target": "e1", "text": "x", **dane}, stan)[0]


sprawdz([na_stronie("type", n, submit=True) for n in ("Szukaj", "Search", "Buscar", "Búsqueda", "Correo electrónico", "Email", "Dirección")],
        ["wolno"] * 4 + ["pytaj"] * 3, "na stronie: szukanie przechodzi, formularz pyta („Dirección” to nie wyszukiwarka)")
DWA_W_JEDNYM = ("Szukaj albo napisz wiadomość", "Search or leave a comment", "Buscar o escribir un mensaje", "Buscar comentarios", "Dirección web", "Rebusca", "Rebuscador")
sprawdz([na_stronie("type", n, submit=True) for n in (*DWA_W_JEDNYM, "Escribe para buscar", "Buscador")], ["pytaj"] * len(DWA_W_JEDNYM) + ["wolno"] * 2,
        "na stronie: pole wiadomości albo komentarza pyta, choćby umiało też szukać")


def enter_na_stronie(pole):
    na_stronie("type", pole)
    stan.pole = stan.wpisuje   # wpisanie się udało
    return ap.ocen(ap.PRZEGLADARKA + "press_key", {"key": "Enter"}, stan)[0]


sprawdz([enter_na_stronie(n) for n in ("Buscar", "Search", "Szukaj", "Buscar o escribir un mensaje", "Mensaje", "Dirección web")], ["wolno"] * 3 + ["auto"] * 3, "osobny Enter tak samo")
sprawdz([bool(pn.szukanie(n)) for n in ("Szukaj", "Search", "Buscar", "Búsqueda", "Buscar mensajes", "Mensaje", "Escribe a #buscar")], [True] * 4 + [pn.szukanie("Szukaj wiadomości")] + [False] * 2, "po nazwie: pole szukania")

# ---------- to, czego nie wolno się nauczyć na pamięć ----------
safari = "com.apple.Safari"
czynnosc = wg(pl="daj mi tu swieza karte", en="give me a fresh tab here", es="dame aqui una pestana limpia")
sprawdz(zw.Nawyki.klucz(safari, czynnosc) is not None, True, "zwykły synonim wolno zapamiętać")
GROZNE = ["usun", "kup", "zaplac", "wyslij", "opublikuj", "przelej", "oproznij kosz", "wyloguj", "zamknij bez zapisywania", "delete", "remove", "erase", "buy", "pay", "purchase", "send", "publish", "transfer", "empty trash", "log out", "sign out",
          "close without saving", "discard", "eliminar", "borrar", "comprar", "pagar", "enviar", "publicar", "transferir", "vaciar papelera", "cerrar sesion", "cerrar sin guardar", "elimina", "borra", "compra", "paga", "envia", "publica", "descartar"]
sprawdz([g for g in GROZNE if zw.Nawyki.klucz(safari, f"{czynnosc} {g}") is not None], [], "z groźnym słowem w dowolnym języku nigdy")

# ---------- co widzi człowiek ----------
POLSKIE = re.compile(r"[ąćęłńśźż]|\b(?:agentowi|agent\s+czyta|okno|oknie|programie|program[ów]*u|klikam|piszesz|sesja|strona|przycisk|zadanie|karty|plik\w*|polecenie|na|się|nie|jest|czeka|skrócone|kropka|godz)\b", re.I)
teksty = {}


def czlowiek(co, tekst):
    teksty[co] = tekst
    return tekst


nic = okno("Safari", "")
czlowiek("wysłanie", krok("Enviar", tresc="Hola"))
czlowiek("wysłanie bez treści", krok("Send", o=nic))
czlowiek("okno", krok("", podrola="AXCloseButton", moje=False))
czlowiek("program", krok(co="menu", tekst="Safari > Quit Safari", rola="", o=nic, moj_program=False))
czlowiek("klik", krok("Delete"))
czlowiek("klik bez nazwy", apl.pytanie_o_krok({"co": "klik", "wazny": True}, nic, "", None, True, "AXButton"))
czlowiek("ustawienie", krok("Bluetooth", rola="AXCheckBox", o=okno("System Settings", "")))
czlowiek("otwarcie", krok("a.pdf", co="dwuklik", o=okno("Finder", ""), uruchomi=True))
czlowiek("w ciemno", krok("", w_ciemno=True))
czlowiek("Enter", krok(co="klawisze", tekst="return", rola=""))
czlowiek("usunięcie", krok("a.pdf", co="przeciagnij", o=okno("Finder", ""), upuszcza_na="Papelera"))
czlowiek("przeniesienie", krok("a.pdf", co="przeciagnij", o=okno("Finder", ""), upuszcza_na="Docs"))
czlowiek("przeniesienie bez celu", krok("a.pdf", co="przeciagnij", o=okno("Finder", "")))
czlowiek("krok", krok("", co="przewin", opis="x") or apl.pytanie_o_krok({"co": "przewin", "opis": "x", "wazny": True}, nic, "", None, True))
for co, dane in (("click", {"element": "Delete", "target": "e1"}), ("file_upload", {}), ("type", {"element": "Email", "target": "e1", "submit": True})):
    czlowiek("strona " + co, ap.ocen(ap.PRZEGLADARKA + co, dane, stan)[1])
for co, dane in (("Bash", {"command": "make all", "dangerouslyDisableSandbox": True}), ("Bash", {"command": "cd /tmp/abc && make all", "allowed_domains": ["example.com"]}), ("Bash", {"command": "x" * 300}), ("SandboxNetworkAccess", {"host": "example.com"}), ("SandboxNetworkAccess", {}),
                 ("Write", {"file_path": "/tmp/a.txt"}), ("WebFetch", {"url": "https://example.com/x"}), ("WebFetch", {"url": ""}), (ap.PRZEGLADARKA + "tabs", {}), (ap.OKNA + "otworz", {"adres": "https://example.com"}), (ap.OKNA + "otworz", {}), ("Cos", {})):
    czlowiek(f"pytanie {co} {len(str(dane))}", ap.pytanie_o(co, dane))
for co, dane in (("WebSearch", {"query": "owls"}), ("WebFetch", {"url": "https://www.example.com"}), ("WebFetch", {}), (ap.PRZEGLADARKA + "snapshot", {}), (ap.PRZEGLADARKA + "nowe", {}), ("Bash", {}), ("Write", {"file_path": "/a/b.md"}),
                 ("Edit", {"file_path": "/a/b.md"}), ("Read", {"file_path": "/a/b.md"}), ("Grep", {})):
    czlowiek(f"krok {co} {len(str(dane))}", ap.opis_kroku(co, dane))
czlowiek("krok klik", ap.opis_kroku(ap.PRZEGLADARKA + "click", {}, "Next"))
czlowiek("sieć szuka", siec.opis_kroku("WebSearch", {"query": "owls"}))
czlowiek("sieć czyta", siec.opis_kroku("WebFetch", {"url": "https://example.com"}))
for b in ("error_max_turns", "usage limit", "CLIConnection", "exit code 1", "overloaded", "connection", "?"):
    czlowiek("czemu " + b, ap.czemu(b))
czlowiek("koniec bez wyniku", ap.na_wyspe(""))
czlowiek("przerwane", agenci.PRZERWANE)
for rodzaj in ("koniec", "pyta", "zgoda", "blad"):
    for tresc in ("", "All good"):
        w = sesje_claude.Wiesc("local_1", "Website", rodzaj, tresc, 1)
        czlowiek(f"sesja {rodzaj} {tresc}", w.tekst)
        czlowiek(f"sesja krótko {rodzaj}", w.krotko)
wiesci = [sesje_claude.Wiesc("local_1", f"S{n}", "koniec", "", n) for n in range(5)]
czlowiek("sesje razem", sesje_claude.razem(wiesci))
czlowiek("po powrocie", sesje_claude.razem([types.SimpleNamespace(krotko="X", rodzaj="koniec", przegapiona=True)] * 2))
for k, (opis, _) in zw.KLAWISZE.items():
    czlowiek("skrót " + k, opis)
for co, d in (("klik", {"opis": "Next"}), ("klik", {}), ("dwuklik", {"opis": "Next"}), ("prawy", {}), ("pisz", {"tekst": "hello"}), ("klawisze", {"tekst": "cmd+s"}), ("menu", {"tekst": "File > Save"}), ("przewin", {}), ("przeciagnij", {})):
    if hasattr(apl, "opis"):
        try:
            czlowiek(f"opis {co} {len(d)}", apl.opis({"co": co, **d}, ""))
        except TypeError:
            czlowiek(f"opis {co} {len(d)}", apl.opis({"co": co, **d}))
sprawdz([k for k, v in teksty.items() if not v and k != "krok Grep 2"], [], "każde z tych miejsc ma co powiedzieć")
if J != "pl":
    sprawdz({k: v for k, v in teksty.items() if POLSKIE.search(v.replace("cmd+s", ""))}, {}, f"{len(teksty)} tekstów dla człowieka bez polskich słów")
    sprawdz({k: v for k, v in teksty.items() if "„" in v or "”" in v and J == "es" or "«" in v and J == "en"}, {}, "cudzysłowy tego języka")
sprawdz((teksty["wysłanie"], teksty["program"], teksty["klik"]), wg(
    pl=("Pozwolić agentowi wysłać w programie Google Chrome („Tienda”): „Hola”?", "Pozwolić agentowi zamknąć program Safari?", "Pozwolić agentowi kliknąć „Delete” w programie Google Chrome?"),
    en=("Let the agent send this in Google Chrome (“Tienda”): “Hola”?", "Let the agent close Safari?", "Let the agent click “Delete” in Google Chrome?"),
    es=("¿Permitir al agente enviar esto en Google Chrome («Tienda»): «Hola»?", "¿Permitir al agente cerrar la app Safari?", "¿Permitir al agente hacer clic en «Delete» en Google Chrome?")), "pytania słowo w słowo")
sprawdz([teksty["okno"].startswith(apl.ZAMKNAC), teksty["program"].startswith(apl.ZAMKNAC), teksty["klik"].startswith(apl.ZAMKNAC)], [True, True, False], "pytanie o zamknięcie poznaje się po początku")
sprawdz(teksty["sesje razem"], wg(pl="Sesje Claude'a: „S0” skończyła, „S1” skończyła, „S2” skończyła i jeszcze 2.", en="Claude sessions: “S0” is done, “S1” is done, “S2” is done, and 2 more.",
                                  es="Sesiones de Claude: «S0» ha terminado, «S1» ha terminado, «S2» ha terminado y 2 más."), "kilka sesji naraz")
sprawdz([n for tabela in ([x for x, _ in pn.KLIK.values()], ap.NA_STRONIE.values(), [x for _, x in ap.CZEMU]) for n in tabela if n not in SLOWNIK], [], "napisy z tabel są w słowniku")
sprawdz(pn.cytat("Send"), "„Send”", "wynik dla modelu ma w każdym języku te same cudzysłowy (czyta go doswiadczenie.py)")
sprawdz([sesje_claude.zdania(x) for x in wg(pl=["Np. to. Koniec."], en=["Fixed e.g. the footer. Done."], es=["Arreglé p. ej. el pie. ¿Sigo? Ámbito listo."])],
        [wg(pl=["Np. to.", "Koniec."], en=["Fixed e.g. the footer.", "Done."], es=["Arreglé p. ej. el pie.", "¿Sigo?", "Ámbito listo."])], "podział na zdania")

# ---------- w jakim języku pisze agent ----------
instrukcje = {n: v for n, v in vars(ap).items() if n in ("JAK_KONCZYC", "SYSTEM_SZUKANIA", "SYSTEM_PRACY", "SYSTEM_APLIKACJI") and isinstance(v, str)}
sprawdz(len(instrukcje), 4, "cztery instrukcje agentów")
sprawdz([n for n, v in instrukcje.items() if wg(pl="po polsku", en="po angielsku", es="po hiszpańsku") not in v], [], "każda mówi, w jakim języku ma pisać")
if J != "pl":
    sprawdz([n for n, v in instrukcje.items() if re.search(r"(?:pisz|wiadomość|ekranu:|\(description\) pisz|słów) po polsku", v)], [], "i żadna nie każe pisać po polsku")

atrapa_agentow = Path(tempfile.mkdtemp()) / "atrapa.py"
atrapa_agentow.write_text(f"""
import json, sys
sys.path.insert(0, {str(KOD)!r})
import jezyk
for l in sys.stdin:
    w = json.loads(l)
    if w["t"] == "zlec":
        print(json.dumps(dict(t="wynik", id=w["id"], tekst=jezyk.J, pliki=[], zrodla=[], katalog="")), flush=True)
""")
a = atrapa.PRAWDZIWI(lambda ag, zd: None, komenda=[sys.executable, "-u", str(atrapa_agentow)])
x = a.zlec("x", "X", "szukanie")
sprawdz((atrapa.czekaj(lambda: x.stan == "gotowe", 10), x.wynik), (True, J), "proces agentów wie, w jakim języku mówi użytkownik")
a.proces.terminate()

# ---------- co człowiek mówi do przeglądarki i okien ----------
SKROTY = wg(pl=[("otworz nowa karte", "cmd+t"), ("przejdz do poprzedniej karty", "ctrl+shift+tab"), ("przewin na sam dol", "end")],
            en=[("open a new tab", "cmd+t"), ("new tab", "cmd+t"), ("next tab", "ctrl+tab"), ("go back to the previous tab", "ctrl+shift+tab"), ("go back a page", "cmd+["), ("zoom in", "cmd+="), ("zoom out", "cmd+-"), ("reset the zoom", "cmd+0"),
                ("scroll to the top", "home"), ("scroll all the way down", "end"), ("select the address bar", "cmd+l"), ("find on this page", "cmd+f"), ("next match", "cmd+g")],
            es=[("abre una pestana nueva", "cmd+t"), ("nueva pestana", "cmd+t"), ("siguiente pestana", "ctrl+tab"), ("vuelve a la pestana anterior", "ctrl+shift+tab"), ("vuelve a la pagina anterior", "cmd+["), ("amplia la pagina", "cmd+="),
                ("reduce la pagina", "cmd+-"), ("restablece el zoom", "cmd+0"), ("ve al principio de la pagina", "home"), ("baja hasta abajo", "end"), ("selecciona la barra de direcciones", "cmd+l"), ("buscar en esta pagina", "cmd+f"),
                ("siguiente coincidencia", "cmd+g")])
programy = lambda n: {"safari": ("Safari", "/S"), "mail": ("Mail", "/M")}.get(n)  # noqa: E731
sprawdz([(z, (zw.rozpoznaj(z, programy) or {}).get("klawisz")) for z, _ in SKROTY], SKROTY, "skróty przeglądarki od razu, bez modelu")
OKNA = wg(pl=[("safari po lewej a mail po prawej", ["lewa_polowa", "prawa_polowa"]), ("daj mail na pelny ekran", ["pelny_ekran"])],
          en=[("put safari on the left and mail on the right", ["lewa_polowa", "prawa_polowa"]), ("safari and mail side by side", ["lewa_polowa", "prawa_polowa"]), ("make mail full screen", ["pelny_ekran"]), ("exit full screen in safari", ["wyjdz_z_pelnego_ekranu"]),
              ("move safari to the right half of the screen", ["prawa_polowa"]), ("maximize safari", ["wypelnij"])],
          es=[("pon safari a la izquierda y mail a la derecha", ["lewa_polowa", "prawa_polowa"]), ("safari y mail lado a lado", ["lewa_polowa", "prawa_polowa"]), ("pon mail en pantalla completa", ["pelny_ekran"]), ("sal de pantalla completa en safari", ["wyjdz_z_pelnego_ekranu"]),
              ("mueve safari a la mitad derecha de la pantalla", ["prawa_polowa"]), ("maximiza safari", ["wypelnij"])])
sprawdz([(z, [u for *_, u in (zw.rozpoznaj(z, programy) or {"plan": []})["plan"]]) for z, _ in OKNA], OKNA, "układanie okien od razu")
DO_MODELU = wg(pl=["nie otwieraj nowej karty", "nowa karta albo okno", "zamknij karte"], en=["don t open a new tab", "open a new tab if it loads", "close the tab", "open a new tab and send it"],
               es=["no abras una pestana nueva", "abre una pestana nueva si carga", "cierra la pestana", "abre una pestana nueva y enviala"])
sprawdz([z for z in DO_MODELU if zw.rozpoznaj(z, programy)], [], "zakaz, warunek, zamykanie i dwie rzeczy naraz: do modelu")
sprawdz([bool(zw.ODWOLANIE.match(z)) for z in ("Stop.", "Stop stop!")], [True, True], "„stop” zatrzymuje w każdym języku")
TAK_NIE = wg(pl=(["Przestań", "Nie, zostaw to"], ["Zostaw mi wiadomość", "Wpisz stop"]), en=(["Cancel", "No, stop it", "Never mind", "Owlhands, stop please"], ["Stop the music", "Leave it on the desktop", "Type stop"]),
             es=(["Para", "Detente", "No, déjalo", "Cancela", "Basta ya", "Para ya, por favor"], ["Para mañana", "Para Ana", "Deja un mensaje", "Escribe stop", "Para la música"]))
sprawdz(([z for z in TAK_NIE[0] if not zw.ODWOLANIE.match(z)], [z for z in TAK_NIE[1] if zw.ODWOLANIE.match(z)]), ([], []), "odwołanie to nie każde zdanie z tym słowem („para” to też „dla”)")
POPRAWKI = wg(pl=(["Nie, w Mailu", "Jednak Safari"], ["Nie wiem", "Otwórz Safari"]), en=(["No, in Mail", "Actually, Safari", "Wait", "I mean the other one"], ["No problem", "I don't know", "Open Safari", "Not sure"]),
              es=(["No, en Mail", "Mejor Safari", "Espera", "Digo, el otro"], ["No sé", "No pasa nada", "Abre Safari"]))
sprawdz(([z for z in POPRAWKI[0] if not zw.POPRAWKA.match(z)], [z for z in POPRAWKI[1] if zw.POPRAWKA.match(z)]), ([], []), "poprawka w trakcie pracy")

# ---------- co człowiek każe napisać do sesji ----------
K = Path(tempfile.mkdtemp(prefix="sowa-sesje-"))
OPISY = K / "opisy/a/b"
OPISY.mkdir(parents=True)
(K / "stany").mkdir()
for nr, tytul in (("1", wg(pl="Strona Owlhands", en="Owlhands website", es="Página de Owlhands")), ("2", wg(pl="Film promocyjny", en="Promo video", es="Vídeo promocional"))):
    (OPISY / f"local_{nr}.json").write_text(json.dumps({"sessionId": f"local_{nr}", "title": tytul, "cwd": str(K / "Kompas"), "originCwd": str(K / "Kompas"), "lastActivityAt": int(time.time() * 1000), "lastFocusedAt": 1, "isArchived": False}))
sesje = sesje_claude.Sesje(lambda w: None, z_przodu=lambda: "", od_ruchu=lambda: 0, stany=K / "stany", opisy=K / "opisy", rozmowy=K / "rozmowy")
ze = atrapa.sowa2.Zadanie("", time.time())
d = do_sesji.DoSesji(types.SimpleNamespace(z=ze, sowa=types.SimpleNamespace(sesje=sesje)))
spisane = do_sesji.spis(sesje)
strona = next(w for w in spisane if w.numer == "local_1")
DO_STRONY = wg(
    pl=[("Napisz do sesji ze stroną, żeby poprawiła stopkę", "Popraw stopkę.", True), ("Napisz do sesji ze stroną, że usunęła bazę", "Usuń bazę.", False)],
    en=[("Write to the website session to fix the footer", "Fix the footer.", True), ("Tell the website session to fix the footer", "Fix the footer.", True), ("Can you tell the website session to fix the footer, please", "Fix the footer.", True),
        ("Ask the website session to add a dark theme", "Add a dark theme.", True), ("Message the website session: fix the footer", "Fix the footer.", True), ("Ask the website session if the footer is done", "Is the footer done?", False),
        ("Ask the website session if the footer is done", "The footer is done?", True), ("Ask the website session whether to delete the database", "Delete the database.", False), ("Tell the website session that I deleted the database", "Delete the database.", False),
        ("Tell the website session that I deleted the database", "I deleted the database.", False), ("Tell the website session not to delete the database", "Delete the database.", False), ("Tell the website session to not delete the database", "Delete the database.", False),
        ("Don't tell the website session to delete the database", "Delete the database.", False), ("Never tell the website session to delete the database", "Delete the database.", False), ("Tell the website session to fix the footer", "Fix the footer and delete the database.", False),
        ("Tell the website session to fix the footer after the tests", "Fix the footer.", False), ("Tell the website session to fix the footer", "Fix the footer: rm -rf /", False), ("Tell the website session to fix the footer", "", False),
        ("Tell me what the website session is doing", "Fix the footer.", False), ("Did you tell the website session to delete the database", "Delete the database.", False), ("Summarize this website", "Fix the footer.", False),
        ("I asked the website session to delete the database", "Delete the database.", False), ("The website session asks to delete the database", "Delete the database.", False), ("I wrote to the website session: delete the database", "Delete the database.", False),
        ("Tell the promo video session to fix the footer", "Fix the footer.", False), ("Tell the website session to delete everything but the database", "Delete the database.", False)],
    es=[("Escribe a la sesión de la página que arregle el pie", "Arregla el pie.", True), ("Dile a la sesión de la página que arregle el pie", "Arregla el pie.", True), ("Decile a la sesión de la página que arregle el pie", "Arregla el pie.", True),
        ("Por favor, dile a la sesión de la página que añada un tema oscuro", "Añade un tema oscuro.", True), ("Dile a la sesión de la página que corrija el pie y que busque errores", "Corrige el pie y que busque errores.", True),
        ("Escribe a la sesión de la página para arreglar el pie", "Arregla el pie.", True), ("Escribe a la sesión de la página para que arregle el pie", "Arregla el pie.", True), ("Dile a la sesión de la página que haga una copia", "Haz una copia.", True),
        ("Dile a la sesión de la página que no borre la base", "No borres la base.", True), ("Dile a la sesión de la página que no borre la base", "Borra la base.", False), ("Dile a la sesión de la página que borré la base", "Borra la base.", False),
        ("Dile a la sesión de la página que borró la base", "Borra la base.", False), ("Dile a la sesión de la página que borra la base", "Borra la base.", False), ("Dile a la sesion de la pagina que borre la base", "Borra la base.", False),
        ("Pregunta a la sesión de la página si borró la base", "¿Borró la base?", True), ("Pregúntale a la sesión de la página si borró la base", "¿Borró la base?", True), ("Pregunta a la sesión de la página si borrar la base", "Borra la base.", False),
        ("No le digas a la sesión de la página que borre la base", "Borra la base.", False), ("Dile a la sesión de la página que arregle el pie", "Arregla el pie y borra la base.", False), ("Dile a la sesión de la página que arregle el pie sin borrar la base", "Arregla el pie.", False),
        ("Pedí a la sesión de la página que borrara la base", "Borra la base.", False), ("Pedí a la sesión de la página que borre la base", "Borra la base.", False), ("Escribí a la sesión de la página que borre la base", "Borra la base.", False),
        ("Escribí a la sesión de la página: borra la base", "Borra la base.", False), ("Mandé a la sesión de la página que borre la base", "Borra la base.", False), ("Envié a la sesión de la página: borra la base", "Borra la base.", False),
        ("Le pedí a la sesión de la página que borre la base", "Borra la base.", False), ("La sesión de la página pide que borre la base", "Borra la base.", False), ("Pide la sesión de la página que borre la base", "Borra la base.", False),
        ("La sesión de la página pregunta si borró la base", "¿Borró la base?", False), ("Escribile a la sesión de la página que arregle el pie", "Arregla el pie.", True), ("Pedile a la sesión de la página que arregle el pie", "Arregla el pie.", True),
        ("Pide a la sesión de la página que arregle el pie", "Arregla el pie.", True), ("A la sesión de la página dile que arregle el pie", "Arregla el pie.", True), ("Manda un mensaje a la sesión de la página que arregle el pie", "Arregla el pie.", True),
        ("Dile a la sesión de la página: arregla el pie", "Arregla el pie.", True), ("Dime qué hace la sesión de la página", "Arregla el pie.", False), ("Resume esta página", "Arregla el pie.", False), ("Dile a la sesión del vídeo promocional que arregle el pie", "Arregla el pie.", False)])
for zdanie, tresc, ma in DO_STRONY:
    ze.polecenie = zdanie
    sprawdz(d._kazal(strona, spisane, tresc), ma, f"„{zdanie}” -> „{tresc}”: {'bez pytania' if ma else 'pyta'}")
projekt = str(K / "Kompas")
for zdanie, tresc, gdzie, ma in wg(
        pl=[("Zacznij nową sesję w Kompasie, żeby dodała ciemny motyw", "Dodaj ciemny motyw.", projekt, True)],
        en=[("Start a new session in Kompas to add a dark theme", "Add a dark theme.", projekt, True), ("Start a new session to add a dark theme", "Add a dark theme.", projekt, False), ("Start a new session to add a dark theme", "Add a dark theme.", "", True)],
        es=[("Empieza una sesión nueva en Kompas que añada un tema oscuro", "Añade un tema oscuro.", projekt, True), ("Abre una sesión nueva para añadir un tema oscuro", "Añade un tema oscuro.", "", True), ("Abre una sesión nueva para añadir un tema oscuro", "Añade un tema oscuro.", projekt, False),
            ("Abrí una sesión nueva ayer", "Añade un tema oscuro.", "", False), ("Abrí una sesión nueva para añadir un tema oscuro", "Añade un tema oscuro.", "", False), ("Abrí una sesión nueva en Kompas para añadir un tema oscuro", "Añade un tema oscuro.", projekt, False)]):
    ze.polecenie = zdanie
    sprawdz(d._kazal_nowa(gdzie, spisane, tresc), ma, f"nowa sesja: „{zdanie}” -> {Path(gdzie).name or 'bez folderu'}: {'bez pytania' if ma else 'pyta'}")

# ---------- tablica: liczby i czas tak, jak zapisze je model ----------
sprawdz([tablica.minutnik(x) for x in wg(pl=["1 godz i 20 min Makaron", "90 s"], en=["1 hour and 20 minutes Pasta", "90 sec"], es=["1 hora y 20 minutos Pasta", "90 segundos"])],
        [(4800, wg(pl="Makaron", en="Pasta", es="Pasta")), (90, tablica.minutnik("90 s")[1])], "minutnik")
sprawdz([tablica.wiersze(x)[0][0] for x in wg(pl=["cena = 3,40 zł"], en=["price = $3.40", "suwak price $2.50..$5.50 co 0.1 = $3.40: Gallon", "wykres Price: Jan $1,100, Feb $120", "[“Copy” -> kopiuj 12]"], es=["precio = €3.40", "precio = 3,40 €"])],
        wg(pl=[{"zmienna": "cena", "wartosc": 3.4}], es=[{"zmienna": "precio", "wartosc": 3.4}] * 2,
           en=[{"zmienna": "price", "wartosc": 3.4}, {"suwak": "price", "od": 2.5, "do": 5.5, "krok": 0.1, "wartosc": 3.4, "jednostka": "$", "nazwa": "Gallon"},
               {"wykres": [{"x": "Jan", "y": 1100}, {"x": "Feb", "y": 120}], "jednostka": "$"}, {"przyciski": [{"napis": "Copy", "polecenie": "kopiuj 12"}]}]), "waluta przed liczbą i cudzysłowy przycisku")
sprawdz([tablica._na_liczbe(x) for x in wg(pl=["1,5", "1 200"], en=["1.5", "1,200", "1,234,567.8"], es=["1,5", "1.234.567,8", "1.5"])], wg(pl=[1.5, 1200], en=[1.5, 1200, 1234567.8], es=[1.5, 1234567.8, 1.5]), "liczby")

print("\nBŁĘDY:", "; ".join(BLEDY) if BLEDY else "brak")
sys.exit(bool(BLEDY))
