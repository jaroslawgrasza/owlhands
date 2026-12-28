// Ikona na pasku i jej menu. Klik otwiera zwykłe menu Maca, zawsze z tymi samymi pozycjami. Obrazków i skrótów klawiszowych przy nich
// nie ma: macOS 27 ukrywa obrazki w menu, a menu na pasku działają bez skrótów.
import AppKit
import ServiceManagement

@MainActor final class Menu: NSObject, NSMenuDelegate {
    let menu = NSMenu()
    private var pozycje: [Pozycja: NSMenuItem] = [:]
    private let wybrano: (Pozycja, Bool) -> Void
    private var stan = Stan()
    private var otwarteOd = TimeInterval.infinity, zuzyte: TimeInterval = 0

    init(wybrano: @escaping (Pozycja, _ czlowiek: Bool) -> Void) {
        self.wybrano = wybrano
        super.init()
        menu.autoenablesItems = false
        menu.delegate = self
        for grupa in [[Pozycja.mikrofon, .ustawienia], [.ponownie, .zasilanie], [.logowanie]] {
            if !menu.items.isEmpty { menu.addItem(.separator()) }
            for p in grupa {
                let i = NSMenuItem(title: "", action: #selector(wybrana), keyEquivalent: "")
                (i.target, i.representedObject) = (self, p)
                menu.addItem(i)
                pozycje[p] = i
            }
        }
    }

    func pokaz(_ s: Stan) {
        stan = s
        for (p, i) in pozycje { (i.title, i.isEnabled) = (s.tytul(p), s.czynna(p)) }
    }

    func menuNeedsUpdate(_: NSMenu) { pokaz(stan) }   // od ostatniej nowiny ktoś mógł zmienić język w notchu

    func menuWillOpen(_: NSMenu) {
        otwarteOd = ProcessInfo.processInfo.systemUptime
        Logowanie.sprawdz { [weak self] tak in self?.pozycje[.logowanie]?.state = tak ? .on : .off }
    }

    @objc private func wybrana(_ i: NSMenuItem) {
        guard let p = i.representedObject as? Pozycja else { return }
        let e = NSApp.currentEvent, czlowiek = Self.czlowiek(e, od: max(otwarteOd, zuzyte.nextUp), teraz: ProcessInfo.processInfo.systemUptime)
        zuzyte = max(zuzyte, e?.timestamp ?? 0)
        wybrano(p, czlowiek)
    }

    // Mikrofonu nie włączy sobie żaden program. Zdarzenie zrobione programowo niesie numer jego procesu, a prawdziwe ma 0, tak samo jak w notch/okno.swift.
    // Naciśnięcie przez Dostępność nie ma własnego zdarzenia i zastaje poprzednie. Dlatego liczy się tylko wybór z tego otwarcia menu i tylko raz.
    static func czlowiek(_ e: NSEvent?, od: TimeInterval, teraz: TimeInterval) -> Bool {
        let wybor: Set<NSEvent.EventType> = [.leftMouseDown, .leftMouseUp, .rightMouseDown, .rightMouseUp, .otherMouseDown, .otherMouseUp, .keyDown]
        guard let e, wybor.contains(e.type), e.timestamp >= od, teraz - e.timestamp < 2 else { return false }
        return e.cgEvent.map { $0.getIntegerValueField(.eventSourceUnixProcessID) == 0 } ?? false
    }
}

@MainActor final class NaPasku {
    private let miejsce = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength), menu: Menu
    private var powieka: CGFloat = 0, cel: CGFloat?, klatki: Timer?
    var widoczna: Bool { miejsce.isVisible }

    init(wybrano: @escaping (Pozycja, _ czlowiek: Bool) -> Void) {
        menu = Menu(wybrano: wybrano)
        miejsce.autosaveName = "Sowa"
        miejsce.behavior = [.removalAllowed, .terminationOnRemoval]   // system kończy program dopiero po puszczeniu, a nie w trakcie przeciągania
        miejsce.isVisible = true
        miejsce.menu = menu.menu
        miejsce.button?.imagePosition = .imageOnly
    }

    func pokaz(_ s: Stan) {
        menu.pokaz(s)
        miejsce.button?.toolTip = s.opis
        miejsce.button?.setAccessibilityLabel(s.opis)
        miejsce.button?.appearsDisabled = s.wyglad == .wylaczona
        rusz(do: s.wyglad.powieka)
    }

    // Powieki ruszają się tylko wtedy, gdy zmienia się stan. W spoczynku nie ma żadnego zegara.
    private func rusz(do nowy: CGFloat) {
        guard nowy != cel else { return }
        let od = powieka, start = ProcessInfo.processInfo.systemUptime, odRazu = cel == nil || NSWorkspace.shared.accessibilityDisplayShouldReduceMotion
        cel = nowy
        klatki?.invalidate()
        if odRazu { ustaw(nowy); return }
        let t = Timer(timeInterval: 1 / 60, repeats: true) { [weak self] t in
            MainActor.assumeIsolated {
                let u = min(1, (ProcessInfo.processInfo.systemUptime - start) / Oczy.mrugniecie)
                self?.ustaw(Oczy.wDrodze(od: od, do: nowy, u))
                if self == nil || u == 1 { t.invalidate() }
            }
        }
        RunLoop.main.add(t, forMode: .common)
        klatki = t
    }

    private func ustaw(_ p: CGFloat) {
        powieka = p
        miejsce.button?.image = Oczy.obraz(powieka: p)
    }
}

// „Otwieraj przy logowaniu”. Stan trzyma system i da się go zmienić także w Ustawieniach, więc czytamy go przy każdym otwarciu menu,
// ale z boku, żeby menu na nic nie czekało.
enum Logowanie {
    static func sprawdz(_ gotowe: @escaping @MainActor (Bool) -> Void) {
        DispatchQueue.global(qos: .userInitiated).async {
            let tak = SMAppService.mainApp.status == .enabled
            DispatchQueue.main.async { gotowe(tak) }
        }
    }

    // Oddaje zdanie dla człowieka, gdy się nie udało.
    static func przelacz() -> String? {
        let s = SMAppService.mainApp, bylo = s.status == .enabled
        if bylo { try? s.unregister() } else { try? s.register() }
        if s.status == .requiresApproval { SMAppService.openSystemSettingsLoginItems(); return nil }   // wyłączona tam da się włączyć tylko tam
        return (s.status == .enabled) != bylo ? nil : bylo ? tr("Nie udało się wyłączyć otwierania przy logowaniu.") : tr("Nie udało się włączyć otwierania przy logowaniu.")
    }

    // Czy to system otworzył program po zalogowaniu. Wiadomo to tylko podczas startu.
    static var teraz: Bool {
        let e = NSAppleEventManager.shared().currentAppleEvent
        return e?.eventID == kAEOpenApplication && e?.paramDescriptor(forKeyword: keyAEPropData)?.enumCodeValue == keyAELaunchedAsLogInItem
    }
}
