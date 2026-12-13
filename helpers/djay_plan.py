"""djay_plan.py: the pure part of "Analyze in djay Pro" (Ableton Live Assistant v42, 13.12.2026). No Live, no numpy.

Marko, 13.12.2026: "If I put some random song inside, I can then open my Ableton assistant and just click 'analyze in
DJ Pro' ... My Ableton Live projects need to adjust so it fits ... The project is basically like a hand in the glove for
that song." Then: "the metronome from the Ableton Live is following this song precisely because it has a fluid beat
grid. You need to also drive the beats ... beats per minute through time so it fits all the time."

The song's beats (seconds in the file, from the sidecar <song>.analysis.json, schema mantra-song-analysis/1) become:
  * clip beats: song beat i sits on clip beat c_i = P + (i - i0), i0 the first downbeat, P a whole bar (so the file's
    first sample is at clip beat >= 0);
  * warp markers (clip beat, file seconds) at every bar, and at every beat of a bar whose beats stray more than TOL
    from a straight line through the bar: Live's beat k is then the song's beat k (the metronome clicks on it);
  * a tempo map: one step per bar (240 / bar length) or per beat (60 / beat length) where the bar's beats would be off by
    more than TOL; the same points as the warp markers, so the audio plays 1:1 under the map;
  * locators at the sections (djay's when the sidecar has djay_sections, else ours), djay's cues, key changes;
  * Live's scale (root note + Major/Minor) from djay's key; the clip name carries BPM, Camelot and key.
"""
import math

TOL = 0.010                       # seconds: the most a beat may be off the straight line inside its bar
PCS = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
       "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
KIND = {"intro": "Intro", "main": "Main", "peak": "Peak", "break": "Break", "drop": "Drop", "outro": "Outro",
        "verse": "Verse", "chorus": "Chorus", "bridge": "Bridge", "buildup": "Build"}


def norm(doc):
    """the fields we use, from a sidecar (mantra-song-analysis/1) or from `djayan analyze --json`"""
    g = doc.get("beatgrid") or {}
    bpm = doc.get("bpm") or {}
    bpm_v = bpm.get("value") if isinstance(bpm, dict) else bpm
    cues = doc.get("cues") or {}
    user = cues.get("djay_user_cues_s") if "djay_user_cues_s" in cues else cues.get("user")
    magic = cues.get("magic_start_s") if "magic_start_s" in cues else (cues.get("magic") or {}).get("magicStartCueTime")
    # only djay Pro's own sections become locators (Marko, 13.12.2026: "only djay Pro's sections count"); ours never
    secs, src = doc.get("djay_sections") or [], "djay"
    if not secs:
        secs, src = [], "djay sections missing"
    dur = doc.get("duration_s") or doc.get("duration")
    return {"bpm": float(bpm_v) if bpm_v else None, "bpm_source": bpm.get("source") if isinstance(bpm, dict) else None,
            "key": doc.get("key") or {}, "beats": [float(x) for x in g.get("beats") or []],
            "downbeats": [float(x) for x in g.get("downbeats") or []], "bpb": int(g.get("beats_per_bar") or 4),
            "fluid": bool(g.get("fluid")), "grid_source": g.get("source"), "sections": secs, "sections_source": src,
            "user_cues": [(c if isinstance(c, (int, float)) else (c.get("time") or c.get("time_s") or 0)) for c in (user or [])],
            "magic": magic, "key_changes": doc.get("key_changes") or [], "duration": float(dur) if dur else None,
            "title": doc.get("title")}


def first_downbeat_index(beats, downbeats):
    if not downbeats:
        return 0
    d0 = downbeats[0]
    return min(range(len(beats)), key=lambda i: abs(beats[i] - d0))


def clip_beats(a):
    """(P, i0, c) : clip beat of every song beat; the first downbeat on a whole bar P"""
    B, bpb = a["beats"], a["bpb"]
    i0 = first_downbeat_index(B, a["downbeats"])
    first = 60.0 / (B[1] - B[0]) if len(B) > 1 else (a["bpm"] or 120.0)
    pre = i0 + B[0] * first / 60.0                    # clip beats from the file's first sample to the first downbeat
    P = bpb * math.ceil(pre / bpb - 1e-9)
    return P, i0, [P + (i - i0) for i in range(len(B))]


