# Shell & Scripting Checklist

Check off each item as you become genuinely confident (score 3+). These map directly to the self-assessment questions.

---

## Core Shell

- [ ] I can use `<()` process substitution without looking it up
- [ ] I understand why `cmd 2>&1 > file` is wrong and how to fix it
- [ ] I use job control (bg/fg/disown) in real workflows
- [ ] I understand and use brace expansion: `{a,b,c}`, `{1..10}`
- [ ] I know the difference between `$@` and `$*` and when each matters

## Script Robustness

- [ ] Every script I write starts with `#!/usr/bin/env bash` and `set -euo pipefail`
- [ ] I use `trap ... EXIT` for cleanup in scripts that create temp files
- [ ] I use `trap ... ERR` for meaningful error reporting
- [ ] My scripts handle missing or invalid arguments with a `usage()` function
- [ ] I use `local` variables inside all shell functions

## Parameter Expansion

- [ ] I use `${VAR:-default}` for defaults instead of `if [ -z "$VAR" ]`
- [ ] I use `${VAR:?message}` to fail fast on missing required vars
- [ ] I use `${FILE##*/}` and `${FILE%.*}` for filename manipulation
- [ ] I can extract substrings and do replacements without sed

## Arrays

- [ ] I use indexed arrays and always iterate with `"${arr[@]}"`
- [ ] I use associative arrays for key-value data in scripts
- [ ] I never loop over `"${arr[*]}"` (single string)

## Dotfiles & Environment

- [ ] I have a dotfiles repo with an install script
- [ ] I know which file to edit for environment variables vs. aliases
- [ ] My PATH is managed without duplicates
- [ ] I can explain the load order for my shell of choice

## Debugging

- [ ] I use `bash -x` or `set -x` for script debugging
- [ ] I know how to use `shellcheck` to lint my scripts
- [ ] I use `set +x` to silence noisy sections during debug

---

## Teaching Readiness

Before marking a skill as "ready to teach," you should be able to:
1. Explain the concept without notes in under 2 minutes
2. Give a real example from your own work where it mattered
3. Anticipate the most common mistake a learner would make
