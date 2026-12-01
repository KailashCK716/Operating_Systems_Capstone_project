#!/usr/bin/env bash
# Generate a random process dataset and page reference string.
# Usage: bash scripts/gen_data.sh [num_processes] [seed]
set -euo pipefail
cd "$(dirname "$0")/.."

N="${1:-8}"
SEED="${2:-42}"
if ! [[ "$N" =~ ^[0-9]+$ ]] || [ "$N" -lt 1 ]; then
    echo "Error: num_processes must be a positive integer" >&2
    exit 1
fi

RANDOM=$SEED                      # fixed seed -> reproducible datasets
OUT="data/processes_random.csv"
echo "pid,arrival,burst,priority" > "$OUT"
for i in $(seq 1 "$N"); do
    echo "P$i,$((RANDOM % 10)),$((RANDOM % 12 + 1)),$((RANDOM % 5 + 1))" >> "$OUT"
done

PAGES="data/pages_random.txt"
: > "$PAGES"
for _ in $(seq 1 30); do printf "%d " $((RANDOM % 8)) >> "$PAGES"; done
echo >> "$PAGES"

echo "Generated $OUT ($N processes) and $PAGES (30 page references), seed=$SEED"
