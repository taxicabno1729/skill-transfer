# Self-Assessment: Terminal Skills

Rate yourself honestly on each item using this scale:

- **0** — Never heard of it / wouldn't know where to start
- **1** — Familiar with the concept, rarely use it in practice
- **2** — Use it regularly, but sometimes have to look things up
- **3** — Comfortable and confident; could explain it to someone else
- **4** — Deep expertise; know edge cases, gotchas, and internals

Take 20–30 minutes to go through this on your own. There are no wrong answers — the goal is an honest baseline.

---

## Module 1: Shell & Scripting

### Core Shell Usage
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Navigate the filesystem fluently (pushd/popd, cd -, globbing) | | |
| Understand and use stdin/stdout/stderr redirection | | |
| Pipe commands together to build data pipelines | | |
| Use process substitution (`<()`, `>()`) | | |
| Understand exit codes and how to use `$?` | | |
| Use job control (fg, bg, &, jobs, disown) | | |
| Set, export, and unset environment variables | | |
| Use brace expansion and parameter expansion | | |

### Shell Scripting
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Write functions with local variables and return values | | |
| Use positional parameters, `$@`, `$*`, `$#` correctly | | |
| Implement argument parsing (getopts or manual) | | |
| Write robust scripts with `set -euo pipefail` | | |
| Use arrays and associative arrays in bash | | |
| Handle errors with traps (`trap ... ERR EXIT`) | | |
| Use heredocs and herestrings | | |
| Write portable scripts (POSIX-compatible when needed) | | |

### Dotfiles & Environment
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Know the difference between .bashrc, .bash_profile, .profile | | |
| Manage shell aliases effectively | | |
| Build and maintain a dotfiles repo | | |
| Use a plugin manager (oh-my-zsh, sheldon, antibody, etc.) | | |
| Understand how PATH works and manage it cleanly | | |

**Module 1 Total: __ / 84**

---

## Module 2: Dev Tools & Workflow

### Git
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Understand the three trees (working dir, index, HEAD) | | |
| Use interactive rebase confidently | | |
| Resolve merge conflicts without a GUI | | |
| Write meaningful commit messages (conventional commits, etc.) | | |
| Use `git bisect` to find regressions | | |
| Understand reflog and how to recover lost work | | |
| Work with remotes: fetch, pull --rebase, push --force-with-lease | | |
| Use git stash effectively (named stashes, patch stashing) | | |
| Use `git log` with advanced flags (--graph, --follow, -S, -G) | | |
| Set up and use git hooks | | |

### Vim / Neovim
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Move efficiently without arrow keys (hjkl + motions) | | |
| Use text objects (ciw, da(, yi", etc.) | | |
| Use marks and jumps (', ``, Ctrl-o/i) | | |
| Use registers effectively (named, system clipboard) | | |
| Record and replay macros | | |
| Search and replace across files (vimgrep, quickfix) | | |
| Configure plugins with a plugin manager | | |
| Understand the difference between buffers, windows, tabs | | |

### tmux
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Create and navigate sessions, windows, panes | | |
| Detach from and reattach to sessions | | |
| Use copy mode for scrollback and selection | | |
| Customize .tmux.conf (keybindings, status bar) | | |
| Use tmux for persistent remote work (SSH + tmux) | | |
| Script tmux sessions with tmuxinator or shell scripts | | |

**Module 2 Total: __ / 96**

---

## Module 3: System Administration

### Process Management
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Understand process states (running, sleeping, zombie, etc.) | | |
| Use ps, top, htop to inspect processes | | |
| Send signals with kill / pkill / killall | | |
| Use lsof and fuser to find open files/ports | | |
| Manage services with systemd (start, stop, enable, logs) | | |
| Use cron and understand crontab syntax | | |

### Networking
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Use curl and wget for HTTP requests and debugging | | |
| Inspect open ports with ss / netstat | | |
| Use tcpdump or Wireshark CLI for packet inspection | | |
| Use dig, nslookup, host for DNS debugging | | |
| Configure SSH: key auth, config file, port forwarding | | |
| Use rsync for efficient file transfer | | |

### Filesystems & Permissions
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Understand and use chmod, chown, chgrp | | |
| Understand sticky bit, setuid, setgid | | |
| Use find with exec, xargs effectively | | |
| Understand inodes and hard vs. soft links | | |
| Inspect disk usage with du, df, ncdu | | |
| Mount/unmount filesystems and understand /etc/fstab | | |

**Module 3 Total: __ / 72**

---

## Module 4: Language-Specific CLIs

### Python
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Create and activate virtual environments (venv, virtualenv) | | |
| Use pip confidently: install, freeze, requirements.txt | | |
| Use pyenv to manage multiple Python versions | | |
| Know when and how to use pipx for global tools | | |
| Debug with pdb / ipdb from the terminal | | |
| Use python -m to run modules as scripts | | |

### Node / JavaScript
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Use npm / yarn / pnpm — know the tradeoffs | | |
| Use npx to run packages without installing globally | | |
| Manage Node versions with nvm or fnm | | |
| Read and write package.json scripts confidently | | |
| Understand and use npm workspaces or monorepo tooling | | |

### Rust
| Skill | Score (0–4) | Notes |
|-------|-------------|-------|
| Use cargo build, test, run, check | | |
| Manage dependencies in Cargo.toml | | |
| Use cargo clippy and cargo fmt | | |
| Install and use rustup to manage toolchains | | |
| Build and distribute release binaries | | |

**Module 4 Total: __ / 64**

---

## Summary

| Module | Score | Max | % |
|--------|-------|-----|---|
| Shell & Scripting | | 84 | |
| Dev Tools & Workflow | | 96 | |
| System Administration | | 72 | |
| Language CLIs | | 64 | |
| **Total** | | **316** | |

### Next Steps

Take your three lowest-scoring individual skills from each module and bring them to your next pairing session. Use the `skill-gap-matrix.md` to compare with teammates and identify where knowledge transfer would be most valuable.
