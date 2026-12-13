#!/usr/bin/env python3
"""djay_plan: a drifting live grid becomes warp markers and a tempo map that keep every beat within 10 ms (v42)."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "helpers"))
import djay_plan as dp

# a song played live: 400 beats, tempo drifting 88 -> 112 -> 90 BPM with +-8 ms jitter, first downbeat at 0.6 s
beats, t = [], 0.6 - 2 * 60 / 90.0          # two pick-up beats
for i in range(402):
    bpm = 100 + 12 * math.sin(i / 60.0)
    beats.append(round(t + 0.008 * math.sin(i * 1.7), 3))
    t += 60.0 / bpm
doc = {"bpm": {"value": 100.0, "source": "djay"}, "key": {"tonic": "F", "mode": "minor", "name": "F minor", "camelot": "4A"},
       "beatgrid": {"beats": beats, "downbeats": beats[2::4], "beats_per_bar": 4, "fluid": True},
       "djay_sections": [{"name": "Intro", "start": beats[2], "source": "djay"}, {"name": "Drop", "start": beats[66], "source": "djay"}],
       "sections": [{"kind": "main", "label": "A", "start": 9.0}], "duration_s": beats[-1] + 0.5}
a = dp.norm(doc)
fails = 0
def check(ok, what):
    global fails
    print(("ok   " if ok else "FAIL ") + what)
    fails += 0 if ok else 1
plan = dp.make(a, {"kind": "arrangement", "start_time": 8.0, "name": "Song", "file": "x"}, mode="fluid")
P, i0, c = dp.clip_beats(a)
check(i0 == 2, "the first downbeat is beat 2 (two pick-ups)")
check(P % 4 == 0 and dp.sec_to_clip_beat(a, c, 0.0) >= 0, "the first downbeat on a whole bar, the file's start at a clip beat >= 0")
check(plan["info"]["on_bar"] and plan["info"]["first_downbeat_at"] % 4 == 0, "the downbeat lands on a bar of the timeline")
errs = dp.map_errors(a, plan)
check(max(abs(e) for e in errs) <= 0.0105, "tempo map: every beat within 10 ms (max %.2f ms)" % (max(abs(e) for e in errs) * 1000))
mk = sorted(plan["warp"]["markers"])
def file_time(cb):
    for (b0, s0), (b1, s1) in zip(mk, mk[1:]):
        if b0 <= cb <= b1:
            return s0 + (s1 - s0) * (cb - b0) / (b1 - b0)
werr = max(abs(file_time(c[i]) - beats[i]) for i in range(i0, len(beats)))
check(werr <= 0.0105, "warp markers: every song beat within 10 ms of Live's beat (max %.2f ms, %d markers)" % (werr * 1000, len(mk)))
# a straight grid needs two markers and one tempo
st = dict(a, beats=[1.0 + i * 0.5 for i in range(200)], downbeats=[1.0 + i * 2.0 for i in range(50)])
ps = dp.make(st, {"kind": "arrangement", "start_time": 0.0, "name": "S", "file": "x"}, mode="fluid")
check(len(ps["warp"]["markers"]) == 2 and len(ps["tempo_map"]) == 1 and abs(ps["tempo_map"][0][1] - 120) < 1e-6,
      "a straight grid: 2 warp markers, one tempo (120)")
names = [n for _, n in plan["cues"]]
check(names[:2] == ["Intro", "Drop"] and names[-1] == "End", "locators: djay's sections and the end, never ours (%s)" % names)
check(plan["root_note"] == 5 and plan["scale_name"] == "Minor", "scale: F minor")
doc2 = dict(doc); doc2.pop("djay_sections")
p2 = dp.make(dp.norm(doc2), {"kind": "arrangement", "start_time": 0.0, "name": "Song", "file": "x"}, mode="steady")
check([n for _, n in p2["cues"]] == ["End"] and p2["info"]["sections_source"] == "djay sections missing",
      "no djay sections: no section locators, said so")
check(p2["tempo"] == 100.0, "steady: Live's tempo is djay's BPM")
# the set without Live: gzipped XML with the tempo map, the clip's warp markers, the locators and the scale
import gzip, tempfile, wave, xml.etree.ElementTree as ET
import djay_als
d = tempfile.mkdtemp()
w = os.path.join(d, "song.wav")
with wave.open(w, "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(48000); f.writeframes(b"\0\0" * 4800)
facts = djay_als.write(plan, w, os.path.join(d, "Song.als"), "Song", rel_path="song.wav")
r = ET.fromstring(gzip.open(os.path.join(d, "Song.als")).read())
tid = r.find("LiveSet/MainTrack/DeviceChain/Mixer/Tempo/AutomationTarget").get("Id")
ev = [e for e in r.iter("AutomationEnvelope") if e.find("EnvelopeTarget/PointeeId").get("Value") == tid][0].findall("Automation/Events/FloatEvent")
check(len(ev) == 1 + 2 * (len(plan["tempo_map"]) - 1), "the set: %d tempo events for %d map points" % (len(ev), len(plan["tempo_map"])))
clip = r.find("LiveSet/Tracks/AudioTrack/DeviceChain/MainSequencer/Sample/ArrangerAutomation/Events/AudioClip")
check(clip is not None and len(clip.findall("WarpMarkers/WarpMarker")) == len(plan["warp"]["markers"]), "the set: the clip with every warp marker")
check([l.find("Name").get("Value") for l in r.findall("LiveSet/Locators/Locators/Locator")] == names, "the set: the locators")
check(r.find("LiveSet/ScaleInformation/Root").get("Value") == "5" and r.find("LiveSet/ScaleInformation/Name").get("Value") == "1", "the set: F minor")
sys.exit(1 if fails else 0)
