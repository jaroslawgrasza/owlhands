// Mikrofon i głośnik w jednym silniku. Tylko wtedy macOS wie, co właśnie gra, i odejmuje to od mikrofonu: Sowa nie słyszy samej siebie,
// a Ty możesz jej przerwać w pół słowa. Gdy usuwanie echa nie ruszy, mikrofon milczy, póki ona mówi. Przerwać się wtedy nie da, ale nie gada ze sobą.

import AVFoundation

final class Dzwiek: @unchecked Sendable {
    static let doOmnio = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: 16000, channels: 1, interleaved: true)!

    let kolejka = Kolejka()
    private var silnik = AVAudioEngine()
    private(set) var bezEcha = false
    private(set) var czemu = ""                    // dlaczego usuwanie echa nie ruszyło; stderr przepada przy restarcie Sowy
    private var cichoDo = 0.0
    private let naDzwiek: (Data) -> Void
    private let naBlad: (String) -> Void
    var naGotowe: () -> Void = {}
    private var starty: [Double] = []
    private var pilnuje: NSObjectProtocol?

    init(naDzwiek: @escaping (Data) -> Void, naBlad: @escaping (String) -> Void) { self.naDzwiek = naDzwiek; self.naBlad = naBlad }

    private var teraz: Double { ProcessInfo.processInfo.systemUptime }

    func wlacz() throws {
        // Wyjątku z AVAudioEngine Swift nie złapie, program pada. Sowa uruchamia go wtedy drugi raz z „--bez-echa” (rozmowa.Glos).
        guard !CommandLine.arguments.contains("--bez-echa") else {
            czemu = "poprzedni start padł"
            return try uruchom(zEchem: false)
        }
        do { try uruchom(zEchem: true) } catch {
            czemu = "\(error)"
            wylacz()
            try uruchom(zEchem: false)
        }
    }

    private func uruchom(zEchem: Bool) throws {
        silnik = AVAudioEngine()
        let mikrofon = silnik.inputNode
        if zEchem {
            try mikrofon.setVoiceProcessingEnabled(true)
            // Domyślnie macOS mocno przycisza wtedy wszystko inne, także muzykę, którą użytkownik właśnie włączył głosem.
            mikrofon.voiceProcessingOtherAudioDuckingConfiguration = .init(enableAdvancedDucking: false, duckingLevel: .min)
        }
        bezEcha = zEchem
        let mono = AVAudioFormat(standardFormatWithSampleRate: Kolejka.probkowanie, channels: 1)!
        let glosnik = AVAudioSourceNode(format: mono) { [kolejka] _, _, ile, lista in
            for b in UnsafeMutableAudioBufferListPointer(lista) {
                kolejka.graj(UnsafeMutableBufferPointer(start: b.mData?.assumingMemoryBound(to: Float.self), count: Int(ile)))
            }
            return noErr
        }
        silnik.attach(glosnik)
        silnik.connect(glosnik, to: silnik.mainMixerNode, format: mono)

        let format = mikrofon.outputFormat(forBus: 0)
        // Przy usuwaniu echa mikrofon i głośnik to jedno urządzenie i strona programu musi mieć po obu bokach to samo próbkowanie
        // (AVAudioIONode.h). Domyślne połączenie z głośnikiem zostaje przy 44,1 kHz, a mikrofon daje 48: silnik oddawał -10875.
        if zEchem, format.sampleRate > 0, let wyj = AVAudioFormat(standardFormatWithSampleRate: format.sampleRate, channels: 2) {
            silnik.connect(silnik.mainMixerNode, to: silnik.outputNode, format: wyj)
        }
        guard format.sampleRate > 0, format.channelCount > 0, let jeden = AVAudioFormat(standardFormatWithSampleRate: format.sampleRate, channels: 1),
              let zamiana = AVAudioConverter(from: jeden, to: Self.doOmnio) else { throw Blad(tr("nie widzę mikrofonu")) }
        mikrofon.installTap(onBus: 0, bufferSize: AVAudioFrameCount(format.sampleRate * 0.06), format: format) { [weak self] b, _ in self?.odbierz(b, jeden, zamiana) }
        pilnuje = NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: silnik, queue: .main) { [weak self] _ in self?.zmiana() }
        silnik.prepare()
        try silnik.start()
    }

    // Po usuwaniu echa mikrofon ma kilka kanałów, a gotowy głos jest w pierwszym.
    private func odbierz(_ b: AVAudioPCMBuffer, _ jeden: AVAudioFormat, _ zamiana: AVAudioConverter) {
        guard let dane = b.floatChannelData, let wejscie = AVAudioPCMBuffer(pcmFormat: jeden, frameCapacity: max(1, b.frameLength)) else { return }
        wejscie.frameLength = b.frameLength
        if kolejka.gra { cichoDo = teraz + 0.35 }
        let slucha = bezEcha || teraz > cichoDo
        for i in 0..<Int(b.frameLength) { wejscie.floatChannelData![0][i] = slucha ? dane[0][i * b.stride] : 0 }
        let ile = AVAudioFrameCount(Double(b.frameLength) * 16000 / jeden.sampleRate) + 32
        guard let wyjscie = AVAudioPCMBuffer(pcmFormat: Self.doOmnio, frameCapacity: ile) else { return }
        var oddane = false
        zamiana.convert(to: wyjscie, error: nil) { _, stan in
            stan.pointee = oddane ? .noDataNow : .haveData
            defer { oddane = true }
            return oddane ? nil : wejscie
        }
        if wyjscie.frameLength > 0 { naDzwiek(Data(bytes: wyjscie.int16ChannelData![0], count: 2 * Int(wyjscie.frameLength))) }
    }

    // Słuchawki doszły albo zniknęły: silnik staje i trzeba go złożyć na nowym urządzeniu. Samo włączenie usuwania echa też potrafi
    // wysłać tę wiadomość, ale silnik wtedy gra dalej i ruszanie go w kółko urwałoby rozmowę.
    private func zmiana() {
        let ten = silnik
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { [weak self] in
            guard let self, ten === self.silnik, !ten.isRunning else { return }
            self.odNowa()
        }
    }

    private func odNowa() {
        starty = starty.filter { teraz - $0 < 10 } + [teraz]
        guard starty.count <= 5 else { return naBlad(tr("urządzenie dźwiękowe ciągle się zmienia")) }
        wylacz()
        do { try wlacz() } catch { return naBlad((error as? Blad)?.opis ?? tr("mikrofon nie chce się włączyć")) }
        naGotowe()                                 // na nowym urządzeniu usuwanie echa mogło ruszyć albo przestać działać
    }

    func wylacz() {
        if let pilnuje { NotificationCenter.default.removeObserver(pilnuje) }
        pilnuje = nil
        silnik.inputNode.removeTap(onBus: 0)
        silnik.stop()
    }
}

struct Blad: Error { let opis: String; init(_ opis: String) { self.opis = opis } }
