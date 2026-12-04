import pytest

from tests.fixtures import ANALYST
from tests.helpers import build_test_service


def test_team_gets_kb_context_and_logs_run(tmp_path):
    service, model = build_test_service(tmp_path)
    run = service.run_team("Користувач може оцінити місто після візиту за шкалою оцінок.")
    assert run.requirement["id"] == "FR-LIST-901"
    assert "<fragment" in run.kb_context  # вузол контексту знайшов нотатки
    analyst_prompt = next(i for c, i in zip(model.calls, model.instructions, strict=True) if c == ANALYST)
    assert "<fragment" in analyst_prompt  # і передав їх аналітику
    assert service.history.get(run.run_id)["kind"] == "team"
    assert run.feature.startswith("@FR-LIST-901")


def test_ask_returns_sources_from_tools(tmp_path):
    service, _ = build_test_service(tmp_path)
    answer = service.ask("Яка шкала оцінок?")
    assert answer.sources and answer.sources[0]["url"].startswith("obsidian://open?vault=kb-vault")
    assert answer.invalid_citations == []
    assert "](obsidian://" in answer.linked_text


def test_save_requires_reviewer(tmp_path):
    service, _ = build_test_service(tmp_path)
    run = service.run_team("Користувач може оцінити місто після візиту за шкалою оцінок.")
    with pytest.raises(ValueError):
        service.save_requirement(run, "  ")
    path = service.save_requirement(run, "Рецензент")
    assert path.parent.name == "Inbox" and "approved_by: \"Рецензент\"" in path.read_text(encoding="utf-8")
    assert service.history.get(run.run_id)["saved_path"] == str(path)
