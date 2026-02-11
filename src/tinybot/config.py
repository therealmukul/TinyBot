"""Configuration loading for TinyBot."""

import os
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class TinyBotConfig:
    """TinyBot configuration with sensible defaults."""

    model: str = "claude-opus-4-6"
    system_prompt_extra: str = ""
    max_turns: int = 50
    interface_type: str = "cli"
    workspace_path: str = "/workspace"
    debug: bool = False


def load_config(config_path: Path | None = None) -> TinyBotConfig:
    """Load config from YAML file with env var overrides.

    Args:
        config_path: Path to YAML config file. Uses defaults if file doesn't exist.

    Returns:
        Populated TinyBotConfig.
    """
    data: dict = {}
    if config_path and config_path.exists():
        with open(config_path) as f:
            data = yaml.safe_load(f) or {}

    agent = data.get("agent", {})
    interface = data.get("interface", {})
    container = data.get("container", {})

    config = TinyBotConfig(
        model=agent.get("model", TinyBotConfig.model),
        system_prompt_extra=agent.get("system_prompt_extra", TinyBotConfig.system_prompt_extra),
        max_turns=agent.get("max_turns", TinyBotConfig.max_turns),
        interface_type=interface.get("type", TinyBotConfig.interface_type),
        workspace_path=container.get("workspace_path", TinyBotConfig.workspace_path),
        debug=agent.get("debug", TinyBotConfig.debug),
    )

    # Env var overrides
    if env_model := os.environ.get("TINYBOT_MODEL"):
        config.model = env_model
    if env_turns := os.environ.get("TINYBOT_MAX_TURNS"):
        config.max_turns = int(env_turns)
    if env_workspace := os.environ.get("TINYBOT_WORKSPACE_PATH"):
        config.workspace_path = env_workspace
    if env_debug := os.environ.get("TINYBOT_DEBUG"):
        config.debug = env_debug.lower() in ("1", "true", "yes")

    return config
