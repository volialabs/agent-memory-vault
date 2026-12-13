import pytest

from memvault import Note
from memvault.store import INDEX_HEADER
from conftest import TODAY


def test_init_creates_index(vault):
    assert vault.index_path.read_text() == INDEX_HEADER


def test_save_sets_updated_and_refuses_overwrite(vault):
    vault.save(Note("pantry-staples", "What to keep stocked"), today=TODAY)
    assert vault.get("pantry-staples").updated == TODAY
    with pytest.raises(FileExistsError):
        vault.save(Note("pantry-staples", "again"))
    vault.save(Note("pantry-staples", "again"), overwrite=True)
    assert vault.get("pantry-staples").description == "again"


def test_load_reports_bad_files_without_failing(kitchen):
    (kitchen.root / "broken.md").write_text("no frontmatter")
    notes, errors = kitchen.load()
    assert "sourdough-starter" in notes
    assert [e.path.name for e in errors] == ["broken.md"]


def test_link_appends_to_related_line_once(kitchen):
    assert kitchen.link("bake-schedule", "flour-types") is True
    body = kitchen.get("bake-schedule").body
    assert body.rstrip().endswith("Related: [[sourdough-starter]], [[flour-types]]")
    assert kitchen.link("bake-schedule", "flour-types") is False


def test_link_creates_related_line(kitchen):
    kitchen.link("knife-sharpening", "bake-schedule")
    assert kitchen.get("knife-sharpening").body.endswith("\n\nRelated: [[bake-schedule]]")


def test_index_groups_by_type(kitchen):
    text = kitchen.index_path.read_text()
    assert text.index("## Fact") < text.index("## Howto") < text.index("## Reference")
    assert "- [[bake-schedule]] - Weekend loaf timeline" in text
    assert set(kitchen.indexed_names()) == set(kitchen.notes())
