"""Tests for transpiler.app.models.agent_spec."""

import pytest
from pydantic import ValidationError

from transpiler.app.models.agent_spec import AgentSpecification, ToolReference

VALID_SPEC_DICT = {
    "kind": "adk_agent",
    "agent": {
        "name": "medical_scheduler",
        "model": "gemini-3-flash-preview",
        "instruction": "You are a medical exam scheduling assistant.",
        "description": "Schedules exams.",
    },
    "tools": [
        {
            "name": "ocr_tool",
            "type": "mcp_sse",
            "url": "http://mcp-ocr:8001/sse",
            "description": "OCR over MCP/SSE.",
        },
        {"name": "rag_tool", "type": "mcp_sse", "url": "http://mcp-rag:8002/sse"},
    ],
    "runtime": {"target": "adk_python_agent", "runner": "in_memory", "entrypoint": "run"},
    "metadata": {"role_context": "Handle masked data only."},
}


class TestToolReference:
    def test_valid_tool(self):
        tool = ToolReference(name="ocr_tool", type="mcp_sse", url="http://mcp-ocr:8001/sse")
        assert tool.name == "ocr_tool"
        assert str(tool.url) == "http://mcp-ocr:8001/sse"
        assert tool.type == "mcp_sse"

    def test_empty_name_raises(self):
        with pytest.raises(ValidationError):
            ToolReference(name="  ", type="mcp_sse", url="http://mcp-ocr:8001/sse")

    def test_invalid_url_raises(self):
        with pytest.raises(ValidationError):
            ToolReference(name="ocr_tool", type="mcp_sse", url="not-a-url")

    def test_extra_field_raises(self):
        with pytest.raises(ValidationError):
            ToolReference(
                name="ocr_tool",
                type="mcp_sse",
                url="http://mcp-ocr:8001/sse",
                extra_field="boom",
            )


class TestAgentSpecification:
    def test_valid_spec(self):
        spec = AgentSpecification.model_validate(VALID_SPEC_DICT)
        assert spec.name == "medical_scheduler"
        assert spec.model == "gemini-3-flash-preview"
        assert spec.instructions == "You are a medical exam scheduling assistant."
        assert spec.description == "Schedules exams."
        assert len(spec.tools) == 2
        assert spec.metadata["role_context"] == "Handle masked data only."
        assert spec.kind == "adk_agent"
        assert spec.runtime.target == "adk_python_agent"

    def test_default_model(self):
        data = dict(VALID_SPEC_DICT)
        data["agent"] = dict(VALID_SPEC_DICT["agent"])
        del data["agent"]["model"]
        spec = AgentSpecification.model_validate(data)
        assert spec.model == "gemini-3-flash-preview"

    def test_default_metadata_empty(self):
        data = dict(VALID_SPEC_DICT)
        del data["metadata"]
        spec = AgentSpecification.model_validate(data)
        assert spec.metadata == {}

    def test_empty_tools_raises(self):
        data = dict(VALID_SPEC_DICT)
        data["tools"] = []
        with pytest.raises(ValidationError, match="At least one tool"):
            AgentSpecification.model_validate(data)

    def test_empty_name_raises(self):
        data = dict(VALID_SPEC_DICT)
        data["agent"] = dict(VALID_SPEC_DICT["agent"])
        data["agent"]["name"] = ""
        with pytest.raises(ValidationError):
            AgentSpecification.model_validate(data)

    def test_extra_field_raises(self):
        data = dict(VALID_SPEC_DICT)
        data["unknown_field"] = "oops"
        with pytest.raises(ValidationError):
            AgentSpecification.model_validate(data)

    def test_empty_instruction_raises(self):
        data = dict(VALID_SPEC_DICT)
        data["agent"] = dict(VALID_SPEC_DICT["agent"])
        data["agent"]["instruction"] = "  "
        with pytest.raises(ValidationError):
            AgentSpecification.model_validate(data)

    def test_unsupported_kind_raises(self):
        data = dict(VALID_SPEC_DICT)
        data["kind"] = "workflow"
        with pytest.raises(ValidationError):
            AgentSpecification.model_validate(data)

    def test_unsupported_tool_type_raises(self):
        data = dict(VALID_SPEC_DICT)
        data["tools"] = [{"name": "web", "type": "http", "url": "http://example.com"}]
        with pytest.raises(ValidationError):
            AgentSpecification.model_validate(data)
