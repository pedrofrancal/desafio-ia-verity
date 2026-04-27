"""Tests for the AgentTranspiler end-to-end pipeline."""

import json
from pathlib import Path

import pytest

from transpiler.app.application.transpiler import AgentTranspiler, TranspilerError


VALID_SPEC = {
    "name": "test_agent",
    "model": "gemini-2.0-flash",
    "tools": [
        {"name": "ocr_tool", "mcp_server_url": "http://mcp-ocr:8001/sse"},
    ],
    "instructions": "You are a test assistant.",
}


class TestAgentTranspilerDict:
    def test_transpile_valid_dict(self, tmp_path: Path):
        transpiler = AgentTranspiler()
        module = transpiler.transpile_dict(VALID_SPEC, tmp_path)

        assert module.spec_name == "test_agent"
        assert module.tool_count == 1
        assert module.output_path == tmp_path / "test_agent.py"
        assert module.output_path.exists()

    def test_output_contains_mcp_imports(self, tmp_path: Path):
        transpiler = AgentTranspiler()
        module = transpiler.transpile_dict(VALID_SPEC, tmp_path)

        assert "MCPToolset" in module.source_code
        assert "SseConnectionParams" in module.source_code
        assert "LlmAgent" in module.source_code
        assert "InMemoryRunner" in module.source_code

    def test_output_contains_server_url(self, tmp_path: Path):
        transpiler = AgentTranspiler()
        module = transpiler.transpile_dict(VALID_SPEC, tmp_path)

        assert "http://mcp-ocr:8001/sse" in module.source_code

    def test_output_is_valid_python(self, tmp_path: Path):
        import ast

        transpiler = AgentTranspiler()
        module = transpiler.transpile_dict(VALID_SPEC, tmp_path)
        # Should not raise
        ast.parse(module.source_code)

    def test_invalid_spec_raises_transpiler_error(self, tmp_path: Path):
        transpiler = AgentTranspiler()
        bad_spec = {"name": "bad", "model": "x", "tools": [], "instructions": "ok"}
        with pytest.raises(TranspilerError, match="At least one tool"):
            transpiler.transpile_dict(bad_spec, tmp_path)

    def test_extra_field_raises_transpiler_error(self, tmp_path: Path):
        transpiler = AgentTranspiler()
        bad_spec = dict(VALID_SPEC)
        bad_spec["unknown_field"] = "boom"
        with pytest.raises(TranspilerError):
            transpiler.transpile_dict(bad_spec, tmp_path)


class TestAgentTranspilerFile:
    def test_transpile_valid_file(self, tmp_path: Path):
        spec_path = tmp_path / "spec.json"
        spec_path.write_text(json.dumps(VALID_SPEC), encoding="utf-8")

        transpiler = AgentTranspiler()
        module = transpiler.transpile_file(spec_path, tmp_path / "out")

        assert module.spec_name == "test_agent"
        assert (tmp_path / "out" / "test_agent.py").exists()

    def test_bad_json_raises_transpiler_error(self, tmp_path: Path):
        spec_path = tmp_path / "bad.json"
        spec_path.write_text("{ invalid json }", encoding="utf-8")

        transpiler = AgentTranspiler()
        with pytest.raises(TranspilerError, match="Cannot read spec file"):
            transpiler.transpile_file(spec_path, tmp_path)

    def test_bad_spec_json_file(self, tmp_path: Path):
        """The bundled bad-spec.json fixture must raise TranspilerError."""
        fixtures_dir = Path(__file__).parents[2] / "data" / "fixtures"
        bad_spec_path = fixtures_dir / "bad-spec.json"
        if not bad_spec_path.exists():
            pytest.skip("bad-spec.json fixture not found")

        transpiler = AgentTranspiler()
        with pytest.raises(TranspilerError):
            transpiler.transpile_file(bad_spec_path, tmp_path)

    def test_agent_spec_json_fixture(self, tmp_path: Path):
        """The bundled agent-spec.json fixture must transpile successfully."""
        fixtures_dir = Path(__file__).parents[2] / "data" / "fixtures"
        spec_path = fixtures_dir / "agent-spec.json"
        if not spec_path.exists():
            pytest.skip("agent-spec.json fixture not found")

        transpiler = AgentTranspiler()
        module = transpiler.transpile_file(spec_path, tmp_path)
        assert module.spec_name == "medical_scheduler"
        assert module.tool_count == 2
