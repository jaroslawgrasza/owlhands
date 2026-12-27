"""Pisanie w prawdziwym WebKicie, w oknie, którego nie widać i które nie zabiera klawiatury.

Edytor na stronie robi to, co Prezentacje Google: słucha keypress, bierze z klawisza jeden znak, a swoje ukryte pole zaraz czyści. Sowa wysyłała po
16 znaków w jednym naciśnięciu, więc z „Weekend nad Motławą: bursztyn, żurawie i morze” zostawało „Wau” (2026-12-25).
"""
import sys
import time
from pathlib import Path

import AppKit
import Foundation
import objc

sys.path.insert(0, str(Path(__file__).parent.parent))
import rece

objc.loadBundle("WebKit", {}, bundle_path="/System/Library/Frameworks/WebKit.framework")   # bez dodatkowej paczki w .venv
BLEDY = []
STRONA = """<body><div id=ukryte contenteditable style="width:1px;height:1px;overflow:hidden"></div><textarea id=zwykle></textarea><script>
let slajd = ''; const u = document.getElementById('ukryte');
u.addEventListener('keypress', e => { e.preventDefault(); slajd += String.fromCharCode(e.charCode); u.textContent = ''; });
</script>"""


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


def krec(warunek, limit_s=5.0):
    koniec = time.time() + limit_s
    while not warunek() and time.time() < koniec:
        Foundation.NSRunLoop.currentRunLoop().runMode_beforeDate_(Foundation.NSDefaultRunLoopMode, Foundation.NSDate.dateWithTimeIntervalSinceNow_(0.01))
    return warunek()


apl = AppKit.NSApplication.sharedApplication()
apl.setActivationPolicy_(AppKit.NSApplicationActivationPolicyProhibited)   # bez ikony i bez prawa do klawiatury
okno = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(((-5000, -5000), (600, 400)), 0, AppKit.NSBackingStoreBuffered, False)
strona = objc.lookUpClass("WKWebView").alloc().initWithFrame_(((0, 0), (600, 400)))
okno.setContentView_(strona)
strona.loadHTMLString_baseURL_(STRONA, None)
okno.makeFirstResponder_(strona)


pytania = 0


def js(kod):
    """Wartość wyrażenia jako tekst. Wraca przez tytuł strony."""
    global pytania
    pytania += 1
    znak = f"{pytania}:"
    strona.evaluateJavaScript_completionHandler_(f"document.title = '{znak}' + ({kod})", None)
    krec(lambda: str(strona.title() or "").startswith(znak))
    return str(strona.title() or "").removeprefix(znak)


krec(lambda: not strona.isLoading())
krec(lambda: js("typeof slajd") == "string")


def napisz(gdzie, tekst, **k):
    js(f"(slajd = '', document.getElementById('zwykle').value = '', document.getElementById('{gdzie}').focus(), 1)")
    rece._wyslij = lambda z: okno.sendEvent_(AppKit.NSEvent.eventWithCGEvent_(z))
    rece.pisz(tekst, **k)
    odczyt = "slajd" if gdzie == "ukryte" else "document.getElementById('zwykle').value"
    dlugosc = len(tekst.encode("utf-16-le")) // 2
    krec(lambda: js(f"{odczyt}.length") == str(dlugosc), 15.0)   # strona trawi tysiąc znaków do 3,5 s
    return "".join(js(f"'[' + {odczyt}.slice({i}, {i + 500}) + ']'")[1:-1] for i in range(0, max(1, int(js(f"{odczyt}.length"))), 500))   # tytuł mieści 1000 znaków


T = "Weekend nad Motławą: bursztyn, żurawie i morze"
sprawdz(napisz("ukryte", T), "Wau", "po 16 znaków: edytor bierze z każdej paczki jeden, dokładnie jak 25 grudnia")
sprawdz(napisz("ukryte", T, po_znaku=True), T, "znak po znaku: na slajdzie jest cały tekst")
sprawdz(napisz("zwykle", T, po_znaku=True), T, "zwykłe pole na stronie też dostaje cały tekst")
DLUGI = "Zażółć gęślą jaźń 🦉, 100% (ok). " * 30 + "Koniec"
sprawdz(napisz("zwykle", DLUGI, po_znaku=True, pauza_s=rece.PAUZA_WWW_S), DLUGI, f"{len(DLUGI)} znaków szybkim pisaniem: nic nie ginie")

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
