"""Ikona na pasku menu bez paska: jej prawdziwe sterowanie włącza, wyłącza i uruchamia ponownie zmyśloną Sowa.app, która nie ma okien i leży w katalogu
tymczasowym. Prawdziwej Sowy, jej gniazda ani paska menu test nie dotyka."""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

TU = Path(__file__).resolve().parent
BLEDY = []
ID, ID_IKONY = "local.sowa.proba", "local.sowa.pasek.proba"
START_S, KONIEC_S, PRZYMUS_S = 6.0, 2.5, 1.5
WYL = "(Ustawienia…) | (Uruchom ponownie) | Włącz Owlhands | Otwieraj przy logowaniu"


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"), flush=True)
    if not warunek:
        BLEDY.append(opis)


def czekaj(warunek, ile=8.0):
    koniec = time.time() + ile
    while time.time() < koniec:
        if warunek():
            return True
        time.sleep(0.01)
    return False


def zyje(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


# Zmyślona Sowa.app. Co ma zrobić, czyta z pliku „tryb”, a wszystko, co ją spotkało, dopisuje do pliku „zapis”.
ATRAPA = r"""
let folder = Bundle.main.object(forInfoDictionaryKey: "Folder") as! String, gniazdo = folder + "/Sowa/pasek.sock"
let tryb = ((try? String(contentsOfFile: folder + "/tryb", encoding: .utf8)) ?? "dziala").trimmingCharacters(in: .whitespacesAndNewlines)
func zapisz(_ t: String) {
    let k = open(folder + "/zapis", O_WRONLY | O_CREAT | O_APPEND, 0o600), w = "\(ProcessInfo.processInfo.systemUptime) \(getpid()) \(t)\n"
    _ = w.withCString { write(k, $0, strlen($0)) }
    close(k)
}
zapisz((["start"] + CommandLine.arguments.dropFirst()).joined(separator: " "))
if tryb == "pada" { exit(3) }

var mikrofon = true, nasluch: Int32 = -1, polaczenie: Int32 = -1, zrodla: [DispatchSourceRead] = []
func stan() { let w = "{\"t\":\"stan\",\"mikrofon\":\(mikrofon),\"pid\":\(getpid())}\n"; _ = w.withCString { write(polaczenie, $0, strlen($0)) } }
func sluchaj() {
    var a = sockaddr_un()
    a.sun_family = sa_family_t(AF_UNIX)
    withUnsafeMutableBytes(of: &a.sun_path) { $0.copyBytes(from: gniazdo.utf8) }
    unlink(gniazdo)
    nasluch = socket(AF_UNIX, SOCK_STREAM, 0)
    _ = withUnsafePointer(to: &a) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { bind(nasluch, $0, socklen_t(MemoryLayout<sockaddr_un>.size)) } }
    listen(nasluch, 4)
    let s = DispatchSource.makeReadSource(fileDescriptor: nasluch, queue: .main)
    s.setEventHandler {
        polaczenie = accept(nasluch, nil, nil)
        stan()
        let k = polaczenie, r = DispatchSource.makeReadSource(fileDescriptor: k, queue: .main)
        r.setEventHandler {
            var b = [UInt8](repeating: 0, count: 4096)
            let n = read(k, &b, b.count)
            guard n > 0 else { r.cancel(); return }
            for l in String(decoding: b[..<n], as: UTF8.self).split(separator: "\n") {
                zapisz("odebrane \(l)")
                if l.contains("mikrofon") { mikrofon = l.contains("true"); stan() }
            }
        }
        r.setCancelHandler { close(k) }
        r.resume(); zrodla.append(r)
    }
    s.resume(); zrodla.append(s)
}

final class Atrapa: NSObject, NSApplicationDelegate {
    func applicationDidFinishLaunching(_: Notification) { if tryb != "milczy" { Timer.scheduledTimer(withTimeInterval: 0.3, repeats: false) { _ in sluchaj() } } }
    func applicationShouldTerminate(_: NSApplication) -> NSApplication.TerminateReply {
        zapisz("prosba o koniec")
        if tryb == "uparta" { return .terminateCancel }
        if polaczenie >= 0 { shutdown(polaczenie, SHUT_RDWR) }
        if nasluch >= 0 { unlink(gniazdo); close(nasluch) }
        let t = Timer(timeInterval: 1.2, repeats: false) { _ in zapisz("koniec"); NSApp.reply(toApplicationShouldTerminate: true) }
        RunLoop.main.add(t, forMode: .common); RunLoop.main.add(t, forMode: .modalPanel)
        return .terminateLater
    }
    func applicationShouldHandleReopen(_: NSApplication, hasVisibleWindows _: Bool) -> Bool { zapisz("otwarta drugi raz"); return false }
}
let atrapa = Atrapa()
NSApplication.shared.delegate = atrapa
NSApplication.shared.setActivationPolicy(.accessory)
NSApplication.shared.run()
"""
ATRAPA = "import AppKit\n" + ATRAPA

baza = Path(tempfile.mkdtemp(prefix="ik-")).resolve()   # krótko: ścieżka gniazda ma najwyżej 104 bajty
(baza / "Sowa").mkdir(mode=0o700)
GNIAZDO = baza / "Sowa/pasek.sock"
SOWA, OBOK = baza / "Owlhands.app", baza / "Ikona Owlhands.app"
JEZYK = baza / "Sowa/jezyk"
(baza / "Sowa/pamiec.db").touch()   # pamięć jest, a pliku z językiem nie ma: tak wygląda Mac, na którym Owlhands działała po polsku, zanim znała inne języki
os.environ |= {"SOWA_PAMIEC_PLIK": str(baza / "Sowa/pamiec.db"), "OWLHANDS_JEZYKI_MACA": "en-GB pl-PL", "OWLHANDS_JEZYK": "pl"}   # prawdziwego wyboru ikona nie czyta, a ostatnią zmienną ma pominąć
PROGRAM = str(SOWA / "Contents/MacOS/Sowa")


def zbuduj_atrape():
    (SOWA / "Contents/MacOS").mkdir(parents=True)
    (baza / "main.swift").write_text(ATRAPA)
    (SOWA / "Contents/Info.plist").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>CFBundleIdentifier</key><string>{ID}</string><key>CFBundleName</key><string>Sowa na próbę</string>
<key>CFBundleExecutable</key><string>Sowa</string><key>CFBundlePackageType</key><string>APPL</string><key>LSUIElement</key><true/>
<key>Folder</key><string>{baza}</string></dict></plist>""")
    subprocess.run(["swiftc", "-O", str(baza / "main.swift"), "-o", PROGRAM], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", str(SOWA)], check=True, capture_output=True)


def tryb(t): (baza / "tryb").write_text(t)
def jezyk(t):
    """Tak samo jak jezyk.zapisz: gotowy plik wskakuje na miejsce starego."""
    JEZYK.with_suffix(".tmp").write_text(t, "utf-8")
    os.replace(JEZYK.with_suffix(".tmp"), JEZYK)


def zapis(): return [w.split(" ", 2) for w in (baza / "zapis").read_text().splitlines()] if (baza / "zapis").exists() else []
def ile(co): return sum(w[2].startswith(co) for w in zapis())
def programy(ktory=PROGRAM): return [int(p) for p in subprocess.run(["pgrep", "-f", f"^{ktory}"], capture_output=True, text=True).stdout.split()]
def przod(): return subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()


class Ikona:
    """Program ikony w trybie prób: to samo sterowanie, które działa pod menu, tylko polecenia idą ze standardowego wejścia.
    przez_system: otwarta tak jak naprawdę. Tylko wtedy system zna jej identyfikator, a po nim poznaje ją Sowa."""

    def __init__(self, sowa=SOWA, przez_system=False):
        opcje = ["--proba", "--id", ID, "--gniazdo", str(GNIAZDO), "--sowa", str(sowa), "--czasy", f"{START_S},{KONIEC_S},{PRZYMUS_S}"]
        self.stany, self.okienka = [], []
        if przez_system:
            we, wy = baza / "wejscie", baza / "wyjscie"
            os.mkfifo(we)
            wy.touch()
            self.p, self.we = None, open(os.open(we, os.O_RDWR), "w", encoding="utf-8")
            subprocess.run(["open", "-g", "-n", "--stdin", str(we), "--stdout", str(wy), str(PAKIET), "--args", *opcje], check=True)
            czekaj(lambda: programy(PASEK))
            self.pid, linie = programy(PASEK)[0], dopisywane(wy)
        else:
            self.p = subprocess.Popen([str(PASEK), *opcje], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
            self.pid, self.we, linie = self.p.pid, self.p.stdin, self.p.stdout
        threading.Thread(target=self._czytaj, args=(linie,), daemon=True).start()

    def _czytaj(self, linie):
        for linia in linie:
            w = json.loads(linia)
            (self.stany if "wyglad" in w else self.okienka).append(w)

    @property
    def widac(self): return self.stany[-1]["wyglad"] if self.stany else None
    @property
    def menu(self): return self.stany[-1]["menu"] if self.stany else ""

    def klik(self, *pozycje):
        """„program mikrofon” klika agent, samo „mikrofon” człowiek."""
        self.we.write("".join(p + "\n" for p in pozycje))
        self.we.flush()

    def czeka_na(self, wyglad, ile=8.0): return czekaj(lambda: self.widac == wyglad, ile)

    def koniec(self):
        self.we.close()
        if self.p:
            return self.p.wait(3)
        os.kill(self.pid, signal.SIGTERM)
        return czekaj(lambda: not programy(PASEK), 3)


def dopisywane(plik):
    with open(plik, encoding="utf-8") as f:
        while plik.exists():
            yield from f
            time.sleep(0.01)


def czas(pid):
    """Ile procesora zużył proces, w sekundach."""
    m, s = subprocess.run(["ps", "-o", "time=", "-p", str(pid)], capture_output=True, text=True).stdout.strip().rsplit(":", 1)
    return float(m.split(":")[-1]) * 60 + float(s)


ikona = python = None
try:
    # ---- budowanie ----
    subprocess.run([str(TU / "zbuduj.sh"), str(baza / "zbudowana")], check=True, env={**os.environ, "PASEK_ID": ID_IKONY}, stdout=subprocess.DEVNULL)
    PAKIET = baza / "zbudowana/Ikona Owlhands.app"
    PASEK = PAKIET / "Contents/MacOS/Ikona Owlhands"
    opis = json.loads(subprocess.run(["plutil", "-convert", "json", "-o", "-", str(PAKIET / "Contents/Info.plist")], capture_output=True, text=True).stdout)
    sprawdz(subprocess.run(["codesign", "--verify", "--strict", str(PAKIET)], capture_output=True).returncode == 0, "podpis się zgadza")
    sprawdz(opis["LSUIElement"] is True and opis["SowaApp"] == "~/Applications/Owlhands.app" and not [k for k in opis if "Usage" in k], "bez ikony w Docku i bez próśb o zgody", opis)
    sprawdz((PAKIET / "Contents/Resources" / (opis["CFBundleIconFile"] + ".icns")).stat().st_size > 10000, "ma ikonę Sowy")
    sam = subprocess.run([str(PASEK), "--sprawdz"], capture_output=True, text=True)
    sprawdz(sam.returncode == 0 and sam.stdout.count("PASS") > 60, "program sam się sprawdza", [w for w in sam.stdout.splitlines() if not w.startswith("PASS")])
    sprawdz(subprocess.run([str(PASEK), "--proba", "--id", "local.sowa", "--gniazdo", str(GNIAZDO)], capture_output=True, stdin=subprocess.DEVNULL).returncode == 2, "tryb prób nie zgadza się na prawdziwą Sowę")
    zwykla = baza / "zwykla.app"
    shutil.copytree(PAKIET, zwykla)
    subprocess.run(["plutil", "-replace", "CFBundleIdentifier", "-string", "local.sowa.pasek", str(zwykla / "Contents/Info.plist")], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", str(zwykla)], check=True, capture_output=True)
    w = subprocess.run([str(zwykla / "Contents/MacOS/Ikona Owlhands"), "--proba", "--id", ID, "--gniazdo", str(GNIAZDO)], capture_output=True, input="mikrofon\n", text=True, timeout=5)
    sprawdz(w.returncode == 2 and "wyglad" not in w.stdout, "zwykła ikona w ogóle nie ma trybu prób, bo agent włączyłby nim mikrofon", w)
    zbuduj_atrape()

    # ---- włączanie ----
    przedtem = przod()
    tryb("dziala")
    ikona = Ikona()
    sprawdz(ikona.czeka_na("wylaczona") and ikona.menu == "(Wycisz mikrofon) | " + WYL, "Sowa nie działa: da się ją tylko włączyć", ikona.stany)
    t = time.time()
    ikona.klik("zasilanie")
    sprawdz(ikona.czeka_na("przymknieta") and time.time() - t < 0.2, "„Włącz” od razu przymyka oczy", (time.time() - t, ikona.stany))
    sprawdz(ikona.czeka_na("czuwa") and len(programy()) == 1 and ile("start") == 1, "oczy otwierają się, gdy Sowa się odezwie", (ikona.stany, zapis()))
    sprawdz([s["wyglad"] for s in ikona.stany] == ["wylaczona", "przymknieta", "czuwa"], "po drodze nic nie mignęło", ikona.stany)
    sprawdz(przod() == przedtem, "nie zabiera miejsca programowi użytkownika", (przedtem, przod()))

    # ---- mikrofon i ustawienia ----
    ikona.klik("program mikrofon")
    sprawdz(ikona.czeka_na("wyciszona") and zapis()[-1][2] == 'odebrane {"t":"mikrofon","wlacz":false}' or zapis()[-1][2] == 'odebrane {"wlacz":false,"t":"mikrofon"}', "wyciszyć może każdy", zapis()[-1])
    bylo = len(zapis())
    ikona.klik("program mikrofon", "program mikrofon", "ustawienia")
    sprawdz(czekaj(lambda: ile("odebrane") == 2) and "ustawienia" in zapis()[-1][2] and len(zapis()) == bylo + 1 and ikona.widac == "wyciszona", "włączyć mikrofonu program nie może, a ustawienia otwiera", zapis())
    ikona.klik("mikrofon")
    sprawdz(ikona.czeka_na("czuwa") and "true" in zapis()[-1][2], "człowiek może", zapis()[-1])

    # ---- język zmieniony w notchu, gdy ikona działa ----
    for tresc, wyciszona, czuwa in (("en\n", "Owlhands, microphone muted: Unmute microphone | Settings… | Restart | Turn off Owlhands | Open at login",
                                     "Owlhands, microphone on: Mute microphone | Settings… | Restart | Turn off Owlhands | Open at login"),
                                    ("es\n", "Owlhands, micrófono silenciado: Activar micrófono | Ajustes… | Reiniciar | Apagar Owlhands | Abrir al iniciar sesión",
                                     "Owlhands, micrófono activado: Silenciar micrófono | Ajustes… | Reiniciar | Apagar Owlhands | Abrir al iniciar sesión"),
                                    ("klingoński", "Owlhands, mikrofon wyciszony: Włącz mikrofon | Ustawienia… | Uruchom ponownie | Wyłącz Owlhands | Otwieraj przy logowaniu",
                                     "Owlhands, mikrofon włączony: Wycisz mikrofon | Ustawienia… | Uruchom ponownie | Wyłącz Owlhands | Otwieraj przy logowaniu")):
        jezyk(tresc)
        widziane = []
        for wyglad in ("wyciszona", "czuwa"):
            ikona.klik("mikrofon")
            ikona.czeka_na(wyglad)
            widziane.append(f"{ikona.stany[-1]['opis']}: {ikona.menu}")
        sprawdz(widziane == [wyciszona, czuwa] and ikona.p.poll() is None, f"plik „{tresc.strip()}”: nowy język przy najbliższej zmianie stanu, bez wstawania od nowa", widziane)
    JEZYK.unlink()

    # ---- ponowne uruchomienie ----
    stara = programy()[0]
    ikona.klik("ponownie", "ponownie", "ponownie")
    sprawdz(ikona.czeka_na("przymknieta", 1) and ikona.stany[-1]["opis"] == "Owlhands, uruchamia się ponownie", "„Uruchom ponownie” przymyka oczy", ikona.stany[-1])
    sprawdz(ikona.czeka_na("czuwa") and programy() != [stara] and len(programy()) == 1, "wstaje nowa", (stara, programy()))
    w = {(int(p), co): float(k) for k, p, co in zapis() if not co.startswith("odebrane")}
    sprawdz(ile("start") == 2 and ile("prosba") == 1 and w[(programy()[0], "start")] > w[(stara, "koniec")], "trzy kliknięcia to jeden koniec i jeden start, a start dopiero po końcu", zapis())
    for n in range(8):
        ikona.klik("ponownie")
        if not (ikona.czeka_na("przymknieta", 2) and ikona.czeka_na("czuwa")):
            break
    sprawdz(ile("start") == 10 and ile("otwarta") == 0 and not ikona.okienka and len(programy()) == 1, "osiem razy z rzędu, za każdym razem jedna", (ile("start"), ile("otwarta"), ikona.okienka))
    ikona.klik("ponownie")
    ikona.czeka_na("przymknieta", 2)
    ikona.klik("zasilanie")
    sprawdz(ikona.czeka_na("wylaczona") and not programy() and (time.sleep(1) or ile("start") == 10), "w trakcie można się rozmyślić: wyłącza się i nie wraca", (ikona.stany[-3:], ile("start")))

    # ---- wyłączanie ----
    ikona.klik("zasilanie", "zasilanie")
    sprawdz(czekaj(lambda: ile("start") == 11) and ikona.czeka_na("wylaczona") and not programy() and not ikona.okienka, "odwołany start: Sowa zdążyła wstać i zaraz się kończy", (ikona.stany[-4:], zapis()[-3:]))
    ikona.klik("zasilanie")
    ikona.czeka_na("czuwa")
    prosby = ile("prosba")
    ikona.klik("zasilanie", "zasilanie", "zasilanie")
    sprawdz(ikona.czeka_na("przymknieta", 1) and "(Wyłącz Owlhands)" in ikona.menu and len(programy()) == 1, "kończy porządnie, a menu na to czeka", ikona.menu)
    sprawdz(ikona.czeka_na("wylaczona") and not programy() and ile("prosba") == prosby + 1 and ile("start") == 12, "podwójne kliknięcie nie włącza jej z powrotem", zapis()[-4:])

    # ---- gdy coś nie działa ----
    tryb("uparta")
    ikona.klik("zasilanie")
    ikona.czeka_na("czuwa")
    t = time.time()
    ikona.klik("zasilanie")
    sprawdz(ikona.czeka_na("wylaczona") and not programy() and KONIEC_S - 0.1 < time.time() - t < KONIEC_S + 1.2, "nie chce się skończyć: po limicie kończy ją przymus", (time.time() - t, zapis()[-2:]))
    tryb("pada")
    ikona.klik("zasilanie")
    sprawdz(czekaj(lambda: ikona.okienka) and ikona.widac == "wylaczona" and (time.sleep(0.5) or ikona.okienka == [{"komunikat": "Nie udało się włączyć Owlhands."}]), "nie wstała: jedno zdanie", (ikona.okienka, ikona.stany[-2:]))
    ikona.okienka.clear()
    starty = ile("start")
    ikona.klik("logowanie")
    sprawdz(czekaj(lambda: ile("start") == starty + 1) and ikona.czeka_na("wylaczona") and (time.sleep(0.7) or not ikona.okienka), "przy logowaniu to samo dzieje się po cichu", ikona.okienka)
    tryb("milczy")
    ikona.klik("zasilanie")
    sprawdz(czekaj(lambda: "| Uruchom ponownie | Wyłącz Owlhands |" in ikona.menu, START_S + 2) and ikona.widac == "przymknieta" and not ikona.okienka, "działa, ale się nie odzywa: menu wraca, oczy zostają przymknięte", ikona.stany[-1])
    ikona.klik("zasilanie")
    sprawdz(ikona.czeka_na("wylaczona") and not programy(), "i da się ją wyłączyć")

    # ---- bez udziału ikony ----
    tryb("dziala")
    subprocess.run(["open", "-g", str(SOWA)], check=True)
    sprawdz(ikona.czeka_na("czuwa"), "włączona gdzie indziej: ikona sama to zauważa", ikona.stany[-2:])
    os.kill(programy()[0], signal.SIGKILL)
    t = time.time()
    sprawdz(ikona.czeka_na("wylaczona", 3) and not ikona.okienka, "padła: ikona gaśnie i niczego nie ogłasza", (time.time() - t, ikona.stany[-2:], ikona.okienka))
    tryb("milczy")   # bez gniazda, więc wiadomo o niej tylko od systemu
    subprocess.run(["open", "-g", str(SOWA)], check=True)
    sprawdz(czekaj(lambda: "| Wyłącz Owlhands |" in ikona.menu, 3), "samego startu programu też nie przegapi", ikona.stany[-1:])
    os.kill(programy()[0], signal.SIGTERM)
    sprawdz(ikona.czeka_na("wylaczona", 3), "ani jego końca", ikona.stany[-1:])
    tryb("dziala")
    druga = subprocess.run([str(PASEK), "--proba", "--id", ID, "--gniazdo", str(GNIAZDO)], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=5)
    sprawdz(json.loads(druga.stdout) == {"druga": True} and druga.returncode == 0, "drugi egzemplarz od razu się kończy", druga)

    # ---- Sowa z terminala, z prawdziwym pasek.py ----
    sprawdz(ikona.koniec() == 0, "kończy się razem z wejściem")
    ikona = Ikona(przez_system=True)
    KOD = f'''import sys, time, threading; sys.dont_write_bytecode = True; sys.path.insert(0, {str(TU.parent / "kod")!r}); import pasek
stop, mik = threading.Event(), dict(mikrofon=False)
def co(zd): stop.set() if zd["t"] == "wylacz" else (mik.update(mikrofon=bool(zd.get("wlacz"))), p.oglos())
pasek.IKONA = {ID_IKONY!r}
p = pasek.Pasek(lambda: dict(mik), co, {str(GNIAZDO)!r}).start(); stop.wait(60); p.zamknij(); time.sleep(1); print("posprzatane", flush=True)'''
    def z_terminala(): return subprocess.Popen([sys.executable, "-c", KOD], stdout=subprocess.PIPE, text=True)
    python = z_terminala()
    sprawdz(ikona.czeka_na("wyciszona") and "| Wyłącz Owlhands |" in ikona.menu and not programy(), "Sowę z terminala widać przez samo gniazdo", ikona.stany[-1:])
    ikona.klik("mikrofon")
    sprawdz(ikona.czeka_na("czuwa"), "Sowa poznaje ikonę i pozwala jej włączyć mikrofon", ikona.stany[-1:])
    ikona.klik("zasilanie")
    sprawdz(ikona.czeka_na("przymknieta", 1) and ikona.czeka_na("wylaczona") and python.wait(1) == 0 and python.stdout.read() == "posprzatane\n", "kończy się wiadomością, po swojemu, a ikona czeka na jej prawdziwy koniec", ikona.stany[-2:])
    python = z_terminala()
    ikona.czeka_na("wyciszona")
    starty = ile("start")
    ikona.klik("ponownie")
    sprawdz(ikona.czeka_na("czuwa") and python.poll() == 0 and ile("start") == starty + 1 and len(programy()) == 1, "uruchomiona ponownie wraca już jako Sowa.app", (python.poll(), zapis()[-2:]))

    # ---- Sowa sama otwiera ikonę, która leży obok niej ----
    tryb("milczy")
    shutil.copytree(SOWA, OBOK)   # też zmyślona: prawdziwa pokazałaby się na pasku
    subprocess.run(["plutil", "-replace", "CFBundleIdentifier", "-string", ID_IKONY + "2", str(OBOK / "Contents/Info.plist")], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", str(OBOK)], check=True, capture_output=True)
    subprocess.run([sys.executable, "-c", f'''import sys, time; sys.dont_write_bytecode = True; sys.path.insert(0, {str(TU.parent / "kod")!r}); import pasek
pasek.SOWA, pasek.IKONA = {ID!r}, {ID_IKONY + "2"!r}
for _ in range(2): pasek.uruchom_ikone(); time.sleep(1.5)'''], check=True)
    sprawdz([w[2] for w in zapis() if "--z-sowa" in w[2]] == ["start --z-sowa"] and ile("otwarta") == 0 and len(programy(OBOK)) == 1, "Sowa otwiera ikonę obok siebie, ale działającej drugi raz nie", zapis()[-3:])
    os.kill(programy(OBOK)[0], signal.SIGKILL)
    tryb("dziala")

    # ---- spoczynek ----
    def spoczynek(s):
        ps = lambda: (czas(ikona.pid), int(subprocess.run(["top", "-l", "1", "-pid", str(ikona.pid), "-stats", "idlew"], capture_output=True, text=True).stdout.split()[-1].rstrip("+")))
        (a, b), _, (c, d) = ps(), time.sleep(s), ps()
        return c - a, d - b
    zuzyte, pobudki = spoczynek(10)
    sprawdz(zuzyte <= 0.01 and pobudki <= 3, "połączona i bezczynna: 0% procesora", (zuzyte, pobudki))
    ikona.klik("zasilanie")
    ikona.czeka_na("wylaczona")
    time.sleep(8)
    zuzyte, pobudki = spoczynek(10)
    sprawdz(zuzyte <= 0.01 and pobudki <= 5, "a gdy Sowa jest wyłączona, też", (zuzyte, pobudki))
    sprawdz(ikona.koniec() and not ikona.okienka, "przez cały ten czas nie pokazała żadnego okienka", ikona.okienka)
    ikona = Ikona(sowa=baza / "Nie ma.app")
    ikona.czeka_na("wylaczona")
    ikona.klik("zasilanie")
    sprawdz(czekaj(lambda: ikona.okienka) and ikona.okienka == [{"komunikat": "Nie można znaleźć aplikacji „Owlhands”."}] and ikona.widac == "wylaczona", "nie ma czego włączyć: mówi o tym jednym zdaniem", ikona.okienka)
    for tresc, zdanie in (("en\n", "Can’t find the “Owlhands” app."), ("es\n", "No se encuentra la app «Owlhands».")):
        jezyk(tresc)
        ikona.okienka.clear()
        ikona.klik("zasilanie")
        sprawdz(czekaj(lambda: ikona.okienka) and ikona.okienka == [{"komunikat": zdanie}], f"to samo zdanie po zmianie na „{tresc.strip()}”", ikona.okienka)
    sprawdz(przod() == przedtem, "przez cały czas z przodu był ten sam program", (przedtem, przod()))
finally:
    if python and python.poll() is None:
        python.kill()
    for p in programy(baza):
        os.kill(p, signal.SIGKILL)
    czekaj(lambda: not programy(baza), 3)
    for a in (SOWA, OBOK, baza / "zbudowana/Ikona Owlhands.app"):
        subprocess.run(["/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister", "-u", str(a)], capture_output=True)
    shutil.rmtree(baza, ignore_errors=True)

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
