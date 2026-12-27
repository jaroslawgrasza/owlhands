// Wykonuje to, co postanowi Stan: otwiera i zamyka Sowa.app, pilnuje jej procesu i gniazda, mierzy czas. Ikony tu nie ma,
// więc te same włączenia i wyłączenia sprawdza t_ikona.py na atrapie.
import AppKit

@MainActor final class Sterowanie {
    struct Czasy { var start = 20.0, koniec = 15.0, przymus = 5.0 }   // Sowa.app daje Pythonowi 12 s na sprzątanie, więc ikona czeka dłużej

    private(set) var stan = Stan()
    var poZmianie: (Stan) -> Void = { _ in }, komunikat: (String) -> Void = { _ in }

    private let id: String, lacze: Lacze, gdzie: () -> URL?, czasy: Czasy, argumenty: [String]
    private var obserwacja: NSKeyValueObservation?, aktywna: NSObjectProtocol?, zegar: Timer?
    private var otwarty: NSRunningApplication? {                      // lista programów w systemie spóźnia się o chwilę, a ten, który sami otworzyliśmy, znamy od razu
        willSet { koniecOtwartego?.invalidate() }                      // najpierw odpiąć, potem wypuścić: zwolniony razem z obserwatorem wywraca ikonę
        didSet { koniecOtwartego = otwarty?.observe(\.isTerminated) { [weak self] _, _ in DispatchQueue.main.async { self?.sprawdzProgram() } } }
    }
    private var koniecOtwartego: NSKeyValueObservation?, dzialal = false
    private var pid: pid_t = 0, proces: DispatchSourceProcess?

    init(id: String, gniazdo: String, gdzie: @escaping () -> URL?, czasy: Czasy = Czasy(), argumenty: [String] = []) {
        (self.id, self.gdzie, self.czasy, self.argumenty) = (id, gdzie, czasy, argumenty)
        lacze = Lacze(gniazdo: gniazdo)
    }

    func start() {
        // Zmiana listy, a nie powiadomienie o starcie: o programach bez ikony w Docku (LSUIElement) system nie zawiadamia.
        obserwacja = NSWorkspace.shared.observe(\.runningApplications) { [weak self] _, _ in DispatchQueue.main.async { self?.sprawdzProgram() } }
        aktywna = NSWorkspace.shared.notificationCenter.addObserver(forName: NSWorkspace.didActivateApplicationNotification, object: nil, queue: .main) { [weak self] n in
            let kto = (n.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication)?.bundleIdentifier
            MainActor.assumeIsolated { if let self, kto == self.id { self.podaj(.odezwalaSie) } }
        }
        lacze.naLinie = { [weak self] linia in MainActor.assumeIsolated { self?.odSowy(linia) } }
        lacze.naKoniec = { [weak self] in MainActor.assumeIsolated { self?.podaj(.lacze(false)) } }
        sprawdzProgram()
        lacze.start()
        poZmianie(stan)
    }

    // czlowiek: kliknął człowiek, a nie program. Wyciszyć może każdy, włączyć mikrofon tylko on.
    func kliknij(_ p: Pozycja, czlowiek: Bool) {
        guard stan.czynna(p) else { return }
        switch p {
        case .mikrofon: if stan.mikrofon || czlowiek { lacze.wyslij(["t": "mikrofon", "wlacz": !stan.mikrofon]) }
        case .ustawienia: lacze.wyslij(["t": "ustawienia"])
        case .ponownie:
            if gdzie() != nil { podaj(.ponownie(czlowiek: czlowiek)) } else if czlowiek { komunikat(Stan.nieMaJej) }   // nie zamykamy tej, której nie umiemy otworzyć
        case .zasilanie: podaj(stan.jest ? .wylacz : .wlacz(czlowiek: czlowiek))
        case .logowanie: break
        }
    }

