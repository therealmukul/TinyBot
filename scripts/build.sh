#!/bin/bash
# Build the TinyBot container image
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

docker build --tag tinybot:latest -f "$PROJECT_DIR/Containerfile" "$PROJECT_DIR"
