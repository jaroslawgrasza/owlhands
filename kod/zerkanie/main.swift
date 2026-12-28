// Szybkie oko refleksu: obraz jednego okna albo ekranu płynie do wspólnej pamięci, klatka po klatce, bez zrzutów i bez pytania modelu.
// zerka PLIK okno WID   x y szer wys   W H   FPS  sygnały     (prostokąt w punktach, od lewego górnego rogu okna)
// zerka PLIK ekran ID   x y szer wys   W H   FPS  sygnały  pomijane pid…
// sygnały: numery otwartych potoków po przecinku; po każdej klatce każdy dostaje jej numer. Zamknięte wejście kończy program.
// Na wejściu przyjmuje też „czytaj NR x y szer wys” (piksele klatki) i oddaje napisy z najnowszej klatki.
// Obraz nie wychodzi z tego Maca: trafia tylko do pliku PLIK, a ten jest wspólną pamięcią procesów refleksu.

import AppKit
import CoreMedia
import ScreenCaptureKit
import Vision

func wypisz(_ w: [String: Any]) {
    guard let d = try? JSONSerialization.data(withJSONObject: w, options: .sortedKeys) else { return }
    FileHandle.standardOutput.write(d + Data("\n".utf8))
}

// Na początku pliku: znak, W, H, liczba miejsc, numer najnowszej klatki. Potem opis każdego miejsca: numer klatki, kiedy pojawiła się na ekranie, kiedy była gotowa.
final class Pamiec {
    static let opis = 16384, miejsc = 6
    let w: Int, h: Int, krok: Int, baza: UnsafeMutableRawPointer, sygnaly: [Int32]
    private(set) var numer: UInt64 = 0

    init?(plik: String, w: Int, h: Int, sygnaly: [Int32]) {
        (self.w, self.h, self.sygnaly) = (w, h, sygnaly)
        krok = (w * h * 4 + 16383) & ~16383
        let f = open(plik, O_RDWR | O_CREAT, 0o600), ile = Self.opis + krok * Self.miejsc
        guard f >= 0, ftruncate(f, off_t(ile)) == 0, let b = mmap(nil, ile, PROT_READ | PROT_WRITE, MAP_SHARED, f, 0), b != MAP_FAILED else { return nil }
        close(f)
        baza = b
        for (i, x) in [0x314B525A, w, h, Self.miejsc].enumerated() { b.storeBytes(of: UInt32(x), toByteOffset: i * 4, as: UInt32.self) }
        for s in sygnaly { _ = fcntl(s, F_SETFL, fcntl(s, F_GETFL) | O_NONBLOCK) }   // kto nie nadąża, ten gubi sygnały, a nie zatrzymuje obraz
    }

    func dodaj(_ obraz: CVPixelBuffer, kiedy: Double) {
        guard CVPixelBufferLockBaseAddress(obraz, .readOnly) == kCVReturnSuccess else { return }
        defer { CVPixelBufferUnlockBaseAddress(obraz, .readOnly) }
        guard let skad = CVPixelBufferGetBaseAddress(obraz), CVPixelBufferGetWidth(obraz) >= w, CVPixelBufferGetHeight(obraz) >= h else { return }
        let n = numer + 1, m = Int(n % UInt64(Self.miejsc)), o = baza + 64 + m * 64, dokad = baza + Self.opis + m * krok, wiersz = CVPixelBufferGetBytesPerRow(obraz)
        o.storeBytes(of: 0, as: UInt64.self)
        OSMemoryBarrier()
        for y in 0..<h { memcpy(dokad + y * w * 4, skad + y * wiersz, w * 4) }
        o.storeBytes(of: kiedy, toByteOffset: 8, as: Double.self)
        o.storeBytes(of: CACurrentMediaTime(), toByteOffset: 16, as: Double.self)
        OSMemoryBarrier()
        o.storeBytes(of: n, as: UInt64.self)
        baza.storeBytes(of: n, toByteOffset: 16, as: UInt64.self)
        OSMemoryBarrier()
        numer = n
        for s in sygnaly { withUnsafeBytes(of: n) { _ = write(s, $0.baseAddress!, 8) } }
    }
}

