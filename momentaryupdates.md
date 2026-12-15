# Ableton Live Actions: momentary updates

Every request from Marko, word for word, before any code. Each item has a Status line.

## 15.12.2026: the E16 smooth (v49)

> E16 control is still stuttering, it's not smooth. Always I have the same problem. It's slow when I start to do things. It's jumpy and unsmooth.

> Yes, build it as version 49

(Relayed by the main session, 15.12.2026.)

**Status (15.12.2026):** v49: Live's Control Surface "Mantra E16" (helpers/Mantra_E16, installed by the engine into the User Library) takes every turn the moment it arrives from the engine's virtual MIDI source "Mantra E16 Live"; rings and screen drawn at once (50 Hz) from the predicted value; gentle immediate acceleration. Needs once: Live started again, the slot chosen (TAKEOVER v49).

## 15.12.2026: the menu-bar mark (v49)

> Now in the menu bar there is live assistant icon which is now without our new design. So the color needs to be copper and actually no text. We need to make Ableton Live symbol there. So I recognize by Ableton Live icon then this is Ableton Live Assistant.

> Always for my icons everything must be 100% centered, vertical and horizontal ... even one pixel off is not acceptable.

(Relayed by the main session, 15.12.2026.)

**Status (15.12.2026):** v49: no text, the Live mark (four vertical, four horizontal bars) drawn as whole-pixel rectangles in copper #e8a07a, no pipes; hover card and menu unchanged. Margins measured on the captured item window (TAKEOVER v49).

## 14.12.2026: E16 modes, the first one MIXING

> Now we are working on my application Ableton Live Assistant. It needs to work in different modes, and for now we just need different E16 controlling modes. So for example we are creating the first mode called Mixing. When I press Mixing on my E16 ... in Ableton Live, vertical [column] 1 is the first channel, the second vertical [column] the second channel, then the third and fourth. So basically I'm controlling my mixer with the vertical lines: the top one is the level, after that comes the pan, and the [bottom] two are left for some plugins, we don't know which ones. So please make an E16 special tab in Ableton Live where I can see the device itself and I can switch it in the modes. For mixing mode I'm doing the first pass in my Ableton, so I just need to adjust levels and pannings on these four channels. So please do that now.

(Dictated; relayed by the main session, 14.12.2026.)

