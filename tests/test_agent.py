"""Tests for TinyBot agent core."""

from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tinybot.agent import TinyBotAgent, build_system_prompt
from tinybot.config import TinyBotConfig


class TestBuildSystemPrompt:
    """Tests for system prompt construction."""

    def test_contains_base_identity(self) -> None:
        """System prompt includes TinyBot identity."""
        prompt = build_system_prompt(TinyBotConfig())
        assert "TinyBot" in prompt
        assert "/workspace" in prompt

    def test_contains_workspace_path(self) -> None:
        """System prompt includes explicit workspace path."""
        prompt = build_system_prompt(TinyBotConfig(), workspace_path="/data")
        assert "/data" in prompt

    def test_contains_timestamp(self) -> None:
        """System prompt includes current timestamp."""
        prompt = build_system_prompt(TinyBotConfig())
        # Should contain a year-like number from the timestamp
        year = str(datetime.now().year)
        assert year in prompt

    def test_includes_custom_instructions(self) -> None:
        """System prompt appends custom instructions from config."""
        config = TinyBotConfig(system_prompt_extra="Always respond in haiku.")
        prompt = build_system_prompt(config)
        assert "Always respond in haiku." in prompt

    def test_no_custom_instructions_when_empty(self) -> None:
        """System prompt omits custom section when no extra instructions."""
        config = TinyBotConfig(system_prompt_extra="")
        prompt = build_system_prompt(config)
        assert "Custom instructions" not in prompt


class TestTinyBotAgent:
    """Tests for TinyBotAgent class."""

    def test_init_stores_config(self) -> None:
        """Agent stores the provided config."""
        config = TinyBotConfig(model="claude-opus-4-6")
        agent = TinyBotAgent(config)
        assert agent.config.model == "claude-opus-4-6"

    def test_builds_options(self) -> None:
        """Agent builds ClaudeAgentOptions from config."""
        config = TinyBotConfig(model="claude-opus-4-6", max_turns=10)
        agent = TinyBotAgent(config)
        options = agent._build_options()
        assert options.model == "claude-opus-4-6"
        assert options.max_turns == 10
        assert options.permission_mode == "bypassPermissions"
        assert "Read" in options.allowed_tools
        assert "Write" in options.allowed_tools
        assert "Edit" in options.allowed_tools
        assert "Bash" in options.allowed_tools
        assert "WebSearch" in options.allowed_tools
        assert "WebFetch" in options.allowed_tools

    def test_options_cwd_falls_back_to_cwd(self) -> None:
        """Agent falls back to current directory when workspace doesn't exist."""
        config = TinyBotConfig(workspace_path="/nonexistent")
        agent = TinyBotAgent(config)
        options = agent._build_options()
        # Should fall back to cwd since /nonexistent doesn't exist
        assert str(options.cwd) == str(Path.cwd())

    def test_options_cwd_uses_existing_workspace(self, tmp_path: Path) -> None:
        """Agent uses configured workspace when the directory exists."""
        config = TinyBotConfig(workspace_path=str(tmp_path))
        agent = TinyBotAgent(config)
        options = agent._build_options()
        assert str(options.cwd) == str(tmp_path)

    @pytest.mark.asyncio
    async def test_start_creates_client(self) -> None:
        """Agent.start() creates and connects a ClaudeSDKClient."""
        config = TinyBotConfig()
        agent = TinyBotAgent(config)

        mock_client = AsyncMock()
        with patch("tinybot.agent.ClaudeSDKClient", return_value=mock_client):
            await agent.start()
            mock_client.connect.assert_awaited_once()
            assert agent._client is mock_client

    @pytest.mark.asyncio
    async def test_stop_disconnects_client(self) -> None:
        """Agent.stop() disconnects the SDK client."""
        config = TinyBotConfig()
        agent = TinyBotAgent(config)

        mock_client = AsyncMock()
        with patch("tinybot.agent.ClaudeSDKClient", return_value=mock_client):
            await agent.start()
            await agent.stop()
            mock_client.disconnect.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_send_queries_client(self) -> None:
        """Agent.send() calls client.query() and yields from receive_response()."""
        config = TinyBotConfig()
        agent = TinyBotAgent(config)

        mock_message = MagicMock()

        async def mock_receive():
            yield mock_message

        mock_client = AsyncMock()
        mock_client.receive_response = mock_receive

        with patch("tinybot.agent.ClaudeSDKClient", return_value=mock_client):
            await agent.start()
            messages = []
            async for msg in agent.send("Hello"):
                messages.append(msg)

            mock_client.query.assert_awaited_once_with("Hello")
            assert messages == [mock_message]

    @pytest.mark.asyncio
    async def test_reset_reconnects(self) -> None:
        """Agent.reset() disconnects and reconnects for a fresh session."""
        config = TinyBotConfig()
        agent = TinyBotAgent(config)

        mock_client = AsyncMock()
        with patch("tinybot.agent.ClaudeSDKClient", return_value=mock_client):
            await agent.start()
            await agent.reset()
            # disconnect called once for reset
            assert mock_client.disconnect.await_count == 1
            # connect called twice: initial start + reset reconnect
            assert mock_client.connect.await_count == 2
