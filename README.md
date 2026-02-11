# TinyBot

A lightweight personal AI agent that runs inside a Docker container. Thin Python wrapper around the [Claude Agent SDK](https://pypi.org/project/claude-agent-sdk/) — simple enough to read end-to-end in an afternoon.

## What it does

TinyBot gives you a conversational AI assistant with:

- File operations (read, write, edit)
- Shell command execution
- Web search and fetch
- All running inside an isolated container, so auto-approve permissions are safe

## Prerequisites

### Docker

TinyBot runs inside a Docker container. If you don't have Docker installed:

**macOS (Colima — lightweight, recommended):**

```bash
brew install docker colima
colima start
```

**macOS (Docker Desktop):**

Download from [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/) and follow the installer.

**Linux:**

```bash
# Ubuntu/Debian
sudo apt-get update && sudo apt-get install -y docker.io
sudo systemctl start docker

# Add yourself to the docker group (avoids needing sudo)
sudo usermod -aG docker $USER
```

Verify it works: `docker info`

### API key

You need an Anthropic API key. Set it in your shell:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## Quick start

### Local development (no Docker needed)

```bash
# Clone and set up
git clone <repo-url> && cd TinyBot
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Set your API key
export ANTHROPIC_API_KEY=sk-ant-...

# Run interactively
python -m tinybot
```

### With Docker

```bash
# Build the container image
./scripts/build.sh

# Run interactively (mounts ~/tinybot-workspace as /workspace)
./scripts/run.sh

# One-shot mode
./scripts/run.sh --once "List all files in /workspace"

# Daemon mode
./scripts/run-daemon.sh

# Shell into a running container
./scripts/shell.sh
```

## Usage

### Interactive mode (default)

```
you> what files are in my workspace?
tinybot> let me check...
  ⚙ Bash
tinybot> you've got a couple python scripts and a readme in there
you> /quit
```

### Commands

| Command  | Description                        |
|----------|------------------------------------|
| `/quit`  | Exit TinyBot                       |
| `/clear` | Clear conversation history         |
| `/config`| Show current configuration         |
| `/tools` | List available tools               |
| `/debug` | Toggle debug mode (tool call details) |

### One-shot mode

```bash
python -m tinybot --once "Summarize the files in /workspace"
```

## Configuration

Config is loaded from `config/default.yaml` with env var overrides.

```yaml
agent:
  model: "claude-opus-4-6"
  system_prompt_extra: ""
  max_turns: 50
  debug: false

interface:
  type: cli

container:
  workspace_path: /workspace
```

### Environment variables

| Variable               | Description                  |
|------------------------|------------------------------|
| `ANTHROPIC_API_KEY`    | Required. Your Anthropic key |
| `TINYBOT_MODEL`        | Override model               |
| `TINYBOT_MAX_TURNS`    | Override max turns           |
| `TINYBOT_WORKSPACE_PATH` | Override workspace path   |
| `TINYBOT_DEBUG`        | Enable debug mode (`1`/`true`) |
| `TINYBOT_CONFIG_PATH`  | Custom config file path      |

## Project structure

```
src/tinybot/
├── __main__.py        # Entry point (argparse, mode selection)
├── agent.py           # Core agent wrapping ClaudeSDKClient
├── config.py          # YAML + env var config loading
├── interfaces/
│   ├── base.py        # Abstract interface class
│   └── cli_interface.py  # CLI REPL (prompt_toolkit + rich)
└── tools/             # Custom MCP tools (scaffolded for future use)
```

## Development

```bash
# Run tests
pytest tests/

# Lint
ruff check src/ tests/
```

## Security model

The Docker container is the security boundary. TinyBot runs with full auto-approve permissions *inside* the container, but can only access the host through the mounted `/workspace` volume. The container can be destroyed and recreated at any time.
