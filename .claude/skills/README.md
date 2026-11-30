# Claude skills

These skills are copied from the official Frappe skills repository:

- Source: https://github.com/frappe/skills
- Commit: `d213dce39942c969293e9fe7feb96ab33cbba25c` (2026-11-13)
- License: the upstream repository has no LICENSE file at this commit. The files
  stay the work of their Frappe authors. Replace this copy with the upstream
  license if they add one.

| Skill | Use |
| ----- | --- |
| `frappe-app-dev` | Run and change Frappe apps: whitelist rules, permission hooks, semgrep scan, tests |
| `frappe-code-review` | Review checklist for Frappe/ERPNext code |
| `code-style` | General code style rules |
| `technical-writing` | Docs, commits and PR text in Simplified Technical English |
| `ui-design` | General UI/UX rules |
| `fix-issue` | Fix a reported bug. Run `/fix-issue <issue>` |

Local changes: a marked "Vellox note" at the top of `frappe-app-dev` (this
project uses `bench`, not Pilot) and `ui-design` (no Tweak panel in shipped
Desk UI). Everything else is unchanged.

Not copied: `deep-app-audit`, `ship-it`, `review-ui-states`, `guard-review`,
`draft-security-advisory`, `resolve-backport-conflicts`. They are large, run
scripts, need extra MCP servers, or cover Frappe's own release work. Copy them
from the source commit if you need them.

To update: copy the skill folders from a newer upstream commit, keep the
Vellox notes, and change the commit above.
