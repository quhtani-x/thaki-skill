"""Voice a script once and write the shared timeline every style renders against.

One ElevenLabs request per scene, cached in <work>/tts by a hash of the text, so a
rerun with unchanged text costs nothing. Writes:
  narration.m4a   every scene's clip padded to its scene length, in order
  timeline.json   {title, subtitle, total, scenes:[{id,title,start,dur,words,cues}]} (absolute times)
A cue phrase missing from the alignment stops the build (no silent even pacing).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import elevenlabs

LEAD, PAD, TAIL = 0.6, 0.75, 2.0      # silence before the first scene, between scenes, after the last


def norm(w: str) -> str:
    return re.sub(r"[^\w']", "", w.lower())


def probe(path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True, check=True).stdout)


def load_script(path: Path):
    spec = importlib.util.spec_from_file_location("thaki_vid_script", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in ("TITLE", "SUBTITLE", "SCENES"):
        if not hasattr(mod, name):
            raise SystemExit(f"{path}: missing {name} (see the script template)")
    return mod


def _phrase_at(tokens, phrase):
    want = [norm(w) for w in phrase.split() if norm(w)]
    return next((i for i in range(len(tokens) - len(want) + 1) if tokens[i:i + len(want)] == want), None)


def find(words, phrase, sid):
    i = _phrase_at([norm(w[0]) for w in words], phrase)
    if i is None:
        raise SystemExit(f"{sid}: cue {phrase!r} is not in the spoken alignment. "
                         "Cue phrases must be copied verbatim from that scene's narration.")
    return words[i][1]


def check(script) -> int:
    """Static checks before spending: unique ids, every cue in its narration. Returns characters."""
    seen = set()
    for sc in script.SCENES:
        if sc["id"] in seen:
            raise SystemExit(f"duplicate scene id {sc['id']}")
        seen.add(sc["id"])
        tokens = [norm(w) for w in sc["narration"].split()]
        for n, ph in sc["cues"].items():
            if _phrase_at(tokens, ph) is None:
                raise SystemExit(f"{sc['id']}.{n}: cue {ph!r} is not in the narration text")
    return sum(len(s["narration"]) for s in script.SCENES)


def silent_voice(sc) -> tuple[list, float]:
    """Estimated word timings at ~2.6 words/s (longer pauses after punctuation), no audio.
    For drafting and previewing a new topic's visuals before paying for the voice."""
    t, words = 0.15, []
    for w in sc["narration"].split():
        d = 0.16 + 0.045 * len(re.sub(r"\W", "", w))
        words.append([w, round(t, 3), round(t + d, 3)])
        t += d + (0.32 if w[-1] in ".!?" else 0.14 if w[-1] in ",;:" else 0.05)
    return words, round(t + 0.2, 3)


def run(work: Path, script_path: Path, dry_run: bool = False, silent: bool = False) -> dict:
    script = load_script(script_path)
    chars = check(script)
    print(f"{len(script.SCENES)} scenes, {chars} characters to voice (cached scenes are free)", file=sys.stderr)
    if dry_run:
        return {}
    if silent:
        return _assemble(work, script, [(None, *silent_voice(sc)) for sc in script.SCENES], silent=True)
    elevenlabs.prefer_ipv4()
    model = elevenlabs.settings()[2]
    cache = work / "tts"
    cache.mkdir(parents=True, exist_ok=True)
    scenes = script.SCENES

    def voice(i):
        sc = scenes[i]
        prev = scenes[i - 1]["narration"] if i else None
        nxt = scenes[i + 1]["narration"] if i + 1 < len(scenes) else None
        key = hashlib.sha256(f"{model}|{prev}|{sc['narration']}|{nxt}".encode()).hexdigest()[:16]
        mp3, wj = cache / f"{key}.mp3", cache / f"{key}.json"
        if not mp3.exists():
            audio, words, _ = elevenlabs.synthesize(sc["narration"], prev, nxt)
            mp3.write_bytes(audio)
            wj.write_text(json.dumps(words))
            print(f"  voiced {sc['id']}: {len(sc['narration'])} chars", file=sys.stderr)
        return mp3, json.loads(wj.read_text()), probe(mp3)

    with ThreadPoolExecutor(4) as pool:
        voiced = list(pool.map(voice, range(len(scenes))))
    return _assemble(work, script, voiced)


def _assemble(work: Path, script, voiced, silent: bool = False) -> dict:
    scenes = script.SCENES
    T, rows, clips = LEAD, [], []
    for k, (sc, (mp3, words, dur)) in enumerate(zip(scenes, voiced)):
        d = round(dur + (TAIL if k == len(scenes) - 1 else PAD), 3)
        rows.append(dict(id=sc["id"], title=sc["title"], start=round(T, 3), dur=d, speech_end=round(T + dur, 3),
                         words=[[w, round(T + s, 3), round(T + e, 3)] for w, s, e in words],
                         cues={n: round(T + find(words, p, sc["id"]), 3) for n, p in sc["cues"].items()}))
        clips.append((mp3, d))
        T += d
    total = round(T, 3)

    m4a = work / "narration.m4a"
    if silent:      # a silent track of the estimated length, so renders and pages work unchanged
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{total:.3f}",
                        "-c:a", "aac", "-b:a", "64k", str(m4a)], check=True)
        tl = dict(title=script.TITLE, subtitle=script.SUBTITLE, total=total, scenes=rows, silent=True)
        (work / "timeline.json").write_text(json.dumps(tl, indent=1))
        print(f"SILENT preview track {total / 60:.2f} min (estimated timings, no voice) -> {work}", file=sys.stderr)
        return tl
    inputs = sum((["-i", str(f)] for f, _ in clips), [])
    graph = f"anullsrc=r=44100:cl=mono,atrim=0:{LEAD}[lead];"
    graph += "".join(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,apad=whole_dur={d}[a{i}];" for i, (_, d) in enumerate(clips))
    graph += "[lead]" + "".join(f"[a{i}]" for i in range(len(clips))) + f"concat=n={len(clips) + 1}:v=0:a=1[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[out]",
                    "-c:a", "aac", "-b:a", "192k", str(m4a)], check=True)
    tl = dict(title=script.TITLE, subtitle=script.SUBTITLE, total=total, scenes=rows)
    (work / "timeline.json").write_text(json.dumps(tl, indent=1))
    print(f"track {total / 60:.2f} min -> {work}", file=sys.stderr)
    return tl
