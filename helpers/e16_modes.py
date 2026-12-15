#!/usr/bin/env python3
"""e16_modes.py: the OXI E16 in MODES for Ableton Live (Ableton Live Assistant, v45, 14.12.2026).

Marko, 14.12.2026: "It needs to work in different modes, and for now we just need different E16 controlling modes ...
the first mode called Mixing ... vertical 1 is the first channel, the second vertical the second channel, then the third
and fourth ... the top one is the level, after that comes the pan, and the two are left for some plugins."

One engine holds the E16 in OXI's Remote Mode (SysEx on USB1 = CoreMIDI "OXI E16 Port 1", the same protocol as
Application Audio Mixer's E16Remote.swift): every turn arrives as a relative CC 1-16 (clockwise 1..8, counter-clockwise
127..120), every push as a note 0-15, the Shift button as note 16. The engine draws the 16 labels, the title and the
16 rings, so the device shows what each knob does and where Live's value is (mouse moves in Live are followed).

MODES is a registry: each mode is a 4 x 4 map (turn, push, label, ring per knob). The first is MIXING:
    column 1..4 = track 1..4 of the bank (Shift + turn knob 16 = next / previous 4 tracks)
    row 1 = volume (dB steps, fine around 0 dB, a detent at 0 dB; push = 0 dB; Shift + turn = 0.1 dB)
    row 2 = pan (Live's units 50L..C..50R, a detent at C; push = C)
    rows 3, 4 = reserved for plugins, unassigned ("-")
On the E16 itself: hold Shift and push knob 2 = MIXING (more modes on knobs 3, 4 later).

ONE OWNER (v47, 14.12.2026, MANTRA_MANIFEST modules/e16-one-owner.md): the engine holds the E16 ONLY while
~/.config/mantra-e16-owner.json names "Ableton Live Assistant (Mantra)" with a living pid; that file is written by the
E16 badge (kits/e16-badge) when Marko clicks it in the Assistant. Otherwise the engine sends nothing to the E16 (no EXIT
either: the other app holds Remote Mode) and ignores its knobs. The lights come from ~/.config/mantra-e16-light.json.

Live is reached through AbletonOSC's Mantra handlers /live/mantra/e16/mix and /live/mantra/e16/turn (the dB math is done
inside Live with its own display strings), through liveosc.py (use, let go).

API on 127.0.0.1:8976 (the Assistant's E16 tab reads it):
    GET  /state                 mode, modes, bank, connected, the 16 knobs (label, what, text, value) and the tracks
    POST /mode   {"mode": "MIXING"}
    POST /bank   {"delta": 1 | -1} or {"bank": n}
    POST /inject {"bytes": [176, 1, 1]}   the same path as a real message from the E16 (tests without a hand)
    POST /quit
The owner of the E16 is written to ~/.config/mantra-e16-owner.json while the engine holds it.

    python3 e16_modes.py                 run (the Assistant's E16 tab starts it)
    python3 e16_modes.py --no-device     run without the E16 (the API and Live only; tests)

THE FAST PATH (v49, 15.12.2026; Marko: "E16 control is still stuttering, it's not smooth ... It's slow when I start to
do things. It's jumpy and unsmooth."). AbletonOSC reads its socket only on Live's 100 ms control tick and every turn
waited for its answer, so the turns piled up and landed as jumps. Now every turn goes at once, fire-and-forget, as a
MIDI CC to the CoreMIDI source "Mantra E16 Live" that this engine creates; Live's Control Surface "Mantra E16"
(helpers/Mantra_E16, installed into Live's User Library by this engine) applies it the moment it arrives and answers on
UDP 127.0.0.1:11013. The rings and the screen are drawn at once from the predicted value (the same step rule as the
script) and corrected by the script's answers. Without the script (not chosen in Live, or Live not started again yet)
the turns take the old AbletonOSC path, still with the new acceleration and the 50 Hz drawing.
"""
import fcntl
import json
import os
import signal
import sys
import threading
import time
import urllib.request
import shutil
import socket
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from liveosc import ask  # noqa: E402

PORT = 8976
OWNER = os.path.expanduser("~/.config/mantra-e16-owner.json")
LIGHT = os.path.expanduser("~/.config/mantra-e16-light.json")
APP = "Ableton Live Assistant (Mantra)"
TAG = "ALA"          # kits/e16-badge E16Tag: the holder's three letters at the right end of the screen's first row


