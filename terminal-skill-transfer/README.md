# Terminal Skill Transfer Kit

A structured knowledge transfer system for intermediate terminal-based developers. Use this kit to identify gaps, study core domains, run pairing sessions, and track progress across your team.

---

## Who This Is For

Developers who are comfortable in the terminal but want to systematically close gaps and spread expertise across a team. This kit assumes you know your way around a shell — the goal is depth and consistency, not introduction from scratch.

---

## Kit Structure

```
terminal-skill-transfer/
├── 00-assessment/               ← Start here: find your gaps
│   ├── self-assessment.md
│   └── skill-gap-matrix.md
│
├── 01-shell-scripting/          ← bash/zsh, scripts, aliases, dotfiles
│   ├── guide.md
│   ├── checklist.md
│   └── exercises/
│       ├── intermediate.sh
│       └── advanced.sh
│
├── 02-dev-tools-workflow/       ← git, vim/neovim, tmux
│   ├── checklist.md
│   ├── git/guide.md
│   ├── vim-neovim/guide.md
│   └── tmux/guide.md
│
├── 03-system-administration/    ← processes, networking, filesystems, permissions
│   ├── guide.md
│   └── checklist.md
│
├── 04-language-specific-clis/   ← Python, Node, Rust toolchains
│   ├── python.md
│   ├── node.md
│   ├── rust.md
│   └── checklist.md
│
└── 05-knowledge-transfer-sessions/   ← How to run 1:1 and group transfers
    ├── session-template.md
    └── pairing-guide.md
```

---

## Recommended Workflow

### For individuals
1. Complete the **self-assessment** in `00-assessment/self-assessment.md`
2. Use the **skill gap matrix** to prioritize which modules to study
3. Work through the relevant module guide and checklist
4. Complete the exercises to validate your understanding
5. Find a pairing partner and run a **knowledge transfer session**

### For teams
1. Have everyone complete the self-assessment independently
2. Compile results into the skill gap matrix to spot team-wide gaps
3. Assign domain owners — each person becomes the go-to for one area
4. Schedule bi-weekly pairing sessions using the session template
5. Track progress via the checklists over time

---

## Modules at a Glance

| Module | Key Topics |
|--------|-----------|
| Shell & Scripting | bash/zsh syntax, functions, aliases, dotfiles, script best practices |
| Dev Tools & Workflow | git internals, vim motions, tmux session management |
| System Administration | process management, networking, permissions, filesystems |
| Language CLIs | pip/venv, npm/npx, cargo, debugging toolchains |

---

## Contributing to This Kit

When you discover something non-obvious in practice, add it to the relevant guide under a `## Hard-Won Lessons` section. The goal is to capture institutional knowledge that isn't in the man pages.
