"""Бізнес-правила Flanr (скорочено з SRS кваліфікаційної роботи, розділ 3).

Їх бачить агент перевірки узгодженості, а детермінований вузол перевіряє, що
кожне посилання на правило веде на наявний ідентифікатор.
"""

BUSINESS_RULES: dict[str, str] = {
    "BR-001": "A city is any settlement of OSM type city, town, village or hamlet; districts (suburb, quarter, neighbourhood, borough) are not cities; a country capital is always a city.",
    "BR-002": "A visit after the user's registration date MUST have a date; a visit before it MAY have none.",
    "BR-003": "A visit date has precision day, month or year and MUST NOT be in the future.",
    "BR-004": "A city is in at most one default list, Visited or Planned; logging a visit removes it from Planned; a visited city cannot be added to Planned.",
    "BR-005": "A user can rate a city only with at least one visit or a lived-in mark; when this stops being true the rating is deleted after a warning and confirmation.",
    "BR-006": "City ratings use 1 to 10 in steps of 0.5; the subjective rating is required, criteria ratings are optional.",
    "BR-007": "The criteria average is suggested as the subjective rating, rounded to the nearest 0.5, halves up.",
    "BR-008": "Each user has at most one rating per city; changing it replaces the previous value.",
    "BR-009": "The community rating is the mean of all users' subjective ratings, including private profiles, shown with two decimals and the number of ratings.",
    "BR-011": "The user decides what counts as a visit.",
    "BR-012": "Time-based statistics use only dated visits.",
    "BR-013": "All user content is public by default.",
    "BR-014": "Importing external location history MUST NOT create, change or delete visits.",
    "BR-015": "Core functionality (visits, ratings, lists, map, basic statistics) MUST always be free and unlimited.",
    "BR-016": "A user can mark lived-in cities: at most one current and any number of past; a lived-in city counts as visited without visits.",
    "BR-017": "A city MAY belong to one municipality, which is reference data and cannot be visited or rated.",
}


def rules_text() -> str:
    return "\n".join(f"{rid}: {text}" for rid, text in BUSINESS_RULES.items())
