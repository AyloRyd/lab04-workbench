"""Команда агентів ЛР 3 + вузол контексту з бази знань ЛР 2."""

import os
from collections.abc import Callable

from dotenv import load_dotenv
from google.adk import Context, Workflow
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import format_check, gate, intake, publish, reject

load_dotenv()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
KbSearch = Callable[[str], str]


def build_workflow(model: BaseLlm | str, kb_search: KbSearch | None = None) -> Workflow:
    a = build_agents(model)
    reviews = JoinNode(name="reviews")  # чекає на обидві паралельні гілки

    def retrieve_context(ctx: Context, node_input):
        """Детермінований RAG-крок: нотатки бази знань Flanr до аналітика."""
        request = ctx.state.get("request", "")
        ctx.state["kb_context"] = kb_search(request) if kb_search else "NOT_FOUND: no knowledge base"
        return node_input

    return Workflow(
        name="req_team",
        max_concurrency=2,  # не більше двох агентів одночасно
        edges=[
            ("START", intake),
            (intake, {"ok": retrieve_context, "reject": reject}),
            (retrieve_context, a["analyst"]),
            (a["analyst"], format_check),
            (format_check, {"ok": (a["consistency"], a["tester"]), "fix": a["analyst"]}),
            (a["consistency"], reviews),
            (a["tester"], reviews),
            (reviews, a["lead"], gate),
            (gate, {"revise": a["analyst"], "publish": publish}),
        ],
    )


def gemini() -> Gemini:
    return Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=8, initial_delay=3.0, max_delay=40.0))
