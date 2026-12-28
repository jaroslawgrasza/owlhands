// Ukryta strona do dyżurów Refleksu. Zachowuje się jak zerka (ta sama wspólna pamięć, te same wiadomości), tylko zamiast okna na ekranie pokazuje stronę, której nikt nie widzi:
// okno leży daleko poza każdym monitorem, nie ma go w Docku, w Mission Control ani pod Command-Tab, a strona myśli, że jest zwykłą, widoczną kartą.
//
//   pilnuje PLIK strona ADRES x y szer wys W H FPS SYGNAŁY SCHOWEK      SCHOWEK: UUID miejsca na ciasteczka (osobnego od Safari) albo „-”: niczego nie pamięta
//
// Wejście, po linii: "czytaj nr x y szer wys" (jak zerka) albo JSON: {"t": "okno"|"punkt"|"fokus"|"klik"|"zapamietaj"|"nacisnij"|"klawisz"|"kolko"|"odswiez"|"pokaz"|"schowaj", "nr", ...}
// Wyjście: JSON. Zamknięte wejście kończy program.
import AppKit
import Vision
import WebKit

let A = CommandLine.arguments
if A.count == 3, A[1] == "usun", let u = UUID(uuidString: A[2]) {      // zapomina logowania i ciasteczka
    WKWebsiteDataStore.remove(forIdentifier: u) { b in exit(b == nil ? 0 : 1) }
    RunLoop.main.run(until: Date(timeIntervalSinceNow: 10)); exit(1)
}
func zle(_ s: String) -> Never { FileHandle.standardError.write(Data((s + "\n").utf8)); exit(2) }
let W = A.count >= 13 ? Int(A[8]) ?? 0 : 0, H = W > 0 ? Int(A[9]) ?? 0 : 0
guard W > 0, H > 0 else { zle("zle argumenty") }
let adres: URL = URL(string: A[3]) ?? URL(string: "about:blank")!
let plik = A[1], potoki = A[11].split(separator: ",").compactMap { Int32($0) }
let MIEJSC = 6, KROK = (W * H * 4 + 16383) & ~16383
let CO_ILE = 0.2, NAJRZADZIEJ = 5.0      // co tyle pyta stronę, czy coś się zmieniło, i co tyle patrzy mimo to: obrazu z wideo i z płótna strona nie zgłasza

let zamekWyjscia = NSLock()
func powiedz(_ d: [String: Any]) {
    guard let j = try? JSONSerialization.data(withJSONObject: d) else { return }
    zamekWyjscia.lock(); FileHandle.standardOutput.write(j + Data("\n".utf8)); zamekWyjscia.unlock()
}
func teraz() -> Double { Double(clock_gettime_nsec_np(CLOCK_UPTIME_RAW)) / 1e9 }      // ten sam zegar, co perf_counter w Pythonie

// ---- wspólna pamięć ----
let fd = open(plik, O_RDWR | O_CREAT | O_TRUNC, 0o600)
guard fd >= 0, ftruncate(fd, off_t(16384 + MIEJSC * KROK)) == 0, let pamiec = mmap(nil, 16384 + MIEJSC * KROK, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0), pamiec != MAP_FAILED else { exit(3) }
for (i, v) in [UInt32(0x314B525A), UInt32(W), UInt32(H), UInt32(MIEJSC)].enumerated() { pamiec.storeBytes(of: v, toByteOffset: i * 4, as: UInt32.self) }
for p in potoki { _ = fcntl(p, F_SETFL, O_NONBLOCK) }
signal(SIGPIPE, SIG_IGN)
var numer: UInt64 = 0
var ostatni: CGImage?

