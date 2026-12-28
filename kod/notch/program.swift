// Program mini aplikacji, czyli kod, który napisała Sowa. Mieszka na własnym wątku: tam powstaje, liczy i znika. Notch czeka na jego odpowiedź
// najwyżej kilka milisekund, więc zwykły program odpowiada w tej samej klatce, a ten, który musi pomyśleć (ruch w grze, sudoku, symulacja),
// nie zatrzyma ani oczu, ani krawędzi: do końca rachunku widać to, co było. Zapętlony przerywa się sam.

import AppKit
import JavaScriptCore

final class Program {
    enum Praca {
        case start(String, String?)                               // kod i zapisany stan
        case wejscie(String?, [Any], czlowiek: Bool, zapis: Bool) // co się stało; nic: sam zapis stanu
        case widok(Int)                                           // strona, którą widać teraz
        case rysuj([Any])
    }
    enum Prosba { case budzik(Int, F, raz: Bool), popros(String), pobierz(String, Int), pokaz, zamknij, dzwiek(String) }
    enum Ucho { case brak, miara(F), znak(String) }
    struct Wynik {
        var prosby: [Prosba] = [], bledy: [String] = [], ucho: Ucho?, stan: String?
        var widok: (wersja: Int, klocki: [[String: Any]])?, rysunek: [[Any]]?, trwalo = 0.0
    }
    static let zaDlugo = "Program liczył za długo i został przerwany."

    private let watek = Watek()
    deinit { watek.skoncz() }

    // Oddaje wynik od razu, gdy program zdąży. Gdy nie zdąży, wynik przyjdzie sam, na głównym wątku.
    func zrob(_ p: Praca, czekaj: Double, poCzasie: @escaping (Wynik) -> Void) -> Wynik? {
        let s = Skrytka()
        watek.dodaj { silnik in let w = silnik.zrob(p); if s.wloz(w) { DispatchQueue.main.async { poCzasie(w) } } }
        return s.wez(czekaj)
    }

    // Wynik odbiera ten, kto pierwszy: klatka, która na niego czeka, albo główny wątek, gdy program skończy po czasie.
    private final class Skrytka: @unchecked Sendable {
        private let zamek = NSLock(), znak = DispatchSemaphore(value: 0)
        private var wynik: Wynik?, spoznil = false
        func wloz(_ w: Wynik) -> Bool { zamek.lock(); defer { zamek.unlock() }; wynik = w; znak.signal(); return spoznil }
        func wez(_ ile: Double) -> Wynik? {
            if ile.isFinite { _ = znak.wait(timeout: .now() + ile) } else { znak.wait() }
            zamek.lock(); defer { zamek.unlock() }
            spoznil = wynik == nil
            return wynik
        }
    }

    // Prawdziwy wątek, a nie systemowa kolejka: tamte mają stos na pół megabajta i głębsza rekurencja (labirynt, sudoku) by się nie zmieściła.
    private final class Watek: @unchecked Sendable {
        private let zamek = NSCondition()
        private var prace: [(Silnik) -> Void] = [], koniec = false
        init() {
            let t = Thread { [self] in let s = Silnik(); while let p = nastepna() { autoreleasepool { p(s) } } }
            t.name = "mini aplikacja"; t.stackSize = 8 << 20; t.qualityOfService = .userInteractive; t.start()
        }
        func dodaj(_ p: @escaping (Silnik) -> Void) { zamek.lock(); prace.append(p); zamek.signal(); zamek.unlock() }
        func skoncz() { zamek.lock(); koniec = true; zamek.signal(); zamek.unlock() }
        private func nastepna() -> ((Silnik) -> Void)? {
            zamek.lock(); defer { zamek.unlock() }
            while prace.isEmpty, !koniec { zamek.wait() }
            return prace.isEmpty ? nil : prace.removeFirst()
        }
    }

    // Zapętlony program przerywa sam silnik. Funkcja jest w systemowym JavaScriptCore, tylko nie w jego nagłówku.
    static func limit(_ js: JSContext, _ s: Double) {
        typealias Ustaw = @convention(c) (OpaquePointer?, Double, UnsafeRawPointer?, UnsafeRawPointer?) -> Void
        guard let f = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "JSContextGroupSetExecutionTimeLimit") else { return }
        unsafeBitCast(f, to: Ustaw.self)(JSContextGetGroup(js.jsGlobalContextRef), s, nil, nil)
    }
}

// To, co istnieje tylko na wątku programu. Nikt inny tego nie dotyka, więc notch nigdy nie stanie przed zamkiem silnika.
private final class Silnik {
    private let js: JSContext
    private var most: JSValue!, w = Program.Wynik(), czlowiek = false // bieżąca praca

    init() {
        js = JSContext(virtualMachine: JSVirtualMachine())
        js.exceptionHandler = { [unowned self] _, e in w.bledy.append(Self.opisz(e)) }
        let prosi: @convention(block) (String, JSValue, JSValue) -> Void = { [unowned self] co, x, y in self.prosi(co, x, y) }
        js.setObject(prosi, forKeyedSubscript: "__sowa" as NSString)
        most = js.evaluateScript(Self.dziupelka)
        Program.limit(js, 0.6)
    }

