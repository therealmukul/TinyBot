# Project Spec: TinyBot — A Lightweight Personal AI Agent

## Overview

TinyBot is a stripped-down, Python-native personal AI agent inspired by OpenClaw. It uses the **Claude Agent SDK** (`claude-agent-sdk`) as its core, runs inside an **Apple Container** (lightweight Linux micro-VM on macOS), and is fully controlled by its owner. The codebase is intentionally simple, understandable, and iteratively improvable.

**Philosophy:** Own every line. No magic. No framework bloat. A thin orchestration layer around the Claude Agent SDK that you can read end-to-end in an afternoon.

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Apple Container                    │
│              (Isolated Linux micro-VM)               │
│                                                      │
│  ┌───────────────────────────────────────────────┐  │
│  │              TinyBot Python App               │  │
│  │                                                │  │
│  │  ┌─────────────┐    ┌──────────────────────┐  │  │
│  │  │  Interfaces  │    │   Agent Core         │  │  │
│  │  │  ─────────── │    │   ──────────         │  │  │
│  │  │  • CLI REPL  │───▶│   • Claude Agent SDK │  │  │
│  │  │  • WhatsApp* │    │   • Tool Registry    │  │  │
│  │  └─────────────┘    │   • Config Manager   │  │  │
│  │                      └──────────────────────┘  │  │
│  │                              │                  │  │
│  │                      ┌──────────────────────┐  │  │
│  │                      │   Built-in Tools     │  │  │
│  │                      │   ────────────       │  │  │
│  │                      │   • File ops         │  │  │
│  │                      │   • Shell exec       │  │  │
│  │                      │   • Web search       │  │  │
│  │                      └──────────────────────┘  │  │
│  └───────────────────────────────────────────────┘  │
│                         │                            │
│              ┌──────────────────────┐                │
│              │  /workspace (mount)  │                │
│              │  Shared with host    │                │
│              └──────────────────────┘                │
└─────────────────────────────────────────────────────┘
```

**Key insight:** The Apple Container provides VM-level isolation per container. The agent runs with full auto-approve permissions *inside* the container, but can only access the host filesystem through an explicitly mounted `/workspace` volume. This gives OpenClaw-style autonomy with strong security boundaries — no `dangerously-skip-permissions` risk.

---

## Tech Stack

| Component | Choice | Rationale |
|---|---|---|
| Language | Python 3.12+ | Owner's preference, Claude Agent SDK has first-class Python support |
| Agent Engine | `claude-agent-sdk` (PyPI) | Official Anthropic SDK, wraps Claude Code CLI, provides agent loop, tools, hooks, MCP |
| Container Runtime | Apple Container CLI (`container`) | Native macOS, VM-per-container isolation, OCI-compliant, Apple Silicon optimized |
| Interface (v1) | CLI REPL | Simplest possible interface, immediate feedback loop |
| Interface (v2) | WhatsApp | Deferred — designed for but not implemented in v1 |
| Memory | None (v1) | Deferred — architecture supports adding SQLite/vector DB later |
| Config | YAML + env vars | Simple, human-readable, no database needed |

---

## Project Structure

```
tinybot/
├── CLAUDE.md                  # Claude Code project instructions
├── pyproject.toml             # Project config, dependencies
├── README.md
├── Containerfile              # OCI container image definition
├── scripts/
│   ├── build.sh               # Build the container image
│   ├── run.sh                 # Run TinyBot in Apple Container (daemon mode)
│   └── shell.sh               # Interactive shell into running container
├── config/
│   ├── default.yaml           # Default configuration
│   └── example.env            # Example environment variables (API keys)
├── src/
│   └── tinybot/
│       ├── __init__.py
│       ├── __main__.py        # Entry point: `python -m tinybot`
│       ├── agent.py           # Core agent setup using Claude Agent SDK
│       ├── config.py          # Config loading (YAML + env)
│       ├── cli.py             # CLI REPL interface
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── filesystem.py  # File read/write/list/search
│       │   ├── shell.py       # Shell command execution
│       │   └── web.py         # Web search and fetch
│       └── interfaces/
│           ├── __init__.py
│           ├── base.py        # Abstract interface class
│           └── cli_interface.py
└── tests/
    ├── test_agent.py
    ├── test_config.py
    └── test_tools.py
