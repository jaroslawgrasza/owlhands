// Okna nowego notcha. Jedno rysuje i przepuszcza kliknięcia, drugie niczego nie rysuje i leży tylko tam, gdzie da się coś kliknąć.
// Zegar chodzi wyłącznie wtedy, gdy coś się rusza: Sowa, która wisi w notchu cały dzień, nie może nic kosztować.

import AppKit

enum Guzik: String, CaseIterable { case mikrofon, kamera, rozmowa } // w tej kolejności leżą na lewym skrzydle

final class Panel: NSPanel {
    override var canBecomeKey: Bool { false }
    override var canBecomeMain: Bool { false }

    convenience init(ramka: CGRect, poziom: Int) {
        self.init(contentRect: ramka, styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: true)
        isOpaque = false
        backgroundColor = .clear
        hasShadow = false
        animationBehavior = .none
        hidesOnDeactivate = false
        ignoresMouseEvents = true
        level = NSWindow.Level(rawValue: poziom)
        collectionBehavior = [.canJoinAllSpaces, .stationary, .fullScreenAuxiliary, .ignoresCycle]
        title = "Owlhands"
    }

    // Układ współrzędnych Sowy obejmuje także pasek menu.
    override func constrainFrameRect(_ frameRect: NSRect, to screen: NSScreen?) -> NSRect { frameRect }
}

enum Kursor {
    static var stoi: CGPoint? = nil // próba podstawia własne miejsce, żeby nie zabierać myszy użytkownikowi
    static var gdzie: CGPoint { stoi ?? NSEvent.mouseLocation }
}

extension NSScreen {
    var numer: CGDirectDisplayID { deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? CGDirectDisplayID ?? 0 }
}

// Cień rzuca karta graficzna: na procesorze kosztowałby tyle co cała reszta klatki.
final class Podloga: NSView {
    let dziupla: Dziupla, notch = WidokNotcha()
    private let cien = CALayer()
    override var isFlipped: Bool { true }

    init(_ dziupla: Dziupla, rozmiar: CGSize) {
        self.dziupla = dziupla
        super.init(frame: CGRect(origin: .zero, size: rozmiar))
        wantsLayer = true
        cien.actions = Dictionary(uniqueKeysWithValues: ["shadowPath", "shadowOpacity", "shadowRadius", "shadowOffset", "position", "bounds"].map { ($0, NSNull()) })
        cien.shadowColor = CGColor(gray: 0, alpha: 1)
        layer?.addSublayer(cien)
        notch.dziupla = dziupla
        notch.frame = bounds; notch.autoresizingMask = [.width, .height]
        notch.wantsLayer = true
        addSubview(notch)
    }
    required init?(coder: NSCoder) { nil }

    func odswiez() {
        let o = Double(dziupla.otwarcie)
        cien.position = CGPoint(x: bounds.midX, y: 0)
        cien.shadowPath = Ksztalt.obrys(dziupla.W.x, dziupla.plyn, dziupla.rog)
        cien.shadowOpacity = Float((0.10 + 0.30 * o) * Double(ogr(dziupla.widac.x)))
        cien.shadowRadius = 2 + 11 * o
        cien.shadowOffset = CGSize(width: 0, height: 2 + 7 * o)
        notch.odswiez()
    }
}

final class WidokNotcha: NSView {
    var dziupla: Dziupla?
    private var narysowane = CGRect.null
    override var isFlipped: Bool { true }

    // Odświeżamy tylko wyspę, także tam, skąd właśnie zeszła.
    func odswiez() {
        guard let dziupla else { return }
        let r = dziupla.obszar.offsetBy(dx: bounds.midX, dy: 0).intersection(bounds)
        setNeedsDisplay(r.union(narysowane).integral)
        narysowane = r
    }

    override func draw(_ dirtyRect: NSRect) {
        guard let c = NSGraphicsContext.current?.cgContext, let dziupla else { return }
        c.clear(dirtyRect)
        c.translateBy(x: bounds.midX, y: 0)
        dziupla.rysuj(c, cien: false)
    }
}

