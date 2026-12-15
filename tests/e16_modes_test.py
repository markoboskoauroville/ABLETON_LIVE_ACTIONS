#!/usr/bin/env python3
"""The E16 MIXING map without Live and without the E16 (v45): which knob moves what, the pushes, the bank, Shift."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "helpers"))
import e16_modes as M

e = M.Engine(device=False)
e.ntracks = 6
e.tracks = {i: e.entry("T%d" % (i + 1), 0x336699, 0.85, "0.0 dB", 0.0, "C") for i in range(4)}
e.aam_level = (0.5, False, 9e18)
e.connected = True                       # as if the badge gave the E16 to this app (no device: send() does nothing)
got = []
e.queue_turn = lambda i, what, d: got.append((i, what, round(d, 3)))
fail = 0
def check(name, cond):
    global fail
    print(("ok   " if cond else "FAIL ") + name); fail |= not cond

for knob in range(1, 9):
    got.clear(); e.heard([0xB0, knob, 1])
    want = ((knob - 1) % 4, "vol" if knob <= 4 else "pan")
    check("knob %d turn -> track %d %s" % (knob, want[0] + 1, want[1]), got and got[0][:2] == want)
for knob in range(9, 17):
    got.clear(); e.heard([0xB0, knob, 1]); check("knob %d reserved" % knob, not got)
got.clear(); e.heard([0xB0, 1, 127]); check("counter-clockwise = down", got and got[0][2] < 0)
got.clear(); e.heard([0x90, 0, 127]); check("push knob 1 = 0 dB", got == [(0, "vol0", 0)])
got.clear(); e.heard([0x90, 5, 127]); check("push knob 6 = pan C", got == [(1, "panC", 0)])
got.clear(); e.heard([0x90, 16, 127]); e.heard([0xB0, 1, 1]); e.heard([0x80, 16, 0])
check("Shift + turn = 0.1 dB", got == [(0, "vol", 0.1)])
e.heard([0x90, 16, 127]); e.heard([0xB0, 16, 1]); e.heard([0x80, 16, 0]); check("Shift + knob 16 = next bank", e.bank == 1)
e.heard([0x90, 16, 127]); e.heard([0xB0, 16, 1]); e.heard([0x80, 16, 0]); check("bank stops at the last tracks", e.bank == 1)
e.set_bank(0); e.tracks = {i: e.entry("T%d" % (i + 1), 0x336699, 0.85, "0.0 dB", 0.0, "C") for i in range(4)}
e.connected = False; got.clear(); e.heard([0xB0, 1, 1]); check("not the holder: knobs ignored", not got); e.connected = True
k = e.mode.knobs()
check("16 knobs", len(k) == 16)
check("labels row 1 = names", [x["label"] for x in k[:4]] == ["T1", "T2", "T3", "T4"])
check("rows 3-4 '-'", all(x["label"] == "-" for x in k[8:]))
check("title", e.mode.title() == "MIXING 1-4")
check("tag in the right corner", M.tagged("MIXING 1-4") == "MIXING 1-4   ALA" and len(M.tagged("A VERY LONG TITLE HERE")) == 16)
s = M.msg_labels("MIXING 1-4", [x["label"] for x in k])
check("labels sysex framed", s[:6] == M.HEADER and s[6:8] == [6, 3] and s[-1] == 0xF7 and all(b < 128 for b in s[1:-1]))
r = M.msg_rings([x["ring"] for x in k])
check("rings sysex framed", r[6:8] == [6, 4] and r[-1] == 0xF7 and all(b < 128 for b in r[1:-1]))
check("pack (schwung example)", M.pack([0xFF, 0x00, 0x80, 0x7F, 0x01, 0xFE, 0x55, 0xAA]) == [0x25, 0x7F, 0, 0, 0x7F, 1, 0x7E, 0x55, 1, 0x2A])
# ---------------------------------------------------------------------------------------------------------------------
# v49: the fast path (the Remote Script "Mantra E16"), without Live: Live and _Framework are stand-ins
# ---------------------------------------------------------------------------------------------------------------------
import json, types, time as _t, importlib.util
# Live's volume: a fader curve with 0.85 = 0 dB and 1.0 = +6 dB (a stand-in; the real one comes in the heartbeat)
def _db(v):
    if v <= 0.0: return "-inf dB"
    import math
    return "%.1f dB" % (40.0 * math.log10(v / 0.85) if v < 0.85 else (v - 0.85) / 0.15 * 6.0)
class _P:
    def __init__(s, v, pan=False): s.value, s.min, s.max, s.pan, s.ls = v, (-1.0 if pan else 0.0), 1.0, pan, []
    def str_for_value(s, v): return pan_t(v) if s.pan else _db(v)
    def __str__(s): return s.str_for_value(s.value)
    def add_value_listener(s, f): s.ls.append(f)
    def remove_value_listener(s, f): s.ls.remove(f)
def pan_t(v):
    u = int(round(v * 50)); return "C" if u == 0 else "%d%s" % (abs(u), "L" if u < 0 else "R")
class _T:
    def __init__(s): s.mixer_device = types.SimpleNamespace(volume=_P(0.85), panning=_P(0.0, True))
class _Song:
    def __init__(s): s.tracks = [_T() for _ in range(6)]
    def add_tracks_listener(s, f): pass
    def remove_tracks_listener(s, f): pass
class _CS:
    def __init__(s, c): s._c_instance = c; s._song = _Song()
    def song(s): return s._song
    def show_message(s, m): pass
    def log_message(s, m): print("script log:", m)
    def build_midi_map(s, h): pass
    def receive_midi(s, b): pass
    def update_display(s): pass
    def disconnect(s): pass
sys.modules["Live"] = types.SimpleNamespace(MidiMap=types.SimpleNamespace(forward_midi_cc=lambda *a: None))
fw = types.ModuleType("_Framework"); fwcs = types.ModuleType("_Framework.ControlSurface"); fwcs.ControlSurface = _CS
sys.modules["_Framework"] = fw; sys.modules["_Framework.ControlSurface"] = fwcs
spec = importlib.util.spec_from_file_location("mantra_e16_script", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "helpers", "Mantra_E16", "__init__.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
sent = []
class _Sock:
    def sendto(s, b, a): sent.append(json.loads(b))
    def setblocking(s, x): pass
    def close(s): pass
sc = S.create_instance(None); sc._sock = _Sock()

for cur in (-80.0, -70.0, -30.0, -3.05, -0.1, 0.0, 0.05, 5.9, 6.0):
    for d in (-6.3, -1.0, -0.1, 0.1, 0.3, 1.0, 6.3):
        if S.vol_step(cur, d) != M.vol_step(cur, d): check("vol step %s %s same in script and engine" % (cur, d), False)
for cur in (-50.0, -1.0, 0.0, 0.4, 49.0):
    for d in (-3, -1, 1, 3):
        if S.pan_step(cur, d) != M.pan_step(cur, d): check("pan step %s %s same" % (cur, d), False)
check("the step rules are the same in the script and the engine", True)
check("detent: -0.1 dB + 0.3 lands on 0 dB", M.vol_step(-0.1, 0.3) == 0.0)

# the script: one CC = one move at once, and an answer with ack
sent.clear(); sc.receive_midi((0xB0, 0, 3))
v = sc.song().tracks[0].mixer_device.volume
check("script: +3 x 0.1 dB from 0 dB -> 0.3 dB", str(v) == "0.3 dB" and sent and sent[-1]["ack"] == 1 and sent[-1]["vs"] == "0.3 dB")
sc.receive_midi((0xB0, 0, 125))
check("script: -3 x 0.1 dB -> detent at 0 dB = Live's exact 0.85", v.value == 0.85)
sc.receive_midi((0xB0, 0, 126)); sc.receive_midi((0xB0, 0, 126))
check("script: down from 0 dB", str(v) == "-0.4 dB")
sc.receive_midi((0xB2, 0, 1)); check("script: reset to 0 dB", v.value == 0.85)
sc.receive_midi((0xB1, 1, 5)); p1 = sc.song().tracks[1].mixer_device.panning
check("script: pan 5R", str(p1) == "5R")
sc.receive_midi((0xB1, 1, 120)); check("script: pan -8 crosses C -> detent at C", str(p1) == "C")
sc.receive_midi((0xB3, 0, 1)); check("script: bank 1", sc._bank == 1)
sent.clear(); sc.receive_midi((0xB0, 9, 1)); check("script: a track that is not there answers 'gone'", sent and sent[-1].get("gone") == 1)
sent.clear(); sc._heartbeat(); hb = sent[-1]
check("script: heartbeat with Live's curve (0.85 = 0 dB)", hb["k"] == "hb" and [0.85, 0.0] in hb["curve"] and hb["n"] == 6)

# the engine's fast path: bytes out at once, prediction, correction
e2 = M.Engine(device=False)
e2.ntracks = 6
e2.tracks = {i: e2.entry("T%d" % (i + 1), 0x336699, 0.85, "0.0 dB", 0.0, "C") for i in range(4)}
e2.connected = True
out = []
e2.vout = types.SimpleNamespace(send_message=lambda b: out.append(list(b)))
e2.fast_heard(hb)
check("engine: the heartbeat switches the fast path on", e2.fast())
out.clear(); t0 = 1000.0
f1 = e2.mode.acc.factor(0, t0)
check("acceleration: the first click is the base step (no dead start)", f1 == 1.0)
check("acceleration: a slow hand (100 ms) stays 1 x", e2.mode.acc.factor(0, t0 + 0.1) == 1.0)
fs = [e2.mode.acc.factor(0, t0 + 0.1 + 0.012 * k) for k in range(1, 12)]
check("acceleration: a fast hand grows smoothly to at most 3 x", all(b >= a for a, b in zip(fs, fs[1:])) and 1.0 < fs[-1] <= 3.0)
e2.mode.acc = M.Accel()
out.clear(); e2.heard([0xB0, 1, 1])
check("engine: knob 1 clockwise -> one CC to Live at once (ch 1, track 0, +2 = 0.2 dB)", out == [[0xB0, 0, 2]])
check("engine: predicted 0.2 dB at once (no waiting for Live)", e2.tracks[0]["vtext"] == "0.2 dB" and e2.tracks[0]["vol"] > 0.85)
e2.heard([0xB0, 5, 127])
check("engine: knob 5 counter-clockwise -> pan -1 (ch 2, 127)", out[-1] == [0xB1, 0, 127] and e2.tracks[0]["ptext"] == "1L")
e2.heard([0x90, 0, 127]); check("engine: push knob 1 -> reset (ch 3, 1)", out[-1] == [0xB2, 0, 1] and e2.tracks[0]["vtext"] == "0.0 dB")
# correction: Live answers something else (e.g. its own rounding): taken once every turn is answered
e2.outstanding = {0: [_t.time()]}
e2.fast_heard({"k": "v", "t": 0, "vv": 0.9, "vs": "2.0 dB", "pv": 0.0, "ps": "C", "ack": 1})
check("engine: Live's answer corrects the prediction", e2.tracks[0]["vtext"] == "2.0 dB" and e2.lat)
e2.outstanding = {0: [_t.time(), _t.time()]}
e2.fast_heard({"k": "v", "t": 0, "vv": 0.1, "vs": "-30.0 dB", "pv": 0.0, "ps": "C", "ack": 1})
check("engine: an answer while more turns are on their way does not pull the ring back", e2.tracks[0]["vtext"] == "2.0 dB")
# the poll never jumps back over the hand
e2.tracks[0]["t_local"] = _t.time()
import e16_modes
orig = M.ask
M.ask = lambda *a: [0, 6] + ["T1", 0x336699, 0.5, "-12.0 dB", 0.0, "C"] + ["T2", 0x336699, 0.85, "0.0 dB", 0.0, "C"]
e2.outstanding = {}
e2.refresh()
check("engine: a stale poll does not overwrite what the hand did in the last 0.6 s", e2.tracks[0]["vtext"] == "2.0 dB")
e2.tracks[0]["t_local"] = 0; e2.refresh()
check("engine: a poll later than that is taken (a mouse move in Live)", e2.tracks[0]["vtext"] == "-12.0 dB")
M.ask = orig
# small steps add up: Shift turns of 0.1 dB, and slow volume clicks carry their remainder
out.clear(); e2.shift = True
for _ in range(3): e2.heard([0xB0, 2, 1])
e2.shift = False
check("engine: Shift + 3 clicks = three 0.1 dB steps", out == [[0xB0, 1, 1]] * 3)
e2.vout = None; e2.fast_seen = 0
got2 = []; e2.queue_turn = lambda i, w, d: got2.append((i, w))
e2.heard([0xB0, 1, 1]); check("engine: without the script the old AbletonOSC path is used", got2 == [(0, "vol")])
sys.exit(1 if fail else 0)