extension Pamiec {
    /// Kawałek najnowszej klatki, powiększony: litery ze zrzutu są małe, a Vision woli większe.
    func wycinek(_ x: Int, _ y: Int, _ szer: Int, _ wys: Int, razy: CGFloat) -> CGImage? {
        guard numer > 0, szer > 0, wys > 0, x >= 0, y >= 0, x + szer <= w, y + wys <= h else { return nil }
        let skad = baza + Self.opis + Int(numer % UInt64(Self.miejsc)) * krok
        var d = Data(count: szer * wys * 4)
        d.withUnsafeMutableBytes { b in for i in 0..<wys { memcpy(b.baseAddress! + i * szer * 4, skad + ((y + i) * w + x) * 4, szer * 4) } }
        let rgb = CGColorSpace(name: CGColorSpace.sRGB)!, uklad = CGBitmapInfo(rawValue: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)
        guard let p = CGDataProvider(data: d as CFData),
              let maly = CGImage(width: szer, height: wys, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: szer * 4, space: rgb, bitmapInfo: uklad, provider: p, decode: nil, shouldInterpolate: true, intent: .defaultIntent),
              let c = CGContext(data: nil, width: Int(CGFloat(szer) * razy), height: Int(CGFloat(wys) * razy), bitsPerComponent: 8, bytesPerRow: 0, space: rgb, bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue) else { return nil }
        c.interpolationQuality = .high
        c.draw(maly, in: CGRect(x: 0, y: 0, width: c.width, height: c.height))
        return c.makeImage()
    }
}

let czytanie = DispatchQueue(label: "czytanie", qos: .userInteractive)
// Napisy na ekranie bywają w każdym z trzech języków, ale najczęściej w tym, którym mówi użytkownik: ten idzie pierwszy.
let jezykiNapisow: [String] = {
    let moj = ProcessInfo.processInfo.environment["OWLHANDS_JEZYK"] ?? "pl", znane = ["pl-PL", "en-US", "es-ES"]
    return znane.filter { $0.hasPrefix(moj) } + znane.filter { !$0.hasPrefix(moj) }
}()

func czytaj(_ c: [Substring], z pamiec: Pamiec) {
    let v = c.dropFirst().compactMap { Int($0) }
    guard v.count == 5 else { return }
    let razy = min(3, max(1, 1600 / CGFloat(max(v[3], v[4]))))
    var napisy: [[Any]] = []
    if let o = pamiec.wycinek(v[1], v[2], v[3], v[4], razy: razy) {
        let p = VNRecognizeTextRequest()
        p.recognitionLevel = .accurate
        p.usesLanguageCorrection = false   // wynik, liczby i nazwy w grach to nie zdania
        p.recognitionLanguages = jezykiNapisow
        try? VNImageRequestHandler(cgImage: o).perform([p])
        for n in p.results ?? [] {
            guard let t = n.topCandidates(1).first else { continue }
            let r = n.boundingBox, s = CGFloat(v[3]), h = CGFloat(v[4])
            napisy.append([t.string, v[1] + Int(r.minX * s), v[2] + Int((1 - r.maxY) * h), v[1] + Int(r.maxX * s), v[2] + Int((1 - r.minY) * h), Double(round(t.confidence * 100) / 100)])
        }
    }
    wypisz(["t": "napisy", "nr": v[0], "napisy": napisy])
}

final class Oko: NSObject, SCStreamOutput, SCStreamDelegate {
    let pamiec: Pamiec
    var strumien: SCStream?
    private static let takt: Double = { var i = mach_timebase_info_data_t(); mach_timebase_info(&i); return Double(i.numer) / Double(i.denom) / 1e9 }()

