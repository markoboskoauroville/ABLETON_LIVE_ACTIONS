// AUDIO: actions on the audio in the set (v19, Marko, 7.11.2026: "create this action which is going to sync ... every
// 20 seconds two tracks. So I don't need to use AI anymore. I can just put audio one on one track, audio two on the
// second track and they are going to be aligned after I press the action ... and finish at the same time", then "it is
// going to synchronize and then it's going to export two waves in the same length").
import Foundation

let AUDIO_ACTIONS = [
    Macro(name: "Sync Track 2 to Track 1", script: "audio_sync.py",
          about: "the same music heard by two recorders: the clip on track 1 is the master, the clip on track 2 is measured against it every 20 s (the rhythm of the sound, then the waveform to the sample), stretched onto track 1's clock (a recorder's dropout becomes a hard cut, never smeared) and exported: two WAVs of exactly the same length in a folder \"<track 1 file> SYNC\" next to it. RUN also puts the synced audio 2 on a new track under the master and switches the old clip off; CHECK only measures and reports"),
    // v42 (Marko, 13.12.2026: "If I put some random song inside, I can then open my Ableton assistant and just click
    // 'analyze in DJ Pro' ... The project is basically like a hand in the glove for that song", then "drive the beats ...
    // beats per minute through time so it fits all the time" and "only djay Pro's sections count")
    Macro(name: "Analyze in djay Pro", script: "djay_fit.py",
          about: "the audio clip you selected in Live (or the selected track's first audio clip) is analysed by djay Pro through djayan (BPM, key, the song's own beats, djay's sections; no mouse, nothing in front). ANALYZE IN DJAY PRO fits this set in ONE undo step: Live's tempo = djay's BPM, the clip warped so every song beat sits on Live's beat (the metronome on the song), the first downbeat on a bar, a locator at every djay section and at the end, Live's scale = djay's key, BPM and key in the clip's name. FLUID TEMPO SET makes the song its own project (\"Ableton Live Project\" beside the song) whose master tempo follows the song beat by beat, and opens it: Live's BPM display moves with the music. CHECK: the analysis and the plan only",
          buttons: [("ANALYZE IN DJAY PRO", []), ("FLUID TEMPO SET", ["--fluid"]), ("CHECK", ["--dry"])]),
    // v42 (Marko, 13.12.2026: "Please transfer all my songs to Ableton Live, different project for each song" ... "Only
    // this folder" ... "In the same folder, tidaldl, Ableton Live goes in that folder")
    Macro(name: "Songs Folder to Live Projects", script: "djay_projects.py",
          about: "every song of ~/Downloads/tidaldl (only read) becomes a Live project in ~/Downloads/tidaldl/Ableton Live Project/<song>: the song warped on its own beats, the master tempo as a tempo map, a locator at every djay section, the key as Live's scale. Each song's analysis is READ from its sidecar <song>.analysis.json (djayan writes it; only djayan drives djay); a song without one waits, a set is written again when its sidecar is newer. The log is _TRANSFER_LOG.md there. CHECK lists the songs only",
          buttons: [("MAKE PROJECTS", []), ("CHECK", ["--dry"])]),
]
