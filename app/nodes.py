"""Детерміновані вузли графа: перевірки і маршрутизація без LLM."""

import re

from google.adk import Context, Event

from .rules import BUSINESS_RULES

MAX_DRAFTS = 3  # скільки разів аналітик може переписати вимогу
MAX_REQUEST_CHARS = 2000
ID_FORMAT = re.compile(
    r"^FR-(AUTH|PROF|CITY|VIS|RATE|LIST|MAP|STAT|SRCH|SOC|PRIV)-\d{3}$"
)
KEYWORD = re.compile(r"\b(MUST NOT|MUST|SHOULD NOT|SHOULD|MAY)\b")
CYRILLIC = re.compile(r"[а-щьюяґєії]", re.IGNORECASE)
LATIN = re.compile(r"[a-z]", re.IGNORECASE)
# Слова, які за інструкцією лишаються англійською і не рахуються як текст
KEEP_ENGLISH = re.compile(
    r"\b(Given|When|Then|And|MUST NOT|MUST|SHOULD NOT|SHOULD|MAY|FR-[A-Z]+-\d+|BR-\d+)\b"
)
GHERKIN = re.compile(r"\bGiven\b.*\bWhen\b.*\bThen\b", re.IGNORECASE | re.DOTALL)


def as_text(node_input) -> str:
    """Перше повідомлення графа надходить як types.Content, а не рядок."""
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")


def intake(ctx: Context, node_input) -> Event:
    """Перевіряє запит користувача і готує стан."""
    text = as_text(node_input).strip()
    ctx.state["drafts"] = 0
    ctx.state["feedback"] = ""
    ctx.state["format_issues"] = []
    if len(text) < 15:
        return Event(
            route="reject", output="Опишіть функцію щонайменше одним реченням."
        )
    if len(text) > MAX_REQUEST_CHARS:
        return Event(
            route="reject",
            output=f"Запит довший за {MAX_REQUEST_CHARS} символів; скоротіть його.",
        )
    ctx.state["request"] = text
    return Event(route="ok", output=text)


def is_ukrainian(text: str) -> bool:
    """Текст українською: кириличних літер більше, ніж латинських (без ключових слів)."""
    rest = KEEP_ENGLISH.sub(" ", text)
    return len(CYRILLIC.findall(rest)) > len(LATIN.findall(rest))


def format_issues(req: dict) -> list[str]:
    """Формальні вимоги SRS Flanr, які перевіряє код, а не модель."""
    issues = []
    if not ID_FORMAT.match(str(req.get("id", ""))):
        issues.append(
            f"Ідентифікатор {req.get('id')!r} не відповідає формату FR-<AREA>-<NNN>."
        )
    keywords = KEYWORD.findall(str(req.get("statement", "")))
    if len(keywords) != 1:
        issues.append(
            f"Формулювання має містити рівно одне ключове слово RFC 2119, знайдено {len(keywords)}."
        )
    criteria = req.get("acceptance_criteria") or []
    if not 3 <= len(criteria) <= 6:
        issues.append(f"Потрібно 3-6 критеріїв приймання, отримано {len(criteria)}.")
    for i, criterion in enumerate(criteria, 1):
        if not GHERKIN.search(criterion):
            issues.append(f"Критерій {i} не має структури Given/When/Then.")
    text = " ".join([str(req.get("statement", "")), *map(str, criteria)])
    if text.strip() and not is_ukrainian(text):
        issues.append(
            "Формулювання і критерії мають бути українською (ключові слова Given/When/Then і MUST лишаються англійською)."
        )
    unknown = [r for r in req.get("related_rules") or [] if r not in BUSINESS_RULES]
    if unknown:
        issues.append(f"Посилання на неіснуючі бізнес-правила: {', '.join(unknown)}.")
    return issues


def format_check(ctx: Context, node_input) -> Event:
    """Guardrail після аналітика: невалідну вимогу повертаємо без витрат на рецензентів."""
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    issues = format_issues(node_input or {})
    if issues and ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ формат: " + " ".join(issues)
        return Event(route="fix", output=issues)
    ctx.state["format_issues"] = issues  # на останній спробі лише фіксуємо
    return Event(route="ok", output=node_input)


def gate(ctx: Context, node_input) -> Event:
    """Рішення керівника + перевірка конфліктів + ліміт ітерацій -> куди йти далі."""
    verdict = node_input or {}
    review = ctx.state.get("consistency_review") or {}
    # Конфлікт з неіснуючим правилом не рахуємо: рецензент його вигадав
    real_conflicts = [
        c for c in review.get("conflicts", []) if c.get("rule_id") in BUSINESS_RULES
    ]
    ctx.state["real_conflicts"] = len(real_conflicts)
    if verdict.get("decision") == "APPROVE":
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict)
    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        return Event(route="publish", output=verdict)
    ctx.state["feedback"] = "; ".join(verdict.get("comments", []))
    return Event(route="revise", output=verdict)


def render_report(state: dict) -> str:
    """Збирає підсумковий Markdown зі стану сесії у форматі SRS Flanr."""
    req = state.get("requirement") or {}
    cons = state.get("consistency_review") or {}
    tests = state.get("test_review") or {}
    verdict = state.get("verdict") or {}
    lines = [
        f"#### {req.get('id', 'FR-?')} — {req.get('title', 'Вимога')}",
        "",
        req.get("statement", ""),
        "",
        f"- Пріоритет: {req.get('priority', '?')}; реліз: {req.get('release', '?')}",
        f"- Пов'язані правила: {', '.join(req.get('related_rules', [])) or '—'}",
        f"- Обґрунтування: {req.get('rationale', '')}",
        "",
        "**Критерії приймання**",
        *[f"- {c}" for c in req.get("acceptance_criteria", [])],
        "",
        "**Припущення**",
        *[f"- {a}" for a in req.get("assumptions", [])],
        "",
        f"**Узгодженість з бізнес-правилами: {cons.get('consistency', '?')}/5**",
        *[
            f"- {c['rule_id']}: {c['problem']} → {c['fix']}"
            for c in cons.get("conflicts", [])
        ],
        "",
        f"**Тестування (тестованість {tests.get('testability', '?')}/5)**",
        *[f"- {t}" for t in tests.get("test_cases", [])],
        "",
        "**Рішення**",
        f"{verdict.get('decision', '?')} після {state.get('drafts', 0)} чернеток "
        f"(причина зупинки: {state.get('stop_reason', '?')}).",
    ]
    if verdict.get("comments"):
        title = (
            "Невиконані зауваження:"
            if verdict.get("decision") != "APPROVE"
            else "Подальші випадки для беклогу:"
        )
        lines += ["", title, *[f"- {c}" for c in verdict["comments"]]]
    if state.get("format_issues"):
        lines += ["", "Порушення формату:", *[f"- {i}" for i in state["format_issues"]]]
    return "\n".join(lines)


def publish(ctx: Context, node_input) -> Event:
    report = render_report(ctx.state.to_dict())
    ctx.state["report"] = report
    return Event(message=report, output=report)


def reject(ctx: Context, node_input) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)
