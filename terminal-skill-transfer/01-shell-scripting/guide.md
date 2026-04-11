# Shell & Scripting Guide

This guide targets intermediate developers who use the shell daily but want to write more robust scripts and build a cleaner, more intentional shell environment.

---

## 1. Shell Fundamentals Worth Revisiting

### Redirection and Pipes

You probably use `|` all day. Here's what intermediate coders often miss:

```bash
# Redirect stdout and stderr separately
command > out.log 2> err.log

# Redirect both to the same file
command > all.log 2>&1
# Or in bash 4+:
command &> all.log

# Discard stderr entirely
command 2>/dev/null

# Pipe stderr too (bash 4+)
command 2>&1 | grep ERROR

# Process substitution — treat command output as a file
diff <(sort file1.txt) <(sort file2.txt)

# Write to a process instead of a file
tee >(wc -l) < input.txt > output.txt
```

**The key insight:** `2>&1` must come *after* `>`, not before. `cmd 2>&1 > file` is a common mistake — it redirects stderr to wherever stdout was at the time (terminal), *then* redirects stdout to the file.

### Exit Codes

Every command returns an exit code. `0` is success, anything else is failure.

```bash
# Check the last command's exit code
echo $?

# Run only if previous succeeded
cmd1 && cmd2

# Run only if previous failed
cmd1 || cmd2

# Combine
cmd1 && echo "ok" || echo "failed"

# Use in conditionals
if grep -q "pattern" file.txt; then
    echo "found"
fi
```

### Job Control

```bash
# Run in background
long_process &

# List background jobs
jobs

# Bring job to foreground
fg %1

# Send running job to background
Ctrl+Z  # suspends it
bg %1   # resumes in background

# Detach from shell (survives logout)
disown %1
# Or use nohup:
nohup long_process &
```

---

## 2. Writing Robust Shell Scripts

### The Essential Header

Every non-trivial script should start with this:

```bash
#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'
```

What each flag does:
- `-e` — exit immediately on any error
- `-u` — treat undefined variables as errors (catches typos)
- `-o pipefail` — fail if any command in a pipe fails (not just the last one)
- `IFS` — safer word splitting; prevents whitespace bugs in loops

**Common gotcha:** `set -e` doesn't apply inside `if` conditions, `||`, or `&&` chains. This is intentional — use it to your advantage.

### Functions

```bash
#!/usr/bin/env bash
set -euo pipefail

# Declare with local variables to avoid leaking into global scope
parse_args() {
    local input_file="$1"
    local output_file="${2:-/dev/stdout}"  # default value
    
    echo "$input_file" "$output_file"
}

# Functions can return values via stdout (capture with $())
get_timestamp() {
    date +"%Y%m%d_%H%M%S"
}

timestamp=$(get_timestamp)
echo "Run at: $timestamp"
```

**Return values:** bash functions return exit codes (0–255), not values. Return data via stdout and capture with `$()`, or via a global variable (use sparingly, name it `REPLY` or `_result` by convention).

### Argument Parsing

For simple scripts, manual parsing is fine:

```bash
#!/usr/bin/env bash
set -euo pipefail

usage() {
    echo "Usage: $0 [-v] [-o output_file] input_file"
    echo "  -v    Verbose mode"
    echo "  -o    Output file (default: stdout)"
    exit 1
}

VERBOSE=false
OUTPUT="/dev/stdout"

while getopts "vo:h" opt; do
    case $opt in
        v) VERBOSE=true ;;
        o) OUTPUT="$OPTARG" ;;
        h) usage ;;
        *) usage ;;
    esac
done
shift $((OPTIND - 1))

# Remaining positional args
if [[ $# -lt 1 ]]; then
    usage
fi

INPUT_FILE="$1"
```

### Error Handling with Traps