def tagged(title):
    """the 16-character title with this app's tag in the right corner (Marko, 14.12.2026: "who is taking the E16")"""
    t = title.upper()[:12]
    return t + " " * (13 - len(t)) + TAG


def owner_is_us():
    """the badge chose this app: the owner file names it and its process lives"""
    try:
        with open(OWNER) as f:
            j = json.load(f)
        if j.get("owner") != APP:
            return False
        os.kill(int(j.get("pid", 0)), 0)
        return int(j.get("pid", 0)) > 0
    except (OSError, ValueError, TypeError):
        return False
LOCKFILE = os.path.expanduser("~/.config/mantra-e16-engine.lock")
LOG = os.path.expanduser("~/Library/Logs/Ableton Live Assistant (Mantra)/e16.log")
E16_NAME = "OXI E16 Port 1"
HEADER = [0xF0, 0x00, 0x21, 0x5B, 0x02, 0x01]
VPORT = "Mantra E16 Live"          # the CoreMIDI source the Remote Script listens to
FAST_PORT = 11013                  # the Remote Script's answers (UDP)
SCRIPT_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Mantra_E16", "__init__.py")
SCRIPT_DST = os.path.expanduser("~/Music/Ableton/User Library/Remote Scripts/Mantra_E16")


def install_script():
    """Live's Control Surface "Mantra E16" into the User Library (Live lists it from its next start)"""
    root = os.path.dirname(SCRIPT_DST)
    if not os.path.isdir(root):
        return "no Remote Scripts folder"
    dst = os.path.join(SCRIPT_DST, "__init__.py")
    try:
        with open(SCRIPT_SRC, "rb") as a:
            new = a.read()
        try:
            with open(dst, "rb") as b:
                if b.read() == new:
                    return "up to date"
        except OSError:
            pass
        os.makedirs(SCRIPT_DST, exist_ok=True)
        shutil.copyfile(SCRIPT_SRC, dst)
        shutil.rmtree(os.path.join(SCRIPT_DST, "__pycache__"), ignore_errors=True)
        return "installed"
    except OSError as ex:
        return "error %s" % ex


# --- the step rules, the same as helpers/Mantra_E16 (tests/e16_modes_test.py compares them) ---
def vol_step(cur, delta):
    cur = max(-70.0, cur)
    new = round(cur + delta, 2)
    if (cur < 0.0 < new) or (cur > 0.0 > new):
        new = 0.0
    return min(6.0, new)


def pan_step(cur, delta):
    new = cur + delta
    if (cur < 0.0 < new) or (cur > 0.0 > new):
        new = 0.0
    return float(round(max(-50.0, min(50.0, new))))


def pan_text(units):
    u = int(round(units))
    return "C" if u == 0 else "%d%s" % (abs(u), "L" if u < 0 else "R")


def vol_text(db):
    return "-inf dB" if db <= -70.0 else "%.1f dB" % db


class Accel:
    """a gentle, immediate acceleration: the first click moves at once by the base step; only a fast hand (clicks
    closer than 60 ms, smoothed) grows the step, up to 3 x at 10 ms"""
    def __init__(self):
        self.last, self.ema = {}, {}

    def factor(self, knob, now):
        dt = now - self.last.get(knob, -1.0)
        self.last[knob] = now
        if dt > 0.25:
            e = 0.25
        else:
            e = 0.6 * self.ema.get(knob, 0.25) + 0.4 * dt
        self.ema[knob] = e
        return 1.0 + 2.0 * max(0.0, min(1.0, (0.06 - e) / 0.05))


def vol_base(db):
    """dB per click: fine around 0 dB, coarser far below"""
    if db is None or abs(db) < 3.0:
        return 0.2
    return 1.0 if db < -30.0 else 0.5


def log(*a):
    line = time.strftime("%H:%M:%S ") + " ".join(map(str, a))
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as f:
            f.write(line + "\n")
    except OSError:
        pass
    print(line, flush=True)


# ---------------------------------------------------------------------------------------------------------------------
# Remote Mode messages (OXI's Remote Mode sheet; the same bytes as APP_AUDIO_MIXER app/E16Remote.swift)
# ---------------------------------------------------------------------------------------------------------------------
def pack(raw):
    out, i = [], 0
    while i < len(raw):
        group = raw[i:i + 7]
        msb = 0
        for k, b in enumerate(group):
            if b & 0x80:
                msb |= 1 << k
        out.append(msb)
        out += [b & 0x7F for b in group]
        i += 7
    return out


