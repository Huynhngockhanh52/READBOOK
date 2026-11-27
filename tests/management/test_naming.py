import pytest

from management.services.naming import parse_stem


@pytest.mark.parametrize("stem, title, year, marker", [
    ("Mastering Bitcoin (2023)", "Mastering Bitcoin", 2023, None),
    ("AI Agents for Offensive Security (2026) (chưa xong)", "AI Agents for Offensive Security", 2026, "chưa xong"),
    ("Agent Memory (2026)_non", "Agent Memory", 2026, "non"),
    ("The Vibe Coding Playbook (2026)_thamkhao", "The Vibe Coding Playbook", 2026, "tham khảo"),
    ("Context Engineering (2026) MEAP", "Context Engineering", 2026, "MEAP"),
    ("Book Without Year", "Book Without Year", None, None),
])
def test_parse_stem(stem, title, year, marker):
    parsed = parse_stem(stem)
    assert (parsed.title, parsed.year, parsed.marker) == (title, year, marker)
