"""Runner: loads a transpiled agent module and invokes its run() coroutine."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path
from types import ModuleType


class AgentRunnerError(Exception):
    """Raised when the runner cannot load or invoke the agent module."""


def _load_module(module_path: Path) -> ModuleType:
    """Dynamically import a Python file as a module."""
    if not module_path.exists():
        raise AgentRunnerError(f"Module not found: {module_path}")

    spec = importlib.util.spec_from_file_location(module_path.stem, module_path)
    if spec is None or spec.loader is None:
        raise AgentRunnerError(f"Cannot load module spec from: {module_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_path.stem] = module
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def run_agent(module_path: Path, prompt: str) -> str:
    """Load a transpiled agent module and run it with *prompt*.

    Args:
        module_path: Absolute path to the generated ``.py`` agent file.
        prompt: User prompt to pass to the agent.

    Returns:
        The agent's text reply.
    """
    module = _load_module(module_path)

    if not hasattr(module, "run"):
        raise AgentRunnerError(
            f"Module '{module_path}' does not expose a ``run(prompt)`` coroutine."
        )

    coro = module.run(prompt)
    return asyncio.run(coro)
