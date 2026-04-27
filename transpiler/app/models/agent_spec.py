from pydantic import BaseModel, ConfigDict, HttpUrl, field_validator


class ToolReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    mcp_server_url: HttpUrl

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Tool name must not be empty")
        return v


class AgentSpecification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    model: str = "gemini-2.0-flash"
    tools: list[ToolReference]
    instructions: str
    metadata: dict[str, str] = {}

    @field_validator("name", "model", "instructions")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Field must not be empty")
        return v

    @field_validator("tools")
    @classmethod
    def tools_not_empty(cls, v: list[ToolReference]) -> list[ToolReference]:
        if not v:
            raise ValueError("At least one tool must be specified")
        return v