func klatka(_ o: CGImage, _ kiedy: Double) {
    let n = numer + 1, i = Int(n % UInt64(MIEJSC)), opis = 64 + i * 64
    pamiec.storeBytes(of: UInt64(0), toByteOffset: opis, as: UInt64.self)
    let info = CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
    guard let c = CGContext(data: pamiec + 16384 + i * KROK, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: info) else { return }
    c.draw(o, in: CGRect(x: 0, y: 0, width: W, height: H))
    pamiec.storeBytes(of: kiedy, toByteOffset: opis + 8, as: Double.self)
    pamiec.storeBytes(of: teraz(), toByteOffset: opis + 16, as: Double.self)
    pamiec.storeBytes(of: n, toByteOffset: opis, as: UInt64.self)
    pamiec.storeBytes(of: n, toByteOffset: 16, as: UInt64.self)
    numer = n; ostatni = o
    var b = n
    for p in potoki { _ = write(p, &b, 8) }
    if n == 1 { powiedz(["t": "patrzy"]) }
}

// ---- strona ----
final class Okno: NSWindow {
    override var canBecomeKey: Bool { widoczne }          // ukryte nigdy nie zabierze klawiatury
    override var canBecomeMain: Bool { widoczne }
    var widoczne = false
}
let SWIAT = WKContentWorld.world(name: "owlhands")          // osobny świat: strona nie widzi naszych funkcji ani ich nie podmieni
let SKRYPT = """
(() => {
  if (window !== window.top) return;
  let zmian = Math.floor(performance.timeOrigin);     // nie od zera: po odświeżeniu licznik nie może wyglądać tak jak przed nim
  const bylo = () => { zmian++; };
  new MutationObserver(bylo).observe(document, {subtree: true, childList: true, attributes: true, characterData: true});
  for (const z of ["scroll", "resize", "load", "transitionend", "animationend", "input", "focusin"]) addEventListener(z, bylo, true);
  // Lista rozwijana, kalendarz i paleta barw otwierają osobne okienko systemu, a ono wyszłoby na ekran użytkownika. Ukryta strona daje im tylko fokus: opcję wybiera się wtedy, pisząc jej początek.
  let ukryta = true;
  const OKIENKO = "select,input[type=date],input[type=datetime-local],input[type=month],input[type=week],input[type=time],input[type=color],input[type=file]";
  const cel = e => { const c = e.composedPath()[0]; return ukryta && c && c.closest && c.closest(OKIENKO); };
  for (const z of ["mousedown", "click"]) addEventListener(z, e => { const c = cel(e); if (c) { e.preventDefault(); if (c.tagName === "SELECT") c.focus(); } }, true);
  addEventListener("keydown", e => { if (cel(e) && /^( |Enter|Arrow.*)$/.test(e.key)) e.preventDefault(); }, true);
  const POLE = e => e && (e.isContentEditable || e.tagName === "TEXTAREA" || e.tagName === "SELECT" || e.tagName === "INPUT" && !/^(button|submit|reset|checkbox|radio|image|range|color|file)$/i.test(e.type));
  const GUZIK = 'button,a[href],[role=button],[role=link],[role=menuitem],[role=tab],input[type=button],input[type=submit],input[type=reset],input[type=image],input[type=checkbox],input[type=radio],summary,select,label,[onclick]';
  const napis = e => {
    const po = (e.getAttribute("aria-labelledby") || "").split(/\\s+/).map(i => i && document.getElementById(i)).filter(Boolean).map(x => x.innerText).join(" ");
    return (e.getAttribute("aria-label") || po || (e.tagName === "INPUT" && /^(button|submit|reset)$/i.test(e.type) ? e.value : "") || (POLE(e) ? (e.labels && e.labels[0] && e.labels[0].innerText) || e.placeholder || e.name : "")
      || e.innerText || e.title || e.alt || (e.querySelector && e.querySelector("img[alt]") ? e.querySelector("img[alt]").alt : "") || "").replace(/\\s+/g, " ").trim().slice(0, 200);
  };
  // Wszystko, czym ten element się przedstawia: aria-label potrafi mówić „Joga, środa”, a na przycisku stoi „Zapisz się”
  const napisy = e => {
    const w = [e.getAttribute("aria-label"), e.tagName === "INPUT" ? e.value : "", POLE(e) ? "" : e.innerText, e.title, e.getAttribute("title"), e.alt, e.getAttribute("aria-description"),
      ...(e.getAttribute("aria-labelledby") || "").split(/\\s+/).concat((e.getAttribute("aria-describedby") || "").split(/\\s+/)).map(i => i && document.getElementById(i)).filter(Boolean).map(x => x.innerText),
      ...[...e.querySelectorAll("img[alt],[aria-label],[title],svg title")].slice(0, 20).flatMap(x => [x.alt, x.getAttribute("aria-label"), x.getAttribute("title"), x.tagName === "title" ? x.textContent : ""])];
    return [...new Set(w.filter(t => typeof t === "string").map(t => t.replace(/\\s+/g, " ").trim()).filter(Boolean))].map(t => t.slice(0, 2000));
  };
  // [napisy, dokąd prowadzi link, zakładka, wysyła formularz, pole do pisania, cudza ramka]: z tego refleks_strona.py wnosi, czy naciśnięcie do czegoś zobowiązuje
  const cechy = g => {
    const a = g.closest("a[href]"), wysyla = g.matches("button:not([type=button]):not([type=reset]),input[type=submit],input[type=image]") && !!g.form && (g.formMethod || g.form.method || "get").toLowerCase() !== "get";
    return [napisy(g), a ? (a.hasAttribute("onclick") || g.hasAttribute("onclick") ? "onclick:" : a.href) : "", g.matches("[role=tab],summary") && !a, wysyla, !!POLE(g), false];
  };
  const rola = e => POLE(e) ? "AXTextField" : e.matches("a[href],[role=link]") ? "AXLink" : e.matches("input[type=checkbox]") ? "AXCheckBox" : e.matches("input[type=radio]") ? "AXRadioButton" : e.matches("select") ? "AXPopUpButton" : "AXButton";
  const widac = (e, r) => r.width > 2 && r.height > 2 && r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth && getComputedStyle(e).visibility !== "hidden";
  let pamietany = null;
  const pod = (x, y) => {
    let e = document.elementFromPoint(x, y);
    while (e && e.shadowRoot && e.shadowRoot.elementFromPoint(x, y) && e.shadowRoot.elementFromPoint(x, y) !== e) e = e.shadowRoot.elementFromPoint(x, y);
    if (!e || e.tagName === "IFRAME") return e;
    const g = e.closest(GUZIK) || (POLE(e) ? e : null);
    if (g) return g;
    for (let k = e; k && k !== document.body; k = k.parentElement) if (k.tabIndex >= 0 || getComputedStyle(k).cursor === "pointer" && (!k.parentElement || getComputedStyle(k.parentElement).cursor !== "pointer")) return k;   // przycisk udawany zwykłym prostokątem
    return e;
  };
  // Wszystko, na co patrzył model: przycisk, jego wiersz (tak wysoko, aż jest w nim coś więcej niż sam przycisk), cała część strony, w której stoi (bez tykających zegarów), nagłówki, wybrane zakładki, pola na całej stronie i to, co wysłałby formularz.
  const odcisk = g => {
    const r = g.getBoundingClientRect(), moj = napis(g), f = g.form || g.closest("form");
    const znakow = e => (e.innerText || "").replace(/\\s+/g, " ").split(moj).join("").replace(/[^\\p{L}\\p{N}]/gu, "").length;
    const cechy = e => [...e.attributes].filter(a => a.name !== "class" && a.name !== "style").map(a => a.name + "=" + a.value);
    let w = g.closest("tr,li,article,[role=row],[role=listitem]") || g.parentElement || g;
    while (w !== document.body && w.parentElement && znakow(w) < 4) w = w.parentElement;
    if (znakow(w) < 4) return "";                                   // nic nie mówi, co to za przycisk: nie ma na co się zgodzić
    const czesc = g.closest("form,dialog,[role=dialog],section,fieldset,table,main,[role=main]") || document.body, pole = e => [e.name, e.type === "checkbox" || e.type === "radio" ? e.checked : e.value];
    const bezZegara = t => (t || "").replace(/\\d{1,2}:\\d{2}:\\d{2}/g, "");
    return JSON.stringify([location.href, moj, bezZegara(czesc.innerText), [...document.querySelectorAll("input,select,textarea")].map(pole), g.href || "", g.formAction || "", cechy(g), cechy(w), [r.left, r.top, r.width, r.height].map(Math.round), w.innerText,
      [...document.querySelectorAll("h1,h2,h3,h4,h5,h6,[role=heading],caption,th,legend,[role=dialog],dialog[open]")].map(e => e.innerText),
      [...document.querySelectorAll("[aria-selected=true],[aria-current],[aria-checked=true],[aria-pressed=true]")].map(e => e.innerText || e.getAttribute("aria-label")),
      f ? [f.action, f.method, ...[...f.elements].map(pole)] : []]);
  };
  window.__owl = {
    ukryta: v => { ukryta = v; },
    zmian: () => zmian,
    okno: () => {
      const w = [];
      for (const e of document.querySelectorAll(GUZIK + ",h1,h2,h3,h4,img[alt]," + 'input,textarea,[contenteditable=true]')) {
        if (w.length >= 400) break;
        const r = e.getBoundingClientRect();
        if (!widac(e, r)) continue;
        const n = napis(e);
        if (n) w.push([n, e.matches("h1,h2,h3,h4") ? "AXHeading" : e.tagName === "IMG" ? "AXImage" : rola(e), [r.left, r.top, r.right, r.bottom]]);
      }
      return {elementy: w, tekst: (document.body ? document.body.innerText : "").slice(0, 60000), adres: location.href, wczytana: document.readyState === "complete"};
    },
    punkt: (x, y) => {
      const g = pod(x, y);
      if (!g) return ["", "", [[], "", false, false, false, false]];
      if (g.tagName === "IFRAME") return ["AXButton", "ramka " + (g.title || g.src || ""), [[], "", false, false, false, true]];      // co jest w cudzej ramce, nie wiadomo
      return [g.matches(GUZIK) || POLE(g) ? rola(g) : "AXGroup", napis(g), cechy(g)];                      // bez nazwy znaczy: nie wiadomo, co to, więc dyżur tego nie naciska
    },
    wciaz: (x, y, co) => JSON.stringify(__owl.punkt(x, y)) === JSON.stringify(co),
    fokus: () => {
      let e = document.activeElement;
      while (e && e.shadowRoot && e.shadowRoot.activeElement) e = e.shadowRoot.activeElement;
      if (!e || e === document.body) return null;
      if (e.tagName === "IFRAME") return {rola: "AXTextField", haslo: true, nazwa: "ramka", www: true, domyslny: "wyślij"};     // nie wiadomo, co tam jest: jak pole hasła, nic nie pisze
      const f = e.form, d = f && (f.querySelector("button:not([type=button]):not([type=reset]),input[type=submit],input[type=image]"));
      return {rola: rola(e), haslo: e.type === "password", nazwa: napis(e) || (POLE(e) ? "" : "wyślij"), www: true, domyslny: d && napis(d) || (f || POLE(e) ? "wyślij" : "")};   // Enter w polu bez przycisku też wysyła
    },
    // Zgoda jest na ten przycisk w tym wierszu, a nie na miejsce na ekranie. zapamietaj() bierze go przed pytaniem do modelu, a ten_sam() tuż przed kliknięciem mówi, czy nic się nie zmieniło.
    zapamietaj: (x, y) => {
      const g = pod(x, y);
      pamietany = g && (g.matches(GUZIK) || POLE(g)) ? [g, odcisk(g)] : null;
      return pamietany ? napis(g) : "";
    },
    ten_sam: (x, y, ostatni) => {
      const p = pamietany;
      if (ostatni) pamietany = null;
      return !!p && p[0].isConnected && !p[0].disabled && p[0].getAttribute("aria-disabled") !== "true" && pod(x, y) === p[0] && p[1] !== "" && odcisk(p[0]) === p[1];
    },
  };
})();
"""
let ust = WKWebViewConfiguration()
ust.websiteDataStore = UUID(uuidString: A[12]).map { WKWebsiteDataStore(forIdentifier: $0) } ?? .nonPersistent()
ust.preferences.inactiveSchedulingPolicy = .none             // bez tego strona, której nie widać, zwalnia zegary do jednego tyknięcia na sekundę albo staje
ust.mediaTypesRequiringUserActionForPlayback = .all
ust.userContentController.addUserScript(WKUserScript(source: SKRYPT, injectionTime: .atDocumentStart, forMainFrameOnly: true, in: SWIAT))
func przelacz(_ o: NSObject, _ nazwa: String, _ v: Bool) {   // te trzy przełączniki nie mają publicznych nazw; gdy ich zabraknie, dyżur działa dalej, tylko zegary strony mogą zwolnić
    let s = NSSelectorFromString(nazwa)
    if o.responds(to: s) { unsafeBitCast(o.method(for: s), to: (@convention(c) (NSObject, Selector, Bool) -> Void).self)(o, s, v) }
}
przelacz(ust.preferences, "_setHiddenPageDOMTimerThrottlingEnabled:", false)
przelacz(ust.preferences, "_setPageVisibilityBasedProcessSuppressionEnabled:", false)
let ramka = NSRect(x: 0, y: 0, width: W, height: H)
let widok = WKWebView(frame: ramka, configuration: ust)
przelacz(widok, "_setWindowOcclusionDetectionEnabled:", false)
widok.customUserAgent = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Safari/605.1.15"
let POZA = NSPoint(x: -30000, y: -30000)
let okno = Okno(contentRect: ramka, styleMask: [.borderless], backing: .buffered, defer: false)
okno.contentView = widok
okno.isReleasedWhenClosed = false
okno.collectionBehavior = [.ignoresCycle, .stationary, .fullScreenNone]
okno.hasShadow = false
okno.ignoresMouseEvents = true

