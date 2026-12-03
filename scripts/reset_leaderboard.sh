#!/usr/bin/env bash
# Deletes the local leaderboard database so the exhibit starts fresh for a
# new group/day. sqlite recreates the file (and its table) automatically
# the next time the game runs - see leaderboard_db.py's _connect().
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

DB_PATH="src/leaderboard.db"

if [[ "${1:-}" != "-y" && "${1:-}" != "--force" ]]; then
    read -r -p "This will permanently erase the leaderboard (${DB_PATH}). Continue? [y/N] " reply
    case "$reply" in
        [yY]|[yY][eE][sS]) ;;
        *) echo "Cancelled."; exit 1 ;;
    esac
fi

if [[ -f "$DB_PATH" ]]; then
    rm "$DB_PATH"
    echo "Leaderboard reset: $DB_PATH deleted."
else
    echo "Nothing to reset: $DB_PATH doesn't exist."
fi
