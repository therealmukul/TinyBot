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

## Development workflow
- Follow test driven development. Write test first, then implement, and iterate until all tests pass. Write additional tests if needed.