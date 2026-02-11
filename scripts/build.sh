#!/bin/bash
# Build the TinyBot container image using Apple Container CLI
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

container build --tag tinybot:latest "$PROJECT_DIR"
