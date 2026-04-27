"""Tests for the template renderer and syntax checker."""

import ast

import pytest

from transpiler.app.generators.renderer import TemplateRenderer
from transpiler.app.models.agent_spec import AgentSpecification
from transpiler.app.validators.syntax_checker import SyntaxCheckResult, check_syntax


SPEC_DICT = {
    "name": "my_agent",
    "model": "gemini-2.0-flash",
    "tools": [
        {"name": "ocr_tool", "mcp_server_url": "http://ocr:8001/sse"},
        {"name": "rag_tool", "mcp_server_url": "http://rag:8002/sse"},
    ],
    "instructions": "You are a helpful assistant.",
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
        assert "gemini-2.0-flash" in result

    def test_render_produces_valid_python(self):
        result = self.renderer.render(self.spec)
        # Should not raise SyntaxError
        ast.parse(result)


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
