from workbench.exporters import criterion_to_steps, save_to_vault, slugify, to_feature
from tests.fixtures import GOOD


def test_criterion_to_steps():
    assert criterion_to_steps("Given гість, When натискає кнопку, Then бачить вхід") == [
        "Given гість", "When натискає кнопку", "Then бачить вхід"]


def test_feature_has_tag_and_scenarios():
    feature = to_feature(GOOD)
    assert feature.startswith("@FR-LIST-901\nFeature: Планування з карти")
    assert feature.count("Scenario:") == 3
    assert "    Then місто з'являється в Planned" in feature


def test_save_never_overwrites(tmp_path):
    first = save_to_vault(tmp_path, "a", "FR-LIST-901 Планування")
    second = save_to_vault(tmp_path, "b", "FR-LIST-901 Планування")
    assert first.parent.name == "Inbox" and first != second
    assert first.read_text(encoding="utf-8") == "a"


def test_slugify_keeps_cyrillic():
    assert slugify("FR-LIST-901: Планування / карта?") == "FR-LIST-901 Планування карта"
