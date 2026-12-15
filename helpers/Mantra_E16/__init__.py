"""Mantra E16: Ableton Live Assistant (Mantra)'s fast path for the OXI E16 (v49, 15.12.2026).

Marko, 15.12.2026: "E16 control is still stuttering, it's not smooth ... It's slow when I start to do things. It's
jumpy and unsmooth."

AbletonOSC reads its socket only on Live's control tick (every 100 ms), so turns sent through it change Live at most
ten times a second. MIDI that reaches a Control Surface is handed to receive_midi when it arrives. This script is
that Control Surface: the Assistant's E16 engine (helpers/e16_modes.py) owns the E16 and forwards every turn, already
accelerated, to the CoreMIDI source "Mantra E16 Live"; the script applies it at once and answers over UDP
127.0.0.1:11013 with the new value (the engine draws the rings and the screen from it).

Installed by the engine into ~/Music/Ableton/User Library/Remote Scripts/Mantra_E16. Once, by hand, in Live:
Settings > Link, Tempo & MIDI > a free Control Surface slot = Mantra E16, Input = Mantra E16 Live, Output = None
(Live lists new scripts only when it starts).

The wire (MIDI CC on the input):
    channel 1 CC <track> <n>   volume by n x 0.1 dB  (n signed 7-bit: 1..63 up, 127..65 down); a detent at 0 dB
    channel 2 CC <track> <n>   pan by n units (50L..C..50R); a detent at C
    channel 3 CC <track> 1|2   1 = 0 dB (Live's exact 0.85), 2 = pan centre
    channel 4 CC 0 <bank>      the bank the engine shows (tracks bank*4 .. bank*4+3): their mouse moves are sent
The answers (UDP JSON): {"k":"v","t":track,"vv","vs","pv","ps","ack":1|0} and every second
{"k":"hb","n":tracks,"curve":[[value,dB],...]} so the engine knows the script is there and Live's fader curve.
"""
import json
import re
import socket
import time

import Live
from _Framework.ControlSurface import ControlSurface

ENGINE = ("127.0.0.1", 11013)
VERSION = 1


def db_of(p, v):
    s = p.str_for_value(v).replace("−", "-")
    if "inf" in s:
        return -200.0
    m = re.search(r"-?\d+(\.\d+)?", s)
    return float(m.group(0)) if m else -200.0


def value_for_db(p, db):
    lo, hi = float(p.min), float(p.max)
    if db >= db_of(p, hi):
        return hi
    for _ in range(32):
        mid = (lo + hi) / 2
        if db_of(p, mid) < db:
            lo = mid
        else:
            hi = mid
    return hi


def vol_step(cur, delta):
    """the new dB of a volume moved by delta from cur (the same rule as the engine's prediction)"""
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


def signed(v):
    return v - 128 if v >= 64 else v


