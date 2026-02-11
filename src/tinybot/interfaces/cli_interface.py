"""CLI REPL interface for TinyBot."""

import json
import sys

from claude_agent_sdk import AssistantMessage, ResultMessage, ToolUseBlock, UserMessage
from claude_agent_sdk.types import StreamEvent, ToolResultBlock
from prompt_toolkit import PromptSession
from prompt_toolkit.history import InMemoryHistory
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

from tinybot.agent import TinyBotAgent
from tinybot.interfaces.base import BaseInterface

WELCOME_MESSAGE = """\
[bold cyan]TinyBot[/bold cyan] — Personal AI Agent
Type your message and press Enter. Commands: /quit, /clear, /config, /tools, /debug
"""

MAX_DEBUG_RESULT_LEN = 500


class CLIInterface(BaseInterface):
    """Interactive CLI REPL using prompt_toolkit and rich.

    Args:
        agent: The TinyBot agent instance.
    """

    def __init__(self, agent: TinyBotAgent) -> None:
        super().__init__(agent)
        self.console = Console()
        self.session: PromptSession[str] = PromptSession(history=InMemoryHistory())
        self.debug = agent.config.debug

    async def run(self) -> None:
        """Run the interactive REPL loop."""
        self.console.print(WELCOME_MESSAGE)

        await self.agent.start()
        try:
            await self._repl_loop()
        finally:
            await self.agent.stop()

    async def _repl_loop(self) -> None:
        """Main read-eval-print loop."""
        while True:
            try:
                user_input = await self.session.prompt_async("you> ")
            except (EOFError, KeyboardInterrupt):
                self.console.print("\n[dim]Goodbye![/dim]")
                break

            user_input = user_input.strip()
            if not user_input:
                continue

            if await self._handle_command(user_input):
                continue

            await self._process_message(user_input)

    async def _handle_command(self, text: str) -> bool:
        """Handle slash commands. Returns True if a command was handled.

        Args:
            text: The user input text.

        Returns:
            True if input was a recognized command.
        """
        if text in ("/quit", "/exit"):
            raise EOFError
        if text == "/clear":
            await self.agent.reset()
            self.console.print("[dim]Conversation cleared.[/dim]")
            return True
        if text == "/config":
            self._show_config()
            return True
        if text == "/tools":
            self._show_tools()
            return True
        if text == "/debug":
            self.debug = not self.debug
            state = "on" if self.debug else "off"
            self.console.print(f"[dim]Debug mode {state}.[/dim]")
            return True
        return False

    async def _process_message(self, message: str) -> None:
        """Send a message to the agent and stream text token-by-token.

        Args:
            message: User message to send.
        """
        streaming = False

        try:
            async for msg in self.agent.send(message):
                if isinstance(msg, StreamEvent):
                    event = msg.event
                    event_type = event.get("type")
                    if event_type == "content_block_delta":
                        delta = event.get("delta", {})
                        if delta.get("type") == "text_delta":
                            text = delta.get("text", "")
                            if not streaming:
                                sys.stdout.write("\033[36mtinybot>\033[0m ")
                                streaming = True
                            sys.stdout.write(text)
                            sys.stdout.flush()
                    elif event_type == "content_block_stop":
                        if streaming:
                            sys.stdout.write("\n")
                            sys.stdout.flush()
                            streaming = False
                elif isinstance(msg, AssistantMessage):
                    if streaming:
                        sys.stdout.write("\n")
                        sys.stdout.flush()
                        streaming = False
                    for block in msg.content:
                        if isinstance(block, ToolUseBlock):
                            self.console.print(
                                f"  [dim]⚙ {block.name}[/dim]",
                                highlight=False,
                            )
                            if self.debug:
                                self._debug_tool_input(block)
                elif isinstance(msg, UserMessage):
                    if self.debug:
                        self._debug_tool_result(msg)
                elif isinstance(msg, ResultMessage):
                    if streaming:
                        sys.stdout.write("\n")
                        sys.stdout.flush()
                        streaming = False
                    if hasattr(msg, "total_cost_usd") and msg.total_cost_usd:
                        self.console.print(
                            f"  [dim]Cost: ${msg.total_cost_usd:.4f}[/dim]",
                            highlight=False,
                        )
        except Exception as e:
            if streaming:
                sys.stdout.write("\n")
                sys.stdout.flush()
            self.console.print(f"[red]Error: {e}[/red]")

    def _debug_tool_input(self, block: ToolUseBlock) -> None:
        """Print tool call input in debug mode."""
        formatted = json.dumps(block.input, indent=2)
        self.console.print(
            Panel(
                Syntax(formatted, "json", theme="monokai"),
                title=f"[yellow]▶ {block.name}[/yellow] input",
                border_style="yellow",
                expand=False,
            )
        )

    def _debug_tool_result(self, msg: UserMessage) -> None:
        """Print tool result in debug mode."""
        if not isinstance(msg.content, list):
            return
        for block in msg.content:
            if not isinstance(block, ToolResultBlock):
                continue
            content = block.content
            if content is None:
                text = "(no output)"
            elif isinstance(content, str):
                text = content
            else:
                text = json.dumps(content, indent=2)
            if len(text) > MAX_DEBUG_RESULT_LEN:
                text = text[:MAX_DEBUG_RESULT_LEN] + "\n…(truncated)"
            style = "red" if block.is_error else "green"
            label = "error" if block.is_error else "result"
            self.console.print(
                Panel(
                    text,
                    title=f"[{style}]◀ {label}[/{style}]",
                    border_style=style,
                    expand=False,
                )
            )

    def _show_config(self) -> None:
        """Display current configuration."""
        config = self.agent.config
        self.console.print(
            Panel(
                f"[bold]Model:[/bold] {config.model}\n"
                f"[bold]Max turns:[/bold] {config.max_turns}\n"
                f"[bold]Workspace:[/bold] {config.workspace_path}\n"
                f"[bold]Interface:[/bold] {config.interface_type}\n"
                f"[bold]Debug:[/bold] {self.debug}",
                title="Configuration",
                border_style="green",
            )
        )

    def _show_tools(self) -> None:
        """Display available tools."""
        from tinybot.agent import ALLOWED_TOOLS

        tools_text = "\n".join(f"• {t}" for t in ALLOWED_TOOLS)
        self.console.print(
            Panel(tools_text, title="Available Tools", border_style="blue")
        )
