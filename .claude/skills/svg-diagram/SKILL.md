---
name: svg-diagram
description: Create architecture, data-flow, request-path, and sequence diagrams for this Hugo blog as house-style SVG rendered to PNG. Use when a post needs a system or component diagram, when the user asks for an SVG, diagram, or architecture picture, or when replacing an ASCII architecture sketch with an image. Not for Feishu whiteboards (use lark-whiteboard) or step-by-step algorithm traces (keep those as ASCII).
---

# SVG Diagram

Every diagram on the blog is a **Python generator → SVG → 2× PNG**. The generator uses `scripts/diagram/svgkit.py`, which provides the house-style components and refuses to write a diagram whose layout is broken.

```
diagrams/<key>/<name>/diagram.py   ──►  diagram.svg  ──►  diagram.png  ──►  static/images/<key>_<name>.png  ──►  ![alt](/images/<key>_<name>.png)
  source of truth (edit this)          generated         2x render          copy Hugo serves                    embed in the post
```

- `<key>`: short post identifier, usually the post filename without `.md` (`k8s_monitoring`).
- `<name>`: what the diagram shows, one lowercase word or snake_case (`arch`, `gateway`, `phase`).

Reference diagrams to match: `static/images/k8s_monitoring_arch.png` (built with svgkit, generator in `diagrams/k8s_monitoring/arch/diagram.py`), `static/images/http_status_phase.png` and `static/images/http_status_gateway.png` (hand-written SVG, same style, predate svgkit).

## When to use / not to use

| Use this skill | Use something else |
|---|---|
| System architecture, components, data flow | Feishu whiteboard content → `lark-whiteboard` |
| Request path through proxies / services, sequence | Algorithm step-by-step traces → ASCII in a code block (repo preference) |
| Phase or lane diagrams (who acts at each stage) | Charts of numbers over time → a chart, not a diagram |
| Replacing an ASCII architecture sketch in a post | Code, shell commands, YAML, config → fenced code blocks |

## Setup (once per machine)

| | macOS | Debian / Raspberry Pi OS |
|---|---|---|
| Renderer | `brew install librsvg` | `sudo apt install librsvg2-bin` |
| Font | `brew install --cask font-noto-sans-sc` | `sudo apt install fonts-noto-cjk`, then alias it (below) |

Debian names the font "Noto Sans CJK SC", but the SVGs ask for "Noto Sans SC". Without an alias, fontconfig silently falls back to DejaVu Sans and every text width changes. Add to `~/.config/fontconfig/fonts.conf`:

```xml
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <alias binding="same"><family>Noto Sans SC</family><prefer><family>Noto Sans CJK SC</family></prefer></alias>
</fontconfig>
```

Then `fc-cache -f`. `render.sh` refuses to render if the font is missing, so a wrong font never reaches a PNG.

## Workflow

1. **Decide the message.** One diagram, one takeaway. Write it as a sentence first; it becomes the subtitle or the bottom banner. If you cannot state it, the diagram is not ready to draw. Draw what the system really does (components talk to kube-apiserver, not to etcd); never copy a simplification that is wrong.
2. **Pick a pattern** from [references/patterns.md](references/patterns.md): layered architecture, request lanes, or phase columns. Sketch the zones, nodes, and arrows as a list before writing code.
3. **Write the generator** at `diagrams/<key>/<name>/diagram.py`. Copy the header (path setup and `build()` / `write()`) from `diagrams/k8s_monitoring/arch/diagram.py`. Use only svgkit components and the palette in [references/style.md](references/style.md).
4. **Render**: `scripts/diagram/render.sh diagrams/<key>/<name>`. This runs the generator, which runs the layout checker, then renders the PNG. Fix every reported issue in the generator; do not use `--force` to silence one.
5. **Look at the PNG** with an image viewer or your image-reading tool and walk the review checklist below. The checker estimates text width; only the picture proves the layout. Fix and re-render until it is clean.
6. **Show the PNG to the user** before embedding it in a post, unless they said to go ahead. Diagrams are part of the post, and posts follow the repo rule of showing changes first.
7. **Publish**: `scripts/diagram/render.sh diagrams/<key>/<name> --publish` copies the PNG to `static/images/<key>_<name>.png`. Embed it with `![<alt text describing the takeaway>](/images/<key>_<name>.png)`.
8. **Commit together**: `diagram.py`, `diagram.svg`, `diagram.png`, and `static/images/<key>_<name>.png`. Never hand-edit `diagram.svg`; it is regenerated.