// To okno przyjmuje mysz i pliki. Niczego nie rysuje i nie zabiera klawiatury programowi, w którym pracujesz.
final class Dotyk: NSView {
    weak var rysownik: Rysownik?
    override var isFlipped: Bool { true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    override func updateTrackingAreas() {
        super.updateTrackingAreas()
        trackingAreas.forEach(removeTrackingArea)
        addTrackingArea(NSTrackingArea(rect: .zero, options: [.mouseEnteredAndExited, .mouseMoved, .activeAlways, .inVisibleRect], owner: self))
    }

    override func mouseEntered(with event: NSEvent) { rysownik?.obudz() }
    override func mouseMoved(with event: NSEvent) { rysownik?.obudz() }
    override func mouseExited(with event: NSEvent) { rysownik?.obudz() }
    override func mouseDown(with event: NSEvent) { rysownik?.nacisk(true, zywa: Self.czlowiek(event)) }
    override func mouseDragged(with event: NSEvent) { rysownik?.obudz() }
    override func scrollWheel(with event: NSEvent) { rysownik?.przewin(event.scrollingDeltaY * (event.hasPreciseScrollingDeltas ? 1 : 12)) }

    // Zgodę daje tylko prawdziwa mysz. Klik wysłany przez program, czyli też przez Sowę i jej agentów, ma numer procesu, a mysz go nie ma.
    override func mouseUp(with event: NSEvent) { rysownik?.nacisk(false, zywa: Self.czlowiek(event)) }
    private static func czlowiek(_ e: NSEvent) -> Bool { e.cgEvent.map { $0.getIntegerValueField(.eventSourceUnixProcessID) == 0 } ?? false }

    override func draggingEntered(_ s: NSDraggingInfo) -> NSDragOperation {
        if let p = (s.draggingPasteboard.readObjects(forClasses: [NSURL.self], options: [.urlReadingFileURLsOnly: true]) as? [URL])?.first { Ikona.zBoku(p.path) }
        return draggingUpdated(s)
    }
    override func draggingUpdated(_ s: NSDraggingInfo) -> NSDragOperation {
        rysownik?.obudz()
        return s.draggingPasteboard.canReadObject(forClasses: [NSURL.self], options: [.urlReadingFileURLsOnly: true]) ? .copy : []
    }
    override func performDragOperation(_ s: NSDraggingInfo) -> Bool {
        let pliki = s.draggingPasteboard.readObjects(forClasses: [NSURL.self], options: [.urlReadingFileURLsOnly: true]) as? [URL] ?? []
        guard !pliki.isEmpty else { return false }
        rysownik?.upuszczono(pliki.map(\.path))
        return true
    }

    override func isAccessibilityElement() -> Bool { false }
    override func accessibilityChildren() -> [Any]? { MainActor.assumeIsolated { rysownik?.czytnik(w: self) } }
}

// Czytnik ekranu widzi to samo co oko: przyciski, suwaki, przełączniki i całą odpowiedź.
final class ElementCzytnika: NSAccessibilityElement {
    var nazwa = "", wartosc: Any?, ramka = CGRect.zero
    var nacisnij: (() -> Void)?, zmien: ((CGFloat) -> Bool)?
    override func isAccessibilityElement() -> Bool { true }
    override func accessibilityLabel() -> String? { nazwa }
    override func accessibilityValue() -> Any? { wartosc }
    override func accessibilityFrame() -> NSRect { ramka }
    override func accessibilityPerformPress() -> Bool { nacisnij?(); return nacisnij != nil }
    override func accessibilityPerformIncrement() -> Bool { zmien?(1) ?? false }
    override func accessibilityPerformDecrement() -> Bool { zmien?(-1) ?? false }
}

// Rysujemy tylko tam, gdzie zmienił się ślad. Przy nieruchomym celu nie przeliczamy kolejnych klatek.
final class Plotno: NSView {
    override var isFlipped: Bool { true }
    private var kadr = Kadr()
    var pytanie: CGFloat = 0

    func pokaz(_ nowy: Kadr, wymiana: Bool = false) {
        if wymiana || nowy.znaki.count != kadr.znaki.count {
            for znak in kadr.znaki { setNeedsDisplay(znak.obszar) }
            for znak in nowy.znaki { setNeedsDisplay(znak.obszar) }
        } else {
            // Pióro może minąć kilka krótkich znaków między klatkami zmazywania.
            for (a, b) in [(kadr.od, nowy.od), (kadr.doKonca, nowy.doKonca)] where a != b {
                for i in Int(min(a, b))..<Int(ceil(max(a, b))) {
                    let p = CGFloat(i)
                    setNeedsDisplay(nowy.znaki[i].przybylo(max(0, min(a, b) - p), min(1, max(a, b) - p)).integral)
                }
            }
        }
        for p in [kadr.zrenica, nowy.zrenica].compactMap({ $0 }) {
            setNeedsDisplay(CGRect(x: p.x - 56, y: p.y - 48, width: 112, height: 96).integral)
        }
        kadr = nowy
    }

