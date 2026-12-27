#!/usr/bin/env bash
# Shared helpers for the memoria hooks. Sourced, never run.
#
# No jq: Git Bash on Windows does not ship it, and the hook payload only needs
# three flat string fields.

MEMORIA_NAME="${MEMORIA_FILE:-_memoria.md}"
MEMORIA_STATE_DIR="${MEMORIA_STATE_DIR:-$HOME/.claude/memoria}"
MEMORIA_LOG="$MEMORIA_STATE_DIR/memoria.log"

mkdir -p "$MEMORIA_STATE_DIR" 2>/dev/null

# json_field <json> <key> — first string value for key, unescaped enough for
# ids and Windows paths (\\ → /).
json_field() {
  printf '%s' "$1" | tr -d '\r\n' \
    | sed -n "s/.*\"$2\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*/\1/p" \
    | sed 's#\\\\#/#g'
}

# project_root <cwd> — git toplevel if inside a repo, else the cwd itself.
project_root() {
  local root
  root="$(git -C "$1" rev-parse --show-toplevel 2>/dev/null)" && { printf '%s' "$root"; return; }
  printf '%s' "$1"
}

file_mtime() {
  stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null || echo 0
}

status_hash() {
  git -C "$1" status --porcelain 2>/dev/null | cksum | cut -d' ' -f1
}

