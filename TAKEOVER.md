# TAKEOVER

**v50, 28.12.2026: the menu-bar mark is the kit orange #e9853b** (Marko, 26.12.2026; was copper #e8a07a). `tests/bar_colour_test.py` reads a pixel of the drawn mark (`--print-bar-colour`: no window, no status item). build.sh runs `xattr -cr` before codesign.

**v49, 15.12.2026: THE E16 SMOOTH, AND THE MENU-BAR MARK (Marko: "E16 control is still stuttering, it's not smooth ... It's slow when I start to do things. It's jumpy and unsmooth."; "the color needs to be copper and actually no text. We need to make Ableton Live symbol there").**
- Cause (measured 15.12.2026, read-only on his open set, `helpers/e16_latency.py old`): AbletonOSC reads its socket only on Live's 100 ms control tick and the v48 engine waited for every turn's answer, so a hand turn piled up: click to Live median 404 ms, 95th 995 ms at a click every 25 ms, up to 17 clicks landing in Live at once (a jump); at a click every 60 ms median 169 ms, 95th 449 ms.
- The fast path: Live's Control Surface **"Mantra E16"** (`helpers/Mantra_E16/__init__.py`, _Framework ControlSurface; the engine copies it into `~/Music/Ableton/User Library/Remote Scripts/Mantra_E16` at every start when it differs). The engine creates the CoreMIDI source **"Mantra E16 Live"** (rtmidi virtual port) and sends every turn at once, fire-and-forget: ch 1 CC <track> = volume by n x 0.1 dB, ch 2 = pan by n units, ch 3 = reset (1 = 0 dB, 2 = C), ch 4 CC 0 = the bank. receive_midi applies it the moment it arrives (detents at 0 dB / C, Live's exact 0.85) and answers on UDP 127.0.0.1:11013 (value, text, ack); a heartbeat every second carries Live's fader curve; value listeners send mouse moves on the bank's tracks.
- The engine draws the rings and the screen at once from the predicted value (the same step rule as the script, a test compares the two), takes Live's answer when every turn is answered (no pull back), and never lets a poll older than 0.6 s overwrite the hand. Drawing: a draw loop at most 50 Hz that always sends the last change (v48: 40 ms throttle plus a 0.25 s redraw, the last ring could lag 250 ms).
- Acceleration (Accel): the first click moves at once by the base step (0.2 dB near 0 dB, 0.5 dB elsewhere, 1 dB below -30 dB; pan 1 unit); only a fast hand (smoothed interval under 60 ms) grows it, to at most 3 x at 10 ms. Shift = 0.1 dB. Remainders below 0.1 dB carry over.
- Without the script (not chosen in Live yet, Live not restarted) the turns go the old AbletonOSC way, with the new acceleration and drawing. GET /state `fast`: live_script, vport, script_install, answers, median_ms, p95_ms. The tab shows FAST PATH ON · LIVE ANSWERS IN x MS, or OFF with the one step.
- ONCE, Marko: start Live again (Live lists new Control Surface scripts only at its start), then Settings > Link, Tempo & MIDI: Control Surface 3 (1 = AbletonOSC, 2 = Suno_Bridge) = Mantra E16, Input = Mantra E16 Live, Output = None; in the MIDI Ports list leave Track and Remote OFF for Mantra E16 Live.
- Measured without Live: the transport leg (virtual CoreMIDI source to a reader to a UDP answer) median 0.38 ms, 95th 2.7-3.6 ms over 300 clicks at 10 ms. NOT yet measured: the new path inside Live (needs the restart and a test set: `python3 helpers/e16_latency.py new --test-set`, refused without the flag because it moves a volume).
- THE KEY TAP (coordinator's finding 15.12.2026 ~08:10: CGGetEventTapList gave the Assistant's filter tap avg 1358 ms, max 283 s, and Marko's Mac stopped taking clicks). v48 ran the tap on the MAIN run loop, so every click and key of the Mac waited whenever the main thread was busy. v49: the tap has its own thread and run loop ("A1 key tap", userInteractive); a mouse-down is only recorded (time, place, target) and looked at on the main queue; the front app comes from the activation notification (no NSWorkspace in the tap); the focus reading is kept warm every 0.1 s off the tap while Live is in front; the set's memory (braceOf) is read on main; byCode / held / typing under tapLock, Live's AX element and the focus cache under axLock; say() hops to main. AX remains in the tap only for a mapped key or Space while Live is in front (bounded by AX timeouts 0.05-0.25 s). Not in this app's hands: shared/MidiKeysEngine.swift's capture tap (only while capturing a key) still sits on the main run loop: MANTRA_MIDI_MODULES, the other worker's.
- The self-watch (`watchTap`, every 5 s): the callback's own time (from entry, lock wait included) is summed; a log line every minute ("key tap: own callback N events avg x ms max y ms; macOS's figures ..."); own average over 5 ms with 3 or more events = the filter off for 30 s then a fresh tap; three times in 10 min = off until the app starts again, said in the tab. macOS's per-tap figure is NOT used to switch off: on 15.12.2026 it showed single samples of 1155-2617 ms for this tap, Macro Recorder's and G815's alike (one event with an old time stamp), which tripped the first v49 build twice.
- Menu bar: no text; `LiveMark` (Main.swift) draws Live's sign (four vertical bars 2 x 14, four horizontal bars 11 x 2, gap 3: ink 25 x 14) as whole-point rectangles in copper #e8a07a, the image exactly the item's size (33 x the bar's thickness), ink margins 4/4 and (H-14)/2 top and bottom (13 high ink for an odd bar), so 1x and 2x land on whole pixels; no pipes (autoPipe off). The state was never in the title; hover card and tooltip carry it, no state dot.

**v46 to v48, 14.12.2026: THE E16 BADGE, ONE OWNER, THE TAG (Marko: "When I click on it, it takes over and then disables in all other apps ... the E16 button needs to be in all applications in the same spot ... right mouse button ... Change lighting ... in Ableton Live Assistant before Ableton Live Assistant title"; "on my E16, I should see who is taking the E16 ... at the right corner ... three letters").**
- `app/E16Kit.swift` = MANTRA_MANIFEST kits/e16-badge (copied unchanged; rule modules/e16-one-owner.md). The badge `ALABadge` (E16Modes.swift) is first in the first row, before the title. LEFT click: the owner file `~/.config/mantra-e16-owner.json` names this app (with the APP's pid), the E16 MODES module is switched on and its tab opens. RIGHT click: the universal light panel (`~/.config/mantra-e16-light.json`). Quit = release.
- The engine (`helpers/e16_modes.py`) no longer writes the owner file and no longer takes the E16 at start: it holds it only while the file names "Ableton Live Assistant (Mantra)" with a living pid (checked 4 times a second), lets go quietly (no EXIT) when another app is chosen, ignores the knobs when it does not hold, takes its lights from the light file (SCREEN off = OLED CLEAR), and writes `MIXING 1-4   ALA` (12 characters of its title, a space, its tag) as the screen's first row. Shift + push knob 4 (OFF) is gone: the E16 changes app only by a badge click. GET /state has `holds_e16`, `owner_is_us`, `screen_sent`.
- The tab has the line THE E16 WORKS HERE / THE E16 WORKS IN <APP> with TAKE IT HERE. v46: the section head follows the engine; the pan ring has its centre mark.
- Nobody named = Application Audio Mixer (Mantra) holds the E16 (its default since v27, kept until Marko says otherwise).


**v45, 14.12.2026: E16 MODES, the first MIXING (Marko: "It needs to work in different modes ... the first mode called Mixing ... vertical 1 is the first channel ... the top one is the level, after that comes the pan, and the two are left for some plugins ... make an E16 special tab ... where I can see the device itself and I can switch it in the modes").**
- The engine is `helpers/e16_modes.py` (the Mantra Python, needs `python-rtmidi`, installed in pyenv 3.10.14 on 14.12.2026). It holds the E16 in OXI Remote Mode on USB1 (the same bytes as AAM's E16Remote.swift): turns = relative CC 1-16 (1..8 clockwise, 127..120 counter), pushes = notes 0-15, Shift = note 16. It draws the title, the 16 labels and the 16 rings (Live's values in the track colours, at AAM's LED brightness `GET 127.0.0.1:8855/e16 led_level`; his 1 % at night = nearly dark). API 127.0.0.1:8976: GET /state, POST /mode, /bank, /inject (the same path as real MIDI), /quit. Log `~/Library/Logs/Ableton Live Assistant (Mantra)/e16.log`. One engine (flock ~/.config/mantra-e16-engine.lock).
- `MODES` is a registry of classes (turn, push, knobs(), title()); a new mode is one class plus a key in MODE_KEYS.
- MIXING: column 1-4 = track bank*4+1..4 (Shift + turn knob 16 = bank), row 1 volume in real dB (0.5 dB a click, 0.25 within ±3 dB, acceleration by speed, Shift = 0.1 dB, a detent at 0 dB, push = 0 dB), row 2 pan (Live units, detent at C, push = C), rows 3-4 "-" (reserved for plugins: the Assistant's MIDI TO MK / KEY STROKE rows on Port 1 still hear them).
- Switching on the E16: Shift + push knob 2 = MIXING, Shift + push knob 4 = OFF (EXIT, the E16 given back; the engine keeps listening). Not knob 1: in AAM's Remote Mode its push mutes the Mac's MASTER; AAM ignores knobs 2-4.
- ONE OWNER: while holding the E16 the engine writes `~/.config/mantra-e16-owner.json` {owner, mode, pid, since}; Application Audio Mixer v42 yields to it (no EXIT, knobs ignored) and takes the E16 back when the file is gone or its pid is dead.
- Live: AbletonOSC `/live/mantra/e16/mix` and `/live/mantra/e16/turn` (abletonosc/README.md; the patch regenerated). The dB math runs inside Live on its own display strings; 0 dB is Live's exact 0.85.
- The tab E16 MODES (`app/E16Modes.swift`): starts the engine when ON (quits it when OFF), polls /state 4 times a second, draws the device (screen line, 4 x 4 knobs with rings in track colours, "VOX Vol" / "0.0 dB"), the mode words and the bank ◀ ▶. TOP keeps it above Live. No Max for Live device: a device would have to be hand-written (.amxd) or built by clicking in the Max editor inside the set Marko was mixing; the tab is the view.
- Proven 14.12.2026 on Vasyl's set (6 tracks): MIDI injected through the engine's input path for all 8 active knobs, each moved only its own track (vol +3.676 dB, pan 14L), each push put it back; all tracks read back exactly 0.8500000238 / 0.0 as before. Engine on the real E16: Remote Mode ACK received. Not seen: the LEDs (the Iriun camera gave no frames), the feel under his hand. tests/e16_modes_test.py runs in the workflow.


**v42, 13.12.2026: ANALYZE IN DJAY PRO (Marko: "If I put some random song inside, I can then open my Ableton assistant and just click 'analyze in DJ Pro' ... The project is basically like a hand in the glove for that song.").** AUDIO tab, action "Analyze in djay Pro" (helpers/djay_fit.py; pure parts helpers/djay_plan.py, tested by tests/djay_plan_test.py in the workflow):
- The FIXED STEP for "analyze the song" from any session: `djayan analyze` (DJAY_ANALYSIS_PRIVATE, djay Pro's BPM, key and own sections, the fluid beat grid; the sidecar `<song>.analysis.json`, schema mantra-song-analysis/1) → this action → tempo map + warp on every song beat + djay's section locators + key. Sections ALWAYS become locators, and ONLY djay's (`djay_sections`, Marko: "only djay Pro's sections count"); a song without them gets none and says "djay sections missing". Ours are never used for locators.
- ANALYZE IN DJAY PRO (in place, ONE undo step): the selected audio clip (Live's selected clip, else the selected track's slot / first audio clip); Live's tempo = djay's BPM; the clip warped (Complex) with a marker on every bar and on every beat of a bar that strays more than 10 ms from straight, so song beat k = Live's beat k (the metronome on the song); the first downbeat on a bar (a whole bar of lead before it, nothing of the audio cut); locators at djay's sections, djay's magic start / saved cues, key changes, and End on the bar after the last sound; Live's scale (root_note + Major/Minor); "<name> | 92.7 BPM | 11B A major" as clip name. Live snaps API locators to its grid (a bar at the usual zoom): the result says which were moved. Live must be stopped.
- FLUID TEMPO SET (`--fluid`): Live's API cannot write arrangement automation (Track has no automation envelopes; only clips), so the tempo map goes into a Live set written as gzipped XML without Live (helpers/djay_als.py, template helpers/djay_template.als = Marko's Untitled.als, clip XML helpers/djay_audioclip.xml): the master tempo as automation (one step per bar, per beat where the bar's beats stray > 10 ms; two events at one time = a step), the song warped on the same points, locators at their exact beats (no snapping), the set's scale (Root, Name 0 Major / 1 Minor), opened with `open -g`. The song is REFERENCED (RelativePathType 1 = relative to the set's folder, Live's own choice for files outside a project; type 3 made it "Sample Offline").
- Songs Folder to Live Projects (helpers/djay_projects.py, djay_project.py): every song of ~/Downloads/tidaldl (only read) → `~/Downloads/tidaldl/Ableton Live Project/<song>/<song>.als` + `<song>.analysis.json` (djayan with --no-sidecar --djay-sections --send, so nothing is written next to the songs; djay watches that folder, so no copies). Log `_TRANSFER_LOG.md` + `_transfer.json` there. The same song in two playlists (same name and size) gets one project. Waits while another program reads djay's Deck 1 (`--djay-sections`).
- AbletonOSC: `/live/mantra/djay/target|fit|check|place`, `/live/mantra/dir|doc` (abletonosc/README.md, the patch regenerated).
- Verified 13.12.2026 on the bench's Song 1 (copy in a throwaway folder): Live read back 360 warp markers, 9 locators (djay's Trim, Intro, Verse, Chorus, Verse, Chorus, Outro, Trim, End) on bars, A Major, the clip online; song beats vs Live's beats max 0.50 ms (rounding of the 1 ms beat times), tempo map vs real time max 0.50 ms, 319 tempo points (637 events), Live's tempo at 8 points of the map equal to the map (136.05 → 92.31).
- **v43, 13.12.2026: which grid.** djayan's fluid beats wobble on programmed music (tracker jitter of 10 to 25 ms, lost beats: White Noise averaged 112.6 against djay's 120.0), which made Live's tempo jump for nothing. helpers/djay_grid.py lays both grids on the song's onsets: a straight grid at djay's BPM (refined to 0.005 BPM, best phase) wins at 90 % of the fluid grid's onset score (75 % when the fluid beats do not average djay's BPM); bars from djay's section starts, else djayan's downbeats. A straight song then has 2 warp markers and ONE tempo; collinear markers are dropped everywhere (1 ms). Test batch: Peggy Gou, Robin S, White Noise, Ann McDonald, Mayales straight; Celebration, Superstition, September, Le Freak, Lovely Day fluid (their raw beats catch more onsets than any smoothing). `djay_fit.py --verify-set <project.als>` opens a project in Live and reads it back (Superstition: D# Minor, 262 markers, beats max 0.75 ms, tempo equal at 8 points; Robin S: A Minor, 2 markers, 120.28, beats max 0.06 ms; both online). `djay_projects.py --force` rewrites sets from the stored analysis, `--reanalyse` asks djayan and djay again.
- **v44, 13.12.2026: the batch only READS sidecars.** Two programs on djay's Deck 1 and inbox collided (this batch's djayan and the bench worker's). Now ONLY djayan run by the bench worker drives djay; `djay_projects.py` reads each song's `<song>.analysis.json` (or its fallback by content in ~/Library/Application Support/Mantra/analysis), a song without one "waits", and a set is written again when its sidecar is newer than the set (djay's sections arrived). The app's own button (one song, Marko's click) may still run djayan. State at 10:10: 21 projects in ~/Downloads/tidaldl/Ableton Live Project from djayan's own analysis WITHOUT djay sections (djay's section reader failed: "the inbox folder must be selected"); they are rewritten by `python3 helpers/djay_projects.py` once the sidecars exist.
- Note for the bench: djay says 92.7 BPM for Song 1 but djayan's beats run at 97.8 on average (local 76 to 136).


**v41, 13.12.2026: THE APP NEVER TOUCHES THE MAC'S VOLUME OR MUTE (Marko: "Please remove this that my Ableton Live Assistant can't control my volume on my computer. No, remove this part of the code completely.").** Not CoreAudio (VirtualMainVolume, mute), not media keys (SOUND_UP/DOWN/MUTE), not osascript. The only thing that moves the Mac's volume is AAM (the OXI E16 master fader, API 127.0.0.1:8855). Gone: KSVolume and the VOLUME kind in MIDI TO KEY STROKE, MKMac and the THE MAC commands in MIDI TO MK CONTROL, Interp.swift (shared repo MANTRA_MIDI_MODULES commit 35e800e). A volume row in an old settings file is dropped on load and the file is rewritten (backups of 13.12.2026 in ~/Backups). Module "audio" is only the track-sync action list (audio_sync.py), no volume: kept. Ableton Live's own track volume through AbletonOSC is not the Mac's volume and stays. MIDI Tools (Mantra) shares the same modules and the same settings files: it must take shared commit 35e800e too.

**THE RULE (Marko, 21.9.2026 and 22.11.2026): Space never moves the playhead or the insert point by itself: stopped = play from the insert point, always.**
(Loop on or off, markers ticked or not, the insert point anywhere. "Play from the loop's start" is a separate command with its own row in CUSTOM SHORTCUTS and no key.)

**Cause of the v21 to v30 bug (found 22.11.2026):** a stopped Space took the `playIntoLoop` branch whenever a loop was ON and the insert point lay outside it (`A1Engine.spaceDecide`, `Transport.decide`): it set the playhead to the loop's start. His I/O keys (v28: the first O turns the loop on) made a far-away loop common, so a click in the last song played from the previous one. It had nothing to do with the length of the timeline.
**The process lesson:** "existing behaviour" is not a reason to keep a branch that contradicts the owner's stated rule. When his rule is written down, every branch that departs from it is listed for him to decide, never kept silently; and a test that encodes behaviour he did not ask for is a liability (the old test "stopped outside the loop: plays from the loop's start" passed while the app did the wrong thing). A new key that changes state (O switching the loop on) must be checked against every command that reads that state.


- `app/Common.swift` (shared: words, JSONFile, Chord, HotKeys), `app/Module.swift` (the LiveModule protocol, MODULES), `app/Main.swift` (Umbrella: status item, menu, window), one file family per module (`A1*.swift`, `Mackie*.swift`, `MidiKeys*.swift`).
- A new module: a class implementing LiveModule, added to the list in Umbrella.init.

**25.10.2026, v5.** Marko: "It's cutting the text." The window was `.frame(width: 640)` with `.contentSize`; the row of
marker and loop keys was wider, so SwiftUI widened and centred the whole page and every line lost both ends. Now: resizable
(min 640 × 480, first 820 × 820), the page in a GeometryReader at exactly the window's width less 2 × 24 and clipped, texts
wrap; the keys in two rows. Checked by a window screenshot. Restarting the app restarts the OSC router on 11002 (the CQ
MixPad Tutorial reconnected by itself).

**27.10.2026, v6–v9: MACROS.** `app/Macros.swift` lists the macros (name, script, about); RUN runs
`helpers/<script>` with the Mantra Python, CHECK with `--dry`, each printed line shown, the last is the verdict. The first
macro, `helpers/macro_cq12t.py`: (1) `helpers/mixpad.py` opens CQ MixPad on the MacBook Pro screen (Rectangle), chooses
the CQ12T in "Choose Unit", clicks Connect, CONFIG › USB/SD (an icon tab, clicked at its place in the window) › Stream
Mode Multitrack; CoreAudio must then show 16 × 16; (2) Live's devices from Log.txt and Ext. In/Out mono 1…N from
AbletonOSC, else Live's Settings opened and Marko asked by voice, polled 3 min; (3) track N → Ext. Out N / Ext. In N,
each selected alone, the whole set read back. OSC goes through the router on 11002 when the app holds 11001.
The window is in tabs since v8 (Umbrella.tab, kept in live-actions.json), MACROS first.

**27.10.2026, v11–v12.** AUTO (Macro.auto, `macroAuto` in live-actions.json): the module polls Live's main window
title every 3 s by accessibility; a new title = a set opened → 4 s later `--auto` (MixPad only when the Mac does not see
16 × 16, tracks already right untouched). AUTO cannot see the CQ's input sources without MixPad: after a factory reset
press RUN. v12: RUN sets the CQ's inputs 1–10 to USB (`mixpad.set_input_source`), connect() answers "Connection lost".

**27.10.2026, v13.** The mixer side is a CQ scene: `mixpad.recall_scene` / `store_scene` ("Live Multitrack", HOME ›
SCENES; Recall asks Continue? → OK; Store New in the first empty row, then Rename). RUN recalls it, or sets inputs
1–10 to USB and stores it when missing; macro_names LIVE → MIXER overwrites it. Stream Mode is a system setting, still
read and set apart.

## v18, 31.10.2026: TOP

TOP on the first row between the version and PERMISSIONS / ✕ (UserDefaults "onTop", NSWindow.level .floating). `Word`
(Common.swift) is an Accessibility button; give it `id:` only on the first row (`off`, `top`), never in a module, so a
build's relaunch presses the app's OFF and not a module's. ✕ is `close`, PERMISSIONS `permissions`.


## From the former README (9.11.2026)

# Ableton Live Assistant (Mantra) (until 22.11.2026: Ableton Live Actions (Mantra))

**One app for everything that fits Ableton Live to Marko's hands.** Marko, 13.10.2026: *"Same principle as Davinci
Resolve: we need to create Ableton Live actions. Right now everything what's related to Ableton Live can be under the
same roof."*

`/Applications/Ableton Live Assistant (Mantra).app`, signed "Mantra Apps", built by `./build.sh`; the star opens it. A `LIVE AST` item in the menu bar (`LIVE` until v37, `ALA` in v38) reaches every module; the window has a section per module with ON / OFF.

| Module | From | What it does |
|---|---|---|
| ABLETON ASSISTANT A1 | MANTRA_STAR `apps/a1.lua` + `a1_*.lua`, `a1_ears.py`, `a1_transients.py` | Space continues, markers, the loop on transients, the clock blob of the insert point |
| MIDI TO MK CONTROL | MANTRA_MACKIE (`mackie.lua`, `mcu.lua`, `live.lua`, `rules.lua`) | a knob on a MIDI controller becomes a Mackie Control command in Live |
| MIDI TO KEY STROKE | MIDI_TO_KEYSTROKE (`midikeys.lua`, …) | a knob's CC or a key's note becomes a key stroke, or the Mac's volume |
| MACROS (v6–v13, 27.10.2026; the first tab since v8) | `app/Macros.swift` + `helpers/macro_*.py` | pre-recorded runs, a name and RUN (CHECK only looks). The first: **Map Channels to Allen & Heath CQ12T**: the CQ on USB in multitrack (16 × 16 in CoreAudio), Live's audio in/out the CQ12T (Log.txt; if not, Live's Settings opened and Marko asked by voice), then the CQ scene "Live Multitrack" recalled (names, inputs 1–10 from USB; stored by itself when missing), then track N → Ext. Out N and Ext. In N for 1–16, each track selected alone and the whole set read back; AUTO runs it when a set opens |
| AUDIO (v19, 7.11.2026) | `app/AudioActions.swift` (the MACROS module, a second list) + `helpers/audio_sync.py` | a new category of actions on audio. The first: **Sync Track 2 to Track 1**: the same music from two recorders, track 1 the master; found by the onset envelope of the whole files (Shazam-like), then measured to the sample every 20 s, audio 2 stretched onto track 1's clock (a dropout becomes a hard cut), and exported: two WAVs of exactly the same length in "<track 1 file> SYNC". RUN also puts the synced audio 2 on a new track at track 1's place and switches the old clip off; CHECK only measures. Without Live: `python3 helpers/audio_sync.py --a A.wav --b B.wav --out DIR` |
| MACROS: Names between Live and the CQ12T (v10) | `helpers/macro_names.py`, `helpers/mixpad.py` | MIXER → LIVE (CQ MixPad CONFIG › INPUTS names → track names) or LIVE → MIXER (track names → each input's Name/Colour, 6 characters); CHECK lists both |

**ON / OFF and ✕ (v3, 19.10.2026).** The first row of the window is ABLETON LIVE ASSISTANT ON / OFF (ABLETON LIVE ACTIONS until v20), the version, and ✕
at the far upper right (Marko: "In the top of every user interface, there will now be an on/off switch"; "It's far
upper right corner. There is X to close the dialog in every dialog"). Running is ON; OFF stops every module and quits.
✕ (and the title bar's close) closes the window only: the app stays on, and the star's open or Settings… brings it back.
The colour palettes and the `--midikeys-dry` window have the same ✕.

Each module is one Swift file family under `app/` implementing `LiveModule` (`app/Module.swift`); hot keys are armed
only while Live is in front. Python helpers (audio analysis, AbletonOSC) live in `helpers/` and travel inside the app.
Module on/off: `~/.config/live-actions.json`.

**The OSC router (v4, 24.10.2026).** AbletonOSC answers only to UDP 11001, so only one app could ever hear Live. A1's
wire holds 11001 and now also listens on **127.0.0.1:11002**: any other app sends its OSC there (not to 11000), the
router passes it to Live from the 11001 socket, and every answer is given to A1 and copied to every app heard from in
the last two minutes. The window's A1 line says how many apps it serves. The router runs while A1 is on. A client:
bind any port, send to 11002, read the answers for your own addresses (SANTOSHI_CONCERT_MIX `tools/osc.py`).

## Live's OSC: USE, LET GO (v17, 31.10.2026)

The OSC router on 11002 (v4) is gone. Marko: *"You use it and you let go. Always like this."* No program keeps Live's
answer port 11001: a question takes the shared turn (flock `~/.config/liveosc.lock`), binds 11001, reads its answer and
lets go; orders go straight to 11000. The code: `app/LiveTurn.swift` (copied into every Swift app that talks to Live),
`helpers/liveosc.py` (Python), MANTRA_STAR `a1_ears.py` (Lua through Hammerspoon). `tests/fake_abletonosc.py` stands in
for Live when it is closed. Proven: with this app and A1's ears running, two more programs asked 50 questions each at
once, all 100 answered, nothing on 11001 at rest. Converted the same day: CQ MixPad Tutorial v23, Opening and Closing
v11, OXI v30, the Teacher, the Command Guide, the Santoshi tools; already sharing: Mantra Mackie and Stem Separation
(they never bound it).

## Building (v19, 7.11.2026)

Compiled only by GitHub (MANTRA_MANIFEST compile-on-github.md): `.github/workflows/build.yml` (the manifest's
mac-swift.yml) builds on every push to main and releases `app.zip` as Latest. On the Mac:
`gh release download --repo markoboskoauroville/ABLETON_LIVE_ACTIONS --pattern app.zip -D /tmp/x --clobber`, then
`ditto -x -k /tmp/x/app.zip /Applications` and `codesign --force -s "Mantra Apps"` on the app.

**13.11.2026, A1 off Hammerspoon.** The star's row `a1` opens this app (A1 tab; STAR_SWIFT rows.json kind app). MANTRA_STAR apps/a1.lua is no longer loaded (the star's LUA_ROWS) and is switched off in the running Hammerspoon; the page :8849 is the A1 tab. Only one program may hold A1's key filter: never run the Lua A1 and this module together.

## State at close, 13.11.2026

13.11.2026: A1 is off Hammerspoon; the star row opens this app.

## Menu-bar hover card and pipes (v21, 16.11.2026)
Marko: "with all my apps on the menu bar, make a comprehensive pop-up menu. When I hover over, I want to see what is it and what is it doing." and "for my apps always make a pipes before and after so I know where one app ends and other begins." `app/HoverCard.swift` is the shared kit file (MANTRA_MANIFEST kits/menubar-hover, rule modules/menubar-hover.md): hovering the item about 0.4 s shows a card with name, what it is, state and live lines; a thin grey pipe stands before and after the visible title. The app supplies its lines in the `HoverCard.attach(...)` closure. Test without a mouse: launch with `--hovercard-shot`. Change the lines in the app; change the module only in the kit.

## v21, 22.11.2026: renamed to Ableton Live Assistant (Mantra), and the insert-point bug

Marko, 22.11.2026 (momentaryupdates.md): rename to Ableton Live Assistant; stopped, he clicks the waveform to move the
insert point and presses play: it starts from the OLD place.

**Renamed:** app bundle, display name, window title, ON / OFF row, menu-bar tooltip and hover card, permission texts,
build.sh, the workflow's APP. **Kept on purpose:** bundle id `community.auroville.abletonliveactions` and the signature
"Mantra Apps" (Accessibility stays granted, UserDefaults stay); the executable `AbletonLiveActions` and the App struct
of that name (SwiftUI saves the window frame under it, `pkill -x` scripts use it); `~/.config/live-actions.json` and
`ableton-assistant-a1.json` (his settings); the repo `ABLETON_LIVE_ACTIONS` and the folder
`~/Developer/ABLETON_LIVE_ACTIONS` (ABLETON_TEACHER, Queen's ableton.py and the SANTOSHI tools import
`~/Developer/ABLETON_LIVE_ACTIONS/helpers/liveosc.py` by that path); the module names (ABLETON ASSISTANT A1 ...).
v20 has no updater, so it cannot find v21: install v21 once from the release; from v21 on the app asks at start
(`app/Updater.swift`, kit mac-updater, repo ABLETON_LIVE_ACTIONS, asset app.zip).

**The bug:** `A1Engine.filter` turned every Space into Shift+Space (Continue Playback) followed by Cmd+Shift+Space. Continue
Playback starts where Live last stopped, so a stopped Live ignored the insert point he had just clicked. Now
`Transport.decide` (`app/Transport.swift`): playing -> Shift+Space stops, then the insert point is planted on the playhead
(unchanged); stopped -> a plain Space (Live starts at the insert point wherever it is now, nothing planted after);
loop case kept (the playhead goes to the loop's start, then Continue Playback). "Is Live playing" is asked of Live afresh
at every Space (0.3 s); no answer: the cached reading only while it is under 1.5 s old; else a plain Space.
Tests: `tests/transport_test.swift`, run by the workflow before the build (a model of Live's transport, not Live).

## v22, 22.11.2026: round 1 corrections (Fable scored v21 7 of 10)

- **One title only:** `enforceOneTitle()` / `watchOneTitle()` (Common.swift) hide the system title in every state (key, resign,
  resize, full screen, minimise, TOP); `tests/pins.sh` guards it.
- **No app ON / OFF** (modules/no-on-off-button.md): the first row has no ON / OFF. The old OFF did nothing but
  `NSApp.terminate` (applicationWillTerminate switches every module off), so nothing is lost: ✕ now quits the app, refused
  with a line in the window while a macro or action runs. The window's red button and the title bar close only the window.
  The per-module ON / OFF and the green dots on the tabs stay (features). There is no login item and no auto-start in the
  app (the AUTO of a macro is per macro: it runs when a set opens, and stops when the app quits). A relaunch quits the app
  by its menu Quit (`macro ax-quit`), no longer by the first row's OFF.
- **Version once** (first row, tap = releases page).
- **MIDI TO MK CONTROL and MIDI TO KEY STROKE tabs are LIVE copies**, not links: the same sources as MANTRA_MIDI_TOOLS (diff
  4 to 16 lines per file), ON in `~/.config/live-actions.json`. Both apps read and write the same files
  `~/.config/midi-to-mk.json` and `midi-to-keystroke.json`, open the same MIDI sources and each installs its own key tap. With both
  running and a module ON in both, one knob would fire twice (two Mackie commands, two keystrokes). Nothing guards it
  (neither app looks for the other). MIDI Tools' own modules are OFF in `~/.config/midi-tools.json` and the app is not
  running today. Nothing was removed (no downgrades); decide later which app keeps them.
- **The app's log:** `~/Library/Logs/Ableton Live Assistant (Mantra)/app.log` (AppLog): start, quit, "[Updater] ..." lines, A1's
  "Space: ..." decisions, refused quits. v21 wrote no file (NSLog only, nothing found in `log show`): the silent-failure finding.
- **Hands:** on 22.11.2026 I edited `~/.config/star-rows.json` (the live copy of STAR_SWIFT rows.json, which the star reloads by
  itself) and removed `/Applications/Ableton Live Actions (Mantra).app` with `rm -rf` of that one bundle, by hand, because the
  rename needed one star row with the new name and no second copy; no Queen route or macro exists for either. `star apps`
  lists the app once, running, and `star open` answers "running".
- **Pins:** `tests/pins.sh` (display name, bundle id, executable, settings file names, App struct, repo of the updater,
  one-title guard, no app OFF, version once) and a workflow step that mutates `Transport.decide` back to Continue Playback and
  requires `transport_test` to FAIL.

## v23, 22.11.2026: his click while Live plays

Marko (momentaryupdates.md, 22.11.2026): while the playhead runs he clicks on the waveform and the assistant does not
register the new place. The v21 fix (stopped: plain Space) was real but it was only the other half: stopped + play.
The case he means: PLAYING, he clicks (the insert point moves, Live plays on), Space: v21 stopped and planted the insert
point on the playhead (Shift+Space, Cmd+Shift+Space) and threw his click away. Now `Transport.decide(..., userMovedWhilePlaying:)`:
plant only when he is known NOT to have clicked since this play began; moved or unknown, stop only. Live gives no reading of
the insert point while playing (AbletonOSC's `current_song_time` is the playhead; the insert point is not among its properties),
so the signal is the mouse-down the key tap already receives (`A1Engine.noteClick`: left button, Live in front, inside Live's
window, not on a control by Accessibility role; `Transport.clickCounts`). After a stop that planted nothing the playhead is
not his insert point: `stopHold` keeps `sample()` from writing the stop position into the file beside the set until he moves
it. Not built: a jump of the playback to the click (the pointer cannot be turned into beats); the log lines
"click in Live while playing: role ..." in ~/Library/Logs/Ableton Live Assistant (Mantra)/app.log show what each click was.

## v24, 22.11.2026: what Live's Accessibility says under the pointer (read-only probe)

Probe: 1600 `AXUIElementCopyElementAtPosition` hit-tests on a 40 x 40 grid over Live 12's main window (set ETHNO_ORCHESTRA,
Arrangement view, browser closed), no clicks, no mouse move, no key. Results (element role, title; parents):
- **Arrangement timeline** (the waveform / clip area, half of all points): AXStaticText "Clip/Device Drop Area ..." under AXGroup
  "Arrangement". Clips and empty space answer the same. This is the only thing a click counts on.
- **Track headers** (names): AXRow / AXOutline "Track Headers". **Mixer strip beside them:** AXSlider "Track Volume" and
  "Track Pan", AXCheckBox "Track Activator" and "Solo/Cue", AXPopUpButton "Input Type / Input Channel / Output Channel",
  AXTextField "Return Track Title Bar", AXGroup per track. **Loop brace / ruler:** AXGroup "Loop Brace". **Arrangement Controls**, "Main",
  "Waveform Vertical Zoom Level" (AXSlider), "Optimize Arrangement Width" (AXCheckBox). **Transport bar and its buttons:** plain
  AXGroup without a title at the top of the window (no AXButton). **Status bar:** AXGroup "Status". **Device Detail:** AXGroup.
- Browser: not open in this layout, not probed.
- Consequence: v23 (any element that is not a control) would have counted the transport bar, the track headers, Device Detail
  and the status bar as moving the insert point, because they are plain groups. v24 counts only AXStaticText under "Arrangement"
  and not under "Track Headers", "Loop Brace" or "Device Detail" (`Transport.clickCounts`). Mixer faders, solo, popups, the
  transport and the track names are told apart from waveform clicks. A click on the timeline's ruler (the Loop Brace group)
  is not counted: it moves the playhead, so the plant after a stop is right. If Live changes its AX names, no click counts and
  the behaviour falls back to v21 (plant always); the log line "click in Live while playing: role ... above it ..." shows it.

## Open points (written 22.11.2026, not to do now)
1. A real reading of the insert point (a small AbletonOSC handler for the song's start / insert position) would replace the
   tap guess and also catch keyboard and MIDI moves. To try only when Live is idle and Marko agrees; first check that Live's
   API exposes it.
2. The jump-to-click question, still Marko's to answer: when he clicks during playback, should playback jump there at once?
3. The two MIDI modules (MIDI TO MK CONTROL, MIDI TO KEY STROKE) live in two apps (this one and MANTRA_MIDI_TOOLS), same settings
   files and the same MIDI sources: decide which app keeps them; nothing guards a double grab.
4. Window captures at the minimum width 640, after TOP, after a resize and full screen: the window sits on another Space while
   Live is full screen, Accessibility lists no window for it, and nothing was resized without taking his screen.
5. FIRST item of the next version: A1 writes no log line for its key tap. Log, with a time, when the tap is installed, when macOS
   disables it (tapDisabledByTimeout / ByUserInput) and when it is enabled again, so "the Space filter is active" is read from
   the log and not inferred from CGGetEventTapList.

v24 installed 22.11.2026 05:19 (AX quit of v23 pid 3184 at 05:19:28, v24 pid 10390 started 05:19:29 with `open -g`, tap enabled
when checked 6 s later, the updater line "v24 is the newest" at 05:19:33). v23 never saw a test: its log held only start and updater lines.

## Confirmed by Marko, 22.11.2026 (v24 tested; v25 installed 05:44, pid 34439)

Marko, 22.11.2026, after testing v24: "Ableton Live is working. Thank". Final decision table (Transport.decide):
| State | Result |
|---|---|
| playing, no click in the arrangement since the play began | Shift+Space stops, then Cmd+Shift+Space plants the insert point on the playhead |
| playing, clicked in the arrangement | Shift+Space stops, nothing planted, his place stays |
| playing, click unknown (key tap was off) | stop only |
| playing, follow switch off | stop only |
| stopped | a plain Space: Live plays from the insert point (loop case: the playhead to the loop start, then Continue Playback) |
| Live's state unknown | a plain Space, nothing planted |
The log of his test (05:25 to 05:40Z): 3 clicks seen, all AXStaticText under Arrangement and counted; each followed by "yes -> stop";
every stop without a click was "no -> stopAndPlant"; every stopped Space was "play from the insert point". No tap gap, no "unknown".
v25: `--studio-shot <png> --width N` renders the window off screen (rest, after TOP, after a resize; title hidden in all three, 640 wraps the
tab row to two lines, nothing cut) and the log has "key tap installed / disabled by macOS / re-enabled".
Open points still: a real insert-point reading from Live (AbletonOSC handler), the jump-to-click question (Marko's, unanswered), and the
two MIDI modules: decided 22.11.2026 to live in both apps as one shared module (being built).

## v26, 22.11.2026: the MIDI modules are shared with MIDI Tools (Mantra)

Marko, 22.11.2026: "All the MIDI modules should only be actually in both places. We are sharing the modules ... they also share the
settings. It's the same thing, just in different views." The two tabs MIDI TO MK CONTROL and MIDI TO KEY STROKE now come from the
public repo MANTRA_MIDI_MODULES (git submodule `shared/`, pinned by commit; `shared.sha256` is checked by the workflow, so this
app and MIDI Tools build from byte-identical sources). One on / off state, `~/.config/mantra-midi-modules.json` (made from the old
`live-actions.json` and `midi-tools.json` keys: ON); one engine: the owner lock `~/.config/mantra-midi-owner.lock`; the other app is
a view and says "runs in <name>". A1MIDI.swift (the E16 blob) stays here only: it shows incoming MIDI through its own input port, no action.
Log lines: "midi owner acquired / released", "<module> engine started / stopped here", "midi: runs in ...".

## v27, 22.11.2026: command mode or typing (Part 1 of his request)

Marko: "when I press control space to search some software in my computer, I still am not able to type these letters ... When I'm
inside the dialogue box ... it should be free ... Only when I'm in the command mode, then I have command keys."
**Cause:** `A1Engine.filter` acted on his keys whenever `NSWorkspace.frontmostApplication` was Live, and asked only Live's OWN focused
element (`focusRole()`, A1Engine.swift ~line 274 and 441): Launcher (Mantra)'s `BoxPanel` is a non-activating key panel (STAR_LAUNCHER
Sources/Box.swift), so Live stays the front app and its own focus is still the arrangement, therefore every 1, 2 and letter was eaten
(case a). Inside Live the check was a text role on Live's focus only and the `typing` flag set by Cmd+R and Cmd+F; dialogs, sheets,
other windows and Live's own fields that report no text role slipped through (case b).
**Now:** `KeyMode.decide` (app/KeyMode.swift, pure, tested in the workflow): a key is a command only when Live is in front, the focused
element (system-wide, `readFocus`) belongs to Live, is not a text role (AXTextField, AXTextArea, AXComboBox, AXSearchField) nor a settable
string, the focus is not in a dialog / sheet / a window of Live other than the main one, and the rename-or-search typing flag is off.
When the system-wide focus cannot be read, the floating windows of other apps are asked for a focused text field (`otherHolder`);
when nothing is known the key is free. Every decision is in app.log ("key 1: command" / "key 1: free: <reason>") and the A1 tab shows
COMMAND or TYPING with the reason. Tab now ends typing like Return and Escape.

## v28, 22.11.2026: CUSTOM SHORTCUTS with CAPTURE, I and O as in an editing program, the Launcher's announcement

**Custom shortcuts** (Marko: "capture any key to these commands I already predefined"): they were A1's key mappings (A1_DEFAULT_MAPS plus his own
in ~/.config/ableton-assistant-a1.json, the rows of THE KEYS in the A1 tab, which stay). The new tab CUSTOM SHORTCUTS (`app/ShortcutsTab.swift`) has a row
per mapping: the key, CAPTURE (the next key or combination, Esc cancels, 15 s), RESET, RESET ALL. His keys are overrides in
`~/.config/ableton-assistant-shortcuts.json` (schema 1, atomic, by physical key code with the layout's label; a missing file = the original keys; a bad one
= the originals and a note in the tab and the log). The model is pure (`app/Shortcuts.swift`, tests/shortcuts_test.swift): capture frees the old key,
clash with another of his keys offers SWAP, a Mac shortcut or a key of Live's menu (read from Live) is told first with SAVE ANYWAY / CANCEL. The capture
swallows the key (it never reaches Live) and `index()` uses the new key at once.
**I and O** (Marko: "I want to make them like in any editing software ... in English is I o"): `LoopMarks.decide` (app/LoopMarks.swift, pure, tested).
I = the loop brace's start where he is now, O = its end there and the loop on. Where he is now: `current_song_time` asked at the press; while playing
half of the round trip is taken back at the tempo (`LoopMarks.atPress`; the log says the round trip in ms and what was taken back), stopped = the insert
point. Rules: I keeps the OUT, O keeps the IN; the new mark wins: when it would cross the other end, the other end moves so the brace keeps its length
(a bar when there was none), never below 0; the first O turns the loop on, I leaves the switch alone; snapping is per key (SNAP OFF / BEAT / BAR in the
tab, default OFF); the ticked-marker loop and I / O: the last action wins (as before: I / O clear the ticks, ticking clears the marks). The transient
versions are ⇧I and ⇧O (free in Live's menus and in his map). The brace is set with the existing `sendBrace` (start 0, length, start). Not verified in Live:
what Live does with the playhead when the loop start moves while the playhead is outside the new loop.
**Launcher's box:** `com.mantra.launcher.box` (userInfo open, pid) read in `A1Engine.watchLauncher`: while open every key is free, ended by "closed", by a
click in Live, or after 60 s. STAR_LAUNCHER v6 posts it (source committed; it is a private repo and cannot be built on GitHub until it is made public).

## v31, 22.11.2026: Space never moves the playhead (the fix and the audit)
Every place that sets the song position or plants the insert point: (1) `spaceDecide` the plant after a STOP (Cmd+Shift+Space, only when he did not click: his rule a, kept); (2) `restoreTick` (put the insert point back at a start of Live, the "resume" feature, once at set open, never on Space); (3) `jumpToTransient` (his Up/Down arrows and Shift+I/O: deliberate commands); (4) `playLoopStart` (the old Space jump, now a command with no key); `sample()` writes the stopped position to the file beside the set only when it moved and `stopHold` keeps it from writing a stop position that is not his insert point; the file is read only at the start of a set (`restoreTick`), so it cannot feed an old position back during a session. Size of the timeline: nothing depends on it (positions are Double; OSC carries float32, whose step at 7200 beats is 1/2048 of a beat, about 0.25 ms at 120 BPM). The cause was the loop, not the length.

## v34, 24.11.2026: PHONE REMOTE module, and the playback mode is "follow"

- New module PHONE REMOTE (`app/RemoteModule.swift`, `RemoteLive.swift`, `RemoteServer.swift`, `RemotePeaks.swift`): the
  server of the Android app Ableton Live Remote (Mantra) moved here from the retired "Ableton Live Remote (Mantra).app".
  Port 8966 (HTTP + WebSocket; MANTRA_PORTS `ableton-live-remote`), Bonjour `_mantralive._tcp` (Info.plist now carries
  NSLocalNetworkUsageDescription: macOS asks once to allow the local network), adb reverse 8966 and 15900 → 5900,
  `/features` + order `c=feature&id=module:<id>|a1:<flag>&v=1|0`: the phone sees and switches the modules and A1's flags.
  It asks Live only while a phone is connected (the shared turn, one combined question per look).
- `PlaybackMode.swift`: the playback mode (`~/.config/mantra-live-playback-mode`, `return` | `continue`), acted on by the
  watcher in AbletonOSC's Mantra patch after ANY stop. A1's "follow" flag reads and writes it (follow = continue); its
  row in the A1 tab is now the two pictograms. The Space decision itself (Transport.swift) is unchanged.

## State at the close of 24.11.2026 (v36)
PHONE REMOTE tab serves Ableton Live Remote (Mantra) on 8966 (v34); AbletonOSC handlers /live/mantra/remote/state, /remote/clips, /remote/track_ids, /start_time, /playback_mode, /play, /pause, /stop, /paused (patch backup in abletonosc/). v35 phones dropped at the first failed send; v36 PAUSE. Open: allow Local Network for the Assistant if macOS asks; two polling loops not merged; v34 release missing (tag remains).

## v37, 28.11.2026: every custom shortcut tested in Live, five causes fixed

Marko (momentaryupdates.md, 28.11.2026): "Please go and test all my custom shortcuts ... let me know why they don't work. What was the
issue, and fix the bugs?" His overrides (~/.config/ableton-assistant-shortcuts.json, untouched, byte-identical before and after):
row "1" zoom out on key 2, row "2" zoom in on key 3, "loopstart" (play from the loop's start) on ⌥Space.

**Tested how:** Live 12.4.7 with the copy "STRESS TEST 24.11.2026.als" (25 tracks, all muted by OSC, metronome off; quit with
Don't Save, the .als untouched), keys as real key events by Macro Recorder (`Send "{3 down}{3 up}"`: a bare `Send "3"` types text
with key code 0 and never reaches A1), Live fronted by WinActivate plus a click, every key read back: app.log "key X: command",
Live's state by AbletonOSC (is_playing, current_song_time, Song.start_time, loop, cue points, selected track, track order, clip
count), View/Edit menu ticks by Accessibility, zoom and track height by window captures compared pixel by pixel.
**Test trap:** while Macro Recorder's input lock is held it swallows every key that is not its own, so A1's OWN posted keys (Space,
⇧Space, ⌥−) never reached Live and were replayed into Marko's front app when the lock lifted (spaces and −/+ went into Firefox,
DaVinci Resolve and iTerm2 on 28.11). Test A1's posted keys with `POST 127.0.0.1:8829/through {"ms":2500}` inside the guard.

**The causes (v36):**
1. **Space dead since ⌥Space was captured** (A1Engine.filter): `if let maps = byCode[code] { for m in maps where same(...) ...; return pass }`
   returned every key whose CODE had a map to Live when no map matched its modifiers. ⌥Space put a map on Space's code, so a plain
   Space went straight to Live: no stop-and-plant, no play from the insert point (app.log 24-28.11: 43 "key Space: command", 0 Space
   decisions, "0 space bars swapped"). Fix: `KeyRoute.route` (app/KeyRoute.swift, pure, tests/keyroute_test.swift + a mutation in the
   workflow): a map wins only when code AND modifiers match, else the key falls through to its built-in handling (Space, ⌘R rename,
   Return/Escape/Tab). A captured ⌘R or ⌥Return now works too; keyUps follow their keyDown through `held` for Space as for maps.
2. **⌘↓ / ⌘↑ and ⌥↓ / ⌥↑ used no reading of the selected track**: AbletonOSC sends selected_track, num_tracks and
   signature_numerator as integers; A1 read them `as? Double` (nil for an Int). ⌘↓ walked from a stale index (from 23 it went to 3);
   ⌥↓ dragged TRACK 1 whatever was selected ("track 1 moved down" with track 24 selected). Fix: `oscDouble` everywhere; move-track
   asks Live at the press and moves nothing when it is not known.
3. **⇧1 / ⇧2 (track height) did nothing**: they posted ⌥keypad−/+, which Live ignores; ⌥− / ⌥= on the main keys change the
   selected track's height (proven with Macro Recorder). The maps now send those; posted keypad keys also carry the numeric-pad flag.
4. **⌥Space (play from the loop's start) never played**: it set the playhead and posted ⇧Space; Continue Playback starts where Live
   last stopped, not at a playhead set by OSC (measured with A1 off: played from 0:06 with the playhead at 2:28). Now by OSC:
   stopped, `/live/mantra/start_time` = loop start then `/live/song/start_playing`; playing, the playhead jumps there.
5. **Keys were commands inside Live's Settings**: Settings is an AXStandardWindow with AXMain true, so v36 did not see a dialog
   (an h in Settings split a clip). `KeyMode.windowIsDialog` (tested): Settings / Preferences by title, any non-standard subrole,
   a non-main window; a plug-in window (AXFloatingWindow titled "<device>/<track>") is part of his work: commands stay.

**Suspicion "a plug-in window kills the shortcuts": disproven for FabFilter Pro-Q 3.** AX readings (focused element, its window,
subrole, AXMain, v36's verdict): (a) only the main window: AXStaticText in "STRESS TEST", standard, main: command. (b) plug-in open,
arrangement clicked: the main window, command (Live hid the plug-in window on that click). (c) plug-in window clicked (title bar and
body): Live's focused WINDOW is the plug-in (AXFloatingWindow) but its focused ELEMENT stays in the main window: command, F3 toggled
the mixer. (d) second window open (title "", AXStandardWindow, main when focused) and main clicked: command. (e) Settings: AXRadioButton
in "Settings", standard, main: v36 command (bug 5); Export Audio/Video is an AXDialog: free. (f) clip rename (⌘R): Live reports
AXStaticText, no text role: only A1's typing flag frees the keys (h after ⌘R: "free: typing began"). The 28.11 01:15 run of "a dialog
or another window has the keys" (h, o, l, Space) came after clicks whose hit-test was "AXWindow, above it Live" (a window with no
Accessibility inside: a plug-in's own view) and Live's menu bar, in an Untitled set: a window with a non-standard subrole or AXMain
false held Live's focused element. Not reproduced; v37 keeps any plug-in window (floating, "<device>/<track>") as commands.

**Also seen, not changed:** ⌘F with the browser hidden opens Live's search and Live keeps the keyboard in that search field even
after a click on the title bar: every key is then typed into the search (correct by his rule) until he clicks in the arrangement.
A click on a clip while playing counts (AXStaticText under Arrangement) and the Space stops without planting, but Live's playback
mode "continue" (AbletonOSC watcher) then sets Song.start_time to the stop position anyway (start_time 176.8 after the stop): the
v23 rule (his click while playing is kept) and the v34 playback mode disagree; his decision. His own 28.11 clicks were "AXGroup under
Arrangement" (empty lane), which v24 does not count.

Installed 28.11.2026 02:01 (AX quit of v36, ditto, codesign "Mantra Apps", `open -g`: "v37 started", "key tap installed",
"[Updater] v37 is the newest"). Run 46095799181 green (keyroute_test 32 passed and its mutation failed as it must, keymode_test 28).

## v38, 29.11.2026: the menu-bar item reads ALA

Marko, 29.11.2026: "In my Live Assistant, it has its entry in the menu bar. It says just only LIVE. I want it written Live
Assistant as abbreviation of three letters, whatever that is." The status item's title is now `ALA` (Ableton Live
Assistant), one line in `app/Main.swift`, pinned in `tests/pins.sh`. Pipes, hover card, menu and actions unchanged.
Searched MACRO_SKILLS, the other projects in ~/Developer, ~/.hammerspoon and the star's rows: nothing found the item by
the title "LIVE" (the star finds the app by path and bundle id). The window's "ABLETON LIVE" line (Live running or not)
is not the menu-bar item and stays.

## v39, 29.11.2026: the menu-bar item reads LIVE AST

`ALA` (v38) was a misreading in the brief. Marko: "I need to have LIVE, but the word Assistant is abbreviated. Maybe ASC,
assistant or something like that." The title is now `LIVE AST` (LIVE stays, AST = Assistant). Pipes, hover card, menu and
actions unchanged; pinned in `tests/pins.sh`.