```

---

## Component Specifications

### 1. Entry Point (`__main__.py`)

```
python -m tinybot              # Interactive CLI REPL (default)
python -m tinybot --daemon     # Long-running daemon mode
python -m tinybot --once "do something"  # One-shot mode, exit after completion
```

- Parses CLI args (use `argparse`, no heavy framework)
- Loads config from `config/default.yaml` and env vars
- Initializes the agent and selected interface
- Runs the event loop

### 2. Agent Core (`agent.py`)

This is the heart of TinyBot. It wraps `ClaudeSDKClient` from the Claude Agent SDK.

**Responsibilities:**
- Initialize a `ClaudeSDKClient` session with the configured system prompt, tools, and permissions
- Use `permission_mode='dangerouslySkipPermissions'` (safe because we're inside the container)
- Register all tools from `tools/` as custom MCP tools using the `@tool` decorator
- Provide a `send(message: str) -> AsyncIterator[Message]` method that interfaces call
- Handle multi-turn conversation state via `ClaudeSDKClient` session management
- Stream responses back to the calling interface

**System prompt structure:**
```
You are TinyBot, a personal AI assistant running inside an isolated Linux container.
You have access to the following workspace: /workspace
You can read, write, and execute files within this workspace.
You can run shell commands.
You can search the web.

Current time: {timestamp}
Working directory: /workspace

{user_custom_instructions from config}
```

**Key SDK patterns to use:**

```python
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

async with ClaudeSDKClient(options=ClaudeAgentOptions(
    system_prompt=system_prompt,
    permission_mode='dangerouslySkipPermissions',
    allowed_tools=["Read", "Write", "Edit", "Bash", "WebSearch", "WebFetch"],
    cwd="/workspace",
)) as client:
    await client.query(user_message)
    async for msg in client.receive_messages():
        yield msg
```

### 3. Tools

Tools extend the agent's capabilities. For v1, we use the Claude Agent SDK's **built-in tools** (Read, Write, Edit, Bash, WebSearch, WebFetch) rather than reimplementing them. The `tools/` directory is scaffolded for **custom** MCP tools to be added later.

**v1 Built-in Tools (from Claude Agent SDK):**
- `Read` — Read file contents
- `Write` — Create/overwrite files
- `Edit` — Surgical string replacement in files
- `Bash` — Execute shell commands with output capture
- `WebSearch` — Search the web (requires API key or subscription auth)
- `WebFetch` — Fetch and extract content from URLs

**Custom Tool Template (for future use):**

```python
# src/tinybot/tools/example.py
from claude_agent_sdk import tool

@tool
def check_calendar(date: str) -> str:
    """Check calendar events for a given date.
    
    Args:
        date: Date in YYYY-MM-DD format
    
    Returns:
        Summary of events for that date
    """
    # Implementation here
    return "No events found"
```

Custom tools defined with `@tool` are automatically registered as in-process MCP servers — no separate server process needed.

### 4. CLI Interface (`cli_interface.py`)

A simple async REPL that:
- Reads user input via `prompt_toolkit` (for readline-style editing, history, multiline)
- Passes messages to `agent.send()`
- Streams and renders responses in the terminal
- Supports special commands:
  - `/quit` or `/exit` — exit
  - `/clear` — clear conversation history (start new session)
  - `/config` — show current config
  - `/tools` — list available tools
- Renders tool usage inline (shows when Claude is reading files, running commands, etc.)
- Uses `rich` for terminal formatting (markdown rendering, syntax highlighting, spinners)

### 5. Configuration (`config.py`)

**`config/default.yaml`:**
```yaml
# TinyBot Configuration
agent:
  model: "claude-sonnet-4-5-20250929"  # or claude-opus-4-6 for max capability
  system_prompt_extra: ""  # Appended to base system prompt
  max_turns: 50  # Max agent loop iterations per query

interface:
  type: cli  # cli | whatsapp (future)
  
container:
  workspace_path: /workspace  # Mount point inside container

# Future: memory, whatsapp, scheduled tasks, etc.
```

**Environment variables (take precedence over YAML):**
```
ANTHROPIC_API_KEY=sk-ant-...       # Required
TINYBOT_MODEL=claude-sonnet-4-5-20250929
TINYBOT_CONFIG_PATH=/path/to/config.yaml
```

### 6. Container Setup

**`Containerfile`:**
```dockerfile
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
RUN pip install --no-cache-dir .

