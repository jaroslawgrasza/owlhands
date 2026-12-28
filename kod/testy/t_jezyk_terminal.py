"""Pytania z t_publiczne.py po angielsku i hiszpańsku: polecenie w terminalu, wklejanie z menu i agent, który chce wejść na adres w sieci domowej."""
from w_jezyku import J

import sys
from pathlib import Path

from przebieg import BLEDY, sowa2, sprawdz
import agenci_proces as ap
import kamera

o = sowa2.o_polecenie
RAZEM = {"en": ("Run in the terminal: rm -rf x?", "Press ⏎ in the terminal?", "This line already has: sudo rm", "I can’t see whether there’s already something on this line."),
         "es": ("¿Ejecuto en el terminal: rm -rf x?", "¿Pulso ⏎ en el terminal?", "En esta línea ya hay: sudo rm", "No veo si ya hay algo en esta línea.")}[J]
sprawdz(o("rm -rf x\n"), RAZEM[0], "polecenie widać całe")
sprawdz(o("rm -rf x\n", False, "sudo rm"), f"{RAZEM[0]} {RAZEM[2]}", "i to, co już stoi w linii")
sprawdz(o("rm -rf x\n", False, None), f"{RAZEM[0]} {RAZEM[3]}", "terminal nic o sobie nie mówi: przyznaje, czego nie widzi")
sprawdz(o(""), RAZEM[1], "sam Enter")
sprawdz("cd / ⏎ rm x^O" in o("cd /\rrm x\x0f"), True, "znaków sterujących nie da się przemycić")
for napis in {"en": ("Paste", "Paste and Match Style"), "es": ("Pegar", "Pegar con el mismo estilo")}[J]:
    sprawdz(bool(sowa2.WKLEJ.search(napis)), True, f"„{napis}” z menu wkleja, więc w terminalu pyta")
sprawdz(any(sowa2.WKLEJ.search(x) for x in {"en": ("Copy", "Close"), "es": ("Copiar", "Cerrar")}[J]), False, "a inne pozycje menu nie")

# ---- agent w przeglądarce: adres w sieci domowej ----
for adres, gdzie in (("http://router/", "router"), ("file:///etc/passwd", None)):
    ocena, pytanie = ap.ocen(ap.PRZEGLADARKA + "navigate", {"url": adres}, ap.Stan(Path("/private/tmp")))
    if gdzie:
        sprawdz((ocena, pytanie), ("pytaj", {"en": f"Let the agent go to {gdzie}? It isn’t a regular website.", "es": f"¿Permitir al agente entrar en {gdzie}? No es una página web normal."}[J]), "pyta o router w języku użytkownika")
        sprawdz(kamera.kciuk_wystarczy(pytanie), False, "a zgoda musi paść głosem")
    else:
        sprawdz(ocena, "nie", "a pliku w przeglądarce nie otwiera")

print("\nBŁĘDY:", "; ".join(map(str, BLEDY)) if BLEDY else "brak")
sys.exit(bool(BLEDY))
