#!/usr/bin/env bash
# Pack logs/ and output/ into a time-stamped archive.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p archive logs output
STAMP="$(date +%Y%m%d_%H%M%S)"
FILE="archive/miniOS_results_${STAMP}.tar.gz"
tar -czf "$FILE" logs output
echo "Archive created: $FILE ($(du -h "$FILE" | cut -f1))"