# Workspace mount point
RUN mkdir /workspace
WORKDIR /workspace

ENTRYPOINT ["python", "-m", "tinybot"]
```

**`scripts/build.sh`:**
```bash
#!/bin/bash
# Build the TinyBot container image using Apple Container CLI
container build --tag tinybot:latest .
```

**`scripts/run.sh`:**
```bash
#!/bin/bash
# Run TinyBot interactively in Apple Container
# Mounts ~/tinybot-workspace as /workspace inside the container
WORKSPACE="${TINYBOT_WORKSPACE:-$HOME/tinybot-workspace}"
mkdir -p "$WORKSPACE"

container run -it \
  -v "$WORKSPACE:/workspace" \
  -e ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" \
  tinybot:latest "$@"
```

**`scripts/run-daemon.sh`:**
```bash
#!/bin/bash
# Run TinyBot as a long-running daemon
WORKSPACE="${TINYBOT_WORKSPACE:-$HOME/tinybot-workspace}"
mkdir -p "$WORKSPACE"

container run -d \
  --name tinybot \
  -v "$WORKSPACE:/workspace" \
  -e ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" \
  tinybot:latest --daemon
```

---

## Dependencies (pyproject.toml)

```toml
[project]
name = "tinybot"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "claude-agent-sdk>=0.1.30",
    "pyyaml>=6.0",
    "prompt-toolkit>=3.0",
    "rich>=13.0",
    "anyio>=4.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "ruff>=0.4",
]

[project.scripts]
tinybot = "tinybot.__main__:main"

[tool.ruff]
line-length = 100
target-version = "py312"
```

---

## Security Model

The Apple Container is the primary security boundary:

1. **Filesystem isolation:** The container runs in its own micro-VM. Only the explicitly mounted `/workspace` volume is shared with the host. The agent cannot access `~/Documents`, `~/.ssh`, or anything else.
2. **Network isolation:** The container has its own network stack. Outbound access is permitted (needed for Claude API, web search), but no inbound access to host services unless explicitly configured.
3. **Auto-approve is safe:** Because the blast radius is limited to `/workspace` + the disposable container filesystem, `dangerouslySkipPermissions` is a reasonable default. The container can be destroyed and recreated at any time.
4. **API key handling:** The Anthropic API key is passed as an environment variable at container launch, never baked into the image.

---

## Execution Modes

### Interactive CLI (default)
```bash
./scripts/run.sh
# Drops into REPL inside the container
> Hello, what files are in my workspace?
```

### One-shot
```bash
./scripts/run.sh --once "List all Python files in /workspace and summarize what each does"
```

### Daemon
```bash
./scripts/run-daemon.sh
# Container runs in background
# Future: WhatsApp/Telegram connects to this daemon
```

---

## Implementation Plan (Phases)

### Phase 1: Foundation (start here)
- [ ] Project scaffolding (directory structure, pyproject.toml, CLAUDE.md)
- [ ] Config loading from YAML + env vars
- [ ] Agent core wrapping `ClaudeSDKClient` with built-in tools
- [ ] CLI REPL with streaming responses and tool-use display
- [ ] Containerfile and build/run scripts
- [ ] Basic tests
- [ ] README with setup instructions

**Exit criteria:** Can run `./scripts/run.sh`, ask questions, read/write files in `/workspace`, run shell commands, and search the web — all inside the Apple Container.

### Phase 2: Polish
- [ ] Conversation history display and `/clear` command
- [ ] `/tools` command to list available tools
- [ ] Error handling and graceful degradation (API errors, network issues)
- [ ] Configurable model selection
- [ ] Custom system prompt instructions from config
- [ ] Add `--once` mode for scripting

### Phase 3: WhatsApp Interface
- [ ] Abstract interface base class
- [ ] WhatsApp integration (approach TBD — Twilio or Baileys)
- [ ] Message queue between WhatsApp webhook and agent
- [ ] Daemon mode with WhatsApp listener
- [ ] Port forwarding or tunnel for webhook (ngrok or Cloudflare Tunnel)

### Phase 4: Memory & Persistence
- [ ] Conversation logging to disk
- [ ] Simple key-value memory (SQLite)
- [ ] Memory injection into system prompt
- [ ] Memory management commands (`/remember`, `/forget`, `/memories`)
- [ ] Optional: vector search for semantic memory retrieval

### Phase 5: Extensions
- [ ] Custom MCP tool examples (calendar, email, etc.)
- [ ] Scheduled tasks / cron-like functionality
- [ ] Multi-agent delegation (using SDK's `SubAgent` tool)
- [ ] Hooks for safety validation on tool calls
- [ ] Skills system (directory-based, like OpenClaw)

---

## CLAUDE.md (for Claude Code)

This file goes at the project root and tells Claude Code how to work on this project:

```markdown
# TinyBot — Claude Code Project Instructions

