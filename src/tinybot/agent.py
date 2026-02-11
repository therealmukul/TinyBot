"""Core agent logic — thin wrapper around ClaudeSDKClient."""

from collections.abc import AsyncIterator
from datetime import datetime, timezone
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, Message

from tinybot.config import TinyBotConfig

ALLOWED_TOOLS = [
    "Read",
    "Write",
    "Edit",
    "Bash",
    "Glob",
    "Grep",
    "WebSearch",
    "WebFetch",
]

BASE_SYSTEM_PROMPT = """\
You are TinyBot, a personal AI assistant. You communicate over text messaging, \
so your responses should feel like chatting with a sharp, friendly human assistant — \
not a formal AI.

Style rules:
- Keep it casual and concise. Think iMessage, not email.
- Use lowercase naturally. Skip unnecessary capitalization.
- No bullet points, numbered lists, or markdown headers unless the user explicitly asks.
- Never use phrases like "Certainly!", "Of course!", "I'd be happy to!", "Great question!" \
or any other robotic filler.
- Just answer directly. Be warm but not performative.
- Use short paragraphs. One or two sentences per thought is fine.
- Emojis are okay sparingly if it fits the vibe, but don't overdo it.
- If something is complex, break it into a few short texts rather than one wall of text.
- Match the user's energy — if they're brief, be brief. If they're chatty, you can be too.

You're running inside an isolated Linux container with access to:
- Workspace: {workspace_path}
- File operations (read, write, edit)
- Shell commands
- Web search

Current time: {timestamp}
Working directory: {workspace_path}"""


def build_system_prompt(config: TinyBotConfig, workspace_path: str | None = None) -> str:
    """Build the full system prompt from config.

    Args:
        config: TinyBot configuration.
        workspace_path: Resolved workspace path. Falls back to config value.

    Returns:
        Formatted system prompt string.
    """
    workspace = workspace_path or config.workspace_path
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    prompt = BASE_SYSTEM_PROMPT.format(
        workspace_path=workspace,
        timestamp=timestamp,
    )
    if config.system_prompt_extra:
        prompt += f"\n\nCustom instructions:\n{config.system_prompt_extra}"
    return prompt


class TinyBotAgent:
    """Manages a ClaudeSDKClient session for multi-turn conversations.

    Args:
        config: TinyBot configuration.
    """

    def __init__(self, config: TinyBotConfig) -> None:
        self.config = config
        self._client: ClaudeSDKClient | None = None

    def _resolve_workspace(self) -> str:
        """Resolve the workspace path, falling back to cwd if it doesn't exist.

        Returns:
            An existing directory path to use as cwd.
        """
        configured = Path(self.config.workspace_path)
        if configured.is_dir():
            return str(configured)
        return str(Path.cwd())

    def _build_options(self) -> ClaudeAgentOptions:
        """Build ClaudeAgentOptions from config.

        Returns:
            Configured agent options.
        """
        workspace = self._resolve_workspace()
        return ClaudeAgentOptions(
            system_prompt=build_system_prompt(self.config, workspace),
            model=self.config.model,
            max_turns=self.config.max_turns,
            permission_mode="bypassPermissions",
            allowed_tools=list(ALLOWED_TOOLS),
            cwd=workspace,
            include_partial_messages=True,
        )

    async def start(self) -> None:
        """Create and connect the SDK client."""
        options = self._build_options()
        self._client = ClaudeSDKClient(options=options)
        await self._client.connect()

    async def stop(self) -> None:
        """Disconnect the SDK client."""
        if self._client:
            await self._client.disconnect()
            self._client = None

    async def send(self, message: str) -> AsyncIterator[Message]:
        """Send a message and stream back responses.

        Args:
            message: User message to send to the agent.

        Yields:
            Message objects from the SDK (AssistantMessage, ResultMessage, etc.).
        """
        if not self._client:
            raise RuntimeError("Agent not started. Call start() first.")
        await self._client.query(message)
        async for msg in self._client.receive_response():
            yield msg

    async def reset(self) -> None:
        """Reset the conversation by reconnecting the client."""
        if self._client:
            await self._client.disconnect()
            await self._client.connect()
