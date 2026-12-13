from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from itertools import combinations
from typing import Optional

from .links import LinkGraph
from .note import Note
from .search import tokenize
from .store import Vault


@dataclass(frozen=True)
class Issue:
    kind: str
    note: str
    message: str

    def __str__(self) -> str:
        return f"{self.kind:<12} {self.note}: {self.message}"


def shingles(text: str, k: int = 3) -> set[tuple[str, ...]]:
    words = tokenize(text)
    if len(words) < k:
        return {tuple(words)} if words else set()
    return {tuple(words[i : i + k]) for i in range(len(words) - k + 1)}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def find_duplicates(notes: dict[str, Note], threshold: float = 0.6) -> list[tuple[str, str, float]]:
    sigs = {name: shingles(f"{n.description} {n.body}") for name, n in notes.items()}
    pairs = []
    for a, b in combinations(sorted(notes), 2):
        sim = jaccard(sigs[a], sigs[b])
        if sim >= threshold:
            pairs.append((a, b, sim))
    return pairs


def find_stale(notes: dict[str, Note], today: date, max_age_days: int) -> list[Issue]:
    cutoff = today - timedelta(days=max_age_days)
    issues = []
    for name, note in sorted(notes.items()):
        if note.updated is None:
            issues.append(Issue("undated", name, "no `updated` date, so staleness cannot be checked"))
        elif note.updated < cutoff:
            age = (today - note.updated).days
            issues.append(Issue("stale", name, f"last updated {age} days ago; re-check it or delete it"))
    return issues


def lint(
    vault: Vault,
    today: Optional[date] = None,
    max_age_days: int = 180,
    dup_threshold: float = 0.6,
) -> list[Issue]:
    today = today or date.today()
    notes, errors = vault.load()
    issues = [Issue("invalid", e.path.name, e.message) for e in errors]

    for name, note in sorted(notes.items()):
        if note.path and note.path.stem != name:
            issues.append(Issue("misnamed", name, f"file is {note.path.name}, expected {name}.md"))

    graph = LinkGraph(notes.values())
    issues += [Issue("broken-link", src, f"[[{dst}]] has no note") for src, dst in graph.broken()]
    issues += [Issue("orphan", n, "no links in or out; link it to something related") for n in graph.orphans()]

    indexed = set(vault.indexed_names())
    issues += [Issue("unindexed", n, "missing from index.md") for n in sorted(set(notes) - indexed)]
    issues += [Issue("index-ghost", n, "listed in index.md but no such note") for n in sorted(indexed - set(notes))]

    issues += find_stale(notes, today, max_age_days)
    issues += [
        Issue("duplicate", a, f"{sim:.0%} similar to {b}; merge them")
        for a, b, sim in find_duplicates(notes, dup_threshold)
    ]
    return issues
