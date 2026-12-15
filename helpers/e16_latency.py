#!/usr/bin/env python3
"""e16_latency.py: how fast and how smoothly an E16 turn reaches Live, old path against new (v49, 15.12.2026).

    python3 e16_latency.py old [N] [ms]       the OLD path, replayed for real against Live but READ-ONLY: the v48 engine's
                                              loop (take the waiting turns, one synchronous AbletonOSC question each,
                                              wait for the answer) with the read-only /live/mantra/e16/mix in place of the
                                              turn, N clicks of a hand every <ms>. Nothing in the open set changes.
    python3 e16_latency.py midi [N] [ms]      the NEW path's transport without Live: a virtual CoreMIDI source, a reader
                                              that answers over UDP as the Remote Script does; the round trip
    python3 e16_latency.py new --test-set [N] [ms] [knob]
                                              the NEW path in real Live through the running engine (POST /inject, the same
                                              path as a real knob; the engine times every answer of Live's script).
                                              THIS MOVES A TRACK'S VOLUME: only with a test set open, never his project.
    python3 e16_latency.py steps [ms]         the step sizes (dB per landing in Live) of one hand turn, old against new

Each prints the median and the 95th percentile (ms from the click to Live having the value) and the steps Live saw.
"""
import json
import os
import socket
import statistics
import sys
import threading
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else float("nan")


def report(name, lat_s, steps=None):
    ms = [x * 1000 for x in lat_s]
    print("%-5s clicks %3d  median %7.2f ms  95th %7.2f ms  max %7.2f ms" % (name, len(ms), statistics.median(ms),
                                                                               pct(ms, 0.95), max(ms)))
    if steps is not None:
        print("      clicks landing together in Live:", steps)


def old(n=40, gap=0.025):
    """the v48 live_loop, timing only: the turns of a hand pile up while each question waits for Live's tick"""
    from liveosc import ask
    clicks, done = [], []
    pend, lock, wake = [], threading.Lock(), threading.Event()
    stop = False

    def loop():
        while not stop or pend:
            wake.wait(0.05); wake.clear()
            with lock:
                work = pend[:]; pend.clear()
            if not work:
                continue
            ask("/live/mantra/e16/mix", 0, 4)          # one question per (track, what): one turn here, read-only
            t = time.perf_counter()
            done.append((t, work))
    th = threading.Thread(target=loop); th.start()
    for k in range(n):
        t = time.perf_counter()
        clicks.append(t)
        with lock:
            pend.append(k)
        wake.set()
        time.sleep(gap)
    time.sleep(0.4)
    stop = True; wake.set(); th.join()
    lat = []
    for t, work in done:
        lat += [t - clicks[k] for k in work]
    report("OLD", lat, [len(w) for _, w in done])


def midi(n=200, gap=0.01):
    import rtmidi
    port = 11099
    o = rtmidi.MidiOut(); o.open_virtual_port("Mantra E16 latency probe")
    time.sleep(0.5)
    i = rtmidi.MidiIn()
    idx = [k for k, nm in enumerate(i.get_ports()) if "latency probe" in nm]
    if not idx:
        print("the virtual source is not visible"); return
    i.open_port(idx[0])
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); rx.bind(("127.0.0.1", port)); rx.settimeout(1)
    i.set_callback(lambda ev, _: tx.sendto(json.dumps({"k": "v", "t": ev[0][1], "ack": 1}).encode(), ("127.0.0.1", port)))
    sent, lat = {}, []
    def reader():
        for _ in range(n):
            try:
                rx.recv(1000); lat.append(time.perf_counter() - sent.pop(min(sent)))
            except (socket.timeout, ValueError):
                break
    th = threading.Thread(target=reader); th.start()
    for k in range(n):
        sent[k] = time.perf_counter(); o.send_message([0xB0, k % 128, 1]); time.sleep(gap)
    th.join(); i.close_port(); o.close_port()
    report("MIDI", lat)


def new(n=40, gap=0.025, knob=1):
    def post(path, obj):
        r = urllib.request.Request("http://127.0.0.1:8976" + path, json.dumps(obj).encode(), {"Content-Type": "application/json"})
        return json.load(urllib.request.urlopen(r, timeout=2))
    st = json.load(urllib.request.urlopen("http://127.0.0.1:8976/state", timeout=2))
    if not st["fast"]["live_script"]:
        print("Live's Mantra E16 script does not answer: choose it in Live's Settings first"); return
    a0 = st["fast"]["answers"]
    for k in range(n):
        post("/inject", {"bytes": [176, knob, 1 if k < n // 2 else 127]})
        time.sleep(gap)
    time.sleep(0.5)
    f = json.load(urllib.request.urlopen("http://127.0.0.1:8976/state", timeout=2))["fast"]
    print("NEW   answers %d (new %d)  median %s ms  95th %s ms  (from the engine, click sent -> Live's script answered)"
          % (f["answers"], f["answers"] - a0, f["median_ms"], f["p95_ms"]))


def steps(gap=0.025):
    """one hand turn of 12 clicks at <gap>: dB per click, old rule against new"""
    import e16_modes as M
    t, old_s, rec = 0.0, [], []
    for k in range(12):
        rec = [x for x in rec if t - x < 0.15] + [t]
        old_s.append(round(0.25 * (1.0 + min(len(rec) - 1, 10) * 0.15), 3))
        t += gap
    a, new_s, t = M.Accel(), [], 0.0
    for k in range(12):
        new_s.append(round(0.2 * a.factor(0, t), 3)); t += gap
    print("dB per click, OLD rule (near 0 dB):", old_s)
    print("dB per click, NEW rule (near 0 dB):", new_s)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    cmd = a[0] if a else ""
    num = [float(x) for x in a[1:]]
    if cmd == "old":
        old(int(num[0]) if num else 40, (num[1] if len(num) > 1 else 25) / 1000)
    elif cmd == "midi":
        midi(int(num[0]) if num else 200, (num[1] if len(num) > 1 else 10) / 1000)
    elif cmd == "new":
        if "--test-set" not in sys.argv:
            print("refused: this moves a track's volume; open a TEST set in Live and add --test-set"); sys.exit(2)
        new(int(num[0]) if num else 40, (num[1] if len(num) > 1 else 25) / 1000, int(num[2]) if len(num) > 2 else 1)
    elif cmd == "steps":
        steps((num[0] if num else 25) / 1000)
    else:
        print(__doc__)
