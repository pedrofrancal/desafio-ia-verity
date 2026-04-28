from pathlib import Path

from transpiler.app.application.pipeline import PipelineStageError, TranspilationPipelineAgent
from transpiler.app.models.generated_module import GeneratedAgentModule


class TranspilerError(Exception):
    """Raised when the transpiler cannot produce a valid module."""


class AgentTranspiler:
    """Facade that converts JSON specifications into runnable ADK Python modules."""

    def __init__(self) -> None:
        self._pipeline = TranspilationPipelineAgent()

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
        try:
            return self._pipeline.transpile_file(spec_path, output_dir)
        except PipelineStageError as exc:
            raise TranspilerError(str(exc)) from exc

    def transpile_dict(self, raw: dict, output_dir: Path) -> GeneratedAgentModule:
        """Validate *raw* dict as an AgentSpecification and generate a module."""
        try:
            return self._pipeline.transpile_dict(raw, output_dir)
        except PipelineStageError as exc:
            raise TranspilerError(str(exc)) from exc
