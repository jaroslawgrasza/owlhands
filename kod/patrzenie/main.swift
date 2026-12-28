// Oczy Sowy na pokój. Patrzy i wypisuje same nazwy gestów, po jednym wierszu JSON. Obraz nie wychodzi z tego procesu.
// patrzy                    kamera Maca; gdy Sowa zamknie wejście albo zginie, kamera gaśnie od razu
// patrzy --film plik.mp4    to samo z nagrania, w jego tempie, do prób

import AppKit
import AVFoundation

func wypisz(_ w: [String: Any]) {
    guard let d = try? JSONSerialization.data(withJSONObject: w, options: .sortedKeys) else { return }
    FileHandle.standardOutput.write(d + Data("\n".utf8))
}
func skrot(_ x: Double) -> Double { (x * 100).rounded() / 100 }

final class Patrzenie: NSObject {
    static let bezGestu = 3600.0                  // tyle bez żadnego gestu znaczy, że nikt już o kamerze nie pamięta
    private let zrodlo: Zrodlo, wzrok = Wzrok()
    private var od: Double?, teraz = 0.0, zDlonia = 0.0, jasnosc = 0.0, gestow = 0
    private var ostatniGest = Date(), cel: CGPoint?
    private var zegar: Timer?

    init(_ zrodlo: Zrodlo) {
        self.zrodlo = zrodlo
        super.init()
        zrodlo.naKlatke = { [weak self, wzrok] t, b in
            guard let w = wzrok.klatka(t, b) else { return }
            DispatchQueue.main.async { self?.widze(t, w) }
        }
        zrodlo.naKoniec = { [weak self] czemu in self?.koniec(czemu) }
        for z in [NSWorkspace.screensDidSleepNotification, NSWorkspace.willSleepNotification, NSWorkspace.sessionDidResignActiveNotification] {
            NSWorkspace.shared.notificationCenter.addObserver(self, selector: #selector(ekranZgasl), name: z, object: nil)
        }
        DistributedNotificationCenter.default().addObserver(self, selector: #selector(ekranZgasl), name: .init("com.apple.screenIsLocked"), object: nil)
        zegar = Timer.scheduledTimer(withTimeInterval: 30, repeats: true) { [weak self] _ in
            guard let self, Date().timeIntervalSince(ostatniGest) > Self.bezGestu else { return }
            koniec(tr("od godziny nie było żadnego gestu"))
        }
    }

    // Pierwsze użycie modelu potrafi trwać kilka sekund, więc niech minie, zanim zapali się lampka.
    func zacznij() {
        DispatchQueue.global(qos: .userInitiated).async { [self] in
            wzrok.rozgrzej()
            DispatchQueue.main.async { [self] in
                do { try zrodlo.wlacz() } catch { koniec((error as? Klopot)?.co ?? tr("kamera nie chce się włączyć")) }
            }
        }
    }

    private var czas: [String: Any] { ["s": skrot(od.map { teraz - $0 } ?? 0), "zDlonia": skrot(zDlonia), "jasnosc": skrot(jasnosc), "gestow": gestow] }

    func koniec(_ powod: String) {
        zrodlo.wylacz()
        wypisz(czas.merging(["t": "koniec", "powod": powod]) { _, b in b })
        _exit(0)
    }
    func zgas() {
        zrodlo.wylacz()
        wypisz(czas.merging(["t": "czas"]) { _, b in b })
        _exit(0)
    }
    @objc private func ekranZgasl() { DispatchQueue.main.async { self.koniec(tr("ekran zgasł")) } }

    // Kamera widzi prawą rękę po lewej stronie kadru, a Ty masz ją po prawej stronie ekranu.
    private func widze(_ t: Double, _ w: Wzrok.Widok) {
        if od == nil {
            od = t
            wypisz(["t": "patrzy", "reakcje": zrodlo is Kamera && AVCaptureDevice.reactionEffectGesturesEnabled])
        } else if w.dlon != nil { zDlonia += min(0.5, t - teraz) }
        teraz = t
        if let j = w.jasnosc { jasnosc = j }
        let nowy = w.dlon.map { CGPoint(x: 1 - 2 * $0.x, y: 1 - 2 * $0.y) }
        if let nowy, cel.map({ odl(nowy, $0) > 0.12 }) ?? true { wypisz(["t": "dlon", "x": skrot(nowy.x), "y": skrot(nowy.y)]); cel = nowy }
        if nowy == nil, cel != nil { wypisz(["t": "dlon"]); cel = nil }
        for z in w.znaki {
            var g: [String: Any] = ["t": "gest", "gest": z.gest.rawValue, "trwal": skrot(z.trwal)]
            if z.prawie { g["prawie"] = true } else { ostatniGest = Date(); gestow += z.dlugi ? 0 : 1 }
            if z.dlugi { g["dlugi"] = true }
            wypisz(g)
        }
        for r in w.odeszly {
            wypisz(["t": "reka", "s": skrot(r.s), "klatek": r.klatek, "otwarta": r.otwarta, "zwroty": r.zwroty, "rozmach": skrot(r.rozmach), "pion": skrot(r.pion)])
        }
    }
}

let a = CommandLine.arguments
let patrzenie = Patrzenie(a.count > 2 && a[1] == "--film" ? Film(URL(fileURLWithPath: a[2]), wCzasie: true) : Kamera())

if a.count <= 1 {
    Thread.detachNewThread {
        while readLine() != nil {}
        // Główny wątek może akurat stać na starcie kamery. Lampka ma zgasnąć i tak.
        DispatchQueue.global().asyncAfter(deadline: .now() + 0.4) { _exit(0) }
        DispatchQueue.main.async { patrzenie.zgas() }
    }
}

// „nie mam zgody na kamerę” zostaje po polsku w każdym języku: kamera.py poznaje po nim ten przypadek i mówi o nim własnym zdaniem.
if a.count > 1 { patrzenie.zacznij() } else {
    switch AVCaptureDevice.authorizationStatus(for: .video) {
    case .authorized: patrzenie.zacznij()
    case .notDetermined:
        AVCaptureDevice.requestAccess(for: .video) { tak in
            DispatchQueue.main.async { tak ? patrzenie.zacznij() : patrzenie.koniec("nie mam zgody na kamerę") }
        }
    default: patrzenie.koniec("nie mam zgody na kamerę")
    }
}
NSApplication.shared.setActivationPolicy(.prohibited)
NSApplication.shared.run()
