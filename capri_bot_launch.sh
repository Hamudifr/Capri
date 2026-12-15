#!/data/data/com.termux/files/usr/bin/bash
#
# Capri Discord bot — one-command launcher for Termux.
#
# This script does everything: installs dependencies, clones/updates the Capri
# repo, checks out the bot branch, loads your tokens from a single config file,
# and starts the bot in a persistent tmux session.
#
# Usage (in Termux):
#   1. mkdir -p ~/.capri && curl -fsSL https://raw.githubusercontent.com/Hamudifr/Capri/arena/0fc404eb-capri/capri_bot_launch.sh -o ~/.capri/launch.sh
#      (or just copy this file to your phone and put it in ~/.capri/launch.sh)
#   2. bash ~/.capri/launch.sh            # first run: installs + sets up
#   3. Edit ~/.capri/capri.env with your tokens (see below).
#   4. bash ~/.capri/launch.sh start     # starts the bot.
#
# Commands:
#   bash launch.sh            -> install + set up (same as "setup")
#   bash launch.sh setup      -> install deps, clone/update repo, checkout branch
#   bash launch.sh edit       -> open the token config file for editing
#   bash launch.sh start      -> start the bot in tmux (uses ~/.capri/capri.env)
#   bash launch.sh stop       -> stop the bot
#   bash launch.sh status     -> show whether the bot process is actually alive
#   bash launch.sh log        -> show the bot's log file (last 50 lines)
#   bash launch.sh settoken 'TOKEN'   -> set the bot token without an editor
#   bash launch.sh setkey 'KEY'       -> set the Gemini AI key without an editor

set -e

REPO_URL="https://github.com/Hamudifr/Capri.git"
BRANCH="arena/0fc404eb-capri"
REPO_DIR="$HOME/Capri"
ENV_FILE="$HOME/.capri/capri.env"
LOG_FILE="$HOME/.capri/bot.log"
TMUX_SESSION="capri"

mkdir -p "$HOME/.capri"

# --- helpers ---------------------------------------------------------------
info()  { printf '\033[1;34m==>\033[0m %s\n' "$1"; }
ok()    { printf '\033[1;32m✓\033[0m %s\n' "$1"; }
warn()  { printf '\033[1;33m!\033[0m %s\n' "$1"; }
die()   { printf '\033[1;31m✗\033[0m %s\n' "$1" >&2; exit 1; }

have() { command -v "$1" >/dev/null 2>&1; }

# --- setup: install + clone ----------------------------------------------
do_setup() {
  info "Installing Termux packages (python, tmux, git)..."
  pkg update -y >/dev/null 2>&1
  pkg install -y python tmux git >/dev/null 2>&1
  ok "Packages installed"

  if ! have python; then die "python not found after install"; fi
  if ! have tmux;  then die "tmux not found after install"; fi
  if ! have git;   then die "git not found after install"; fi

  # Install discord.py (the only pip dependency).
  if ! python -c "import discord" 2>/dev/null; then
    info "Installing discord.py..."
    python -m pip install --upgrade pip >/dev/null 2>&1 || true
    python -m pip install discord.py || die "pip install discord.py failed"
    ok "discord.py installed"
  else
    ok "discord.py already installed"
  fi

  # Clone or update the repo.
  if [ -d "$REPO_DIR/.git" ]; then
    info "Repo already present — updating..."
    ( cd "$REPO_DIR" && git fetch origin && git checkout "$BRANCH" && git pull -ff origin "$BRANCH" ) \
      || warn "git update had an issue; continuing with what's there"
  else
    info "Cloning Capri repo..."
    rm -rf "$REPO_DIR"
    git clone "$REPO_URL" "$REPO_DIR" || die "git clone failed"
  fi

  # Ensure we are on the bot branch.
  if [ -d "$REPO_DIR" ]; then
    ( cd "$REPO_DIR" && git checkout "$BRANCH" ) || warn "checkout issue"
  fi
  ok "Repo ready at $REPO_DIR (branch: $BRANCH)"

  # Create the token config file if missing.
  if [ ! -f "$ENV_FILE" ]; then
    cat > "$ENV_FILE" <<'EOF'
# Capri Discord bot token config.
# Fill in at least DISCORD_BOT_TOKEN. The rest are optional — leave blank to
# skip a connector. Edit with:  bash launch.sh edit
#
# --- Required ---
DISCORD_BOT_TOKEN=

# Free Gemini AI key for conversation (get one at https://aistudio.google.com,
# no credit card needed). Leave blank to disable talking, keep commands only.
GEMINI_API_KEY=

# Optional connector tokens (so !capri record fans out to your tools):
# LINEAR_API_KEY=
# LINEAR_TEAM_ID=
# GOOGLE_SHEETS_TOKEN=
# CAPRI_LEDGER_SHEET_ID=
# SUPABASE_URL=
# SUPABASE_KEY=
# SUPABASE_REF=
# VERCEL_TOKEN=
#
# Optional Discord relay (when the host can't reach discord.com directly):
# DISCORD_RELAY_REPO=Hamudifr/Capri
# DISCORD_RELAY_TOKEN=
# DISCORD_RELAY_WORKFLOW=discord-relay.yml
# DISCORD_RELAY_REF=main
EOF
    ok "Created token config: $ENV_FILE"
    warn "Edit it now with:  bash launch.sh edit"
    warn "Then start the bot with:  bash launch.sh start"
  fi
}

