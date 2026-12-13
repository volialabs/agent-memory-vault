from memvault.links import LinkGraph, extract_links
from memvault.note import Note


def test_extract_handles_labels_headings_and_duplicates():
    text = "See [[Flour-Types]], [[bake-schedule|the plan]] and [[flour-types#rye]]. Not [this]."
    assert extract_links(text) == ["flour-types", "bake-schedule"]


def test_graph_queries():
    graph = LinkGraph([
        Note("a", "a", body="[[b]] [[missing]]"),
        Note("b", "b", body="[[a]]"),
        Note("c", "c", body="[[b]]"),
        Note("lonely", "nobody links here"),
    ])
    assert graph.outgoing("a") == ["b", "missing"]
    assert graph.backlinks("b") == ["a", "c"]
    assert graph.neighbors("b") == {"a", "c"}
    assert graph.broken() == [("a", "missing")]
    assert graph.orphans() == ["lonely"]


def test_self_link_does_not_count_as_a_neighbor():
    graph = LinkGraph([Note("a", "a", body="[[a]]")])
    assert graph.orphans() == ["a"]
