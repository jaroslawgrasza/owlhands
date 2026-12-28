// Uszy i usta trybu rozmowy (rozmowa.py). Osobny program, jak kamera: zgaszony to brak procesu, więc nie ma czego pilnować.
//
// Ramka w obie strony: rodzaj (1 bajt), długość (4 bajty, little endian), treść.
//   wychodzi  m  dźwięk z mikrofonu bez echa, 16 kHz, pcm16        j  {"t":"gotowe","echo":true}  {"t":"gra","nr":4,"s":1.25,"koniec":false}
//   wchodzi   a  numer wypowiedzi (4 bajty) i dźwięk 24 kHz, pcm16     {"t":"glosnosc","v":0.4}  {"t":"koniec","powod":"..."}
//             j  {"t":"cala","nr":4}  {"t":"cicho","nr":4}  {"t":"cicho"}
// Zamknięte wejście znaczy koniec.

import AppKit
import AVFoundation

if CommandLine.arguments.contains("--sprawdz") { exit(sprawdzKolejke() ? 0 : 1) }

let wyjscie = DispatchQueue(label: "wyjscie")
func wyslij(_ rodzaj: Character, _ tresc: Data) {
    wyjscie.async {
        var ramka = Data([rodzaj.asciiValue!])
        withUnsafeBytes(of: UInt32(tresc.count).littleEndian) { ramka.append(contentsOf: $0) }
        ramka.append(tresc)
        try? FileHandle.standardOutput.write(contentsOf: ramka)
    }
}
func powiedz(_ w: [String: Any]) { if let d = try? JSONSerialization.data(withJSONObject: w) { wyslij("j", d) } }

func koniec(_ powod: String) {
    powiedz(["t": "koniec", "powod": powod])
    wyjscie.sync {}
    _exit(0)
}

signal(SIGPIPE, SIG_IGN)
let dzwiek = Dzwiek(naDzwiek: { wyslij("m", $0) }, naBlad: koniec)

func czytaj(_ ile: Int) -> Data? {
    var d = Data()
    while d.count < ile {
        guard let k = try? FileHandle.standardInput.read(upToCount: ile - d.count), !k.isEmpty else { return nil }
        d.append(k)
    }
    return d
}

Thread.detachNewThread {
    while let glowa = czytaj(5), let tresc = czytaj(Int(glowa.dropFirst().enumerated().reduce(UInt32(0)) { $0 | UInt32($1.element) << (8 * UInt32($1.offset)) })) {
        if glowa.first == Character("a").asciiValue, tresc.count >= 4 {
            let nr = tresc.prefix(4).enumerated().reduce(0) { $0 | Int($1.element) << (8 * $1.offset) }
            let probki = tresc.dropFirst(4).withUnsafeBytes { b in (0..<b.count / 2).map { Float(Int16(littleEndian: b.loadUnaligned(fromByteOffset: 2 * $0, as: Int16.self))) / 32768 } }
            dzwiek.kolejka.dodaj(nr, probki)
        } else if let w = (try? JSONSerialization.jsonObject(with: tresc)) as? [String: Any] {
            switch w["t"] as? String {
            case "cala": if let nr = w["nr"] as? Int { dzwiek.kolejka.domknij(nr) }
            case "cicho": dzwiek.kolejka.przerwij(w["nr"] as? Int)
            default: break
            }
        }
    }
    // Mikrofon ma zgasnąć, nawet gdyby silnik dźwięku akurat się zaciął.
    DispatchQueue.global().asyncAfter(deadline: .now() + 0.4) { _exit(0) }
    DispatchQueue.main.async { dzwiek.wylacz(); _exit(0) }
}

func zacznij() {
    do { try dzwiek.wlacz() } catch { koniec((error as? Blad)?.opis ?? tr("mikrofon nie chce się włączyć")) }
    dzwiek.naGotowe = { powiedz(["t": "gotowe", "echo": dzwiek.bezEcha, "czemu": dzwiek.czemu]) }
    dzwiek.naGotowe()
    var glosno = false
    let zegar = Timer(timeInterval: 0.05, repeats: true) { _ in
        for m in dzwiek.kolejka.meldunki(ProcessInfo.processInfo.systemUptime) { powiedz(["t": "gra", "nr": m.nr, "s": (m.s * 1000).rounded() / 1000, "koniec": m.koniec]) }
        let g = Double(dzwiek.kolejka.glosnosc)
        if g > 0.002 || glosno { powiedz(["t": "glosnosc", "v": (min(1, g / 0.12) * 100).rounded() / 100]) }
        glosno = g > 0.002
    }
    RunLoop.main.add(zegar, forMode: .common)
}

DispatchQueue.main.async {
    switch AVCaptureDevice.authorizationStatus(for: .audio) {
    case .authorized: zacznij()
    case .notDetermined: AVCaptureDevice.requestAccess(for: .audio) { tak in DispatchQueue.main.async { tak ? zacznij() : koniec(tr("nie mam zgody na mikrofon")) } }
    default: koniec(tr("nie mam zgody na mikrofon"))
    }
}
NSApplication.shared.setActivationPolicy(.prohibited)
NSApplication.shared.run()