func js(_ co: String, _ potem: @escaping (Any?) -> Void) {
    widok.evaluateJavaScript("window.__owl ? \(co) : null", in: nil, in: SWIAT) { w in
        if case .success(let v) = w { potem(v is NSNull ? nil : v) } else { potem(nil) }
    }
}

final class Straz: NSObject, WKNavigationDelegate, WKUIDelegate, NSWindowDelegate {
    var prob = 0
    var znowu: DispatchWorkItem?                          // jedna próba naraz: po nocy bez sieci nie może ruszyć ich sto
    func webView(_ w: WKWebView, didCommit n: WKNavigation!) { if okno.widoczne { js("window.__owl.ukryta(false)") { _ in } } }
    func webView(_ w: WKWebView, didFinish n: WKNavigation!) { prob = 0; if okno.widoczne { js("window.__owl.ukryta(false)") { _ in } }; znowu?.cancel(); znowu = nil; powiedz(["t": "wczytana", "adres": w.url?.absoluteString ?? ""]) }
    func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { zle(e) }
    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { zle(e) }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { powiedz(["t": "uwaga", "tekst": "strona padła i wczytuje się od nowa"]); wczytaj() }
    func zle(_ e: Error) {
        if (e as NSError).code == NSURLErrorCancelled { return }
        prob += 1
        powiedz(["t": "nie wczytana", "czemu": (e as NSError).code == NSURLErrorNotConnectedToInternet ? tr("nie ma internetu") : tr("strona się nie wczytała"), "prob": prob])
        znowu?.cancel()
        let z = DispatchWorkItem { [weak self] in self?.znowu = nil; if okno.widoczne { self?.zle(e) } else { wczytaj() } }      // użytkownik właśnie się loguje: nie zabiera mu strony
        znowu = z
        DispatchQueue.main.asyncAfter(deadline: .now() + min(300, 5 * pow(2, Double(min(prob, 8)))), execute: z)      // sieć potrafi zniknąć na noc: próbuje coraz rzadziej, ale nie przestaje
    }
    // tylko zwykłe strony: odnośnik do innego programu, pliku na dysku albo do pobrania nie ma tu czego szukać
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler d: @escaping @MainActor (WKNavigationActionPolicy) -> Void) {
        let s = a.request.url?.scheme?.lowercased() ?? ""
        d(!a.shouldPerformDownload && (["http", "https", "about", "blob", "data"].contains(s) || s == "file" && adres.isFileURL) ? .allow : .cancel)
    }
    func webView(_ w: WKWebView, decidePolicyFor r: WKNavigationResponse, decisionHandler d: @escaping @MainActor (WKNavigationResponsePolicy) -> Void) { d(r.canShowMIMEType ? .allow : .cancel) }
    func webView(_ w: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures f: WKWindowFeatures) -> WKWebView? {
        if a.targetFrame == nil, let u = a.request.url, a.navigationType == .linkActivated || okno.widoczne { w.load(URLRequest(url: u)) }     // nowe okno otwiera się w tym samym, a reklama, która wyskakuje sama, wcale
        return nil
    }
    // okienka strony: nikt ich nie zobaczy, więc nikt się na nic nie zgadza
    func webView(_ w: WKWebView, runJavaScriptAlertPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler k: @escaping @MainActor () -> Void) { powiedz(["t": "okienko", "rodzaj": "alert", "tekst": String(m.prefix(300))]); k() }
    func webView(_ w: WKWebView, runJavaScriptConfirmPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler k: @escaping @MainActor (Bool) -> Void) {
        guard okno.widoczne else { powiedz(["t": "okienko", "rodzaj": "confirm", "tekst": String(m.prefix(300))]); return k(false) }
        let a = NSAlert(); a.messageText = m; a.addButton(withTitle: "OK"); a.addButton(withTitle: tr("Anuluj")); k(a.runModal() == .alertFirstButtonReturn)
    }
    func webView(_ w: WKWebView, requestMediaCapturePermissionFor o: WKSecurityOrigin, initiatedByFrame f: WKFrameInfo, type t: WKMediaCaptureType, decisionHandler d: @escaping @MainActor (WKPermissionDecision) -> Void) { d(.deny) }
    func windowShouldClose(_ s: NSWindow) -> Bool { schowaj(); return false }
}
let straz = Straz()
widok.navigationDelegate = straz
widok.uiDelegate = straz
okno.delegate = straz

