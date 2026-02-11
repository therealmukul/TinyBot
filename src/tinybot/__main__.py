"""Entry point for TinyBot: python -m tinybot."""

import argparse
import asyncio
import sys
from pathlib import Path

from tinybot.agent import TinyBotAgent
from tinybot.config import load_config
from tinybot.interfaces.cli_interface import CLIInterface

DEFAULT_CONFIG = str(Path(__file__).resolve().parent.parent.parent / "config" / "default.yaml")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Argument list (defaults to sys.argv[1:]).

    Returns:
        Parsed arguments namespace.
    """
    parser = argparse.ArgumentParser(
        prog="tinybot",
        description="TinyBot — A lightweight personal AI agent",
    )
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG,
        help="Path to YAML config file",
    )
    parser.add_argument(
        "--once",
        metavar="PROMPT",
        help="One-shot mode: run a single prompt and exit",
    )
    parser.add_argument(
        "--daemon",
        action="store_true",
        help="Run in daemon mode (long-running background process)",
    )
    return parser.parse_args(argv if argv is not None else sys.argv[1:])


async def run_once(agent: TinyBotAgent, prompt: str) -> None:
    """Run a single prompt and print the response.

    Args:
        agent: Initialized TinyBot agent.
        prompt: The user prompt to execute.
    """
    from claude_agent_sdk.types import StreamEvent

    streaming = False
    await agent.start()
    try:
        async for msg in agent.send(prompt):
            if isinstance(msg, StreamEvent):
                event = msg.event
                if event.get("type") == "content_block_delta":
                    delta = event.get("delta", {})
                    if delta.get("type") == "text_delta":
                        sys.stdout.write(delta.get("text", ""))
                        sys.stdout.flush()
                        streaming = True
                elif event.get("type") == "content_block_stop" and streaming:
                    sys.stdout.write("\n")
                    sys.stdout.flush()
                    streaming = False
        if streaming:
            sys.stdout.write("\n")
            sys.stdout.flush()
    finally:
        await agent.stop()


async def async_main() -> None:
    """Async entry point."""
    args = parse_args()
    config = load_config(Path(args.config))
    agent = TinyBotAgent(config)

    if args.once:
        await run_once(agent, args.once)
    elif args.daemon:
        print("Daemon mode not yet implemented.", file=sys.stderr)
        sys.exit(1)
    else:
        interface = CLIInterface(agent)
        await interface.run()


def main() -> None:
    """Synchronous entry point for console_scripts."""
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
