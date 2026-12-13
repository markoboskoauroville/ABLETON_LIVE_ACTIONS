"""djay_grid.py: which beat grid fits the song better, djayan's fluid one or a straight grid at djay's BPM (v42, 13.12.2026).

djayan's fluid beats follow a live player beat by beat; on a programmed track (house, disco edits) the beat tracker's own
wobble (tens of ms, sometimes a lost beat) would make Live's tempo jump for nothing. So both grids are laid on the song's
onsets (where new sound starts): a straight grid at djay's BPM (refined to 0.005 BPM, best phase) and the fluid grid. The
straight one is taken when it catches at least 90 % of the fluid grid's onset score (75 % when the fluid beats do not
average djay's BPM: the tracker lost beats); the song then plays at ONE tempo, and the
fluid grid stays for songs that really move. The bars: djay's section starts (on djay's own downbeats) vote for the bar
phase; without them djayan's downbeats do.
"""
import numpy as np

SR, HOP = 22050, 256


def onsets(path):
    import warnings
    warnings.filterwarnings("ignore")
    import librosa
    y, _ = librosa.load(path, sr=SR, mono=True)
    env = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP)
    return env / (env.mean() + 1e-9), len(y) / SR


def score(env, beats):
    """mean onset strength at the beats (the best of the frame and its two neighbours)"""
    f = np.round(np.asarray(beats) * SR / HOP).astype(int)
    f = f[(f >= 1) & (f < len(env) - 1)]
    if len(f) == 0:
        return 0.0
    return float(np.maximum(np.maximum(env[f - 1], env[f]), env[f + 1]).mean())


def straight(env, dur, bpm):
    """the best straight grid near bpm: (score, bpm, phase)"""
    best = (0.0, bpm, 0.0)
    fr = np.arange(len(env))
    for b in np.arange(bpm * 0.995, bpm * 1.005, 0.005):
        p = 60.0 / b
        for ph in np.arange(0.0, p, 0.004):
            t = np.arange(ph, dur, p)
            s = score(env, t)
            if s > best[0]:
                best = (s, float(b), float(ph))
    return best


def choose(path, a, margin=0.90):
    """a copy of the normalised analysis `a` with the chosen grid; a['grid'] says which and why"""
    B = a["beats"]
    if not a.get("bpm") or len(B) < 16:
        return dict(a, grid={"chosen": "fluid", "why": "no djay BPM"})
    env, dur = onsets(path)
    s_fluid = score(env, B)
    s_str, bpm, ph = straight(env, dur, a["bpm"])
    mean = 60.0 * (len(B) - 1) / (B[-1] - B[0])
    suspect = abs(mean - a["bpm"]) / a["bpm"] > 0.03          # the tracker lost or added beats
    info = {"fluid_score": round(s_fluid, 3), "straight_score": round(s_str, 3), "straight_bpm": round(bpm, 3),
            "fluid_mean_bpm": round(mean, 2), "fluid_suspect": suspect}
    # the fluid tracker is drawn to onsets by its own making, so the straight grid wins at 90 % of its score
    # (75 % when the fluid beats do not even average djay's BPM)
    if s_str < s_fluid * (0.75 if suspect else margin):
        return dict(a, grid=dict(info, chosen="fluid", why="the song's beats move: the fluid grid fits the onsets better"))
    p = 60.0 / bpm
    beats = list(np.arange(ph, dur - 0.05, p))
    # bar phase: djay's section starts vote, else djayan's downbeats
    anchors = [float(s.get("start", 0)) for s in a.get("sections") or [] if str(s.get("name", "")).lower() != "trim"]
    src = "djay sections"
    if not anchors:
        anchors, src = a.get("downbeats") or [], "djayan downbeats"
    votes = [0, 0, 0, 0]
    for t in anchors:
        k = int(round((t - ph) / p))
        if abs(ph + k * p - t) < 0.12:
            votes[k % 4] += 1
    bar = int(np.argmax(votes)) if any(votes) else 0
    downs = beats[bar::4]
    out = dict(a, beats=[round(x, 4) for x in beats], downbeats=[round(x, 4) for x in downs],
               grid_source="straight at %.3f BPM (djay %.2f refined on the onsets)" % (bpm, a["bpm"]),
               grid=dict(info, chosen="straight", bar_phase_from=src,
                         why="a programmed beat: one tempo fits the onsets as well as the fluid grid"))
    return out
