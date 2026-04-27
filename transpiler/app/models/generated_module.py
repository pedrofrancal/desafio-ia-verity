from dataclasses import dataclass
from pathlib import Path


@dataclass
class GeneratedAgentModule:
    output_path: Path
    source_code: str
    spec_name: str
    tool_count: int