    func zrob(_ p: Program.Praca) -> Program.Wynik {
        w = Program.Wynik(); let od = CACurrentMediaTime()
        switch p {
        case .start(let kod, let stan): start(kod, stan)
        case .wejscie(let co, let q, let kto, let zapis):
            if let co { czlowiek = kto; most.invokeMethod(co, withArguments: q); czlowiek = false; posluchajUcha() }
            if zapis, let t = most.invokeMethod("zapis", withArguments: [])?.toString(), t.count < 200_000, t != "undefined" { w.stan = t }
        case .widok(let mam): widok(mam)
        case .rysuj(let q): w.rysunek = dane(most.invokeMethod("rysuj", withArguments: q)) as? [[Any]]
        }
        w.trwalo = CACurrentMediaTime() - od
        return w
    }

    private func start(_ kod: String, _ stan: String?) {
        if let stan, let d = stan.data(using: .utf8), (try? JSONSerialization.jsonObject(with: d)) is [String: Any] { most.invokeMethod("stan", withArguments: [stan]); w.stan = stan }
        // Funkcje wolno zapisać dowolnie: function widok() {}, const widok = () => ... albo samo widok = ...
        let f = ["widok", "ucho", "dostaje"].map { "\($0): typeof \($0) === 'function' ? \($0) : null" }.joined(separator: ", ")
        let program = js.evaluateScript("(function () { " + kod + "\n;return { \(f), stan: () => stan }; })()")
        if w.bledy.isEmpty { most.invokeMethod("start", withArguments: [program as Any]) }
        if w.bledy.isEmpty { widok(0) }
        if w.bledy.isEmpty { posluchajUcha() }
    }
    private func widok(_ mam: Int) {
        guard let q = dane(most.invokeMethod("widok", withArguments: [mam])) as? [String: Any], let nr = q["wersja"] as? Int, let k = q["klocki"] as? [[String: Any]] else { return }
        w.widok = (nr, k)
    }
    private func posluchajUcha() {
        guard most.invokeMethod("maUcho", withArguments: [])?.toBool() == true else { w.ucho = .brak; return }
        guard let u = most.invokeMethod("ucho", withArguments: []) else { return }
        w.ucho = u.isNumber ? .miara(ogr(F(u.toDouble()))) : .znak(String((u.toString() ?? "").prefix(7)))
    }
    private func dane(_ q: JSValue?) -> Any? { q?.toString()?.data(using: .utf8).flatMap { try? JSONSerialization.jsonObject(with: $0) } }

    private func prosi(_ co: String, _ x: JSValue, _ y: JSValue) {
        guard w.prosby.count < 32 else { return }
        switch co {
        case "co", "za": w.prosby.append(.budzik(Int(x.toInt32()), F(y.toDouble()), raz: co == "za"))
        case "popros": if czlowiek { w.prosby.append(.popros(String((x.toString() ?? "").prefix(400)))) } // o nic nie prosi sama z siebie
        case "pobierz": w.prosby.append(.pobierz(x.toString() ?? "", Int(y.toInt32())))
        case "pokaz": w.prosby.append(.pokaz)
        case "zamknij": w.prosby.append(.zamknij)
        case "dzwiek": w.prosby.append(.dzwiek(x.toString() ?? ""))
        default: break
        }
    }
    private static func opisz(_ e: JSValue?) -> String {
        guard let e else { return "Nieznany błąd" }
        let t = e.toString() ?? "Nieznany błąd", wiersz = e.isObject ? e.forProperty("line")?.toInt32() ?? 0 : 0
        if t.contains("terminated") { return Program.zaDlugo }
        return wiersz > 0 ? "\(t) (wiersz \(wiersz))" : t
    }

