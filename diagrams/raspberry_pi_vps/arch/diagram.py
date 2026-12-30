"""Request-path diagram for content/posts/raspberry_pi_vps.md.

Render:  scripts/diagram/render.sh diagrams/raspberry_pi_vps/arch --publish
Pattern: layered architecture (see .agents/skills/svg-diagram/references/patterns.md)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts" / "diagram"))
from svgkit import Diagram  # noqa: E402


def build() -> Diagram:
    d = Diagram(
        1400, 470,
        title="Serving chejinying.com from a Raspberry Pi",
        subtitle="DNS points the domain at the home static IP; the router forwards 80/443 to nginx on the Pi",
    )

    # ---- left: the internet ----
    d.panel(40, 110, 460, 270, "Internet")
    dns = d.box(150, 150, 240, 64, "Route 53 DNS", "chejinying.com → 203.0.113.10")
    web = d.box(150, 280, 240, 64, "Browser", "https://chejinying.com")
    cx = web.x + web.w / 2
    d.arrow([(cx, web.y), (cx, dns.y2 + 8)])
    d.text(cx + 12, 256, "1 · resolve", 12, "#8F959E", anchor="start")

    # ---- right: the home network ----
    d.panel(540, 110, 820, 270, "Home network · static IP", tone="blue")
    d.note(600, 150, 700, 100, "Must be true before it works",
           ["router WAN IP = public IP (not CGNAT 100.64.0.0/10)",
            "ISP allows inbound 80/443  ·  Pi keeps a fixed LAN IP"])
    rt = d.box(600, 280, 280, 64, "ASUS router", "WAN 203.0.113.10 · NAT")
    pi = d.box(1000, 280, 300, 64, "nginx on Raspberry Pi", "eth0 · 192.168.50.52 · :80 / :443", accent=True)

    y = web.y + web.h / 2
    d.arrow([(web.x2, y), (rt.x - 8, y)])
    d.text(445, y - 10, "2 · :80 / :443", 12, "#8F959E")
    d.arrow([(rt.x2, y), (pi.x - 8, y)])
    d.text(940, y - 10, "port forward", 12, "#8F959E")

    d.banner(400, "Static IP + **DNS A record** + **port forwarding** = a home Pi serving the public web")
    return d


if __name__ == "__main__":
    build().write()
