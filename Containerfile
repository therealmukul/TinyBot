FROM python:3.12-slim

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl nodejs npm \
    && rm -rf /var/lib/apt/lists/*

# Install Claude Code CLI (required by claude-agent-sdk)
RUN npm install -g @anthropic-ai/claude-code

# Install TinyBot
WORKDIR /app
COPY pyproject.toml .
COPY src/ src/
COPY config/ config/
RUN pip install --no-cache-dir .

# Workspace mount point
RUN mkdir -p /workspace
WORKDIR /workspace

ENTRYPOINT ["python", "-m", "tinybot"]
