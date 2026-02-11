#!/bin/bash
# Open an interactive shell into the running TinyBot container
set -euo pipefail

docker exec -it tinybot /bin/bash
