#!/usr/bin/env python3
"""AUDIO: Analyze in djay Pro (Ableton Live Assistant v42, Marko 13.12.2026: "If I put some random song inside, I can
then open my Ableton assistant and just click 'analyze in DJ Pro' ... The project is basically like a hand in the glove
for that song." and "drive the beats ... beats per minute through time so it fits all the time").

    python3 djay_fit.py              ANALYZE IN DJAY PRO: the selected audio clip in Live (Live's selected clip, else the
                                     selected track's slot / first audio clip), analysed by djayan (djay Pro's BPM and key,
                                     the fluid beat grid, sections; the sidecar <song>.analysis.json), then fitted IN PLACE
                                     in ONE undo step: Live's tempo = djay's BPM, the clip warped so every song beat sits on
                                     Live's beat (metronome on the song), the first downbeat on a bar, a locator at every
                                     section and at the end, djay's cues, Live's scale = djay's key, BPM/key in the clip name
    python3 djay_fit.py --fluid      FLUID TEMPO SET: a new Live set "<song> (djay tempo map).als" whose master tempo is the
                                     song's tempo map (automation, one step per bar or per beat), opened in Live, the song
                                     placed and warped 1:1 on it, locators and scale: Live's BPM display follows the song
    python3 djay_fit.py --dry        CHECK: analysis and plan only, nothing changed in Live
    python3 djay_fit.py --verify-set <project.als>   open a project of djay_projects.py in Live and read it back
    options: --file F (the song, instead of Live's clip; with --fluid only), --out DIR (where the fluid set goes),
             --json (the result as JSON on the last line), --no-send (do not ask djay Pro, only the sidecar/ours)
The last line is the verdict: DONE ... or STOPPED: ...
"""
import json
import os
import re
import subprocess
import sys
import time
import gzip

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import djay_plan as dp            # noqa: E402

ARGS = sys.argv[1:]
DRY, FLUID, JSON_OUT, NO_SEND = "--dry" in ARGS, "--fluid" in ARGS, "--json" in ARGS, "--no-send" in ARGS
WORK = os.path.expanduser("~/Library/Caches/ableton-live-assistant/djay")
DJAYAN = os.path.expanduser("~/.local/bin/djayan")
LIVE_APP = "Ableton Live 12 Suite"
TEMPLATES = [os.path.expanduser("~/Music/Ableton/User Library/Templates/Untitled.als"),
             "/Applications/Ableton Live 12 Suite.app/Contents/App-Resources/Builtin/Templates/DefaultLiveSet.als"]
FLUID_HOME = os.path.expanduser("~/Music/Ableton/djay fits")
RESULT = {}


def say(s):
    print(s, flush=True)


def opt(name):
    if name in ARGS:
        i = ARGS.index(name)
        if i + 1 < len(ARGS):
            return ARGS[i + 1]
    return None


def stop(msg, code=2):
    say("STOPPED: " + msg)
    if JSON_OUT:
        RESULT["error"] = msg
        print(json.dumps(RESULT))
    sys.exit(code)


def osc():
    import liveosc
    return liveosc


def ask_file(address, payload=None, wait=60.0):
    """a question whose answer is a JSON file (the readback is too big for one datagram)"""
    os.makedirs(WORK, exist_ok=True)
    ans = os.path.join(WORK, "answer.json")
    if os.path.exists(ans):
        os.remove(ans)
    if payload is None:
        arg = ans
    else:
        payload = dict(payload, answer=ans)
        arg = os.path.join(WORK, "plan.json")
        json.dump(payload, open(arg, "w"))
    try:
        r = osc().ask(address, arg, wait=wait)
    except RuntimeError as e:
        if "Unknown OSC address" in str(e) or "no handler" in str(e).lower():
            stop("AbletonOSC lacks %s: apply abletonosc/mantra-application.patch (see abletonosc/README.md)" % address)
        raise
    if r is None or not os.path.exists(ans):
        # an answer can be late on a big set: wait for the file a little longer
        end = time.time() + wait
        while time.time() < end and not os.path.exists(ans):
            time.sleep(0.2)
    if not os.path.exists(ans):
        return None
    time.sleep(0.05)
    return json.load(open(ans))


