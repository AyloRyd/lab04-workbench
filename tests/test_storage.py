import sqlite3

import pytest

from workbench.storage import HistoryStore


def test_add_rate_summary(tmp_path):
    store = HistoryStore(tmp_path / "db.sqlite")
    a = store.add("team", "запит", "звіт", 4, 1000, 10.0, "approved")
    store.add("ask", "питання", "відповідь", 2, 300, 2.0)
    store.rate(a, 1)
    store.mark_saved(a, "/vault/Inbox/x.md")
    s = store.summary()
    assert s["runs"] == 2 and s["avg_calls"] == 3 and s["positive_share"] == 1 and s["saved"] == 1


def test_check_constraints(tmp_path):
    store = HistoryStore(tmp_path / "db.sqlite")
    with pytest.raises(sqlite3.IntegrityError):
        store.add("delete", "x", "y", 0, 0, 0.0)