func wczytaj() {
    if adres.isFileURL { widok.loadFileURL(adres, allowingReadAccessTo: adres.deletingLastPathComponent()) } else { widok.load(URLRequest(url: adres)) }
}

// ---- pokazanie: tylko na życzenie użytkownika, żeby sam się zalogował ----
func pokaz() {
    guard !okno.widoczne else { return }
    NSApp.setActivationPolicy(.regular)
    okno.styleMask = [.titled, .closable, .miniaturizable]
    okno.title = tr("Dyżur: {strona}", ["strona": widok.url?.host ?? adres.host ?? ""])
    okno.widoczne = true
    okno.ignoresMouseEvents = false
    okno.setContentSize(ramka.size)
    okno.center()
    okno.makeKeyAndOrderFront(nil)
    NSApp.activate()
    js("window.__owl.ukryta(false)") { _ in }
}
func schowaj() {
    guard okno.widoczne else { return }
    okno.widoczne = false
    js("window.__owl.ukryta(true)") { _ in }
    okno.ignoresMouseEvents = true
    okno.styleMask = [.borderless]
    okno.setContentSize(ramka.size)
    okno.setFrameOrigin(POZA)
    NSApp.setActivationPolicy(.prohibited)
    powiedz(["t": "schowana", "adres": widok.url?.absoluteString ?? ""])
}

