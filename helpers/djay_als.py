"""djay_als.py: a Live set (.als, gzipped XML) for one song, written WITHOUT Live (Ableton Live Assistant v42, 13.12.2026).

Marko, 13.12.2026: "Create for each song ... one Ableton Live project with the sections in Ableton Live and all other data
in Ableton Live. You're going to read from djay Pro and transfer that data to Ableton."

From the plan of djay_plan.make(mode="fluid") the set gets:
  * the song on track 1 of the timeline, warped (Complex) with the plan's warp markers: every song beat on Live's beat;
  * the master tempo as automation: the tempo map, a step at every bar (or beat), so the song plays 1:1 and Live's BPM
    display follows it; the Manual tempo is the first value;
  * locators (sections, djay's cues, the end) at their exact beats (no snapping, unlike Live's own set_or_delete_cue);
  * the set's scale (root + Major/Minor) and the clip's; the track and clip names carry BPM, Camelot and key.
The template is djay_template.als (Marko's Untitled.als of 13.12.2026, Live 12.4.6); the clip XML djay_audioclip.xml is a
Live 12.4 audio clip taken from his own set.
"""
import gzip
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "djay_template.als")
CLIP = os.path.join(HERE, "djay_audioclip.xml")
SCALES = {"Major": 0, "Minor": 1}


def probe(path):
    """(frames, sample rate) as ffprobe sees the file"""
    try:
        out = subprocess.run(["ffprobe", "-v", "quiet", "-select_streams", "a:0", "-show_entries",
                              "stream=sample_rate,duration_ts,duration,time_base", "-of", "default=nw=1", path],
                             capture_output=True, text=True, timeout=60).stdout
        d = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
        sr = int(d.get("sample_rate") or 44100)
        dur = float(d["duration"]) if d.get("duration") not in (None, "N/A") else None
        return (int(round(dur * sr)) if dur else 0), sr
    except Exception:
        return 0, 44100


def _set(el, path, value):
    n = el.find(path)
    if n is not None:
        n.set("Value", str(value))
    return n


def build(plan, song_path, title, rel_path=None, track_name=None):
    """the set as bytes (gzipped XML). song_path: the audio file the set uses (absolute); rel_path: its path relative to
    the set's folder when it is inside the project (Live then finds it when the project moves)."""
    root = ET.fromstring(gzip.open(TEMPLATE).read())
    ls = root.find("LiveSet")
    info = plan["info"]
    tmap = plan.get("tempo_map") or [(0.0, plan.get("tempo") or info["bpm"])]

    # tempo: Manual and the automation of the main track
    main = ls.find("MainTrack")
    tempo = main.find("DeviceChain/Mixer/Tempo")
    tempo.find("Manual").set("Value", "%.6f" % tmap[0][1])
    tid = tempo.find("AutomationTarget").get("Id")
    env = None
    for e in main.iter("AutomationEnvelope"):
        if e.find("EnvelopeTarget/PointeeId").get("Value") == tid:
            env = e
    if env is None:
        raise ValueError("the template has no tempo envelope")
    events = env.find("Automation/Events")
    for c in list(events):
        events.remove(c)
    def ev(i, t, v):
        x = ET.SubElement(events, "FloatEvent"); x.set("Id", str(i)); x.set("Time", t); x.set("Value", "%.6f" % v)
    ev(0, "-63072000", tmap[0][1])
    n, prev = 1, tmap[0][1]
    for b, v in tmap[1:]:
        ev(n, "%.9f" % b, prev); ev(n + 1, "%.9f" % b, v)
        n += 2
        prev = v
    tempo_events = n

    # the song's track: the first audio track; the others stay as the template has them
    tr = ls.find("Tracks/AudioTrack")
    nm = tr.find("Name")
    nm.find("UserName").set("Value", track_name or title)
    nm.find("EffectiveName").set("Value", track_name or title)

    w = plan["warp"]
    S, E = float(w["start_marker"]), float(w["end_marker"])
    A = float(info["A"])
    frames, sr = probe(song_path)
    st = os.stat(song_path)
    x = open(CLIP).read()
    clip = ET.fromstring(x)
    clip.set("Time", "%.9f" % A)
    _set(clip, "CurrentStart", "%.9f" % A)
    _set(clip, "CurrentEnd", "%.9f" % (A + E - S))
    _set(clip, "Loop/LoopStart", "%.9f" % S)
    _set(clip, "Loop/LoopEnd", "%.9f" % E)
    _set(clip, "Loop/StartRelative", "0")
    _set(clip, "Loop/LoopOn", "false")
    _set(clip, "Loop/OutMarker", "%.9f" % E)
    _set(clip, "Loop/HiddenLoopStart", "%.9f" % S)
    _set(clip, "Loop/HiddenLoopEnd", "%.9f" % E)
    _set(clip, "Name", plan.get("clip_name") or title)
    _set(clip, "IsWarped", "true")
    _set(clip, "WarpMode", "4")                        # Complex: at 1:1 the song is untouched
    if plan.get("root_note") is not None:
        _set(clip, "ScaleInformation/Root", plan["root_note"])
        _set(clip, "ScaleInformation/Name", SCALES.get(plan.get("scale_name"), 0))
    fr = clip.find("SampleRef/FileRef")
    _set(fr, "RelativePathType", "1" if rel_path else "0")     # 1: relative to the set's folder (Live's own choice for a file outside the project)
    _set(fr, "RelativePath", rel_path or "")
    _set(fr, "Path", song_path)
    _set(fr, "OriginalFileSize", st.st_size)
    _set(fr, "OriginalCrc", "0")
    _set(clip, "SampleRef/LastModDate", int(st.st_mtime))
    _set(clip, "SampleRef/DefaultDuration", frames)
    _set(clip, "SampleRef/DefaultSampleRate", sr)
    wm = clip.find("WarpMarkers")
    for c in list(wm):
        wm.remove(c)
    for i, (b, s) in enumerate(w["markers"]):
        m = ET.SubElement(wm, "WarpMarker"); m.set("Id", str(i)); m.set("SecTime", "%.9f" % s); m.set("BeatTime", "%.9f" % b)
    tr.find("DeviceChain/MainSequencer/Sample/ArrangerAutomation/Events").append(clip)

    # locators, at their exact beats
    locs = ls.find("Locators/Locators")
    for c in list(locs):
        locs.remove(c)
    for i, (t, name) in enumerate(plan.get("cues") or []):
        l = ET.SubElement(locs, "Locator"); l.set("Id", str(i))
        for tag, val in (("LomId", "0"), ("Time", "%.9f" % t), ("Name", name), ("Annotation", ""), ("IsSongStart", "false")):
            ET.SubElement(l, tag).set("Value", val)

    # the set's scale
    if plan.get("root_note") is not None:
        _set(ls, "ScaleInformation/Root", plan["root_note"])
        _set(ls, "ScaleInformation/Name", SCALES.get(plan.get("scale_name"), 0))
        _set(ls, "InKey", "true")

    body = ET.tostring(root, encoding="unicode")
    data = '<?xml version="1.0" encoding="UTF-8"?>\n' + body
    return gzip.compress(data.encode("utf-8")), {"tempo_events": tempo_events, "warp_markers": len(w["markers"]),
                                                  "locators": len(plan.get("cues") or []), "frames": frames, "sample_rate": sr}


def write(plan, song_path, als_path, title, rel_path=None, track_name=None):
    data, facts = build(plan, song_path, title, rel_path, track_name)
    os.makedirs(os.path.dirname(als_path), exist_ok=True)
    tmp = als_path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, als_path)
    return facts
