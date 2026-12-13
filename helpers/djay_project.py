"""djay_project.py: one Ableton Live project for one song, from djay Pro's analysis (Ableton Live Assistant v42, 13.12.2026).

Marko, 13.12.2026: "Create for each song ... one Ableton Live project with the sections in Ableton Live and all other data in
Ableton Live. You're going to read from djay Pro and transfer that data to Ableton." Then: "In the same folder, tidaldl,
Ableton Live goes in that folder."

    <song folder root>/Ableton Live Project/<Song>/<Song>.als              the set (djay_als.py): tempo map, the warped
                                                                           song, locators from djay's sections, the scale
    <song folder root>/Ableton Live Project/<Song>/<Song>.analysis.json    djayan's analysis (the sidecar format)

The song is REFERENCED where it lies (no copy: djay watches that folder and would list a copy as a second song); the
song files are never written. djayan runs with --no-sidecar so nothing is written next to the song either. Opening a set
makes Live itself write "<song>.asd" next to the song unless Live's Preferences > Library > "Create Analysis Files" is off.

    python3 djay_projects.py [--folder DIR] [--out DIR] [--limit N] [--only a,b] [--force]   (the batch, with its log)
"""
import json
import os
import re
import subprocess
import time

import djay_als
import djay_grid
import djay_plan as dp

DJAYAN = os.path.expanduser("~/.local/bin/djayan")
SONGS = os.path.expanduser("~/Downloads/tidaldl")
HOME = os.path.join(SONGS, "Ableton Live Project")
AUDIO = (".m4a", ".mp3", ".wav", ".aif", ".aiff", ".flac", ".ogg")


def song_title(path):
    """the file's name without the playlist number ("10. Bill Withers - Lovely Day" -> "Bill Withers - Lovely Day")"""
    t = os.path.splitext(os.path.basename(path))[0]
    t = re.sub(r"^\s*\d{1,3}\s*[.\-_)]\s*", "", t)
    return re.sub(r'[/:\\"<>|?*]', "-", t).strip() or "Song"


def wait_djay_free(most=1800):
    """djay's Deck 1 serves one reader at a time: wait while another program reads djay's sections"""
    end = time.time() + most
    while time.time() < end:
        r = subprocess.run(["pgrep", "-f", "djayan.cli analyze.*--djay-sections"], capture_output=True, text=True)
        if not r.stdout.strip():
            return
        time.sleep(5)


def analyse(song, store, djay_sections=True, send=False, timeout=3600, again=False):
    """the analysis: the song's own sidecar when it has one, else the stored one, else djayan (nothing written by the song)"""
    for p in (song + ".analysis.json", store):
        if os.path.exists(p) and not (again and p == store):
            doc = json.load(open(p))
            if doc.get("djay_sections") or not djay_sections or p == store:
                return doc, p
    wait_djay_free()
    cmd = [DJAYAN, "analyze", song, "--json", "--no-sidecar", "--force"]     # --force: djayan's cache has no djay sections + (["--djay-sections", "--send"] if djay_sections else (["--send"] if send else []))
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0 or not p.stdout.strip():
        raise RuntimeError("djayan: " + ((p.stderr or "").strip().splitlines() or ["failed"])[-1])
    doc = json.loads(p.stdout.strip().splitlines()[-1])
    json.dump(doc, open(store, "w"))
    return doc, store


def make(song, home=HOME, send=False, log=print, force=False, djay_sections=True, again=False):
    """the project of one song; returns what it holds (for the log)"""
    song = os.path.abspath(song)
    title = song_title(song)
    folder = os.path.join(home, title)
    mark = os.path.join(folder, ".source")
    if os.path.exists(mark) and open(mark).read().strip() != song:
        folder = os.path.join(home, title + " (%s)" % os.path.basename(os.path.dirname(song))[:40])
        mark = os.path.join(folder, ".source")
    als = os.path.join(folder, title + ".als")
    if os.path.exists(als) and not force:
        return {"song": song, "set": als, "skipped": "already there"}
    os.makedirs(folder, exist_ok=True)
    open(mark, "w").write(song + "\n")
    t0 = time.time()
    doc, sc = analyse(song, os.path.join(folder, title + ".analysis.json"), djay_sections=djay_sections, send=send, again=again)
    a = djay_grid.choose(song, dp.norm(doc))
    plan = dp.make(a, {"kind": "arrangement", "start_time": 0.0, "name": title, "file": song, "warping": False},
                   mode="fluid")
    info = plan["info"]
    bpm = ("%.1f" % info["bpm"]).rstrip("0").rstrip(".")
    facts = djay_als.write(plan, song, als, title, rel_path=os.path.relpath(song, folder),
                           track_name="%s | %s BPM | %s" % (title, bpm, info["key"]))
    errs = dp.map_errors(a, plan)
    e = [abs(x) for x in errs]
    v = [b for _, b in plan["tempo_map"]]
    return {"song": song, "set": als, "sidecar": sc, "title": title, "bpm": info["bpm"], "bpm_source": info["bpm_source"],
            "key": info["key"], "beats": info["beats"], "bars": info["bars"], "sections": info["sections"],
            "sections_source": info["sections_source"], "locators": [[round(t, 3), n] for t, n in plan["cues"]],
            "tempo_points": len(plan["tempo_map"]), "tempo_events": facts["tempo_events"],
            "tempo_range": [round(min(v), 2), round(max(v), 2)], "warp_markers": facts["warp_markers"],
            "map_error_ms": {"max": round(max(e) * 1000, 3), "mean": round(sum(e) / len(e) * 1000, 3)},
            "fluid": a["fluid"], "grid_source": a["grid_source"], "grid": a.get("grid"), "seconds": round(time.time() - t0, 1), "plan": plan,
            "analysis": a}
