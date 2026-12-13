from datetime import date

from memvault import Note
from memvault.lint import find_duplicates, jaccard, lint, shingles
from conftest import TODAY


def kinds(issues):
    return sorted((i.kind, i.note) for i in issues)


def test_kitchen_vault_only_has_the_orphan(kitchen):
    assert kinds(lint(kitchen, today=TODAY)) == [("orphan", "knife-sharpening")]


def test_reports_index_drift_broken_links_and_bad_files(kitchen):
    kitchen.save(Note("new-note", "not in the index yet", body="[[nowhere]] [[flour-types]]"), today=TODAY)
    kitchen.path_for("flour-types").rename(kitchen.root / "flour.md")
    (kitchen.root / "junk.md").write_text("hello")
    found = kinds(lint(kitchen, today=TODAY))
    assert ("broken-link", "new-note") in found
    assert ("unindexed", "new-note") in found
    assert ("misnamed", "flour-types") in found
    assert ("invalid", "junk.md") in found


def test_index_ghost(kitchen):
    kitchen.path_for("knife-sharpening").unlink()
    assert ("index-ghost", "knife-sharpening") in kinds(lint(kitchen, today=TODAY))


def test_stale_and_undated(kitchen):
    later = date(2027, 1, 1)
    found = kinds(lint(kitchen, today=later, max_age_days=180))
    assert ("stale", "bake-schedule") in found
    (kitchen.root / "no-date.md").write_text("---\nname: no-date\ndescription: d\n---\n[[bake-schedule]]\n")
    assert ("undated", "no-date") in kinds(lint(kitchen, today=TODAY))


def test_shingles_and_jaccard():
    assert shingles("one two") == {("one", "two")}
    assert shingles("") == set()
    assert jaccard({1, 2}, {2, 3}) == 1 / 3
    assert jaccard(set(), {1}) == 0.0


def test_near_duplicates_are_flagged():
    text = "keep the cast iron pan dry and wipe a thin coat of oil after every wash"
    notes = {
        "pan-care": Note("pan-care", "cast iron", body=text),
        "skillet-care": Note("skillet-care", "cast iron", body=text + " please"),
        "dal": Note("dal", "weeknight lentils", body="red lentils, cumin, garlic, lemon"),
    }
    pairs = find_duplicates(notes, threshold=0.6)
    assert [(a, b) for a, b, _ in pairs] == [("pan-care", "skillet-care")]


def test_shipped_example_vault_is_clean():
    from pathlib import Path

    from memvault import Vault

    example = Vault(Path(__file__).parent.parent / "examples" / "vault")
    assert lint(example, today=date(2026, 6, 1)) == []
    assert example.index_path.read_text() == example.render_index()
