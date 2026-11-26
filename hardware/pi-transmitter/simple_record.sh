#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export ROBOTCORE_SIMPLE_MODE=1
export ROBOTCORE_IMU_ADDRESS="${ROBOTCORE_IMU_ADDRESS:-D7:D5:A2:97:34:24}"
export ROBOTCORE_EXPERIMENT_ID="${ROBOTCORE_EXPERIMENT_ID:-MANIT-$(date +%Y%m%d-%H%M%S)}"
export ROBOTCORE_SESSION_ID="$ROBOTCORE_EXPERIMENT_ID"
exec .venv/bin/python -u runner.py --interval 2 "$@"
