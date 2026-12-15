// ABLETON ASSISTANT A1, the engine: everything apps/a1.lua did, in Swift (13.10.2026, Marko: "no more Lua, only Swift").
//   THE FILTER   an event tap between his hands and Live, active only while Live is in front and the key is addressed to
//                Live's own process, never while something that takes text has the focus; every override has its tick.
//   THE MEMORY   the insert point written to a .txt beside the set the moment it moves, put back when Live starts.
//   THE BLOBS    the clock of the insert point; the E16 MIDI monitor.
//   THE MARKERS  7 / 8 / 9, two ticked markers are the loop, I and O on the next transient's zero, L the loop.
// The settings are the Lua's own file, ~/.config/ableton-assistant-a1.json, kept key for key.
import AppKit
import ApplicationServices

let A1_CONF = URL(fileURLWithPath: NSHomeDirectory() + "/.config/ableton-assistant-a1.json")
let A1_OLD_CONF = URL(fileURLWithPath: NSHomeDirectory() + "/.config/live-keys.json")
let A1_FALLBACK = NSHomeDirectory() + "/.config/ableton-assistant-a1/positions"
let A1_POSTED: Int64 = 0xA1A1                      // our own keystrokes carry this, so the tap lets them through

// THE MAPPINGS (MEASURED 13-15.9.2026 in Live 12's menus): from the key he presses; to / tomods what Live gets; act what
// A1 does itself; menu the menu item pressed through accessibility; does / was what it does now, what it did before.
let A1_DEFAULT_MAPS: [[String: Any]] = [
    ["from": "1", "mods": [String](), "to": "-", "tomods": [String](), "blob": "zoom out", "does": "Zoom Out on the time ruler (Live's -)", "was": "nothing in Live's Arrangement"],
    ["from": "2", "mods": [String](), "to": "pad+", "tomods": [String](), "blob": "zoom in", "does": "Zoom In on the time ruler (Live's +)", "was": "nothing in Live's Arrangement"],
    ["from": "1", "mods": ["shift"], "to": "-", "tomods": ["alt"], "blob": "track lower", "does": "Lower the selected track (Live's Option−; v37: the main − key, Live ignores the keypad's)", "was": "Shift+1: nothing in the Arrangement (Option+Shift+1 is the Sample tab)"],
    ["from": "2", "mods": ["shift"], "to": "=", "tomods": ["alt"], "blob": "track higher", "does": "Raise the selected track (Live's Option+; v37: the main = key, Live ignores the keypad's)", "was": "Shift+2: nothing in the Arrangement (Option+Shift+2 is the Envelopes tab)"],
    ["from": "h", "mods": [String](), "to": "e", "tomods": ["cmd"], "blob": "split", "does": "Split at the selection (Live's ⌘E)", "was": "H: Optimize Arrangement Height (fit all tracks to the window)"],
    ["from": "f", "mods": ["cmd"], "to": "5", "tomods": ["cmd", "alt"], "only": "Browser", "types": true, "blob": "browser closed",
     "does": "With the browser shown: close it (Live's ⌘⌥5). With it hidden, ⌘F is Live's own: the browser opens on its search", "was": "⌘F: Search in Browser (still, when the browser is hidden)"],
    ["from": "f2", "mods": [String](), "to": "4", "tomods": ["cmd", "alt"], "blob": "device view", "does": "Device View shown, and hidden again: the devices, plug-ins, the chain (Live's ⌘⌥4)", "was": "F2: activate or deactivate track 2"],
    ["from": "f3", "mods": [String](), "to": "m", "tomods": ["cmd", "alt"], "blob": "mixer", "does": "Mixer shown, and hidden again (Live's ⌘⌥M)", "was": "F3: activate or deactivate track 3"],
    ["from": "f4", "mods": [String](), "to": "3", "tomods": ["cmd", "alt"], "blob": "clip view", "does": "Clip View shown, and hidden again (Live's ⌘⌥3)", "was": "F4: activate or deactivate track 4"],
    ["from": "7", "mods": [String](), "act": "prev-marker", "gets": "AbletonOSC: jump_to_prev_cue", "blob": "marker back", "does": "Jump the playhead back to the previous marker (Live's own Previous Locator)", "was": "7: nothing in Live (⌥7 is Help View)"],
    ["from": "8", "mods": [String](), "act": "locator", "menu": ["Create", ["Add Locator", "Delete Locator"]] as [Any], "gets": "Create › Add / Delete Locator", "blob": "locator",
     "does": "Add a marker at the playhead; standing on one, delete it (Live's Create › Add Locator, the transport's Set button)", "was": "8: nothing in Live's Arrangement"],
    ["from": "9", "mods": [String](), "act": "next-marker", "gets": "AbletonOSC: jump_to_next_cue", "blob": "marker on", "does": "Jump the playhead on to the next marker (Live's own Next Locator)", "was": "9: nothing in Live (⌘⌥7 is Help View; 9 is nothing)"],
    ["from": "down", "mods": [String](), "act": "next-transient", "gets": "the next transient, then AbletonOSC", "blob": "transient ▶", "does": "Put the insert point on the next transient to the right; nothing is marked", "was": "↓: Live moves the track selection down (it is on ⌘↓ now)"],
    ["from": "up", "mods": [String](), "act": "back-transient", "gets": "the previous transient, then AbletonOSC", "blob": "◀ transient", "does": "Put the insert point on the previous transient to the left; nothing is marked", "was": "↑: Live moves the track selection up (it is on ⌘↑ now)"],
    ["from": "down", "mods": ["cmd"], "act": "next-track", "gets": "AbletonOSC: selected_track", "blob": "track ▼", "does": "Select the next track down", "was": "⌘↓: nothing in Live's menus"],
    ["from": "up", "mods": ["cmd"], "act": "back-track", "gets": "AbletonOSC: selected_track", "blob": "track ▲", "does": "Select the previous track up", "was": "⌘↑: nothing in Live's menus"],
    ["from": "down", "mods": ["alt"], "act": "move-track-down", "gets": "the track header, dragged", "blob": "track moved down", "does": "Move the selected track down one place (its header is dragged past the track below, as your hand would)", "was": "⌥↓: nothing in Live's menus"],
    ["from": "up", "mods": ["alt"], "act": "move-track-up", "gets": "the track header, dragged", "blob": "track moved up", "does": "Move the selected track up one place (its header is dragged past the track above, as your hand would)", "was": "⌥↑: nothing in Live's menus"],
    ["from": "i", "mods": [String](), "act": "in-now", "gets": "AbletonOSC: loop_start / loop_length", "blob": "in", "does": "IN, as in an editing program: the loop brace's start jumps to where you are now (the playhead while it plays, the insert point when stopped); the OUT is kept", "was": "I: nothing in Live (⌘I is Insert Silence); until v27 I jumped to the next transient"],
    ["from": "o", "mods": [String](), "act": "out-now", "gets": "AbletonOSC: loop_start / loop_length, loop on", "blob": "out", "does": "OUT, as in an editing program: the loop brace's end jumps to where you are now and the loop turns on; the IN is kept", "was": "O: Playback › Metronome on or off (this key no longer toggles it); until v27 O jumped to the next transient"],
    ["from": "i", "mods": ["shift"], "act": "in-transient", "gets": "the next transient, then AbletonOSC", "blob": "transient in", "does": "IN at the next transient: the first transient to the right of the insert point, marked on its waveform's zero", "was": "⇧I: nothing in Live's menus (until v27 this was the I key)"],
    ["from": "o", "mods": ["shift"], "act": "out-transient", "gets": "the next transient, then AbletonOSC", "blob": "transient out", "does": "OUT at the next transient: the first transient to the right of the insert point, marked on its waveform's zero", "was": "⇧O: nothing in Live's menus (until v27 this was the O key)"],
    ["from": "loopstart", "mods": [String](), "act": "play-loop-start", "unbound": true, "gets": "AbletonOSC: loop on, the playhead to the loop's start, then Continue Playback", "blob": "play from loop start",
     "does": "Play from the loop's start: the loop turned on and the playhead put at its start (no key unless you give it one with CAPTURE; Space never does this by itself)", "was": "new in v31: until v30 Space did this whenever the insert point lay outside an active loop, which sent playback to the previous song"],
    ["from": "l", "mods": [String](), "act": "toggle", "menu": ["Edit", ["Deactivate Loop", "Activate Loop"]] as [Any], "gets": "Edit › Activate / Deactivate Loop", "blob": "loop", "does": "Turn Live's loop on, and off again (Live's own ⌘L, pressed through accessibility)", "was": "L: nothing in Live (⌘L is Deactivate Loop)"],
]
// a keystroke mapping's menu item, when Live has one (MEASURED 14.9.2026): pressed instead of the keystroke
let A1_MENU: [String: [String]] = ["-": ["View", "Zoom Out Time"], "pad+": ["View", "Zoom In Time"], "cmd e": ["Edit", "Split"],
    "cmd alt 5": ["View", "Browser"], "cmd alt 4": ["View", "Device View"], "cmd alt m": ["View", "Mixer"], "cmd alt 3": ["View", "Clip View"]]
let A1_FOLLOW: [Any] = ["Playback", "Move Insert Marker To Playhead"]
let A1_FONTS: [(key: String, name: String, normal: String, bold: String)] = [
    ("menlo", "Menlo", "Menlo-Regular", "Menlo-Bold"), ("monaco", "Monaco", "Monaco", "Monaco"),
    ("helvetica", "Helvetica Neue", "HelveticaNeue", "HelveticaNeue-Bold"), ("avenir", "Avenir Next", "AvenirNext-Regular", "AvenirNext-DemiBold"),
    ("futura", "Futura", "Futura-Medium", "Futura-Bold"), ("din", "DIN Alternate", "DINAlternate-Bold", "DINAlternate-Bold"),
    ("dincond", "DIN Condensed", "DINCondensed-Bold", "DINCondensed-Bold"), ("courier", "Courier New", "CourierNewPSMT", "CourierNewPS-BoldMT"),
    ("impact", "Impact", "Impact", "Impact"), ("copperplate", "Copperplate", "Copperplate", "Copperplate-Bold")]
let A1_SIZES: [Int] = [22, 30, 38, 48, 64]
let A1_DELTAS = ["sensitive": 0.12, "normal": 0.25, "strong": 0.45]
let A1_FLAGS: Set<String> = ["space", "follow", "openLast", "resume", "viaMenu", "blob", "midiBlob"]

func mapMods(_ m: [String: Any], _ k: String = "mods") -> [String] { (m[k] as? [String]) ?? [] }
func mapId(_ m: [String: Any]) -> String { (A1MODS.filter { mapMods(m).contains($0) } + ["\(m["from"] ?? "")"]).joined(separator: " ") }

struct A1Seen { var key = "", focus = "", did = "", at: Double = 0 }
struct A1Command { let path: [String]; let words: String; let key: String; let enabled: Bool }
struct A1Marker { let key: String; let name: String; let time: Double; let clock: String; let bars: String; let ticked: Bool; let role: String? }

final class A1Engine: ObservableObject {
    static var shared: A1Engine!
    @Published var tick = 0                       // the window redraws on it
    var conf: [String: Any] = [:]
    var on = false

