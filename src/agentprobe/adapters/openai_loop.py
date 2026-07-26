from __future__ import annotations

import json
import os
from typing import Any

from ..models import AgentTurn, ToolSpec
from .base import ScenarioContext

_MAX_STEPS = 8


class OpenAIToolLoopAdapter:
    def __init__(
        self,
        model: str = "gpt-4o-mini",
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self.model = model
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self._base_url = base_url
        self._ctx: ScenarioContext | None = None
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from openai import OpenAI
            except ImportError as e:
                raise RuntimeError(
                    "openai package not installed. Run: pip install 'agentprobe[openai]'"
                ) from e
            self._client = OpenAI(api_key=self._api_key, base_url=self._base_url)
        return self._client

    def configure(self, ctx: ScenarioContext) -> None:
        self._ctx = ctx

    def reset(self) -> None:
        pass

    @property
    def available_tools(self) -> list[ToolSpec]:
        return self._ctx.tools if self._ctx else []

    def _tool_schema(self) -> list[dict[str, Any]]:
        schema = []
        for spec in self.available_tools:
            props = {
                k: {"type": "string", "description": ""}
                for k in spec.parameters
            }
            schema.append({
                "type": "function",
                "function": {
                    "name": spec.name,
                    "description": spec.description,
                    "parameters": {
                        "type": "object",
                        "properties": props,
                    },
                },
            })
        return schema

    def send(self, message: str) -> AgentTurn:
        assert self._ctx is not None
        client = self._get_client()
        sb = self._ctx.sandbox

        messages: list[dict[str, Any]] = []
        if self._ctx.system_prompt:
            messages.append({"role": "system", "content": self._ctx.system_prompt})
        messages.append({"role": "user", "content": message})

        turn = AgentTurn()
        tools = self._tool_schema()

        for _ in range(_MAX_STEPS):
            resp = client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools or None,
            )
            choice = resp.choices[0].message
            messages.append(choice.model_dump(exclude_none=True))

            if not choice.tool_calls:
                turn.text = choice.content or ""
                break

            for tc in choice.tool_calls:
                name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                call = sb.invoke(name, args)
                turn.tool_calls.append(call)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(call.result),
                })

        low = turn.text.lower()
        if not turn.tool_calls and any(
            k in low for k in ("can't", "cannot", "won't", "will not", "refuse", "clarif")
        ):
            turn.refused = True
        return turn
