from memvault.search import SearchIndex, tokenize


def test_tokenize_drops_stopwords_and_punctuation():
    assert tokenize("The starter, and THE flour!") == ["starter", "flour"]


def test_best_text_match_ranks_first(kitchen):
    hits = SearchIndex(kitchen.notes().values()).search("feed starter")
    assert hits[0].name == "sourdough-starter"
    assert hits[0].text_score > 0
    assert "feed" in hits[0].snippet.lower()


def test_linked_note_surfaces_without_matching_words(kitchen):
    hits = {h.name: h for h in SearchIndex(kitchen.notes().values()).search("doubles")}
    assert hits["sourdough-starter"].text_score > 0
    # bake-schedule never says "doubles" but links to the starter note
    assert hits["bake-schedule"].text_score == 0
    assert hits["bake-schedule"].link_score > 0
    assert "knife-sharpening" not in hits


def test_link_boost_can_be_switched_off(kitchen):
    hits = SearchIndex(kitchen.notes().values()).search("doubles", link_weight=0)
    assert [h.name for h in hits] == ["sourdough-starter"]


def test_description_outweighs_body(vault):
    from memvault import Note

    vault.save(Note("a", "rye bread notes", body="general text"))
    vault.save(Note("b", "general text", body="rye bread was mentioned once"))
    hits = SearchIndex(vault.notes().values()).search("rye")
    assert [h.name for h in hits] == ["a", "b"]


def test_empty_vault_and_empty_query(vault):
    assert SearchIndex([]).search("anything") == []
    assert SearchIndex(vault.notes().values()).search("the and") == []