def sysex(ident, payload=()):
    return HEADER + list(ident) + (pack(list(payload)) if payload else []) + [0xF7]


ENTER = sysex([0x06, 0x55])
EXIT = sysex([0x06, 0x00])
CLEAR = sysex([0x06, 0x07])      # OLED CLEAR: the screen dark (the light panel's SCREEN OFF)


def ascii_(s, n):
    b = [ord(c) if 32 <= ord(c) < 127 else 0x3F for c in s.upper()]
    return (b + [0x20] * n)[:n]


def msg_labels(title, labels):
    raw = ascii_(title, 16)
    for i in range(16):
        raw += ascii_(labels[i] if i < len(labels) else "", 4)
    return sysex([0x06, 0x03], raw)


def c7(v):
    return max(0, min(127, int(round(v))))


def msg_rings(rings):
    raw = []
    for i, r in enumerate(rings[:16]):
        amount = int(round(max(0.0, min(1.0, r["amount"])) * 16383))
        raw += [i, c7(r["r"]), c7(r["g"]), c7(r["b"]), (amount >> 7) & 0x7F, amount & 0x7F, 1 if r.get("bipolar") else 0]
    return sysex([0x06, 0x04], raw)


DARK = {"r": 0, "g": 0, "b": 0, "amount": 0.0}


def live_rgb7(colour):
    """Live's track colour (0xRRGGBB) as the E16's 0-127 channels"""
    return [((colour >> 16) & 255) / 2.0, ((colour >> 8) & 255) / 2.0, (colour & 255) / 2.0]


# ---------------------------------------------------------------------------------------------------------------------
# The modes
# ---------------------------------------------------------------------------------------------------------------------
class Mixing:
    """MIXING: columns = tracks of the bank, row 1 volume, row 2 pan, rows 3-4 reserved for plugins"""
    name = "MIXING"
    about = "Columns 1-4 = tracks of the bank. Row 1 volume, row 2 pan, rows 3-4 reserved for plugins."

    def __init__(self, engine):
        self.e = engine
        self.acc = Accel()

    def track_of(self, knob):
        return self.e.bank * 4 + knob % 4

    def accel(self, knob, raw, now=None):
        f = self.acc.factor(knob, time.time() if now is None else now)
        return abs(raw) * f * (1 if raw > 0 else -1)

    def turn(self, knob, raw, shift):
        row = knob // 4
        i = self.track_of(knob)
        tr = self.e.track(i)
        if tr is None or row > 1:
            return
        if row == 0:
            if shift:
                d = 0.1 * (1 if raw > 0 else -1)
            else:
                d = vol_base(tr.get("db")) * self.accel(knob, raw)
            self.e.turn_to_live(i, "vol", d)
        else:
            d = (1 if raw > 0 else -1) if shift else self.accel(knob, raw)
            self.e.turn_to_live(i, "pan", d)
        self.e.touched = (knob, time.time())

    def push(self, knob, shift):
        row = knob // 4
        i = self.track_of(knob)
        if self.e.track(i) is None or row > 1:
            return
        self.e.turn_to_live(i, "vol0" if row == 0 else "panC", 0)
        self.e.touched = (knob, time.time())

    def knobs(self):
        """the 16 knobs: label (4 letters on the E16), what (long), text (value), ring"""
        out = []
        lvl = self.e.led_level()
        for k in range(16):
            row = k // 4
            i = self.track_of(k)
            tr = self.e.track(i)
            if row > 1:
                out.append({"label": "-", "what": "reserved (plugin)", "text": "", "ring": DARK})
                continue
            if tr is None:
                out.append({"label": "", "what": "no track %d" % (i + 1), "text": "", "ring": DARK})
                continue
            rgb = [c * lvl for c in live_rgb7(tr["colour"])]
            if row == 0:
                out.append({"label": tr["name"].replace(" ", "")[:4], "what": "%s Vol" % tr["name"], "text": tr["vtext"],
                            "track": i, "colour": tr["colour"], "value": tr["vol"],
                            "ring": {"r": rgb[0], "g": rgb[1], "b": rgb[2], "amount": tr["vol"] if lvl > 0 else 0.0}})
            else:
                out.append({"label": tr["ptext"][:4], "what": "%s Pan" % tr["name"], "text": tr["ptext"], "track": i,
                            "colour": tr["colour"], "value": (tr["pan"] + 1) / 2, "bipolar": True,
                            "ring": {"r": rgb[0], "g": rgb[1], "b": rgb[2], "amount": (tr["pan"] + 1) / 2 if lvl > 0 else 0.0,
                                     "bipolar": True}})
        return out

    def title(self):
        k, t = self.e.touched
        if k is not None and time.time() - t < 2.0:
            kn = self.knobs()[k]
            tr = self.e.track(self.track_of(k))
            if tr:
                return "%s %s" % (tr["name"].replace(" ", "")[:6], kn["text"].replace(" ", ""))
        return "MIXING %d-%d" % (self.e.bank * 4 + 1, self.e.bank * 4 + 4)


