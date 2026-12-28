// Sowa.app: z niej Sowa startuje i do niej należą jej zgody na mikrofon, ekran, sterowanie i kamerę. Uruchomiona z sesji Claude Code
// działała na jego zgodach, a on nie ma prawa do kamery, więc gestów nie dałoby się tam włączyć.
// Sam kod zostaje w folderze Sowy (SowaFolder w Info.plist). Dzięki temu zmiana w Sowie nie zmienia tej aplikacji i nie kasuje zgód.
//
// open Sowa.app                      start; gdy już działa, pyta, czy ją zamknąć
// open -g Sowa.app --args --zastap   start w miejsce Sowy uruchomionej z sesji, bez pytania

import AppKit
import ApplicationServices
import AVFoundation

let argumenty = Set(CommandLine.arguments.dropFirst())
let proba = argumenty.contains("--proba")           // testy: bez pytania o zgody, okienka idą na stdout
let folder = URL(fileURLWithPath: Bundle.main.object(forInfoDictionaryKey: "SowaFolder") as? String ?? "").resolvingSymlinksInPath()

func zapisz(_ tekst: String) {
    let plik = folder.appendingPathComponent("dziennik/aplikacja.log"), linia = Data("\(Date().ISO8601Format()) \(tekst)\n".utf8)
    if let u = try? FileHandle(forWritingTo: plik) { _ = try? u.seekToEnd(); try? u.write(contentsOf: linia); try? u.close() } else { try? linia.write(to: plik) }
}

// ---------- zgody ----------

// Bez tych trzech Sowa nie usłyszy, nie zobaczy albo niczego nie kliknie. O kamerę pyta dopiero, gdy ktoś ją pierwszy raz włączy.
enum Zgoda: String, CaseIterable {
    case mikrofon, dostepnosc, ekran

    var jest: Bool {
        switch self {
        case .mikrofon: AVCaptureDevice.authorizationStatus(for: .audio) == .authorized
        case .dostepnosc: AXIsProcessTrusted()
        case .ekran: CGPreflightScreenCaptureAccess()
        }
    }
    func popros() {
        switch self {
        case .mikrofon: AVCaptureDevice.requestAccess(for: .audio) { _ in }
        case .dostepnosc: _ = AXIsProcessTrustedWithOptions(["AXTrustedCheckOptionPrompt": true] as CFDictionary)
        case .ekran: _ = CGRequestScreenCaptureAccess()
        }
    }
    var nazwa: String {   // tak samo jak w Ustawieniach systemowych. W dzienniku po polsku, człowiekowi przez tr()
        switch self {
        case .mikrofon: "Mikrofon"
        case .dostepnosc: "Dostępność"
        case .ekran: "Nagrywanie ekranu i dźwięku systemowego"
        }
    }
    var ustawienia: URL {
        let karta = switch self { case .mikrofon: "Microphone"; case .dostepnosc: "Accessibility"; case .ekran: "ScreenCapture" }
        return URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_\(karta)")!
    }
}

if argumenty.contains("--zgody") {
    print(Zgoda.allCases.filter { !$0.jest }.map(\.rawValue).joined(separator: ","))
    exit(0)
}

