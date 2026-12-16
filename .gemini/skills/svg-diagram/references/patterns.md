# Layout patterns

Three layouts cover almost every post. Pick the one whose question matches yours, copy its skeleton into `diagrams/<key>/<name>/diagram.py` (below the standard header), and adapt it.

| Pattern | Answers | Reference |
|---|---|---|
| Layered architecture | What runs where, and how does data flow between parts? | `diagrams/k8s_monitoring/arch/diagram.py` |
| Request lanes | What happens between actors, message by message? | `static/images/http_status_gateway.png` |
| Phase columns | At which stage does each outcome happen? | `static/images/http_status_phase.png` |

Standard header for every generator:

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts" / "diagram"))
from svgkit import Diagram  # noqa: E402
```

## Spacing grid

Measured from the published diagrams. Keep to these numbers rather than nudging by eye.

| Measure | Value |
|---|---|
| Canvas width | 1300–1550 (1400 default). Height: whatever the content needs, no empty bands |
| Title / subtitle baselines | y = 50 / 80; first zone starts at y = 110 |
| Outer margin | 30–40 |
| Gap between zones | 10 when zones are adjacent stages; 40 when an arrow and its label cross between them |
| Panel label | (x + 16, y + 26); first content 40–70 below the panel top |
| Gap between sibling nodes | ≥ 8 (enforced); 20 between card columns; 50 for an arrow between boxes |
| Row pitch | 64 for 54px cards, 44 for 34px pills, 80 for sequence message rows, 82 for 52px pipeline boxes |
| Banner | 20 below the last zone, 44 tall, full width; canvas ends about 26 below it |

## 1. Layered architecture

Zones side by side, each a panel. Inside: cards in a 2-column grid grouped by section labels, or a vertical pipeline of boxes. Use **one** arrow for a many-to-one relationship and label it. A legend line explains tags. The banner states the takeaway.

```
┌ panel (blue) ───────────────────────┐    ┌ panel (gray) ──────────┐
│ Section label                       │    │                        │
│ [card + tag]  [card + tag]          │───►│   [box ACCENT]         │
│ [card + tag]  [card + tag]          │    │        ▼               │
│ Section label                       │    │   [box]                │
│ [card + tag]  [card + tag]          │    │        ▼               │
│ legend line (12px, muted)           │    │   [box] ─► (pill)      │
└─────────────────────────────────────┘    └────────────────────────┘
[ banner: the takeaway ─────────────────────────────────────────────]
```

Canvas 1400×650. Left zone 40..760, right zone 800..1360 (40px gap, because the scrape arrow and its two labels sit inside the right zone). Cards 330×54 in columns at x = 60 and 410. Pipeline boxes 220×52, 82px pitch, with a 12px muted label beside each connecting arrow.

Full source: `diagrams/k8s_monitoring/arch/diagram.py`.

## 2. Request lanes

Actors as boxes across the top, dashed lifelines down from them, one row per message. Put the result (status, error) in a pill **on** the returning arrow; pills are allowed to sit on arrows. Put the cause as text above the outgoing arrow.

```
   [Client]            [nginx ACCENT]            [Upstream]
      ┊                      ┊                        ┊
      ◄────( 502 pill )──────┊──── cause text ───────►┊
      ◄────( 504 pill )──────┊──── cause text ───────►┊
[ banner: one phrase per pill ─────────────────────────────]
```

Actor boxes 220×64; lifelines start at the box bottom; arrows stop 8px short of a lifeline; pills 230×34 centered between two lifelines.

```python
# pattern: lanes
d = Diagram(1400, 600, "Where Gateway Errors Come From",
            "Behind a reverse proxy, the same 5xx can mean very different failures")
d.panel(40, 110, 1320, 400)
xs = [220, 700, 1180]                                  # actor centers
for cx, (name, detail) in zip(xs, [("Client", "browser / curl"),
                                    ("nginx", "reverse proxy"),
                                    ("Upstream", "app server")]):
    d.box(cx - 110, 130, 220, 64, name, detail, accent=(name == "nginx"))
    d.line([(cx, 194), (cx, 490)])                     # lifeline
rows = [("refused / reset / invalid response", "**502** Bad Gateway"),
        ("no reply within proxy_read_timeout", "**504** Gateway Timeout"),
        ("app bug: upstream returns 500", "**500** passed through")]
for i, (cause, result) in enumerate(rows):
    y = 250 + i * 80                                   # 80px row pitch
    d.arrow([(708, y), (1172, y)])                     # proxy -> upstream
    d.text(940, y - 10, cause)
    d.arrow([(692, y), (228, y)])                      # proxy -> client
    d.pill(345, y - 17, 230, result, tone="red")       # pill sits on the arrow
d.banner(530, "**502** answered badly   ·   **504** did not answer in time   ·   **500** the app itself failed")
d.write()
```

## 3. Phase columns

Tinted zones for where the work happens (client, edge, origin), a row of stage boxes joined by short arrows, and under each stage a stack of pills for the outcomes decided there. A bottom row of legend boxes explains the tones. A dashed note holds facts that belong to no stage.

```
┌ Client ┐┌ Edge (amber) ┐┌ Origin (blue) ─────────────────────┐
│ [box] ─┼┼► [box ACCENT]─┼┼► [box] ──► [box] ──► [box]         │
│ ┌note┐ ││   (pill)      ││   (pill)    (pill)    (pill)       │
│ └────┘ ││               ││             (pill)    (pill)       │
└────────┘└───────────────┘└────────────────────────────────────┘
[legend green]       [legend amber]       [legend red]
```

Stage boxes 200×70 on a 250px column pitch with 50px arrows between them. Pills 180×34 on a 44px pitch, inset 10px from their box. Zones 10px apart.

```python
# pattern: phase
d = Diagram(1300, 476, "HTTP Status Code by Request Phase",
            "The first digit tells who must act")
d.panel(30, 110, 240, 270, "Client")
d.panel(280, 110, 240, 270, "Edge", tone="amber")
d.panel(530, 110, 740, 270, "Origin Server", tone="blue")
stages = [("Client", "browser / curl"), ("Proxy / Gateway", "nginx / LB"),
          ("Parse Request", "method, headers"), ("Auth", "who are you?"),
          ("Handler", "business logic")]
for i, (name, detail) in enumerate(stages):
    x = 50 + i * 250                                   # 250px column pitch
    d.box(x, 150, 200, 70, name, detail, accent=(i == 1))
    if i:
        d.arrow([(x - 50, 185), (x, 185)])
pills = {1: [("**502** Bad Gateway", "red")],
         2: [("**400** Bad Request", "amber")],
         3: [("**401** Unauthorized", "amber"), ("**403** Forbidden", "amber")],
         4: [("**200** OK", "green"), ("**500** Internal Error", "red")]}
for i, items in pills.items():
    for j, (label, tone) in enumerate(items):
        d.pill(60 + i * 250, 250 + j * 44, 180, label, tone)   # 44px pill pitch
d.note(60, 250, 180, 100, "per request", ["0..n interim 1xx", "exactly 1 final"])
for i, (t, sub, tone) in enumerate([("2xx Success", "done", "green"),
                                    ("4xx Client Error", "fix the request", "amber"),
                                    ("5xx Server Error", "server side failed", "red")]):
    d.legend(30 + i * 420, 400, 400, 56, t, sub, tone)        # bottom legend row
d.write()
```
