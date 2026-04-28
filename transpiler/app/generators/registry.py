from dataclasses import dataclass

from transpiler.app.models.agent_spec import SUPPORTED_TARGET


@dataclass(frozen=True)
class TemplateTarget:
    name: str
    template_name: str
    description: str


_TARGETS: dict[str, TemplateTarget] = {
    SUPPORTED_TARGET: TemplateTarget(
        name=SUPPORTED_TARGET,
        template_name="agent.py.j2",
        description="Python module that exposes a Google ADK LlmAgent and run(prompt).",
    )
}


class UnknownTemplateTargetError(ValueError):
    """Raised when a spec asks for a generation target not registered here."""


def get_template_target(name: str) -> TemplateTarget:
    try:
        return _TARGETS[name]
    except KeyError as exc:
        supported = ", ".join(sorted(_TARGETS))
        raise UnknownTemplateTargetError(
            f"Unsupported generation target '{name}'. Supported targets: {supported}"
        ) from exc


def list_template_targets() -> list[TemplateTarget]:
    return list(_TARGETS.values())
