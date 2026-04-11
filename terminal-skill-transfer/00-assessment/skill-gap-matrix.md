# Skill Gap Matrix

Use this after each team member completes the self-assessment. The matrix makes it easy to see who can teach what, where the team is thin, and which skills are at risk if someone leaves.

---

## How to Fill This In

1. List each team member in a column.
2. For each skill row, enter their self-assessed score (0–4).
3. Calculate the team average per row.
4. Flag skills with average < 2 as **gaps** and skills where only one person scores 3+ as **single points of failure (SPOF)**.

---

## Team Skill Matrix

> Copy this table and fill in names across the top row.

### Shell & Scripting

| Skill | Person A | Person B | Person C | Person D | Avg | Status |
|-------|----------|----------|----------|----------|-----|--------|
| Redirection & pipes | | | | | | |
| Process substitution | | | | | | |
| Job control | | | | | | |
| Shell functions | | | | | | |
| Argument parsing | | | | | | |
| `set -euo pipefail` scripting | | | | | | |
| Arrays & assoc arrays | | | | | | |
| Error traps | | | | | | |
| Dotfiles management | | | | | | |
| PATH management | | | | | | |

### Dev Tools & Workflow

| Skill | Person A | Person B | Person C | Person D | Avg | Status |
|-------|----------|----------|----------|----------|-----|--------|
| Git three trees model | | | | | | |
| Interactive rebase | | | | | | |
| Git bisect | | | | | | |
| Git reflog recovery | | | | | | |
| Git hooks | | | | | | |
| Vim text objects | | | | | | |
| Vim macros | | | | | | |
| Vim registers | | | | | | |
| tmux session scripting | | | | | | |
| tmux + SSH workflow | | | | | | |

### System Administration

| Skill | Person A | Person B | Person C | Person D | Avg | Status |
|-------|----------|----------|----------|----------|-----|--------|
| Process signals | | | | | | |
| lsof / fuser | | | | | | |
| systemd management | | | | | | |
| curl for debugging | | | | | | |
| SSH config & port forwarding | | | | | | |
| tcpdump basics | | | | | | |
| chmod / permissions model | | | | | | |
| find + xargs | | | | | | |

### Language CLIs

| Skill | Person A | Person B | Person C | Person D | Avg | Status |
|-------|----------|----------|----------|----------|-----|--------|
| pyenv + venv workflow | | | | | | |
| pdb / ipdb debugging | | | | | | |
| npm vs yarn vs pnpm | | | | | | |
| nvm / fnm version management | | | | | | |
| cargo toolchain management | | | | | | |
| cargo clippy + fmt | | | | | | |

---

## Status Key

| Status | Meaning | Action |
|--------|---------|--------|
| ✅ Strong | Team average ≥ 3 | No action needed |
| 🟡 Adequate | Team average 2–2.9 | Monitor; include in pairing rotations |
| 🔴 Gap | Team average < 2 | Prioritize for next knowledge transfer cycle |
| ⚠️ SPOF | Only 1 person scores ≥ 3 | Schedule dedicated transfer session ASAP |

---

## Suggested Transfer Priorities

After filling in the matrix, rank your top 5 gaps here:

1. **Skill:** ___________ | **Gap type:** Gap / SPOF | **Owner:** ___________
2. **Skill:** ___________ | **Gap type:** Gap / SPOF | **Owner:** ___________
3. **Skill:** ___________ | **Gap type:** Gap / SPOF | **Owner:** ___________
4. **Skill:** ___________ | **Gap type:** Gap / SPOF | **Owner:** ___________
5. **Skill:** ___________ | **Gap type:** Gap / SPOF | **Owner:** ___________

Use these as the agenda for the next round of pairing sessions. See `05-knowledge-transfer-sessions/session-template.md` for how to structure each session.

---

## Re-assessment Cadence

Run a full re-assessment every **3 months**. Update scores based on observed growth in pairing sessions and real work, not just self-report. Track score changes over time to measure program effectiveness.