    // Wszystko, co widzi program. Zwraca same dane, więc zły program psuje najwyżej własny widok.
    private static let dziupelka = """
    (function (g) {
      const n = g.__sowa, f = new Map(), strony = {}; let nr = 0, wersja = 0, p = {}, roz = [];
      delete g.__sowa;
      const zapisz = x => { f.set(++nr, x); return nr; }, wez = (i, raz) => { const x = f.get(i); if (raz) f.delete(i); return x; };
      const tekst = x => x === undefined || x === null ? '' : String(x);
      const element = (w, e) => (strony[w] || [])[e] || {}; // klik, który padł, zanim nowy widok wszedł na ekran, trafia w to, co było widać
      g.stan = {};
      g.co = (s, x) => n('co', zapisz(x), Number(s) || 1);
      g.za = (s, x) => n('za', zapisz(x), Number(s) || 0);
      g.popros = t => n('popros', tekst(t), 0);
      g.pobierz = (u, x) => n('pobierz', tekst(u), zapisz(x));
      g.pokaz = () => n('pokaz', '', 0);
      g.zamknij = () => n('zamknij', '', 0);
      g.dzwiek = t => n('dzwiek', tekst(t), 0);
      const [tysiace, przecinek, odCyfr] = \(wg(pl: "[String.fromCharCode(160), ',', 4]", en: "[',', '.', 4]", es: "['.', ',', 5]"));
      g.liczba = (x, m) => { // po polsku: 1 234,50
        let [a, b] = Math.abs(x).toFixed(m === undefined ? (Math.round(x * 100) % 100 ? 2 : 0) : m).split('.'), t = '';
        if (a.length >= odCyfr) while (a.length > 3) { t = tysiace + a.slice(-3) + t; a = a.slice(0, -3); }
        return (x < 0 ? '-' : '') + a + t + (b ? przecinek + b : '');
      };
      // Zapis z tablicy też działa: przycisk z własnym poleceniem albo funkcją, a suwak, licznik, przełącznik i wybór związane nazwą z polem w stan.
      const poSwojemu = y => {
        const po = typeof y.po === 'function' ? y.po : () => {};
        if (Array.isArray(y.przyciski) && y.przyciski.some(b => b && typeof b === 'object')) {
          const b = y.przyciski.map(x => x && typeof x === 'object' ? x : { napis: x }), j = b.findIndex(x => x.jasny || x.glowny);
          return { ...y, przyciski: b.map(x => tekst(x.napis ?? x.tekst ?? x.t)), jasny: y.jasny ?? (j < 0 ? undefined : j), po: i => {
            const x = b[i] || {}, f = [x.po, x.akcja, x.klik].find(f => typeof f === 'function');
            if (f) f(i); else if (x.polecenie) g.popros(x.polecenie); else po(i);
          } };
        }
        if (typeof y.wybor === 'string' && Array.isArray(y.opcje)) return { ...y, wybor: y.opcje, wartosc: g.stan[y.wybor] ?? y.wartosc, po: (t, i) => { g.stan[y.wybor] = y.opcje[i]; po(t, i); } };
        for (const k of ['suwak', 'licznik', 'przelacznik']) if (typeof y[k] === 'string') {
          const v = g.stan[y[k]] ?? y.wartosc ?? y.od ?? 0;
          return { ...y, [k]: k === 'przelacznik' ? !!v : Number(v) || 0, po: v => { g.stan[y[k]] = v; po(v); } };
        }
        return y;
      };
      return {
        start: x => { p = x || {}; },
        stan: s => { g.stan = JSON.parse(s); },
        zapis: () => JSON.stringify(p.stan ? p.stan() : g.stan) || '{}',
        maUcho: () => typeof p.ucho === 'function',
        ucho: () => { const u = p.ucho(); return typeof u === 'number' ? u : tekst(u); },
        dostaje: d => { if (typeof p.dostaje === 'function') p.dostaje(JSON.parse(d)); },
        obudz: (i, raz) => { const x = wez(i, raz); if (x) x(); },
        pobrane: (i, ok, t) => { let d = null; if (ok) { try { d = JSON.parse(t); } catch (e) { d = t; } } const x = wez(i, true); if (x) x(d); },
        widok: mam => { // mam: strona, którą widać teraz; e: numer elementu, po którym wraca się do jego funkcji
          const nowe = [];
          const czysc = w => (Array.isArray(w) ? w.flat(3) : [w]).filter(x => x !== null && x !== undefined && x !== false && x !== '').map(x => {
            const y = poSwojemu(typeof x === 'object' ? x : { tekst: String(x) }), q = {};
            for (const k in y) q[k] = k === 'wiersz' ? czysc(y[k]) : typeof y[k] === 'function' ? true : y[k];
            q.e = nowe.push(y) - 1;
            return q;
          });
          const t = JSON.stringify({ wersja: wersja + 1, klocki: czysc(p.widok ? p.widok() : []) });
          for (const w in strony) if (Number(w) !== mam) delete strony[w];
          strony[++wersja] = nowe;
          return t;
        },
        po: (w, e, ...a) => { const q = element(w, e); if (typeof q.po === 'function') q.po(...a); },
        dotyk: (w, e, x, y, co) => { const q = element(w, e); if (typeof q.dotyk === 'function') q.dotyk(x, y, co, ...(roz[e] || [])); },
        rysuj: (strona, e, w, h, dt, czas, x, y) => {
          roz[e] = [w, h];
          const r = [], q = element(strona, e), d = (...a) => { if (r.length < 900) r.push(a); };
          if (typeof q.rysuj === 'function') q.rysuj({ w, h, dt, czas, mysz: x === null ? null : { x, y },
            kolo: (x, y, r, k) => d('kolo', x, y, r, k), prostokat: (x, y, w, h, r, k) => d('prostokat', x, y, w, h, r, k),
            linia: (t, k, g) => d('linia', t, k, g), wielokat: (t, k) => d('wielokat', t, k),
            luk: (x, y, r, a, b, k, g) => d('luk', x, y, r, a, b, k, g), tekst: (t, x, y, s, k, gdzie) => d('tekst', tekst(t), x, y, s, k, gdzie),
            swiatlo: (x, y, j) => d('swiatlo', x, y, j), ptaszek: (x, y) => d('ptaszek', x, y) });
          return JSON.stringify(r);
        } };
    })(this)
    """
}