def steps(a, tol=TOL):
    """indices of the beats that carry a warp marker and a tempo step: every bar's downbeat, every beat of a bar that
    is not straight within tol, every pick-up beat before the first bar, and the last beat"""
    B, bpb = a["beats"], a["bpb"]
    P, i0, c = clip_beats(a)
    pts = set(range(0, min(i0 + 1, len(B))))
    i = i0
    while i < len(B) - 1:
        j = min(i + bpb, len(B) - 1)
        pts.add(i); pts.add(j)
        span = B[j] - B[i]
        for k in range(i + 1, j):
            if abs(B[i] + (k - i) * span / (j - i) - B[k]) > tol:
                pts.update(range(i, j + 1)); break
        i = j
    pts.add(len(B) - 1)
    pts = sorted(pts)
    # a point on the straight line between its neighbours (within 1 ms) says nothing: a straight grid keeps its ends only
    out = [pts[0]]
    for k in range(1, len(pts) - 1):
        a_, b_, n_ = out[-1], pts[k], pts[k + 1]
        if abs(B[a_] + (B[n_] - B[a_]) * (b_ - a_) / (n_ - a_) - B[b_]) > 0.001:
            out.append(b_)
    out.append(pts[-1])
    return out


def sec_to_clip_beat(a, c, t):
    """the clip beat of a moment of the file (linear between beats, the first/last segment's rate outside)"""
    B = a["beats"]
    if len(B) < 2:
        return 0.0
    if t <= B[0]:
        return c[0] - (B[0] - t) / (B[1] - B[0])
    if t >= B[-1]:
        return c[-1] + (t - B[-1]) / (B[-1] - B[-2])
    lo, hi = 0, len(B) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if B[m] <= t: lo = m
        else: hi = m
    return c[lo] + (t - B[lo]) / (B[hi] - B[lo])


def key_scale(key):
    """(root_note 0..11, 'Major'|'Minor', label) from djay's key"""
    if not key:
        return None, None, ""
    tonic = key.get("tonic")
    if tonic is None and key.get("name"):
        tonic = key["name"].split()[0]
    pc = key.get("pc", PCS.get(str(tonic)))
    mode = (key.get("mode") or ("minor" if "minor" in str(key.get("name", "")).lower() else "major")).lower()
    label = ((key.get("camelot") or "") + " " + (key.get("name") or "")).strip()
    return pc, "Minor" if mode.startswith("min") else "Major", label


def section_name(s, n):
    if s.get("source") == "djay" and s.get("name"):
        return str(s["name"])
    kind = str(s.get("kind") or s.get("name") or "Section").lower()
    nm = KIND.get(kind, kind.title())
    lab = s.get("label")
    return nm + (" " + str(lab) if lab else "")


