#!/bin/bash
# Run TinyBot interactively in Apple Container
# Mounts ~/tinybot-workspace as /workspace inside the container
set -euo pipefail

WORKSPACE="${TINYBOT_WORKSPACE:-$HOME/tinybot-workspace}"
mkdir -p "$WORKSPACE"

container run -it \
  -v "$WORKSPACE:/workspace" \
  -e ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" \
  tinybot:latest "$@"