```bash
#!/usr/bin/env bash
set -euo pipefail

# Always run cleanup, even on error
TMPDIR=$(mktemp -d)

cleanup() {
    rm -rf "$TMPDIR"
    echo "Cleaned up temp files"
}

trap cleanup EXIT

# This runs on any error (requires -e)
on_error() {
    local exit_code=$?
    local line_number=$1
    echo "Error on line $line_number (exit code: $exit_code)" >&2
}

trap 'on_error $LINENO' ERR

# Your script logic here
do_work() {
    echo "Working in $TMPDIR..."
    # ...
}

do_work
```

### Arrays

```bash
# Indexed arrays
files=("file1.txt" "file2.txt" "file with spaces.txt")

# Iterate safely
for f in "${files[@]}"; do
    echo "Processing: $f"
done

# Length
echo "Count: ${#files[@]}"

# Append
files+=("file4.txt")

# Slice
echo "${files[@]:1:2}"  # elements 1 and 2

# Associative arrays (bash 4+)
declare -A config
config[host]="localhost"
config[port]="5432"
config[db]="myapp"

for key in "${!config[@]}"; do
    echo "$key=${config[$key]}"
done
```

---

## 3. Parameter Expansion

One of the most underused features in bash:

```bash
VAR="hello world"

# Default if unset or empty
echo "${VAR:-default value}"

# Assign default if unset
: "${DB_HOST:=localhost}"

# Error if unset
echo "${REQUIRED_VAR:?Variable must be set}"

# String length
echo "${#VAR}"  # 11

# Substring
echo "${VAR:6}"     # "world"
echo "${VAR:0:5}"   # "hello"

# Remove prefix/suffix (glob patterns)
FILE="path/to/file.txt"
echo "${FILE##*/}"   # "file.txt"  (greedy prefix removal)
echo "${FILE%.*}"    # "path/to/file"  (suffix removal)

# Replace
echo "${VAR/hello/goodbye}"   # first match
echo "${VAR//l/L}"            # all matches
```

---

## 4. Dotfiles & Shell Environment

### File Load Order

**bash:**
- Login shell: `~/.bash_profile` → `~/.bash_login` → `~/.profile`
- Interactive non-login: `~/.bashrc`
- Non-interactive: `$BASH_ENV`

**zsh:**
- All shells: `~/.zshenv`
- Login: `~/.zprofile`
- Interactive: `~/.zshrc`

**The practical rule:** Put environment variables in `.zshenv`/`.bash_profile`. Put aliases, functions, and prompt config in `.zshrc`.

### Organizing a Dotfiles Repo

```
~/.config/dotfiles/
├── install.sh          # symlinks everything into place
├── shell/
│   ├── aliases.sh
│   ├── functions.sh
│   └── exports.sh
├── git/
│   └── .gitconfig
├── vim/
│   └── .vimrc
└── tmux/
    └── .tmux.conf
```

Source from `.zshrc`:
```bash
for f in ~/.config/dotfiles/shell/*.sh; do
    source "$f"
done
```

### PATH Management

```bash
# Append to PATH without duplicates
path_append() {
    case ":${PATH}:" in
        *":$1:"*) :;;  # already in PATH
        *) PATH="${PATH:+$PATH:}$1";;
    esac
}

# Prepend
path_prepend() {
    case ":${PATH}:" in
        *":$1:"*) :;;
        *) PATH="$1${PATH:+:${PATH}}";;
    esac
}

path_prepend "$HOME/.local/bin"
path_prepend "$HOME/go/bin"
```

---

## 5. Hard-Won Lessons

**Word splitting bites you with spaces.** Always quote your variables: `"$var"`, `"${array[@]}"`. The only time you don't quote is when you intentionally want word splitting.

**`[[ ]]` vs `[ ]`.** Use `[[ ]]` in bash — it's safer (no word splitting, supports `=~` for regex), and you don't need to quote everything inside it.

**`$(command)` vs backticks.** Always use `$()`. Backticks can't be nested and are harder to read.

**Debugging scripts:** Use `set -x` to print each command before executing, or run with `bash -x script.sh`. Use `set +x` to turn it off for noisy sections.

**Here-doc for multiline strings:**
```bash
cat <<'EOF'
This is a
multiline string where $VARS are not expanded
EOF

cat <<EOF
This one DOES expand $VARIABLES
EOF
```
