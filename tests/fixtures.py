"""Готові відповіді агентів для тестів."""

REQUEST = (
    "Користувач може позначити місто як заплановане з головної карти одним натисканням."
)
ANALYST = "requirements analyst"
CONSISTENCY = "consistency checker"
TESTER = "test designer"
LEAD = "requirements lead"

GOOD = {
    "id": "FR-LIST-901",
    "title": "Планування з карти",
    "statement": "Система MUST дозволяти додати місто до списку Planned з картки міста на карті.",
    "priority": "Should",
    "release": "MVP",
    "rationale": "Швидше планування поїздок.",
    "acceptance_criteria": [
        "Given місто не відвідане, When користувач натискає «Запланувати», Then місто з'являється в Planned",
        "Given місто вже відвідане, When користувач відкриває картку, Then кнопки «Запланувати» немає",
        "Given гість, When натискає «Запланувати», Then бачить пропозицію зареєструватися",
    ],
    "related_rules": ["BR-004"],
    "assumptions": [],
}
CONS = {"consistency": 5, "conflicts": []}
TESTS = {
    "testability": 4,
    "missing_cases": [],
    "test_cases": ["відвідане місто -> кнопки немає"],
}
APPROVE = {"decision": "APPROVE", "comments": []}
REVISE = {"decision": "REVISE", "comments": ["врахуй BR-004 для відвіданих міст"]}

KB_ASSISTANT = "assistant that answers questions about Flanr"
