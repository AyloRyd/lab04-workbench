"""Робоче місце аналітика вимог Flanr: база знань + команда агентів.

Запуск: uv run streamlit run streamlit_app.py
"""

import pandas as pd
import streamlit as st

from workbench.service import WorkbenchService, build_service

MAX_TEAM_RUNS = 10  # захист квоти: запусків команди за сесію
NODE_LABELS = {
    "intake": "Перевірка запиту",
    "retrieve_context": "Пошук правил Flanr у базі знань",
    "requirements_analyst": "Аналітик пише вимогу",
    "format_check": "Перевірка формату SRS",
    "consistency_checker": "Перевірка узгодженості з бізнес-правилами",
    "test_designer": "Тест-дизайнер",
    "reviews": "Збирання рецензій",
    "requirements_lead": "Керівник вимог",
    "gate": "Рішення",
    "publish": "Формування запису SRS",
    "reject": "Запит відхилено",
}

st.set_page_config(page_title="Робоче місце аналітика вимог Flanr", page_icon="🧭", layout="wide")


@st.cache_resource
def cached_service() -> WorkbenchService:
    return build_service()


def get_service() -> WorkbenchService | None:
    if "service" in st.session_state:  # тести підставляють свій сервіс
        return st.session_state["service"]
    try:
        return cached_service()
    except Exception as exc:  # немає ключа, індексу чи сховища
        st.error(f"Не вдалося запустити сервіс: {exc}")
        st.info("Перевірте .env (GEMINI_API_KEY, OBSIDIAN_VAULT, CHROMA_PATH) і виконайте індексацію: "
                "uv run python -m kb.indexer")
        return None


service = get_service()
if service is None:
    st.stop()

state = st.session_state
state.setdefault("messages", [])
state.setdefault("team_runs", 0)

st.title("Робоче місце аналітика вимог Flanr")
tab_ask, tab_team, tab_history = st.tabs(["Питання до бази знань", "Команда агентів", "Історія і метрики"])

# ---------------------------------------------------------------- База знань
with tab_ask:
    for message in state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    question = st.chat_input("Запитайте про правила і рішення Flanr")
    if question:
        state.messages.append({"role": "user", "content": question})
        with st.status("Агент шукає в базі знань…", expanded=False) as status:

            def log(event: dict) -> None:
                if event["author"] != "user" and event["text"]:
                    status.write(f"{event['author']}: {event['text'][:80]}")

            try:
                answer = service.ask(question, on_event=log)
            except Exception as exc:  # 503/429 після всіх повторних спроб, мережа
                status.update(label="Помилка моделі", state="error")
                st.error(f"Модель недоступна, спробуйте пізніше: {exc}")
                st.stop()
            status.update(label="Відповідь готова", state="complete")
        sources = "\n".join(f"- [{s['label']}]({s['url']})" for s in answer.sources)
        content = answer.linked_text + (f"\n\n**Фрагменти, знайдені агентом:**\n{sources}" if sources else "")
        if answer.invalid_citations:
            content += "\n\n:warning: Посилання без підтвердження: " + ", ".join(answer.invalid_citations)
        state.messages.append({"role": "assistant", "content": content})
        st.rerun()

# ---------------------------------------------------------------- Команда агентів
with tab_team:
    left = MAX_TEAM_RUNS - state.team_runs
    st.caption(f"Залишилось запусків команди в цій сесії: {left}")
    with st.form("team_form"):
        request = st.text_area("Опис функції Flanr", height=120,
                               placeholder="Користувач може позначити місто як заплановане з картки міста.")
        submitted = st.form_submit_button("Запустити команду", disabled=left <= 0)
    if submitted and request.strip():
        state.team_runs += 1
        with st.status("Команда працює…", expanded=True) as status:

            def show(event: dict) -> None:
                base = event["node"].split("@")[0]
                if base in NODE_LABELS:
                    route = f" → {event['route']}" if event["route"] else ""
                    status.write(f"{NODE_LABELS[base]}{route}")

            try:
                state.last_run = service.run_team(request.strip(), on_event=show)
            except Exception as exc:  # 503/429 після всіх повторних спроб, мережа
                status.update(label="Помилка моделі", state="error")
                st.error(f"Модель недоступна, спробуйте пізніше: {exc}")
                st.stop()
            status.update(label="Готово", state="complete", expanded=False)
    run = state.get("last_run")
    if run:
        cols = st.columns(4)
        cols[0].metric("Чернеток", run.result.state.get("drafts", "—"))
        cols[1].metric("Викликів LLM", sum(run.result.llm_calls.values()))
        cols[2].metric("Токенів", run.result.tokens)
        cols[3].metric("Час, с", run.result.seconds)
        with st.expander("Контекст з бази знань, який отримав аналітик"):
            st.text(run.kb_context or "—")
        st.markdown(run.report)
        c1, c2 = st.columns(2)
        req_id = run.requirement.get("id", "requirement")
        c1.download_button("Завантажити запис SRS .md", run.report, file_name=f"{req_id}.md")
        if run.feature:
            c2.download_button("Завантажити .feature", run.feature, file_name=f"{req_id}.feature")
        st.subheader("Перевірка людиною")
        reviewer = st.text_input("Ваше ім'я")
        confirmed = st.checkbox("Я перевірив вимогу, критерії і зауваження щодо бізнес-правил")
        if st.button("Зберегти в Obsidian (Inbox)", disabled=not (confirmed and reviewer.strip())):
            path = service.save_requirement(run, reviewer)
            st.success(f"Збережено: {path.name}. Переіндексуйте базу знань.")
        rating = st.feedback("thumbs", key=f"rate_{run.run_id}")
        if rating is not None:
            service.rate(run.run_id, positive=bool(rating))

# ---------------------------------------------------------------- Історія
with tab_history:
    summary = service.history.summary()
    cols = st.columns(4)
    cols[0].metric("Запусків", summary["runs"] or 0)
    cols[1].metric("Сер. викликів LLM", round(summary["avg_calls"] or 0, 1))
    cols[2].metric("Сер. час, с", round(summary["avg_seconds"] or 0, 1))
    share = summary["positive_share"]
    cols[3].metric("Позитивних оцінок", f"{share * 100:.0f} %" if share is not None else "—")
    rows = service.history.list()
    if rows:
        frame = pd.DataFrame(rows)
        st.dataframe(frame, hide_index=True, use_container_width=True)
        st.download_button("Експорт журналу CSV", frame.to_csv(index=False), file_name="workbench_runs.csv")
    else:
        st.info("Журнал порожній.")
