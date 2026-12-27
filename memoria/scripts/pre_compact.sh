#!/usr/bin/env bash
# memoria PreCompact hook.
#
# Claude Code adds this output to the instructions for the compaction summary.
# It asks the summary to keep what has not reached _memoria.md yet; the
# SessionStart hook, which runs again after compaction, then has it saved.
#
# Always exits 0: exit code 2 would block the compaction.

set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
. "$HERE/lib.sh"
exec 2>>"$MEMORIA_LOG"

payload="$(cat)"
cwd="$(json_field "$payload" cwd)"
[ -n "$cwd" ] || cwd="$PWD"
[ -f "$(project_root "$cwd")/$MEMORIA_NAME" ] || exit 0

cat <<EOF
This project keeps its working memory in $MEMORIA_NAME. In the summary, include a section "Not yet in $MEMORIA_NAME" listing whatever this conversation established that has not been saved to that file:
- decisions, each with its reason and whether the user or Claude made it
- open questions and what they are waiting on
- the half-finished change: branch, file, function, whether tests pass
- next steps
- commands or environment quirks learned the hard way
Write "nothing" if all of it is saved. Never include secret values.
EOF
exit 0
