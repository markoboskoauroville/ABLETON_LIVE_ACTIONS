// E16 MODES (v45, 14.12.2026): the OXI E16 in modes for Ableton Live. Marko, 14.12.2026: "It needs to work in different
// modes ... the first mode called Mixing ... please make an E16 special tab ... where I can see the device itself and I
// can switch it in the modes."
// The engine is the helper helpers/e16_modes.py (Remote Mode on USB1, the mode registry, Live through AbletonOSC's
// /live/mantra/e16/*), API 127.0.0.1:8976. This module starts it when ON, quits it when OFF (the E16 is then given back),
// and draws the device: a 4 x 4 of knobs, each with what it controls and Live's value, the mode and the bank.
import SwiftUI
import AppKit

let E16_API = "http://127.0.0.1:8976"

final class E16ModesModule: NSObject, LiveModule, ObservableObject {
    let id = "e16"
    let title = "E16 MODES"
    let about = "the OXI E16 in modes for Live: MIXING = columns are tracks 1-4, row 1 volume, row 2 pan, rows 3-4 for plugins"
    let defaultOn = true

    @Published var state: [String: Any] = [:]
    @Published var reachable = false
    private var timer: Timer?
    private var proc: Process?
    private var busy = false

    func setOn(_ on: Bool) {
        timer?.invalidate(); timer = nil
        if on {
            ensureEngine()
            let t = Timer(timeInterval: 0.25, repeats: true) { [weak self] _ in self?.poll() }
            RunLoop.main.add(t, forMode: .common); timer = t
        } else {
            E16ModesModule.post("/quit", [:])
            reachable = false; state = [:]
        }
    }
    /// the engine runs once (its own lock): started here when its API does not answer
    func ensureEngine() {
        E16ModesModule.get("/state") { [weak self] j in
            guard let self, j == nil else { return }
            let p = Process()
            p.executableURL = URL(fileURLWithPath: PYTHON)
            p.arguments = [SCRIPTS + "/e16_modes.py"]
            p.standardOutput = FileHandle.nullDevice; p.standardError = FileHandle.nullDevice
            do { try p.run(); self.proc = p; AppLog.write("e16: engine started, pid \(p.processIdentifier)") }
            catch { AppLog.write("e16: engine did not start: \(error)") }
        }
    }
    func poll() {
        guard !busy else { return }
        busy = true
        E16ModesModule.get("/state") { [weak self] j in
            guard let self else { return }
            self.busy = false
            let before = self.status()
            self.reachable = j != nil
            if let j { self.state = j }
            if self.status() != before { UMBRELLA.paint() }      // the section's head says it too (v46)
        }
    }
    func liveCame() {}
    func liveLeft() {}
    func hotkeys() -> [(Chord, () -> Void)] { [] }
    func menuItems() -> [NSMenuItem] {
        let i = NSMenuItem(title: "  E16: " + status(), action: nil, keyEquivalent: "")
        i.isEnabled = false
        return [i]
    }
    func settingsView() -> AnyView { AnyView(E16View(m: self)) }
    func status() -> String {
        guard reachable else { return "ENGINE STOPPED" }
        let mode = state["mode"] as? String ?? "?"
        return mode + ((state["connected"] as? Bool) == true ? " · E16" : " · NO E16")
    }

    func setMode(_ m: String) { E16ModesModule.post("/mode", ["mode": m]) { [weak self] in self?.poll() } }
    func bank(_ d: Int) { E16ModesModule.post("/bank", ["delta": d]) { [weak self] in self?.poll() } }

    static func get(_ path: String, _ done: @escaping ([String: Any]?) -> Void) {
        guard let u = URL(string: E16_API + path) else { done(nil); return }
        var r = URLRequest(url: u); r.timeoutInterval = 0.8
        URLSession.shared.dataTask(with: r) { d, _, _ in
            let j = d.flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] }
            DispatchQueue.main.async { done(j) }
        }.resume()
    }
    static func post(_ path: String, _ body: [String: Any], _ done: (() -> Void)? = nil) {
        guard let u = URL(string: E16_API + path) else { return }
        var r = URLRequest(url: u); r.httpMethod = "POST"; r.timeoutInterval = 2
        r.setValue("application/json", forHTTPHeaderField: "Content-Type")
        r.httpBody = try? JSONSerialization.data(withJSONObject: body)
        URLSession.shared.dataTask(with: r) { _, _, _ in DispatchQueue.main.async { done?() } }.resume()
    }
}

