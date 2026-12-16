"""svgkit: house-style SVG diagrams for jinying-che.github.io.

Standard library only. A generator script builds a Diagram from the
components below, then calls write(). write() runs a layout checker and
refuses to save a diagram with errors, so every committed SVG has passed:

  - text fits inside its card / box / pill / banner
  - no free text crosses a panel or node border
  - nodes do not overlap, and nothing leaves the canvas
  - arrows do not pass through nodes, stay orthogonal, and have no small jogs
  - every character exists in Noto Sans SC
  - only palette colors and font sizes >= 12 are used

The checker estimates text width, so it catches gross mistakes only.
Always look at the rendered PNG as well (see the svg-diagram skill).
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from html import escape
from pathlib import Path

FONT = "Noto Sans SC, sans-serif"

# ---- palette -----------------------------------------------------------------
INK = "#1F2329"      # titles, node names, body text
SUB = "#646A73"      # panel / section labels, arrows
MUTED = "#8F959E"    # subtitles, details, captions
LINE = "#DEE0E3"     # default node border
GUIDE = "#BBBFC4"    # lifelines, dashed notes
ACCENT = "#3370FF"   # the one component the diagram is about, summary banner
WHITE = "#FFFFFF"

# zone backgrounds: (fill, border)
PANELS = {
    "gray": ("#F7F8FA", "#DEE0E3"),
    "blue": ("#F3F7FE", "#C9D7F2"),
    "amber": ("#FFF9EB", "#F0D9A0"),
}

# semantic tones for pills, tags and legend boxes: (fill, border, text)
TONES = {
    "neutral": ("#F2F3F5", "#BBBFC4", "#646A73"),  # inactive, no-op, plain
    "purple": ("#F1EEFC", "#B3A6E6", "#5B45B0"),   # informational, protocol-level
    "green": ("#E8F5E8", "#A3D3A3", "#2E7D32"),    # success, healthy, new
    "blue": ("#E8F0FD", "#A3C0EE", "#2C5AA0"),     # redirect, reference, info
    "amber": ("#FDF2E0", "#E9BE72", "#A15C00"),    # caution, client-side, auth
    "red": ("#FCE9E8", "#E8A19D", "#B3261E"),      # failure, error, alert
}

PALETTE = {INK, SUB, MUTED, LINE, GUIDE, ACCENT, WHITE}
PALETTE |= {c for pair in PANELS.values() for c in pair}
PALETTE |= {c for tone in TONES.values() for c in tone}

MIN_FONT = 12
MAX_JOG = 20         # a connector segment this short (but > 0) is a misalignment

# Glyphs verified missing from Noto Sans SC / Noto Sans CJK SC. They render in a
# fallback font and look out of place. Write a word ("fails", "no") or use ✓ × ⚠.
MISSING_GLYPHS = set("✗✘✔❌✅")
MIN_GAP = 8          # between sibling nodes
TEXT_PAD = 6         # text must stay this far inside its container


# ---- text measurement ----------------------------------------------------------
def _char_em(c: str) -> float:
    if ord(c) >= 0x2E80:
        return 1.0                     # CJK and full-width
    if c == " ":
        return 0.26
    if c in "ilj.,:;'|!`":
        return 0.27
    if c in "frt()[]{}/\\-\"":
        return 0.38
    if c in "mwMW@%":
        return 0.86
    if c.isupper():
        return 0.66
    if c.isdigit():
        return 0.57
    return 0.56


def text_width(s: str, size: float, bold: bool = False) -> float:
    """Approximate rendered width in px for Noto Sans SC."""
    w = sum(_char_em(c) for c in plain(s)) * size
    return w * 1.05 if bold else w


_BOLD = re.compile(r"\*\*(.+?)\*\*")


def plain(s: str) -> str:
    return _BOLD.sub(r"\1", s)


def rich(s: str) -> str:
    """Escape text and turn **bold** spans into tspans."""
    out, last = [], 0
    for m in _BOLD.finditer(s):
        out.append(escape(s[last:m.start()], quote=False))
        out.append(f'<tspan font-weight="bold">{escape(m.group(1), quote=False)}</tspan>')
        last = m.end()
    out.append(escape(s[last:], quote=False))
    return "".join(out)


def fmt(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else f"{v:.1f}"


# ---- geometry ------------------------------------------------------------------
@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float
    kind: str        # panel | node | pill | banner
    name: str

    @property
    def x2(self) -> float:
        return self.x + self.w

    @property
    def y2(self) -> float:
        return self.y + self.h

    def contains(self, o: "Rect | Box") -> bool:
        return self.x <= o.x and self.y <= o.y and o.x2 <= self.x2 and o.y2 <= self.y2

    def intersects(self, o: "Rect | Box") -> bool:
        return self.x < o.x2 and o.x < self.x2 and self.y < o.y2 and o.y < self.y2

    def strictly_inside(self, px: float, py: float) -> bool:
        return self.x + 1 < px < self.x2 - 1 and self.y + 1 < py < self.y2 - 1


@dataclass
class Box:
    x: float
    y: float
    x2: float
    y2: float


@dataclass
class Text:
    box: Box
    s: str
    container: Rect | None


# ---- diagram ---------------------------------------------------------------------
class Diagram:
    def __init__(self, width: int, height: int, title: str, subtitle: str = ""):
        self.w, self.h = width, height
        self.parts: list[str] = []
        self.rects: list[Rect] = []
        self.texts: list[Text] = []
        self.arrows: list[list[tuple[float, float]]] = []
        self.parts.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="{WHITE}"/>')
        self.text(width / 2, 50, title, 22, INK, bold=True)
        if subtitle:
            self.text(width / 2, 80, subtitle, 14, MUTED)

    # -- primitives --
    def text(self, x, y, s, size=13, color=INK, bold=False, anchor="middle", container=None):
        """Free text. Supports **bold** spans. y is the baseline."""
        weight = ' font-weight="bold"' if bold else ""
        self.parts.append(
            f'<text x="{fmt(x)}" y="{fmt(y)}" text-anchor="{anchor}" font-size="{size}"'
            f'{weight} fill="{color}">{rich(s)}</text>'
        )
        tw = text_width(s, size, bold)
        x0 = {"start": x, "middle": x - tw / 2, "end": x - tw}[anchor]
        self.texts.append(Text(Box(x0, y - 0.8 * size, x0 + tw, y + 0.25 * size), plain(s), container))
        self._size(size)

    def _rect(self, r: Rect, fill, stroke, width=1.0, rx=6, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<rect x="{fmt(r.x)}" y="{fmt(r.y)}" width="{fmt(r.w)}" height="{fmt(r.h)}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{fmt(width)}"{d}/>'
        )
        self.rects.append(r)
        return r

    def _size(self, size):
        if size < MIN_FONT:
            raise ValueError(f"font-size {size} < {MIN_FONT}")

    # -- zones --
    def panel(self, x, y, w, h, label="", tone="gray"):
        """Tinted zone that groups nodes. Label sits top-left."""
        fill, stroke = PANELS[tone]
        r = self._rect(Rect(x, y, w, h, "panel", label or "panel"), fill, stroke, 1, rx=8)
        if label:
            self.text(x + 16, y + 26, label, 14, SUB, bold=True, anchor="start", container=r)
        return r

    def section(self, x, y, label):
        """Small bold heading inside a panel, e.g. 'Control plane · static pods'."""
        self.text(x, y, label, 13, SUB, bold=True, anchor="start")

    # -- nodes --
    def box(self, x, y, w, h, name, detail="", accent=False, tone=None):
        """Centered node: bold name over a muted detail line.
        accent=True marks the one component the diagram is about."""
        stroke, sw = (ACCENT, 1.5) if accent else ((TONES[tone][1], 1.5) if tone else (LINE, 1))
        r = self._rect(Rect(x, y, w, h, "node", name), WHITE, stroke, sw)
        cx = x + w / 2
        if detail:
            self.text(cx, y + h / 2 - 4, name, 16, INK, bold=True, container=r)
            self.text(cx, y + h / 2 + 15, detail, 12, MUTED, container=r)
        else:
            self.text(cx, y + h / 2 + 6, name, 16, INK, bold=True, container=r)
        return r

    def card(self, x, y, w, h, name, detail="", tag=None, tag_tone="neutral", accent=False, tone=None):
        """Left-aligned node with an optional status tag on the right."""
        stroke, sw = (ACCENT, 1.5) if accent else ((TONES[tone][1], 1.5) if tone else (LINE, 1))
        r = self._rect(Rect(x, y, w, h, "node", name), WHITE, stroke, sw)
        name_y = y + h / 2 - 4 if detail else y + h / 2 + 5
        self.text(x + 16, name_y, name, 15, INK, bold=True, anchor="start", container=r)
        if detail:
            self.text(x + 16, y + h / 2 + 15, detail, 12, MUTED, anchor="start", container=r)
        if tag:
            tw = 80
            self.tag(x + w - 16 - tw, y + (h - 24) / 2, tw, tag, tag_tone, parent=r)
        return r

    def tag(self, x, y, w, label, tone="neutral", parent=None):
        """Small 24px pill, usually inside a card."""
        fill, stroke, color = TONES[tone]
        r = self._rect(Rect(x, y, w, 24, "pill", label), fill, stroke, 1, rx=12)
        self.text(x + w / 2, y + 16, label, 12, color, bold=True, container=r)
        return r

    def pill(self, x, y, w, label, tone="red"):
        """34px status pill, e.g. '**502** Bad Gateway'. Put the code in **bold**."""
        fill, stroke, color = TONES[tone]
        r = self._rect(Rect(x, y, w, 34, "pill", plain(label)), fill, stroke, 1, rx=17)
        self.text(x + w / 2, y + 22, label, 13, color, container=r)
        return r

    def note(self, x, y, w, h, title, lines=()):
        """Dashed side note for caveats or counts that are not part of the flow."""
        r = self._rect(Rect(x, y, w, h, "node", title), WHITE, GUIDE, 1, rx=6, dash="4 3")
        self.text(x + w / 2, y + 28, title, 13, INK, bold=True, container=r)
        for i, line in enumerate(lines):
            self.text(x + w / 2, y + 52 + i * 22, line, 13, SUB, container=r)
        return r

    def legend(self, x, y, w, h, title, detail, tone):
        """Colored key box, used as a row at the bottom to explain tones."""
        fill, stroke, color = TONES[tone]
        r = self._rect(Rect(x, y, w, h, "node", title), fill, stroke, 1, rx=6)
        self.text(x + w / 2, y + h / 2 - 3, title, 14, color, bold=True, container=r)
        self.text(x + w / 2, y + h / 2 + 16, detail, 13, SUB, container=r)
        return r

    def banner(self, y, label, x=40, w=None, h=44):
        """Blue-bordered takeaway line at the bottom. Supports **bold**."""
        w = w if w is not None else self.w - 2 * x
        r = self._rect(Rect(x, y, w, h, "banner", "banner"), WHITE, ACCENT, 1.5)
        self.text(x + w / 2, y + 28, label, 14, INK, container=r)
        return r

    # -- connectors --
    def arrow(self, points, dashed=False):
        """Orthogonal polyline with an arrowhead at the last point."""
        d = ' stroke-dasharray="5 4"' if dashed else ""
        pts = " ".join(f"{fmt(a)},{fmt(b)}" for a, b in points)
        self.parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{SUB}" stroke-width="1.5"{d} marker-end="url(#arr)"/>'
        )
        self.arrows.append([(float(a), float(b)) for a, b in points])

    def line(self, points, dashed=True):
        """Plain guide line without arrowhead, e.g. a sequence lifeline."""
        d = ' stroke-dasharray="5 4"' if dashed else ""
        pts = " ".join(f"{fmt(a)},{fmt(b)}" for a, b in points)
        self.parts.append(f'<polyline points="{pts}" fill="none" stroke="{GUIDE}" stroke-width="1"{d}/>')

    def raw(self, fragment: str):
        """Escape hatch for a custom shape. Still palette-checked; not layout-checked."""
        self.parts.append(fragment)

    # -- output --
    def to_svg(self) -> str:
        head = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" font-family="{FONT}">',
            "<!-- generated by scripts/diagram/svgkit.py: edit diagram.py, not this file -->",
            '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            f'markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{SUB}"/></marker></defs>',
        ]
        return "\n".join(head + self.parts + ["</svg>"]) + "\n"

    def check(self) -> list[str]:
        issues: list[str] = []
        canvas = Rect(0, 0, self.w, self.h, "canvas", "canvas")

        for r in self.rects:
            if not canvas.contains(r):
                issues.append(f"off canvas: {r.kind} '{r.name}'")
        for t in self.texts:
            if not canvas.contains(t.box):
                issues.append(f"off canvas: text '{t.s}'")

        for t in self.texts:
            c = t.container
            if c:
                over = max(c.x + TEXT_PAD - t.box.x, t.box.x2 - (c.x2 - TEXT_PAD))
                if over > 0:
                    issues.append(f"text overflows {c.kind} '{c.name}' by ~{over:.0f}px: '{t.s}'")
            for r in self.rects:
                if r is c:
                    continue        # rects inside c (e.g. a card's tag) are still checked
                if r.intersects(t.box) and not r.contains(t.box):
                    issues.append(f"text crosses border of {r.kind} '{r.name}': '{t.s}'")

        solid = [r for r in self.rects if r.kind != "panel"]
        for i, a in enumerate(self.rects):
            for b in self.rects[i + 1:]:
                if a.contains(b) or b.contains(a):
                    continue
                if a.intersects(b):
                    issues.append(f"overlap: {a.kind} '{a.name}' and {b.kind} '{b.name}'")
                elif a in solid and b in solid:
                    gap = max(b.x - a.x2, a.x - b.x2, b.y - a.y2, a.y - b.y2)
                    if gap < MIN_GAP:
                        issues.append(f"too close ({gap:.0f}px < {MIN_GAP}px): '{a.name}' and '{b.name}'")

        # pills are allowed on an arrow: they are its label (see the gateway diagram)
        blocking = [r for r in solid if r.kind != "pill"]
        for pts in self.arrows:
            hit = set()
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                steps = max(1, int(max(abs(x2 - x1), abs(y2 - y1)) // 2))
                for k in range(steps + 1):
                    px, py = x1 + (x2 - x1) * k / steps, y1 + (y2 - y1) * k / steps
                    for r in blocking:
                        if r.strictly_inside(px, py):
                            hit.add(r.name)
            for name in sorted(hit):
                issues.append(f"arrow {pts[0]}->{pts[-1]} passes through '{name}'")

        for pts in self.arrows:
            segs = list(zip(pts, pts[1:]))
            for (x1, y1), (x2, y2) in segs:
                if x1 != x2 and y1 != y2:
                    issues.append(f"diagonal connector segment ({x1:g},{y1:g})->({x2:g},{y2:g}): use right angles")
            for (x1, y1), (x2, y2) in segs[1:-1] if len(segs) > 2 else []:
                length = abs(x2 - x1) + abs(y2 - y1)
                if 0 < length <= MAX_JOG:
                    issues.append(f"connector jog of {length:g}px at ({x1:g},{y1:g}): align the two ends so the line is straight")

        for t in self.texts:
            bad = sorted({c for c in t.s if c in MISSING_GLYPHS or ord(c) >= 0x1F000})
            if bad:
                issues.append(f"glyph not in Noto Sans SC {' '.join(bad)} in '{t.s}'")

        for color in sorted(set(re.findall(r"#[0-9A-Fa-f]{6}", "".join(self.parts)))):
            if color.upper() not in PALETTE:
                issues.append(f"off-palette color {color}")
        return issues

    def write(self, path: str | Path | None = None) -> Path:
        """Check, then write diagram.svg next to the calling generator (or to path).
        Exits non-zero on layout errors unless --force is passed."""
        if path is None:
            path = Path(sys.argv[0]).resolve().with_name("diagram.svg")
        path = Path(path)
        issues = self.check()
        for i in issues:
            print(f"  ✗ {i}", file=sys.stderr)
        if issues and "--force" not in sys.argv:
            print(f"{len(issues)} layout issue(s); not writing {path} (use --force to override)", file=sys.stderr)
            sys.exit(1)
        path.write_text(self.to_svg())
        print(f"wrote {path} ({self.w}x{self.h}, {len(self.rects)} shapes, checks {'FORCED' if issues else 'passed'})")
        return path
