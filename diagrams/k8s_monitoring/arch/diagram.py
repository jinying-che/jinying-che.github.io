"""Architecture diagram for content/posts/k8s/k8s_monitoring.md.

Render:  scripts/diagram/render.sh diagrams/k8s_monitoring/arch --publish
Pattern: layered architecture (see .agents/skills/svg-diagram/references/patterns.md)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts" / "diagram"))
from svgkit import Diagram  # noqa: E402


def build() -> Diagram:
    d = Diagram(
        1400, 650,
        title="Monitoring Kubernetes from the Host",
        subtitle="vmagent runs outside the cluster, so it keeps scraping and alerting even when the control plane is down",
    )

    # ---- left: the cluster, grouped by where each target lives ----
    d.panel(40, 110, 720, 450, "Kubernetes cluster · kubeadm", tone="blue")
    c1, c2, w, h = 60, 410, 330, 54

    d.section(c1, 170, "Control plane · static pods")
    d.card(c1, 180, w, h, "kube-apiserver", ":6443 · HTTPS", tag="token", tag_tone="amber")
    d.card(c2, 180, w, h, "etcd", "127.0.0.1:2381 · HTTP", tag="no auth")
    d.card(c1, 244, w, h, "kube-controller-manager", "127.0.0.1:10257 · HTTPS", tag="token", tag_tone="amber")
    d.card(c2, 244, w, h, "kube-scheduler", "127.0.0.1:10259 · HTTPS", tag="token", tag_tone="amber")

    d.section(c1, 334, "Node agents")
    d.card(c1, 344, w, h, "kubelet + cAdvisor", ":10250 · node + container usage", tag="token", tag_tone="amber")
    d.card(c2, 344, w, h, "kube-proxy", "127.0.0.1:10249 · HTTP", tag="no auth")

    d.section(c1, 434, "Pods · scraped by pod IP over cni0")
    d.card(c1, 444, w, h, "CoreDNS", ":9153 · found by scrape annotation", tag="no auth")
    d.card(c2, 444, w, h, "kube-state-metrics", ":8080 · pod, node, restart state",
           tag="new", tag_tone="green", tone="green")

    d.text(c1, 536, "token = read-only ServiceAccount token   ·   no auth = plain HTTP on localhost or pod IP"
                    "   ·   new = deployed by this SOP", 12, "#8F959E", anchor="start")

    # ---- right: the host pipeline, top to bottom in data-flow order ----
    d.panel(800, 110, 560, 450, "Host · systemd, outside the cluster")
    bx, bw, cx = 1000, 220, 1110
    ys = [160, 242, 324, 406, 488]
    d.box(bx, ys[0], bw, 52, "vmagent", ":8429 · scrapes all targets", accent=True)
    d.box(bx, ys[1], bw, 52, "vminsert", ":8480")
    d.box(bx, ys[2], bw, 52, "vmstorage", ":8482 · 1-month retention")
    d.box(bx, ys[3], bw, 52, "vmselect", ":8481 · PromQL / MetricsQL")
    d.box(bx, ys[4], bw, 52, "Grafana", ":3000 · dashboards + alerting")
    for y0, label in zip(ys, ["remote write", "store", "query", "read"]):
        d.arrow([(cx, y0 + 52), (cx, y0 + 80)])
        d.text(cx + 12, y0 + 71, label, 12, "#8F959E", anchor="start")

    # one arrow for the whole scrape relationship instead of eight
    d.arrow([(760, 186), (992, 186)])
    d.text(898, 176, "metrics, pulled every 30s", 13)
    d.text(898, 206, "read-only ServiceAccount token", 12, "#8F959E")

    d.arrow([(1220, 514), (1252, 514)])
    d.pill(1256, 497, 94, "**alert** → you", tone="red")

    d.banner(580, "Control plane down → in-cluster agents go down with it   ·   host vmagent keeps running"
                  "   →   **up{job=\"apiserver\"} == 0** fires the alert")
    return d


if __name__ == "__main__":
    build().write()
