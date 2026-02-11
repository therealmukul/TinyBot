#!/bin/bash
# Run TinyBot as a long-running daemon
set -euo pipefail

WORKSPACE="${TINYBOT_WORKSPACE:-$HOME/tinybot-workspace}"
mkdir -p "$WORKSPACE"

container run -d \
  --name tinybot \
  -v "$WORKSPACE:/workspace" \
  -e ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" \
  tinybot:latest --daemon
