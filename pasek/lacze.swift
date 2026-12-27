// Gniazdo Sowy (umowa w PROJEKT.md): JSON w liniach. Otwarte połączenie znaczy, że Sowa żyje, a jego koniec przychodzi sam,
// więc niczego nie trzeba odpytywać. Gdy gniazda nie ma, ikona czeka na zmianę w jego katalogu albo na start programu,
// a coraz rzadsze próby są tylko na wypadek, gdyby taka nowina zginęła.
import Foundation

final class Lacze {
    var naLinie: (Data) -> Void = { _ in }, naKoniec: () -> Void = {}
    private(set) var pid: pid_t = 0                      // od systemu, a nie z wiadomości: ikona może kiedyś musieć zakończyć ten proces
    var jest: Bool { fd >= 0 }

    private let gniazdo: String, katalog: String
    private var fd: Int32 = -1, odczyt: DispatchSourceRead?, bufor = Data()
    private var straz: DispatchSourceFileSystemObject?, zegar: Timer?, przerwa = Lacze.zaraz
    private static let zaraz = 0.25, najrzadziej = 600.0, najdluzszaLinia = 1 << 16

    init(gniazdo: String) {
        self.gniazdo = gniazdo
        katalog = (gniazdo as NSString).deletingLastPathComponent
    }

    func start() { pilnujKatalogu(); szukaj() }

    // Coś się zmieniło, więc sprawdzamy od razu i znowu gęsto.
    func szukaj() {
        przerwa = Self.zaraz
        sprobuj()
    }

    func wyslij(_ w: [String: Any]) {
        guard jest, var d = try? JSONSerialization.data(withJSONObject: w) else { return }
        d.append(10)
        if d.withUnsafeBytes({ send(fd, $0.baseAddress, $0.count, 0) }) != d.count { rozlacz() }
    }

    private func sprobuj() {
        zegar?.invalidate(); zegar = nil
        if !jest, !polacz() { odczekaj() }
    }

    private func odczekaj() {
        zegar?.invalidate()
        let z = Timer(timeInterval: przerwa, repeats: false) { [weak self] _ in self?.sprobuj() }
        z.tolerance = przerwa / 2
        RunLoop.main.add(z, forMode: .common)
        zegar = z
        przerwa = min(2 * przerwa, Self.najrzadziej)
    }

    private func polacz() -> Bool {
        var adres = sockaddr_un()
        adres.sun_family = sa_family_t(AF_UNIX)
        guard gniazdo.utf8.count < MemoryLayout.size(ofValue: adres.sun_path) else { return false }
        withUnsafeMutableBytes(of: &adres.sun_path) { $0.copyBytes(from: gniazdo.utf8) }
        let s = socket(AF_UNIX, SOCK_STREAM, 0)
        guard s >= 0 else { return false }
        var tak: Int32 = 1, kto = uid_t.max, grupa = gid_t.max
        _ = fcntl(s, F_SETFL, O_NONBLOCK)
        _ = fcntl(s, F_SETFD, FD_CLOEXEC)
        setsockopt(s, SOL_SOCKET, SO_NOSIGPIPE, &tak, socklen_t(MemoryLayout<Int32>.size))
        let wynik = withUnsafePointer(to: &adres) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { connect(s, $0, socklen_t(MemoryLayout<sockaddr_un>.size)) } }
        guard wynik == 0, getpeereid(s, &kto, &grupa) == 0, kto == geteuid() else { close(s); return false }
        var numer: pid_t = 0, ile = socklen_t(MemoryLayout<pid_t>.size)
        pid = getsockopt(s, SOL_LOCAL, LOCAL_PEERPID, &numer, &ile) == 0 ? numer : 0
        let r = DispatchSource.makeReadSource(fileDescriptor: s, queue: .main)
        r.setEventHandler { [weak self] in self?.czytaj() }
        r.setCancelHandler { close(s) }
        (fd, bufor, odczyt) = (s, Data(), r)
        r.resume()
        return true
    }

    private func czytaj() {
        var b = [UInt8](repeating: 0, count: 4096), n = 0
        repeat { n = read(fd, &b, b.count); if n > 0 { bufor.append(contentsOf: b[..<n]) } } while n > 0 && bufor.count < Self.najdluzszaLinia
        let koniec = n == 0 || n < 0 && errno != EAGAIN && errno != EINTR
        while jest, let k = bufor.firstIndex(of: 10) {
            let linia = Data(bufor[..<k])
            bufor = Data(bufor[(k + 1)...])
            przerwa = Self.zaraz                         // dopiero tu: kto przyjmuje połączenie i od razu je zrywa, tego pytamy coraz rzadziej
            naLinie(linia)
        }
        if koniec || bufor.count >= Self.najdluzszaLinia { rozlacz() }
    }

    private func rozlacz() {
        guard jest else { return }
        odczyt?.cancel()                                 // deskryptor zamyka dopiero cancel handler: wcześniej ktoś inny mógłby dostać ten sam numer
        (fd, pid, odczyt) = (-1, 0, nil)
        naKoniec()
        if !jest { odczekaj() }
    }

    private func pilnujKatalogu() {
        try? FileManager.default.createDirectory(atPath: katalog, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
        let k = open(katalog, O_EVTONLY | O_CLOEXEC)
        guard k >= 0 else { return }                     // zostają rzadkie próby
        let s = DispatchSource.makeFileSystemObjectSource(fileDescriptor: k, eventMask: [.write, .delete, .rename, .revoke], queue: .main)
        s.setEventHandler { [weak self, unowned s] in
            guard let self else { return }
            if s.data != .write {                        // katalog zniknął albo zmienił nazwę: pilnujemy tego, który jest teraz pod tą ścieżką
                s.cancel()
                DispatchQueue.main.asyncAfter(deadline: .now() + 1) { [weak self] in self?.pilnujKatalogu(); self?.szukaj() }
            } else if !self.jest { self.szukaj() }
        }
        s.setCancelHandler { close(k) }
        s.resume()
        straz = s
    }
}
