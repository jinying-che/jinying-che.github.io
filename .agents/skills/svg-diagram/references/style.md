# House style

The style comes from the first diagrams on the blog (`http_status_phase`, `http_status_gateway`) and is encoded in `scripts/diagram/svgkit.py`. If this file and svgkit ever disagree, svgkit is the source of truth; fix this file.

## Principles

1. **White canvas, calm structure.** Color marks meaning, never decoration. A reader should see zones first, then nodes, then details.
2. **One subject.** Exactly one node gets the blue accent border: the thing the post is about.
3. **Color = meaning, consistently.** A tone means the same thing everywhere in one diagram. Status-like ideas (error, new, needs auth) get tones; plain components stay white with a gray border.
4. **Text is real text.** Always `<text>`, never outlined paths, so it stays searchable and editable.
5. **Orthogonal connectors.** Horizontal and vertical segments only.
6. **The takeaway is written down.** Subtitle or bottom banner states the one sentence the diagram proves.

## Palette

### Neutrals

| Token | Hex | Use |
|---|---|---|
| `INK` | `#1F2329` | Title, node names, body text |
| `SUB` | `#646A73` | Panel and section labels, arrows and arrowheads |
| `MUTED` | `#8F959E` | Subtitle, node detail lines, captions, legends |
| `LINE` | `#DEE0E3` | Default node border |
| `GUIDE` | `#BBBFC4` | Dashed lifelines, dashed notes |
| `ACCENT` | `#3370FF` | The one subject node, the bottom banner |
| `WHITE` | `#FFFFFF` | Canvas, node fill |

### Panels (zones)

| Tone | Fill | Border | Typical meaning |
|---|---|---|---|
| `gray` | `#F7F8FA` | `#DEE0E3` | Default zone, the host, the client |
| `blue` | `#F3F7FE` | `#C9D7F2` | The main system (cluster, origin server) |
| `amber` | `#FFF9EB` | `#F0D9A0` | The edge or boundary (proxy, gateway) |

Use at most three panel tones in one diagram.

### Tones (pills, tags, legend boxes, highlighted borders)

| Tone | Fill | Border | Text | Meaning |
|---|---|---|---|---|
| `neutral` | `#F2F3F5` | `#BBBFC4` | `#646A73` | Inactive, plain, no-op, "no auth" |
| `purple` | `#F1EEFC` | `#B3A6E6` | `#5B45B0` | Informational, protocol-level (1xx) |
| `green` | `#E8F5E8` | `#A3D3A3` | `#2E7D32` | Success, healthy, newly added (2xx) |
| `blue` | `#E8F0FD` | `#A3C0EE` | `#2C5AA0` | Redirect, reference, "look elsewhere" (3xx) |
| `amber` | `#FDF2E0` | `#E9BE72` | `#A15C00` | Caution, needs credentials, client-side problem (4xx) |
| `red` | `#FCE9E8` | `#E8A19D` | `#B3261E` | Failure, error, alert (5xx) |

The HTTP status classes in parentheses are where the tones were first defined; reuse the same meaning in other topics.

## Typography

Font: `Noto Sans SC, sans-serif` on the root `<svg>`. Minimum size 12 (enforced).

| Role | Size | Weight | Color |
|---|---|---|---|
| Title | 22 | bold | `INK`, centered at y=50 |
| Subtitle | 14 | regular | `MUTED`, centered at y=80 |
| Panel label | 14 | bold | `SUB`, at (x+16, y+26) |
| Section label | 13 | bold | `SUB` |
| Box name | 16 | bold | `INK` |
| Card name | 15 | bold | `INK` |
| Detail line | 12 | regular | `MUTED` |
| Pill text | 13 | regular, code in bold | tone text color |
| Tag text | 12 | bold | tone text color |
| Arrow label | 13 (primary) / 12 (secondary) | regular | `INK` / `MUTED` |
| Banner | 14 | regular, keywords bold | `INK` |

Sentence case everywhere except proper names. Separate facts in one line with ` · `.

## Components

| Component | Shape | Notes |
|---|---|---|
| Panel | `rx=8`, stroke 1 | Groups nodes; label top-left |
| Box | `rx=6`, white, stroke `LINE` 1 (accent: `ACCENT` 1.5) | Centered name + detail; pipelines and actors |
| Card | `rx=6`, white, stroke `LINE` 1 | Left-aligned name + detail, optional tag on the right; lists of targets or components |
| Tag | 24px tall, `rx=12`, 80px wide | Status of a card; tone carries the meaning |
| Pill | 34px tall, `rx=17` | Status/result attached to a flow, e.g. `**502** Bad Gateway` |
| Note | white, `GUIDE` dashed `4 3` | Aside that is not part of the flow |
| Legend box | tone fill + border | Bottom row explaining tones |
| Arrow | `SUB` 1.5, arrowhead marker `#arr` | Dashed `5 4` for optional or failure paths |
| Lifeline | `GUIDE` 1, dashed `5 4` | Sequence diagrams |
| Banner | white, `ACCENT` 1.5, 44px tall, full width | The takeaway line at the bottom |

## Do and don't

| Do | Don't |
|---|---|
| One arrow + label for a many-to-one relationship | Eight arrows fanning into one node |
| Put arrow labels fully inside one zone | Center a label on a zone border |
| Shorten detail text before widening nodes | Shrink text below 12px |
| Give new meanings an existing tone + a legend | Invent a hex value |
| Keep a consistent grid (outer margin, zone gap, pitch; see patterns.md) | Nudge elements by eye until they "look fine" |
| Use placeholders like `<node-ip>` for private details | Print real public IPs, hostnames, or tokens |
