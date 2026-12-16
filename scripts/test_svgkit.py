"""Tests for scripts/diagram/svgkit.py and the svg-diagram skill.

Run with: python3 -m unittest discover -s scripts
"""
import importlib.util
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "diagram"))

import svgkit  # noqa: E402
from svgkit import Diagram  # noqa: E402

SKILL = ".agents/skills/svg-diagram"
MIRRORS = (".claude/skills/svg-diagram", ".gemini/skills/svg-diagram")


def load_generator(rel):
    spec = importlib.util.spec_from_file_location("gen", ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def issues_of(build):
    d = Diagram(1400, 400, "t")
    build(d)
    return d.check()


class GeneratorTests(unittest.TestCase):
    def test_committed_svgs_match_their_generators(self):
        gens = sorted(ROOT.glob("diagrams/*/*/diagram.py"))
        self.assertTrue(gens, "no generators found")
        for gen in gens:
            with self.subTest(generator=str(gen.relative_to(ROOT))):
                d = load_generator(gen.relative_to(ROOT)).build()
                self.assertEqual(d.check(), [])
                committed = gen.with_name("diagram.svg").read_text()
                self.assertEqual(
                    d.to_svg(), committed,
                    "diagram.svg is stale or hand-edited: run scripts/diagram/render.sh on this directory",
                )

    def test_published_png_matches_diagram_png(self):
        for gen in sorted(ROOT.glob("diagrams/*/*/diagram.py")):
            key, name = gen.parent.parent.name, gen.parent.name
            published = ROOT / "static" / "images" / f"{key}_{name}.png"
            if published.exists():
                with self.subTest(png=str(published.relative_to(ROOT))):
                    self.assertEqual(
                        published.read_bytes(), gen.with_name("diagram.png").read_bytes(),
                        "static copy is stale: re-run render.sh with --publish",
                    )

    def test_pattern_skeletons_in_docs_are_clean(self):
        doc = (ROOT / SKILL / "references" / "patterns.md").read_text()
        blocks = re.findall(r"```python\n# pattern: (\w+)\n(.*?)```", doc, re.S)
        self.assertGreaterEqual(len(blocks), 2)
        for name, code in blocks:
            with self.subTest(pattern=name):
                captured = []

                class Capture(Diagram):
                    def write(self, path=None):
                        captured.append(self)

                exec(code, {"Diagram": Capture})
                self.assertEqual(len(captured), 1)
                self.assertEqual(captured[0].check(), [])


class CheckerTests(unittest.TestCase):
    def test_label_crossing_a_panel_border(self):
        # the real first-draft bug: arrow label centred on the host panel's left edge
        def build(d):
            d.panel(40, 110, 740, 150, "Cluster")
            d.panel(820, 110, 540, 150, "Host")
            d.text(876, 176, "metrics, pulled every 30s", 13)
        self.assertTrue(any("crosses border of panel 'Host'" in i for i in issues_of(build)))

    def test_text_overflow_and_tag_collision(self):
        issues = issues_of(lambda d: d.card(60, 160, 200, 54, "kube-controller-manager", "x", tag="token"))
        self.assertTrue(any(i.startswith("text overflows node") for i in issues))
        self.assertTrue(any("crosses border of pill 'token'" in i for i in issues))

    def test_arrow_through_node(self):
        def build(d):
            d.box(500, 200, 120, 40, "blocker")
            d.arrow([(300, 220), (900, 220)])
        self.assertTrue(any("passes through 'blocker'" in i for i in issues_of(build)))

    def test_pill_on_arrow_is_allowed(self):
        def build(d):
            d.arrow([(300, 220), (900, 220)])
            d.pill(500, 203, 200, "**502** Bad Gateway")
        self.assertEqual(issues_of(build), [])

    def test_overlap_and_crowding(self):
        def build(d):
            d.box(100, 150, 200, 50, "a")
            d.box(250, 170, 200, 50, "b")
            d.box(100, 204, 200, 50, "c")
        issues = issues_of(build)
        self.assertTrue(any(i.startswith("overlap:") for i in issues))
        self.assertTrue(any(i.startswith("too close") for i in issues))

    def test_off_canvas_and_off_palette(self):
        def build(d):
            d.box(1300, 150, 200, 50, "edge")
            d.raw('<rect x="1" y="1" width="2" height="2" fill="#E8F3FF"/>')
        issues = issues_of(build)
        self.assertIn("off canvas: node 'edge'", issues)
        self.assertIn("off-palette color #E8F3FF", issues)

    def test_connector_jog_and_diagonal(self):
        def build(d):
            d.arrow([(100, 200), (300, 200), (300, 206), (500, 206)])
            d.arrow([(100, 300), (400, 350)])
        issues = issues_of(build)
        self.assertTrue(any(i.startswith("connector jog of 6px") for i in issues))
        self.assertTrue(any(i.startswith("diagonal connector segment") for i in issues))

    def test_intentional_bend_is_allowed(self):
        self.assertEqual(issues_of(lambda d: d.arrow([(600, 150), (800, 150), (800, 300), (1000, 300)])), [])

    def test_missing_glyph(self):
        issues = issues_of(lambda d: d.text(700, 380, "✗ fails", 13))
        self.assertTrue(any(i.startswith("glyph not in Noto Sans SC ✗") for i in issues))
        self.assertEqual(issues_of(lambda d: d.text(700, 380, "✓ ok → next ×2 ⚠", 13)), [])

    def test_small_font_is_rejected(self):
        with self.assertRaises(ValueError):
            Diagram(400, 200, "t").text(10, 150, "tiny", 10)

    def test_bold_markup_is_escaped(self):
        d = Diagram(800, 200, "t")
        d.text(400, 150, 'up{job="api"} <b> **== 0**')
        svg = d.to_svg()
        self.assertIn('up{job="api"} &lt;b&gt; <tspan font-weight="bold">== 0</tspan>', svg)


class SkillTests(unittest.TestCase):
    def test_skill_copies_are_in_sync(self):
        src = ROOT / SKILL
        files = sorted(p.relative_to(src) for p in src.rglob("*.md"))
        self.assertIn(Path("SKILL.md"), files)
        for mirror in MIRRORS:
            for rel in files:
                with self.subTest(file=f"{mirror}/{rel}"):
                    copy = ROOT / mirror / rel
                    self.assertTrue(copy.exists(), f"missing {copy}")
                    self.assertEqual(
                        copy.read_text(), (src / rel).read_text(),
                        f"out of sync: cp {SKILL}/{rel} {mirror}/{rel}",
                    )

    def test_overview_skill_uses_svg_diagram_in_every_copy(self):
        # the three overview copies once prescribed Draw.io, lark-whiteboard and ASCII
        copies = [ROOT / d / "skills" / "overview" / "SKILL.md" for d in (".agents", ".claude", ".gemini")]
        diagram_rules = []
        for path in copies:
            with self.subTest(copy=str(path.relative_to(ROOT))):
                text = path.read_text()
                self.assertIn("`svg-diagram` skill", text)
                for old in ("drawio", "Draw.io", "whiteboard-cli", "routes/svg.md", "use ASCII diagrams"):
                    self.assertNotIn(old, text)
                markers = ("Draw every diagram", "**What becomes a diagram**", "**Plan it in the outline**",
                           "**Facts**", "**Files**", "**Missing tools**", "Only write diagrams into a Lark")
                diagram_rules.append([l.strip() for l in text.splitlines()
                                      if any(l.strip().startswith(f"- {m}") for m in markers)])
        self.assertEqual(len(diagram_rules[0]), 7)
        self.assertEqual(diagram_rules[0], diagram_rules[1])
        self.assertEqual(diagram_rules[0], diagram_rules[2])

    def test_style_doc_matches_palette(self):
        doc = (ROOT / SKILL / "references" / "style.md").read_text()
        documented = {c.upper() for c in re.findall(r"`(#[0-9A-Fa-f]{6})`", doc)}
        self.assertEqual(documented, svgkit.PALETTE)


if __name__ == "__main__":
    unittest.main()