# --- start the bot in tmux -----------------------------------------------
do_start() {
  if ! have tmux; then die "tmux not installed — run: bash launch.sh setup"; fi
  if [ ! -f "$ENV_FILE" ]; then die "No config — run: bash launch.sh setup"; fi

  # If the session exists but the process is dead, kill the stale session so
  # we start clean (a leftover tmux session with a dead bot is a false "running").
  if tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
    if pgrep -f "capri_discord_bot.bot" >/dev/null 2>&1; then
      info "Bot already running in session '$TMUX_SESSION'."
      info "Watch:   tmux capture-pane -t $TMUX_SESSION -p"
      info "Log:     bash launch.sh log"
      return 0
    fi
    warn "Stale tmux session found (bot process died) — clearing it."
    tmux kill-session -t "$TMUX_SESSION" 2>/dev/null || true
  fi

  info "Starting Capri Discord bot in tmux session '$TMUX_SESSION'..."
  # shellcheck disable=SC1090
  set -a; . "$ENV_FILE"; set +a

  if [ -z "${DISCORD_BOT_TOKEN:-}" ]; then
    warn "DISCORD_BOT_TOKEN is empty in $ENV_FILE."
    warn "Edit it with:  bash launch.sh edit"
    die  "Add your bot token, then run:  bash launch.sh start"
  fi

  # Keep the CPU awake so the gateway connection doesn't drop.
  if have termux-wake-lock; then
    termux-wake-lock 2>/dev/null || true
  fi

  # Fresh log for this run. Run Python UNBUFFERED (-u) so output is visible
  # immediately; tee copies it to the pane AND the log file for later reading.
  : > "$LOG_FILE" 2>/dev/null || true
  tmux new-session -d -s "$TMUX_SESSION" \
    "cd '$REPO_DIR' && python -u -m integrations.capri_discord_bot.bot 2>&1 | tee -a '$LOG_FILE'"
  ok "Bot started."
  info "Watch it:      tmux capture-pane -t $TMUX_SESSION -p"
  info "Read the log:  bash launch.sh log"
  info "In Discord, type:  !capri help"
}

do_stop() {
  if tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
    tmux kill-session -t "$TMUX_SESSION"
    ok "Bot stopped."
  else
    warn "Bot is not running."
  fi
}

# --- status: check the real process, not just the tmux session ------------
do_status() {
  if tmux has-session -t "$TMUX_SESSION" 2>/dev/null && pgrep -f "capri_discord_bot.bot" >/dev/null 2>&1; then
    ok "Bot is RUNNING (session: $TMUX_SESSION, process alive)."
    info "Watch:   tmux capture-pane -t $TMUX_SESSION -p"
    info "Log:     bash launch.sh log"
  elif tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
    warn "tmux session exists but the bot process is NOT alive (it exited/crashed)."
    info "Read the last output:  bash launch.sh log"
  else
    warn "Bot is NOT running. Start with:  bash launch.sh start"
  fi
}

# --- show the bot's log file ----------------------------------------------
do_log() {
  if [ -f "$LOG_FILE" ]; then
    info "Last lines of $LOG_FILE :"
    tail -n 50 "$LOG_FILE"
  else
    warn "No log file yet ($LOG_FILE). Start the bot first."
  fi
}

do_edit() {
  if [ ! -f "$ENV_FILE" ]; then
    do_setup
  fi
  info "Opening $ENV_FILE ..."
  if have nano; then
    nano "$ENV_FILE"
  elif have vim; then
    vim "$ENV_FILE"
  else
    warn "No editor found. Use 'settoken' to set your bot token without editing:"
    info "  bash launch.sh settoken 'your-token-here'"
  fi
}

# --- set the bot token without any editor ------------------------------
# Usage: bash launch.sh settoken 'MTU3...'
do_settoken() {
  if [ -z "${1:-}" ]; then
    die "No token given. Usage:  bash launch.sh settoken 'your-token-here'"
  fi
  # Preserve any existing config; just set/replace the bot token line.
  if [ ! -f "$ENV_FILE" ]; then
    : > "$ENV_FILE"
  fi
  # Remove any existing DISCORD_BOT_TOKEN line, then append the new one.
  grep -v '^DISCORD_BOT_TOKEN=' "$ENV_FILE" 2>/dev/null > "$ENV_FILE.tmp" || true
  printf "DISCORD_BOT_TOKEN='%s'\n" "$1" >> "$ENV_FILE.tmp"
  mv "$ENV_FILE.tmp" "$ENV_FILE"
  ok "Bot token saved to $ENV_FILE"
}

# --- set the Gemini AI key without any editor ---------------------------
# Usage: bash launch.sh setkey 'AIza...'
do_setkey() {
  if [ -z "${1:-}" ]; then
    die "No key given. Usage:  bash launch.sh setkey 'your-gemini-key'"
  fi
  if [ ! -f "$ENV_FILE" ]; then
    : > "$ENV_FILE"
  fi
  grep -v '^GEMINI_API_KEY=' "$ENV_FILE" 2>/dev/null > "$ENV_FILE.tmp" || true
  printf "GEMINI_API_KEY='%s'\n" "$1" >> "$ENV_FILE.tmp"
  mv "$ENV_FILE.tmp" "$ENV_FILE"
  ok "Gemini AI key saved to $ENV_FILE"
}

# --- main ------------------------------------------------------------------
case "${1:-setup}" in
  setup)    do_setup ;;
  start)    do_start ;;
  stop)     do_stop ;;
  status)   do_status ;;
  log)      do_log ;;
  edit)     do_edit ;;
  settoken) do_settoken "$2" ;;
  setkey)    do_setkey "$2" ;;
  *)        die "Unknown command: $1 (use setup|start|stop|status|log|edit|settoken|setkey)" ;;
esac