/// Live's track colour (0xRRGGBB)
func liveColour(_ c: Int) -> Color {
    Color(red: Double((c >> 16) & 255) / 255, green: Double((c >> 8) & 255) / 255, blue: Double(c & 255) / 255)
}

struct E16View: View {
    @ObservedObject var m: E16ModesModule
    var body: some View {
        let s = m.state
        let mode = s["mode"] as? String ?? "OFF"
        let modes = s["modes"] as? [String] ?? ["MIXING"]
        let knobs = s["knobs"] as? [[String: Any]] ?? []
        let first = s["first_track"] as? Int ?? 1
        let total = s["tracks_in_set"] as? Int ?? 0
        VStack(alignment: .leading, spacing: 10) {
            Head(t: "MODE")
            HStack(spacing: 4) {
                ForEach(modes, id: \.self) { name in
                    Word(text: name, on: name == mode) { m.setMode(name) }
                }
            }
            Small(text: s["about"] as? String ?? "")
            E16OwnerLine()
            Head(t: "THE E16")
            HStack(spacing: 10) {
                Word(text: "◀", on: first > 1) { m.bank(-1) }
                Text("TRACKS \(first)-\(first + 3)" + (total > 0 ? " OF \(total)" : ""))
                    .font(.system(size: 12, weight: .bold, design: .monospaced)).foregroundColor(.white)
                Word(text: "▶", on: first + 3 < total) { m.bank(1) }
                Spacer(minLength: 0)
                Text(m.reachable ? ((s["connected"] as? Bool) == true ? "E16 CONNECTED" : "E16 NOT FOUND") : "ENGINE STOPPED")
                    .font(.system(size: 10, weight: .bold, design: .monospaced))
                    .foregroundColor((s["connected"] as? Bool) == true ? GREEN : AMBER)
            }
            E16Device(knobs: knobs, title: s["title"] as? String ?? "", shift: (s["shift"] as? Bool) == true)
            E16FastLine(fast: s["fast"] as? [String: Any] ?? [:])
            Small(text: "On the E16: push a volume knob = 0 dB, push a pan knob = C; Shift + turn = fine. Shift + turn knob 16 = next / previous 4 tracks. Shift + push knob 2 = MIXING. Which app the E16 works in: the E16 badge at the upper left (left click = here, right click = lights).")
        }
    }
}

/// The device itself: its dark body, the screen line and the 4 x 4 knobs, each with its ring at Live's value.
struct E16Device: View {
    let knobs: [[String: Any]]
    let title: String
    let shift: Bool
    var body: some View {
        VStack(spacing: 8) {
            HStack {
                Text(title.isEmpty ? "-" : title.uppercased())
                    .font(.system(size: 12, weight: .bold, design: .monospaced)).foregroundColor(Color(white: 0.9))
                Spacer()
                if shift { Text("SHIFT").font(.system(size: 10, weight: .bold, design: .monospaced)).foregroundColor(AMBER) }
            }
            .padding(.horizontal, 10).padding(.vertical, 6)
            .background(RoundedRectangle(cornerRadius: 4).fill(Color.black))
            ForEach(0..<4, id: \.self) { row in
                HStack(spacing: 8) {
                    ForEach(0..<4, id: \.self) { col in
                        let i = row * 4 + col
                        E16Knob(k: i < knobs.count ? knobs[i] : [:], n: i + 1)
                    }
                }
            }
        }
        .padding(12)
        .background(RoundedRectangle(cornerRadius: 10).fill(Color(white: 0.13)))
        .overlay(RoundedRectangle(cornerRadius: 10).stroke(Color(white: 0.25), lineWidth: 1))
        .frame(maxWidth: 560)
    }
}

