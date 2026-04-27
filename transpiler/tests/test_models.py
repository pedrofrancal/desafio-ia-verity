"""Tests for transpiler.app.models.agent_spec."""

import pytest
from pydantic import ValidationError

from transpiler.app.models.agent_spec import AgentSpecification, ToolReference


VALID_SPEC_DICT = {
    "name": "medical_scheduler",
    "model": "gemini-2.0-flash",
    "tools": [
        {"name": "ocr_tool", "mcp_server_url": "http://mcp-ocr:8001/sse"},
        {"name": "rag_tool", "mcp_server_url": "http://mcp-rag:8002/sse"},
    ],
    "instructions": "You are a medical exam scheduling assistant.",
    "metadata": {"role_context": "Handle masked data only."},
}


class TestToolReference:
    def test_valid_tool(self):
        tool = ToolReference(name="ocr_tool", mcp_server_url="http://mcp-ocr:8001/sse")
        assert tool.name == "ocr_tool"
        assert str(tool.mcp_server_url) == "http://mcp-ocr:8001/sse"

    def test_empty_name_raises(self):
        with pytest.raises(ValidationError):
            ToolReference(name="  ", mcp_server_url="http://mcp-ocr:8001/sse")

    def test_invalid_url_raises(self):
        with pytest.raises(ValidationError):
            ToolReference(name="ocr_tool", mcp_server_url="not-a-url")

    def test_extra_field_raises(self):
        with pytest.raises(ValidationError):
            ToolReference(
                name="ocr_tool",
                mcp_server_url="http://mcp-ocr:8001/sse",
                extra_field="boom",
            )


class TestAgentSpecification:
    def test_valid_spec(self):
        spec = AgentSpecification.model_validate(VALID_SPEC_DICT)
        assert spec.name == "medical_scheduler"
        assert spec.model == "gemini-2.0-flash"
        assert len(spec.tools) == 2
        assert spec.metadata["role_context"] == "Handle masked data only."

    def test_default_model(self):
        data = dict(VALID_SPEC_DICT)
        del data["model"]
        spec = AgentSpecification.model_validate(data)
        assert spec.model == "gemini-2.0-flash"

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
        data["name"] = ""
        with pytest.raises(ValidationError):
            AgentSpecification.model_validate(data)

    def test_extra_field_raises(self):
        data = dict(VALID_SPEC_DICT)
        data["unknown_field"] = "oops"
        with pytest.raises(ValidationError):
            AgentSpecification.model_validate(data)

    def test_empty_instructions_raises(self):
        data = dict(VALID_SPEC_DICT)
        data["instructions"] = "  "
        with pytest.raises(ValidationError):
            AgentSpecification.model_validate(data)