def make(a, clip, mode="steady", tol=TOL, lead_bars=0):
    """the plan for /live/mantra/djay/fit. clip: Live's answer (kind, start_time, sample_rate ...).
    mode 'steady': one tempo (djay's BPM), the clip warped onto the straight grid at every step point.
    mode 'fluid': the same warp markers, and a tempo map (list of (arrangement beat, bpm)) for the set."""
    B = a["beats"]
    if len(B) < 8:
        raise ValueError("the analysis has %d beats: too few for a grid" % len(B))
    P, i0, c = clip_beats(a)
    bpb = a["bpb"]
    pts = steps(a, tol)
    markers = [[float(c[i]), float(B[i])] for i in pts]
    s0 = sec_to_clip_beat(a, c, 0.0)                         # the file's first sample, in clip beats (>= 0)
    S = P - bpb * math.ceil((P - s0) / bpb - 1e-9) - bpb * lead_bars  # the clip starts a whole bar before the downbeat
    dur = a["duration"] or (B[-1] + (B[-1] - B[-2]))
    E = sec_to_clip_beat(a, c, dur)
    A = float(clip.get("start_time") or 0.0) if clip.get("kind") == "arrangement" else 0.0

    def tl(cb):                                              # arrangement beat of a clip beat
        return A + cb - S
    cues = []
    for n, s in enumerate(a["sections"]):
        t = float(s.get("start", 0.0))
        cues.append([tl(sec_to_clip_beat(a, c, t)), section_name(s, n), "section"])
    if a["magic"] is not None and float(a["magic"]) > 0.05:
        cues.append([tl(sec_to_clip_beat(a, c, float(a["magic"]))), "Magic Start", "djay"])
    for k, t in enumerate(a["user_cues"]):
        cues.append([tl(sec_to_clip_beat(a, c, float(t))), "Cue %d" % (k + 1), "djay"])
    for kc in a["key_changes"]:
        t = float(kc.get("time", kc.get("start", 0.0)))
        cues.append([tl(sec_to_clip_beat(a, c, t)), "Key: " + str(kc.get("camelot", "") + " " + kc.get("name", "")).strip(), "key"])
    # the end: the bar line after the last sound (Live's own locators snap to bars anyway)
    cues.append([bpb * math.ceil(tl(E) / bpb - 1e-6), "End", "end"])
    # two locators on one spot: keep the first (the section), the others join its name
    cues.sort(key=lambda q: q[0])
    merged = []
    for q in cues:
        q[0] = round(q[0], 4)
        if merged and abs(merged[-1][0] - q[0]) < 0.05:
            merged[-1][1] += " · " + q[1]
        else:
            merged.append(q)
    root, scale, klabel = key_scale(a["key"])
    bpm = a["bpm"] or 60.0 * (len(B) - 1) / (B[-1] - B[0])
    base = (clip.get("name") or a.get("title") or "Song").split(" | ")[0]
    plan = {
        "kind": clip.get("kind"), "track": clip.get("track"), "index": clip.get("index"), "file": clip.get("file"),
        "tempo": round(bpm, 3) if mode == "steady" else None,
        "warp": {"mode": None if clip.get("warping") else 4, "markers": markers,
                 # non-looping arrangement clip: loop_end is the region's end, loop_start its content start
                 "loop_end": E, "loop_start": S, "start_marker": S, "end_marker": E,
                 "order": ["loop_end", "loop_start", "start_marker", "end_marker", "loop_end"]},
        "cues": [[q[0], q[1]] for q in merged],
        "root_note": root, "scale_name": scale,
        "clip_name": "%s | %s BPM | %s" % (base, ("%.1f" % bpm).rstrip("0").rstrip("."), klabel),
        "info": {"P": P, "i0": i0, "S": S, "E": E, "A": A, "first_downbeat_at": tl(P), "bars": int((len(B) - 1 - i0) // bpb),
                 "beats": len(B), "markers": len(markers), "sections": len(a["sections"]), "sections_source": a["sections_source"],
                 "key": klabel, "bpm": bpm, "bpm_source": a["bpm_source"], "grid_source": a["grid_source"], "mode": mode,
                 "on_bar": abs((tl(P) / bpb) - round(tl(P) / bpb)) < 1e-6},
    }
    if mode == "fluid":
        plan["tempo_map"] = tempo_map(a, c, pts, tl)
        plan["info"]["tempo_points"] = len(plan["tempo_map"])
    return plan


def tempo_map(a, c, pts, tl):
    """[(arrangement beat, bpm)]: from each step point to the next, the tempo that plays that stretch 1:1"""
    B = a["beats"]
    out = []
    for p, q in zip(pts[:-1], pts[1:]):
        bpm = 60.0 * (c[q] - c[p]) / (B[q] - B[p])
        if out and abs(out[-1][1] - bpm) < 1e-4:
            continue
        out.append((tl(c[p]), bpm))
    return out


def seconds_at(tmap, beat):
    """seconds from arrangement beat 0 to `beat` under a step tempo map (the first value before the first point)"""
    if not tmap:
        return 0.0
    t, pos, v = 0.0, 0.0, tmap[0][1]
    for b, bpm in tmap:
        if b >= beat:
            break
        if b > pos:
            t += (b - pos) * 60.0 / v
            pos = b
        v = bpm
    return t + (beat - pos) * 60.0 / v


def map_errors(a, plan):
    """how far Live's beat k (under the tempo map) is from the song's beat k in real time, per beat (seconds)"""
    B = a["beats"]
    P, i0, c = clip_beats(a)
    tmap, A, S = plan["tempo_map"], plan["info"]["A"], plan["info"]["S"]
    t0 = seconds_at(tmap, A + c[0] - S) - B[0]
    return [seconds_at(tmap, A + c[i] - S) - t0 - B[i] for i in range(len(B))]
