#!/usr/bin/env bash
# Run every module on every dataset, save the trace, then archive results.
# Usage: bash scripts/batch_run.sh
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p output logs

python3 main.py --batch --data data 2>&1 | tee output/batch_trace.txt
bash scripts/archive_results.sh
