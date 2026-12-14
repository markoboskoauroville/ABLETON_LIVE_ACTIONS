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
sys.exit(1 if fail else 0)
