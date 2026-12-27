// Od klatki do gestu. Tędy idzie i kamera, i nagranie w próbach. Klatka żyje tylko tutaj: nic jej nie zapisuje ani nie wysyła.

import AVFoundation
import Vision

final class Wzrok {
    private let prosba = VNDetectHumanHandPoseRequest()
    private var sledzenie = Sledzenie(), tempo = Tempo()
    private var klatek = 0

    struct Widok { var znaki: [Znak], odeszly: [Reka], dlon: CGPoint?, ms: Double, jasnosc: Double? } // dlon: gdzie w kadrze, 0-1

    init() { prosba.maximumHandCount = 2 }

    // Pierwsze użycie modelu potrafi trwać kilka sekund, więc niech minie, zanim zapali się kamera.
    func rozgrzej() {
        var b: CVPixelBuffer?
        CVPixelBufferCreate(nil, 1280, 720, kCVPixelFormatType_420YpCbCr8BiPlanarFullRange, [kCVPixelBufferIOSurfacePropertiesKey: [:]] as CFDictionary, &b)
        if let b { _ = dlonie(b) }
    }

    func klatka(_ t: Double, _ b: CVPixelBuffer) -> Widok? {
        guard tempo.bierz(t) else { return nil }
        let start = DispatchTime.now().uptimeNanoseconds
        let ds = dlonie(b)
        let ms = Double(DispatchTime.now().uptimeNanoseconds - start) / 1e6
        klatek += 1
        if !ds.isEmpty { tempo.bylaDlon(t) }
        let w = CGFloat(CVPixelBufferGetWidth(b)), h = CGFloat(CVPixelBufferGetHeight(b))
        let znaki = sledzenie.klatka(t, ds).map { z in var z = z; z.wielkosc /= h; return z }
        return Widok(znaki: znaki, odeszly: sledzenie.odeszly, dlon: ds.max { $0.rozmiar < $1.rozmiar }.map { CGPoint(x: $0.srodek.x / w, y: $0.srodek.y / h) },
                     ms: ms, jasnosc: klatek % 15 == 1 ? jasnosc(b) : nil)
    }

    private static let stawy: [[VNHumanHandPoseObservation.JointName]] = [
        [.thumbCMC, .thumbMP, .thumbIP, .thumbTip], [.indexMCP, .indexPIP, .indexDIP, .indexTip],
        [.middleMCP, .middlePIP, .middleDIP, .middleTip], [.ringMCP, .ringPIP, .ringDIP, .ringTip],
        [.littleMCP, .littlePIP, .littleDIP, .littleTip]]

    func dlonie(_ b: CVPixelBuffer) -> [Dlon] {
        try? VNImageRequestHandler(cvPixelBuffer: b, options: [:]).perform([prosba])
        let w = CGFloat(CVPixelBufferGetWidth(b)), h = CGFloat(CVPixelBufferGetHeight(b))
        return (prosba.results ?? []).compactMap { o in
            guard let p = try? o.recognizedPoints(.all), let n = p[.wrist], n.confidence > 0.3,
                  Self.stawy.dropFirst().allSatisfy({ (p[$0[0]]?.confidence ?? 0) > 0.3 }) else { return nil }
            func punkt(_ s: VNHumanHandPoseObservation.JointName) -> CGPoint { p[s].map { CGPoint(x: $0.location.x * w, y: $0.location.y * h) } ?? .zero }
            return Dlon(nadgarstek: punkt(.wrist), palce: Self.stawy.map { $0.map(punkt) },
                        pewne: Self.stawy.map { $0.allSatisfy { (p[$0]?.confidence ?? 0) > 0.3 } })
        }
    }

    // Średnia z rzadkiej siatki punktów. Mówi, czy gest zginął po ciemku.
    private func jasnosc(_ b: CVPixelBuffer) -> Double {
        guard CVPixelBufferIsPlanar(b) else { return -1 }
        CVPixelBufferLockBaseAddress(b, .readOnly); defer { CVPixelBufferUnlockBaseAddress(b, .readOnly) }
        guard let p = CVPixelBufferGetBaseAddressOfPlane(b, 0)?.assumingMemoryBound(to: UInt8.self) else { return -1 }
        let w = CVPixelBufferGetWidthOfPlane(b, 0), h = CVPixelBufferGetHeightOfPlane(b, 0), wiersz = CVPixelBufferGetBytesPerRowOfPlane(b, 0)
        var suma = 0, ile = 0
        for y in stride(from: 0, to: h, by: 40) { for x in stride(from: 0, to: w, by: 40) { suma += Int(p[y * wiersz + x]); ile += 1 } }
        return Double(suma) / Double(max(1, ile)) / 255
    }
}

func mediana(_ a: [Double]) -> Double? { a.isEmpty ? nil : a.sorted()[a.count / 2] }

protocol Zrodlo: AnyObject {
    var naKlatke: ((Double, CVPixelBuffer) -> Void)? { get set } // na własnej kolejce
    var naKoniec: ((String) -> Void)? { get set }                // na głównej, gdy źródło gaśnie samo
    func wlacz() throws
    func wylacz()
}

// Nagranie zamiast kamery, do prób.
final class Film: Zrodlo {
    var naKlatke: ((Double, CVPixelBuffer) -> Void)?
    var naKoniec: ((String) -> Void)?
    private let plik: URL, wCzasie: Bool
    private var stoj = false
    init(_ plik: URL, wCzasie: Bool) { self.plik = plik; self.wCzasie = wCzasie }

    func wylacz() { stoj = true }
    func wlacz() throws {
        let film = AVURLAsset(url: plik)
        Task.detached { [self] in
            guard let tor = try? await film.loadTracks(withMediaType: .video).first, let r = try? AVAssetReader(asset: film) else {
                await MainActor.run { naKoniec?("nie da się odczytać filmu") }; return
            }
            let wyj = AVAssetReaderTrackOutput(track: tor, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarFullRange])
            r.add(wyj); r.startReading()
            let start = Date()
            while !stoj, let k = wyj.copyNextSampleBuffer() {
                guard let b = CMSampleBufferGetImageBuffer(k) else { continue }
                let t = CMSampleBufferGetPresentationTimeStamp(k).seconds
                if wCzasie { let c = t - Date().timeIntervalSince(start); if c > 0 { try? await Task.sleep(nanoseconds: UInt64(c * 1e9)) } }
                naKlatke?(t, b)
            }
            await MainActor.run { naKoniec?("koniec filmu") }
        }
    }
}