// Działający program dowiaduje się o nowej zgodzie na ekran dopiero po restarcie, a świeży od razu. Dlatego pyta za każdym razem nowy.
func brakuje() -> [Zgoda] {
    let p = Process(), rura = Pipe()
    p.executableURL = Bundle.main.executableURL
    p.arguments = ["--zgody"]
    p.standardOutput = rura
    guard (try? p.run()) != nil else { return Zgoda.allCases.filter { !$0.jest } }
    let wynik = String(decoding: rura.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
    return wynik.trimmingCharacters(in: .whitespacesAndNewlines).split(separator: ",").compactMap { Zgoda(rawValue: String($0)) }
}

// ---------- inne Sowy ----------

// Sowy z tego samego folderu, uruchomione poza aplikacją. Dwie naraz słuchałyby tego samego mikrofonu i klikały jedna przez drugą.
func inneSowy() -> [pid_t] {
    let p = Process(), rura = Pipe()
    p.executableURL = URL(fileURLWithPath: "/usr/bin/pgrep")
    p.arguments = ["-f", "python[0-9.]* -u sowa2\\.py$"]
    p.standardOutput = rura
    guard (try? p.run()) != nil else { return [] }
    return String(decoding: rura.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self).split(separator: "\n").compactMap { pid_t($0) }.filter { pid in
        var w = proc_vnodepathinfo()
        guard proc_pidinfo(pid, PROC_PIDVNODEPATHINFO, 0, &w, Int32(MemoryLayout<proc_vnodepathinfo>.size)) > 0 else { return false }
        let gdzie = withUnsafeBytes(of: &w.pvi_cdir.vip_path) { String(cString: $0.bindMemory(to: CChar.self).baseAddress!) }
        return URL(fileURLWithPath: gdzie).resolvingSymlinksInPath() == folder
    }
}

// ---------- aplikacja ----------

final class Aplikacja: NSObject, NSApplicationDelegate {
    private var sowa: Process?, od = Date(), zegar: Timer?
    private var czekaNa: Zgoda?, poproszone = Set<Zgoda>()
    private var zamykam = false
    private static let krotko = proba ? 1.0 : 60.0    // kto padł wcześniej, padnie i po ponownym uruchomieniu
    private static let brakKlucza: Int32 = 78         // klucz.BRAK w Pythonie

    func applicationDidFinishLaunching(_: Notification) {
        try? FileManager.default.createDirectory(at: folder.appendingPathComponent("dziennik"), withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
        signal(SIGTERM, SIG_IGN)
        let s = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
        // Nie wprost: aplikacja czeka na Sowę wewnątrz terminate, a kolejka główna stałaby wtedy razem z nią.
        s.setEventHandler { RunLoop.main.perform { NSApp.terminate(nil) } }
        s.resume()
        sygnal = s
        proba ? zastapIUruchom() : zgody()
    }
    private var sygnal: DispatchSourceSignal?

    // Po jednej zgodzie naraz: trzy okna systemu jednocześnie zasłaniałyby się nawzajem.
    private func zgody() {
        guard let brak = brakuje().first else { czekaNa = nil; zastapIUruchom(); return }
        czekaNa = brak
        if poproszone.insert(brak).inserted { zapisz("proszę o zgodę: \(brak.nazwa)"); brak.popros() }
        zegar = Timer.scheduledTimer(withTimeInterval: 1, repeats: false) { [weak self] _ in self?.zgody() }
    }

    private func zastapIUruchom() {
        let inne = inneSowy()
        guard !inne.isEmpty else { uruchom(); return }
        guard argumenty.contains("--zastap") || zapytaj(tr("Owlhands już działa, uruchomiona poza aplikacją."), tr("Jeśli ją zastąpisz, przerwiesz to, co teraz robi."), tr("Zastąp"), tr("Zostaw")) else { NSApp.terminate(nil); return }
        zapisz("zastępuję Owlhands \(inne)")
        inne.forEach { kill($0, SIGTERM) }
        czekajAzZgasna(inne, do: Date().addingTimeInterval(12))
    }

    private func czekajAzZgasna(_ inne: [pid_t], do koniec: Date) {
        let zyja = inne.filter { kill($0, 0) == 0 }
        if zyja.isEmpty { uruchom(); return }
        if Date() > koniec {
            zapisz("tamta Owlhands nie chce się zamknąć: \(zyja)")
            _ = zapytaj(tr("Tamta Owlhands nie chce się zamknąć."), tr("Zamknij ją tam, gdzie ją uruchomiono, i otwórz Owlhands jeszcze raz."), "OK", nil)
            NSApp.terminate(nil)
            return
        }
        Timer.scheduledTimer(withTimeInterval: 0.2, repeats: false) { [weak self] _ in self?.czekajAzZgasna(inne, do: koniec) }
    }

    // Powłoka logowania, bo klucze i ustawienia można mieć w ~/.zshrc. Środowisko czyste, jak w nowym terminalu.
    // Z LANG liczy się tylko UTF-8, a język Owlhands wybiera sama (jezyk.py).
    private func uruchom() {
        let dom = NSHomeDirectory(), p = Process()
        p.executableURL = URL(fileURLWithPath: "/bin/zsh")
        p.arguments = ["-lic", "exec .venv/bin/python -u sowa2.py"]
        p.currentDirectoryURL = folder
        p.environment = ["HOME": dom, "USER": NSUserName(), "LOGNAME": NSUserName(), "SHELL": "/bin/zsh", "LANG": "pl_PL.UTF-8", "TERM": "xterm-256color",
                         "TMPDIR": NSTemporaryDirectory(), "PATH": "\(dom)/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin", "SOWA_APLIKACJA": "1"]
        let wyjscie = folder.appendingPathComponent("dziennik/wyjscie.log") // to, co padnie, zanim Sowa sama zacznie zapisywać
        FileManager.default.createFile(atPath: wyjscie.path, contents: nil)
        let plik = try? FileHandle(forWritingTo: wyjscie)
        p.standardInput = FileHandle.nullDevice
        p.standardOutput = plik ?? FileHandle.nullDevice
        p.standardError = plik ?? FileHandle.nullDevice
        p.terminationHandler = { p in
            RunLoop.main.perform(inModes: [.common, .modalPanel]) { self.skonczyla(p) }
            CFRunLoopWakeUp(CFRunLoopGetMain())
        }
        od = Date()
        do { try p.run() } catch {
            zapisz("nie da się uruchomić: \(error.localizedDescription)")
            _ = zapytaj(tr("Owlhands nie wystartowała."), tr("Nie ma jej kodu w folderze {folder}.", ["folder": folder.path]), "OK", nil)
            NSApp.terminate(nil)
            return
        }
        sowa = p
        zapisz("start, proces \(p.processIdentifier)")
    }

    // Zamknięta z zewnątrz (SIGTERM) albo po swojemu: aplikacja kończy razem z nią. Padła w trakcie: wstaje sama.
    private func skonczyla(_ p: Process) {
        guard sowa === p else { return }
        sowa = nil
        let padla = p.terminationReason == .uncaughtSignal ? p.terminationStatus != SIGTERM : ![0, 128 + SIGTERM].contains(p.terminationStatus)
        zapisz("koniec, kod \(p.terminationStatus)")
        if zamykam { NSApp.reply(toApplicationShouldTerminate: true); return }
        if p.terminationReason == .exit, p.terminationStatus == Self.brakKlucza { poprosOKlucz(); return }
        guard padla else { NSApp.terminate(nil); return }
        if Date().timeIntervalSince(od) > Self.krotko {
            Timer.scheduledTimer(withTimeInterval: proba ? 0.2 : 2, repeats: false) { [weak self] _ in self?.uruchom() }
        } else {
            if zapytaj(tr("Owlhands wyłączyła się zaraz po starcie."), tr("Powód jest w jej zapisie."), tr("Pokaż zapis"), tr("Zamknij")) {
                NSWorkspace.shared.activateFileViewerSelecting([folder.appendingPathComponent("dziennik/wyjscie.log")])
            }
            NSApp.terminate(nil)
        }
    }

    // ---------- klucz do rozpoznawania mowy ----------

    // Klucz idzie z tego okienka prosto do pęku kluczy. Nie przechodzi przez plik, terminal ani agenta, który instalował program.
    private func poprosOKlucz(_ uwaga: String = tr("Zamienia Twoją mowę na tekst. Klucz trafi do pęku kluczy tego Maca.")) {
        guard !proba else { zapisz("okienko: klucz"); NSApp.terminate(nil); return }
        let a = NSAlert(), pole = NSSecureTextField(frame: NSRect(x: 0, y: 0, width: 260, height: 24))
        a.messageText = tr("Wklej klucz Soniox")
        a.informativeText = uwaga
        pole.placeholderString = tr("Klucz API")
        a.accessoryView = pole
        a.window.initialFirstResponder = pole
        for n in [tr("Zapisz"), tr("Skąd go wziąć"), tr("Zamknij")] { a.addButton(withTitle: n) }
        NSApp.activate()
        switch a.runModal() {
        case .alertFirstButtonReturn:
            let klucz = pole.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
            guard klucz.range(of: "^[A-Za-z0-9._-]{16,}$", options: .regularExpression) != nil else { poprosOKlucz(tr("To nie wygląda na klucz. Skopiuj go jeszcze raz z konsoli Soniox, z zakładki API Keys.")); return }
            sprawdz(klucz) { [weak self] dobry in
                guard let self else { return }
                guard dobry else { self.poprosOKlucz(tr("Soniox nie zna tego klucza. Skopiuj go jeszcze raz z zakładki API Keys.")); return }
                guard self.schowaj(klucz) else { self.poprosOKlucz(tr("Pęk kluczy nie przyjął klucza. Spróbuj jeszcze raz.")); return }
                self.uruchom()
            }
        case .alertSecondButtonReturn:
            NSWorkspace.shared.open(URL(string: "https://console.soniox.com")!)
            poprosOKlucz(tr("Załóż konto, doładuj je i utwórz klucz w zakładce API Keys. Potem wklej go tutaj."))
        default: NSApp.terminate(nil)
        }
    }

    // Zły jest tylko klucz, który Soniox odrzucił. Bez sieci wierzymy na słowo.
    private func sprawdz(_ klucz: String, _ potem: @escaping (Bool) -> Void) {
        var z = URLRequest(url: URL(string: "https://api.soniox.com/v1/models")!, timeoutInterval: 8)
        z.setValue("Bearer \(klucz)", forHTTPHeaderField: "Authorization")
        URLSession.shared.dataTask(with: z) { _, odp, _ in
            let kod = (odp as? HTTPURLResponse)?.statusCode ?? 0
            DispatchQueue.main.async { potem(![401, 403].contains(kod)) }
        }.resume()
    }

    // Przez wejście „security -i”, a nie w argumentach: te widzi każdy program na Macu.
    private func schowaj(_ klucz: String) -> Bool {
        let p = Process(), rura = Pipe()
        p.executableURL = URL(fileURLWithPath: "/usr/bin/security")
        p.arguments = ["-i"]
        p.standardInput = rura
        p.standardOutput = FileHandle.nullDevice
        p.standardError = FileHandle.nullDevice
        guard (try? p.run()) != nil else { return false }
        try? rura.fileHandleForWriting.write(contentsOf: Data("add-generic-password -U -a owlhands -s owlhands-soniox -l \"Owlhands: Soniox\" -w \(klucz)\n".utf8))
        try? rura.fileHandleForWriting.close()
        p.waitUntilExit()
        return p.terminationStatus == 0
    }

    func applicationShouldHandleReopen(_: NSApplication, hasVisibleWindows _: Bool) -> Bool {
        if let czekaNa {
            if zapytaj(tr("Owlhands czeka na zgodę: {zgoda}.", ["zgoda": tr(czekaNa.nazwa)]), tr("Włącz ją przy Owlhands w Ustawieniach, a wystartuje sama."), tr("Otwórz Ustawienia"), tr("Zamknij Owlhands")) { NSWorkspace.shared.open(czekaNa.ustawienia) }
            else { NSApp.terminate(nil) }
        } else if sowa != nil, zapytaj(tr("Zamknąć Owlhands?"), tr("Żeby wróciła, otwórz ją jeszcze raz."), tr("Zamknij Owlhands"), tr("Zostaw")) { NSApp.terminate(nil) }
        return false
    }

    // Sowa ma czas po sobie posprzątać: zgasić kamerę, zapisać, czego się nauczyła, i zamknąć agentów.
    func applicationShouldTerminate(_: NSApplication) -> NSApplication.TerminateReply {
        guard let p = sowa, p.isRunning else { return .terminateNow }
        guard !zamykam else { return .terminateLater }
        zamykam = true
        p.terminate()
        DispatchQueue.global().asyncAfter(deadline: .now() + 12) { if p.isRunning { kill(p.processIdentifier, SIGKILL) } }
        return .terminateLater
    }

    private func zapytaj(_ tytul: String, _ tresc: String, _ tak: String, _ nie: String?) -> Bool {
        guard !proba else { zapisz("okienko: \(tytul)"); return false }
        let a = NSAlert()
        a.messageText = tytul
        a.informativeText = tresc
        a.addButton(withTitle: tak)
        if let nie { a.addButton(withTitle: nie) }
        NSApp.activate()
        return a.runModal() == .alertFirstButtonReturn
    }
}

// Program bez Docka nie ma menu, a bez pozycji „Wklej” okienko na klucz nie przyjęłoby Command-V.
let menu = NSMenu(), pozycja = NSMenuItem(), edycja = NSMenu(title: tr("Edycja"))
edycja.addItem(withTitle: tr("Wytnij"), action: #selector(NSText.cut(_:)), keyEquivalent: "x")
edycja.addItem(withTitle: tr("Kopiuj"), action: #selector(NSText.copy(_:)), keyEquivalent: "c")
edycja.addItem(withTitle: tr("Wklej"), action: #selector(NSText.paste(_:)), keyEquivalent: "v")
edycja.addItem(withTitle: tr("Zaznacz wszystko"), action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
pozycja.submenu = edycja
menu.addItem(pozycja)

let aplikacja = Aplikacja()
NSApplication.shared.delegate = aplikacja
NSApplication.shared.mainMenu = menu
NSApplication.shared.setActivationPolicy(.accessory)
NSApplication.shared.run()
