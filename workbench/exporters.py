"""Перетворення результатів команди на артефакти життєвого циклу ПЗ.

Артефакт етапу аналізу вимог Flanr -- запис вимоги у форматі SRS (Markdown, як у
docs/SRS.md проєкту) і файл .feature з критеріями приймання: з нього на етапі
тестування генерують каркас наскрізних тестів (Playwright + playwright-bdd, pytest-bdd).
"""

import re
from datetime import date
from pathlib import Path

STEP = re.compile(r"\b(Given|When|Then|And)\b\s*", re.IGNORECASE)


def criterion_to_steps(criterion: str) -> list[str]:
    """"Given A, When B, Then C" -> ["Given A", "When B", "Then C"]."""
    pieces = STEP.split(criterion)
    steps, keyword = [], None
    for piece in pieces:
        if STEP.fullmatch(piece + " "):
            keyword = piece.capitalize()
        elif keyword and piece.strip(" ,;."):
            steps.append(f"{keyword} {piece.strip(' ,;.')}")
            keyword = None
    return steps


def to_feature(req: dict) -> str:
    """Файл .feature для BDD-фреймворків з тегом ідентифікатора вимоги."""
    lines = [f"@{req.get('id', 'FR-UNKNOWN')}", f"Feature: {req.get('title', 'Requirement')}",
             f"  {req.get('statement', '')}", ""]
    for i, criterion in enumerate(req.get("acceptance_criteria", []), 1):
        lines.append(f"  Scenario: Критерій {i}")
        lines += [f"    {step}" for step in criterion_to_steps(criterion)]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def slugify(title: str) -> str:
    """Безпечне ім'я файла: літери (зокрема кирилиця), цифри, пробіли, дефіси."""
    cleaned = re.sub(r"[^\w\s-]", "", title, flags=re.UNICODE).strip()
    return re.sub(r"\s+", " ", cleaned)[:80] or "requirement"


def to_vault_note(req: dict, report: str, run_id: str, reviewer: str) -> str:
    tags = "[вимоги, згенеровано, погоджено]"
    return (f"---\ntags: {tags}\nsource: \"workbench run {run_id}\"\napproved_by: \"{reviewer}\"\n"
            f"requirement_id: \"{req.get('id', '')}\"\nupdated: {date.today().isoformat()}\n---\n"
            f"{report}\n")


def save_to_vault(vault: Path, note_text: str, title: str, folder: str = "Inbox") -> Path:
    """Пише нотатку лише в папку Inbox сховища і ніколи не перезаписує наявну."""
    target_dir = (vault / folder).resolve()
    if not target_dir.is_relative_to(vault.resolve()):
        raise ValueError("folder outside the vault")
    target_dir.mkdir(parents=True, exist_ok=True)
    base = slugify(title)
    path, n = target_dir / f"{base}.md", 2
    while path.exists():
        path, n = target_dir / f"{base} ({n}).md", n + 1
    path.write_text(note_text, encoding="utf-8")
    return path
