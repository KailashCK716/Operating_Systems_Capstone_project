#!/usr/bin/env bash
# Entry point: checks the environment, prepares folders, starts MiniOS.
# Usage: bash run.sh            (interactive menu)
#        bash run.sh --batch    (non-interactive full run)
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is not installed." >&2
    exit 1
fi
if ! python3 -c "import matplotlib" 2>/dev/null; then
    echo "matplotlib not found. Install it with:"
    echo "    sudo apt install python3-matplotlib   (or: pip install matplotlib)"
    exit 1
fi
mkdir -p logs output data archive
exec python3 main.py "$@"