// ---- ruchy: prawdziwe zdarzenia, ale tylko do tej strony ----
func host(_ u: URL?) -> String { let h = u?.host?.lowercased() ?? ""; return h.hasPrefix("www.") ? String(h.dropFirst(4)) : h }
func mysz(_ t: NSEvent.EventType, _ x: Double, _ y: Double) {
    guard let e = NSEvent.mouseEvent(with: t, location: NSPoint(x: x, y: Double(H) - y), modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: okno.windowNumber, context: nil,
                                     eventNumber: Int(numer), clickCount: t == .mouseMoved ? 0 : 1, pressure: t == .leftMouseDown ? 1 : 0) else { return }
    switch t {
    case .leftMouseDown: widok.mouseDown(with: e)
    case .leftMouseUp: widok.mouseUp(with: e)
    case .leftMouseDragged: widok.mouseDragged(with: e)
    default: widok.mouseMoved(with: e)
    }
}
func klawisz(_ kod: UInt16, _ dol: Bool, _ znaki: String) {
    okno.makeFirstResponder(widok)
    guard let e = NSEvent.keyEvent(with: dol ? .keyDown : .keyUp, location: .zero, modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: okno.windowNumber, context: nil, characters: znaki,
                                   charactersIgnoringModifiers: znaki, isARepeat: false, keyCode: kod) else { return }
    if dol { widok.keyDown(with: e) } else { widok.keyUp(with: e) }
}
func kolko(_ x: Double, _ y: Double, _ ile: Int) {
    widok.evaluateJavaScript("(() => { let e = document.elementFromPoint(\(x), \(y)); while (e && !(e.scrollHeight > e.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(e).overflowY))) e = e.parentElement; (e || window).scrollBy(0, \(-ile)); })()", in: nil, in: SWIAT) { _ in }
}

