"""Тести інтерфейсу Streamlit через AppTest з підмінним сервісом."""

from streamlit.testing.v1 import AppTest

from tests.helpers import build_test_service


def make_app(tmp_path):
    service, _ = build_test_service(tmp_path)
    at = AppTest.from_file("../streamlit_app.py", default_timeout=60)
    at.session_state["service"] = service
    return at.run(), service


def test_three_tabs(tmp_path):
    at, _ = make_app(tmp_path)
    assert [t.label for t in at.tabs] == ["Питання до бази знань", "Команда агентів", "Історія і метрики"]


def test_chat_answer_has_obsidian_link(tmp_path):
    at, _ = make_app(tmp_path)
    at.chat_input[0].set_value("Яка шкала оцінок?").run()
    assistant = [m for m in at.session_state["messages"] if m["role"] == "assistant"]
    assert assistant and "obsidian://" in assistant[0]["content"]


def test_team_run_and_human_in_the_loop(tmp_path):
    at, service = make_app(tmp_path)
    at.text_area[0].set_value("Користувач може оцінити місто після візиту за шкалою оцінок.")
    at.button[0].click().run()  # кнопка форми «Запустити команду»
    assert any("FR-LIST-901" in m.value for m in at.markdown)
    save = next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)")
    assert save.disabled  # без підтвердження зберегти не можна
    at.text_input[0].set_value("Рецензент").run()
    at.checkbox[0].check().run()
    next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)").click().run()
    assert any("Збережено" in s.value for s in at.success)
    assert list((service.vault / "Inbox").glob("*.md"))


def test_missing_config_message(tmp_path, monkeypatch):
    monkeypatch.setenv("OBSIDIAN_VAULT", str(tmp_path / "немає"))
    at = AppTest.from_file("../streamlit_app.py", default_timeout=60).run()
    assert at.error and "Не вдалося запустити сервіс" in at.error[0].value


def test_model_error_is_shown_not_crashing(tmp_path):
    at, service = make_app(tmp_path)

    def broken(*_args, **_kwargs):
        raise RuntimeError("503 UNAVAILABLE")

    service.run_team = broken
    at.text_area[0].set_value("Користувач може оцінити місто після візиту за шкалою оцінок.")
    at.button[0].click().run()
    assert at.error and "Модель недоступна" in at.error[0].value
    assert not at.exception
