"""Sowa.app na próbę: osobna kopia z innym identyfikatorem i zmyśloną Sową, która tylko zapisuje, jak ją uruchomiono.
O żadne zgody nie pyta, okien nie pokazuje, prawdziwej Sowy nie rusza."""
import ctypes
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TU = Path(__file__).parent
BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:600]}"), flush=True)
    if not warunek:
        BLEDY.append(opis)


def czekaj(warunek, ile=10.0):
    koniec = time.time() + ile
    while time.time() < koniec:
        if warunek():
            return True
        time.sleep(0.05)
    return False


def zyje(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


baza = Path(tempfile.mkdtemp(prefix="sowa-app-")).resolve()
folder = baza / "folder ze spacją"
(folder / ".venv/bin").mkdir(parents=True)
(folder / "dziennik").mkdir()
(folder / ".venv/bin/python").symlink_to(sys.executable)
(folder / "sowa2.py").write_text('''
import ctypes, json, os, signal, sys, time
z = ctypes.CDLL("/usr/lib/libSystem.dylib").responsibility_get_pid_responsible_for_pid(os.getpid())
def koniec(n, _):
    time.sleep(0.5)
    open("posprzatane", "a").write("x")
    raise SystemExit(143)
signal.signal(signal.SIGTERM, koniec)
open("starty", "a").write(json.dumps({"pid": os.getpid(), "ppid": os.getppid(), "odpowiada": z, "folder": os.getcwd(), "aplikacja": os.environ.get("SOWA_APLIKACJA"),
    "klucz": bool(os.environ.get("SONIOX_API_KEY")), "jezyk": os.environ.get("OWLHANDS_JEZYK"), "utf8": sys.stdout.encoding, "obce": [k for k in os.environ if k.startswith(("CLAUDE", "ANTHROPIC"))]}) + "\\n")
tryb = open("tryb").read()
if tryb == "pada od razu": sys.exit(3)
if tryb == "pada po chwili":
    time.sleep(1.5); open("tryb", "w").write("dziala"); os._exit(9)
time.sleep(120)
''')


def starty(): return [json.loads(w) for w in (folder / "starty").read_text().splitlines()] if (folder / "starty").exists() else []
def log(): return (folder / "dziennik/aplikacja.log").read_text() if (folder / "dziennik/aplikacja.log").exists() else ""
def tryb(t): (folder / "tryb").write_text(t)
def jezyk(t): (baza / "jezyk").write_text(t, "utf-8")
def przod(): return subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()


subprocess.run([str(TU / "zbuduj.sh"), str(baza)], check=True, env={**os.environ, "SOWA_FOLDER": str(folder), "SOWA_ID": "local.sowa.proba"}, stdout=subprocess.DEVNULL)
APP = baza / "Owlhands.app"
PROGRAM = str(APP / "Contents/MacOS/Owlhands")
(baza / "pamiec.db").touch()   # pamięć jest, pliku z językiem nie ma: okienka po polsku. Prawdziwego wyboru próba nie czyta.
SRODOWISKO = [x for z in (f"SOWA_PAMIEC_PLIK={baza}/pamiec.db", "OWLHANDS_JEZYKI_MACA=en-GB pl-PL", "OWLHANDS_JEZYK=pl") for x in ("--env", z)]
def otworz(*arg): subprocess.run(["open", "-g", *SRODOWISKO, str(APP), "--args", "--proba", *arg], check=True, stderr=subprocess.DEVNULL)   # otwierana drugi raz: open narzeka, że środowiska już nie zmieni
def aplikacje(): return [int(p) for p in subprocess.run(["pgrep", "-f", "^" + PROGRAM], capture_output=True, text=True).stdout.split()]


sprawdz(subprocess.run(["codesign", "--verify", "--strict", str(APP)], capture_output=True).returncode == 0, "podpis się zgadza")
opis = json.loads(subprocess.run(["plutil", "-convert", "json", "-o", "-", str(APP / "Contents/Info.plist")], capture_output=True, text=True).stdout)
sprawdz(opis["SowaFolder"] == str(folder) and "NSCameraUsageDescription" in opis and "NSMicrophoneUsageDescription" in opis, "wie, gdzie jest Sowa, i ma opisy zgód")
try:
    przedtem = przod()
    tryb("dziala")
    otworz()
    sprawdz(czekaj(starty) and len(aplikacje()) == 1, "otwarta aplikacja uruchamia Sowę", log())
    s, a = starty()[-1], aplikacje()[0]
    sprawdz(s["ppid"] == a and s["odpowiada"] == a, "za Sowę odpowiada aplikacja, a nie Claude: to jej zgody się liczą", (s, a))
    sprawdz(s["folder"] == str(folder) and s["aplikacja"] == "1" and not s["obce"], "czyste środowisko, właściwy folder", s)
    sprawdz(s["klucz"], "klucz z ~/.zshrc dociera do Sowy", s)
    sprawdz(przod() == przedtem, "nie zabiera miejsca programowi użytkownika", (przedtem, przod()))
    otworz()
    sprawdz(czekaj(lambda: "Zamknąć Owlhands?" in log()) and len(starty()) == 1 and len(aplikacje()) == 1, "otwarta drugi raz pyta o zamknięcie, drugiej Sowy nie ma", log())
    for tresc, pytanie in (("en\n", "Quit Owlhands?"), ("es\n", "¿Cerrar Owlhands?"), ("klingoński", "Zamknąć Owlhands?")):
        jezyk(tresc)
        otworz()
        sprawdz(czekaj(lambda: log().endswith(f"okienko: {pytanie}\n")) and len(starty()) == 1, f"plik „{tresc.strip()}” zmieniony, gdy działa: pyta „{pytanie}”", log()[-200:])
    sprawdz(s["jezyk"] is None and s["utf8"].lower() == "utf-8", "Sowa dostaje UTF-8, a język wybiera sama", s)
    jezyk("en\n")
    os.kill(a, signal.SIGTERM)
    sprawdz(czekaj(lambda: not zyje(a)) and not zyje(s["pid"]) and (folder / "posprzatane").read_text() == "x", "zamykana czeka, aż Sowa po sobie posprząta", log())

    otworz()
    czekaj(lambda: len(starty()) == 2)
    s, a = starty()[-1], aplikacje()[0]
    os.kill(s["pid"], signal.SIGTERM)
    sprawdz(czekaj(lambda: not zyje(a)), "Sowa zamknięta z zewnątrz: aplikacja też się kończy", log())
    sprawdz(len(starty()) == 2, "i nie podnosi jej na siłę")

    tryb("pada po chwili")
    otworz()
    sprawdz(czekaj(lambda: len(starty()) == 4), "Sowa, która padła w trakcie, wstaje sama", (len(starty()), log()))
    os.kill(aplikacje()[0], signal.SIGTERM)
    czekaj(lambda: not aplikacje())
    tryb("pada od razu")
    otworz()
    sprawdz(czekaj(lambda: "Owlhands quit right after starting." in log()) and czekaj(lambda: not aplikacje()) and len(starty()) == 5, "Sowa, która nie może wystartować, nie kręci się w kółko", (len(starty()), log()))

    tryb("dziala")
    jezyk("es\n")
    obca = subprocess.Popen([str(folder / ".venv/bin/python"), "-u", "sowa2.py"], cwd=folder, start_new_session=True)
    czekaj(lambda: len(starty()) == 6)
    niewinna = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", "-u", "sowa2.py"], cwd=baza)
    otworz()
    sprawdz(czekaj(lambda: "Owlhands ya está en marcha, iniciada fuera de la app." in log()) and czekaj(lambda: not aplikacje()) and obca.poll() is None, "Sowy uruchomionej gdzie indziej nie zamyka bez pytania", log())
    otworz("--zastap")
    sprawdz(czekaj(lambda: obca.poll() is not None and len(starty()) == 7), "z --zastap zajmuje jej miejsce", (len(starty()), log()))
    sprawdz(niewinna.poll() is None, "programu z innego folderu nie rusza")
    niewinna.kill()
    sprawdz(starty()[-1]["odpowiada"] == aplikacje()[0], "i odpowiada za nową")
finally:
    for p in aplikacje():
        os.kill(p, signal.SIGTERM)
    czekaj(lambda: not aplikacje())
    for x in starty():
        if zyje(x["pid"]):
            os.kill(x["pid"], signal.SIGKILL)
    subprocess.run(["/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister", "-u", str(APP)], capture_output=True)

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