    func podaj(_ zdarzenia: Stan.Zdarzenie...) {
        let kroki = zdarzenia.flatMap { stan.przyjmij($0) }
        poZmianie(stan)                                                // najpierw oczy: na kliknięcie odpowiadają od razu
        kroki.forEach(wykonaj)
    }

    private func wykonaj(_ k: Stan.Krok) {
        switch k {
        case .czekaj(let na):
            zegar?.invalidate()
            zegar = na.map { na in
                let ile = switch na { case .start: czasy.start; case .koniec: czasy.koniec; case .przymus: czasy.przymus }
                let z = Timer(timeInterval: ile, repeats: false) { [weak self] _ in MainActor.assumeIsolated { self?.podaj(.minelo) } }
                RunLoop.main.add(z, forMode: .common)
                return z
            }
        case .otworz: otworz()
        case .popros(.program): for p in programy where !p.terminate() { sygnal(SIGTERM, do: p.processIdentifier) }
        case .zmus(.program): programy.forEach { $0.forceTerminate() }
        case .popros(.proces): lacze.jest ? lacze.wyslij(["t": "wylacz"]) : sygnal(SIGTERM, do: pid)
        case .zmus(.proces): sygnal(SIGKILL, do: pid)
        case .komunikat(let t): komunikat(t)
        }
    }

    private func sygnal(_ numer: Int32, do p: pid_t) { if p > 1 { kill(p, numer) } }   // 0 i -1 to grupa i wszyscy

    // ---------- program ----------

    private var programy: [NSRunningApplication] {
        let znane = NSRunningApplication.runningApplications(withBundleIdentifier: id)
        return (znane + [otwarty].compactMap { $0 }.filter { !znane.contains($0) }).filter { !$0.isTerminated }
    }

    private func sprawdzProgram() {
        if otwarty?.isTerminated == true { otwarty = nil }
        let dziala = !programy.isEmpty
        guard dziala != dzialal else { return }
        dzialal = dziala
        podaj(.program(dziala))
        if dziala { lacze.szukaj() }
    }

    private func otworz() {
        guard let url = gdzie() else { podaj(.otwarta(blad: Stan.nieMaJej)); return }
        guard programy.isEmpty else { otwarta(nil, nil); return }     // ktoś ją właśnie otworzył, a druga prośba to dla niej pytanie „Zamknąć Sowę?”
        let k = NSWorkspace.OpenConfiguration()
        (k.activates, k.addsToRecentItems, k.promptsUserIfNeeded, k.arguments) = (false, false, false, argumenty)
        NSWorkspace.shared.openApplication(at: url, configuration: k) { [weak self] p, blad in
            DispatchQueue.main.async { self?.otwarta(p, blad) }
        }
    }

    private func otwarta(_ p: NSRunningApplication?, _ blad: Error?) {
        if let p { otwarty = p }
        sprawdzProgram()
        podaj(.otwarta(blad: blad == nil ? nil : Stan.nieWstala))
    }

    // ---------- Sowa ----------

    private func odSowy(_ linia: Data) {
        guard let mikrofon = Stan.mikrofon(z: linia) else { return }
        if lacze.pid > 1, lacze.pid != pid { pilnujProcesu(lacze.pid) }
        podaj(.proces(pid > 1), .mikrofon(mikrofon), .lacze(true))
    }

    // Gniazdo gaśnie, zanim Python po sobie posprząta. Ponowne uruchomienie musi doczekać prawdziwego końca, bo dwie Sowy biłyby się o mikrofon.
    private func pilnujProcesu(_ p: pid_t) {
        proces?.cancel()
        let s = DispatchSource.makeProcessSource(identifier: p, eventMask: .exit, queue: .main)
        s.setEventHandler { [weak self] in
            MainActor.assumeIsolated {
                guard let self, self.pid == p else { return }
                self.proces?.cancel()
                (self.pid, self.proces) = (0, nil)
                self.podaj(.proces(false))
            }
        }
        (pid, proces) = (p, s)
        s.resume()
    }
}
