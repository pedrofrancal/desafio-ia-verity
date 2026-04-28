from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
)

SUPPORTED_KIND = "adk_agent"
SUPPORTED_TARGET = "adk_python_agent"
SUPPORTED_TOOL_TYPE = "mcp_sse"
DEFAULT_GEMINI_MODEL = "gemini-3-flash-preview"


class AgentDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    model: str = DEFAULT_GEMINI_MODEL
    instruction: str
    description: str = ""

    @field_validator("name", "model", "instruction")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Field must not be empty")
        return v


class ToolReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    type: Literal["mcp_sse"] = SUPPORTED_TOOL_TYPE
    url: HttpUrl
    description: str = ""

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Tool name must not be empty")
        return v


class RuntimeDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: str = SUPPORTED_TARGET
    runner: Literal["in_memory"] = "in_memory"
    entrypoint: Literal["run"] = "run"

    @field_validator("target")
    @classmethod
    def target_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Runtime target must not be empty")
        return v


class AgentSpecification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["adk_agent"] = SUPPORTED_KIND
    agent: AgentDefinition
    tools: list[ToolReference]
    runtime: RuntimeDefinition = Field(default_factory=RuntimeDefinition)
    metadata: dict[str, str] = Field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.agent.name

    @property
    def model(self) -> str:
        return self.agent.model

    @property
    def instructions(self) -> str:
        return self.agent.instruction

    @property
    def description(self) -> str:
        return self.agent.description

    @field_validator("tools")
    @classmethod
    def tools_not_empty(cls, v: list[ToolReference]) -> list[ToolReference]:
        if not v:
            raise ValueError("At least one tool must be specified")
        return v
