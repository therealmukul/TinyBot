"""Tests for TinyBot CLI entry point argument parsing."""

from tinybot.__main__ import parse_args


class TestParseArgs:
    """Tests for CLI argument parsing."""

    def test_default_mode_is_interactive(self) -> None:
        """No arguments means interactive mode."""
        args = parse_args([])
        assert args.once is None
        assert args.daemon is False

    def test_once_mode(self) -> None:
        """--once flag captures the prompt string."""
        args = parse_args(["--once", "List all files"])
        assert args.once == "List all files"
        assert args.daemon is False

    def test_daemon_mode(self) -> None:
        """--daemon flag enables daemon mode."""
        args = parse_args(["--daemon"])
        assert args.daemon is True
        assert args.once is None

    def test_custom_config_path(self) -> None:
        """--config sets a custom config file path."""
        args = parse_args(["--config", "/path/to/config.yaml"])
        assert args.config == "/path/to/config.yaml"

    def test_default_config_path(self) -> None:
        """Default config path points to config/default.yaml."""
        args = parse_args([])
        assert "default.yaml" in args.config