// ---- patrzenie ----
var zmianWtedy = -1, zdjecieO = 0.0, robi = false, robiO = 0.0, zwinieteO = 0.0, adresWtedy = "", podanyAdres = ""
func popatrz() {
    if let a = widok.url?.absoluteString, a != podanyAdres { podanyAdres = a; powiedz(["t": "adres", "adres": a]) }
    if okno.widoczne && okno.isMiniaturized {      // zwinięte i zapomniane: dyżur nie może przez to stać
        if zwinieteO == 0 { zwinieteO = teraz() } else if teraz() - zwinieteO > 600 { zwinieteO = 0; schowaj() }
    } else { zwinieteO = 0 }
    if robi && teraz() - robiO < 15 { return }     // strona, która padła w trakcie zdjęcia, może nigdy go nie oddać
    js("window.__owl.zmian()") { v in
        let zmian = (v as? Int) ?? -2, a = widok.url?.absoluteString ?? ""
        if zmian == zmianWtedy && a == adresWtedy && teraz() - zdjecieO < NAJRZADZIEJ || robi && teraz() - robiO < 15 { return }
        robi = true; robiO = teraz()
        let u = WKSnapshotConfiguration(), od = teraz()
        u.rect = CGRect(x: 0, y: 0, width: W, height: H)
        u.snapshotWidth = NSNumber(value: Double(W) / Double(NSScreen.main?.backingScaleFactor ?? 1))
        widok.takeSnapshot(with: u) { o, _ in
            robi = false
            if let c = o?.cgImage(forProposedRect: nil, context: nil, hints: nil) { zmianWtedy = zmian; adresWtedy = a; zdjecieO = od; klatka(c, od) }
        }
    }
}

