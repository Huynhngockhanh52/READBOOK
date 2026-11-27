from management.repositories import books as books_repo
from management.repositories import fields as fields_repo
from management.services import classifier, scanner, taxonomy


def test_pdf_and_epub_of_one_title_become_one_book(con, settings):
    report = scanner.sync(con, settings)
    assert report.added == 4 and report.books == 3
    book = books_repo.get_for_api(con, books_repo.find_by_stem(con, "Black Hat Bash (2024)")["id"])
    assert sorted(f["format"] for f in book["files"]) == ["epub", "pdf"]
    assert (book["title"], book["year"]) == ("Black Hat Bash", 2024)


def test_every_book_gets_a_cover(con, settings):
    scanner.sync(con, settings)
    for book in books_repo.list_for_api(con):
        assert book["cover"], book["stem"]
        assert (settings.covers_dir / book["cover"]).exists()


def test_removed_file_is_dropped_and_book_hidden(con, settings):
    scanner.sync(con, settings)
    (settings.sources_dir / "Malware Data Science (2018).pdf").unlink()
    report = scanner.sync(con, settings)
    assert report.removed == 1
    assert "Malware Data Science (2018)" not in {b["stem"] for b in books_repo.list_for_api(con)}


def test_empty_book_folder_does_not_wipe_the_library(con, settings):
    scanner.sync(con, settings)
    for f in settings.sources_dir.iterdir():
        f.unlink()                                   # e.g. books not copied yet
    report = scanner.sync(con, settings)
    assert report.removed == 0 and report.warning
    assert len(books_repo.list_for_api(con)) == 3


def test_missing_book_folder_does_not_wipe_the_library(con, settings, tmp_path):
    from dataclasses import replace
    scanner.sync(con, settings)
    report = scanner.sync(con, replace(settings, sources_dir=tmp_path / "not-there"))
    assert report.removed == 0 and report.warning
    assert len(books_repo.list_for_api(con)) == 3


def test_classifier_guesses_from_title(con, settings):
    taxonomy.seed(con, settings.taxonomy_file)
    scanner.sync(con, settings)
    classifier.classify_unassigned(con)
    malware = books_repo.get_for_api(con, books_repo.find_by_stem(con, "Malware Data Science (2018)")["id"])
    names = fields_repo.paths(con)
    assert malware["fields_auto"] is True
    assert [names[f] for f in malware["field_ids"]] == ["AI Security/AI for Cybersecurity/Defensive AI",
                                                       "Malware & Reverse Engineering/Malware Analysis"]


def test_guess_never_returns_two_fields_on_one_branch():
    paths = classifier.guess("Malware Analysis Techniques", None)
    assert paths == ["Malware & Reverse Engineering/Malware Analysis"]
    assert classifier.guess("Something Unrelated", None) == [classifier.FALLBACK]
