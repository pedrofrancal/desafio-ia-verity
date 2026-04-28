"""Tests for the template renderer and syntax checker."""

import ast

import pytest

from transpiler.app.generators.registry import get_template_target, list_template_targets
from transpiler.app.generators.renderer import TemplateRenderer
from transpiler.app.models.agent_spec import AgentSpecification
from transpiler.app.validators.syntax_checker import check_syntax

SPEC_DICT = {
    "kind": "adk_agent",
    "agent": {
        "name": "my_agent",
        "model": "gemini-3-flash-preview",
        "instruction": "You are a helpful assistant.",
        "description": "Test renderer agent.",
    },
    "tools": [
        {"name": "ocr_tool", "type": "mcp_sse", "url": "http://ocr:8001/sse"},
        {"name": "rag_tool", "type": "mcp_sse", "url": "http://rag:8002/sse"},
    ],
    "runtime": {"target": "adk_python_agent", "runner": "in_memory", "entrypoint": "run"},
    "metadata": {"role_context": "Test context."},
}


class TestTemplateRenderer:
    def setup_method(self):
        self.renderer = TemplateRenderer()
        self.spec = AgentSpecification.model_validate(SPEC_DICT)

    def test_render_returns_string(self):
        result = self.renderer.render(self.spec)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_render_contains_agent_name(self):
        result = self.renderer.render(self.spec)
        assert "my_agent" in result

    def test_render_contains_both_tool_urls(self):
        result = self.renderer.render(self.spec)
        assert "http://ocr:8001/sse" in result
        assert "http://rag:8002/sse" in result

    def test_render_contains_model(self):
        result = self.renderer.render(self.spec)
        assert "gemini-3-flash-preview" in result

    def test_render_exposes_adk_agent_contract(self):
        result = self.renderer.render(self.spec)
        assert "def build_agent() -> LlmAgent:" in result
        assert "root_agent = build_agent()" in result
        assert "async def run(prompt: str) -> str:" in result

    def test_render_produces_valid_python(self):
        result = self.renderer.render(self.spec)
        # Should not raise SyntaxError
        ast.parse(result)


class TestTemplateRegistry:
    def test_lists_default_adk_python_target(self):
        targets = list_template_targets()
        assert [target.name for target in targets] == ["adk_python_agent"]

    def test_get_default_target(self):
        target = get_template_target("adk_python_agent")
        assert target.template_name == "agent.py.j2"

    def test_unknown_target_raises(self):
        with pytest.raises(ValueError, match="Unsupported generation target"):
            get_template_target("unknown")


class TestSyntaxChecker:
    def test_valid_python(self):
        result = check_syntax("x = 1 + 2\nprint(x)\n")
        assert result.valid is True
        assert result.error is None

    def test_invalid_python(self):
        result = check_syntax("def foo(\n  pass\n")
        assert result.valid is False
        assert result.error is not None

    def test_empty_string(self):
        result = check_syntax("")
        assert result.valid is True