**Status (14.12.2026):** v45: the engine helpers/e16_modes.py (mode registry, MIXING) holds the E16 in Remote Mode, AbletonOSC /live/mantra/e16/*; the tab E16 MODES shows the device. See TAKEOVER v45.

## 13.12.2026: Analyze in djay Pro, the project fits the song

> Since we now have a workflow for DJ Pro app 6, we need also to use this system to enhance projects in Ableton Live. If I put some random song inside, I can then open my Ableton assistant and just click "analyze in DJ Pro." Then it analyzes for the key changes, for the BPMs. My Ableton Live projects need to adjust so it fits any data which is useful for DJ Pro, which can be utilized, at least BPMs of the song. The project is basically like a hand in the glove for that song. We need to extract from DJ Pro.

**Status (13.12.2026):** built in v42: AUDIO › Analyze in djay Pro (ANALYZE IN DJAY PRO in place, FLUID TEMPO SET, CHECK) and Songs Folder to Live Projects (~/Downloads/tidaldl → ~/Downloads/tidaldl/Ableton Live Project). Additions the same day (through the main session): the tempo map through time ("drive the beats ... beats per minute through time"), only djay's sections as locators, one project per song of tidaldl only, the projects inside tidaldl. Verified on Song 1 (TAKEOVER v42).

## 13.10.2026: everything Ableton under one roof

> now you can make a replacement for Luastar with Swiftstar, and then under that umbrella you do what's left to do. Same principle as Davinci Resolve: we need to create Ableton Live actions. Right now everything what's related to Ableton Live can be under the same roof

Under it (inventory 13.10.2026):
- Ableton Assistant A1 (MANTRA_STAR apps/a1.lua + a1_blob, a1_e16blob, a1_osc, a1_pick .lua; a1_ears.py, a1_transients.py; page :8849).
- MIDI to MK Control (engine MANTRA_MACKIE mackie.lua + mcu, live, rules, blob, page .lua; window MANTRA_CONTROLS; :8855).
- MIDI to Key Stroke (engine MIDI_TO_KEYSTROKE midikeys.lua + rules, e16led, volume, midiwatch, tablekeep, page .lua; window MANTRA_CONTROLS; :8853).
- Later: ABLETON_COMMAND_GUIDE, ABLETON_TEACHER (out of the star since 26.9.2026).

**Status:** saved; the shell first, then the three engines ported to Swift modules.
**Status A1 (13.10.2026):** ported to Swift (app/A1*.swift, helpers/a1_transients.py, commit 21f653b): every key override
with its tick, Space continues, the insert point beside the set, open the last set, markers / loop / transients / tracks,
the time blob and the E16 blob, Live's whole menu for ADD A MAPPING, the same ~/.config/ableton-assistant-a1.json. The
AbletonOSC wire is native (tested against a stand-in AbletonOSC: tempo, cue points, the 32-bit rounding, timeouts). The
window section is drawn and checked. Not yet tried with Live and his hands. The module is OFF in live-actions.json until
Marko turns the Lua A1 off in the star and the module on; it needs Accessibility for "Ableton Live Actions (Mantra)".

- **MIDI to Key Stroke** (13.10.2026): ported to Swift as the MidiKeys module (app/MidiKeys.swift, MidiKeysEngine.swift,
  MidiKeysRules.swift; helpers/midikeys_e16colour.py; tests/midikeys_rules_test.swift, 49 checks pass). CoreMIDI on every
  source, DETECT / LEARN / key capture, KEY and VOLUME rows (the Mac's own blob), the E16 rings and colours, UNDO / REDO /
  DELETE, the activity LEDs, the incoming monitor, the same ~/.config/midi-to-keystroke.json. No server: :8853 and the
  MANTRA_CONTROLS window are replaced by the module's section. Verified in a dry run (listens, presses nothing).
  **Status:** built, OFF until Marko switches it over (the Lua engine still runs).
- **MIDI to MK Control** (13.10.2026): ported to Swift as the Mackie module (app/Mackie.swift, MackieMCU.swift,
  MackieRules.swift, MackieIO.swift, MackieBlob.swift, MackieEngine.swift; MK-prefixed). The 121 commands and the rule book
  pass all 235 checks of MANTRA_MACKIE's own Lua tests; his ~/.config/midi-to-mk.json reads back unchanged. CoreMIDI on
  every source, out to IAC Driver / Bus 1, the paced 20 ms queue, spins, PLAY / STOP from the insert point (Live's Log.txt
  + AbletonOSC questions), HOLD rows, the Mac's volume keys and blob, the E16 rings and colours, the command blob, DETECT /
  LEARN / TRY, UNDO / REDO / DELETE, the activity LEDs, the incoming monitor. No server: :8855 and the MANTRA_CONTROLS
  window are replaced by the module's section. Verified: rendered from his file, MIDI opened read-only, nothing sent.
  **Status:** built, OFF until Marko switches it over (the Lua engine still runs).


## 19.10.2026: ON / OFF at the top of the window

Marko, 19.10.2026: *"When I select any of the apps, the user interface opens up. In the top of every user interface,
there will now be an on/off switch ... If I say on, I close it's on ... When I just switch the check mark, and that's
how I activate it. This is gone. Let's work like this. This is the workflow now."*

And, the same day: *"please unify the position of the close button on every application. It's far upper right corner.
There is X to close the dialog in every dialog, same."*

For Ableton Live Actions (Mantra): the first row of the window is ABLETON LIVE ACTIONS ON / OFF, with ✕ at the far
right of the same row. OFF stops every module and quits; ✕ closes the window only and the app stays on; the star's open
brings the window back. (MANTRA_MANIFEST modules/swift-apps.md, "ON / OFF at the top of every window".)

Status, 19.10.2026: built in v3. First row: ABLETON LIVE ACTIONS, ON (green, lit while it runs), OFF (`NSApp.terminate`;
applicationWillTerminate switches every module off), the version, and ✕ (SF Symbol xmark, grey, 28×28 hit area) at the
far right, which closes the window only. The reopen brings the window back (a new one from the WindowGroup if it was
closed); Settings… in the LIVE menu does the same. The LED colour palettes (MIDI TO MK CONTROL, MIDI TO KEY STROKE)
and the `--midikeys-dry` window carry the same ✕. Checked: built, opened once, screenshot shows the row with v3 and ✕,
quit again (it was not running). Seen in passing, not changed: the module sections below are wider than the 640-pt
window and are cut at both sides (the MIDI TO KEY STROKE table is drawn for 1040 pt). Marko to try OFF and ✕.

## 22.10.2026: a classical piece in Live, played by Pianoverse, looped

> please open Ableton Live application and write a MIDI song, any popular classical piece, as a MIDI file and play it with an iKey multimedia piano. Put it in the loop

> there is no project. You need to create it yourself

**Status:** saved; Bach Prelude in C (BWV 846) as a .mid file and as a clip in Live's Untitled set, IK Multimedia Pianoverse on the track, clip looping.

> everything you do always do in arrangement view. Never do in session view, the second view with the horizontal lines. Always switch to that one. And make my when my application starts switch to that view automatically. Please, I have application in the start menu starting and closing. So for starting Ableton Live, switching to the right view is mandatory

**Status:** saved; the Prelude goes in the Arrangement (clip on the timeline, arrangement loop); the star's Ableton start switches Live to Arrangement View.
**Status (12:30):** done. The Bach Prelude became Pianoverse Demo Songs by Mantra (repo PIANOVERSE_DEMO_SONGS); the
Arrangement switch at Live's start is in Opening and Closing v6; the AbletonOSC additions are kept in abletonosc/.

## 24.10.2026: an OSC router, so every app can hear Live

> if our fifth app is occupying the OSC, that's the reason we need to solve this. You need to make an OSC router so both apps can use it. You can use it, and the app can use it. Please make this router

(Said while routing the Santoshi Venue Mix in Live: AbletonOSC answers only to UDP 11001, this app's A1 wire holds it, so Claude's tools could send orders but never read Live's answers.)

- The router inside this app: it keeps 11001 and opens 127.0.0.1:11002; any app sends its OSC to 11002, the router passes it to Live (11000) from the 11001 socket, and every answer that comes back is given to A1 and sent on to every app that spoke through the router in the last two minutes. **Status:** done, v4 built, installed, restarted (pid 1493 → 10501); lsof: 11001 and 127.0.0.1:11002 held by the app; tested from SANTOSHI_CONCERT_MIX tools/osc.py: tracks, markers, routing types and channels read back through 11002 while A1 kept its wire
- The tools that ask Live (SANTOSHI_CONCERT_MIX tools/osc.py first) talk through 11002 when the router is there. **Status:** Santoshi done; ABLETON_TEACHER live.py, ABLETON_COMMAND_GUIDE act.py and the Mackie Log.txt reader still the old way

## 25.10.2026, 07:33, session "ableton tutorials"

> Please, by the way. Fix Swift app for Ableton Live Actions. It's cutting the text. There is no margin between text and the window. Please fix this in future, and control if it's the case that this is happening often. You have some bug in your building that you are cutting the text. You don't give enough space for windows, and windows can be resizable.

**Status:** v5: the window resizable (minimum 640 × 480, first 820 × 820), the page takes the window's width and wraps; the row of marker and loop keys split in two (it was wider than 640 and pushed the page past both edges).

## 27.10.2026: MACROS, a new category; the first one maps Live's channels to the CQ12T

> please build the process in my Ableton Actions program. We have a new category, which is kind of a pre-recorded macro. There will be a macro name and then the run. This macro name is called "Map Channels to Allen and Heat CQ12T." When you do that, you need to make sure my mixer is in multi-track mode. You can confirm that by connecting and opening the CQ Mixpad, connecting to it, and then seeing the settings. Inside Ableton Live, you need to change the input and output source to that mixer. You need to assign the first channel to the last channel external output 1 and external output 2, and the same for input. It's automatic mapping one by one to the mixer. Please make that action now

**Status:** v6 built and installed: the MACROS section, RUN and CHECK; step 1 (CQ12T 16 × 16, multitrack) checked on the real mixer; steps 2–3 wait for Live's answers (Hammerspoon's Lua A1 holds 11001).

> once you open the CQ Mixpad, you must be able to locate its Connect button. So two checks: if the mixer is listed there in the list, then you can just click Connect and connect to the mixer automatically

**Status:** saved, before code.

> actions should be able to open CQ Mixpad and change settings in the mixer, in this case multi-track streaming, and anything else we need in the future

**Status:** saved, before code. Plan: `helpers/mixpad.py`, an eye and a hand for CQ MixPad (it draws its own buttons, no accessibility tree): open it, photograph its window, read every word with macOS Vision text recognition, click a word; macros use it (first: connect, then multitrack streaming).

> Please do all your testing now on the MacBook Pro screen, not on the BenQ. Run everything on that side, please.

> I have application on my computer called Rectangle. And it it is a window manager. Please don't drag and uh manually windows through the screens. You can snap everything very quickly. Use this as much as you can. Rectangle.

**Status:** saved. MixPad is placed on the MacBook Pro screen by Rectangle (its rectangle:// actions), never moved by hand.

> Another action to build after this action is to rename Mixer based on the channels in Ableton. Minisynchronizing names between Ableton and Mixer in both directions, actually whatever user chooses.

**Status:** saved; next macro after the mapping: names Live → CQ or CQ → Live, the user chooses the direction (CQ keeps 6 characters, no "_": MANTRA_MANIFEST cq-mixer-virtual-soundcheck.md).

> please, in general fix the port clashing. There must be some kind of automatic assignment of the port as central service for all my star applications so there is no clashing of the ports never

**Status:** saved (27.10.2026, said while the Lua A1 in Hammerspoon held 11001 against this app). A system-wide piece, beyond this repo: a central port service for every star app; planned after this macro.

> please put macros at the top because this is something I'm going to use. Or even better, organize the whole user interface in tabs, please

**Status:** v8: tabs under the first row, one per module (a dot: on or off), MACROS first, the tab last chosen comes back; checked by a window screenshot at 640 wide on the MacBook Pro screen.

> done. I did that switch

> when we finish, can this configuration be saved inside this application actions and then just applied automatically, so I don't need to go through this every time? And maybe all mono and all audio can be selected for every possible scenery What do you suggest? We only work with mono channels? That's all we need.

**Status:** saved. Found on the first real run: with several tracks selected in Live, a routing change through AbletonOSC lands on all of them (the set ended with every track on 10); the macro now selects each track alone before routing it and reads the whole set back at the end.

> add button to transfer names in both directions, from Mixer to Ableton or from Ableton to Mixer

**Status:** v10: the macro "Names between Live and the CQ12T" with MIXER → LIVE, LIVE → MIXER and CHECK. Tested both ways on the Santoshi set and the CQ (7 renamed in Live, 4 on the CQ), each read back, and both put back as they were.

> first meeting. Continue building, please

(Said after the proposal: Live keeps the device and Input/Output Config; all 16 mono both ways; an AUTO switch that runs the mapping when a set opens with the CQ12T on USB.)
**Status:** saved; building AUTO, then the central port service.

> I resetted the mixer to factory default. Let's now test setting up this mixer to pick up track names from Ableton and also to be digital in and out for Ableton

**Status:** v12, tested on the reset mixer: MixPad's "Connection lost" answered (Ok, reconnect), Stream Mode Multitrack (the factory default), inputs 1–10 set from Analogue to USB (CONFIG › INPUTS › Input Source), Live's devices (No Device after the reset) back on the CQ12T, tracks 1–10 routed and read back; LIVE → MIXER: 10 renamed (Ip1… → SvmVOC…), live signal seen on the inputs' meters. A name now takes about 10 s (it was about 45).

> now all inputs and outputs in Ableton Live are set. You can please store this configuration and load it instead of clicking every time

**Status:** v13. Live keeps its device and Input/Output Config itself (nothing to click in Live). The mixer: scene 1 "Live Multitrack" stored in HOME › SCENES with the names and inputs 1–10 from USB; proven by changing input 10 (Analogue, Test1) and recalling: USB and IgrMIC came back. RUN now recalls it (30 s for the whole macro); after a factory reset it sets the inputs and stores the scene by itself; LIVE → MIXER names overwrite the scene.

> no more running, please. Close this project build something you can build without me

**Status:** saved; the project closed at v13 (27.10.2026). Nothing more is run on the Mac for it.

## 27.10.2026: onto the Mac's port registry (MANTRA_PORTS v2)

> please do rebuild and restart

(Said after MANTRA_PORTS v2: "fix the port clashing ... central service for all my star applications".)
**Status:** v14: the A1 wire writes itself into ~/.config/mantra-ports.json as the owner of UDP 11001 and the router of
11002 (`app/Ports.swift`, a copy of MANTRA_PORTS/Ports.swift).

## 27.10.2026: every output to Main (in the box)

> I'm not hearing it. Use our Ableton Actions application to set every output to main from every channel

**Status:** v15, tested on Santoshi Concert Full Mix: 9 of 9 to Main, read back. A macro "Route Every Track to Main (In the Box)": each track's Audio To Main and Audio
From No Input, one track selected at a time (a change on several selected tracks lands on all), read back.

## 30.10.2026: PERMISSIONS at the top right

> please make this in every application that needs some permission. If permissions are not set, it needs to have text in the top right: "Permissions." Then I click on it, and it opens me directly to my settings page where I need to set permissions.

(MANTRA_MANIFEST modules/swift-apps.md, "PERMISSIONS at the top right while one is missing".) **Status:** built 30.10.2026, v16: app/Permissions.swift; the app needs Accessibility only (event taps, posted keys and clicks, AX reads of Live; MIDI needs none). PERMISSIONS (amber, monospaced bold) on the ON / OFF row between the version and the ✕, only while it is missing; a click asks once through the system and opens Privacy_Accessibility. Re-read every 2 s, the row redrawn only on a change. MIDI KEYS no longer asks at --login. Was not running, so not started.

> Please turn off the wrap short samples forever.in the settings

- Live Settings: warping of new samples off for good (Auto-Warp Long Samples off; Loop/Warp Short Samples: no warp). **Status:** guided, Marko's hand in Live's Settings

> When you are done with my Ableton Live, please close it.No need to save the project.Only save the presets of the plugin for next time usage. You can write Enhance Voice Mantra.

- After the export: save the plug-in chain on the voice track as a preset "Enhance Voice Mantra", then quit Live without saving the set. **Status:** waiting

## 31.10.2026: Live's OSC port shared: use, let go
> "Also, please improve my port router for OSC inside Ableton Live. So, if there are two sessions accessing at the same
> time, one cannot block the other. If one is not using it, you can use it. It's not permanent block. You use it and you
> let go. Always like this. Use, let go. Use, let go. So there is no this kind This must not happen anymore"

(Seen that day: MANTRA_STAR a1_ears.py held UDP 11001, AbletonOSC's answer port, for good, so a session exporting a
voice from Live got no answer.) **Status:** the rule and its code are done and proven (helpers/liveosc.py; MANTRA_STAR
a1_ears.py; two programs, 100 questions at once, all answered, the port free at rest; manifest ableton-live-audio.md).
**Done everywhere (31.10.2026):** this app v17 (A1Wire takes turns, the router gone; MackieIO reads Live's log and never
bound), helpers/macro_*.py through liveosc, ABLETON_TEACHER live.py, ABLETON_COMMAND_GUIDE act.py (now the Teacher's own
repo), CQ_MIXPAD_TUTORIAL v23, OPENING_AND_CLOSING v11, OXI_CONTROLLER v30, SANTOSHI tools; MANTRA_MACKIE and
STEM_SEPARATION never bound it. Proven with this app and A1's ears running: 100 questions from two more programs, all
answered, 11001 free at rest.

## 31.10.2026: ON, OFF and TOP in every application

Marko, 31.10.2026: *"Please go to all the interface of my applications. Each needs to have the same user interface
elements. On, off and top. Please build it in every application."*

Status, 31.10.2026: done as **v18**. The first row keeps its own order (ABLETON LIVE ACTIONS ON OFF … v18 TOP,
PERMISSIONS while missing, ✕): TOP added (green = the window floats above every other window, NSWindow.level =
.floating; grey = normal; remembered in UserDefaults "onTop" and applied when the window appears). Every Word, the ✕ and
PERMISSIONS are now Accessibility buttons; the first row's carry the fixed identifiers `off`, `top`, `permissions`,
`close` (a module's own ON / OFF carry none, so `off` is always the app's). Checked: built, installed; v17 (pid 65874,
idle, Live not running) quit through its menu's Quit, v18 opened with open -g (pid 97664); window captured by id at its
minimum width 640 (nothing cut), TOP pressed through Accessibility twice (layer 3 then 0).

## 7.11.2026, 23:40 (hub session)
"Please code inside Abbotton Live Actions add new type actions. And then create this action which is going to sync every checking every 20 seconds to tracks. So I don't need to use AI anymore. I can just put on audio one one track on audio two second track and they are going to be aligned after I press action with this Shazam algorithm and finish at the same time."
"So it's the same action, it is going to synchronize and then it's going to export two waves in the same length."
"You are going to upload concept once you fix synchronization. Synchronization needs to be fixed inside Ableton Live, pushing every 20 seconds audio to match with band markers."
(the YouTube upload was stopped by Marko before any file was chosen)
"Please check if camera audio is sterile. If not keep it mono if it's sterile keep it sterile"
"So in this case, Master, of course, is Camera audio master for thinking because everything must fit to the picture."
"You need to find the best way to synchronize these two audio so they match every 20 seconds. Check marks matching in sample level to the same parts of the songs are there and then the length must match camera audio and then mix it 5050 inside the DaVinci itself export upload to YouTube"

## 13.11.2026: A1 leaves Hammerspoon (hub session)

> Let me know why this Hammer Spoon is still running when I'm converting everything to Swift. If something is not converted, please create agents to convert anything that is still on Hammer Spoon to Swift right now. Create many agents, one agent per application.

(Agent for Ableton Assistant A1: a1.lua, 3,225 lines, the biggest Lua left. The Swift A1 already lives here since 13.10.2026 (app/A1*.swift); this turn: audit against the Lua, switch the Star row, unload a1 from Hammerspoon.)
**Status:** done 13.11.2026 (audit, no code change needed): the Swift A1 (v20, installed, signed, running pid 6991) is 1:1 with a1.lua; STAR_SWIFT row a1 = kind app (commit 363dd6d); the Lua A1 switched off in Hammerspoon and not loaded at the next start (MANTRA_STAR LUA_ROWS). Marko to test by hand with Live: Space, 1/2, h, 7/8/9, arrows, ⌘ arrows, I/O/L, the blob.

16.11.2026 (Marko, 16.11.2026): "Please with all my apps on the menu bar, make a comprehensive pop-up menu. When I hover over, I want to see what is it and what is it doing." and "for my apps always make a pipes before and after so I know where one app ends and other begins."
**Status:** saved first; building in v21 (HoverCard kit: hover card and grey pipes).

## 22.11.2026 (Marko, via the Fable master session): rename and the insert-point bug

> We need to start working on Ableton Live actions. First renaming it to Ableton Live Assistant. Then you need to fix the bug when I'm in Ableton. So idea was where where play head stops, then the insert marker is jumping to that position, which works perfectly. But what doesn't work, if the Ableton Live is in a stop state and I manually move the insert marker anywhere by clicking on the waveform, then the song doesn't start to play for dent marker. It start to play from old marker.

("for dent marker" = "from that marker"; his term: insert point.)
**Status:** v21 built by GitHub (run 44987371950, green, 15 tests), installed 22.11.2026; the rename is done; the Space fix waits for Marko's hand test with Live.

## 22.11.2026 (Marko, via the Fable master session): the bug described more exactly

> I want to describe Ableton bug a little bit better. So issue is if I'm in the play mode, there is a playment... Play head is moving. Right? While it's moving, I'm clicking on different parts of the waveform. And when I'm clicking during playing, my Ableton Live assistant does not register these new locations. This is the bug.

**Status:** saved first; designing (v22 or v23); nothing installed.

## 22.11.2026 (Marko, via the Fable master session): the MIDI modules are shared

> All the MIDI modules should only be actually in both places. We are sharing the modules. We can do that. So because they are shared modules, they also share the settings. It's the same thing, just in different views.

**Status:** v26 built by GitHub, installed, proven with MIDI Tools v4.

## 22.11.2026 (Marko, via the Fable master session): custom shortcuts tab with CAPTURE, and the typing bug

> For Ableton Live Assistant, we need to develop new tab called the custom shortcuts, which already exist. For example, one, two for zooming, command f for closing and opening the side panel, and so on. You you see what are my custom shortcut. I already put them in that tab, custom shortcuts, and you need to be able... I need to be able to capture any key to these commands I already predefined. So instead of one, two being zoom in, zoom out, it can be any key. I just click the capture and then this is changed. And then one more bug is there. For example, I'm in Ableton Live. I have my keyboards shortcuts. So these keys are not working inside Ableton. Like, I cannot type with them. And then, which makes sense because they are using as commands, but for example, when I press control space to search some software in my computer, I still am not able to type these letters. So I cannot type the software name. And how to go around this problem? I'm very annoyed with this. And also why not use these shortcuts also numbers and letters inside Ableton? When I'm inside the dialogue box, when I enter the names, etcetera, it should be free and I could enter any key. Only when I'm in the command mode, then I have command keys. Is that... That's logical? Please build this.

**Status:** Part 1 = v27, Part 2 = v28 to v30 (installed v30).

## 22.11.2026 (Marko, via the Fable master session): I and O as in an editing program

> Please, now for the Ableton. First, explain me. I... This is the most important function I'm doing on nonstop looping parts of the song. And I I don't have button to press in and out like in editing software, and then the loop bracket is jumping to this in and out. What is this? How can I do this? What are the keyboard shortcut? I want to make them like in any editing software, e and o. Or e and o is in Croatian, but in English is I o.

**Status:** built in v28 to v30 (installed v30) with CUSTOM SHORTCUTS and the Launcher's box announcement; waiting for Marko's hand test.

## 22.11.2026 (Marko, via the Fable master session): Space plays from the previous song, not from the insert point

> Please debug right now. I have problem with my Ableton Live assistant. I think after timeline become after some length, this thing we developed that when I click with the insertion point and I press play and it plays from that point, it's broken now. Please, can you test it? There is a last song in a songs of five songs. I click somewhere in the last song. I click, and then I place space bar and place from the previous song. It doesn't follow my insertion point anymore. Please debug this thing. It's so annoying. Find the cause of bug and write it in your lessons so it never repeats again because we want to always progress never go backwards.

**Status:** saved first; v31 installed 22.11.2026 10:58 (Space never moves the playhead: stopped = plain play from the insert point, always).

## 24.11.2026: the phone remote under this roof (v34)

Marko, about Ableton Live Remote (Mantra) (word for word in ABLETON_LIVE_REMOTE/momentaryupdates.md, request 3): "... in Ableton Live Assistant we have code for this. You can take a code from Ableton Live Assistant and use this remote control to control Ableton Live Assistant. Ableton Live Assistant should be also running at the same time when this helper app is running. In that case, helper app is unnecessary because it can become part of Ableton Live Assistant to be a helper for remote controller. Then everything we have under one roof and that's the goal, to have everything under one roof. In that sense, they can work together. So, helper app can disable, enable things in Ableton Live Assistant. So, we make one ecosystem, Mantra Ableton Live System."

## 28.11.2026: test every custom shortcut (via the master session)

> Please go and test all my custom shortcuts for Ableton Live with Ableton Live Assistant and let me know why they don't work. What was the issue, and fix the bugs?

**Status:** v37 built by GitHub (run 46095799181, green), installed 28.11.2026 02:01 and re-tested in Live with the STRESS TEST copy: every row works (Space, ⌥Space, 2/3 zoom, ⇧1/⇧2, H, ⌘F, F2-F4, 7/8/9, arrows, ⌘ and ⌥ arrows, I/O, ⇧I/⇧O, L). Causes in TAKEOVER v37.

## 29.11.2026: the menu-bar item (via the master session)

> In my Live Assistant, it has its entry in the menu bar. It says just only LIVE. I want it written Live Assistant as abbreviation of three letters, whatever that is.

**Status:** saved first; v38 (the title reads ALA).

**Correction (29.11.2026):**

> I need to have LIVE, but the word Assistant is abbreviated. Maybe ASC, assistant or something like that.

**Status:** saved first; v39 (the title reads LIVE AST).

## 13.12.2026: no volume of the Mac, ever (via the master session)

> Please remove this that my Ableton Live Assistant can't control my volume on my computer. No, remove this part of the code completely.

**Status:** v41. Removed completely (no switch): MIDI TO KEY STROKE's VOLUME row kind (KSVolume, setVolume, the 33 ms smoothing, the KEY/VOLUME pills, the ring that followed the Mac's volume), MIDI TO MK CONTROL's THE MAC commands (VOLUME UP, VOLUME DOWN, MUTE THE MAC, SYSTEM VOLUME; MKMac, setVolume, the ring follower) and Interp.swift. Old rows and keys leave ~/.config/midi-to-keystroke.json and midi-to-mk.json at the first start. The OXI E16 master fader reaches the Mac's volume only through AAM.