MODES = {"MIXING": Mixing}          # the registry: one class per mode, each a 4 x 4 map. More come later.
# Shift + push a knob of the top row chooses the mode while the E16 works here: knob 2 = MIXING, knobs 3 and 4 for the next
# modes. Which app the E16 works in is chosen only by the E16 badge (a click), never from the device.
MODE_KEYS = {1: "MIXING"}


# ---------------------------------------------------------------------------------------------------------------------
# The engine
# ---------------------------------------------------------------------------------------------------------------------
class Engine:
    def __init__(self, device=True):
        self.device = device
        self.mode_name = "MIXING"
        self.mode = Mixing(self)
        self.bank = 0
        self.tracks = {}            # index -> dict
        self.ntracks = 0
        self.shift = False
        self.touched = (None, 0.0)
        self.pending = {}           # (track, what) -> delta
        self.plock = threading.Lock()
        self.wake = threading.Event()
        self.midi_in = self.midi_out = None
        self.connected = False
        self.acked = False
        self.sent_labels = None
        self.sent_rings = None
        self.last_ring_t = 0.0
        self.aam_level = (1.0, False, 0.0)    # LED level from the shared light file, muted, read time
        self.screen = True
        self.screen_sent = None                # the last LABELS message (title, labels), for GET /state
        self.running = True
        self.events = []            # last messages, for /state
        # the fast path (v49)
        self.vout = None            # the virtual MIDI source "Mantra E16 Live"
        self.vlock = threading.Lock()
        self.dlock = threading.Lock()
        self.dirty = threading.Event()
        self.fast_seen = 0.0        # the last heartbeat of the Remote Script
        self.fast_bank_sent = None
        self.curve = []             # [(value, dB)] Live's fader, from the script
        self.carry = {}             # (track, what) -> what is left below one step
        self.outstanding = {}       # track -> [send times] not yet answered
        self.lat = deque(maxlen=300)
        self.script_install = ""

    # --- Live ---
    def track(self, i):
        return self.tracks.get(i)

    def refresh(self):
        try:
            r = ask("/live/mantra/e16/mix", self.bank * 4, 4)
        except Exception as ex:      # noqa: BLE001
            log("mix error", ex); return
        if not r:
            return
        first, self.ntracks = int(r[0]), int(r[1])
        fresh = {}
        for n in range((len(r) - 2) // 6):
            name, colour, vv, vs, pv, ps = r[2 + n * 6: 8 + n * 6]
            fresh[first + n] = self.entry(name, colour, vv, vs, pv, ps)
        now = time.time()
        with self.plock:
            if first == self.bank * 4:
                for i, f in fresh.items():
                    old = self.tracks.get(i)
                    # a poll is up to a tick old: it never overwrites what the hand did in the last 0.6 s (no jump back)
                    if old and (now - old.get("t_local", 0) < 0.6 or self.outstanding.get(i)):
                        for key in ("vol", "vtext", "db", "pan", "ptext", "t_local"):
                            if key in old:
                                f[key] = old[key]
                self.tracks = fresh

    @staticmethod
    def db_of(text):
        t = text.replace("−", "-").replace("dB", "").strip()
        if "inf" in t:
            return -200.0
        try:
            return float(t)
        except ValueError:
            return None

    def entry(self, name, colour, vv, vs, pv, ps):
        return {"name": name, "colour": int(colour), "vol": float(vv), "vtext": vs, "db": self.db_of(vs),
                "pan": float(pv), "ptext": ps}

    # --- the fast path ---
    def fast(self):
        return self.vout is not None and time.time() - self.fast_seen < 2.5

    def turn_to_live(self, i, what, d):
        """a turn goes to Live: at once through the Remote Script when it is there, else through AbletonOSC"""
        if self.fast() and i < 128:
            self.fast_turn(i, what, d)
        else:
            self.queue_turn(i, what, d)

    def vsend(self, b):
        with self.vlock:
            if self.vout is not None:
                try:
                    self.vout.send_message(b)
                except Exception as ex:  # noqa: BLE001
                    log("fast send error", ex)

    def fast_turn(self, i, what, d):
        now = time.time()
        msgs = []
        with self.plock:
            tr = self.tracks.get(i)
            if what in ("vol0", "panC"):
                self.carry.pop((i, what[:3]), None)
                msgs.append([0xB2, i, 1 if what == "vol0" else 2])
                if tr:
                    if what == "vol0":
                        self.predict_vol(tr, 0.0)
                    else:
                        tr["pan"], tr["ptext"] = 0.0, "C"
            else:
                unit = 0.1 if what == "vol" else 1.0
                total = self.carry.get((i, what), 0.0) + d / unit
                n = int(total + (0.5 if total > 0 else -0.5)) if what == "pan" else int(round(total, 6))
                if what == "pan" and n == 0 and d:
                    n = 1 if d > 0 else -1                       # every click of a pan moves
                self.carry[(i, what)] = 0.0 if what == "pan" else total - n
                if n == 0:
                    return
                if tr:
                    if what == "vol":
                        cur = tr["db"] if tr.get("db") is not None else 0.0
                        self.predict_vol(tr, vol_step(cur, n * 0.1))
                    else:
                        u = pan_step(tr["pan"] * 50.0, n)
                        tr["pan"], tr["ptext"] = u / 50.0, pan_text(u)
                ch = 0xB0 if what == "vol" else 0xB1
                while n:
                    k = max(-63, min(63, n))
                    msgs.append([ch, i, k & 0x7F])
                    n -= k
            if tr:
                tr["t_local"] = now
            q = self.outstanding.setdefault(i, [])
            q += [now] * len(msgs)
        for m in msgs:
            self.vsend(m)
        self.dirty.set()

    def predict_vol(self, tr, db):
        tr["db"], tr["vtext"] = db, vol_text(db)
        c = self.curve
        if db <= -70.0:
            tr["vol"] = 0.0
        elif len(c) > 2:
            for (v0, d0), (v1, d1) in zip(c, c[1:]):
                if d0 <= db <= d1:
                    tr["vol"] = v0 + (v1 - v0) * ((db - d0) / (d1 - d0) if d1 > d0 else 0.0)
                    break
            else:
                tr["vol"] = c[-1][0] if db > c[-1][1] else c[0][0]

    def fast_heard(self, j):
        """an answer of the Remote Script"""
        now = time.time()
        k = j.get("k")
        if k == "hb":
            was = self.fast()
            self.fast_seen = now
            if j.get("curve"):
                self.curve = [(float(a), float(b)) for a, b in j["curve"] if b > -199]
            if not was:
                log("fast path: Live's Mantra E16 script answers")
            if j.get("bank") != self.bank or not was:
                self.vsend([0xB3, 0, self.bank & 0x7F])
            return
        if k == "bye":
            self.fast_seen = 0.0
            log("fast path: the script said goodbye")
            return
        if k != "v":
            return
        i = int(j.get("t", -1))
        with self.plock:
            q = self.outstanding.get(i, [])
            if j.get("ack"):
                if q:
                    self.lat.append(now - q.pop(0))
                if q:
                    return                                   # more turns are on their way: the prediction leads
            elif q:
                return
            t = self.tracks.get(i)
            if t and "vv" in j:
                t.update(self.entry(t["name"], t["colour"], j["vv"], j["vs"], j["pv"], j["ps"]))
                t["t_local"] = now
        self.dirty.set()

    def fast_listen(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.bind(("127.0.0.1", FAST_PORT))
        except OSError as ex:
            log("fast path: UDP %d busy (%s)" % (FAST_PORT, ex))
            return
        while self.running:
            try:
                data = s.recv(65536)
                self.fast_heard(json.loads(data))
            except Exception as ex:  # noqa: BLE001
                log("fast answer error", ex)

    def open_vport(self):
        try:
            import rtmidi
            o = rtmidi.MidiOut()
            o.open_virtual_port(VPORT)
            self.vout = o
            log("virtual MIDI source", VPORT, "open")
        except Exception as ex:  # noqa: BLE001
            log("virtual MIDI source error", ex)

    def draw_loop(self):
        """the rings and the screen follow the hand: drawn when something changed, at most 50 times a second,
        and always once more after the last change"""
        while self.running:
            self.dirty.wait(0.5)
            if not self.dirty.is_set():
                now = time.time()
                with self.plock:
                    for i, q in self.outstanding.items():
                        if q and now - q[-1] > 0.5:
                            log("fast path: %d answers missing for track %d" % (len(q), i + 1))
                            q.clear()
                continue
            self.dirty.clear()
            self.draw()
            time.sleep(0.02)

    def queue_turn(self, i, what, d):
        with self.plock:
            key = (i, what)
            if what in ("vol0", "panC"):
                self.pending.pop((i, "vol" if what == "vol0" else "pan"), None)
                self.pending[key] = 0
            else:
                self.pending[key] = self.pending.get(key, 0) + d
        self.wake.set()

    def live_loop(self):
        last_poll = 0.0
        while self.running:
            self.wake.wait(0.05)
            self.wake.clear()
            with self.plock:
                work, self.pending = self.pending, {}
            for (i, what), d in work.items():
                if what == "pan":
                    d = int(round(d))
                    if not d:
                        continue
                try:
                    r = ask("/live/mantra/e16/turn", i, what, float(d))
                except Exception as ex:      # noqa: BLE001
                    log("turn error", ex); continue
                if r and len(r) >= 5 and i in self.tracks:
                    with self.plock:
                        t = self.tracks.get(i)
                        if t:
                            t.update(self.entry(t["name"], t["colour"], r[1], r[2], r[3], r[4]))
                            t["t_local"] = time.time()
            if work:
                self.dirty.set()
            if time.time() - last_poll > (0.4 if self.fast() else 0.2) and not work:
                last_poll = time.time()
                if self.mode_name != "OFF":
                    self.refresh()
                    self.dirty.set()

    # --- the LED level: Application Audio Mixer's brightness (his setting for the night) ---
    def led_level(self):
        """the lights of every app (kits/e16-badge E16Light, the badge's right click)"""
        lvl, muted, t = self.aam_level
        if time.time() - t > 1:
            try:
                with open(LIGHT) as f:
                    j = json.load(f)
                lvl, muted = float(j.get("brightness", 1)), bool(j.get("leds_muted", False))
                self.screen = float(j.get("screen", 1)) >= 0.5
            except (OSError, ValueError):
                pass
            self.aam_level = (lvl, muted, time.time())
        return 0.0 if muted else max(0.0, min(1.0, lvl))

    # --- the E16 ---
    def find_port(self, cls):
        import rtmidi
        p = cls()
        for n, name in enumerate(p.get_ports()):
            if E16_NAME in name:
                return p, n
        del p
        return None, None

    def open_ports(self):
        """the E16's USB1 in and out; kept open while the engine runs (OFF still listens for Shift + push knob 2)"""
        if self.midi_out is not None:
            return True
        import rtmidi
        mi, ni = self.find_port(rtmidi.MidiIn)
        mo, no = self.find_port(rtmidi.MidiOut)
        if mi is None or mo is None:
            return False
        mi.ignore_types(sysex=False, timing=True, active_sense=True)
        mi.open_port(ni)
        mo.open_port(no)
        mi.set_callback(lambda ev, _: self.heard(ev[0]))
        self.midi_in, self.midi_out = mi, mo
        log("E16 ports open")
        return True

    def connect(self):
        if not self.device or self.connected:
            return
        if not self.open_ports():
            return
        self.acked = False
        end = time.time() + 2.5
        while time.time() < end and not self.acked:
            self.send(ENTER)
            time.sleep(0.25)
        self.connected = True
        self.sent_labels = self.sent_rings = None
        log("E16 held here, Remote Mode", "ACK" if self.acked else "(no ACK; the device enters anyway)")
        self.draw()

    def disconnect(self, close_ports=False, exit_remote=True):
        if self.connected and exit_remote:
            self.send(EXIT)
            time.sleep(0.05)
        if close_ports:
            for p in (self.midi_in, self.midi_out):
                try:
                    p.close_port()
                except Exception:    # noqa: BLE001
                    pass
            self.midi_in = self.midi_out = None
        self.connected = False
        log("E16 let go", "(EXIT)" if exit_remote else "(quietly: another app holds it)")

    def send(self, b):
        if self.midi_out is not None:
            try:
                self.midi_out.send_message(b)
            except Exception as ex:  # noqa: BLE001
                log("send error", ex)

    def heard(self, b):
        self.events = (self.events + [[round(time.time(), 3)] + list(b)])[-40:]
        if not b:
            return
        if b[0] == 0xF0:
            if b[:6] == HEADER and len(b) >= 8 and b[6] == 0x06 and b[7] == 0x53:
                self.acked = True
            return
        if len(b) < 3 or not self.connected:          # not holding the E16: its knobs belong to another app
            return
        kind = b[0] & 0xF0
        if kind == 0xB0 and 1 <= b[1] <= 16:
            knob = b[1] - 1
            raw = b[2] if b[2] < 64 else b[2] - 128
            if not raw:
                return
            if self.shift and knob == 15:                        # Shift + knob 16 = the bank
                self.set_bank(self.bank + (1 if raw > 0 else -1))
                return
            if self.mode_name != "OFF":
                self.mode.turn(knob, raw, self.shift)
        elif kind in (0x90, 0x80):
            note, down = b[1], kind == 0x90 and b[2] > 0
            if note == 16:
                self.shift = down
                return
            if not down or note > 15:
                return
            if self.shift:
                if note in MODE_KEYS:
                    self.set_mode(MODE_KEYS[note])
                return
            if self.mode_name != "OFF":
                self.mode.push(note, False)

    def set_bank(self, n):
        top = max(0, (max(self.ntracks, 1) - 1) // 4)
        n = max(0, min(top, n))
        if n != self.bank:
            self.bank = n
            with self.plock:
                self.tracks = {}
            self.touched = (None, 0.0)
            log("bank", n + 1, "tracks %d-%d" % (n * 4 + 1, n * 4 + 4))
            self.vsend([0xB3, 0, n & 0x7F])
            self.wake.set()

    def set_mode(self, name):
        name = name.upper()
        if name == self.mode_name:
            return True
        if name == "OFF":
            self.mode_name = "OFF"
            self.disconnect()
            log("mode OFF: the E16 given back")
            return True
        if name not in MODES:
            return False
        self.mode_name, self.mode = name, MODES[name](self)
        log("mode", name)
        self.draw()
        return True

    def draw(self, force=False):
        with self.dlock:
            self._draw(force)

    def _draw(self, force=False):
        if not self.connected or self.mode_name == "OFF":
            return
        knobs = self.mode.knobs()
        labels = [k["label"] for k in knobs]
        title = tagged(self.mode.title())
        if not self.screen:
            if force or self.sent_labels != "clear":
                self.send(CLEAR)
                self.sent_labels = "clear"
        elif force or (title, labels) != self.sent_labels:
            self.send(msg_labels(title, labels))
            self.sent_labels = (title, labels)
            self.screen_sent = {"title": title, "labels": labels}
        rings = [k["ring"] for k in knobs]
        key = json.dumps(rings, sort_keys=True)
        if force or key != self.sent_rings:
            self.send(msg_rings(rings))            # the pace is the draw loop's (50 Hz), the last change always sent
            self.sent_rings = key
            self.last_ring_t = time.time()

    def device_loop(self):
        n = 0
        while self.running:
            time.sleep(0.25)
            n += 1
            if not self.device:
                continue
            mine = owner_is_us()
            if self.connected and not mine:
                log("the E16 now works in another app")
                self.disconnect(exit_remote=False)            # quietly: the new holder has entered Remote Mode
                continue
            if mine and not self.connected:
                try:
                    self.connect()
                except Exception as ex:   # noqa: BLE001
                    log("connect error", ex)
                continue
            if self.connected and n % 12 == 0:
                import rtmidi
                if not any(E16_NAME in x for x in rtmidi.MidiOut().get_ports()):
                    log("E16 unplugged")
                    self.connected = False
                    for p in (self.midi_in, self.midi_out):
                        try:
                            p.close_port()
                        except Exception:  # noqa: BLE001
                            pass
                    self.midi_in = self.midi_out = None
            if self.connected:
                self.led_level()
                if n % 40 == 0:
                    self.draw(force=True)         # a sleeping or re-plugged E16 gets its picture back
                else:
                    self.draw()

    def state(self):
        knobs = self.mode.knobs() if self.mode_name != "OFF" else []
        return {"mode": self.mode_name, "modes": list(MODES), "holds_e16": self.connected, "owner_is_us": owner_is_us(),
                "screen_sent": self.screen_sent, "about": getattr(self.mode, "about", ""),
                "bank": self.bank, "first_track": self.bank * 4 + 1, "tracks_in_set": self.ntracks,
                "connected": self.connected, "device": self.device, "shift": self.shift,
                "title": self.mode.title() if self.mode_name != "OFF" else "",
                "knobs": [{k2: v for k2, v in k.items()} for k in knobs], "led_level": self.aam_level[0],
                "events": self.events[-10:], "fast": self.fast_state()}

    def fast_state(self):
        lat = sorted(self.lat)
        def pct(p):
            return round(lat[min(len(lat) - 1, int(p * len(lat)))] * 1000, 2) if lat else None
        return {"live_script": self.fast(), "vport": self.vout is not None, "script_install": self.script_install,
                "answers": len(lat), "median_ms": pct(0.5), "p95_ms": pct(0.95),
                "how": "Live: Settings > Link, Tempo & MIDI > a free Control Surface = Mantra E16, Input = %s" % VPORT}


ENGINE = None


class Api(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, obj, code=200):
        b = json.dumps(obj, indent=1).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/state"):
            return self.reply(ENGINE.state())
        self.reply({"about": __doc__.split("\n")[0], "routes": ["GET /state", "POST /mode", "POST /bank", "POST /inject",
                                                                 "POST /quit"]})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        try:
            j = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self.reply({"ok": False, "error": "bad json"}, 400)
        if self.path == "/mode":
            ok = ENGINE.set_mode(str(j.get("mode", "")))
            return self.reply({"ok": ok, "mode": ENGINE.mode_name})
        if self.path == "/bank":
            ENGINE.set_bank(int(j["bank"]) if "bank" in j else ENGINE.bank + int(j.get("delta", 0)))
            return self.reply({"ok": True, "bank": ENGINE.bank})
        if self.path == "/inject":
            ENGINE.heard(list(j.get("bytes", [])))
            return self.reply({"ok": True})
        if self.path == "/quit":
            self.reply({"ok": True})
            threading.Thread(target=stop, daemon=True).start()
            return
        self.reply({"ok": False, "error": "unknown route"}, 404)


def stop(*_):
    ENGINE.running = False
    # EXIT only when no other app will take the E16 (another app named, or AAM running as the default holder)
    import subprocess
    other = not owner_is_us() and (os.path.exists(OWNER) or subprocess.run(["pgrep", "-x", "AppAudioMixer"], capture_output=True).returncode == 0)
    ENGINE.disconnect(close_ports=True, exit_remote=not other)
    os._exit(0)


def main():
    global ENGINE
    os.makedirs(os.path.dirname(LOCKFILE), exist_ok=True)
    lf = open(LOCKFILE, "a+")
    try:
        fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("the E16 engine runs already (http://127.0.0.1:%d/state)" % PORT)
        sys.exit(0)
    ENGINE = Engine(device="--no-device" not in sys.argv)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    log("E16 engine start, mode", ENGINE.mode_name, "pid", os.getpid())
    ENGINE.script_install = install_script()
    log("Live's Mantra E16 script:", ENGINE.script_install)
    ENGINE.open_vport()
    threading.Thread(target=ENGINE.fast_listen, daemon=True).start()
    threading.Thread(target=ENGINE.draw_loop, daemon=True).start()
    threading.Thread(target=ENGINE.live_loop, daemon=True).start()
    threading.Thread(target=ENGINE.device_loop, daemon=True).start()
    ENGINE.refresh()
    ThreadingHTTPServer(("127.0.0.1", PORT), Api).serve_forever()


if __name__ == "__main__":
    main()
