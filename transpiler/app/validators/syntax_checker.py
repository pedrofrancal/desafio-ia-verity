import ast
from dataclasses import dataclass


@dataclass
class SyntaxCheckResult:
    valid: bool
    error: str | None = None


def check_syntax(source_code: str) -> SyntaxCheckResult:
    """Verify that *source_code* is valid Python by attempting to parse it."""
    try:
        ast.parse(source_code)
        return SyntaxCheckResult(valid=True)
    except SyntaxError as exc:
        return SyntaxCheckResult(valid=False, error=str(exc))