## svgkit at a glance

```python
d = Diagram(1400, 650, title="…", subtitle="…")       # white canvas, title + subtitle
d.panel(x, y, w, h, "Zone label", tone="blue")       # tinted zone: gray | blue | amber
d.section(x, y, "Sub-group label")                   # bold heading inside a panel
d.card(x, y, w, h, "name", "detail", tag="token", tag_tone="amber")   # left-aligned node + tag
d.box(x, y, w, h, "name", "detail", accent=True)     # centered node; accent = the subject
d.pill(x, y, w, "**502** Bad Gateway", tone="red")   # 34px status pill, **bold** code
d.note(x, y, w, h, "title", ["line", "line"])        # dashed side note
d.legend(x, y, w, h, "4xx Client Error", "fix the request", tone="amber")
d.arrow([(x1, y1), (x2, y1), (x2, y2)])              # orthogonal, arrowhead at the end
d.line([(x, y1), (x, y2)])                           # dashed guide / lifeline
d.text(x, y, "label", 13, anchor="middle")           # free text, **bold** supported
d.banner(y, "takeaway with **bold** keywords")       # blue-bordered bottom line
d.write()                                            # check + write diagram.svg
```

`y` for text is the baseline. Every node method returns its `Rect` (`.x .y .w .h .x2 .y2`), so arrows can be computed from nodes instead of hard-coded.

## Review checklist (on the PNG)

- [ ] The takeaway is readable in five seconds: title, subtitle, and banner say the same thing.
- [ ] Exactly one `accent=True` node: the component the post is about.
- [ ] No text touches or crosses a border, arrow, or other text. Labels sit fully inside one zone.
- [ ] Arrows are orthogonal, straight where the nodes line up, point in the data-flow direction, and never pass behind a node.
- [ ] Tone colors mean one thing each within the diagram, and a legend explains tags if their meaning is not obvious.
- [ ] Panels line up: equal margins, shared top and bottom edges, consistent gaps (see the spacing grid in patterns.md).
- [ ] Nothing is cramped or empty: no zone more than about a third empty, no node closer than 8px to another.
- [ ] No private data: placeholders for public IPs, hostnames, tokens, or emails.

## Common problems

| Symptom | Fix |
|---|---|
| `text crosses border of panel` on an arrow label | Labels between zones belong inside one zone. Widen the gap or move the zone edge so the label fits entirely on one side. |
| `text overflows node` | Shorten the detail line first, then widen the node. Do not shrink the font below 12. |
| `arrow … passes through` | Route around the node with an extra corner, or reorder nodes so the flow is straight. |
| Many arrows converging on one node | Draw one arrow for the whole relationship and label it ("metrics, pulled every 30s"). |
| PNG text looks different from the references | The font fell back. Check `fc-match "Noto Sans SC"`; see Setup. |
| `off-palette color` | Use a tone from style.md. Need a new meaning? Reuse a tone and say it in a legend. |
| `connector jog of Npx` | Two connected nodes are 1–20px out of line. Make their centres exactly equal on that axis so the arrow is one straight segment. Bigger bends are fine when intended. |
| `diagonal connector segment` | Add a corner point so every segment is horizontal or vertical. |
| `glyph not in Noto Sans SC` | The symbol (e.g. ✗, ✔, emoji) would render in a fallback font. Write a word, or use ✓ × ⚠ → which the font has. |

## References

- [references/style.md](references/style.md): palette, typography, component specs, and the rules behind them.
- [references/patterns.md](references/patterns.md): the three layouts with coordinates, spacing grid, and code skeletons.
