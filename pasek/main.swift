// Ikona Owlhands (do 26.12.2026: Ikona Sowy): jej oczy na pasku menu, z których się ją włącza, wyłącza, wycisza i uruchamia ponownie. Osobny program, bo ma działać także wtedy,
// gdy Sowa jest wyłączona, a Owlhands.app po każdej przebudowie traci zgody systemowe. Ta ikona żadnych zgód nie ma i o żadne nie pyta.
//
// open "Ikona Owlhands.app"                  ikona na pasku; wyciągnięta z niego (Command i przeciągnięcie) wraca
// open -g "Ikona Owlhands.app" --args --z-sowa   tak otwiera ją Sowa: gdy ktoś wyciągnął ikonę, program od razu się kończy
// "Ikona Owlhands" --sprawdz                 sam się sprawdza, bez paska i okien
// "Ikona Owlhands" --obraz KATALOG           rysunki wszystkich stanów na jednym arkuszu
// "Ikona Owlhands" --proba ...               samo sterowanie bez ikony, polecenia ze standardowego wejścia; tylko w kopii z innym identyfikatorem (t_ikona.py)

import AppKit

let argumenty = Array(CommandLine.arguments.dropFirst())
let idSowy = "local.sowa", gniazdoSowy = NSHomeDirectory() + "/Library/Application Support/Sowa/pasek.sock"

// Owlhands.app leży obok ikony. Gdy ktoś je rozdzielił, zostaje miejsce zapisane w Info.plist, a na końcu to, co zna system.
func gdzieSowa() -> URL? {
    let obok = Bundle.main.bundleURL.deletingLastPathComponent().appendingPathComponent("Owlhands.app")
    let zapisana = (Bundle.main.object(forInfoDictionaryKey: "SowaApp") as? String).map { URL(fileURLWithPath: ($0 as NSString).expandingTildeInPath) }
    return [obok, zapisana].compactMap { $0 }.first { NSDictionary(contentsOf: $0.appendingPathComponent("Contents/Info.plist"))?["CFBundleIdentifier"] as? String == idSowy }
        ?? NSWorkspace.shared.urlForApplication(withBundleIdentifier: idSowy)
}

// Jedna ikona na pasku. Zamek leży na katalogu gniazda i znika razem z programem, więc nie zostaje po nim plik do sprzątania.
func jedyna(gniazdo: String) -> Bool {
    let katalog = (gniazdo as NSString).deletingLastPathComponent
    try? FileManager.default.createDirectory(atPath: katalog, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
    let k = open(katalog, O_RDONLY | O_DIRECTORY | O_CLOEXEC)
    return k < 0 || flock(k, LOCK_EX | LOCK_NB) == 0
}

@MainActor final class Program: NSObject, NSApplicationDelegate {
    static var wyciagnieta: Bool {
        get { UserDefaults.standard.bool(forKey: "wyciagnieta") }
        set { newValue ? UserDefaults.standard.set(true, forKey: "wyciagnieta") : UserDefaults.standard.removeObject(forKey: "wyciagnieta") }
    }
    private let sterowanie = Sterowanie(id: idSowy, gniazdo: gniazdoSowy, gdzie: gdzieSowa)
    private var ikona: NaPasku?, poKroku = false

    func applicationDidFinishLaunching(_: Notification) {
        let poczatek = Stan.poczatek(uruchamiaSowa: argumenty.contains("--z-sowa"), logowanie: Logowanie.teraz, wyciagnieta: Self.wyciagnieta)
        if case .ikona = poczatek {
            Self.wyciagnieta = false
            ikona = NaPasku { [sterowanie] p, czlowiek in
                guard p == .logowanie else { sterowanie.kliknij(p, czlowiek: czlowiek); return }
                if let zle = Logowanie.przelacz(), czlowiek { sterowanie.komunikat(zle) }
            }
        }
        sterowanie.komunikat = okienko
        sterowanie.poZmianie = { [weak self] s in
            self?.ikona?.pokaz(s)
            if self?.poKroku == true, !s.zajeta { RunLoop.main.perform(inModes: [.common]) { NSApp.terminate(nil) } }
        }
        sterowanie.start()
        if poczatek == .ikona(zSowa: true) || poczatek == .samaSowa { sterowanie.podaj(.wlacz(czlowiek: false)) }
        if ikona == nil { poKroku = true; sterowanie.poZmianie(sterowanie.stan) }
    }

    // Tędy przechodzi też wyciągnięcie ikony z paska. Kto przedtem kliknął „Uruchom ponownie”, ten dalej czeka na Sowę, więc najpierw kończymy to, co trwa.
    func applicationShouldTerminate(_: NSApplication) -> NSApplication.TerminateReply {
        guard let ikona, !ikona.widoczna else { return .terminateNow }
        Self.wyciagnieta = true
        guard sterowanie.stan.zajeta else { return .terminateNow }
        poKroku = true
        return .terminateCancel
    }

    func applicationShouldHandleReopen(_: NSApplication, hasVisibleWindows _: Bool) -> Bool { false }

    // Nie wprost: okienko czeka na kliknięcie, a kolejka główna, którą przychodzą nowiny o Sowie, stałaby wtedy razem z nim.
    private func okienko(_ tekst: String) {
        RunLoop.main.perform(inModes: [.common]) {
            let a = NSAlert()
            a.messageText = tekst
            NSApp.activate()
            a.runModal()
        }
    }
}

MainActor.assumeIsolated {
    if argumenty.contains("--sprawdz") { exit(Proby.sprawdz() ? 0 : 1) }
    if let i = argumenty.firstIndex(of: "--obraz"), i + 1 < argumenty.count { exit(Proby.obraz(w: URL(fileURLWithPath: argumenty[i + 1])) ? 0 : 1) }
    if argumenty.contains("--proba") { Proby.proba() }

    let zSowa = argumenty.contains("--z-sowa")
    if !jedyna(gniazdo: gniazdoSowy) || zSowa && Program.wyciagnieta { exit(0) }
    let program = Program()
    NSApplication.shared.delegate = program
    NSApplication.shared.setActivationPolicy(.accessory)
    withExtendedLifetime(program) { NSApplication.shared.run() }   // NSApplication trzyma delegata słabo
}
