"""Tests for TinyBot configuration loading."""

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from tinybot.config import TinyBotConfig, load_config


@pytest.fixture
def sample_yaml(tmp_path: Path) -> Path:
    """Create a sample YAML config file."""
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """\
agent:
  model: "claude-sonnet-4-5-20250929"
  system_prompt_extra: "Be concise."
  max_turns: 30

interface:
  type: cli

container:
  workspace_path: /workspace
"""
    )
    return config_file


@pytest.fixture
def minimal_yaml(tmp_path: Path) -> Path:
    """Create a minimal YAML config file."""
    config_file = tmp_path / "config.yaml"
    config_file.write_text("agent:\n  model: claude-sonnet-4-5-20250929\n")
    return config_file


class TestLoadConfig:
    """Tests for load_config function."""

    def test_loads_from_yaml(self, sample_yaml: Path) -> None:
        """Config values are loaded from YAML file."""
        config = load_config(sample_yaml)
        assert config.model == "claude-sonnet-4-5-20250929"
        assert config.system_prompt_extra == "Be concise."
        assert config.max_turns == 30
        assert config.interface_type == "cli"
        assert config.workspace_path == "/workspace"

    def test_defaults_when_no_file(self, tmp_path: Path) -> None:
        """Missing config file returns defaults without error."""
        config = load_config(tmp_path / "nonexistent.yaml")
        assert config.model == "claude-opus-4-6"
        assert config.system_prompt_extra == ""
        assert config.max_turns == 50
        assert config.interface_type == "cli"
        assert config.workspace_path == "/workspace"

    def test_defaults_for_missing_keys(self, minimal_yaml: Path) -> None:
        """Missing YAML keys fall back to defaults."""
        config = load_config(minimal_yaml)
        assert config.system_prompt_extra == ""
        assert config.max_turns == 50
        assert config.interface_type == "cli"
        assert config.workspace_path == "/workspace"

    def test_env_var_overrides_model(self, sample_yaml: Path) -> None:
        """TINYBOT_MODEL env var overrides YAML model."""
        with patch.dict(os.environ, {"TINYBOT_MODEL": "claude-opus-4-6"}):
            config = load_config(sample_yaml)
        assert config.model == "claude-opus-4-6"

    def test_env_var_overrides_max_turns(self, sample_yaml: Path) -> None:
        """TINYBOT_MAX_TURNS env var overrides YAML max_turns."""
        with patch.dict(os.environ, {"TINYBOT_MAX_TURNS": "10"}):
            config = load_config(sample_yaml)
        assert config.max_turns == 10

    def test_env_var_overrides_workspace(self, sample_yaml: Path) -> None:
        """TINYBOT_WORKSPACE_PATH env var overrides YAML workspace."""
        with patch.dict(os.environ, {"TINYBOT_WORKSPACE_PATH": "/data"}):
            config = load_config(sample_yaml)
        assert config.workspace_path == "/data"

    def test_debug_defaults_to_false(self, sample_yaml: Path) -> None:
        """Debug is off by default when not in YAML."""
        config = load_config(sample_yaml)
        assert config.debug is False

    def test_debug_from_yaml(self, tmp_path: Path) -> None:
        """Debug can be enabled in YAML."""
        config_file = tmp_path / "config.yaml"
        config_file.write_text("agent:\n  debug: true\n")
        config = load_config(config_file)
        assert config.debug is True

    def test_env_var_overrides_debug(self, sample_yaml: Path) -> None:
        """TINYBOT_DEBUG env var overrides YAML."""
        with patch.dict(os.environ, {"TINYBOT_DEBUG": "1"}):
            config = load_config(sample_yaml)
        assert config.debug is True

    def test_env_var_debug_false(self, sample_yaml: Path) -> None:
        """TINYBOT_DEBUG=0 keeps debug off."""
        with patch.dict(os.environ, {"TINYBOT_DEBUG": "0"}):
            config = load_config(sample_yaml)
        assert config.debug is False


class TestTinyBotConfig:
    """Tests for TinyBotConfig dataclass."""

    def test_default_values(self) -> None:
        """Default config has sensible values."""
        config = TinyBotConfig()
        assert config.model == "claude-opus-4-6"
        assert config.max_turns == 50
        assert config.workspace_path == "/workspace"
        assert config.interface_type == "cli"
        assert config.system_prompt_extra == ""
        assert config.debug is False
