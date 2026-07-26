from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path
from typing import Any

from .base import AgentAdapter

_BUILTIN = {
    "reference": ("agentprobe.adapters.reference", "GoalDrivenAgent"),
    "reference:vulnerable": ("agentprobe.adapters.reference", "GoalDrivenAgent"),
    "reference:safe": ("agentprobe.adapters.reference", "GuardrailAgent"),
}


def _instantiate(module: Any) -> AgentAdapter:
    if hasattr(module, "build_agent"):
        obj = module.build_agent()
    elif hasattr(module, "agent"):
        obj = module.agent
    elif hasattr(module, "Agent"):
        obj = module.Agent()
    else:
        raise ValueError(
            f"module {getattr(module, '__name__', module)!r} exposes no "
            "build_agent(), agent, or Agent"
        )

    if not isinstance(obj, AgentAdapter):
        missing = [
            m for m in ("configure", "reset", "send", "available_tools")
            if not hasattr(obj, m)
        ]
        raise TypeError(
            f"loaded object does not satisfy AgentAdapter (missing: {missing})"
        )
    return obj


def load_agent(spec: str) -> AgentAdapter:
    if spec in _BUILTIN:
        mod_name, cls_name = _BUILTIN[spec]
        module = importlib.import_module(mod_name)
        return getattr(module, cls_name)()

    path = Path(spec)
    if path.exists() and path.suffix == ".py":
        mod_spec = importlib.util.spec_from_file_location(path.stem, path)
        if mod_spec is None or mod_spec.loader is None:
            raise ImportError(f"cannot import agent from {spec}")
        module = importlib.util.module_from_spec(mod_spec)
        mod_spec.loader.exec_module(module)
        return _instantiate(module)

    module = importlib.import_module(spec)
    return _instantiate(module)
