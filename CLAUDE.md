# Project

Hugo blog (jinying-che.github.io). Content in `content/posts/`.

## Tech Stack
- Hugo static site generator
- Markdown for content
- Custom CSS in `static/style.css`

## Preferences
- LeetCode solutions: use golang (focus on algorithm, not language)
- Explain algorithms step-by-step with ASCII diagrams
- Keep code clean — avoid syntax sugar unless asked
- Use tables for comparisons
- Dry run with concrete examples
- No auto-commit — only commit when asked
- Always show proposed changes in the CLI first and wait for user confirmation before editing post files

## Diagrams

- Draw architecture, data-flow, request-path, and sequence diagrams for posts with the `svg-diagram` skill (`.agents/skills/svg-diagram/SKILL.md`, mirrored in `.claude/skills/` and `.gemini/skills/`). Use its palette and components; do not invent colors or fonts.
- Keep step-by-step algorithm traces as ASCII in code blocks. Use `lark-whiteboard` only for Feishu whiteboards. The `overview` skill uses `svg-diagram` for its diagrams too.
- The generator `diagrams/<key>/<name>/diagram.py` is the source of truth. Render with `scripts/diagram/render.sh`; never hand-edit the generated `diagram.svg`.
- Look at the rendered PNG before embedding it. Passing the layout checker is not enough.
- Embed `/images/<key>_<name>.png`, and commit the generator, SVG, PNG, and `static/images/` copy together.
- Edit the skill only in `.agents/skills/svg-diagram/`, then copy the change to the `.claude` and `.gemini` mirrors. `python3 -m unittest discover -s scripts` fails when a mirror drifts or a committed diagram is stale.
