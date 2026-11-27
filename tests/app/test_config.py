from pathlib import Path

from app.config import ROOT_DIR, load_settings


def test_settings_file_sets_paths(tmp_path, monkeypatch):
    file = tmp_path / "settings.toml"
    file.write_text('sources_dir = "E:/BOOKS/sources"\ndata_dir = "my-data"\nport = 9000\n', encoding="utf-8")
    monkeypatch.setenv("READBOOK_SETTINGS", str(file))
    for name in ("READBOOK_SOURCES", "READBOOK_DATA", "READBOOK_PORT"):
        monkeypatch.delenv(name, raising=False)
    s = load_settings()
    assert s.sources_dir == Path("E:/BOOKS/sources")
    assert s.data_dir == (ROOT_DIR / "my-data").resolve()      # relative = inside READBOOK
    assert s.port == 9000


def test_environment_overrides_settings_file(tmp_path, monkeypatch):
    file = tmp_path / "settings.toml"
    file.write_text('sources_dir = "E:/BOOKS/sources"\n', encoding="utf-8")
    monkeypatch.setenv("READBOOK_SETTINGS", str(file))
    monkeypatch.setenv("READBOOK_SOURCES", str(tmp_path / "other"))
    assert load_settings().sources_dir == tmp_path / "other"


def test_missing_settings_file_uses_defaults(tmp_path, monkeypatch):
    monkeypatch.setenv("READBOOK_SETTINGS", str(tmp_path / "none.toml"))
    monkeypatch.delenv("READBOOK_SOURCES", raising=False)
    assert load_settings().sources_dir == (ROOT_DIR / "BOOKS").resolve()