func napisy(_ nr: Int, _ x: Int, _ y: Int, _ szer: Int, _ wys: Int) {
    guard let o = ostatni, let c = o.cropping(to: CGRect(x: x, y: y, width: szer, height: wys)) else { return powiedz(["t": "napisy", "nr": nr, "napisy": [Any]()]) }
    DispatchQueue.global(qos: .userInitiated).async {
        let z = VNRecognizeTextRequest(); z.recognitionLevel = .accurate; z.usesLanguageCorrection = false
        try? VNImageRequestHandler(cgImage: c).perform([z])
        let w: [[Any]] = (z.results ?? []).compactMap { r in
            guard let k = r.topCandidates(1).first else { return nil }
            let b = r.boundingBox
            return [k.string, Double(x) + b.minX * Double(szer), Double(y) + (1 - b.maxY) * Double(wys), Double(x) + b.maxX * Double(szer), Double(y) + (1 - b.minY) * Double(wys), Double(k.confidence)]
        }
        powiedz(["t": "napisy", "nr": nr, "napisy": w])
    }
}

func najedz(_ x: Double, _ y: Double, _ potem: @escaping () -> Void) {
    if !okno.widoczne { mysz(.mouseMoved, x, y) }
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.06, execute: potem)
}
/// czy: to samo pytanie co przed wciśnięciem. Zdarza się przycisk, który zmienia się dopiero pod palcem: wtedy mysz zjeżdża z niego wciśnięta i kliknięcia nie ma.
func nacisnij(_ x: Double, _ y: Double, _ czy: String, _ potem: @escaping (Bool) -> Void) {
    mysz(.leftMouseDown, x, y)
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) { js(czy) { v in
        let tak = (v as? Bool) == true
        if tak { mysz(.leftMouseUp, x, y) } else { mysz(.leftMouseDragged, -9, -9); mysz(.leftMouseUp, -9, -9) }
        potem(tak)
    } }
}

