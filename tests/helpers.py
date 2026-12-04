"""Збирає сервіс робочого місця на підмінних моделях і тестовому сховищі (без мережі)."""

import shutil
import tempfile
from pathlib import Path

import chromadb

from app.agent import build_workflow
from app.kb_assistant import build_kb_assistant
from kb.embedder import HashEmbedder
from kb.indexer import index_vault
from kb.store import KnowledgeStore
from kb.tools import KnowledgeTools
from tests.fixtures import ANALYST, APPROVE, CONS, CONSISTENCY, GOOD, KB_ASSISTANT, LEAD, TESTER, TESTS
from tests.scripted import ScriptedLlm
from workbench.service import WorkbenchService
from workbench.storage import HistoryStore

FIXTURE_VAULT = Path(__file__).parent / "vault"


def kb_reply_calls() -> list:
    """Асистент: виклик search_knowledge, потім відповідь з посиланням."""
    from google.genai import types

    call = types.Content(role="model", parts=[types.Part(function_call=types.FunctionCall(
        name="search_knowledge", args={"query": "шкала оцінок"}))])
    return [call, "Оцінка від 1 до 10 з кроком 0,5 [[Шкала оцінок міста#Шкала оцінок міста]]."]


def build_test_service(tmp: Path | None = None, team_script: dict | None = None) -> tuple[WorkbenchService, ScriptedLlm]:
    tmp = Path(tmp or tempfile.mkdtemp())
    vault = tmp / "vault"
    if not vault.exists():
        shutil.copytree(FIXTURE_VAULT, vault)
    client = chromadb.PersistentClient(path=str(tmp / "chroma"))
    store = KnowledgeStore(HashEmbedder(), "test_kb", client=client)
    index_vault(vault, store)
    tools = KnowledgeTools(store, vault, top_k=3, max_distance=0.95)
    script = team_script or {ANALYST: [GOOD], CONSISTENCY: [CONS], TESTER: [TESTS], LEAD: [APPROVE]}
    script = {**script, KB_ASSISTANT: kb_reply_calls()}
    model = ScriptedLlm(model="scripted", script=script, calls=[], instructions=[])
    team = build_workflow(model, kb_search=tools.search_knowledge)
    assistant = build_kb_assistant(model, tools)
    history = HistoryStore(tmp / "workbench.db")
    return WorkbenchService(team, assistant, history, vault, "kb-vault"), model