    init(_ p: Pamiec) { pamiec = p }

    func stream(_ s: SCStream, didOutputSampleBuffer b: CMSampleBuffer, of t: SCStreamOutputType) {
        guard let obraz = b.imageBuffer else { return }   // bez obrazu: na ekranie nic się nie zmieniło
        let opis = (CMSampleBufferGetSampleAttachmentsArray(b, createIfNecessary: false) as? [[SCStreamFrameInfo: Any]])?.first
        let kiedy = (opis?[.displayTime] as? UInt64).map { Double($0) * Self.takt } ?? CACurrentMediaTime()
        pamiec.dodaj(obraz, kiedy: kiedy)
        if pamiec.numer == 1 { wypisz(["t": "patrzy"]) }
    }
    func stream(_ s: SCStream, didStopWithError e: Error) { koniec("strumień stanął: \((e as NSError).code) \(e.localizedDescription)") }
}

func koniec(_ powod: String) -> Never {
    wypisz(["t": "koniec", "powod": powod])
    exit(1)
}

_ = CGMainDisplayID()   // łączy program z ekranem; bez tego system przerywa go przy pierwszym filtrze
let a = CommandLine.arguments
guard a.count >= 12, let numer = UInt32(a[3]) else { koniec("złe argumenty") }
let r = a[4...7].compactMap(Double.init), W = Int(a[8])!, H = Int(a[9])!, fps = Double(a[10])!
let sygnaly = a[11].split(separator: ",").compactMap { Int32($0) }, pomijane = Set(a[12...].compactMap { Int32($0) })
guard let pamiec = Pamiec(plik: a[1], w: W, h: H, sygnaly: sygnaly) else { koniec("nie ma wspólnej pamięci") }
let oko = Oko(pamiec)

func wlacz() async throws {
    let jest = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: false)
    let filtr: SCContentFilter
    if a[2] == "okno" {
        guard let o = jest.windows.first(where: { $0.windowID == numer }) else { koniec("nie ma tego okna") }
        filtr = SCContentFilter(desktopIndependentWindow: o)
    } else {
        guard let e = jest.displays.first(where: { $0.displayID == numer }) else { koniec("nie ma tego ekranu") }
        filtr = SCContentFilter(display: e, excludingApplications: jest.applications.filter { pomijane.contains($0.processID) }, exceptingWindows: [])
    }
    let k = SCStreamConfiguration()
    (k.width, k.height) = (W, H)
    k.sourceRect = CGRect(x: r[0], y: r[1], width: r[2], height: r[3])
    k.minimumFrameInterval = CMTime(seconds: 0.5 / fps, preferredTimescale: 100_000)   // dokładnie 1/fps gubi klatki, które system odda o włos później
    k.queueDepth = 4
    k.showsCursor = false
    k.preservesAspectRatio = false   // piksel ma leżeć dokładnie tam, gdzie wskazuje rachunek, bez dosztukowanych czarnych pasów
    k.ignoreShadowsSingleWindow = true
    k.pixelFormat = kCVPixelFormatType_32BGRA
    let s = SCStream(filter: filtr, configuration: k, delegate: oko)
    try s.addStreamOutput(oko, type: .screen, sampleHandlerQueue: DispatchQueue(label: "oko", qos: .userInteractive))
    try await s.startCapture()
    oko.strumien = s
}

Task {
    do { try await wlacz() } catch { koniec("obraz się nie włączył: \((error as NSError).code) \(error.localizedDescription)") }
}
Thread.detachNewThread {
    while let linia = readLine() {
        let c = linia.split(separator: " ")
        if c.first == "czytaj" { czytanie.async { czytaj(c, z: pamiec) } }
    }
    Task { try? await oko.strumien?.stopCapture(); exit(0) }
    Thread.sleep(forTimeInterval: 0.5)
    exit(0)
}
RunLoop.main.run()