func polecenie(_ l: String) {
    let c = l.split(separator: " ")
    if c.first == "czytaj", c.count == 6 { let n = c.dropFirst().compactMap { Int($0) }; if n.count == 5 { napisy(n[0], n[1], n[2], n[3], n[4]) }; return }
    guard let d = try? JSONSerialization.jsonObject(with: Data(l.utf8)) as? [String: Any], let t = d["t"] as? String else { return }
    let nr = d["nr"] as? Int ?? 0, x = d["x"] as? Double ?? 0, y = d["y"] as? Double ?? 0
    func oddaj(_ v: Any?) { powiedz(["t": "odp", "nr": nr, "odp": v ?? NSNull()]) }
    switch t {
    case "okno": js("window.__owl.okno()", oddaj)
    case "punkt": js("window.__owl.punkt(\(x), \(y))", oddaj)
    case "fokus": js("window.__owl.fokus()", oddaj)
    case "zapamietaj":                                        // mysz najpierw: po najechaniu strona potrafi pokazać inne przyciski, a model ma ocenić to, co jest teraz
        najedz(x, y) { zmianWtedy = -1; js("window.__owl.zapamietaj(\(x), \(y))", oddaj) }
    case "nacisnij":
        najedz(x, y) { js("window.__owl.ten_sam(\(x), \(y), false)") { v in          // sprawdzenie i klik w jednym kroku, bez powrotu do Pythona
            guard (v as? Bool) == true && !okno.widoczne && host(widok.url) == d["host"] as? String else { return oddaj(false) }
            nacisnij(x, y, "window.__owl.ten_sam(\(x), \(y), true)") { oddaj($0 ? true : nil) }      // zmiana dopiero po wciśnięciu: strona mogła już na nie zareagować, więc nie wiadomo
        } }
    case "klik":                                              // zwykły klik: tylko gdy pod spodem jest dalej dokładnie to, co refleks ocenił
        guard let co = d["co"], let j = try? JSONSerialization.data(withJSONObject: co), let co = String(data: j, encoding: .utf8) else { return }
        let czy = "window.__owl.wciaz(\(x), \(y), \(co))", nie = { powiedz(["t": "uwaga", "tekst": "nie kliknął: w tym miejscu jest już co innego"]) }
        najedz(x, y) { js(czy) { v in
            if (v as? Bool) == true && !okno.widoczne { nacisnij(x, y, czy) { if !$0 { nie() } } } else { nie() }
        } }
    case "mysz":
        guard !okno.widoczne else { return }                 // użytkownik właśnie sam jej używa
        let co = d["co"] as? String ?? ""
        mysz(co == "dol" ? .leftMouseDown : co == "gora" ? .leftMouseUp : co == "ciagnie" ? .leftMouseDragged : .mouseMoved, x, y)
    case "klawisz": if !okno.widoczne { klawisz(UInt16(d["kod"] as? Int ?? 0), d["dol"] as? Bool ?? false, d["znaki"] as? String ?? "") }
    case "kolko": if !okno.widoczne { kolko(x, y, d["ile"] as? Int ?? 0) }
    case "odswiez": if !okno.widoczne && straz.znowu == nil { if widok.url == nil { wczytaj() } else { widok.reload() } }      // gdy strona się nie wczytuje, czeka na najbliższą próbę
    case "wroc": wczytaj()
    case "pokaz": pokaz()
    case "schowaj": schowaj()
    default: break
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
okno.setFrameOrigin(POZA)
okno.orderBack(nil)
wczytaj()
Thread.detachNewThread {
    while let l = readLine() { DispatchQueue.main.async { polecenie(l) } }
    exit(0)
}
let zegar = Timer(timeInterval: CO_ILE, repeats: true) { _ in popatrz() }
RunLoop.main.add(zegar, forMode: .common)
app.run()
