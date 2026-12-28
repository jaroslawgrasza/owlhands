// Sprawdzanie bez paska menu, okien i prawdziwej Sowy: --sprawdz przechodzi przez decyzje, menu, wiadomości i rysunek, --obraz rysuje arkusz stanów,
// a --proba uruchamia samo sterowanie, które t_ikona.py prowadzi na atrapie.
import AppKit

@MainActor enum Proby {
    private static var bledy: [String] = []

    private static func sprawdz(_ ok: Bool, _ opis: String, _ info: @autoclosure () -> Any = "") {
        print((ok ? "PASS " : "FAIL ") + opis + (ok ? "" : "   \(info())"))
        if !ok { bledy.append(opis) }
    }

    // ---------- --sprawdz ----------

    private static func menu(_ s: Stan) -> String {   // wyszarzone w nawiasach
        Pozycja.allCases.map { s.czynna($0) ? s.tytul($0) : "(\(s.tytul($0)))" }.joined(separator: " | ")
    }
    private static func podaj(_ s: inout Stan, _ z: Stan.Zdarzenie...) -> [Stan.Krok] { z.flatMap { s.przyjmij($0) } }

    static func sprawdz() -> Bool {
        Jezyk.teraz = { .pl }   // prawdziwego wyboru właściciela próba nie czyta
        jezyki(); Jezyk.teraz = { .pl }
        stany(); starty(); konce(); ponowne(); zawszeZgodne(); poczatki(); wiadomosci(); czlowiek(); prawdziweMenu(); rysunek()
        print("\nBŁĘDY:", bledy.isEmpty ? "brak" : bledy.joined(separator: "; "))
        return bledy.isEmpty
    }

