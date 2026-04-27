import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ExamRecord:
    code: str
    name: str
    category: str
    description: str


def load_knowledge_base(fixtures_path: Path) -> list[ExamRecord]:
    """Load exam records from the JSON fixtures file."""
    raw: list[dict] = json.loads(fixtures_path.read_text(encoding="utf-8"))
    return [
        ExamRecord(
            code=entry["code"],
            name=entry["name"],
            category=entry["category"],
            description=entry["description"],
        )
        for entry in raw
    ]
