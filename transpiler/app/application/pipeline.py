from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from google.adk.agents import BaseAgent, SequentialAgent
from google.adk.events import Event
from pydantic import ValidationError

from transpiler.app.generators.renderer import TemplateRenderer
from transpiler.app.models.agent_spec import AgentSpecification
from transpiler.app.models.generated_module import GeneratedAgentModule
from transpiler.app.validators.syntax_checker import check_syntax


class PipelineStageError(Exception):
    def __init__(self, stage: str, message: str, field: str | None = None) -> None:
        self.stage = stage
        self.field = field
        detail = f"{field}: {message}" if field else message
        super().__init__(f"[{stage}] {detail}")


class TranspilerStageAgent(BaseAgent):
    """Small ADK stage marker used by the deterministic transpilation workflow."""

    stage_key: str

    async def _run_async_impl(self, ctx: Any):
        yield Event(author=self.name)


@dataclass
class TranspilationContext:
    output_dir: Path
    spec_path: Path | None = None
    raw_spec: dict | None = None
    spec: AgentSpecification | None = None
    source_code: str | None = None
    output_path: Path | None = None


class TranspilationPipelineAgent:
    """Deterministic ADK-backed pipeline that compiles JSON specs into ADK modules."""

    _STAGES = (
        "load_spec",
        "validate_spec",
        "render_template",
        "syntax_check",
        "persist_module",
    )

    def __init__(self, renderer: TemplateRenderer | None = None) -> None:
        self._renderer = renderer or TemplateRenderer()
        self.workflow = SequentialAgent(
            name="transpilation_pipeline",
            description="Deterministic ADK workflow for compiling agent specs into Python modules.",
            sub_agents=[
                TranspilerStageAgent(
                    name=stage,
                    description=f"Transpiler stage: {stage}",
                    stage_key=stage,
                )
                for stage in self._STAGES
            ],
        )
        self._handlers: dict[str, Callable[[TranspilationContext], None]] = {
            "load_spec": self._load_spec,
            "validate_spec": self._validate_spec,
            "render_template": self._render_template,
            "syntax_check": self._syntax_check,
            "persist_module": self._persist_module,
        }

    def transpile_file(self, spec_path: Path, output_dir: Path) -> GeneratedAgentModule:
        context = TranspilationContext(spec_path=spec_path, output_dir=output_dir)
        return self._run(context)

    def transpile_dict(self, raw: dict, output_dir: Path) -> GeneratedAgentModule:
        context = TranspilationContext(raw_spec=raw, output_dir=output_dir)
        return self._run(context)

    def _run(self, context: TranspilationContext) -> GeneratedAgentModule:
        for stage in self._STAGES:
            self._handlers[stage](context)

        if context.spec is None or context.source_code is None or context.output_path is None:
            raise PipelineStageError("persist_module", "Pipeline finished without a generated module")

        return GeneratedAgentModule(
            output_path=context.output_path,
            source_code=context.source_code,
            spec_name=context.spec.name,
            tool_count=len(context.spec.tools),
        )

    def _load_spec(self, context: TranspilationContext) -> None:
        if context.raw_spec is not None:
            return
        if context.spec_path is None:
            raise PipelineStageError("load_spec", "Missing spec path")

        try:
            context.raw_spec = json.loads(context.spec_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise PipelineStageError(
                "load_spec",
                f"Cannot read spec file '{context.spec_path}': {exc}",
            ) from exc

        if not isinstance(context.raw_spec, dict):
            raise PipelineStageError("load_spec", "Spec root must be a JSON object")

    def _validate_spec(self, context: TranspilationContext) -> None:
        if context.raw_spec is None:
            raise PipelineStageError("validate_spec", "Missing raw spec")
        try:
            context.spec = AgentSpecification.model_validate(context.raw_spec)
        except ValidationError as exc:
            first = exc.errors()[0] if exc.errors() else {}
            field = ".".join(str(part) for part in first.get("loc", ())) or None
            message = str(first.get("msg") or exc)
            raise PipelineStageError("validate_spec", message, field=field) from exc

    def _render_template(self, context: TranspilationContext) -> None:
        if context.spec is None:
            raise PipelineStageError("render_template", "Missing validated spec")
        try:
            context.source_code = self._renderer.render(context.spec)
        except Exception as exc:
            raise PipelineStageError("render_template", str(exc)) from exc

    def _syntax_check(self, context: TranspilationContext) -> None:
        if context.source_code is None:
            raise PipelineStageError("syntax_check", "Missing rendered source code")

        result = check_syntax(context.source_code)
        if not result.valid:
            raise PipelineStageError(
                "syntax_check",
                f"Generated code has syntax errors ({result.error}). This is a bug.",
            )

    def _persist_module(self, context: TranspilationContext) -> None:
        if context.spec is None or context.source_code is None:
            raise PipelineStageError("persist_module", "Missing spec or source code")

        context.output_dir.mkdir(parents=True, exist_ok=True)
        context.output_path = context.output_dir / f"{context.spec.name}.py"
        context.output_path.write_text(context.source_code, encoding="utf-8")