struct E16Knob: View {
    let k: [String: Any]
    let n: Int
    var body: some View {
        let what = k["what"] as? String ?? ""
        let text = k["text"] as? String ?? ""
        let value = k["value"] as? Double
        let bipolar = (k["bipolar"] as? Bool) == true
        let colour = (k["colour"] as? Int).map(liveColour) ?? Color(white: 0.3)
        let active = value != nil
        VStack(spacing: 4) {
            ZStack {
                Circle().trim(from: 0, to: 0.8).stroke(Color(white: 0.22), style: StrokeStyle(lineWidth: 5, lineCap: .round))
                    .rotationEffect(.degrees(126))
                if bipolar {
                    Circle().trim(from: 0.392, to: 0.408).stroke(Color(white: 0.55), style: StrokeStyle(lineWidth: 5))
                        .rotationEffect(.degrees(126))                               // the centre mark (C)
                }
                if let v = value {
                    let a = max(0, min(1, v)) * 0.8
                    Circle().trim(from: bipolar ? min(0.4, a) : 0, to: bipolar ? max(0.4, a) : a)
                        .stroke(colour, style: StrokeStyle(lineWidth: 5, lineCap: .round))
                        .rotationEffect(.degrees(126))
                }
                Circle().fill(Color(white: 0.08)).padding(9)
                Text("\(n)").font(.system(size: 9, weight: .bold, design: .monospaced)).foregroundColor(Color(white: 0.45))
            }
            .frame(width: 54, height: 54)
            Text(what.isEmpty ? "—" : what).lineLimit(1).truncationMode(.tail)
                .font(.system(size: 10, weight: .bold, design: .monospaced)).foregroundColor(active ? .white : GREY)
            Text(text.isEmpty ? " " : text)
                .font(.system(size: 11, weight: .bold, design: .monospaced)).foregroundColor(active ? colour : GREY)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 6)
        .background(RoundedRectangle(cornerRadius: 6).fill(Color(white: 0.16)))
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("knob \(n): \(what.isEmpty ? "unassigned" : what) \(text)")
    }
}

/// the E16 badge of this app: lit while the E16 works here; a click takes it and opens this tab (switching E16 MODES on)
struct ALABadge: View {
    @ObservedObject var u: Umbrella
    @ObservedObject var hub = E16Hub.shared
    var body: some View {
        let m = MODULES.first { $0.id == "e16" } as? E16ModesModule
        E16Badge(connected: m.map { ($0.state["connected"] as? Bool) == true || !hub.mine } ?? true, onTake: {
            if u.on["e16"] != true { u.setModule("e16", true) }
            u.tab = "e16"
            AppLog.write("e16: badge clicked, the E16 works here")
        })
    }
}

/// where the E16 works now (the badge's owner, kits/e16-badge)
struct E16OwnerLine: View {
    @ObservedObject var hub = E16Hub.shared
    var body: some View {
        HStack(spacing: 8) {
            Text(hub.mine ? "THE E16 WORKS HERE" : (hub.holder.map { "THE E16 WORKS IN " + $0.uppercased() } ?? "NOBODY HOLDS THE E16"))
                .font(.system(size: 11, weight: .bold, design: .monospaced)).foregroundColor(hub.mine ? GREEN : AMBER)
            if !hub.mine { Word(text: "TAKE IT HERE", on: false) { hub.claim() } }
        }
    }
}

/// v49: the fast path. Live's Control Surface "Mantra E16" takes every turn the moment it arrives (AbletonOSC waited for
/// Live's 100 ms tick). Green = Live answers through it; amber = not chosen in Live yet, with the one step to do.
struct E16FastLine: View {
    let fast: [String: Any]
    var body: some View {
        let on = (fast["live_script"] as? Bool) == true
        let med = fast["median_ms"] as? Double
        VStack(alignment: .leading, spacing: 2) {
            Text(on ? "FAST PATH ON" + (med != nil ? String(format: " · LIVE ANSWERS IN %.1f MS", med!) : "") : "FAST PATH OFF · TURNS GO THE SLOW WAY")
                .font(.system(size: 10, weight: .bold, design: .monospaced)).foregroundColor(on ? GREEN : AMBER)
            if !on {
                Small(text: "Once, in Live: Settings > Link, Tempo & MIDI > a free Control Surface = Mantra E16, Input = Mantra E16 Live, Output = None. Live lists it after its next start.")
            }
        }
    }
}
