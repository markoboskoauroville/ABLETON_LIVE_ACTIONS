#!/bin/bash
# THE PINS: what must not change by accident. Fails when the display name, the bundle id, the executable, the settings file
# names, the App struct (saved window frame) or the one-title guard drift. Run by the workflow before the build.
cd "$(dirname "$0")/.." || exit 1
fail=0
need() { grep -q -F -- "$2" "$1" || { echo "FAIL $1 lacks: $2"; fail=1; }; }
never() { ! grep -q -F -- "$2" "$1" || { echo "FAIL $1 has: $2"; fail=1; }; }
# v49 (15.12.2026): the key tap on its own thread, never on the main run loop (avg 1358 ms, max 283 s: the Mac stopped taking clicks), and its self-watch
need app/A1Engine.swift 'th.name = "A1 key tap"'
never app/A1Engine.swift 'CFRunLoopAddSource(CFRunLoopGetMain(), s'
need app/A1Engine.swift 'func watchTap()'
never app/A1Engine.swift 'NSWorkspace.shared.frontmostApplication, front.bundleIdentifier == BUNDLE else { return pass }'
need build.sh 'NAME="Ableton Live Assistant (Mantra)"'
need build.sh '<key>CFBundleIdentifier</key><string>community.auroville.abletonliveactions</string>'
need build.sh '<key>CFBundleExecutable</key><string>AbletonLiveActions</string>'
need build.sh '-o "$APP/Contents/MacOS/AbletonLiveActions"'
need app/Common.swift 'let APP_NAME = "Ableton Live Assistant (Mantra)"'
need app/Common.swift 'JSONFile("live-actions.json")'
need app/A1Engine.swift '/.config/ableton-assistant-a1.json'
need app/A1Engine.swift '/.config/live-keys.json'
need shared/MackieEngine.swift '/.config/midi-to-mk.json'
need shared/MidiKeysEngine.swift '/.config/midi-to-keystroke.json'
need app/Main.swift 'struct AbletonLiveActions: App'
need app/Main.swift '@main enum Launcher'
need build.sh 'shared/*.swift'
need shared.sha256 ''
need .gitmodules 'MANTRA_MIDI_MODULES'
need app/Main.swift '--studio-shot'
# v49: the menu-bar item is the Ableton Live mark in copper, no text (Marko, 15.12.2026; replaces v39's LIVE AST)
need app/Main.swift 'item.button?.title = ""; item.button?.image = mark'
need app/Main.swift 'HoverCard.attach(to: item, autoPipe: false)'
need app/Shortcuts.swift 'ableton-assistant-shortcuts'
need app/A1Shortcuts.swift 'ableton-assistant-shortcuts.json'
need app/A1Shortcuts.swift 'com.mantra.launcher.box'
need app/Main.swift 'WindowGroup(APP_NAME)'
need app/Updater.swift 'static let repo = "markoboskoauroville/ABLETON_LIVE_ACTIONS"'
need .github/workflows/build.yml 'APP: "Ableton Live Assistant (Mantra)"'
need app/A1Engine.swift 'KeyRoute.route('
need app/A1Engine.swift 'KeyMode.windowIsDialog('
# one title only: the guard of MANTRA_ROOM's check_one_title.sh, adapted to this app
need app/Common.swift 'func enforceOneTitle()'
need app/Common.swift 'w.titleVisibility = .hidden'
for n in didBecomeKeyNotification didResignKeyNotification didResizeNotification didEnterFullScreenNotification didExitFullScreenNotification; do need app/Common.swift "NSWindow.$n"; done
grep -q 'titleVisibility = .visible' app/*.swift && { echo "FAIL titleVisibility = .visible found"; fail=1; }
# no app-level ON / OFF word in the first row
grep -q 'id: "off"' app/Main.swift && { echo "FAIL the app-level OFF is back"; fail=1; }
# the version is drawn once in the window
[ "$(grep -c 'Text("v\\(VERSION)")' app/Main.swift)" = 1 ] || { echo "FAIL the version is not drawn exactly once in Main.swift"; fail=1; }
# v31: the Space path never sets the song position (Marko, 22.11.2026: Space never moves the playhead or the insert point by itself)
SP=$(awk '/func spaceDecide/{f=1} /MARK: THE MEMORY/{f=0} f' app/A1Engine.swift)
[ -n "$SP" ] || { echo "FAIL the Space path was not found"; fail=1; }
echo "$SP" | grep -q 'current_song_time' && { echo "FAIL the Space path sets the song position"; fail=1; }
echo "$SP" | grep -q 'set/loop' && { echo "FAIL the Space path touches the loop"; fail=1; }
[ $fail = 0 ] && echo "pins: OK"
exit $fail
