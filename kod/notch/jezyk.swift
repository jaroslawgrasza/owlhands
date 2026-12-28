// Język użytkownika, ten sam co w jezyk.py. Owlhands podaje go w środowisku razem z folderem słowników, a uruchomione z niej programy to dziedziczą.
// Napis stoi w kodzie po polsku i sam jest kluczem w słowniku. Bez środowiska albo bez wpisu zostaje polski: lepszy obcy napis niż żaden.
// Ten plik budują też glos, patrzenie (przez dowiązanie) i pilnowanie, dlatego nie ma w nim niczego z ekranu.

import Foundation

enum Jezyk {
    static let nazwy: [(kod: String, nazwa: String)] = [("pl", "Polski"), ("en", "English"), ("es", "Español")] // każdy po swojemu: tak znajdzie się go także w obcym
    static var teraz: String = {
        let j = ProcessInfo.processInfo.environment["OWLHANDS_JEZYK"] ?? ""
        return nazwy.contains { $0.kod == j } ? j : "pl"
    }()
    static var cudzyslow: (otwiera: Character, zamyka: Character) { wg(pl: ("„", "”"), en: ("“", "”"), es: ("«", "»")) }

    fileprivate static let slownik: [String: [String: String]] = {
        guard let gdzie = ProcessInfo.processInfo.environment["OWLHANDS_SLOWNIKI"], let pliki = try? FileManager.default.contentsOfDirectory(atPath: gdzie) else { return [:] }
        return pliki.filter { $0.hasSuffix(".json") }.sorted().reduce(into: [:]) { w, plik in // w tej samej kolejności co Python, więc powtórzony wpis znaczy to samo
            guard let d = FileManager.default.contents(atPath: gdzie + "/" + plik), let q = try? JSONSerialization.jsonObject(with: d) as? [String: [String: String]] else { return }
            w.merge(q) { $1 }
        }
    }()
}

// Napis dla człowieka w jego języku. Pola po nazwie, bo w innym języku stoją w innej kolejności; to, co w nie wchodzi, nie jest już wzorem.
func tr(_ napis: String, _ pola: [String: Any] = [:]) -> String {
    let t = Jezyk.teraz == "pl" ? napis : Jezyk.slownik[napis]?[Jezyk.teraz] ?? napis
    guard !pola.isEmpty else { return t }
    var w = "", reszta = Substring(t)
    while let a = reszta.firstIndex(of: "{"), let b = reszta[a...].firstIndex(of: "}") {
        let pole = pola[String(reszta[reszta.index(after: a)..<b])]
        w += reszta[..<a] + (pole.map { "\($0)" } ?? String(reszta[a...b]))
        reszta = reszta[reszta.index(after: b)...]
    }
    return w + reszta
}

// To, co w każdym języku jest inne: lista słów, wzór, znak.
func wg<X>(pl: X, en: X, es: X) -> X { Jezyk.teraz == "en" ? en : Jezyk.teraz == "es" ? es : pl }

// „1,5” po polsku i hiszpańsku, „1.5” po angielsku.
func ulamek(_ x: Double, _ miejsc: Int = 1) -> String {
    String(format: "%.\(miejsc)f", x).replacingOccurrences(of: ".", with: wg(pl: ",", en: ".", es: ","))
}

// Liczba zapisana słowami strony albo modelu: „1,5”, a w obcym zapisie tysięcy także „1,234.5” i „1.234,5”.
func zNapisu(_ t: String) -> Double? {
    let tysiace = wg(pl: "", en: #"^-?\d{1,3}(,\d{3})+(\.\d+)?$"#, es: #"^-?\d{1,3}(\.\d{3})+,\d+$|^-?\d{1,3}(\.\d{3}){2,}$"#)
    let bez = !tysiace.isEmpty && t.range(of: tysiace, options: .regularExpression) != nil ? t.replacingOccurrences(of: wg(pl: "", en: ",", es: "."), with: "") : t
    return Double(bez.replacingOccurrences(of: ",", with: "."))
}