# memoria_excerpt <file> <bytes> — the parts of a too-long file that matter most
# at session start, in at most <bytes>. Prints an index of what is whole, cut or
# left out, then the sections in priority order. Each priority section has a
# guaranteed share, so a huge "Now" cannot push out "Next"; space a section does
# not need goes to the others. Done contributes only its latest dated entry.
#
# LC_ALL=C makes awk count bytes, which is never less than characters. Lines are
# only ever cut at a space, so a multi-byte character is never split.
memoria_excerpt() {
  LC_ALL=C awk -v budget="$2" '
    function rank_of(t) {
      t = tolower(t)
      if (t ~ /^now/) return 1
      if (t ~ /^next/) return 2
      if (t ~ /^open questions/) return 3
      if (t ~ /^decisions/) return 4
      if (t ~ /^unlogged/) return 5
      if (t ~ /^done/) return 6
      if (t ~ /^running/) return 7
      if (t ~ /^repo/) return 8
      if (t ~ /^resume/) return 0      # the header already gives the session id
      return 9
    }
    function add(list, item) { return list == "" ? item : list ", " item }
    function emit(i, room,    k, part, p) {
      for (k = 1; k <= cnt[i]; k++) {
        if (length(line[i, k]) + 1 <= room) {
          print line[i, k]; room -= length(line[i, k]) + 1; continue
        }
        if (room > 120) {
          part = substr(line[i, k], 1, room - 8)
          for (p = length(part); p > 0 && substr(part, p, 1) != " "; p--) ;
          if (p > 0) print substr(part, 1, p) "[...]"
        }
        return
      }
    }
    BEGIN {
      share[1] = 2400; share[2] = 1500; share[3] = 1200
      share[4] = 1500; share[5] = 500; share[6] = 700
      n = 0; title[0] = "(top of file)"; rank[0] = 9
    }
    { sub(/\r$/, "") }
    /^[ \t]*```/ { fence = !fence }
    !fence && /^## / {
      n++; title[n] = substr($0, 4); rank[n] = rank_of(title[n])
      latest = ""; keep = 1
    }
    !fence && rank[n] == 6 && /^### / {
      dated = match($0, /[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]/)
      day = dated ? substr($0, RSTART, 10) : ""
      older[n]++
      if (latest == "" || day > latest) {
        # Restart the section with this entry only.
        latest = (day == "" ? "0" : day); cnt[n] = 1; size[n] = length(line[n, 1]) + 1; keep = 1
      } else keep = 0
    }
    rank[n] == 6 && !keep { next }
    { line[n, ++cnt[n]] = $0; size[n] += length($0) + 1 }
    END {
      left = budget - 700                # room for the index
      for (i = 0; i <= n; i++) left -= length(title[i])
      scale = left < 7800 ? left / 7800 : 1
      if (scale < 0) scale = 0
      for (i = 0; i <= n; i++) if (rank[i] >= 1 && rank[i] <= 6) {
        s = int(share[rank[i]] * scale)
        give[i] = size[i] < s ? size[i] : s
        if (give[i] > left) give[i] = left
        left -= give[i]
      }
      for (r = 1; r <= 9; r++) for (i = 0; i <= n; i++) if (rank[i] == r && cnt[i]) {
        more = size[i] - give[i]; if (more > left) more = left
        if (r > 6 && more < size[i] && more < 300) more = 0
        give[i] += more; left -= more
      }
      for (r = 1; r <= 9; r++) for (i = 0; i <= n; i++) if (rank[i] == r && cnt[i]) {
        if (!give[i]) out = add(out, title[i])
        else if (give[i] < size[i]) cut = add(cut, title[i])
        else if (older[i] > 1) cut = add(cut, title[i] " (latest entry only)")
        else whole = add(whole, title[i])
      }
      if (whole != "") print "Shown whole: " whole "."
      if (cut != "") print "Cut short: " cut "."
      if (out != "") print "Left out: " out "."
      for (r = 1; r <= 9; r++) for (i = 0; i <= n; i++)
        if (rank[i] == r && give[i]) { print ""; emit(i, give[i]) }
    }
  ' "$1"
}

# session_alive <projects-dir> <session-id> — is there still a transcript to
# resume? Claude Code deletes old ones (30 days by default). When the projects
# directory is unknown, assume yes: never drop an id on a guess.
session_alive() {
  [ -n "$1" ] && [ -d "$1" ] || return 0
  local f
  for f in "$1"/*/"$2.jsonl"; do [ -e "$f" ] && return 0; done
  return 1
}

# start_folder <root> <transcript-path> <candidate>... — the folder the session
# was started in, relative to <root>; empty when it is <root> itself. Claude Code names the transcript directory
# after that folder, so the candidate whose name matches is the right one.
start_folder() {
  local root="$1" tdir pick="" c
  tdir="$(basename "$(dirname "$2")")"; shift 2
  for c in "$@"; do
    c="${c//\\//}"; c="${c%/}"
    [ -n "$c" ] || continue
    [ -n "$pick" ] || pick="$c"
    if [ "$(printf '%s' "$c" | sed 's/[^A-Za-z0-9]/-/g')" = "$tdir" ]; then pick="$c"; break; fi
  done
  case "$pick" in
    "$root"/*) printf '%s' "${pick#"$root"/}" ;;
    *) ;;
  esac
}

# secret_lines <file> — line numbers that look like they hold a credential, as
# "12, 40" (at most ten). Never prints the value. Known key formats, private keys
# and passwords inside URLs only: a loose "password=" match would cry wolf, and
# so would the throwaway login of a database on this machine.
secret_lines() {
  sed -E 's#://[^[:space:]/@]*@(localhost|127\.0\.0\.1|\[::1\]|host\.docker\.internal)##g' "$1" 2>/dev/null \
  | grep -nE \
    -e '-----BEGIN [A-Z ]*PRIVATE KEY-----' \
    -e '(^|[^A-Za-z0-9])(AKIA|ASIA)[0-9A-Z]{16}([^A-Za-z0-9]|$)' \
    -e '(^|[^A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{36}' \
    -e '(^|[^A-Za-z0-9])github_pat_[A-Za-z0-9_]{40}' \
    -e '(^|[^A-Za-z0-9])glpat-[A-Za-z0-9_-]{20}' \
    -e '(^|[^A-Za-z0-9])sk-[A-Za-z0-9_-]{32}' \
    -e '(^|[^A-Za-z0-9])[sr]k_live_[A-Za-z0-9]{20}' \
    -e '(^|[^A-Za-z0-9])xox[abprs]-[A-Za-z0-9-]{20}' \
    -e '(^|[^A-Za-z0-9])AIza[A-Za-z0-9_-]{35}' \
    -e '(^|[^A-Za-z0-9])hf_[A-Za-z0-9]{30}' \
    -e '(^|[^A-Za-z0-9])eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.' \
    -e '://[^[:space:]:/@]+:[^[:space:]@/<>{}$*]{8,}@' \
  | cut -d: -f1 | head -n 10 | paste -sd',' - | sed 's/,/, /g'
}