    override func draw(_ dirtyRect: NSRect) {
        guard let c = NSGraphicsContext.current?.cgContext else { return }
        c.clear(dirtyRect)
        kadr.narysuj(w: c, pytanie: pytanie)
    }
}

// Pierwsze złożenie pisma, świateł i wzorów trwa dłużej niż klatka. Dzieje się więc zaraz po starcie, gdy nic się jeszcze nie rusza,
// a nie wtedy, gdy wyspa otwiera się po raz pierwszy. Rysuje na boku: nic z tego nie trafia na ekran.
@MainActor func rozgrzej() {
    let d = Dziupla(notch: CGSize(width: 190, height: 32))
    guard let c = CGContext(data: nil, width: 1400, height: 800, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return }
    c.translateBy(x: 700, y: 800); c.scaleBy(x: 2, y: -2)
    let po: [[String: Any]] = [["t": "slychac", "tekst": "Pokaż"], ["t": "slyszy", "tekst": "Pokaż, ile to."], ["t": "plan", "kroki": ["Liczę", "Pokazuję"], "krok": 0], ["t": "dziala", "tekst": "Liczę"], ["t": "pyta", "tekst": "Zapisać?"],
        ["t": "widget", "nr": 0, "rodzaj": "tablica", "tytul": "Ile", "wiersze": [[["liczba": "{a * 2} zł", "opis": "razem"]], [["suwak": "a", "od": 0, "do": 9, "krok": 1, "wartosc": 4, "nazwa": "Ile"]], [["tekst": "To **{a}** z 9"]], [["pozycja": "Raz", "z": true]], [["przyciski": [["napis": "Dalej"]]]]]],
        ["t": "odpowiedz", "tekst": "Jest **osiem**."]]
    d.krok(do: 1)
    for (i, m) in po.enumerated() { d.przyjmij(m); for n in 1...3 { d.krok(do: 1 + 0.6 * Double(i) + 0.2 * Double(n)); d.rysuj(c, cien: false) } }
}

// Przezroczyste okno na cały jeden ekran, a na nim pióro. Każdy ekran ma swoją kartkę, bo jedno okno nie leży dobrze na dwóch:
// macOS pokazuje je tylko na jednym, gdy ekrany mają osobne biurka, a telewizor ma inną skalę i inne odświeżanie niż Mac.
@MainActor
final class Kartka: NSObject {
    var ekran: NSScreen
    private weak var rysownik: Rysownik?
    private let papier: Panel
    private let plotno = Plotno()
    private var pioro = Pioro()
    private var zmianaPytania = 0.0
    private var akcent: CGFloat = 0
    private var zegar: Timer?
    private var budzik: Timer?

    init(_ rysownik: Rysownik, ekran: NSScreen, poziom: Int) {
        self.rysownik = rysownik
        self.ekran = ekran
        // Jeden poziom nad notchem przez cały lot. Sylwetka i jej cień
        // nie są już przecinane w połowie przy zmianie okna.
        papier = Panel(ramka: ekran.frame, poziom: poziom)
        super.init()
        papier.contentView = plotno
    }

    var pusta: Bool { pioro.kadr.pusty }
    var maOko: Bool { pioro.kadr.zrenica != nil }

    func zmienPytanie(_ teraz: Double) {
        akcent = plotno.pytanie
        zmianaPytania = teraz
    }

    func przyjmij(_ w: [String: Any], teraz: Double, dom: CGPoint, omijaj: CGRect) {
        pioro.przyjmij(w, teraz: teraz, dom: dom, ekran: ekran.frame.size, omijaj: omijaj)
        odswiez(teraz, wymiana: w["t"] as? String == "rysuj")
    }

    // Ekran zniknął albo zmienił rozmiar.
    func schowaj() {
        zegar?.invalidate(); zegar = nil
        budzik?.invalidate(); budzik = nil
        papier.orderOut(nil)
    }

    @objc private func klatka() { odswiez(ProcessInfo.processInfo.systemUptime) }

