from datetime import date

import pytest

from memvault.note import Note, NoteError, parse_frontmatter, parse_note, render_note


def test_round_trip_keeps_every_field():
    note = Note(
        name="cast-iron-care",
        description="Dry on the stove, thin coat of oil: never soak",
        type="howto",
        tags=["kitchen", "cast-iron"],
        updated=date(2026, 3, 4),
        body="Heat until it just smokes.\n\nRelated: [[pantry-staples]]",
    )
    again = parse_note(render_note(note))
    assert again == note


def test_values_with_colons_and_hashes_are_quoted():
    text = render_note(Note("ratios", "Bread: 100% flour, 70% water # baker's math"))
    assert 'description: "Bread: 100% flour' in text
    assert parse_note(text).description == "Bread: 100% flour, 70% water # baker's math"


def test_lists_and_quotes_parse():
    fields, body = parse_frontmatter("---\nname: x\ntags: [a, 'b', \"c d\"]\n---\nhello\n")
    assert fields["tags"] == ["a", "b", "c d"]
    assert body == "hello\n"


@pytest.mark.parametrize(
    "text, message",
    [
        ("no frontmatter here", "missing frontmatter"),
        ("---\nname: x\n---\n", "missing `description`"),
        ("---\nname: x\ndescription: y\nupdated: last week\n---\n", "YYYY-MM-DD"),
        ("---\nname: x\njust words\n---\n", "expected `key: value`"),
        ("---\nname: Not_OK\ndescription: y\n---\n", "bad note name"),
        ("---\nname: x\ndescription: y\ntype: rumor\n---\n", "unknown type"),
    ],
)
def test_bad_notes_raise_clear_errors(text, message):
    with pytest.raises(NoteError, match=message):
        parse_note(text)


def test_blank_description_rejected():
    with pytest.raises(NoteError):
        Note("x", "   ")
