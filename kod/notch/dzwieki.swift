// Drewno, struna i sowie „hu”. Wszystko liczone, bez nagrań, więc każdy krok planu i każdy stopień suwaka ma swoją nutę.

import AVFoundation

enum Dzwiek: String { case stuk, klik, otworz, wyplyw, zamknij, swiatlo, ptaszek, pamiec, cofnij, leci, gul, pytanie, huhu }

enum Synteza {
    static let sr = 44100.0
    private static let skala: [Double] = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]
    private static func hz(_ k: Int) -> Double { 523.25 * pow(2, skala[min(10, max(0, k))] / 12) }
    private static func g(_ x: Double) -> Double { let t = min(1, max(0, x)); return t * t * (3 - 2 * t) }

    static func probki(_ n: Dzwiek, _ p: Int) -> [Float] {
        func licz(_ T: Double, _ f: (Double, Int) -> Double) -> [Float] {
            let ile = Int((T * sr).rounded(.up)), z = 0.006 * sr
            return (0..<ile).map { i in Float(f(Double(i) / sr, i) * min(1, Double(ile - i) / z)) }
        }
        func struna(_ t: Double, _ f: Double, _ gl: Double, _ z: Double) -> Double {
            guard t >= 0 else { return 0 }
            let a = 2 * Double.pi * f * t
            return gl * min(1, t / 0.004) * (exp(-t / z) * (sin(a) + 0.10 * sin(2 * a)) + 0.22 * exp(-t / 0.028) * sin(3.93 * a))
        }
        func slizg(_ t: Double, _ a: Double, _ b: Double, _ k: Double) -> Double { 2 * .pi * (b * t + (a - b) * k * (1 - exp(-t / k))) }
        func obw(_ t: Double, _ at: Double, _ z: Double) -> Double { t < 0 ? 0 : min(1, t / at) * exp(-max(0, t - at) / z) }
        var sz = 0.0
        func szum(_ i: Int, _ m: Double) -> Double { let q = sin(Double(i) * 12.9898 + 4.1) * 43758.5453; sz += m * ((q - floor(q)) * 2 - 1 - sz); return sz }
        func hu(_ t: Double, _ T: Double, _ a: Double, _ b: Double, _ gl: Double, _ i: Int) -> Double {
            guard t >= 0, t <= T else { return 0 }
            let f = slizg(t, a, b, T * 0.6)
            return g(t / 0.045) * g((T - t) / 0.09) * gl * (sin(f) + 0.16 * sin(2 * f) + 0.05 * sin(3 * f) + 0.5 * szum(i, 0.10))
        }
        func okno(_ t: Double, _ T: Double) -> Double { pow(sin(.pi * min(1, max(0, t / T))), 2) }
        let tau = 2 * Double.pi
        switch n {
        case .stuk: return licz(0.05) { t, _ in 0.42 * exp(-t / 0.007) * sin(tau * 310 * t) + 0.16 * exp(-t / 0.0018) * sin(tau * 1700 * t) }
        case .klik: return licz(0.06) { t, _ in 0.30 * exp(-t / 0.010) * sin(tau * 440 * t) + 0.10 * exp(-t / 0.002) * sin(tau * 2100 * t) }
        case .otworz: return licz(0.24) { t, i in 0.55 * okno(t, 0.22) * szum(i, 0.09) + 0.07 * obw(t, 0.03, 0.06) * sin(slizg(t, 240, 380, 0.05)) }
        case .wyplyw: return licz(0.62) { t, i in
            0.34 * obw(t, 0.03, 0.13) * sin(slizg(t, 135, 315, 0.11)) + 0.16 * obw(t - 0.15, 0.012, 0.07) * sin(slizg(max(0, t - 0.15), 300, 520, 0.04)) + 0.30 * okno(t, 0.45) * szum(i, 0.04) }
        case .zamknij: return licz(0.34) { t, i in 0.28 * obw(t, 0.012, 0.08) * sin(slizg(t, 340, 150, 0.07)) + 0.18 * exp(-t / 0.09) * szum(i, 0.05) }
        case .swiatlo: return licz(0.9) { t, _ in struna(t, hz(p), 0.15, 0.20) }
        case .ptaszek: return licz(0.8) { t, _ in struna(t, hz(3 + p), 0.11, 0.09) + struna(t - 0.075, hz(5 + p), 0.15, 0.19) }
        case .pamiec: return licz(1.5) { t, _ in [1, 3, 5, 8].enumerated().reduce(0) { $0 + struna(t - 0.065 * Double($1.offset), hz($1.element), 0.12, 0.20 + 0.07 * Double($1.offset)) } }
        case .cofnij: return licz(0.8) { t, _ in [6, 4, 2, 0].enumerated().reduce(0) { $0 + struna(t - 0.055 * Double($1.offset), hz($1.element), 0.12, 0.09 + 0.03 * Double($1.offset)) } }
        case .leci: return licz(0.8) { t, i in 0.42 * okno(t, 0.42) * szum(i, 0.05 + 0.45 * min(1, t / 0.42)) + struna(t - 0.26, hz(5), 0.11, 0.12) + struna(t - 0.34, hz(8), 0.13, 0.24) }
        case .gul: return licz(0.4) { t, _ in 0.42 * obw(t, 0.008, 0.045) * sin(slizg(t, 430, 140, 0.04)) + 0.34 * obw(t - 0.12, 0.010, 0.05) * sin(slizg(max(0, t - 0.12), 150, 360, 0.05)) }
        case .pytanie: return licz(0.62) { t, i in hu(t, 0.17, 349, 345, 0.20, i) + hu(t - 0.23, 0.32, 370, 466, 0.22, i) }
        case .huhu: return licz(1.15) { t, i in hu(t, 0.15, 392, 380, 0.22, i) + hu(t - 0.24, 0.15, 392, 380, 0.22, i) + hu(t - 0.50, 0.56, 400, 338, 0.26, i) }
        }
    }

    static func wav(_ s: [Float]) -> Data {
        var d = Data()
        func t(_ x: String) { d.append(Data(x.utf8)) }
        func l<T: FixedWidthInteger>(_ x: T) { withUnsafeBytes(of: x.littleEndian) { d.append(contentsOf: $0) } }
        t("RIFF"); l(UInt32(36 + s.count * 2)); t("WAVEfmt "); l(UInt32(16)); l(UInt16(1)); l(UInt16(1)); l(UInt32(sr)); l(UInt32(sr * 2)); l(UInt16(2)); l(UInt16(16)); t("data"); l(UInt32(s.count * 2))
        for x in s { l(Int16(max(-1, min(1, x)) * 32000)) }
        return d
    }
}

// Gra cicho i tylko wtedy, gdy ktoś coś robi albo Sowa ma coś do powiedzenia. Przełącznik „Dźwięki” ucisza wszystko.
final class Glosnik {
    private var gotowe: [String: Data] = [:], grajace: [AVAudioPlayer] = []
    var glosno: Float = 0.45

    func graj(_ n: Dzwiek, _ p: Int, po: Double) {
        let klucz = "\(n.rawValue)\(p)", dane = gotowe[klucz] ?? Synteza.wav(Synteza.probki(n, p))
        gotowe[klucz] = dane
        grajace.removeAll { !$0.isPlaying && $0.currentTime == 0 }
        guard grajace.count < 12, let g = try? AVAudioPlayer(data: dane) else { return }
        g.volume = glosno
        g.play(atTime: g.deviceCurrentTime + po)
        grajace.append(g)
    }
}