    private func odswiez(_ teraz: Double, wymiana: Bool = false) {
        guard let rysownik else { return }
        let spokojnie = NSWorkspace.shared.accessibilityDisplayShouldReduceMotion
        pioro.ustaw(teraz, dom: rysownik.dom(na: ekran), ekran: ekran.frame.size, spokojnie: spokojnie)
        let kadr = pioro.kadr
        let t = spokojnie || kadr.zrenica == nil ? 1 : gladko((teraz - zmianaPytania) / 0.18)
        plotno.pytanie = akcent + ((rysownik.pyta ? 1 : 0) - akcent) * t
        rysownik.okoSieRuszylo()
        plotno.pokaz(kadr, wymiana: wymiana)
        if kadr.pusty {
            if papier.isVisible { papier.orderOut(nil) }
        } else if !papier.isVisible {
            papier.orderFrontRegardless()
        }

        budzik?.invalidate()
        budzik = nil
        if pioro.wRuchu(teraz) || t < 1 {
            if zegar == nil {
                // Gdy cały ruch mieści się w notchu, płótno jest schowane.
                // Zegar musi wciąż domknąć wskaźnik po odpowiedzi.
                let hz = max(60, ekran.maximumFramesPerSecond)
                let timer = Timer(timeInterval: 1 / Double(hz), target: self,
                                  selector: #selector(klatka), userInfo: nil, repeats: true)
                RunLoop.main.add(timer, forMode: .common)
                zegar = timer
            }
        } else {
            zegar?.invalidate()
            zegar = nil
            if let od = pioro.pobudka {
                let t = Timer(timeInterval: min(86400, od - teraz), target: self,
                              selector: #selector(klatka), userInfo: nil, repeats: false)
                RunLoop.main.add(t, forMode: .common)
                budzik = t
            }
        }
    }
}

@MainActor
final class Rysownik: NSObject {
    let dziupla: Dziupla
    let dotyk: Panel
    let panel: Panel, widok: Podloga
    private let glosnik = Glosnik()
    private let naEkranie: Bool                          // próba działa na oknach, których nikt nie widzi
    static let miejsce = CGSize(width: 700, height: 680) // największa wyspa razem z cieniem; pilnuje tego przegląd
    private var ekrany: [NSScreen]                       // najpierw główny
    private var kartki: [CGDirectDisplayID: Kartka] = [:] // główna jest zawsze, pozostałe od pierwszego użycia
    private var potwierdzone: [Guzik: Int] = [:]
    private var tykacz: CADisplayLink?, budzik: Timer?
    private var podsluch: Any?, schowek = NSPasteboard(name: .drag).changeCount, niesiePliki = false
    private var pytala = false
    private var elementy: [String: ElementCzytnika] = [:]
    var wyslij: ([String: Any]) -> Void = { w in
        guard let d = try? JSONSerialization.data(withJSONObject: w, options: [.withoutEscapingSlashes]) else { return }
        FileHandle.standardOutput.write(d + Data("\n".utf8))
    }

    // Sowa siedzi tam, gdzie jest notch, a gdy nie ma go żaden ekran, na tym z paskiem menu.
    nonisolated static func dom(_ ekrany: [NSScreen]) -> NSScreen? { ekrany.first { $0.safeAreaInsets.top > 0 } ?? ekrany.first }
    nonisolated static func notch(_ e: NSScreen) -> CGSize? {
        guard e.safeAreaInsets.top > 0, let l = e.auxiliaryTopLeftArea, let r = e.auxiliaryTopRightArea else { return nil }
        return CGSize(width: e.frame.width - l.width - r.width, height: e.safeAreaInsets.top)
    }
    static let bezNotcha = CGSize(width: 190, height: 32)
    private static func ramka(_ e: NSScreen, _ notch: CGSize) -> CGRect {
        let h = miejsce.height + notch.height - 32
        return CGRect(x: e.frame.midX - miejsce.width / 2, y: e.frame.maxY - h, width: miejsce.width, height: h)
    }

    init(ekran: NSScreen, ekrany: [NSScreen], naEkranie: Bool = true) {
        let notch = Self.notch(ekran) ?? Self.bezNotcha, r = Self.ramka(ekran, notch), poziom = NSWindow.Level.mainMenu.rawValue + 3
        dziupla = Dziupla(notch: notch)
        self.ekrany = ekrany
        self.naEkranie = naEkranie
        panel = Panel(ramka: r, poziom: poziom)
        dotyk = Panel(ramka: CGRect(x: ekran.frame.midX - notch.width / 2, y: ekran.frame.maxY - notch.height, width: notch.width, height: notch.height), poziom: poziom + 2)
        widok = Podloga(dziupla, rozmiar: r.size)
        super.init()
        stan(na: ekran, notch: Self.notch(ekran))
        panel.contentView = widok
        let lapie = Dotyk()
        lapie.rysownik = self
        lapie.registerForDraggedTypes([.fileURL])
        dotyk.contentView = lapie
        dotyk.ignoresMouseEvents = false
        Spr.spokojnie = NSWorkspace.shared.accessibilityDisplayShouldReduceMotion
        dziupla.obudz = { [weak self] in MainActor.assumeIsolated { self?.obudz() } }
        dziupla.wyslij = { [weak self] w in MainActor.assumeIsolated { self?.wyslij(w) } }
        dziupla.guzik = { [weak self] co in MainActor.assumeIsolated { self?.klik(co) } }
        dziupla.stuknij = { NSHapticFeedbackManager.defaultPerformer.perform(.levelChange, performanceTime: .now) }
        dziupla.gra = { [weak self] n, p, po in MainActor.assumeIsolated { self?.graj(n, p, po) } }
        guard naEkranie else { return }
        panel.orderFrontRegardless()
        dotyk.orderFrontRegardless()
        NotificationCenter.default.addObserver(forName: NSApplication.didChangeScreenParametersNotification, object: nil, queue: .main) { [weak self] _ in
            MainActor.assumeIsolated { self?.nowyUklad() }
        }
        NSWorkspace.shared.notificationCenter.addObserver(forName: NSWorkspace.accessibilityDisplayOptionsDidChangeNotification, object: nil, queue: .main) { _ in
            Spr.spokojnie = NSWorkspace.shared.accessibilityDisplayShouldReduceMotion
        }
        podsluch = NSEvent.addGlobalMonitorForEvents(matching: [.leftMouseDragged, .leftMouseUp]) { [weak self] e in
            let puszczony = e.type == .leftMouseUp
            MainActor.assumeIsolated { self?.wleczenie(puszczony) }
        }
        let t = widok.displayLink(target: self, selector: #selector(klatka))
        t.add(to: .main, forMode: .common)
        tykacz = t
    }

    // ---- zegar ----

    @objc private func klatka() { tik(ProcessInfo.processInfo.systemUptime) }

    func obudz() {
        budzik?.invalidate(); budzik = nil
        tykacz?.isPaused = false
    }

    func tik(_ teraz: Double) {
        let p = Kursor.gdzie, r = panel.frame
        let m = CGPoint(x: p.x - r.midX, y: r.maxY - p.y)
        if m != dziupla.mysz { dziupla.rusz(m.x, m.y) } // przeciąga też suwak
        dziupla.krok(do: teraz)
        widok.odswiez()
        let s = strefa
        if dotyk.frame != s { dotyk.setFrame(s, display: false) }
        if pyta != pytala { pytala = pyta; kartki.values.forEach { $0.zmienPytanie(teraz) } }
        guard !dziupla.rusza else { return }
        tykacz?.isPaused = true
        budzik?.invalidate(); budzik = nil
        guard naEkranie, let kiedy = dziupla.pobudka else { return }
        let t = Timer(timeInterval: max(0.01, Double(kiedy) - teraz), repeats: false) { [weak self] _ in MainActor.assumeIsolated { self?.obudz() } }
        RunLoop.main.add(t, forMode: .common)
        budzik = t
    }

    private func graj(_ n: Dzwiek, _ p: Int, _ po: Double) {
        guard naEkranie, dziupla.przelaczniki[2].wl else { return }
        // W rozmowie na głos mówi Sowa, więc plan i ptaszki milczą. Odzywa się tylko to, na co się czeka.
        if dziupla.rozmowa.wl, ![.klik, .stuk, .pytanie, .huhu].contains(n) { return }
        glosnik.graj(n, p, po: po)
    }

    // ---- ekrany ----

    // Ktoś podłączył albo odłączył ekran, przestawił go lub zamknął klapę Maca.
    private func nowyUklad() {
        ekrany = NSScreen.screens
        guard let glowny = ekrany.first else { return } // wszystkie śpią; po obudzeniu przyjdzie następna wiadomość
        for (numer, kartka) in kartki {
            if let e = ekrany.first(where: { $0.numer == numer }), e.frame == kartka.ekran.frame { kartka.ekran = e }
            else { kartka.schowaj(); kartki[numer] = nil }
        }
        let e = Self.dom(ekrany) ?? glowny
        stan(na: e, notch: Self.notch(e))
        okoSieRuszylo(); obudz()
    }
    // Notch na innym ekranie albo w innej rozdzielczości ma inny rozmiar w punktach. Program idzie dalej, więc minutniki i mini aplikacje tego nie zauważą.
    func stan(na e: NSScreen, notch: CGSize?) {
        dziupla.maNotch = notch != nil; dziupla.zmienNotch(notch ?? Self.bezNotcha)
        if let b = e.colorSpace?.cgColorSpace, b.model == .rgb { Zdjecie.barwy = b }
        let r = Self.ramka(e, dziupla.notch)
        if panel.frame != r { panel.setFrame(r, display: naEkranie) }
    }

    private func kartka(_ e: NSScreen) -> Kartka {
        if let jest = kartki[e.numer] { return jest }
        let nowa = Kartka(self, ekran: e, poziom: panel.level.rawValue + 1)
        kartki[e.numer] = nowa
        return nowa
    }

    var pyta: Bool { dziupla.faza == .pyta && dziupla.zgoda == nil }

    // Oko jest w notchu albo na którejś kartce, nigdy w dwóch miejscach naraz.
    func okoSieRuszylo() {
        let poza = kartki.values.contains { $0.maOko }
        if dziupla.pozaWyspa != poza { dziupla.pozaWyspa = poza; obudz() }
    }

    // ---- mysz ----

    // Gdzie okno łapie kursor. Przy pracy tylko górny pas: pod spodem Sowa sama klika w Twoje programy.
    var strefa: CGRect {
        let r = panel.frame, s = dziupla.strefa
        if s == .zero { return CGRect(x: r.midX, y: r.maxY + 10, width: 1, height: 1) } // nad ekranem: nie łapie niczego
        return CGRect(x: r.midX - s.width / 2, y: r.maxY - s.height, width: s.width, height: s.height)
    }

    func nacisk(_ w: Bool, zywa: Bool = false) {
        tik(ProcessInfo.processInfo.systemUptime)
        if w { dziupla.wcisnij(zywa: zywa) } else { dziupla.pusc(zywa: zywa) }
        obudz()
    }

    func przewin(_ o: CGFloat) { dziupla.przewijaj(o) }

    // Przyciski mikrofonu, kamery i rozmowy.
    private func klik(_ co: Guzik) {
        let (pole, stan, nr): (String, Bool, Int)
        switch co {
        case .mikrofon: dziupla.mikrofon.kliknij(); (pole, stan, nr) = ("wyciszony", !dziupla.mikrofon.wl, dziupla.mikrofon.nr)
        case .kamera: dziupla.kamera.kliknij(); (pole, stan, nr) = ("patrzy", dziupla.kamera.wl, dziupla.kamera.nr)
        case .rozmowa: dziupla.rozmowa.kliknij(); (pole, stan, nr) = ("trwa", dziupla.rozmowa.wl, dziupla.rozmowa.nr)
        }
        wyslij(["t": co.rawValue, pole: stan, "nr": nr])
        // Obraz idzie za palcem, ale nie może kłamać: gdy Sowa nie odpowie, wraca to, co było.
        DispatchQueue.main.asyncAfter(deadline: .now() + 3) { [weak self] in
            MainActor.assumeIsolated {
                guard let self, self.potwierdzone[co, default: 0] < nr else { return }
                self.przyjmij(["t": co.rawValue, pole: !stan, "nr": nr])
            }
        }
    }

    // ---- plik nad notchem ----

    // Kto niesie plik w stronę notcha, temu Sowa otwiera dziób. Sprawdzamy tylko, czy to pliki; treść poznaje dopiero po upuszczeniu.
    private func wleczenie(_ puszczony: Bool) {
        if puszczony {
            niesiePliki = false
            if dziupla.wlecze { DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { [weak self] in MainActor.assumeIsolated { self?.dziupla.wlecze = false; self?.obudz() } } }
            return
        }
        let deska = NSPasteboard(name: .drag)
        if deska.changeCount != schowek { schowek = deska.changeCount; niesiePliki = deska.types?.contains(.fileURL) == true }
        guard niesiePliki else { return }
        let p = Kursor.gdzie, r = panel.frame
        let blisko = hypot(max(0, abs(p.x - r.midX) - dziupla.notch.width / 2), max(0, r.maxY - p.y - dziupla.notch.height)) < 190
        if blisko != dziupla.wlecze { dziupla.wlecze = blisko; obudz() }
    }

    func upuszczono(_ sciezki: [String]) {
        niesiePliki = false
        tik(ProcessInfo.processInfo.systemUptime)
        dziupla.upusc(Ikona.pliku(sciezki[0]))
        wyslij(["t": "plik", "sciezki": sciezki])
    }

    // ---- wiadomości ----

    // Skąd oko wylatuje na tym ekranie i dokąd wraca. Tam, gdzie nie ma wyspy, wychyla się zza górnej krawędzi.
    func dom(na ekran: NSScreen) -> CGPoint {
        guard panel.frame.midX == ekran.frame.midX, panel.frame.maxY == ekran.frame.maxY, dziupla.widacOczy else {
            return CGPoint(x: ekran.frame.width / 2, y: max(5, ekran.safeAreaInsets.top - 4))
        }
        return CGPoint(x: ekran.frame.width / 2 + dziupla.ox.x, y: dziupla.oy.x + dziupla.dy)
    }

    func przyjmij(_ w: [String: Any]) {
        let t = w["t"] as? String ?? "", teraz = ProcessInfo.processInfo.systemUptime
        if let co = Guzik(rawValue: t), let nr = w["nr"] as? Int { potwierdzone[co] = max(potwierdzone[co, default: 0], nr) }
        let domy = Dictionary(ekrany.map { ($0.numer, dom(na: $0)) }) { a, _ in a }
        // Polecenia pióra nie ruszają tego, co widać w notchu.
        if !["rysuj", "celuje", "zmaz"].contains(t) {
            dziupla.krok(do: teraz) // zegar mógł spać: wiadomość liczy się od teraz
            dziupla.przyjmij(w)
        }
        guard w["zostaw"] == nil,
              ["rysuj", "celuje", "zmaz", "przerwane", "slyszy", "dziala", "pyta", "odpowiedz", "spoczynek"].contains(t)
        else { return }
        guard let glowny = ekrany.first else { return }
        let miejsca = ekrany.map { CGRect(x: $0.frame.minX, y: glowny.frame.maxY - $0.frame.maxY, width: $0.frame.width, height: $0.frame.height) }
        for (e, (czesci, cel)) in zip(ekrany, rozdziel(w, na: miejsca)) {
            // Na pustej kartce nie ma czego kończyć ani zmazywać.
            guard e == glowny || cel || kartki[e.numer]?.pusta == false else { continue }
            let pas = panel.frame.midX == e.frame.midX && panel.frame.maxY == e.frame.maxY
                ? CGRect(x: e.frame.width / 2 - dziupla.W.cel / 2, y: 0, width: dziupla.W.cel, height: dziupla.zajeta ? max(98, dziupla.plyn.cel) : dziupla.notch.height)
                : CGRect.null
            for czesc in czesci { kartka(e).przyjmij(czesc, teraz: teraz, dom: domy[e.numer] ?? dom(na: e), omijaj: pas) }
        }
    }

    // ---- czytnik ekranu ----

    func czytnik(w widok: NSView) -> [ElementCzytnika] {
        let r = panel.frame, d = dziupla
        return d.dlaCzytnika.map { o in
            let e = elementy[o.id] ?? ElementCzytnika()
            elementy[o.id] = e
            e.setAccessibilityParent(widok)
            e.setAccessibilityRole(o.rola)
            e.nazwa = o.nazwa; e.wartosc = o.wartosc
            e.ramka = CGRect(x: r.midX + o.pole.minX, y: r.maxY - d.dy - o.pole.maxY, width: o.pole.width, height: o.pole.height)
            e.nacisnij = o.nacisnij.map { rzecz in { MainActor.assumeIsolated { d.klik(rzecz, zywa: false); d.obudz() } } }
            e.zmien = o.suwak.map { i in { o in MainActor.assumeIsolated { d.przestaw(i, o) } } }
            return e
        }
    }
}
