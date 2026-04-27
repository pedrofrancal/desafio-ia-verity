import json
from pathlib import Path

from pydantic import ValidationError

from transpiler.app.generators.renderer import TemplateRenderer
from transpiler.app.models.agent_spec import AgentSpecification
from transpiler.app.models.generated_module import GeneratedAgentModule
from transpiler.app.validators.syntax_checker import SyntaxCheckResult, check_syntax


class TranspilerError(Exception):
    """Raised when the transpiler cannot produce a valid module."""


class AgentTranspiler:
    """Converts a JSON AgentSpecification into a runnable Python module."""

    def __init__(self) -> None:
        self._renderer = TemplateRenderer()

    def transpile_file(self, spec_path: Path, output_dir: Path) -> GeneratedAgentModule:
        """Read *spec_path*, validate, render, syntax-check, and write output.

        Args:
            spec_path: Path to the JSON specification file.
            output_dir: Directory where the generated ``.py`` file will be written.

        Returns:
            A :class:`GeneratedAgentModule` describing the result.

        Raises:
            TranspilerError: On validation or syntax errors.
        """
        spec = self._load_spec(spec_path)
        return self._transpile(spec, output_dir)

    def transpile_dict(self, raw: dict, output_dir: Path) -> GeneratedAgentModule:
        """Validate *raw* dict as an AgentSpecification and generate a module."""
        spec = self._validate_spec(raw)
        return self._transpile(spec, output_dir)

    def _load_spec(self, path: Path) -> AgentSpecification:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise TranspilerError(f"Cannot read spec file '{path}': {exc}") from exc
        return self._validate_spec(raw)

    def _validate_spec(self, raw: dict) -> AgentSpecification:
        try:
            return AgentSpecification.model_validate(raw)
        except ValidationError as exc:
            raise TranspilerError(f"Invalid agent specification: {exc}") from exc

    def _transpile(self, spec: AgentSpecification, output_dir: Path) -> GeneratedAgentModule:
        source_code = self._renderer.render(spec)

        result: SyntaxCheckResult = check_syntax(source_code)
        if not result.valid:
            raise TranspilerError(
                f"Generated code has syntax errors ({result.error}). "
                "This is a bug — please report it."
            )

        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{spec.name}.py"
        output_path.write_text(source_code, encoding="utf-8")

        return GeneratedAgentModule(
            output_path=output_path,
            source_code=source_code,
            spec_name=spec.name,
            tool_count=len(spec.tools),
        )
