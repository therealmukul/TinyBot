#!/bin/bash
# Open an interactive shell into the running TinyBot container
set -euo pipefail

container exec -it tinybot /bin/bash