    // the filter
    var tap: CFMachPort?, tapSource: CFRunLoopSource?, tapRetry: Timer?
    // v49 (15.12.2026): the tap lives on its own thread and run loop. On the main run loop every click and key of the whole
    // Mac waited for the main thread: measured avg 1358 ms, max 283 s, the Mac "stopped responding to clicks".
    var tapLoop: CFRunLoop?, tapWatch: Timer?, tapTrips: [Double] = [], tapOffUntil = 0.0
    let tapLock = NSLock()                             // the filter's state (byCode, held, typing) between the tap thread and main
    let axLock = NSLock()                              // Live's cached AX element and the focus cache
    var frontPid: pid_t = 0, frontIsLive = false       // the front app, kept by a notification: the tap never asks NSWorkspace
    var focusWarm: DispatchSourceTimer?
    var tapOK = false
    var lastClickAt = 0.0, playStartAt = 0.0, tapGapAt = 0.0   // his clicks in Live's arrangement, the play's start, a gap of the key tap (Transport.userMoved)
    var focusCache: (FocusReading, Double)?             // the last reading of where the keyboard focus is (KeyMode), and when
    var focusCosts: [Double] = []                      // milliseconds of each fresh reading, reported to the log every 100
    var modeWord = "COMMAND", modeWhy = ""             // shown in the A1 tab
    var shortcuts = ShortcutModel(rows: [])            // CUSTOM SHORTCUTS: his key per row (Shortcuts.swift)
    var shortcutsNote: String?
    var captureId: String?, captureUntil = 0.0, captureSwallow: Set<Int> = []
    var pendingKey: PendingKey?
    var launcherBox = false, launcherAt = 0.0           // Launcher (Mantra) announced its box (A1Shortcuts.swift)
    var stopHold: Double?                              // after a stop that planted nothing: the stop position, which is NOT his insert point
    var byCode: [Int: [[String: Any]]] = [:]
    var typing = false
    var held: Set<Int> = []
    var seen = A1Seen()
    var countSpace = 0, countKeys = 0
    var status = "", statusAt: Double = 0

    // Live
    var liveAX: AXUIElement?, liveAXPid: pid_t = 0
    let wire = A1Wire()
    var sampler: Timer?, fast: Timer?, hunt: Timer?
    var samplerPid: pid_t = 0
    var knownTitle: String?
    var launchUntil: Double = 0
    var lastLaunch = (at: 0.0, note: "")
    var tempo: Double?, numerator: Double?, tempoAt: Double = 0
    var playing = false
    var playingAt = 0.0                              // when `playing` was last read from Live (Transport.trusted)
    var files: [String: (path: String, at: Double, fallback: Bool)] = [:]
    var written: [String: Double] = [:], lastBeats: [String: Double] = [:]
    var posState = (title: "", note: "", at: 0.0)
    var restoring: (title: String, beats: Double, until: Double)?
    var lastWhy: String?

    // markers and the loop
    var cues: [OSC.Cue] = [], cuesAt: Double = 0
    var liveLoop: (on: Bool?, start: Double?, length: Double?) = (nil, nil, nil)
    var loopNote: String?
    var selectedTrack: Int?, numTracks: Int?
    var transientTask: Process?, transientAt: Double = 0
    var dragging = false
    var pythonFound: String?, pythonWhy: String?, pythonAt: Double = 0

    // Live's whole menu, read through accessibility
    var commands: [A1Command] = [], commandsPid: pid_t = 0, commandsWhy = "not read yet", readingMenus = false

    // the plates
    lazy var timeBlob: TimeBlob = {
        let b = TimeBlob(); b.screen = { [weak self] in self?.liveScreen() ?? a1TopLeft(NSScreen.main?.visibleFrame ?? .zero) }
        if let p = conf["blobPos"] as? [String: Any], let x = (p["x"] as? NSNumber)?.doubleValue, let y = (p["y"] as? NSNumber)?.doubleValue { b.pos = CGPoint(x: x, y: y) }
        b.moved = { [weak self] p in self?.setConf("blobPos", p.map { ["x": $0.x, "y": $0.y] }) }
        b.closed = { [weak self] in self?.setFlag("blob", false) }
        b.resized = { [weak self] s in self?.setConf("blobSize", Int(s)) }
        b.style(fontName(), CGFloat(intConf("blobSize", 30)))
        return b
    }()
    let midi = A1MIDI()
    lazy var e16: E16Blob = {
        let b = E16Blob(); b.screen = { [weak self] in self?.liveScreen() ?? a1TopLeft(NSScreen.main?.visibleFrame ?? .zero) }
        if let p = conf["midiBlobPos"] as? [String: Any], let x = (p["x"] as? NSNumber)?.doubleValue, let y = (p["y"] as? NSNumber)?.doubleValue { b.pos = CGPoint(x: x, y: y) }
        b.moved = { [weak self] p in self?.setConf("midiBlobPos", p.map { ["x": $0.x, "y": $0.y] }) }
        b.closed = { [weak self] in self?.setFlag("midiBlob", false) }
        b.cleared = { [weak self] in self?.midiClear() }
        b.resized = { [weak self] s in self?.conf["midiBlobW"] = Double(s.width); self?.conf["midiBlobH"] = Double(s.height); self?.save() }
        b.fontSize = CGFloat(intConf("midiBlobSize", 13))
        if let w = (conf["midiBlobW"] as? NSNumber)?.doubleValue, let h = (conf["midiBlobH"] as? NSNumber)?.doubleValue { b.fixed = CGSize(width: w, height: h) }
        return b
    }()
    var midiTimer: Timer?

    init() { A1Engine.shared = self; load() }

    // MARK: the settings

    // "follow" is the playback mode since 24.11.2026 (PlaybackMode.swift): ONE switch for Live, this app and the phone
    func flag(_ k: String) -> Bool { k == "follow" ? PlaybackMode.read() == "continue" : ((conf[k] as? Bool) ?? true) }
    func str(_ k: String, _ d: String) -> String { (conf[k] as? String) ?? d }
    func intConf(_ k: String, _ d: Int) -> Int { (conf[k] as? NSNumber)?.intValue ?? d }
    var maps: [[String: Any]] { get { (conf["maps"] as? [[String: Any]]) ?? [] } set { conf["maps"] = newValue } }
    func dict(_ k: String) -> [String: Any] { (conf[k] as? [String: Any]) ?? [:] }
    func setConf(_ k: String, _ v: Any?) { conf[k] = v; save() }
    func fontName() -> String {
        let f = A1_FONTS.first { $0.key == str("blobFamily", "menlo") } ?? A1_FONTS[0]
        return flag("blobBold") ? f.bold : f.normal
    }

    func load() {
        let fm = FileManager.default
        if !fm.fileExists(atPath: A1_CONF.path) && fm.fileExists(atPath: A1_OLD_CONF.path) { try? fm.moveItem(at: A1_OLD_CONF, to: A1_CONF) }
        var c = ((try? JSONSerialization.jsonObject(with: Data(contentsOf: A1_CONF))) as? [String: Any]) ?? [:]
        if !(c["maps"] is [Any]) { c = ["space": true, "follow": true, "openLast": true, "resume": true, "viaMenu": true, "blob": true,
                                        "unit": "minsec", "blobFamily": "menlo", "blobBold": true, "blobSize": 30, "midiBlob": false, "midiDevice": "",
                                        "midiLines": 12, "midiBlobSize": 13, "midiColour": "knob", "midiScene": "", "midiPage": 1,
                                        "loops": [String: Any](), "marks": [String: Any](), "transient": "normal", "removed": [String: Any](), "maps": A1_DEFAULT_MAPS] }
        for k in ["space", "follow", "openLast", "resume", "viaMenu", "blob"] where c[k] == nil { c[k] = true }
        if c["midiBlob"] == nil { c["midiBlob"] = false }
        if !(c["midiDevice"] is String) { c["midiDevice"] = "" }
        if ((c["midiLines"] as? NSNumber)?.intValue ?? -1) < 0 { c["midiLines"] = 12 }
        if ((c["midiBlobSize"] as? NSNumber)?.intValue ?? 0) < 9 { c["midiBlobSize"] = 13 }
        if (c["midiColour"] as? String) != "alternate" { c["midiColour"] = "knob" }
        if !(c["midiScene"] is String) { c["midiScene"] = "" }
        if ((c["midiPage"] as? NSNumber)?.intValue ?? 0) < 1 { c["midiPage"] = 1 }
        if !["minsec", "bars", "beats"].contains(c["unit"] as? String ?? "") { c["unit"] = "minsec" }
        if !A1_FONTS.contains(where: { $0.key == c["blobFamily"] as? String }) { c["blobFamily"] = "menlo" }
        if c["blobBold"] == nil { c["blobBold"] = true }
        if ((c["blobSize"] as? NSNumber)?.intValue ?? 0) < 10 { c["blobSize"] = 30 }
        for k in ["loops", "marks", "removed"] where !(c[k] is [String: Any]) { c[k] = [String: Any]() }     // an empty table may have been written as []
        if !["sensitive", "normal", "strong"].contains(c["transient"] as? String ?? "") { c["transient"] = "normal" }
        // the shipped mappings are fresh from this code every load; his tick (off) survives; his own additions stay
        var shipped: [String: [String: Any]] = [:]; for d in A1_DEFAULT_MAPS { shipped[mapId(d)] = d }
        var kept: [[String: Any]] = []
        for m in (c["maps"] as? [[String: Any]]) ?? [] {
            if var d = shipped[mapId(m)] { if let off = m["off"] { d["off"] = off }; kept.append(d) }
            else if m["act"] == nil { kept.append(m) }
        }
        let removed = (c["removed"] as? [String: Any]) ?? [:]
        for d in A1_DEFAULT_MAPS where removed[mapId(d)] == nil && !kept.contains(where: { mapId($0) == mapId(d) }) { kept.append(d) }
        c["maps"] = kept
        conf = c
        loadShortcutOverrides()
        index()
    }
    func save() {
        try? FileManager.default.createDirectory(at: A1_CONF.deletingLastPathComponent(), withIntermediateDirectories: true)
        if let d = try? JSONSerialization.data(withJSONObject: conf, options: [.prettyPrinted, .sortedKeys]) { try? d.write(to: A1_CONF) }
    }
    func index() {
        tapLock.lock(); defer { tapLock.unlock() }
        byCode = [:]
        shortcuts.rows = shortcutRows()
        shortcuts.overrides = shortcuts.overrides.filter { id, _ in shortcuts.rows.contains { $0.id == id } }
        for m in maps where (m["off"] as? Bool) != true {
            let unbound = (m["unbound"] as? Bool) == true
            var code: Int
            if unbound { guard let o = shortcuts.overrides[mapId(m)] else { continue }; code = o.code }      // a command with no key until he captures one
            else { guard let c = A1KEY["\(m["from"] ?? "")"] else { continue }; code = c }
            var mm = m
            if let o = shortcuts.overrides[mapId(m)] { code = o.code; mm["from"] = o.label; mm["mods"] = o.mods }      // his own key (CUSTOM SHORTCUTS)
            if mm["act"] != nil || mm["menu"] != nil || A1KEY["\(mm["to"] ?? "")"] != nil { byCode[code, default: []].append(mm) }
        }
    }
    func say(_ s: String) {
        if !Thread.isMainThread { DispatchQueue.main.async { self.say(s) }; return }      // the tap runs on its own thread (v49)
        status = s; statusAt = a1Time(); tick += 1; if s.hasPrefix("Space") || s.hasPrefix("stopped") || s == "playing" { AppLog.write("A1: " + s) } }

    // MARK: on and off

