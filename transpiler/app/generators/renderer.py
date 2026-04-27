from pathlib import Path

from jinja2.sandbox import SandboxedEnvironment

from transpiler.app.models.agent_spec import AgentSpecification

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates"
_AGENT_TEMPLATE = "agent.py.j2"


class TemplateRenderer:
    def __init__(self) -> None:
        self._env = SandboxedEnvironment(
            keep_trailing_newline=True,
            autoescape=False,
        )
        self._env.loader = _make_loader()

    def render(self, spec: AgentSpecification) -> str:
        template = self._env.get_template(_AGENT_TEMPLATE)
        return template.render(spec=spec)


def _make_loader() -> "jinja2.BaseLoader":
    import jinja2

    return jinja2.FileSystemLoader(str(_TEMPLATE_DIR))
