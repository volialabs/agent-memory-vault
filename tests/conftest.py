from datetime import date

import pytest

from memvault import Note, Vault

TODAY = date(2026, 6, 1)


@pytest.fixture
def vault(tmp_path):
    return Vault.init(tmp_path / "vault")


@pytest.fixture
def kitchen(vault):
    """A small linked vault: starter <- schedule, starter <-> flour, plus one orphan."""
    notes = [
        Note("sourdough-starter", "Feed the starter 1:1:1 flour, water, starter by weight", body=(
            "Keep it at room temperature and feed twice a day.\n"
            "Ready when it doubles in four to six hours.\n\nRelated: [[flour-types]]"
        )),
        Note("bake-schedule", "Weekend loaf timeline from Friday night to Sunday morning", type="howto", body=(
            "Friday 21:00 levain. Saturday mix, fold, shape, cold retard. Sunday bake at 250C.\n\n"
            "Related: [[sourdough-starter]]"
        )),
        Note("flour-types", "Bread flour vs whole wheat vs rye: protein and water uptake", type="reference",
             body="Rye ferments faster. Related: [[sourdough-starter]]"),
        Note("knife-sharpening", "Whetstone angles and a simple routine", type="howto",
             body="Hold about 15 degrees. Finish on the 6000 side."),
    ]
    for note in notes:
        vault.save(note, today=TODAY)
    vault.write_index()
    return vault