# ---------------------------------------------------------------- the analysis (djayan, the sidecar)
def sidecar_for(path):
    p = path + ".analysis.json"
    if os.path.exists(p):
        return p
    try:
        out = subprocess.run([DJAYAN, "sidecar", path], capture_output=True, text=True, timeout=60).stdout
        m = re.search(r"(/\S.*?\.json)", out)
        if m and os.path.exists(m.group(1)):
            return m.group(1)
    except Exception:
        pass
    return None


def analysis(path):
    sc = sidecar_for(path)
    if sc:
        doc = json.load(open(sc))
        say("analysis: the sidecar %s (%s)" % (os.path.basename(sc), doc.get("schema", "?")))
        return doc, sc
    if not os.path.exists(DJAYAN):
        stop("djayan is not installed (~/.local/bin/djayan, repo DJAY_ANALYSIS_PRIVATE)")
    tries = ([[DJAYAN, "analyze", path, "--json", "--send"]] if not NO_SEND else []) + [[DJAYAN, "analyze", path, "--json"]]
    for cmd in tries:
        say("analysis: " + " ".join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd[:2])) +
            (" --send (djay Pro analyses it in the background)" if "--send" in cmd else ""))
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        out, err = p.communicate(timeout=1800)
        for line in (err or "").splitlines()[-6:]:
            say("  djayan: " + line)
        if p.returncode == 0 and out.strip():
            doc = json.loads(out.strip().splitlines()[-1])
            sc = sidecar_for(path)
            if sc:
                doc = json.load(open(sc))
            return doc, sc
    stop("djayan could not analyse %s" % os.path.basename(path))


# ---------------------------------------------------------------- Live
def target():
    r = ask_file("/live/mantra/djay/target", wait=5.0)
    if r is None:
        stop("Live did not answer (is Ableton Live open with AbletonOSC as a Control Surface?)")
    return r


def check(plan, probe_beats):
    return ask_file("/live/mantra/djay/check", dict(plan, probe_beats=probe_beats), wait=30.0)


def beat_errors(a, plan, chk):
    """per song beat: Live's file position of the song beat's clip beat minus the song beat (seconds)"""
    B = a["beats"]
    pr = chk.get("probes") or []
    return [(p[1] - B[i]) if p[1] is not None else None for i, p in enumerate(pr[:len(B)])]


