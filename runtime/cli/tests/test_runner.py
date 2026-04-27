"""Tests for the CLI runner module."""

import asyncio
from pathlib import Path

import pytest

from runtime.cli.app.runner import AgentRunnerError, run_agent


def _write_echo_agent(path: Path, reply: str) -> None:
    """Write a minimal agent module that immediately returns *reply*."""
    path.write_text(
        f"async def run(prompt: str) -> str:\n    return {reply!r}\n",
        encoding="utf-8",
    )


class TestRunAgent:
    def test_run_minimal_agent(self, tmp_path: Path):
        module_path = tmp_path / "echo_agent.py"
        _write_echo_agent(module_path, "hello from agent")
        result = run_agent(module_path, "test prompt")
        assert result == "hello from agent"

    def test_missing_module_raises(self, tmp_path: Path):
        with pytest.raises(AgentRunnerError, match="Module not found"):
            run_agent(tmp_path / "nonexistent.py", "prompt")

    def test_module_without_run_raises(self, tmp_path: Path):
        module_path = tmp_path / "no_run.py"
        module_path.write_text("x = 1\n", encoding="utf-8")
        with pytest.raises(AgentRunnerError, match="run"):
            run_agent(module_path, "prompt")

    def test_prompt_passed_to_agent(self, tmp_path: Path):
        module_path = tmp_path / "reflect_agent.py"
        module_path.write_text(
            "async def run(prompt: str) -> str:\n    return f'received: {prompt}'\n",
            encoding="utf-8",
        )
        result = run_agent(module_path, "my test prompt")
        assert "my test prompt" in result
