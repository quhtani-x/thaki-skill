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
    assert {"script.py", "neon.html", "editorial.html", "console.html", "build_board.py", "scenes_3b1b.py"} <= names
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


def _fake_work(tmp_path):
    w = tmp_path / "w"
    cli.main(["new", str(w), "--style", "all"])
    mod = narrate.load_script(w / "script.py")
    T, scenes = 0.6, []
    for sc in mod.SCENES:
        cues = {n: T + .3 + .5 * i for i, n in enumerate(sc["cues"])}
        dur = .5 * len(cues) + 2
        words = [[x, T + .1 * k, T + .1 * k + .08] for k, x in enumerate(sc["narration"].split())]
        scenes.append(dict(id=sc["id"], title=sc["title"], start=T, dur=dur, words=words, cues=cues))
        T += dur
    (w / "timeline.json").write_text(json.dumps(dict(title=mod.TITLE, subtitle=mod.SUBTITLE, total=T, scenes=scenes)))
    (w / "narration.m4a").write_bytes(b"\0" * 64)
    return w


def test_page_is_one_self_contained_file(tmp_path):
    w = _fake_work(tmp_path)
    cli.main(["page", str(w), "--styles", "neon,editorial,console,whiteboard"])
    html = (w / "page.html").read_text()
    data = html[html.index("window.DATA="):html.index("</script></body>")]
    assert "</script>" not in data                       # embedded documents are escaped
    assert html.count("data:audio/mp4;base64,") == 1      # narration embedded once
    assert '"s10"' in data and "Key idea" in html and "Play all" in html


def test_silent_narration_and_markers(tmp_path):
    w = tmp_path / "w"
    cli.main(["new", str(w), "--style", "whiteboard"])
    cli.main(["narrate", str(w), "--silent"])
    tl = json.loads((w / "timeline.json").read_text())
    assert tl["silent"] and tl["total"] > 60 and all(s["cues"] for s in tl["scenes"])
    src = (w / "build_board.py").read_text()       # splice markers must appear exactly once
    assert src.count("# ---- s01") == 1 and src.count("# ---- write the job dir") == 1


def test_custom_style_blocks_assets_and_index(tmp_path):
    w = _fake_work(tmp_path)
    cli.main(["new", str(w), "--style", "mystyle"])
    assert 'themed("dark"' in (w / "mystyle.html").read_text()            # starter template
    (w / "blocks").mkdir(); (w / "blocks" / "x.js").write_text("B.x = (c, t, o) => {};")
    (w / "assets").mkdir(); (w / "assets" / "dot.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    from thaki_vid.compose import compose
    doc = compose(w, "mystyle")
    assert "B.x = " in doc and "B.kvCache" in doc and '"dot": "data:image/png' in doc and "#D0F94A" in doc
    try:
        cli.main(["build", str(w), "--html-only", "--styles", "mystyle,neon"])
    except SystemExit as e:
        assert e.code in (0, None)
    assert "Mystyle" in (w / "index.html").read_text()


def test_theme_override(tmp_path):
    w = tmp_path / "w"; w.mkdir()
    (w / "theme.json").write_text('{"dark": {"primary": "#FF00AA"}}')
    from thaki_vid import theme
    th = theme.load(w)
    assert th["dark"]["primary"] == "#FF00AA" and th["light"]["primary"] == "#00795A"


# The built-in library is LLM-inference only (TOPICS.md). Adding a block means adding it here,
# deliberately; anything general-purpose belongs in a project's own <work>/blocks/.
INFERENCE_BLOCKS = {"tokens", "layers", "softmax", "matrix", "matmul", "kvCache", "gpu", "memoryBudget", "roofline",
                    "batching", "bars", "tradeoff", "quantize", "speculative", "prefixCache", "parallel", "modality",
                    "autoscale", "rollout", "servingMetric", "requestTimeline"}


def test_builtin_blocks_are_inference_only():
    import re as _re
    src = (PKG / "styles" / "blocks.js").read_text()
    assert set(_re.findall(r"^B\.(\w+) = ", src, _re.M)) == INFERENCE_BLOCKS


def test_gallery_lists_every_block(tmp_path):
    from thaki_vid.gallery import DEMOS, build_gallery
    src = (PKG / "styles" / "blocks.js").read_text()
    import re as _re
    names = set(_re.findall(r"^B\.(\w+) = ", src, _re.M))
    assert names == {d[0] for d in DEMOS}
    assert "B.tokens" in build_gallery(tmp_path / "g.html").read_text()
