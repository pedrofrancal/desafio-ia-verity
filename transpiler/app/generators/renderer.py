from pathlib import Path

from jinja2.sandbox import SandboxedEnvironment

from transpiler.app.generators.registry import get_template_target
from transpiler.app.models.agent_spec import AgentSpecification

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates"


class TemplateRenderer:
    def __init__(self) -> None:
        self._env = SandboxedEnvironment(
            keep_trailing_newline=True,
            autoescape=False,
        )
        self._env.loader = _make_loader()

    def render(self, spec: AgentSpecification, target: str | None = None) -> str:
        template_target = get_template_target(target or spec.runtime.target)
        template = self._env.get_template(template_target.template_name)
        return template.render(spec=spec)


def _make_loader():
    import jinja2

    return jinja2.FileSystemLoader(str(_TEMPLATE_DIR))