## What this project is
TinyBot is a personal AI agent that runs inside an Apple Container. It uses the Claude Agent SDK (`claude-agent-sdk`) to provide an autonomous assistant with file, shell, and web capabilities.

## Tech stack
- Python 3.12+, async throughout (anyio)
- Claude Agent SDK for the agent loop and tools
- prompt-toolkit + rich for CLI interface
- PyYAML for configuration
- Apple Container CLI for containerized execution

## Code style
- Use ruff for linting (line-length=100, target py312)
- Type hints on all function signatures
- Docstrings on all public functions (Google style)
- Async by default — use `async def` unless synchronous is clearly simpler
- Keep files small — split if a file exceeds ~200 lines
- No classes unless state management genuinely requires them; prefer functions and dataclasses

## Project structure
- `src/tinybot/` — all source code
- `src/tinybot/agent.py` — core agent logic, thin wrapper around ClaudeSDKClient
- `src/tinybot/tools/` — custom MCP tools (v1 uses built-in SDK tools)
- `src/tinybot/interfaces/` — CLI, future WhatsApp
- `config/` — YAML config files
- `scripts/` — container build and run scripts
- `tests/` — pytest tests

## Key constraints
- The app runs INSIDE an Apple Container (Linux micro-VM). Containerfile uses python:3.12-slim as base.
- The Claude Code CLI must be installed in the container (npm dependency).
- /workspace is the shared volume with the host — all user-facing file operations target this directory.
- Permission mode is dangerouslySkipPermissions — safe because container isolation.
- No memory system in v1. Design for it but don't implement it.

## Testing
- Run tests with: `pytest tests/`
- Test config loading, agent initialization, CLI parsing
- Mock the Claude Agent SDK for unit tests (don't make real API calls in tests)

## When adding features
1. Keep the agent.py wrapper thin — leverage Claude Agent SDK's built-in capabilities
2. New tools go in src/tinybot/tools/ using the @tool decorator
3. New interfaces go in src/tinybot/interfaces/ inheriting from base
4. Update config/default.yaml with any new settings
5. Update the Containerfile if new system dependencies are needed
```

---

## Design Decisions & Rationale

**Why Claude Agent SDK instead of raw Anthropic API?**
The Agent SDK provides the complete agent loop (tool execution, multi-turn, streaming, sub-agents) that we'd otherwise have to build from scratch. It's what powers Claude Code itself. Using `query()` and `ClaudeSDKClient` gives us all of that for free while keeping our code as a thin orchestration layer.

**Why Apple Container instead of Docker?**
Apple Container gives VM-per-container isolation (each container is a lightweight Linux VM, not just a namespace). It's native to macOS, optimized for Apple Silicon, OCI-compliant (so all standard images work), and doesn't require Docker Desktop. The security isolation is stronger than Docker's shared-kernel model.

**Why auto-approve permissions?**
The whole point of a personal agent is autonomy. The Apple Container provides the safety boundary — the agent can do anything *inside the container* but can only affect the host through the mounted `/workspace`. This is strictly safer than OpenClaw's approach of running `dangerously-skip-permissions` on bare metal.

**Why no memory in v1?**
Memory adds significant complexity (storage, retrieval, relevance scoring, prompt injection). Starting without it keeps v1 focused on getting the core agent loop right. The architecture supports adding it in Phase 4 without restructuring.

**Why built-in SDK tools instead of custom tools for v1?**
The Claude Agent SDK's built-in tools (Read, Write, Edit, Bash, WebSearch, WebFetch) are battle-tested and already do exactly what we need. Custom tools via `@tool` are scaffolded for Phase 5 when we add integrations.
