"""Справжні запуски робочого місця (Gemini + база знань) через сервісний шар.

uv run python -m eval.real_runs -> записи в workbench.db, eval/real_runs.json
Той самий сервіс викликає інтерфейс Streamlit, тому журнал однаковий.
"""

import json
import time
from pathlib import Path

from workbench.service import build_service

ASK = [
    "Чи може користувач оцінити місто, у якому жив, але куди окремо не їздив?",
    "Чому Flanr імпортує міста з Geofabrik, а не з Geoapify?",
    "Що відбувається з оцінкою, якщо видалити останній візит?",
    "Чи може місто бути одночасно у відвіданих і запланованих?",
    "Як Flanr заробляє на бронюванні житла?",
]
TEAM = [
    "Користувач може позначити місто як заплановане прямо з картки міста на карті одним натисканням.",
    "Користувач може відфільтрувати свої відвідані міста за роком першого візиту.",
    "Користувач може позначити місто, де жив раніше, з періодом проживання від і до.",
    "Користувач бачить на сторінці міста, скільки його підписок уже відвідали це місто.",
    "Користувач може експортувати свої відвідані міста у CSV.",
]


def main() -> None:
    service = build_service()
    log = []
    for kind, items in (("ask", ASK), ("team", TEAM)):
        for text in items:
            started = time.perf_counter()
            if kind == "ask":
                answer = service.ask(text)
                entry = {"kind": kind, "run_id": answer.run_id, "input": text, "output": answer.text,
                         "sources": [s["label"] for s in answer.sources], "invalid": answer.invalid_citations}
            else:
                run = service.run_team(text)
                entry = {"kind": kind, "run_id": run.run_id, "input": text, "requirement_id": run.requirement.get("id"),
                         "stop_reason": run.result.state.get("stop_reason"), "drafts": run.result.state.get("drafts"),
                         "kb_context_found": run.kb_context.startswith("<fragment"), "report": run.report}
            entry["seconds"] = round(time.perf_counter() - started, 2)
            log.append(entry)
            print(json.dumps({k: v for k, v in entry.items() if k not in ("output", "report")}, ensure_ascii=False),
                  flush=True)
            time.sleep(15)
    Path("eval/real_runs.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
