"""Offline checks: no network, no browser, no ElevenLabs."""
import json
import subprocess
import sys
from pathlib import Path

from thaki_vid import STYLES, cli, narrate
from thaki_vid.elevenlabs import words_from_alignment

PKG = Path(cli.__file__).parent


def test_alignment_to_words():
    chars = list("hi  there")
    t = [i * .1 for i in range(len(chars))]
    got = words_from_alignment(chars, t, [x + .05 for x in t])
    assert [w for w, *_ in got] == ["hi", "there"]
    assert [round(x, 6) for _, *se in got for x in se] == [0.0, .15, .4, .85]


def test_template_script_checks():
    mod = narrate.load_script(PKG / "templates" / "script.py")
    assert narrate.check(mod) > 1000


def test_bad_cue_is_refused(tmp_path):
    p = tmp_path / "s.py"
    p.write_text('TITLE="t"\nSUBTITLE="s"\nSCENES=[dict(id="s01",title="x",narration="hello world",cues=dict(a="goodbye"))]\n')
    try:
        narrate.check(narrate.load_script(p))
        raise AssertionError("should refuse")
    except SystemExit as e:
        assert "goodbye" in str(e)


def test_new_creates_every_template(tmp_path):
    cli.main(["new", str(tmp_path / "w"), "--style", "all"])
    names = {p.name for p in (tmp_path / "w").iterdir()}
    assert {"script.py", "lib.js", "neon.html", "editorial.html", "console.html", "build_board.py", "scenes_3b1b.py"} <= names
    assert len(STYLES) == 5


def test_whiteboard_builder_writes_a_job(tmp_path):
    w = tmp_path / "w"
    cli.main(["new", str(w), "--style", "whiteboard"])
    # a fake timeline with every cue the template uses, spaced 0.5 s apart
    mod = narrate.load_script(w / "script.py")
    T, scenes = 0.6, []
    for sc in mod.SCENES:
        cues = {n: T + .3 + .5 * i for i, n in enumerate(sc["cues"])}
        dur = .5 * len(cues) + 2
        scenes.append(dict(id=sc["id"], title=sc["title"], start=T, dur=dur, words=[], cues=cues))
        T += dur
    (w / "timeline.json").write_text(json.dumps(dict(title=mod.TITLE, subtitle=mod.SUBTITLE, total=T, scenes=scenes)))
    (w / "narration.m4a").write_bytes(b"")
    subprocess.run([sys.executable, str(w / "build_board.py"), str(w)], check=True)
    plan = json.loads((w / "wb_job" / "scene_plan.timed.json").read_text())
    clock = json.loads((w / "wb_job" / "scene_clock.json").read_text())["durations"]
    assert len(plan["scenes"]) >= 10 and abs(sum(clock.values()) - T) < .01
