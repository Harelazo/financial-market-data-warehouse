#!/bin/bash

# macOS launchd setup:
# Enable automatic scheduling:
# launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
#
# Disable automatic scheduling:
# launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
#
# Run the scheduled job immediately:
# launchctl kickstart -k gui/$(id -u)/com.financialmarket.pipeline
#
# Check scheduler status:
# launchctl print gui/$(id -u)/com.financialmarket.pipeline

export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

set -e
set -o pipefail



#!/bin/bash
export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
set -e
set -o pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

LOG_DIR="$PROJECT_ROOT/logs"
LOG_FILE="$LOG_DIR/scheduled_pipeline.log"

mkdir -p "$LOG_DIR"

LOCK_DIR="/tmp/financial_market_data_warehouse.lock"

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  echo "$(date -u +"%Y-%m-%dT%H:%M:%SZ") | Scheduled pipeline skipped: another run is already in progress."
  exit 0
fi

trap 'rmdir "$LOCK_DIR"' EXIT

set -a
source .env
set +a

echo "$(date -u +"%Y-%m-%dT%H:%M:%SZ") | Scheduled pipeline started." \
  | tee -a "$LOG_FILE"

docker compose run --rm pipeline \
  python -m src.main $SCHEDULED_SYMBOLS --start-date "$SCHEDULED_START_DATE" \
  2>&1 | tee -a "$LOG_FILE"

echo "$(date -u +"%Y-%m-%dT%H:%M:%SZ") | Scheduled pipeline completed successfully." \
  | tee -a "$LOG_FILE"