    func start() {
        guard !on else { return }
        on = true
        load()
        typing = false
        frontPid = NSWorkspace.shared.frontmostApplication?.processIdentifier ?? 0
        frontIsLive = NSWorkspace.shared.frontmostApplication?.bundleIdentifier == BUNDLE
        startTap()
        tapRetry = Timer.scheduledTimer(withTimeInterval: 2, repeats: true) { [weak self] _ in
            guard let self = self, self.tap == nil, a1Time() >= self.tapOffUntil else { return }
            self.startTap()
        }
        tapWatch = Timer.scheduledTimer(withTimeInterval: 5, repeats: true) { [weak self] _ in self?.watchTap() }
        startFocusWarm()
        watchLauncher()
        let nc = NSWorkspace.shared.notificationCenter
        nc.addObserver(self, selector: #selector(launched(_:)), name: NSWorkspace.didLaunchApplicationNotification, object: nil)
        nc.addObserver(self, selector: #selector(terminated(_:)), name: NSWorkspace.didTerminateApplicationNotification, object: nil)
        nc.addObserver(self, selector: #selector(switched(_:)), name: NSWorkspace.didActivateApplicationNotification, object: nil)
        if liveApp() != nil { samplerStart() }
        say("Ableton Assistant A1 is on")
    }
    func stop() {
        guard on else { return }
        on = false
        NSWorkspace.shared.notificationCenter.removeObserver(self)
        DistributedNotificationCenter.default().removeObserver(self)
        hunt?.invalidate(); hunt = nil
        samplerStop()
        tapRetry?.invalidate(); tapRetry = nil
        tapWatch?.invalidate(); tapWatch = nil
        focusWarm?.cancel(); focusWarm = nil
        stopTap()
        timeBlob.hide(); midiHide()
        say("off: every key is Live's own again")
    }
    func isLive(_ n: Notification) -> Bool { (n.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication)?.bundleIdentifier == BUNDLE }
    @objc func launched(_ n: Notification) {
        guard isLive(n) else { return }
        launchUntil = a1Time() + 180                   // Live scans its plug-ins first
        say(flag("openLast") ? "Live is starting: loading the last project" : "Live is starting")
        samplerStart(); knownTitle = nil
        if flag("openLast") { huntStart() }
    }
    @objc func terminated(_ n: Notification) { if isLive(n) { samplerStop() } }
    @objc func switched(_ n: Notification) {
        typing = false
        let a = n.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication
        frontPid = a?.processIdentifier ?? 0; frontIsLive = a?.bundleIdentifier == BUNDLE
    }            // a switch of app ends any typing

    // MARK: Live through accessibility

    func live() -> AXUIElement? {
        axLock.lock(); defer { axLock.unlock() }
        guard let app = liveApp() else { liveAX = nil; return nil }
        if liveAX == nil || liveAXPid != app.processIdentifier { liveAX = axBounded(AXUIElementCreateApplication(app.processIdentifier)); liveAXPid = app.processIdentifier }
        return liveAX
    }
    func menuItem(_ path: [Any]) -> (AXUIElement?, String) {
        guard let a = live() else { return (nil, "Live is not running") }
        guard var level = axEl(a, kAXMenuBarAttribute).map(axBounded) else { return (nil, "no menu bar") }
        for (i, step) in path.enumerated() {
            var found: AXUIElement?, near: AXUIElement?, wore = ""
            for it in axKids(level) {
                _ = axBounded(it)
                let title = axString(it, kAXTitleAttribute) ?? ""
                for name in a1Names(step) {
                    if title == name { found = it; wore = title; break }
                    if near == nil && title.hasPrefix(name) { near = it; wore = title }
                }
                if found != nil { break }
            }
            guard let f = found ?? near else { return (nil, "no menu item " + a1Names(step).joined(separator: " or ")) }
            if i == path.count - 1 { return (f, wore) }
            guard let sub = axKids(f).first.map(axBounded) else { return (nil, a1PathWords([step]) + " has no submenu") }
            level = sub
        }
        return (nil, "an empty path")
    }
    func pressMenu(_ path: [Any]) -> (Bool, String) {
        let (mi, wore) = menuItem(path)
        guard let m = mi else { return (false, wore) }
        if !axEnabled(m) { return (false, wore + " is greyed out") }
        if !axPress(m) { return (false, wore + " did not take the press") }
        return (true, wore)
    }
    func viewTicked(_ name: String) -> Bool { let (mi, _) = menuItem(["View", name]); return mi.flatMap { ax($0, "AXMenuItemMarkChar") } != nil }
    func menuEnabled(_ path: [Any]) -> Bool? { let (mi, _) = menuItem(path); return mi.map(axEnabled) }
    // what has the keyboard focus in Live: a field means he is typing, and every key is his own
    func focusRole() -> (String?, String?, Bool) {
        guard let a = live(), let el = axEl(a, kAXFocusedUIElementAttribute).map(axBounded) else { return (nil, nil, false) }
        let role = axString(el, kAXRoleAttribute), sub = axString(el, kAXSubroleAttribute)
        let editable: Set<String> = ["AXTextField", "AXTextArea", "AXComboBox", "AXSearchField"]
        if editable.contains(role ?? "") || editable.contains(sub ?? "") { return (role, sub, true) }
        var settable: DarwinBoolean = false
        let isStr = ax(el, kAXValueAttribute) is String
        AXUIElementIsAttributeSettable(el, kAXValueAttribute as CFString, &settable)
        return (role, sub, isStr && settable.boolValue)
    }
    func findAll(_ el: AXUIElement, _ role: String, _ label: String?, _ out: inout [AXUIElement], _ depth: Int) {
        if depth > 6 { return }
        for c in axKids(el) {
            _ = axBounded(c)
            if axString(c, kAXRoleAttribute) == role && (label == nil || (axString(c, kAXTitleAttribute) ?? axString(c, kAXDescriptionAttribute)) == label) { out.append(c) }
            findAll(c, role, label, &out, depth + 1)
        }
    }
    func inWindowAll(_ role: String, _ label: String?) -> [AXUIElement] {
        guard let a = live() else { return [] }
        var out: [AXUIElement] = []
        for w in (ax(a, kAXWindowsAttribute) as? [AXUIElement]) ?? [] { findAll(axBounded(w), role, label, &out, 1) }
        return out
    }
    func pressButton(_ title: String) -> (Bool, String) {
        guard let b = inWindowAll("AXButton", title).first else { return (false, "no AXButton \(title) in Live's window") }
        if !axEnabled(b) { return (false, title + " is greyed out") }
        return axPress(b) ? (true, "") : (false, title + " did not take the press")
    }
    func liveWindowTitle() -> String? {
        guard let a = live() else { return nil }
        for w in (ax(a, kAXWindowsAttribute) as? [AXUIElement]) ?? [] where axString(w, kAXSubroleAttribute) == kAXStandardWindowSubrole { return axString(w, kAXTitleAttribute) ?? "" }
        for k in [kAXMainWindowAttribute, kAXFocusedWindowAttribute] { if let w = axEl(a, k), axString(w, kAXSubroleAttribute) == kAXStandardWindowSubrole { return axString(w, kAXTitleAttribute) ?? "" } }
        return nil
    }
    // Live's screen, top-left coordinates, the visible part
    func liveScreen() -> CGRect {
        if let a = live(), let w = axEl(a, kAXMainWindowAttribute) ?? axEl(a, kAXFocusedWindowAttribute), let f = axFrame(w) {
            let c = CGPoint(x: f.midX, y: f.midY)
            for s in NSScreen.screens where a1TopLeft(s.frame).contains(c) { return a1TopLeft(s.visibleFrame) }
        }
        return a1TopLeft(NSScreen.main?.visibleFrame ?? .zero)
    }

    // LIVE'S WHOLE MENU, SEARCHED (15.9.2026): every command, with the key Live gives it
    func readMenus(force: Bool = false) {
        guard let app = liveApp() else { commandsWhy = "Live is not running"; tick += 1; return }
        if !force && commandsPid == app.processIdentifier && !commands.isEmpty { return }
        if readingMenus { return }
        readingMenus = true; commandsWhy = "reading Live's menu…"; tick += 1
        let pid = app.processIdentifier
        DispatchQueue.global().async {
            let root = AXUIElementCreateApplication(pid); AXUIElementSetMessagingTimeout(root, 1)
            var out: [A1Command] = []
            func walk(_ menu: AXUIElement, _ path: [String]) {
                for it in axKids(menu) {
                    guard let title = axString(it, kAXTitleAttribute), !title.isEmpty else { continue }
                    let here = path + [title]
                    if let sub = axKids(it).first, !axKids(sub).isEmpty { walk(sub, here); continue }
                    var key = ""
                    if let ch = axString(it, kAXMenuItemCmdCharAttribute), !ch.isEmpty {
                        let m = (ax(it, kAXMenuItemCmdModifiersAttribute) as? NSNumber)?.intValue ?? 0
                        var mods: [String] = []
                        if m & 1 != 0 { mods.append("shift") }; if m & 2 != 0 { mods.append("alt") }; if m & 4 != 0 { mods.append("ctrl") }; if m & 8 == 0 { mods.append("cmd") }
                        key = a1Chord(mods, ch.lowercased())
                    }
                    out.append(A1Command(path: here, words: here.joined(separator: " › "), key: key, enabled: axEnabled(it)))
                }
            }
            if let bar = axEl(root, kAXMenuBarAttribute) {
                for top in axKids(bar) { guard let t = axString(top, kAXTitleAttribute), t != "Apple", let m = axKids(top).first else { continue }; walk(m, [t]) }
            }
            DispatchQueue.main.async {
                self.readingMenus = false
                if out.isEmpty { self.commandsWhy = "Live gave no menu back" }
                else { self.commands = out; self.commandsPid = pid; self.commandsWhy = "\(out.count) commands, read \(a1Clock(a1Time()))" }
                self.tick += 1
            }
        }
    }

    // MARK: THE FILTER

    func startTap() {
        guard tap == nil else { return }
        // a look at the window while the Lua A1 still holds the keys: launched with --a1-no-tap, nothing is filtered
        if CommandLine.arguments.contains("--a1-no-tap") { status = "the key filter is off for this run (--a1-no-tap)"; return }
        var mask: CGEventMask = 0
        for t in [CGEventType.keyDown, .keyUp, .leftMouseDown, .rightMouseDown, .otherMouseDown] { mask |= 1 << t.rawValue }
        let cb: CGEventTapCallBack = { _, type, ev, _ in
            let e = A1Engine.shared!
            let t0 = DispatchTime.now().uptimeNanoseconds
            e.tapLock.lock()
            let r = e.filter(type, ev)
            let us = Double(DispatchTime.now().uptimeNanoseconds - t0) / 1000
            e.cbN += 1; e.cbSum += us; e.cbMax = max(e.cbMax, us)
            e.tapLock.unlock()
            return r
        }
        guard let t = CGEvent.tapCreate(tap: .cgSessionEventTap, place: .headInsertEventTap, options: .defaultTap, eventsOfInterest: mask, callback: cb, userInfo: nil) else { tapOK = false; return }
        let s = CFMachPortCreateRunLoopSource(nil, t, 0)
        // its OWN thread and run loop (v49): a busy or blocked main thread never holds up a click or a key of the Mac
        let ready = DispatchSemaphore(value: 0)
        var loop: CFRunLoop?
        let th = Thread {
            loop = CFRunLoopGetCurrent()
            CFRunLoopAddSource(loop, s, .commonModes)
            CGEvent.tapEnable(tap: t, enable: true)
            ready.signal()
            CFRunLoopRun()
        }
        th.name = "A1 key tap"; th.qualityOfService = .userInteractive; th.start()
        ready.wait()
        tap = t; tapSource = s; tapLoop = loop; tapOK = true; tick += 1
        AppLog.write("key tap installed (own thread)")
    }
    func stopTap() {
        tapStopping = true
        if let t = tap { CGEvent.tapEnable(tap: t, enable: false); CFMachPortInvalidate(t) }
        if let l = tapLoop { if let s = tapSource { CFRunLoopRemoveSource(l, s, .commonModes) }; CFRunLoopStop(l) }
        tap = nil; tapSource = nil; tapLoop = nil; tapOK = false
        tapStopping = false
    }
    /// THE SELF-WATCH (v49): macOS keeps the latency of every tap (CGGetEventTapList). Every 5 s the app reads its own; a
    /// minute's line in the log; an average over 5 ms switches the filter off for 30 s (a fresh tap after), three times in
    /// ten minutes = off until the app starts again. Every key and click of the Mac passes through this tap: it must be fast.
    func watchTap() {
        guard let t = tap else { return }
        var n: UInt32 = 0
        CGGetEventTapList(0, nil, &n)
        guard n > 0 else { return }
        var list = [CGEventTapInformation](repeating: CGEventTapInformation(), count: Int(n))
        CGGetEventTapList(n, &list, &n)
        let me = getpid()
        guard let info = list.first(where: { $0.tappingProcess == me && $0.enabled && $0.eventsOfInterest & (1 << CGEventType.leftMouseDown.rawValue) != 0 }) else { return }
        let avg = Double(info.avgUsecLatency) / 1000, mx = Double(info.maxUsecLatency) / 1000
        tapLock.lock(); let ev = cbN, own = ev > 0 ? cbSum / Double(ev) / 1000 : 0, ownMax = cbMax / 1000; cbN = 0; cbSum = 0; cbMax = 0; tapLock.unlock()
        tapChecks += 1
        lastTapLatency = (own, ownMax)
        if tapChecks % 12 == 0 || ownMax > 5 {
            AppLog.write(String(format: "key tap: own callback %d events avg %.3f ms max %.2f ms; macOS's figures avg %.1f ms max %.1f ms", ev, own, ownMax, avg, mx))
        }
        // the switch-off follows the callback's OWN time: macOS's figure counts from each event's time stamp, and one event
        // posted with an old stamp reads as seconds (seen 15.12.2026: one event, 1745 ms, while the callback took microseconds)
        if ev >= 3 && own > 5 {
            let now = a1Time()
            tapTrips = tapTrips.filter { now - $0 < 600 } + [now]
            CGEvent.tapEnable(tap: t, enable: false)
            stopTap()
            if tapTrips.count >= 3 {
                tapOffUntil = .infinity
                AppLog.write(String(format: "key tap SLOW (own avg %.1f ms, max %.1f ms) the third time in 10 min: the filter stays OFF until the app starts again", own, ownMax))
                say("the key filter is off: it was slowing the Mac (see the log)")
            } else {
                tapOffUntil = now + 30
                AppLog.write(String(format: "key tap SLOW (own avg %.1f ms, max %.1f ms): the filter is off for 30 s, then a fresh tap", own, ownMax))
                say("the key filter is off for 30 s: it was slowing the Mac")
            }
        }
    }
    var tapChecks = 0, tapStopping = false
    var cbN = 0, cbSum = 0.0, cbMax = 0.0              // the callback's own time (µs) since the last check, under tapLock
    var lastTapLatency: (Double, Double) = (0, 0)
    /// the focus reading kept warm off the tap (every 0.1 s while Live is in front), so a command key finds it ready
    func startFocusWarm() {
        let q = DispatchQueue(label: "A1 focus", qos: .userInitiated)
        let tm = DispatchSource.makeTimerSource(queue: q)
        tm.schedule(deadline: .now() + 0.5, repeating: 0.1, leeway: .milliseconds(20))
        tm.setEventHandler { [weak self] in
            guard let self = self, self.frontIsLive else { return }
            let r = self.readFocus(), now = a1Time()
            self.axLock.lock(); self.focusCache = r.map { ($0, now) }; self.axLock.unlock()
        }
        tm.resume(); focusWarm = tm
    }
    func note(_ key: String, _ focus: String, _ did: String) { seen = A1Seen(key: key, focus: focus, did: did, at: a1Time()) }
    func same(_ f: CGEventFlags, _ mods: [String]) -> Bool {
        f.contains(.maskCommand) == mods.contains("cmd") && f.contains(.maskAlternate) == mods.contains("alt")
            && f.contains(.maskControl) == mods.contains("ctrl") && f.contains(.maskShift) == mods.contains("shift")
    }
    func menuOf(_ m: [String: Any]) -> [Any]? {
        if let p = m["menu"] as? [Any] { return p }
        guard let to = m["to"] as? String else { return nil }
        return A1_MENU[(A1MODS.filter { mapMods(m, "tomods").contains($0) } + [to]).joined(separator: " ")]
    }
    // a keystroke of our own, marked so the tap lets it pass
    func post(_ mods: [String], _ key: String) {
        guard let code = A1KEY[key] else { return }
        for down in [true, false] {
            let e = CGEvent(keyboardEventSource: nil, virtualKey: CGKeyCode(code), keyDown: down)
            e?.flags = a1Flags(mods); e?.setIntegerValueField(.eventSourceUserData, value: A1_POSTED)
            if key.hasPrefix("pad") { e?.flags.insert(.maskNumericPad) }      // a keypad key says so, as the real keyboard does
            e?.post(tap: .cghidEventTap)
        }
    }
    func act(_ path: [Any]?, _ mods: [String], _ key: String, _ what: String, _ noKey: Bool, _ word: String) {
        DispatchQueue.main.async {
            if (self.flag("viaMenu") || noKey), let p = path {
                let (ok, why) = self.pressMenu(p)
                if ok { self.seen.did = what + ": " + a1PathWords(p) + " pressed"; self.say(word); return }
                if noKey { self.seen.did = what + ": " + a1PathWords(p) + " is not there (\(why)); nothing done"; self.say(word + ": not now (\(why))"); return }
                self.seen.did = what + ": " + a1PathWords(p) + " failed (\(why)), the keystroke instead"
            } else { self.seen.did = what + ": the keystroke " + a1Chord(mods, key) }
            self.say(word)
            self.post(mods, key)
        }
    }

    func filter(_ type: CGEventType, _ e: CGEvent) -> Unmanaged<CGEvent>? {
        let pass = Unmanaged.passUnretained(e)

        if type == .tapDisabledByTimeout || type == .tapDisabledByUserInput { if tapStopping { return pass }; tapGapAt = a1Time(); AppLog.write("key tap disabled by macOS (\(type == .tapDisabledByTimeout ? "timeout" : "user input"))"); if let t = tap { CGEvent.tapEnable(tap: t, enable: true); AppLog.write("key tap re-enabled") }; return pass }
        if type == .leftMouseDown || type == .rightMouseDown || type == .otherMouseDown {
            typing = false; launcherBox = false      // a click in Live ends the Launcher's box too
            axLock.lock(); focusCache = nil; axLock.unlock()
            if type == .leftMouseDown {             // v49: only recorded here; every look at it happens on the main queue
                let at = a1Time(), p = e.location, target = pid_t(e.getIntegerValueField(.eventTargetUnixProcessID))
                DispatchQueue.main.async { self.noteClick(at: at, p: p, target: target) }
            }
            return pass
        }

        if e.getIntegerValueField(.eventSourceUserData) == A1_POSTED { return pass }
        if let cid = captureId {                       // CAPTURE: the next key is the shortcut (15 s), and goes nowhere else
            if a1Time() > captureUntil { captureId = nil; DispatchQueue.main.async { self.tick += 1 } } else { return captureFilter(type, e, cid) }
        }
        let code = Int(e.getIntegerValueField(.keyboardEventKeycode))
        let maps = byCode[code]
        let isSpace = code == A1KEY["space"]!
        let f = e.flags
        let down = type == .keyDown
        if !down && held.remove(code) != nil { return nil }              // the keyUp goes the way its keyDown went (v37: for Space too)
        let ends = [A1KEY["return"]!, A1KEY["padenter"]!, A1KEY["escape"]!, A1KEY["tab"]!].contains(code)
        if down && (f.contains(.maskCommand) || f.contains(.maskControl)) { axLock.lock(); focusCache = nil; axLock.unlock() }   // a launcher or a search may open on this key: read the focus afresh
        let isRKey = code == A1KEY["r"]!
        if maps == nil && !isSpace && !ends && !isRKey { return pass }
        guard down else { return pass }
        guard frontIsLive, frontPid != 0 else { return pass }   // the front app from the notification, never NSWorkspace in the tap
        let target = e.getIntegerValueField(.eventTargetUnixProcessID)
        if target > 0 && pid_t(target) != frontPid { return pass }

        // WHICH BRANCH (v37, KeyRoute.swift, tested): a map wins only when code AND modifiers match; otherwise the key falls through
        // to its built-in handling. Until v36 any map on the code (his ⌥Space) returned the key to Live and Space was never decided.
        var mods: [String] = []
        if f.contains(.maskCommand) { mods.append("cmd") }; if f.contains(.maskAlternate) { mods.append("alt") }
        if f.contains(.maskControl) { mods.append("ctrl") }; if f.contains(.maskShift) { mods.append("shift") }
        let route = KeyRoute.route(isSpace: isSpace, isR: isRKey, isEnd: ends, mods: mods, fn: f.contains(.maskSecondaryFn),
                                   mapMods: (maps ?? []).map { mapMods($0) }, spaceOn: flag("space"), typing: typing)
        switch route {
        case .liveOwn: return pass
        case .end: if typing { typing = false; say("typing ended") }; return pass
        default: break
        }
        // COMMAND MODE OR TYPING (v27, 22.11.2026): his keys are commands only while the keyboard focus is Live's own and not a text entry
        let fr = currentFocus()
        let d = KeyMode.decide(frontIsLive: true, focus: fr, typingFlag: typing, launcherBox: launcherBoxActive, isMappedKey: KeyRoute.isMapped(route))
        modeWord = KeyMode.word(d); modeWhy = KeyMode.why(d)
        var label = "Space"
        if route == .rename { label = "⌘R" }
        if case .map(let i) = route, let m = maps?[i] { label = a1Chord(mapMods(m), "\(m["from"] ?? "")") }
        AppLog.write("key \(label): " + (d == .command ? "command" : "free: " + KeyMode.why(d)))
        if case .free(let why) = d {
            note(label, "typing", "free: " + why)
            if route == .rename && fr?.live == true && !typing && menuEnabled(["Edit", "Rename"]) != false { typing = true; say("typing: every key is yours") }   // Edit > Rename starts typing in Live
            return pass
        }

        if route == .rename {                          // Edit › Rename: he types a name until Return, Escape or a click
            if menuEnabled(["Edit", "Rename"]) != false { typing = true; note("⌘R", "Rename", "typing begins"); say("typing: every key is yours") }
            return pass
        }
        if case .map(let i) = route, let m = maps?[i] {
            let ch = label
            if let only = m["only"] as? String, !viewTicked(only) {      // not the moment: the key is Live's own
                if (m["types"] as? Bool) == true { typing = true; note(ch, only + " hidden", "Live's own; typing begins"); say("search: typing, every key is yours") }
                return pass
            }
            if typing { note(ch, "typing (after ⌘R or ⌘F)", "typed, Live's own"); return pass }
            let (role, sub, editable) = focusRole()
            if editable { note(ch, (role ?? "?") + (sub.map { "/" + $0 } ?? ""), "a field: typed, Live's own"); return pass }
            held.insert(code)
            let actName = m["act"] as? String
            note(ch, role ?? "nothing", actName.map { "A1 itself: " + $0 } ?? "mapping")
            if let a = actName {
                DispatchQueue.main.async {
                    switch a {
                    case "in", "out": self.markLoop(a)
                    case "in-now": self.markNow("in")
                    case "play-loop-start": self.playLoopStart()
                    case "out-now": self.markNow("out")
                    case "in-transient": self.jumpToTransient("in")
                    case "out-transient": self.jumpToTransient("out")
                    case "locator": self.locator()
                    case "prev-marker": self.jumpCue(back: true)
                    case "next-marker": self.jumpCue(back: false)
                    case "next-transient": self.jumpToTransient(nil, "right")
                    case "back-transient": self.jumpToTransient(nil, "left")
                    case "next-track": self.selectTrack(1)
                    case "back-track": self.selectTrack(-1)
                    case "move-track-down": self.moveTrack(down: true)
                    case "move-track-up": self.moveTrack(down: false)
                    default: self.toggleLoop()
                    }
                    self.seen.did = (m["does"] as? String) ?? a
                }
            } else {
                let tm = mapMods(m, "tomods"), to = (m["to"] as? String) ?? ""
                act(menuOf(m), tm, to, (m["does"] as? String) ?? a1Chord(tm, to), (m["noKey"] as? Bool) == true, (m["blob"] as? String) ?? (m["does"] as? String) ?? a1Chord(tm, to))
            }
            countKeys += 1
            return nil                          // the pressed key itself never reaches Live
        }
        // SPACE: playing, ⇧Space stops and ⌘⇧Space plants the insert point on the playhead; stopped, a plain Space plays from the insert point (spaceDecide, Transport.swift)
        if typing { note("Space", "typing (after ⌘R or ⌘F)", "typed, Live's own"); return pass }
        let (role, sub, editable) = focusRole()
        if editable { note("Space", (role ?? "?") + (sub.map { "/" + $0 } ?? ""), "a field: typed, Live's own"); return pass }
        if f.contains(.maskShift) { e.flags = []; return pass }      // Shift+Space goes on to Live as a plain Space: Play
        held.insert(code)
        countSpace += 1
        note("Space", role ?? "nothing", "Space: deciding from Live's own state")
        DispatchQueue.main.async { let (pair, whence) = self.braceOf(); self.spaceDecide(pair, whence) }   // v49: the set's memory is read on main
        return nil                                  // the plain space itself never reaches Live
    }

    // WHERE THE KEYBOARD FOCUS IS (v27): the system-wide focused element and its owner; when the system will not say, the other
    // apps' floating windows (a launcher or Spotlight panel takes the keys while Live stays the front app) and their focused
    // field; then Live's own focused element and window. About 2 ms (measured), so it is read afresh at every command key unless
    // the last reading is under 80 ms old.
    func readFocus() -> FocusReading? {
        var r = FocusReading()
        guard let app = liveApp(), let a = live() else { return nil }
        let pid = app.processIdentifier
        let sys = axBounded(AXUIElementCreateSystemWide()); AXUIElementSetMessagingTimeout(sys, 0.05)
        var el: AXUIElement? = axEl(sys, kAXFocusedUIElementAttribute)
        if let e = el {
            var p: pid_t = 0; AXUIElementGetPid(e, &p)
            if p != pid { r.live = false; r.otherApp = NSRunningApplication(processIdentifier: p)?.localizedName ?? "another app"; r.role = axString(e, kAXRoleAttribute); return r }
        } else if let other = otherHolder(pid) { r.live = false; r.otherApp = other; return r }
        if el == nil { el = axEl(a, kAXFocusedUIElementAttribute) }
        guard let f = el.map(axBounded) else { r.live = nil; return r }
        r.live = true
        r.role = axString(f, kAXRoleAttribute)
        var settable: DarwinBoolean = false
        if ax(f, kAXValueAttribute) is String { AXUIElementIsAttributeSettable(f, kAXValueAttribute as CFString, &settable); r.editable = settable.boolValue }
        // a dialog, a sheet or a window of Live other than its main one
        if let w = axEl(f, kAXWindowAttribute) ?? axEl(a, kAXFocusedWindowAttribute) {
            if KeyMode.windowIsDialog(subrole: axString(w, kAXSubroleAttribute), main: ax(w, kAXMainAttribute) as? Bool, title: axString(w, kAXTitleAttribute)) { r.dialog = true }
        }
        var up = axEl(f, kAXParentAttribute)
        for _ in 0..<8 { guard let u = up else { break }; if axString(u, kAXRoleAttribute) == "AXSheet" { r.dialog = true; break }; up = axEl(u, kAXParentAttribute) }
        return r
    }
    /// Another app with a floating window above Live whose focused element is a text entry (Launcher (Mantra), Spotlight ...)
    func otherHolder(_ livePid: pid_t) -> String? {
        guard let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] else { return nil }
        var seen = Set<pid_t>()
        for w in list {
            guard let pid = (w[kCGWindowOwnerPID as String] as? NSNumber)?.int32Value, pid != livePid, pid != getpid(), !seen.contains(pid) else { continue }
            let layer = (w[kCGWindowLayer as String] as? NSNumber)?.intValue ?? 0
            guard layer >= 3, !(20...25).contains(layer) else { continue }
            guard let b = w[kCGWindowBounds as String] as? [String: Any], (b["Width"] as? NSNumber)?.doubleValue ?? 0 >= 80, (b["Height"] as? NSNumber)?.doubleValue ?? 0 >= 24 else { continue }
            if let al = (w[kCGWindowAlpha as String] as? NSNumber)?.doubleValue, al <= 0 { continue }
            seen.insert(pid)
            let ax = axBounded(AXUIElementCreateApplication(pid)); AXUIElementSetMessagingTimeout(ax, 0.05)
            if let fe = axEl(ax, kAXFocusedUIElementAttribute), let role = axString(fe, kAXRoleAttribute), KeyMode.textRoles.contains(role) {
                return NSRunningApplication(processIdentifier: pid)?.localizedName ?? (w[kCGWindowOwnerName as String] as? String) ?? "another app"
            }
            if seen.count >= 6 { break }
        }
        return nil
    }
    func currentFocus() -> FocusReading? {
        let now = a1Time()
        axLock.lock(); let cached = focusCache; axLock.unlock()
        if let c = cached, now - c.1 < 0.15 { return c.0 }
        let t0 = DispatchTime.now().uptimeNanoseconds
        let r = readFocus()
        focusCosts.append(Double(DispatchTime.now().uptimeNanoseconds - t0) / 1e6)
        if focusCosts.count >= 100 {
            let s = focusCosts.sorted()
            AppLog.write(String(format: "focus read, 100 command keys: median %.1f ms, worst %.1f ms", s[50], s[99])); focusCosts = []
        }
        axLock.lock(); if let r = r { focusCache = (r, now) } else { focusCache = nil }; axLock.unlock()
        return r
    }
    /// the word shown in the A1 tab, refreshed once a second while Live is in front
    func refreshMode() {
        guard liveFront() else { if modeWord != "TYPING" { modeWord = "TYPING"; modeWhy = "Live is not in front"; tick += 1 }; return }
        let d = KeyMode.decide(frontIsLive: true, focus: readFocus(), typingFlag: typing, launcherBox: launcherBoxActive, isMappedKey: true)
        let w = KeyMode.word(d), y = KeyMode.why(d)
        if w != modeWord || y != modeWhy { modeWord = w; modeWhy = y; tick += 1 }
    }

    // HIS CLICK (v23, 22.11.2026): while Live plays he clicks on the waveform and the insert point moves; Live gives no reading
    // of the insert point while it plays (current_song_time is the playhead), so the mouse-down is the signal. The time is
    // taken at once (the tap must not wait), the test of what was under the pointer follows on the main queue.
    func noteClick(at: Double, p: CGPoint, target: pid_t) {           // on the main queue (v49): the tap only recorded it
        guard let front = NSWorkspace.shared.frontmostApplication, front.bundleIdentifier == BUNDLE else { return }
        if target > 0 && target != front.processIdentifier { return }
        do {
            guard let a = self.live() else { return }
            var el: AXUIElement?
            _ = AXUIElementCopyElementAtPosition(a, Float(p.x), Float(p.y), &el)
            let role = el.flatMap { axString($0, kAXRoleAttribute) }
            var chain: [String] = [], up = el.flatMap { axEl($0, kAXParentAttribute) }
            for _ in 0..<8 { guard let u = up else { break }; chain.append(axString(u, kAXTitleAttribute) ?? axString(u, kAXDescriptionAttribute) ?? ""); up = axEl(u, kAXParentAttribute) }
            let inside = ((ax(a, kAXWindowsAttribute) as? [AXUIElement]) ?? []).contains { w in axFrame(axBounded(w))?.contains(p) == true }
            let counts = Transport.clickCounts(left: true, liveFront: true, insideLiveWindow: inside, role: role, ancestors: chain)
            if counts { self.lastClickAt = max(self.lastClickAt, at) }
            if self.playing { AppLog.write("click in Live while playing: role \(role ?? "none"), above it \(chain.filter { !$0.isEmpty }.prefix(3).joined(separator: " < ")), inside the window \(inside), counts as moving the insert point: \(counts)") }
        }
    }

    // SPACE (v21, 22.11.2026): the decision is Transport.decide (Transport.swift, tested by the workflow). Live is asked
    // afresh whether it plays (0.3 s); no answer: the cached reading only while it is fresh; else a plain Space.
    // Playing: Shift+Space stops, then the insert point is planted on the playhead. Stopped: a plain Space, which starts
    // at the insert point wherever Marko put it; nothing is planted afterwards and no stop position is remembered.
    func spaceDecide(_ pair: OSC.Pair?, _ whence: String?) {      // pair and whence: for the log and the tests only, Space never uses them to move anything
        let cached = Transport.trusted(playing, readAt: playingAt, now: a1Time())
        var decided = false
        func go(_ fresh: Bool?) {
            if decided { return }; decided = true
            if let f = fresh { setPlaying(f) }
            let reading = fresh ?? cached
            let lc = Transport.LoopContext(on: liveLoop.on == true, tickedMarkers: whence == "two ticked markers", start: pair?.a, end: pair?.b, insertPoint: lastBeats[knownTitle ?? ""])   // seen, never used by the decision
            let moved = Transport.userMoved(lastClickAt: lastClickAt, playStartAt: playStartAt, tapGapAt: tapGapAt)
            let action = Transport.decide(playing: reading, follow: flag("follow"), userMovedWhilePlaying: moved, loop: lc)
            if reading == true { AppLog.write("Space while playing: he clicked in the arrangement since the play began: \(moved.map { $0 ? "yes" : "no" } ?? "unknown") -> \(action)") }
            if action == .playFromInsertPoint || action == .jumpToLoopStart || action == .plainSpace || action == .continuePlayback { playStartAt = a1Time(); stopHold = nil }
            switch action {
            case .jumpToLoopStart:
                break                                   // never returned: Space does not move the playhead
            case .playFromInsertPoint:
                seen.did = "stopped: a plain Space, Live plays from the insert point"
                say("Space: play from the insert point")
                post([], "space")
            case .continuePlayback:
                post(["shift"], "space")
            case .plainSpace:
                seen.did = "Live's state not known: a plain Space, nothing planted"
                say("Space: play or stop")
                post([], "space")
            case .stopAndPlant, .stop:
                seen.did = action == .stopAndPlant ? "playing: stopped (⇧Space), then the insert point to the playhead (⌘⇧Space)" : (flag("follow") ? "playing: stopped (⇧Space); he moved the insert point (or it is not known): nothing planted, his place stays" : "playing: stopped (⇧Space), nothing planted (follow is off)")
                if action == .stop && flag("follow") { stopHold = -1 }
                say("Space: stop")
                post(["shift"], "space")
                if action == .stopAndPlant { DispatchQueue.main.asyncAfter(deadline: .now() + 0.15) { self.post(["cmd", "shift"], "space") } }
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) {
                self.wire.ask("/live/song/get/is_playing", wait: 1.5) { a, _ in
                    if let p = a?.first as? Bool { self.setPlaying(p); self.say(p ? "playing" : (self.flag("follow") ? "stopped: the insert point follows" : "stopped")) }
                    else if let p = oscDouble(a?.first) { self.setPlaying(p != 0) }
                }
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) { self.sample() }
        }
        wire.ask("/live/song/get/is_playing", wait: 0.3) { a, _ in
            if let p = a?.first as? Bool { go(p) } else if let p = oscDouble(a?.first) { go(p != 0) } else { go(nil) }
        }
    }

    // MARK: THE MEMORY: the insert point beside the set

    func clock(_ beats: Double?) -> String { OSC.clock(beats, tempo, str("unit", "minsec"), numerator) }
    func setFile(_ title: String) -> String {
        if let f = files[title], !f.fallback || a1Time() - f.at < 30 { return f.path }
        let (_, out) = a1Shell("/usr/bin/mdfind", ["-name", title + ".als"], timeout: 5)
        var best: String?, bestAt = Date.distantPast
        for line in out.split(separator: "\n").map(String.init) where line.hasSuffix("/" + title + ".als") && !line.contains("/Backup/") {
            let at = ((try? FileManager.default.attributesOfItem(atPath: line))?[.modificationDate] as? Date) ?? .distantPast
            if best == nil || at > bestAt { best = line; bestAt = at }
        }
        let path: String, fallback: Bool
        if let b = best { path = String(b.dropLast(4)) + ".txt"; fallback = false }
        else {
            try? FileManager.default.createDirectory(atPath: A1_FALLBACK, withIntermediateDirectories: true)
            path = A1_FALLBACK + "/" + title.replacingOccurrences(of: "/", with: "-") + ".txt"; fallback = true
        }
        files[title] = (path, a1Time(), fallback)
        return path
    }
    func hairRead(_ title: String) -> Double? {
        guard let s = try? String(contentsOfFile: setFile(title)) else { return nil }
        let num = s.trimmingCharacters(in: .whitespacesAndNewlines).prefix { "-0123456789.".contains($0) }
        return Double(num)
    }
    func hairWrite(_ title: String, _ beats: Double) -> (Bool, String) {
        let path = setFile(title)
        do { try String(format: "%.6f\n", beats).write(toFile: path, atomically: true, encoding: .utf8) } catch { return (false, "cannot write " + path) }
        written[title] = beats
        return (true, path)
    }
    func posNote(_ n: String) { posState = (knownTitle ?? "", n, a1Time()) }
    func blobPosition(_ beats: Double?, _ wr: Double?) {
        guard flag("blob") else { return }
        let (w, saved) = OSC.blob(beats, wr, tempo, str("unit", "minsec"), numerator, playing)
        timeBlob.position(w, saved: saved)
    }
    func setPlaying(_ p: Bool) {
        playingAt = a1Time()
        if p == playing { return }
        playing = p
        if p { playStartAt = a1Time(); stopHold = nil }
        fast?.invalidate(); fast = nil
        if playing { fast = Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in self?.sample() } }
        else { DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) { self.sample() } }   // stopped: the stop is written at once
    }
    func sample() {
        if restoring != nil || wire.isPending("/live/song/get/current_song_time") { return }
        let title = knownTitle
        guard OSC.isSet(title) else {
            if title != nil { blobPosition(nil, nil); if lastWhy != "untitled" { lastWhy = "untitled"; say("an unsaved set has no file: save it first") } }
            return
        }
        wire.ask("/live/song/get/current_song_time") { a, why in
            guard let beats = oscDouble(a?.first) else {
                self.posNote(why ?? "no answer"); self.blobPosition(nil, nil)
                if self.lastWhy != why { self.lastWhy = why; self.say(why ?? "no answer") }
                return
            }
            self.lastWhy = nil
            guard let t = title, t == self.knownTitle, self.restoring == nil else { return }   // the set changed while Live was thinking
            self.lastBeats[t] = beats
            if let h = self.stopHold, !self.playing { if h < 0 || abs(beats - h) < 0.01 { if h < 0 { self.stopHold = beats }; self.blobPosition(beats, self.written[t]); self.tick += 1; return } else { self.stopHold = nil } }   // a stop that planted nothing: the playhead is not his insert point; the file waits until he moves it
            if self.flag("resume") && !self.playing && OSC.moved(self.written[t], beats) {
                let (ok, where_) = self.hairWrite(t, beats)
                self.posState = (t, (ok ? "insert point at " : "NOT WRITTEN: ") + OSC.words(beats, self.numerator) + "  →  " + where_, a1Time())
                self.say(ok ? "saved " + OSC.words(beats, self.numerator) + " to " + (where_ as NSString).lastPathComponent : "NOT SAVED: " + where_)
            }
            self.blobPosition(beats, self.written[t])
            self.tick += 1
        }
    }
    func restoreTick() {
        guard let r = restoring else { return }
        if r.title != knownTitle || a1Time() > r.until {
            restoring = nil
            if r.title == knownTitle { posNote("Live did not answer in 40 s; \"\(r.title)\" stays where Live put it"); say("no answer from Live: the insert point stays where Live put it") }
            return
        }
        wire.ask("/live/song/get/current_song_time", wait: 2.5) { a, _ in
            guard let rr = self.restoring, rr.title == r.title else { return }
            guard let now = oscDouble(a?.first) else { DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.restoreTick() }; return }
            if abs(now - r.beats) < 0.01 {
                self.restoring = nil; self.written[r.title] = now; self.lastBeats[r.title] = now
                self.posState = (r.title, "came up with the insert point already at " + OSC.words(now, self.numerator), a1Time())
                self.say("insert point already at " + OSC.words(now, self.numerator)); self.blobPosition(now, now)
                return
            }
            self.wire.tell("/live/song/set/current_song_time", [r.beats])
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                guard self.restoring?.title == r.title else { return }
                if liveFront() { self.post(["cmd", "shift"], "space") } else { _ = self.pressMenu(A1_FOLLOW) }
                self.restoring = nil; self.written[r.title] = r.beats; self.lastBeats[r.title] = r.beats
                self.posState = (r.title, "came up, insert point put back at " + OSC.words(r.beats, self.numerator) + " from " + self.setFile(r.title), a1Time())
                self.lastLaunch.note += "; insert point at " + OSC.words(r.beats, self.numerator)
                self.say("insert point put back at " + OSC.words(r.beats, self.numerator)); self.blobPosition(r.beats, r.beats)
            }
        }
    }
    func secondTick() {
        guard let app = liveApp() else { return }
        if app.processIdentifier != samplerPid { samplerPid = app.processIdentifier; knownTitle = nil; restoring = nil }   // a new Live: nothing known
        if flag("blob") { if !timeBlob.showing { timeBlob.show() } } else if timeBlob.showing { timeBlob.hide() }
        if flag("midiBlob") { if !e16.showing { midiShow() } } else if e16.showing { midiHide() }
        if wire.state == "not started" { wire.start() }
        guard let title = liveWindowTitle() else { return }
        if title != knownTitle {
            let was = knownTitle
            knownTitle = title; restoring = nil; tempoAt = 0
            cues = []; cuesAt = 0; liveLoop = (nil, nil, nil); loopNote = nil
            if !OSC.isSet(title) { if was != nil { posNote("Live shows " + title) }; blobPosition(nil, nil) }
            else if a1Time() > launchUntil {
                posNote("\"\(title)\" came up with Live already running: left alone (put back at a start of Live only); its file is " + setFile(title))
                say(title + ": left where Live put it")
            } else {
                launchUntil = 0
                if flag("resume"), let beats = hairRead(title) {
                    restoring = (title, beats, a1Time() + 40)
                    posNote("\"\(title)\" is coming up: the insert point goes back to " + OSC.words(beats, numerator) + " (" + setFile(title) + ")")
                    say(title + ": insert point going back to " + OSC.words(beats, numerator))
                    DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.restoreTick() }
                    return
                }
                posNote("\"\(title)\" has no file yet: " + setFile(title)); say(title + ": no file yet, the first move writes it")
            }
        }
        if !wire.isPending("/live/song/get/is_playing") {
            wire.ask("/live/song/get/is_playing", wait: 1.5) { a, _ in
                if let p = a?.first as? Bool { self.setPlaying(p) } else if let p = oscDouble(a?.first) { self.setPlaying(p != 0) }
            }
        }
        if a1Time() - tempoAt > 10 {
            tempoAt = a1Time()
            if !wire.isPending("/live/song/get/tempo") { wire.ask("/live/song/get/tempo", wait: 2) { a, _ in if let t = oscDouble(a?.first) { self.tempo = t } } }
            if !wire.isPending("/live/song/get/signature_numerator") { wire.ask("/live/song/get/signature_numerator", wait: 2) { a, _ in if let n = oscDouble(a?.first) { self.numerator = n } } }
        }
        if a1Time() - cuesAt > 2 { askCues() }
        refreshMode()
        sample()
    }
    func samplerStart() {
        sampler?.invalidate()
        samplerPid = liveApp()?.processIdentifier ?? 0
        knownTitle = liveWindowTitle()                // a set already open when A1 starts is not moved
        restoring = nil; tempoAt = 0
        wire.start()
        if flag("blob") { timeBlob.show() }
        sampler = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in self?.secondTick() }
    }
    func samplerStop() {
        sampler?.invalidate(); sampler = nil; fast?.invalidate(); fast = nil
        playing = false
        wire.stop()
        timeBlob.hide()
        restoring = nil; knownTitle = nil; samplerPid = 0
    }
    func resumeNow() -> String {
        let title = knownTitle ?? liveWindowTitle(); knownTitle = title
        guard OSC.isSet(title), let beats = hairRead(title!) else { return "no file for \(title ?? "no set")" }
        restoring = (title!, beats, a1Time() + 10)
        restoreTick()
        return "the insert point goes to " + OSC.words(beats, numerator) + " in " + title!
    }
    func forget() -> String {
        restoring = nil
        let title = knownTitle ?? liveWindowTitle()
        guard OSC.isSet(title) else { return "no set is open" }
        let path = setFile(title!)
        let ok = (try? FileManager.default.removeItem(atPath: path)) != nil
        written[title!] = nil
        posState = (title!, ok ? "its file deleted: \(path); the next start is Live's own" : "no file at " + path, a1Time())
        say(ok ? "forgot: " + (path as NSString).lastPathComponent + " deleted" : "no file: " + (path as NSString).lastPathComponent)
        blobPosition(lastBeats[title!], nil)
        return ok ? "deleted " + path : "no file at " + path
    }
    func positionWords() -> String {
        if !flag("resume") { return "The insert point is not remembered: Live puts it where it saved it" }
        if posState.at == 0 { return "No insert point read yet since A1 started" }
        return "\(a1Clock(posState.at))  " + (posState.title.isEmpty ? "" : "\"\(posState.title)\" ") + posState.note
    }

    // MARK: OPEN THE LAST SET (File › Open Recent, through accessibility)

    func recentRows() -> ([(title: String?, enabled: Bool)], [AXUIElement], String)? {
        guard let a = live(), let bar = axEl(a, kAXMenuBarAttribute) else { return nil }
        for it in axKids(bar) where axString(it, kAXTitleAttribute) == "File" {
            for mi in axKids(axKids(it).first ?? it) where Pick.isRecentRow(axString(mi, kAXTitleAttribute)) {
                let sub = axKids(mi).first
                let els = sub.map(axKids) ?? []
                return (els.map { (axString($0, kAXTitleAttribute), axEnabled($0)) }, els, axString(mi, kAXTitleAttribute) ?? "Open Recent")
            }
            return ([], [], "File has no Recent row")
        }
        return nil
    }
    func openLast() -> (Bool, String) {
        guard let (rows, els, where_) = recentRows() else { return (false, "Live's menu bar is not there yet") }
        guard let title = Pick.pick(rows) else { return (false, where_ + " holds no set") }
        for (i, r) in rows.enumerated() where r.title?.trimmingCharacters(in: .whitespaces) == title {
            _ = axPress(els[i])
            lastLaunch = (a1Time(), "opened \(title) from " + where_)
            say("opening " + title)
            return (true, "opening " + title)
        }
        return (false, "the row vanished")
    }
    func huntStart() {
        hunt?.invalidate()
        let until = a1Time() + 180
        var seenAt: Double?
        hunt = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] t in
            guard let self = self else { t.invalidate(); return }
            if !self.flag("openLast") || a1Time() > until || liveApp() == nil { t.invalidate(); return }
            guard let title = self.liveWindowTitle() else { return }
            if seenAt == nil { seenAt = a1Time(); return }            // the window is new: one more second
            if a1Time() - seenAt! < 2 { return }
            t.invalidate()
            if !title.hasPrefix("Untitled") { self.lastLaunch = (a1Time(), "Live started on \"\(title)\"; left alone"); self.say("Live started on " + title); return }
            let (ok, msg) = self.openLast()
            if !ok { self.lastLaunch = (a1Time(), msg); self.say(msg) }
        }
    }

    // MARK: THE MARKERS AND THE LOOP

    func loops(_ t: String) -> [String] { (dict("loops")[t] as? [String]) ?? [] }
    func setLoops(_ t: String, _ v: [String]) { var d = dict("loops"); d[t] = v; conf["loops"] = d }
    func marks(_ t: String) -> OSC.Pair? {
        guard let m = dict("marks")[t] as? [String: Any], let a = (m["a"] as? NSNumber)?.doubleValue, let b = (m["b"] as? NSNumber)?.doubleValue else { return nil }
        return OSC.Pair(a: a, b: b)
    }
    func setMarks(_ t: String, _ p: OSC.Pair?) { var d = dict("marks"); d[t] = p.map { ["a": $0.a, "b": $0.b] }; conf["marks"] = d }
    func ticksOf(_ title: String?) -> ([String], OSC.Pair?) { guard OSC.isSet(title) else { return ([], nil) }; return OSC.pair(loops(title!), cues) }
    func braceOf() -> (OSC.Pair?, String?) {
        let t = knownTitle
        if OSC.isSet(t), let m = marks(t!) { return (m, "I and O") }
        let (_, p) = ticksOf(t)
        return p != nil ? (p, "two ticked markers") : (nil, nil)
    }
    func sendBrace(_ a: Double, _ b: Double) {
        wire.tell("/live/song/set/loop_start", [0.0]); wire.tell("/live/song/set/loop_length", [b - a]); wire.tell("/live/song/set/loop_start", [a])
    }
    func applyLoop(_ why: String?) {
        let t = knownTitle
        let (kept, pair) = ticksOf(t)
        if OSC.isSet(t) {
            let drop = !kept.isEmpty && marks(t!) != nil
            if drop { setMarks(t!, nil) }
            if drop || loops(t!).count != kept.count { setLoops(t!, kept); save() }
        }
        if let p = pair {
            let a = OSC.f32(p.a), b = OSC.f32(p.b)
            sendBrace(a, b); wire.tell("/live/song/set/loop", [true])
            loopNote = "loop \(clock(p.a)) → \(clock(p.b)) sent to Live" + (why.map { " (\($0))" } ?? "")
            say("loop \(clock(p.a)) → \(clock(p.b))")
        } else if let w = why {
            wire.tell("/live/song/set/loop", [false]); loopNote = "loop off in Live (\(w))"; say("loop off")
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { self.cuesAt = 0 }
    }
    func askCues() {
        cuesAt = a1Time()
        if !wire.isPending("/live/song/get/cue_points") {
            wire.ask("/live/song/get/cue_points", wait: 2) { a, _ in
                guard let a = a else { return }
                let t = self.knownTitle
                self.cues = OSC.cues(a)
                if OSC.isSet(t), !self.loops(t!).isEmpty {
                    let (kept, pair) = OSC.pair(self.loops(t!), self.cues)
                    if kept.count != self.loops(t!).count {
                        self.setLoops(t!, kept); self.save()
                        if pair == nil { self.wire.tell("/live/song/set/loop", [false]); self.loopNote = "a ticked marker is gone from the set: loop off" }
                    }
                }
                self.tick += 1
            }
        }
        let q: [(String, (Double) -> Void)] = [
            ("/live/song/get/loop_start", { self.liveLoop.start = $0 }), ("/live/song/get/loop_length", { self.liveLoop.length = $0 }),
            ("/live/view/get/selected_track", { self.selectedTrack = Int($0) }), ("/live/song/get/num_tracks", { self.numTracks = Int($0) })]
        for (addr, set) in q where !wire.isPending(addr) { wire.ask(addr, wait: 2) { a, _ in if let v = oscDouble(a?.first) { set(v) } } }
        if !wire.isPending("/live/song/get/loop") {
            wire.ask("/live/song/get/loop", wait: 2) { a, _ in if let v = a?.first as? Bool { self.liveLoop.on = v } else if let v = oscDouble(a?.first) { self.liveLoop.on = v != 0 } }
        }
    }
    func tickMarker(_ key: String, _ on: Bool) {
        guard let t = knownTitle, OSC.isSet(t) else { say("no set is open"); return }
        var ticks = loops(t).filter { $0 != key }
        if on { ticks.append(key) }
        setLoops(t, ticks); save()
        applyLoop(on ? "ticked" : "unticked")
    }
    func loopOff() {
        if let t = knownTitle, OSC.isSet(t) { setLoops(t, []); setMarks(t, nil); save() }
        applyLoop("cleared")
    }
    func nowBeats(_ fn: @escaping (Double?, String) -> Void) {
        let t = knownTitle ?? ""
        if wire.isPending("/live/song/get/current_song_time") { fn(lastBeats[t], "the last number sampled"); return }
        wire.ask("/live/song/get/current_song_time", wait: 1.5) { a, _ in
            if let b = oscDouble(a?.first) { fn(b, "asked at the press") } else { fn(self.lastBeats[t], "the last number sampled") }
        }
    }
    func markLoop(_ which: String, at: Double? = nil, given: String? = nil) {
        let t = knownTitle
        let apply: (Double?, String) -> Void = { beats, how in
            guard let beats = beats else { self.loopNote = "loop \(which): Live did not say where the insert point is"; self.say("loop \(which): no answer from Live"); return }
            guard var br = OSC.brace(which, beats, OSC.isSet(t) ? self.marks(t!) : nil, self.liveLoop.start, self.liveLoop.length, self.numerator) else { return }
            br = OSC.Pair(a: OSC.f32(br.a), b: OSC.f32(br.b))
            self.sendBrace(br.a, br.b)
            if OSC.isSet(t) { self.setMarks(t!, br); self.setLoops(t!, []); self.save() }
            let A = self.clock(br.a), B = self.clock(br.b)
            self.loopNote = "\(which == "in" ? "IN" : "OUT") marked at \(self.clock(beats)) (\(how)): the loop is \(A) → \(B)"
            self.say("loop \(which) \(self.clock(beats))  ·  \(A) → \(B)")
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { self.cuesAt = 0 }
        }
        if let a = at { apply(a, given ?? "given") } else { nowBeats(apply) }
    }
    func toggleLoop() {
        let (ok, what) = pressMenu(["Edit", ["Deactivate Loop", "Activate Loop"]])
        if ok {
            let was = what.hasPrefix("Deactivate")
            liveLoop.on = !was
            loopNote = "Live's \(what) pressed through accessibility: the loop is " + (liveLoop.on! ? "ON" : "off")
        } else {
            let on = !(liveLoop.on ?? false)
            wire.tell("/live/song/set/loop", [on]); liveLoop.on = on
            loopNote = "the loop switch set over AbletonOSC (\(what)): the loop is " + (on ? "ON" : "off")
        }
        say("loop " + (liveLoop.on! ? "on" : "off"))
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { self.cuesAt = 0 }
    }
    func locator() {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.08) {
            let (ok, what) = self.pressMenu(["Create", ["Add Locator", "Delete Locator"]])
            if ok { self.say(what.hasPrefix("Delete") ? "marker deleted" : "marker set"); self.loopNote = "Live's \(what) pressed through accessibility" }
            else { self.wire.tell("/live/song/set_or_delete_cue"); self.say("marker set, or deleted"); self.loopNote = "the marker set or deleted over AbletonOSC (\(what))" }
            self.cuesAt = 0
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { self.cuesAt = 0; self.sample() }
        }
    }
    func jumpCue(back: Bool) {
        let name = back ? "Previous Locator" : "Next Locator"
        let (ok, why) = pressButton(name)
        if ok { loopNote = "Live's \(name) button pressed through accessibility" }
        else { wire.tell(back ? "/live/song/jump_to_prev_cue" : "/live/song/jump_to_next_cue"); loopNote = "the marker jump over AbletonOSC (\(why))" }
        say(back ? "marker back" : "marker on")
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { self.sample() }
    }
    func markers() -> ([A1Marker], OSC.Pair?) {
        let (kept, pair) = ticksOf(knownTitle)
        let rows = cues.map { c -> A1Marker in
            let role: String? = pair.flatMap { abs(c.time - $0.a) < 0.001 ? "start" : (abs(c.time - $0.b) < 0.001 ? "end" : nil) }
            return A1Marker(key: c.key, name: c.name, time: c.time, clock: clock(c.time), bars: OSC.clock(c.time, tempo, "bars", numerator), ticked: kept.contains(c.key), role: role)
        }
        return (rows, pair)
    }
    func loopWords() -> String {
        let (br, whence) = braceOf()
        let mine = br.map { "loop from \(whence!): \(clock($0.a)) → \(clock($0.b))" } ?? "no loop: press I and O in Live, or tick two markers"
        let lives = liveLoop.start.map { "Live's loop: \(liveLoop.on == true ? "ON" : "off"), \(clock($0)) → \(clock($0 + (liveLoop.length ?? 0)))" } ?? "Live's loop: not heard yet"
        return mine + "  ·  " + lives + (loopNote.map { "  ·  " + $0 } ?? "")
    }

    // MARK: THE TRACKS

    func selectTrack(_ step: Int) {
        let go: (Int?) -> Void = { i in
            guard let i = i else { self.say("the track: no answer from Live"); return }
            var j = i + step
            if j < 0 { j = 0 }; if let n = self.numTracks, j > n - 1 { j = n - 1 }
            if j == i { self.say(step < 0 ? "the first track already" : "the last track already"); return }
            self.selectedTrack = j
            self.wire.tell("/live/view/set/selected_track", [j])
            let of = self.numTracks.map { " of \($0)" } ?? ""
            self.say("track \(j + 1)\(of)"); self.loopNote = "the selection to track \(j + 1)\(of)"
        }
        if wire.isPending("/live/view/get/selected_track") { go(selectedTrack); return }
        wire.ask("/live/view/get/selected_track", wait: 1.5) { a, _ in go(oscDouble(a?.first).map { Int($0) } ?? self.selectedTrack) }
    }
    // Live has no command for moving a track: its header is dragged past its neighbour (the only mouse A1 ever moves)
    // v37: the selected track is asked of Live at the press; until v36 the answer (an OSC integer) was never read, the cached
    // index stayed nil and track 1 was dragged whatever was selected. Not known: nothing is moved.
    func moveTrack(down: Bool) {
        if dragging { say("the track is still moving"); return }
        wire.ask("/live/view/get/selected_track", wait: 1.0) { a, _ in
            guard let i = oscDouble(a?.first).map({ Int($0) }) else { self.say("the track: Live did not say which track is selected; nothing moved"); return }
            self.selectedTrack = i
            self.moveTrackNow(down: down)
        }
    }
    func moveTrackNow(down: Bool) {
        if dragging { say("the track is still moving"); return }
        guard liveFront() else { say("the track moves only while Live is in front"); loopNote = "the track was not moved: Live was not the front application"; return }
        let outlines = inWindowAll("AXOutline", "Track Headers")
        var best: [(name: String, frame: CGRect)]?, bestSpread: CGFloat = 0, axisY = true
        for o in outlines {
            let rows = axKids(o).compactMap { r -> (String, CGRect)? in
                guard axString(r, kAXRoleAttribute) == "AXRow", let f = axFrame(r) else { return nil }
                return (axString(r, kAXTitleAttribute) ?? "", f)
            }
            guard rows.count > 1 else { continue }
            let dy = abs(rows[1].1.minY - rows[0].1.minY), dx = abs(rows[1].1.minX - rows[0].1.minX)
            if best == nil || max(dx, dy) > bestSpread { best = rows.map { (name: $0.0, frame: $0.1) }; bestSpread = max(dx, dy); axisY = dy >= dx }
        }
        guard let rows = best else { say("the track: Live's Track Headers hold no rows"); return }
        var movable = rows.count
        if rows[movable - 1].name.hasPrefix("Main") { movable -= 1 }
        guard let sel = selectedTrack else { say("the track: not known which is selected; nothing moved"); return }
        let i = sel + 1
        guard i >= 1 && i <= movable else { say("no track to move"); return }
        let j = i + (down ? 1 : -1)
        guard j >= 1 && j <= movable else { say(down ? "the last track already" : "the first track already"); return }
        let from = rows[i - 1].frame, to = rows[j - 1].frame
        let x = from.midX, y0 = from.midY
        let x1 = axisY ? x : (down ? to.maxX + 4 : to.minX + to.width * 0.25)
        let y1 = axisY ? (down ? to.maxY + 4 : to.minY + to.height * 0.25) : y0
        dragging = true
        let back = CGEvent(source: nil)?.location ?? .zero
        func at(_ t: CGEventType, _ px: CGFloat, _ py: CGFloat) { CGEvent(mouseEventSource: nil, mouseType: t, mouseCursorPosition: CGPoint(x: px, y: py), mouseButton: .left)?.post(tap: .cghidEventTap) }
        at(.mouseMoved, x, y0)
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.03) {
            at(.leftMouseDown, x, y0)
            var n = 0
            func step() {
                n += 1
                at(.leftMouseDragged, x + (x1 - x) * CGFloat(n) / 10, y0 + (y1 - y0) * CGFloat(n) / 10)
                if n < 10 { DispatchQueue.main.asyncAfter(deadline: .now() + 0.015, execute: step); return }
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) {
                    at(.leftMouseUp, x1, y1)
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) {
                        CGWarpMouseCursorPosition(back); CGAssociateMouseAndMouseCursorPosition(1)
                        self.dragging = false; self.selectedTrack = j - 1
                        self.say("track \(i) moved \(down ? "down" : "up")"); self.loopNote = "the selected track dragged from place \(i) to place \(j) by its header"
                    }
                }
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.03, execute: step)
        }
    }

    // MARK: THE TRANSIENTS (helpers/a1_transients.py: the set's .als, ffmpeg, spectral flux, the foot, the zero)

    func numpyPython() -> (String?, String?) {
        if let p = pythonFound { return (p, nil) }
        if let w = pythonWhy, a1Time() - pythonAt < 60 { return (nil, w) }
        for p in [NSHomeDirectory() + "/.pyenv/shims/python3", PYTHON, "/opt/homebrew/bin/python3", "/usr/local/bin/python3", "/usr/bin/python3"] where FileManager.default.isExecutableFile(atPath: p) {
            if a1Shell(p, ["-c", "import numpy"], timeout: 10).0 == 0 { pythonFound = p; return (p, nil) }
        }
        pythonWhy = "the transients need a python3 with numpy (pyenv, Homebrew or /usr/bin): none has it"; pythonAt = a1Time()
        return (nil, pythonWhy)
    }
    func jumpToTransient(_ which: String?, _ direction: String = "right") {
        if let t = transientTask, t.isRunning, a1Time() - transientAt < 20 { say("still listening for the transient"); return }
        guard let title = knownTitle, OSC.isSet(title) else { loopNote = "the transient: no set is open"; say("no set is open"); return }
        let als = String(setFile(title).dropLast(4)) + ".als"
        guard FileManager.default.fileExists(atPath: als) else { let w = "the set's own .als was not found (\(als))"; loopNote = "the transient: " + w; say(w); return }
        let (py, whyPy) = numpyPython()
        guard let python = py else { loopNote = "the transient: " + (whyPy ?? ""); say(whyPy ?? ""); return }
        nowBeats { beats, _ in
            guard let beats = beats else { self.say("the transient: no answer from Live"); return }
            var args = [A1_HELPERS + "/a1_transients.py", als, String(format: "%.6f", beats), "--tempo", String(format: "%.6f", self.tempo ?? 120),
                        "--delta", String(format: "%.3f", A1_DELTAS[self.str("transient", "normal")] ?? 0.25), "--direction", direction]
            if let tr = self.selectedTrack { args += ["--track", "\(tr)"] }
            self.say("listening for the \(direction == "left" ? "previous" : "next") transient…")
            self.transientAt = a1Time()
            let p = Process(); p.executableURL = URL(fileURLWithPath: python); p.arguments = args
            let out = Pipe(), err = Pipe(); p.standardOutput = out; p.standardError = err
            p.terminationHandler = { proc in
                let o = String(decoding: out.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
                let e = String(decoding: err.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
                DispatchQueue.main.async {
                    let js = o.range(of: "\\{.*\\}", options: .regularExpression).map { String(o[$0]) } ?? ""
                    let j = (try? JSONSerialization.jsonObject(with: Data(js.utf8))) as? [String: Any]
                    guard let jj = j, (jj["ok"] as? Bool) == true, let beat = (jj["beat"] as? NSNumber)?.doubleValue else {
                        var why = (j?["why"] as? String) ?? e.trimmingCharacters(in: .whitespacesAndNewlines)
                        if why.isEmpty { why = "the transients could not be read (\(proc.terminationStatus))" }
                        self.loopNote = "the transient: " + why; self.say("no transient: " + why); return
                    }
                    self.wire.tell("/live/song/set/current_song_time", [beat])               // the jump
                    let db = (jj["zero_db"] as? NSNumber)?.doubleValue ?? 0
                    guard let w = which else {                                              // the arrows: only the insert point moves
                        self.loopNote = String(format: "the insert point to the %@ transient, %@ (%.0f dB under the stroke)", direction == "left" ? "previous" : "next", self.clock(beat), db)
                        self.say((direction == "left" ? "◀ transient " : "transient ▶ ") + self.clock(beat))
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { self.sample() }
                        return
                    }
                    let sec = (jj["sec"] as? NSNumber)?.doubleValue ?? 0, from = (jj["from_sec"] as? NSNumber)?.doubleValue ?? 0
                    let file = ((jj["file"] as? String ?? "") as NSString).lastPathComponent
                    self.markLoop(w, at: beat, given: String(format: "the %@ transient %.2f s %@, on the waveform's zero (%.0f dB under the stroke), in %@",
                        direction == "left" ? "previous" : "next", abs(sec - from), direction == "left" ? "back" : "on", db, file))
                }
            }
            do { try p.run(); self.transientTask = p } catch { self.say("the transients could not start: \(error)") }
        }
    }

    // MARK: THE E16 BLOB

    func fitLines() -> Int {
        let n = intConf("midiLines", 12)
        if n > 0 { return n }
        let s = liveScreen(), top = e16.showing ? e16.frameTL().minY : s.minY + 28
        let lineH = CGFloat(intConf("midiBlobSize", 13)) * 1.45
        return max(3, min(120, Int(((s.maxY - 16) - top - (lineH + 30)) / lineH)))
    }
    func midiRecent() -> [E16Line] { Array(midi.log.suffix(fitLines()).reversed()) }
    func midiUpdate() {
        var head: String
        if midi.listening.isEmpty { head = "nothing is open — is a MIDI device plugged in?" }
        else {
            head = "listening: " + midi.listening.map(A1MIDI.portName).joined(separator: ", ")
            if midi.colour == "knob" { head += "   ·  colours: " + (midi.sceneName ?? "none — " + (midi.sceneWhy ?? "no scene")) }
            if !midi.heard { head += "   — nothing heard yet" }
        }
        var lines = midiRecent()
        if lines.isEmpty { lines = [E16Line(text: "turn a knob, press a key", tone: "w", rgb: nil)] }
        lines.insert(E16Line(text: A1MIDI.HEAD, tone: "h", rgb: nil), at: 0)
        e16.set(head, lines, heard: midi.heard)
    }
    func midiShow() {
        guard flag("midiBlob") else { return }
        midi.colour = str("midiColour", "knob"); midi.scenePath = str("midiScene", ""); midi.page = intConf("midiPage", 1)
        midi.start(device: str("midiDevice", ""))
        e16.show(); midiUpdate()
        midiTimer?.invalidate()
        midiTimer = Timer.scheduledTimer(withTimeInterval: 0.2, repeats: true) { [weak self] _ in
            guard let self = self, self.midi.dirty else { return }
            self.midi.dirty = false; self.midiUpdate(); self.tick += 1
        }
    }
    func midiHide() { midi.stop(); midiTimer?.invalidate(); midiTimer = nil; e16.hide() }
    func midiClear() { midi.clear(); if e16.showing { midiUpdate() } }

    // MARK: the page's switches (the Lua's set(what, on))

    func setFlag(_ what: String, _ v: Bool) {
        if what == "follow" {                                  // the playback mode (PlaybackMode.swift), not a private flag
            PlaybackMode.write(v ? "continue" : "return"); objectWillChange.send()
            say(v ? "after a stop: CONTINUE (the insert point follows)" : "after a stop: RETURN (back to the insert point)")
            return
        }
        if A1_FLAGS.contains(what) {
            conf[what] = v; save()
            if what == "blob" { if v { if liveApp() != nil { timeBlob.show() } } else { timeBlob.hide() } }
            if what == "midiBlob" { if v { midiShow() } else { midiHide() } }
            if what == "resume" { if v { if liveApp() != nil { wire.start() } } else { wire.stop() } }
            say((v ? "on: " : "off: ") + what)
        }
    }
    func setMap(_ i: Int, _ v: Bool) {
        var m = maps; guard i < m.count else { return }
        if v { m[i]["off"] = nil } else { m[i]["off"] = true }
        maps = m; save(); index()
        say((v ? "on: " : "off: ") + a1Chord(mapMods(m[i]), "\(m[i]["from"] ?? "")") + " " + ((m[i]["blob"] as? String) ?? ""))
    }
    func removeMap(_ i: Int) {
        var m = maps; guard i < m.count else { return }
        var r = dict("removed"); r[mapId(m[i])] = true; conf["removed"] = r
        m.remove(at: i); maps = m; save(); index(); tick += 1
    }
    func addMap(key: String, mods: String, command: A1Command) -> String {
        let from = key.lowercased().trimmingCharacters(in: .whitespaces)
        guard A1KEY[from] != nil else { return "unknown key name: \(from)" }
        guard command.path.count >= 2 else { return "that is not a menu path" }
        var m = maps
        m.append(["from": from, "mods": a1Words(mods), "menu": command.path, "noKey": true, "does": "Live's " + command.words, "was": "", "blob": command.path.last!.lowercased()])
        maps = m; save(); index(); tick += 1
        return "\(a1Chord(a1Words(mods), from)) presses \(command.words)"
    }
    func setUnit(_ u: String) {
        conf["unit"] = u; save()
        if let t = knownTitle, OSC.isSet(t) { blobPosition(lastBeats[t], written[t]) }
        say("the clock shows " + (["minsec": "minutes and seconds", "bars": "bars, beats and sixteenths", "beats": "beats"][u] ?? u))
    }
    func setLook(family: String? = nil, size: Int? = nil, bold: Bool? = nil) {
        if let f = family { conf["blobFamily"] = f }; if let b = bold { conf["blobBold"] = b }; if let s = size { conf["blobSize"] = s }
        save(); timeBlob.style(fontName(), CGFloat(intConf("blobSize", 30)))
        say("the blob: \(fontName()) \(intConf("blobSize", 30))")
    }
    func setMidi(device: String? = nil, colour: String? = nil, scene: String? = nil, page: Int? = nil, size: Int? = nil, lines: Int? = nil) {
        if let d = device { conf["midiDevice"] = d }; if let c = colour { conf["midiColour"] = c }; if let s = scene { conf["midiScene"] = s }
        if let p = page { conf["midiPage"] = max(1, p) }; if let s = size { conf["midiBlobSize"] = s }; if let l = lines { conf["midiLines"] = l }
        save()
        midi.colour = str("midiColour", "knob"); midi.scenePath = str("midiScene", ""); midi.page = intConf("midiPage", 1)
        if device != nil && flag("midiBlob") { midi.start(device: str("midiDevice", "")) }
        if scene != nil || page != nil || colour != nil { midi.loadScene() }
        if size != nil { e16.style(CGFloat(intConf("midiBlobSize", 13))) }
        midi.dirty = true; if e16.showing { midiUpdate() }; tick += 1
    }
    func setTransient(_ how: String) { conf["transient"] = how; save(); say("the transients: " + how) }
    func lastSeen() -> String {
        if seen.at == 0 { return "No mapped key or Space pressed in Live since A1 started" }
        return "\(a1Clock(seen.at))  last key \(seen.key) met \(seen.focus) → \(seen.did)" + (typing ? "  (typing now)" : "")
    }
}
