---
name: overview
description: Generate a researched Hugo tech overview post for this repository, using the svg-diagram skill for architecture or flow diagrams and including demos only with user approval. Use when the user asks for an overview, introduction, deep dive, study guide, or explainer post about a technology topic such as a protocol, open source project, infrastructure domain, troubleshooting method, hardware component, or system component.
---

# Overview

Generate a concise, technically accurate overview post under `content/posts/` for a user-provided topic.

## Workflow

1. Identify the topic from the user prompt, for example `$overview websocket` or "generate an overview post about Kafka".
2. Classify the topic using the category templates below.
3. Inspect existing posts under `content/posts/` to avoid duplicates and match local style. Read one or two related posts when available.
4. Research the topic before writing when facts may be current, niche, version-specific, or externally sourced. Prefer official documentation, RFCs, standards, project docs, design docs, papers, and source repositories. If web access is unavailable, say so and continue only with local context.
5. Obtain an explicit decision about a hands-on quickstart or code/config demo before including one. If the user has not already requested or rejected one, ask whether the post should include a demo or stay conceptual, then wait for the answer.
6. Present an outline in chat and ask the user to approve it before creating or editing the post.
7. After approval, write the Markdown file and report the path plus a short coverage summary.

Do not write the post before the user approves the outline unless the user explicitly asks to skip outline approval. Do not treat outline approval alone as consent for a demo that was not explicitly offered and accepted.

## Category Templates

### Network Protocol

Use for TCP, WebSocket, HTTP/2, gRPC, QUIC, DNS, TLS, and similar protocols.

Sections:

- Background and Motivation: why it exists, prior limitations, design goals.
- What It Is and How It Works: definition, mental model, core mechanisms.
- Protocol Details: handshake, packet/frame format, state transitions, headers, key mechanisms. Add a diagram when a visual materially improves the explanation.
- Usage and Trade-offs: when to use it, when not to use it, alternatives. Use comparison tables.
- Optional Hands-on Demo: include only after explicit user opt-in; prefer a minimal runnable example in Go or with shell tools such as `curl`, `tcpdump`, `nc`, or protocol-specific CLIs.
- References: RFCs, specs, official docs, authoritative posts.

### Open Source Project

Use for Kafka, Kubernetes, Prometheus, Nginx, Redis, PostgreSQL, VictoriaMetrics, and similar projects.

Sections:

- Background and Motivation: problem solved, what existed before, why it was insufficient.
- What It Is: high-level definition, positioning, value proposition.
- Architecture: architecture diagram, components, data flow.
- Core Concepts: concepts users must understand.
- Key Features and Internals: mechanisms, design choices, trade-offs.
- Optional Getting Started or Demo: include only after explicit user opt-in; use a minimal setup or commands, preferably Docker Compose or shell.
- References: official docs, GitHub repo, design docs, papers.

### Tech Domain or Troubleshooting

Use for network troubleshooting, Linux performance, observability, storage debugging, JVM tuning, and similar domains.

Sections:

- Overview: scope and boundaries.
- Key Concepts: required foundations.
- Methodology or Framework: systematic approach, decision tree, or flowchart.
- Tools and Commands: practical commands and comparison table.
- Common Scenarios: two or three realistic diagnosis walkthroughs.
- Optional Lab or Demo: include runnable troubleshooting exercises only after explicit user opt-in.
- References: official docs, books, cheat sheets, high-quality technical references.

### Hardware or System Component

Use for CPU, GPU, SSD, memory, NIC, kernel scheduler, file system, and similar components.

Sections:

- Background and Motivation: why it matters and where it fits.
- What It Is: definition and system role.
- Architecture and Internals: internal structure, sub-components, diagrams.
- How It Works: step-by-step operation with concrete examples and numbers.
- Key Metrics and Observability: what to monitor and which tools to use.
- References: datasheets, official docs, classic references.

### General

Use this fallback only when no specific template fits.

Sections:

- Background and Motivation
- What It Is
- Core Concepts
- How It Works
- Optional Hands-on Demo, only after explicit user opt-in
- References

## Diagram Workflow

- Draw every diagram with the `svg-diagram` skill. Read its `SKILL.md` first (`.agents/skills/svg-diagram/`, mirrored in `.claude/skills/` and `.gemini/skills/`) and follow its full workflow, including looking at every rendered PNG.
- **What becomes a diagram**: architecture, data flow, request paths, sequences, hierarchies, state machines and timelines. Code, shell commands, YAML, config and pseudo-code stay as fenced code blocks. Step-by-step algorithm traces stay as ASCII.
- **Plan it in the outline**: for each diagram, give the takeaway sentence, the layout pattern (layered architecture, request lanes or phase columns) and the image path.
- **Facts**: draw what the system really does (e.g. components talk to kube-apiserver, not to etcd). Don't copy a simplification that is wrong.
- **Files**: the generator is `diagrams/<post-key>/<name>/diagram.py`, where `<post-key>` is the post filename without `.md`. Render with `scripts/diagram/render.sh diagrams/<post-key>/<name> --publish` and embed with `![<takeaway as alt text>](/images/<post-key>_<name>.png)`.
- **Missing tools**: if `render.sh` reports a missing renderer or font, follow the skill's Setup section or tell the user. Never fall back silently to ASCII art or another diagram tool.
- Only write diagrams into a Lark whiteboard if the user asks for it.

## Demo and Quickstart Gate

- Treat installation walkthroughs, quickstarts, Docker Compose files, runnable code, and runnable configuration examples as demos.
- Include a demo only when the user explicitly opts in. An explicit request in the original prompt counts as opt-in; otherwise ask before presenting the outline.
- If the user opts out, omit setup and runnable demo sections and keep the post focused on concepts, architecture, internals, trade-offs, and operations.
- Allow short non-runnable syntax or data-format fragments when essential to explain the topic, but identify them in the outline.
- When the user opts in, keep the demo minimal, complete, and runnable, and verify it when practical.

## Outline Approval

Before writing the file, send the user an outline containing:

- Detected category.
- Proposed file path under `content/posts/`.
- Proposed title, tags, and description.
- Section outline with one or two bullets per section.
- Planned diagrams (takeaway, pattern, image path), tables, and commands.
- Demo decision: explicitly state whether a quickstart or code/config demo is included or omitted based on the user's choice.
- Key sources or source types to use.

Ask: "Does this outline look good? I can proceed or revise it." Wait for approval or requested changes.

## Writing Rules

- Use Hugo frontmatter with `title`, `date`, `tags`, `description`, and `draft: true`.
- Get the exact date with `date +%Y-%m-%dT%H:%M:%S%z` immediately before writing.
- Place the file under an existing relevant `content/posts/` subdirectory when possible; create a new subdirectory only when clearly warranted.
- Use the `svg-diagram` skill for architecture and flows (see Diagram Workflow).
- Use tables for comparisons, component lists, and trade-offs.
- Prefer concrete examples, numbers, commands, packet fields, or data flow over vague descriptions.
- Specify language identifiers on code blocks, such as `shell`, `go`, `yaml`, or `text`.
- Keep prose scannable: short paragraphs, bullets, code, tables, and diagrams.
- Add quickstart, demo code, and runnable configuration only after explicit user opt-in.
- Add comments in code only where non-obvious.
- Keep references at the end with direct links to the sources used.

## Final Response

After writing, tell the user:

- The created or updated file path.
- The detected category.
- A short summary of the main coverage.
- Whether the user-approved demo decision was followed.
- The generator (`diagram.py`) and published PNG path for each diagram.
- Any verification or source limitations, especially if web access was unavailable.