def stats(errs, n):
    """max and mean |error| in ms at the start, the middle and the end (a third each) and overall"""
    e = [abs(x) for x in errs if x is not None]
    if not e:
        return {}
    k = max(1, len(e) // 3)
    part = {"start": e[:k], "middle": e[k:2 * k], "end": e[2 * k:], "all": e}
    return {name: {"max_ms": round(max(v) * 1000, 3), "mean_ms": round(sum(v) / len(v) * 1000, 3), "beats": len(v)}
            for name, v in part.items() if v}


def summary_lines(a, plan):
    i = plan["info"]
    yield "djay: %s BPM [%s], key %s, %d beats, %d bars, %d sections [%s]%s" % (
        ("%.2f" % i["bpm"]).rstrip("0").rstrip("."), i["bpm_source"] or "beats", i["key"] or "?", i["beats"], i["bars"],
        i["sections"], i["sections_source"], ", fluid grid" if a["fluid"] else "")
    B = a["beats"]
    mean = 60.0 * (len(B) - 1) / (B[-1] - B[0])
    if a["bpm"] and abs(mean - a["bpm"]) / a["bpm"] > 0.03:
        yield "note: the song's beats run at %.1f BPM on average, djay says %.1f (local %.0f to %.0f)" % (
            mean, a["bpm"], min(60 / (y - x) for x, y in zip(B, B[1:])), max(60 / (y - x) for x, y in zip(B, B[1:])))
    yield "plan: %d warp markers (every bar, every beat where a bar is not straight within %d ms), first downbeat on beat %g of the timeline" % (
        i["markers"], int(dp.TOL * 1000), i["first_downbeat_at"] + 1)
    if plan.get("tempo_map"):
        v = [b for _, b in plan["tempo_map"]]
        yield "tempo map: %d points, %.1f to %.1f BPM" % (len(v), min(v), max(v))
    yield "locators: " + ", ".join("%s @%g" % (n, round(t, 2)) for t, n in plan["cues"])


def in_place():
    t = target()
    c = t.get("clip")
    if not c:
        stop("no audio clip: select the song's clip (or its track) in Live")
    say("clip: \"%s\" on track %d \"%s\" (%s, %s)" % (c["name"], c["track"] + 1, c["track_name"], c["kind"], t.get("why")))
    if t["song"]["playing"] and not DRY:
        stop("Live is playing: stop it first (the locators are set at the playhead)")
    doc, sc = analysis(c["file"])
    import djay_grid
    a = djay_grid.choose(c["file"], dp.norm(doc))
    say("grid: %s (%s)" % (a["grid"]["chosen"], a["grid"].get("why", "")))
    plan = dp.make(a, c, mode="steady")
    for line in summary_lines(a, plan):
        say(line)
    RESULT.update(info=plan["info"], sidecar=sc, file=c["file"], cues=plan["cues"])
    if not plan["info"]["on_bar"] and c["kind"] == "arrangement":
        say("note: the clip does not start on a bar line in the timeline, so the downbeat is off the bars: move it to a bar and run again")
    if DRY:
        say("DONE (CHECK): nothing changed in Live")
        return
    r = ask_file("/live/mantra/djay/fit", plan, wait=120.0)
    if r is None:
        stop("Live did not answer the fit (it may still be working: look at the set)")
    if r.get("error"):
        stop(r["error"])
    if r.get("failed"):
        say("not done: " + "; ".join(r["failed"]))
    verify(a, plan, c, r)


def verify(a, plan, c, r):
    P, i0, cb = dp.clip_beats(a)
    chk = check(plan, cb)
    s = chk["song"]
    errs = beat_errors(a, plan, chk)
    st = stats(errs, len(a["beats"]))
    RESULT.update(done=r.get("done"), failed=r.get("failed"), tempo=s["tempo"], scale=[s["root_note"], s["scale_name"]],
                  warp_markers=len(chk["warp_markers"]), locators=s["cues"], beat_error=st,
                  clip_name=chk["clip"]["name"])
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    say("Live now: tempo %.2f, scale %s %s, clip \"%s\", warping %s, %d warp markers, %d locators" % (
        s["tempo"], names[s["root_note"] % 12], s["scale_name"], chk["clip"]["name"], chk["clip"]["warping"],
        len(chk["warp_markers"]), len(s["cues"])))
    # Live puts a locator made through its API on the arrangement's grid (a bar at the usual zoom): same name within a bar
    want = [(round(t, 3), n) for t, n in plan["cues"]]
    have = [(round(t, 3), n) for t, n in s["cues"]]
    missing = [w for w in want if not any(h[1] == w[1] and abs(h[0] - w[0]) <= 4.0 for h in have)]
    snapped = [w for w in want if w not in missing and not any(h[1] == w[1] and abs(h[0] - w[0]) < 0.01 for h in have)]
    RESULT["locators_missing"] = missing
    RESULT["locators_snapped"] = snapped
    if missing:
        say("locators missing: " + ", ".join("%s @%g" % (n, t) for t, n in missing))
    if snapped:
        say("locators Live put on its grid (not on the exact beat): " + ", ".join("%s @%g" % (n, t) for t, n in snapped))
    if st:
        say("song beats vs Live's beats (the metronome): max %.2f ms, mean %.2f ms over %d beats (start max %.2f, middle %.2f, end %.2f)" % (
            st["all"]["max_ms"], st["all"]["mean_ms"], st["all"]["beats"], st["start"]["max_ms"],
            st.get("middle", st["all"])["max_ms"], st.get("end", st["all"])["max_ms"]))
    ok = not missing and not r.get("failed") and st and st["all"]["max_ms"] <= dp.TOL * 1000 + 1
    say(("DONE: " if ok else "DONE with notes: ") + "%s fitted (tempo %.2f, %d warp markers, %d locators, %s %s); Cmd+Z undoes it in one step" % (
        os.path.basename(c["file"]), s["tempo"], len(chk["warp_markers"]), len(s["cues"]), names[s["root_note"] % 12], s["scale_name"]))


# ---------------------------------------------------------------- the fluid tempo set (a project of its own)
def fluid():
    import djay_project as pj
    f = opt("--file")
    if not f:
        t = target()
        if not t.get("clip"):
            stop("no audio clip selected in Live (or give --file)")
        f = t["clip"]["file"]
    f = os.path.abspath(f)
    inside = os.path.realpath(f).startswith(os.path.realpath(pj.SONGS) + os.sep)
    home = os.path.expanduser(opt("--out") or (pj.HOME if inside else os.path.join(os.path.dirname(f), "Ableton Live Project")))
    if DRY:
        say("DONE (CHECK): the project would be %s; nothing written" % os.path.join(home, pj.song_title(f)))
        return
    say("project: %s → %s (the set references the song; djayan's analysis is kept in the project)" % (os.path.basename(f), home))
    r = pj.make(f, home=home, send=not NO_SEND, force=True, run_djayan=True)
    a, plan = r.pop("analysis"), r.pop("plan")
    for line in summary_lines(a, plan):
        say(line)
    RESULT.update(r)
    say("set: %s (%d tempo events, %d warp markers); tempo map vs the song's beats: max %.2f ms, mean %.2f ms" % (
        r["set"], r["tempo_events"], r["warp_markers"], r["map_error_ms"]["max"], r["map_error_ms"]["mean"]))
    if "--no-open" in ARGS:
        say("DONE: written, not opened")
        return
    subprocess.run(["open", "-g", "-a", LIVE_APP, r["set"]])
    say("Live: opening it (if Live asks to save the set that was open, that answer is yours)")
    want = plan["clip_name"]
    end, c = time.time() + 240, None
    while time.time() < end:
        time.sleep(2)
        try:
            t = ask_file("/live/mantra/djay/target", wait=3.0)
        except Exception:
            t = None
        cl = (t or {}).get("clip")
        if cl and cl.get("name") == want:
            c = cl
            break
    if not c:
        stop("the set did not open in Live within 4 minutes")
    say("Live: the set is open")
    live_verify(a, plan, c)
    tempo_probe(plan)


def open_and_wait(als, want):
    subprocess.run(["open", "-g", "-a", LIVE_APP, als])
    say("Live: opening %s (if Live asks to save the set that was open, that answer is yours)" % os.path.basename(als))
    end = time.time() + 240
    while time.time() < end:
        time.sleep(2)
        try:
            t = ask_file("/live/mantra/djay/target", wait=3.0)
        except Exception:
            t = None
        cl = (t or {}).get("clip")
        if cl and cl.get("name") == want:
            return cl
    stop("the set did not open in Live within 4 minutes")


def verify_set():
    """--verify-set <project .als>: open a project made by djay_projects.py in Live and read it back"""
    import djay_project as pj, djay_grid
    als = os.path.abspath(opt("--verify-set"))
    folder = os.path.dirname(als)
    song = open(os.path.join(folder, ".source")).read().strip()
    title = os.path.splitext(os.path.basename(als))[0]
    doc, sc = pj.analyse(song, os.path.join(folder, title + ".analysis.json"))
    a = djay_grid.choose(song, dp.norm(doc))
    plan = dp.make(a, {"kind": "arrangement", "start_time": 0.0, "name": title, "file": song, "warping": False}, mode="fluid")
    for line in summary_lines(a, plan):
        say(line)
    say("grid: %s (%s)" % (a["grid"]["chosen"], a["grid"].get("why", "")))
    c = open_and_wait(als, plan["clip_name"])
    say("Live: the set is open")
    live_verify(a, plan, c)
    tempo_probe(plan)


def live_verify(a, plan, c):
    """read the opened set back: warp markers through Live's own beat_to_sample_time, locators, scale, tempo"""
    if os.path.realpath(c.get("file") or "/nonexistent") != os.path.realpath(plan["file"]):
        stop("Live opened the set but shows the song OFFLINE (Live's file: \"%s\")" % c.get("file"))
    plan = dict(plan, kind=c["kind"], track=c["track"], index=c["index"], file=c["file"])
    P, i0, cb = dp.clip_beats(a)
    chk = check(plan, cb)
    s = chk["song"]
    errs = beat_errors(a, plan, chk)
    st = stats(errs, len(a["beats"]))
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    want = [(round(t, 3), n) for t, n in plan["cues"]]
    have = [(round(t, 3), n) for t, n in s["cues"]]
    missing = [w for w in want if not any(abs(w[0] - h[0]) < 0.01 and w[1] == h[1] for h in have)]
    RESULT.update(live={"tempo": s["tempo"], "scale": [s["root_note"], s["scale_name"]], "warp_markers": len(chk["warp_markers"]),
                        "locators": s["cues"], "locators_missing": missing, "beat_error": st, "clip": chk["clip"]})
    say("Live reads back: scale %s %s, %d warp markers, %d locators%s, clip \"%s\"" % (
        names[s["root_note"] % 12], s["scale_name"], len(chk["warp_markers"]), len(s["cues"]),
        (" (missing: %s)" % ", ".join(n for _, n in missing)) if missing else "", chk["clip"]["name"]))
    if st:
        say("song beats vs Live's beats (the metronome): max %.2f ms, mean %.2f ms over %d beats (start %.2f, middle %.2f, end %.2f max)" % (
            st["all"]["max_ms"], st["all"]["mean_ms"], st["all"]["beats"], st["start"]["max_ms"],
            st.get("middle", st["all"])["max_ms"], st.get("end", st["all"])["max_ms"]))


def tempo_probe(plan):
    """Live's tempo read at points of the map (the playhead moved while stopped, put back after)"""
    L = osc()
    tm = plan["tempo_map"]
    if len(tm) < 2:
        return
    keep = L.ask("/live/song/get/current_song_time", wait=3.0)
    idx = sorted(set([0, 1, 2, len(tm) // 2 - 1, len(tm) // 2, len(tm) // 2 + 1, len(tm) - 3, len(tm) - 2]))
    idx = [i for i in idx if 0 <= i < len(tm) - 1]
    diffs = []
    for i in idx:
        b = (tm[i][0] + tm[i + 1][0]) / 2
        L.tell("/live/song/set/current_song_time", float(b))
        time.sleep(0.3)
        v = L.ask("/live/song/get/tempo", wait=3.0)
        if v:
            diffs.append((b, tm[i][1], float(v[0])))
    if keep:
        L.tell("/live/song/set/current_song_time", float(keep[0]))
    RESULT["tempo_probe"] = diffs
    if diffs:
        worst = max(abs(w - h) for _, w, h in diffs)
        say("Live's tempo at %d points of the map: off by at most %.3f BPM (%s)" % (
            len(diffs), worst, ", ".join("%.1f→%.2f" % (w, h) for _, w, h in diffs[:4])))


if __name__ == "__main__":
    try:
        verify_set() if opt("--verify-set") else fluid() if FLUID else in_place()
    except SystemExit:
        raise
    except Exception as e:
        stop("%s: %s" % (type(e).__name__, e), code=3)
    if JSON_OUT:
        print(json.dumps(RESULT))
