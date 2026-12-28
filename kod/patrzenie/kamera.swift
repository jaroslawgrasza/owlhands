// Kamera Maca. Zgaszona znaczy zamknięta: sesja jest rozbierana, więc gaśnie też zielona lampka.

import AVFoundation

struct Klopot: Error { let co: String; init(_ co: String) { self.co = co } }

final class Kamera: NSObject, Zrodlo, AVCaptureVideoDataOutputSampleBufferDelegate {
    var naKlatke: ((Double, CVPixelBuffer) -> Void)?
    var naKoniec: ((String) -> Void)?
    private let kolejka = DispatchQueue(label: "oko.klatki", qos: .userInitiated)
    private let ster = DispatchQueue(label: "oko.kamera", qos: .userInitiated) // start sesji potrafi trwać sekundy
    private var sesja: AVCaptureSession?
    private var pilnuje = [NSKeyValueObservation](), sluchacze = [NSObjectProtocol]()
    private let zamek = NSLock()
    private var _ostatnia = Date(), straznik: Timer?
    private var ostatnia: Date { get { zamek.withLock { _ostatnia } } set { zamek.withLock { _ostatnia = newValue } } }

    // Zawsze ta wbudowana: system potrafi sam podsunąć iPhone'a leżącego obok.
    static var wbudowana: AVCaptureDevice? {
        AVCaptureDevice.DiscoverySession(deviceTypes: [.builtInWideAngleCamera], mediaType: .video, position: .unspecified)
            .devices.first { !$0.isContinuityCamera }
    }

    // Najmniejszy kadr od 720 linii, z trzydziestoma klatkami, żeby w półmroku ruch się nie rozmazywał.
    // Najlepiej taki, w którym system nie dorysowuje balonów i kciuków po własnym rozpoznaniu gestu.
    static func format(_ k: AVCaptureDevice) -> AVCaptureDevice.Format? {
        func wymiary(_ f: AVCaptureDevice.Format) -> CMVideoDimensions { CMVideoFormatDescriptionGetDimensions(f.formatDescription) }
        return k.formats
            .filter { f in wymiary(f).height >= 720 && f.videoSupportedFrameRateRanges.contains { $0.minFrameRate <= 30 && $0.maxFrameRate >= 29.9 } }
            .min { a, b in
                (a.reactionEffectsSupported ? 1 : 0, Int(wymiary(a).width) * Int(wymiary(a).height)) < (b.reactionEffectsSupported ? 1 : 0, Int(wymiary(b).width) * Int(wymiary(b).height))
            }
    }

    func wlacz() throws {
        guard let k = Self.wbudowana else { throw Klopot(tr("nie widzę kamery Maca")) }
        guard !k.isSuspended else { throw Klopot(tr("klapa jest zamknięta")) }
        guard !k.isInUseByAnotherApplication else { throw Klopot(tr("kamery używa inny program")) }
        let s = AVCaptureSession(), wejscie = try AVCaptureDeviceInput(device: k), wyjscie = AVCaptureVideoDataOutput()
        wyjscie.videoSettings = [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarFullRange]
        wyjscie.alwaysDiscardsLateVideoFrames = true
        wyjscie.setSampleBufferDelegate(self, queue: kolejka)
        s.beginConfiguration()
        guard s.canAddInput(wejscie), s.canAddOutput(wyjscie) else { throw Klopot(tr("kamera nie chce się włączyć")) }
        s.addInput(wejscie); s.addOutput(wyjscie)
        s.commitConfiguration()
        sesja = s
        ostatnia = Date()
        pilnuje = [
            k.observe(\.isInUseByAnotherApplication, options: .new) { [weak self] _, z in if z.newValue == true { self?.zgas(tr("kamerę wziął inny program")) } },
            k.observe(\.isSuspended, options: .new) { [weak self] _, z in if z.newValue == true { self?.zgas(tr("klapa jest zamknięta")) } }]
        sluchacze = [
            NotificationCenter.default.addObserver(forName: AVCaptureSession.runtimeErrorNotification, object: s, queue: .main) { [weak self] _ in self?.zgas(tr("kamera przestała działać")) },
            NotificationCenter.default.addObserver(forName: AVCaptureDevice.wasDisconnectedNotification, object: k, queue: .main) { [weak self] _ in self?.zgas(tr("kamera zniknęła")) }]
        ster.async {
            // Na Macu sesja sama zmienia format przy starcie, chyba że trzyma się wtedy blokadę urządzenia.
            let trzyma = (try? k.lockForConfiguration()) != nil
            if trzyma, let f = Self.format(k) {
                k.activeFormat = f
                if let z = f.videoSupportedFrameRateRanges.first(where: { $0.minFrameRate <= 30 && $0.maxFrameRate >= 29.9 }) {
                    k.activeVideoMinFrameDuration = z.maxFrameRate <= 30.01 ? z.minFrameDuration : CMTime(value: 1, timescale: 30)
                }
            }
            s.startRunning()
            if trzyma { k.unlockForConfiguration() }
        }
        let t = Timer(timeInterval: 2, repeats: true) { [weak self] _ in
            guard let self else { return }
            if Date().timeIntervalSince(self.ostatnia) > 8 { self.zgas(tr("kamera nie podaje obrazu")) }
        }
        RunLoop.main.add(t, forMode: .common)
        straznik = t
    }

    func wylacz() {
        straznik?.invalidate(); straznik = nil
        pilnuje = []
        sluchacze.forEach(NotificationCenter.default.removeObserver); sluchacze = []
        guard let s = sesja else { return }
        sesja = nil
        ster.async {
            s.stopRunning()
            s.inputs.forEach(s.removeInput); s.outputs.forEach(s.removeOutput)
        }
    }

    private func zgas(_ czemu: String) {
        DispatchQueue.main.async { [weak self] in
            guard let self, self.sesja != nil else { return }
            self.wylacz()
            self.naKoniec?(czemu)
        }
    }

    func captureOutput(_ output: AVCaptureOutput, didOutput k: CMSampleBuffer, from connection: AVCaptureConnection) {
        ostatnia = Date()
        guard let b = CMSampleBufferGetImageBuffer(k) else { return }
        naKlatke?(CMSampleBufferGetPresentationTimeStamp(k).seconds, b)
    }
}