class MantraE16(ControlSurface):
    def __init__(self, c_instance):
        ControlSurface.__init__(self, c_instance)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.setblocking(False)
        self._bank = 0
        self._last_hb = 0.0
        self._watched = []
        self._exact = {}                  # track -> (value we set, dB we meant): sub-display precision
        self.song().add_tracks_listener(self._watch)
        self._watch()
        self.show_message("Mantra E16: ready (fast path for the OXI E16)")

    # --- the answers ---
    def _send(self, obj):
        try:
            self._sock.sendto(json.dumps(obj, separators=(",", ":")).encode(), ENGINE)
        except OSError:
            pass

    def _answer(self, i, ack):
        tracks = self.song().tracks
        if 0 <= i < len(tracks):
            v, p = tracks[i].mixer_device.volume, tracks[i].mixer_device.panning
            self._send({"k": "v", "t": i, "vv": float(v.value), "vs": str(v), "pv": float(p.value), "ps": str(p),
                        "ack": ack})
        elif ack:
            self._send({"k": "v", "t": i, "ack": ack, "gone": 1})

    def _heartbeat(self):
        tracks = self.song().tracks
        curve = []
        if len(tracks):
            p = tracks[0].mixer_device.volume
            for n in range(0, 65):
                x = n / 64.0
                curve.append([round(x, 5), db_of(p, x)])
            curve.append([0.85, db_of(p, 0.85)])
            curve.sort()
        self._send({"k": "hb", "ver": VERSION, "n": len(tracks), "bank": self._bank, "curve": curve})

    # --- mouse moves in Live (and automation) on the bank's tracks ---
    def _watch(self):
        for t, fv, fp in self._watched:
            try:
                t.mixer_device.volume.remove_value_listener(fv)
                t.mixer_device.panning.remove_value_listener(fp)
            except Exception:
                pass
        self._watched = []
        for i, t in enumerate(self.song().tracks):
            fv = (lambda i=i: self._moved(i))
            fp = (lambda i=i: self._moved(i))
            t.mixer_device.volume.add_value_listener(fv)
            t.mixer_device.panning.add_value_listener(fp)
            self._watched.append((t, fv, fp))

    def _moved(self, i):
        if self._bank * 4 <= i < self._bank * 4 + 4:
            self._answer(i, 0)

    # --- the turns: handled the moment they arrive ---
    def build_midi_map(self, midi_map_handle):
        ControlSurface.build_midi_map(self, midi_map_handle)
        h = self._c_instance.handle()
        for ch in range(4):
            for cc in range(128):
                Live.MidiMap.forward_midi_cc(h, midi_map_handle, ch, cc)

    def receive_midi(self, midi_bytes):
        if len(midi_bytes) != 3 or (midi_bytes[0] & 0xF0) != 0xB0 or (midi_bytes[0] & 0x0F) > 3:
            return ControlSurface.receive_midi(self, midi_bytes)
        ch, i, val = midi_bytes[0] & 0x0F, midi_bytes[1], midi_bytes[2]
        try:
            if ch == 3:
                if i == 0:
                    self._bank = val
                return
            tracks = self.song().tracks
            if i >= len(tracks):
                return self._answer(i, 1)
            vol, pan = tracks[i].mixer_device.volume, tracks[i].mixer_device.panning
            if ch == 0:
                ex = self._exact.get(i)
                cur = ex[1] if ex and abs(ex[0] - vol.value) < 1e-7 else db_of(vol, vol.value)
                new = vol_step(cur, signed(val) * 0.1)
                if new <= -70.0:
                    vol.value = float(vol.min)
                elif new == 0.0 and db_of(vol, 0.85) == 0.0:
                    vol.value = 0.85
                else:
                    vol.value = value_for_db(vol, new)
                self._exact[i] = (float(vol.value), new)
            elif ch == 1:
                pan.value = pan_step(pan.value * 50.0, signed(val)) / 50.0
            elif ch == 2:
                if val == 1:
                    vol.value = 0.85 if db_of(vol, 0.85) == 0.0 else value_for_db(vol, 0.0)
                    self._exact[i] = (float(vol.value), 0.0)
                elif val == 2:
                    pan.value = 0.0
            self._answer(i, 1)
        except Exception as ex:
            self.log_message("Mantra E16: %r" % (ex,))

    def update_display(self):
        ControlSurface.update_display(self)
        now = time.time()
        if now - self._last_hb > 1.0:
            self._last_hb = now
            try:
                self._heartbeat()
            except Exception:
                pass

    def disconnect(self):
        try:
            self.song().remove_tracks_listener(self._watch)
        except Exception:
            pass
        for t, fv, fp in self._watched:
            try:
                t.mixer_device.volume.remove_value_listener(fv)
                t.mixer_device.panning.remove_value_listener(fp)
            except Exception:
                pass
        self._watched = []
        self._send({"k": "bye"})
        try:
            self._sock.close()
        except Exception:
            pass
        ControlSurface.disconnect(self)


def create_instance(c_instance):
    return MantraE16(c_instance)
