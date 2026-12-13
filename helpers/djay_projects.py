#!/usr/bin/env python3
"""djay_projects.py: one Ableton Live project per song of a folder (Ableton Live Assistant v42, Marko 13.12.2026:
"Please transfer all my songs to Ableton Live, different project for each song" ... "Only this folder": ~/Downloads/tidaldl).

    python3 djay_projects.py [--folder ~/Downloads/tidaldl] [--out "~/Downloads/tidaldl/Ableton Live Project"] [--limit N]
                             [--only "name part,name part"] [--force] [--reanalyse] [--dry]

The songs are only read (referenced by the sets, never copied: djay watches the folder). Each song: its sidecar
<song>.analysis.json (written by djayan, which alone drives djay; never run from here) read, the set written by djay_als.py (no Live
needed); the projects live in "<folder>/Ableton Live Project", the one thing written inside the folder. The log is
<out>/_TRANSFER_LOG.md (a row per song) and <out>/_transfer.json (everything, per song). The last line is the verdict.
"""
import json
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import djay_project as pj      # noqa: E402

ARGS = sys.argv[1:]


def opt(name, default=None):
    if name in ARGS:
        i = ARGS.index(name)
        if i + 1 < len(ARGS):
            return ARGS[i + 1]
    return default


def main():
    folder = os.path.expanduser(opt("--folder", pj.SONGS))
    out = os.path.expanduser(opt("--out", pj.HOME))
    limit = int(opt("--limit", "0") or 0)
    only = [s.strip().lower() for s in (opt("--only") or "").split(",") if s.strip()]
    force = "--force" in ARGS                      # write the set again (the stored analysis is used)
    again = "--reanalyse" in ARGS                  # ask djayan (and djay) again, then write the set
    songs = []
    for d, ds, fs in os.walk(folder):
        ds[:] = [x for x in ds if x != "Ableton Live Project" and not x.startswith(".")]   # never our own projects
        for f in sorted(fs):
            if f.lower().endswith(pj.AUDIO) and not f.startswith("."):
                songs.append(os.path.join(d, f))
    songs.sort()
    # the same song in two playlists (same name, same size) gets one project
    seen, uniq, same = {}, [], []
    for x in songs:
        k = (pj.song_title(x).lower(), os.path.getsize(x))
        if k in seen:
            same.append((x, seen[k]))
        else:
            seen[k] = x; uniq.append(x)
    songs = uniq
    if only:
        songs = [s for s in songs if any(o in os.path.relpath(s, folder).lower() for o in only)]
    if limit:
        songs = songs[:limit]
    if "--dry" in ARGS:
        done = sum(1 for x in songs if os.path.exists(os.path.join(out, pj.song_title(x), pj.song_title(x) + ".als")))
        for x in songs:
            print("  " + os.path.relpath(x, folder), flush=True)
        print("DONE (CHECK): %d songs, %d have a project already in %s" % (len(songs), done, out), flush=True)
        return
    os.makedirs(out, exist_ok=True)
    state_p = os.path.join(out, "_transfer.json")
    state = json.load(open(state_p)) if os.path.exists(state_p) else {}
    log_p = os.path.join(out, "_TRANSFER_LOG.md")
    if not os.path.exists(log_p):
        open(log_p, "w").write(
            "# Transfer log: djay Pro → Ableton Live projects\n\n"
            "Made by Ableton Live Assistant (helpers/djay_projects.py). Source folder (read only): %s\n\n"
            "Each project: the song warped on its own beats (fluid grid), the master tempo as automation (the tempo map), "
            "a locator at every djay section and at the end, the key as Live's scale. Sections come only from djay Pro; "
            "a song without them says 'djay sections missing'.\n\n"
            "| Date | Song | BPM (source) | Key | Beats | Tempo points (range) | Sections (source) | Map error max/mean ms | Seconds | Note |\n"
            "|---|---|---|---|---|---|---|---|---|---|\n" % folder)
    print("songs: %d in %s (%d more are the same song in another playlist)" % (len(songs), folder, len(same)), flush=True)
    made = failed = skipped = waiting = 0
    for n, s in enumerate(songs, 1):
        print("[%d/%d] %s" % (n, len(songs), os.path.relpath(s, folder)), flush=True)
        try:
            r = pj.make(s, home=out, force=force or again, again=again)
        except LookupError as e:
            waiting += 1
            print("  … %s" % e, flush=True)
            continue
        except Exception as e:
            failed += 1
            msg = "%s: %s" % (type(e).__name__, e)
            print("  ✗ " + msg, flush=True)
            state[s] = {"error": msg, "trace": traceback.format_exc()[-2000:], "at": time.strftime("%d.%m.%Y %H:%M")}
            with open(log_p, "a") as f:
                f.write("| %s | %s | | | | | | | | ✗ %s |\n" % (time.strftime("%d.%m.%Y %H:%M"), os.path.basename(s), msg.replace("|", "/")))
            json.dump(state, open(state_p, "w"), indent=1)
            continue
        if r.get("skipped"):
            skipped += 1
            print("  = " + r["skipped"], flush=True)
            continue
        made += 1
        r.pop("plan", None); r.pop("analysis", None)
        r["at"] = time.strftime("%d.%m.%Y %H:%M")
        state[s] = r
        json.dump(state, open(state_p, "w"), indent=1)
        print("  ✓ %s BPM [%s], %s, %d beats, %d tempo points %.1f–%.1f, %d sections [%s], map error max %.2f ms → %s" % (
            ("%.1f" % r["bpm"]), r["bpm_source"], r["key"], r["beats"], r["tempo_points"], r["tempo_range"][0],
            r["tempo_range"][1], r["sections"], r["sections_source"], r["map_error_ms"]["max"], r["set"]), flush=True)
        with open(log_p, "a") as f:
            f.write("| %s | %s | %.1f (%s) | %s | %d | %d (%.1f–%.1f) | %d (%s) | %.2f / %.2f | %.0f | |\n" % (
                r["at"], r["title"].replace("|", "/"), r["bpm"], r["bpm_source"], r["key"], r["beats"], r["tempo_points"],
                r["tempo_range"][0], r["tempo_range"][1], r["sections"], r["sections_source"], r["map_error_ms"]["max"],
                r["map_error_ms"]["mean"], r["seconds"]))
    print("DONE: %d projects made, %d already there, %d waiting for their sidecar, %d failed → %s" % (made, skipped, waiting, failed, out), flush=True)


if __name__ == "__main__":
    main()