    // Wszystko, co ikona umie napisać, w każdym języku. Po polsku sprawdzają to dalsze próby.
    private static func jezyki() {
        func wszystko() -> [String] {
            var s = Stan(), t: [String] = []
            func zapamietaj() { t += [s.opis] + Pozycja.allCases.map(s.tytul) }
            zapamietaj()
            _ = podaj(&s, .program(true)); zapamietaj()
            _ = podaj(&s, .proces(true), .mikrofon(true), .lacze(true)); zapamietaj()
            _ = podaj(&s, .mikrofon(false)); zapamietaj()
            _ = podaj(&s, .ponownie(czlowiek: true)); zapamietaj()
            _ = podaj(&s, .wylacz); zapamietaj()
            return t + [Stan.nieWstala, Stan.nieMaJej]
        }
        let polskie = wszystko()
        for (j, opisy, menu) in [(Jezyk.en, ["off", "waking up", "microphone on", "microphone muted", "restarting", "turning off"], ["Unmute microphone", "Settings…", "Restart", "Turn off Owlhands", "Open at login"]),
                                 (.es, ["apagada", "despertándose", "micrófono activado", "micrófono silenciado", "reiniciándose", "apagándose"], ["Activar micrófono", "Ajustes…", "Reiniciar", "Apagar Owlhands", "Abrir al iniciar sesión"])] {
            Jezyk.teraz = { j }
            let t = wszystko()
            sprawdz(stride(from: 0, to: 36, by: 6).map { t[$0] } == opisy.map { "Owlhands, " + $0 }, "\(j): stany", t)
            sprawdz(Array(t[19...23]) == menu, "\(j): menu", t[19...23])
            sprawdz(zip(polskie, t).allSatisfy { $0 != $1 }, "\(j): nic nie zostało po polsku", zip(polskie, t).filter { $0 == $1 })
        }

        // Prawdziwy plik, tylko w katalogu tymczasowym: menu ma nowy język przy najbliższym otwarciu, choć nic innego się nie zmieniło.
        let katalog = FileManager.default.temporaryDirectory.appendingPathComponent("jezyk-\(getpid())"), plik = katalog.appendingPathComponent("jezyk")
        try? FileManager.default.createDirectory(at: katalog, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: katalog) }
        setenv("SOWA_PAMIEC_PLIK", katalog.appendingPathComponent("pamiec.db").path, 1)
        setenv("OWLHANDS_JEZYKI_MACA", "de-DE es-MX en-US", 1)
        setenv("OWLHANDS_JEZYK", "pl", 1)   // to dziedziczy po Owlhands, która ją otworzyła
        Jezyk.teraz = Jezyk.wybierz
        let m = Menu { _, _ in }
        func otwarte() -> String { m.menuNeedsUpdate(m.menu); return m.menu.items.last!.title }
        sprawdz(otwarte() == "Abrir al iniciar sesión", "bez pliku: pierwszy znany język Maca", otwarte())
        for (tresc, napis) in [("en\n", "Open at login"), ("es\n", "Abrir al iniciar sesión"), ("pl\n", "Otwieraj przy logowaniu"), ("klingoński", "Abrir al iniciar sesión"), ("", "Abrir al iniciar sesión")] {
            try? tresc.write(to: plik, atomically: true, encoding: .utf8)
            sprawdz(otwarte() == napis, "otwierane menu zauważa plik „\(tresc.trimmingCharacters(in: .newlines))”", otwarte())
        }
        FileManager.default.createFile(atPath: katalog.appendingPathComponent("pamiec.db").path, contents: nil)
        sprawdz(otwarte() == "Otwieraj przy logowaniu", "zepsuty plik, ale pamięć już jest: zostaje polski", otwarte())
    }

    private static func stany() {
        var s = Stan()
        sprawdz(s.wyglad == .wylaczona && s.opis == "Owlhands, wyłączona", "wyłączona", (s.wyglad, s.opis))
        sprawdz(menu(s) == "(Wycisz mikrofon) | (Ustawienia…) | (Uruchom ponownie) | Włącz Owlhands | Otwieraj przy logowaniu", "wyłączoną można tylko włączyć", menu(s))
        _ = podaj(&s, .program(true))
        sprawdz(s.wyglad == .przymknieta && s.opis == "Owlhands, budzi się", "Owlhands.app już działa, a Owlhands jeszcze się nie odezwała: budzi się", (s.wyglad, s.opis))
        sprawdz(menu(s) == "(Wycisz mikrofon) | (Ustawienia…) | Uruchom ponownie | Wyłącz Owlhands | Otwieraj przy logowaniu", "taką da się wyłączyć i uruchomić ponownie", menu(s))
        _ = podaj(&s, .proces(true), .mikrofon(true), .lacze(true))
        sprawdz(s.wyglad == .czuwa && s.opis == "Owlhands, mikrofon włączony", "czuwa", (s.wyglad, s.opis))
        sprawdz(menu(s) == "Wycisz mikrofon | Ustawienia… | Uruchom ponownie | Wyłącz Owlhands | Otwieraj przy logowaniu", "gdy czuwa, działa całe menu", menu(s))
        _ = podaj(&s, .mikrofon(false))
        sprawdz(s.wyglad == .wyciszona && s.opis == "Owlhands, mikrofon wyciszony", "wyciszona", (s.wyglad, s.opis))
        sprawdz(menu(s) == "Włącz mikrofon | Ustawienia… | Uruchom ponownie | Wyłącz Owlhands | Otwieraj przy logowaniu", "wyciszonej da się włączyć mikrofon", menu(s))
        _ = podaj(&s, .lacze(false))
        sprawdz(s.wyglad == .przymknieta && menu(s).hasPrefix("(Włącz mikrofon) | (Ustawienia…)"), "zamilkła: menu pamięta mikrofon, ale go nie rusza", menu(s))
        _ = podaj(&s, .proces(false), .program(false))
        sprawdz(s.wyglad == .wylaczona && s.faza == .spokoj, "skończyła sama: wyłączona, bez okienek", s)
        var t = Stan()
        _ = podaj(&t, .proces(true), .mikrofon(true), .lacze(true))
        sprawdz(t.wyglad == .czuwa && menu(t).contains("| Wyłącz Owlhands |"), "uruchomiona z terminala też czuwa i da się ją wyłączyć", menu(t))
    }

    private static func starty() {
        var s = Stan()
        sprawdz(podaj(&s, .wlacz(czlowiek: true)) == [.czekaj(.start), .otworz] && s.wyglad == .przymknieta, "„Włącz” od razu przymyka oczy i otwiera Owlhands.app", s)
        sprawdz(menu(s) == "(Wycisz mikrofon) | (Ustawienia…) | (Uruchom ponownie) | Wyłącz Owlhands | Otwieraj przy logowaniu", "w trakcie startu można go tylko odwołać", menu(s))
        sprawdz(podaj(&s, .wlacz(czlowiek: true), .ponownie(czlowiek: true)).isEmpty, "drugie kliknięcie nie robi drugiego startu")
        sprawdz(podaj(&s, .program(true), .otwarta(blad: nil)).isEmpty && s.wyglad == .przymknieta, "otwarta Owlhands.app to jeszcze nie Owlhands")
        sprawdz(podaj(&s, .proces(true), .mikrofon(true), .lacze(true)) == [.czekaj(nil)] && s.wyglad == .czuwa, "oczy otwierają się, gdy Owlhands naprawdę wstanie", s)

        s = Stan(); _ = podaj(&s, .wlacz(czlowiek: true))
        sprawdz(podaj(&s, .otwarta(blad: Stan.nieMaJej)) == [.czekaj(nil), .komunikat("Nie można znaleźć aplikacji „Owlhands”.")] && s.wyglad == .wylaczona, "nie ma czego otworzyć: mówi o tym")
        _ = podaj(&s, .wlacz(czlowiek: true), .program(true), .otwarta(blad: nil))
        sprawdz(podaj(&s, .program(false)) == [.czekaj(nil), .komunikat("Nie udało się włączyć Owlhands.")], "zniknęła, zanim wstała: mówi o tym")
        _ = podaj(&s, .wlacz(czlowiek: true))
        sprawdz(podaj(&s, .otwarta(blad: nil)) == [.czekaj(nil), .komunikat("Nie udało się włączyć Owlhands.")], "także wtedy, gdy nikt nie zdążył jej zobaczyć")
        _ = podaj(&s, .wlacz(czlowiek: true), .program(true), .otwarta(blad: nil), .odezwalaSie)
        sprawdz(podaj(&s, .program(false)) == [.czekaj(nil)], "Owlhands.app sama powiedziała, co się stało: ikona nie powtarza")
        _ = podaj(&s, .wlacz(czlowiek: false))
        sprawdz(podaj(&s, .otwarta(blad: Stan.nieWstala)) == [.czekaj(nil)], "przy logowaniu nieudany start nie pokazuje okienka")
        _ = podaj(&s, .wlacz(czlowiek: true), .program(true), .otwarta(blad: nil))
        sprawdz(podaj(&s, .minelo).isEmpty && s.wyglad == .przymknieta && s.czynna(.ponownie), "długo się nie odzywa, na przykład czeka na zgodę: bez okienka, menu wraca", menu(s))
    }

    private static func konce() {
        var s = Stan(); _ = podaj(&s, .program(true), .proces(true), .mikrofon(true), .lacze(true))
        sprawdz(podaj(&s, .wylacz) == [.czekaj(.koniec), .popros(.program)] && s.opis == "Owlhands, wyłącza się" && s.wyglad == .przymknieta, "„Wyłącz” prosi Owlhands.app, a ona porządnie kończy resztę", s)
        sprawdz(menu(s) == "(Wycisz mikrofon) | (Ustawienia…) | (Uruchom ponownie) | (Wyłącz Owlhands) | Otwieraj przy logowaniu", "w trakcie wyłączania nie ma czego klikać", menu(s))
        sprawdz(podaj(&s, .wylacz, .wlacz(czlowiek: true), .ponownie(czlowiek: true), .lacze(false)).isEmpty, "kolejne kliknięcia niczego nie dokładają")
        sprawdz(podaj(&s, .proces(false)).isEmpty && podaj(&s, .program(false)) == [.czekaj(nil)] && s.wyglad == .wylaczona, "wyłączona dopiero, gdy skończy się wszystko", s)

        s = Stan(); _ = podaj(&s, .program(true), .proces(true), .lacze(true), .wylacz)
        sprawdz(podaj(&s, .minelo) == [.czekaj(.przymus), .zmus(.program)], "nie chce się skończyć: po 15 s przymus")
        sprawdz(podaj(&s, .program(false)) == [.czekaj(.koniec), .popros(.proces)], "przymuszony program zostawił Pythona: prosimy go osobno")
        sprawdz(podaj(&s, .minelo) == [.czekaj(.przymus), .zmus(.proces)] && podaj(&s, .lacze(false), .proces(false)) == [.czekaj(nil)] && s.wyglad == .wylaczona, "a gdy trzeba, też z przymusem", s)
        _ = podaj(&s, .program(true), .wylacz, .minelo)
        sprawdz(podaj(&s, .minelo).isEmpty && s.faza == .spokoj && s.wyglad == .przymknieta, "nawet przymus nie pomógł: ikona pokazuje prawdę i niczego nie udaje", s)

        s = Stan(); _ = podaj(&s, .proces(true), .mikrofon(false), .lacze(true))
        sprawdz(podaj(&s, .wylacz) == [.czekaj(.koniec), .popros(.proces)], "uruchomioną z terminala prosi wiadomością")
        sprawdz(podaj(&s, .lacze(false)).isEmpty && s.wyglad == .przymknieta && podaj(&s, .proces(false)) == [.czekaj(nil)], "i czeka, aż jej proces naprawdę się skończy", s)

        s = Stan(); _ = podaj(&s, .wlacz(czlowiek: true))
        sprawdz(podaj(&s, .wylacz) == [.czekaj(.koniec)] && s.opis == "Owlhands, wyłącza się", "odwołany start czeka, aż system otworzy Owlhands.app")
        sprawdz(podaj(&s, .program(true)) == [.czekaj(.koniec), .popros(.program)] && podaj(&s, .otwarta(blad: nil)).isEmpty && podaj(&s, .program(false)) == [.czekaj(nil)], "i wtedy ją zamyka", s)
    }

    private static func ponowne() {
        var s = Stan()
        sprawdz(podaj(&s, .ponownie(czlowiek: true)).isEmpty, "wyłączonej nie da się uruchomić ponownie")
        _ = podaj(&s, .program(true), .proces(true), .mikrofon(true), .lacze(true))
        sprawdz(podaj(&s, .ponownie(czlowiek: true)) == [.czekaj(.koniec), .popros(.program)] && s.opis == "Owlhands, uruchamia się ponownie", "„Uruchom ponownie” najpierw wyłącza", s)
        sprawdz(podaj(&s, .ponownie(czlowiek: true), .ponownie(czlowiek: true), .lacze(false), .proces(false)).isEmpty && s.wyglad == .przymknieta, "czeka na prawdziwy koniec, a kolejne kliknięcia niczego nie dokładają", s)
        sprawdz(podaj(&s, .program(false)) == [.czekaj(.start), .otworz] && s.faza == .wstaje, "i dopiero wtedy włącza, dokładnie raz", s)
        sprawdz(podaj(&s, .program(true), .otwarta(blad: nil), .proces(true), .mikrofon(true), .lacze(true)) == [.czekaj(nil)] && s.wyglad == .czuwa, "po powrocie czuwa", s)
        _ = podaj(&s, .ponownie(czlowiek: true))
        sprawdz(menu(s) == "(Wycisz mikrofon) | (Ustawienia…) | (Uruchom ponownie) | Wyłącz Owlhands | Otwieraj przy logowaniu", "w trakcie można się rozmyślić", menu(s))
        sprawdz(podaj(&s, .wylacz).isEmpty && podaj(&s, .lacze(false), .proces(false), .program(false)) == [.czekaj(nil)] && s.wyglad == .wylaczona, "wtedy tylko się wyłącza i już nie wraca", s)
        s = Stan(); _ = podaj(&s, .proces(true), .mikrofon(true), .lacze(true), .ponownie(czlowiek: true))
        sprawdz(podaj(&s, .lacze(false)).isEmpty && podaj(&s, .proces(false)) == [.czekaj(.start), .otworz], "uruchomiona z terminala wraca już z Owlhands.app, ale dopiero po końcu tamtego procesu", s)
        s = Stan(); _ = podaj(&s, .wlacz(czlowiek: true), .minelo)
        sprawdz(podaj(&s, .wlacz(czlowiek: true)).isEmpty && s.wyglad == .przymknieta, "dopóki system nie odpowie na jedno otwarcie, drugiego nie ma", s)
    }

    // Losowe nowiny i kliknięcia w dowolnej kolejności: tych zasad nie wolno złamać żadnym.
    private static func zawszeZgodne() {
        var ziarno: UInt64 = 20261225, zle: [String: Int] = [:], starty = 0, okienka = 0
        func los(_ n: UInt64) -> UInt64 { ziarno ^= ziarno << 13; ziarno ^= ziarno >> 7; ziarno ^= ziarno << 17; return ziarno % n }
        for _ in 0..<4000 {
            var s = Stan(), (program, proces, lacze, otwierana, czlowiek) = (false, false, false, false, false), zegar: Stan.Czas?
            for _ in 0..<60 {
                let z: Stan.Zdarzenie, t = los(2) == 0
                switch los(11) {
                case 0: z = .program(t); program = t
                case 1: z = .proces(t); proces = t
                case 2: z = .lacze(t); lacze = t
                case 3: z = .mikrofon(t)
                case 4: guard otwierana else { continue }; z = .otwarta(blad: t ? nil : Stan.nieWstala); otwierana = false
                case 5, 6: z = .wlacz(czlowiek: t); if !s.jest, s.faza == .spokoj { czlowiek = t }
                case 7: z = .wylacz
                case 8: z = .ponownie(czlowiek: t); if s.jest, s.faza == .spokoj { czlowiek = t }
                case 9: guard zegar != nil else { continue }; z = .minelo; zegar = nil
                default: z = .odezwalaSie
                }
                let przedtem = s.faza
                for k in s.przyjmij(z) {
                    switch k {
                    case .czekaj(let c): zegar = c
                    case .otworz: starty += 1
                        if program || proces || lacze { zle["start obok żywej Owlhands", default: 0] += 1 }
                        if otwierana { zle["druga prośba o otwarcie, zanim system odpowiedział na pierwszą", default: 0] += 1 }
                        otwierana = true
                    case .komunikat: okienka += 1; if !czlowiek { zle["okienko bez kliknięcia człowieka", default: 0] += 1 }
                    case .popros(let kto), .zmus(let kto): if kto == .program ? !program : program || !(proces || lacze) { zle["prosi nie tego, kto działa", default: 0] += 1 }
                    }
                }
                if case (.minelo, .konczy, .spokoj) = (z, przedtem, s.faza) { otwierana = false }   // ktoś wyłączał, a system nie odpowiada: można próbować od nowa
                if s.faza != .spokoj, zegar == nil { zle["krok bez limitu czasu", default: 0] += 1 }
                if (program || proces || lacze) && s.wyglad == .wylaczona { zle["żywa wygląda na wyłączoną", default: 0] += 1 }
                if (s.wyglad == .czuwa || s.wyglad == .wyciszona) && !lacze { zle["oczy otwarte bez połączenia", default: 0] += 1 }
                if s.czynna(.mikrofon) != (s.wyglad == .czuwa || s.wyglad == .wyciszona) { zle["mikrofon do kliknięcia, gdy Owlhands nie słucha poleceń", default: 0] += 1 }
                if s.tytul(.zasilanie) != (s.wyglad == .wylaczona ? "Włącz Owlhands" : "Wyłącz Owlhands") { zle["zły napis przy włączaniu", default: 0] += 1 }
            }
        }
        sprawdz(zle.isEmpty && starty > 1000 && okienka > 100, "240 tys. losowych zdarzeń: nigdy drugi start obok żywej Owlhands ani okienko samo z siebie", (zle, starty, okienka))
    }

    private static func poczatki() {
        let p = Stan.poczatek
        sprawdz(p(true, false, false) == .ikona(zSowa: false) && p(true, false, true) == .nic, "otwarta przez Owlhands pokazuje ikonę, chyba że ktoś ją wyciągnął z paska")
        sprawdz(p(false, false, true) == .ikona(zSowa: false) && p(false, false, false) == .ikona(zSowa: false), "otwarta ręcznie zawsze pokazuje ikonę i niczego nie włącza")
        sprawdz(p(false, true, false) == .ikona(zSowa: true) && p(false, true, true) == .samaSowa, "przy logowaniu włącza też Owlhands, a wyciągnięta ikona nie wraca")
    }

    private static func wiadomosci() {
        func m(_ t: String) -> Bool? { Stan.mikrofon(z: Data(t.utf8)) }
        sprawdz(m(#"{"t":"stan","mikrofon":true,"pid":123}"#) == true && m(#"{"t":"stan","mikrofon":false,"pid":123}"#) == false, "rozumie stan od Owlhands")
        sprawdz(m(#"{"mikrofon":true,"nowe":[1],"t":"stan"}"#) == true, "nowe pola jej nie przeszkadzają")
        let zle = ["", "{", "[]", "null", #"{"t":"inne","mikrofon":true}"#, #"{"t":"stan"}"#, #"{"t":"stan","mikrofon":"tak"}"#, #"{"mikrofon":true}"#, "\u{0}\u{1}"]
        sprawdz(zle.allSatisfy { m($0) == nil }, "obca albo uszkodzona linia niczego nie zmienia", zle.filter { m($0) != nil })
    }

    private static func czlowiek() {
        let teraz = ProcessInfo.processInfo.systemUptime
        func e(_ typ: CGEventType, pid: Int64, sprzed: TimeInterval) -> NSEvent? {
            let c = typ == .keyDown ? CGEvent(keyboardEventSource: nil, virtualKey: 36, keyDown: true) : CGEvent(mouseEventSource: nil, mouseType: typ, mouseCursorPosition: .zero, mouseButton: .left)
            c?.setIntegerValueField(.eventSourceUnixProcessID, value: pid)
            c?.timestamp = CGEventTimestamp((teraz - sprzed) * 1e9)
            return c.flatMap(NSEvent.init(cgEvent:))
        }
        func tak(_ z: NSEvent?) -> Bool { Menu.czlowiek(z, od: teraz - 1, teraz: teraz) }
        sprawdz(tak(e(.leftMouseUp, pid: 0, sprzed: 0.1)) && tak(e(.keyDown, pid: 0, sprzed: 0.1)), "mysz i klawisz człowieka", (e(.leftMouseUp, pid: 0, sprzed: 0.1)?.timestamp ?? -1, teraz))
        sprawdz(!tak(e(.leftMouseUp, pid: 4321, sprzed: 0.1)) && !tak(e(.keyDown, pid: 4321, sprzed: 0.1)), "kliknięcie i klawisz zrobione przez program nie liczą się jako człowiek")
        sprawdz(!tak(NSEvent.mouseEvent(with: .leftMouseUp, location: .zero, modifierFlags: [], timestamp: teraz, windowNumber: 0, context: nil, eventNumber: 0, clickCount: 1, pressure: 0)), "odtworzone zdarzenie też nie")
        sprawdz(!tak(nil) && !tak(e(.leftMouseUp, pid: 0, sprzed: 1.5)), "naciśnięcie przez Dostępność zastaje stare zdarzenie i nie korzysta z niego")
        sprawdz(!tak(e(.mouseMoved, pid: 0, sprzed: 0.1)), "sam ruch myszy człowieka niczego nie potwierdza")
        sprawdz(!Menu.czlowiek(e(.leftMouseUp, pid: 0, sprzed: 0.1), od: .infinity, teraz: teraz), "bez otwartego menu nic się nie liczy")
    }

    private static func prawdziweMenu() {
        let m = Menu { _, _ in }
        var s = Stan()
        m.pokaz(s)
        let tytuly = { m.menu.items.map { $0.isSeparatorItem ? "---" : $0.title } }
        sprawdz(tytuly() == ["Wycisz mikrofon", "Ustawienia…", "---", "Uruchom ponownie", "Włącz Owlhands", "---", "Otwieraj przy logowaniu"], "układ menu", tytuly())
        sprawdz(m.menu.items.map(\.isEnabled) == [false, false, false, false, true, false, true], "wyszarzone są te, które teraz nic by nie zrobiły", m.menu.items.map(\.isEnabled))
        sprawdz(m.menu.items.allSatisfy { $0.image == nil && $0.keyEquivalent.isEmpty && ($0.isSeparatorItem || $0.action != nil && $0.target != nil) }, "bez obrazków i skrótów, każda pozycja coś robi")
        _ = podaj(&s, .proces(true), .mikrofon(false), .lacze(true))
        m.pokaz(s)
        sprawdz(tytuly() == ["Włącz mikrofon", "Ustawienia…", "---", "Uruchom ponownie", "Wyłącz Owlhands", "---", "Otwieraj przy logowaniu"] && m.menu.items.filter { !$0.isSeparatorItem }.allSatisfy(\.isEnabled),
                "te same pozycje, inne napisy", tytuly())
    }

    // ---------- rysunek ----------

    // Alfa kolejnych pikseli, wierszami od góry.
    private static func piksele(_ u: CGFloat, skala n: Int) -> [[UInt8]] {
        let w = Int(Oczy.pole.width) * n, h = Int(Oczy.pole.height) * n
        var d = [UInt8](repeating: 0, count: w * h * 4)
        let c = CGContext(data: &d, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        c.translateBy(x: 0, y: CGFloat(h)); c.scaleBy(x: CGFloat(n), y: -CGFloat(n))
        Oczy.narysuj(w: c, powieka: u)
        c.flush()
        return (0..<h).map { y in (0..<w).map { d[(y * w + $0) * 4 + 3] } }
    }

    private static func rysunek() {
        let o = Oczy.obraz(powieka: 0)
        sprawdz(o.isTemplate && o.size.height <= 18 && o.size.width == 21, "obraz szablonowy, najwyżej 18 punktów", o.size)
        for n in [1, 2] {
            let klatki = stride(from: 0, through: 1, by: 0.125).map { piksele($0, skala: n) }
            sprawdz(klatki.allSatisfy { k in k.allSatisfy { w in zip(w, w.reversed()).allSatisfy { abs(Int($0) - Int($1)) <= 2 } } }, "\(n)x: lewa strona jest odbiciem prawej w każdej klatce")
            let (patrzy, pol, spi) = (klatki[0], klatki[4], klatki[8])
            func a(_ k: [[UInt8]], _ x: Double, _ y: Double) -> Int { Int(k[Int(y * Double(n))][Int(x * Double(n))]) }
            sprawdz(a(patrzy, 15.5, 9.5) == 0 && a(patrzy, 5.5, 9.5) == 0, "\(n)x: źrenice są przezroczyste", (a(patrzy, 15.5, 9.5), a(patrzy, 5.5, 9.5)))
            sprawdz([(12.5, 9.5), (18.5, 9.5), (15.5, 6.5), (15.5, 12.5)].allSatisfy { a(patrzy, $0.0, $0.1) == 255 }, "\(n)x: źrenica ma ostry brzeg z każdej strony", [(12.5, 9.5), (18.5, 9.5), (15.5, 6.5), (15.5, 12.5)].map { a(patrzy, $0.0, $0.1) })
            sprawdz(a(pol, 15.5, 8.5) < 60 && a(pol, 12.5, 9.5) == 255, "\(n)x: powieka w połowie oka kończy się równo z pikselem", (a(pol, 15.5, 8.5), a(pol, 12.5, 9.5)))
            sprawdz(a(spi, 15.5, 9.5) < 60 && a(spi, 15.5, 13.2) > 150, "\(n)x: śpiącej zostaje rąbek przy dolnej powiece", (a(spi, 15.5, 9.5), a(spi, 15.5, 13.2)))
            sprawdz((0..<Int(18 * n)).allSatisfy { patrzy[$0].count == 21 * n } && patrzy[0].allSatisfy { $0 == 0 } && patrzy[18 * n - 1].allSatisfy { $0 == 0 }, "\(n)x: rysunek nie dotyka brzegu obrazka")
        }
    }

    // ---------- --obraz ----------

    // Kawałek paska: ikona Sowy między sąsiadami. To prawdziwe przyciski systemu narysowane poza ekranem, więc kolor i przygaszenie nie są udawane.
    private static func pasek(_ w: Stan.Wyglad, ciemny: Bool, skala: Int) -> CGImage? {
        let caly = NSView(frame: NSRect(x: 0, y: 0, width: 132, height: 24))
        caly.appearance = NSAppearance(named: ciemny ? .darkAqua : .aqua)
        for (x, szer, obraz) in [(0, 33, Oczy.obraz(powieka: w.powieka))] + [(33, 38, "battery.75percent"), (71, 28, "wifi"), (99, 28, "switch.2")].map({ ($0, $1, NSImage(systemSymbolName: $2, accessibilityDescription: nil)!) }) {
            let b = NSStatusBarButton(frame: NSRect(x: x, y: 0, width: szer, height: 24))
            (b.image, b.imagePosition, b.appearsDisabled) = (obraz, .imageOnly, x == 0 && w == .wylaczona)
            caly.addSubview(b)
        }
        guard let r = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 132 * skala, pixelsHigh: 24 * skala, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                       colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0) else { return nil }
        r.size = caly.bounds.size
        caly.cacheDisplay(in: caly.bounds, to: r)
        return r.cgImage
    }

    static func obraz(w katalog: URL) -> Bool {
        NSApplication.shared.setActivationPolicy(.prohibited)
        let kolumna = 330, pas = 410, szer = 40 + 4 * kolumna, wys = 2 * pas + 2 * 190
        guard let c = CGContext(data: nil, width: szer, height: wys, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return false }
        c.translateBy(x: 0, y: CGFloat(wys)); c.scaleBy(x: 1, y: -1)
        NSGraphicsContext.current = NSGraphicsContext(cgContext: c, flipped: true)
        func napis(_ t: String, _ x: Int, _ y: Int, _ kolor: NSColor) { t.draw(at: NSPoint(x: x, y: y), withAttributes: [.font: NSFont.systemFont(ofSize: 17), .foregroundColor: kolor]) }
        func wklej(_ o: CGImage?, _ x: Int, _ y: Int) {
            guard let o else { return }
            c.saveGState()
            c.translateBy(x: CGFloat(x), y: CGFloat(y + o.height)); c.scaleBy(x: 1, y: -1)
            c.draw(o, in: CGRect(x: 0, y: 0, width: o.width, height: o.height))
            c.restoreGState()
        }
        func duza(_ u: CGFloat, _ x: Int, _ y: Int, _ razy: CGFloat, _ ciemny: Bool, blada: Bool = false) {
            c.saveGState()
            c.translateBy(x: CGFloat(x), y: CGFloat(y)); c.scaleBy(x: razy, y: razy)
            c.setAlpha(blada ? 0.25 : 0.85); c.beginTransparencyLayer(auxiliaryInfo: nil)
            Oczy.narysuj(w: c, powieka: u)
            if ciemny { c.setBlendMode(.sourceIn); c.setFillColor(gray: 1, alpha: 1); c.fill([CGRect(origin: .zero, size: Oczy.pole)]) }
            c.endTransparencyLayer(); c.restoreGState()
        }
        let nazwy: [Stan.Wyglad: String] = [.czuwa: "czuwa", .wyciszona: "wyciszona", .przymknieta: "budzi się albo kończy", .wylaczona: "wyłączona"]
        for ciemny in [false, true] {
            let y = ciemny ? pas : 0, tusz: NSColor = ciemny ? .init(white: 1, alpha: 0.6) : .init(white: 0, alpha: 0.55)
            c.setFillColor(gray: ciemny ? 0.13 : 0.93, alpha: 1); c.fill([CGRect(x: 0, y: y, width: szer, height: pas)])
            for (i, w) in Stan.Wyglad.allCases.enumerated() {
                let x = 40 + i * kolumna
                napis(nazwy[w]!, x, y + 18, tusz)
                duza(w.powieka, x, y + 48, 12, ciemny, blada: w == .wylaczona)
                napis("2x", x, y + 300, tusz); wklej(pasek(w, ciemny: ciemny, skala: 2), x + 30, y + 287)
                napis("1x", x, y + 354, tusz); wklej(pasek(w, ciemny: ciemny, skala: 1), x + 30, y + 353)
            }
        }
        for ciemny in [false, true] {
            let y = 2 * pas + (ciemny ? 190 : 0), tusz: NSColor = ciemny ? .init(white: 1, alpha: 0.6) : .init(white: 0, alpha: 0.55), ile = 9
            c.setFillColor(gray: ciemny ? 0.13 : 0.93, alpha: 1); c.fill([CGRect(x: 0, y: y, width: szer, height: 190)])
            for i in 0..<ile {
                let t = Double(i) / Double(ile - 1), x = 40 + i * 146
                duza(Oczy.wDrodze(od: 1, do: 0, t), x, y + 24, 5.4, ciemny)
                napis("\(Int((t * Oczy.mrugniecie * 1000).rounded())) ms", x, y + 144, tusz)
            }
        }
        guard let o = c.makeImage(), let png = NSBitmapImageRep(cgImage: o).representation(using: .png, properties: [:]) else { return false }
        try? FileManager.default.createDirectory(at: katalog, withIntermediateDirectories: true)
        let plik = katalog.appendingPathComponent("stany-ikony.png")
        guard (try? png.write(to: plik)) != nil else { return false }
        print(plik.path)
        return true
    }

    // ---------- --proba ----------

    // --id PROGRAM --gniazdo PLIK --sowa APLIKACJA [--czasy start,koniec,przymus] [--argument DLA_SOWY]
    // Na wejściu nazwa pozycji (klika człowiek) albo „program NAZWA” (klika agent), na wyjściu JSON po każdej zmianie. Koniec wejścia kończy program.
    static func proba() -> Never {
        func opcja(_ n: String) -> String? { argumenty.firstIndex(of: n).flatMap { $0 + 1 < argumenty.count ? argumenty[$0 + 1] : nil } }
        func powiedz(_ w: [String: Any]) {
            guard var d = try? JSONSerialization.data(withJSONObject: w, options: [.sortedKeys, .withoutEscapingSlashes]) else { return }
            d.append(10)
            FileHandle.standardOutput.write(d)
        }
        // Zwykła ikona tego trybu nie ma. Sowa pozwala jej włączyć mikrofon, a tutaj „człowiekiem” byłby każdy program, który coś wpisze na wejściu.
        guard Bundle.main.bundleIdentifier != "local.sowa.pasek" else { print("--proba działa tylko w kopii zbudowanej z innym PASEK_ID"); exit(2) }
        guard let id = opcja("--id"), id != idSowy, let gniazdo = opcja("--gniazdo"), gniazdo != gniazdoSowy else { print("--proba nie dotyka prawdziwej Owlhands: podaj --id i --gniazdo"); exit(2) }
        guard jedyna(gniazdo: gniazdo) else { powiedz(["druga": true]); exit(0) }
        let c = (opcja("--czasy") ?? "").split(separator: ",").compactMap { Double($0) }
        let s = Sterowanie(id: id, gniazdo: gniazdo, gdzie: { opcja("--sowa").map { URL(fileURLWithPath: $0) }.flatMap { FileManager.default.fileExists(atPath: $0.path) ? $0 : nil } },
                           czasy: c.count == 3 ? .init(start: c[0], koniec: c[1], przymus: c[2]) : .init(), argumenty: [opcja("--argument")].compactMap { $0 })
        var ostatnie = ""
        s.poZmianie = { s in
            let nowe = "\(s.wyglad.rawValue) \(s.opis) \(menu(s))"
            if nowe != ostatnie { ostatnie = nowe; powiedz(["wyglad": s.wyglad.rawValue, "opis": s.opis, "menu": menu(s), "kiedy": ProcessInfo.processInfo.systemUptime]) }
        }
        s.komunikat = { powiedz(["komunikat": $0]) }
        s.start()
        let wejscie = DispatchSource.makeReadSource(fileDescriptor: 0, queue: .main)
        var reszta = Data()
        wejscie.setEventHandler {
            var b = [UInt8](repeating: 0, count: 1024)
            let n = read(0, &b, b.count)
            guard n > 0 else { exit(0) }
            reszta.append(contentsOf: b[..<n])
            while let k = reszta.firstIndex(of: 10) {
                let slowa = String(decoding: reszta[..<k], as: UTF8.self).split(separator: " ").map(String.init)
                reszta = Data(reszta[(k + 1)...])
                MainActor.assumeIsolated {
                    if slowa == ["logowanie"] { s.podaj(.wlacz(czlowiek: false)) }
                    else if let p = slowa.last.flatMap(Pozycja.init(rawValue:)) { s.kliknij(p, czlowiek: slowa.first != "program") }
                }
            }
        }
        wejscie.resume()
        withExtendedLifetime(wejscie) { RunLoop.main.run() }
        exit(0)
    }
}
