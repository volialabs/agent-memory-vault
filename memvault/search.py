"""BM25 over note text, plus a one-hop boost from the link graph.

A note that links to (or is linked from) a strong text match gets a share of that
match's score. That is how a query for "starter" can surface the bread schedule note
that never uses the word but links to [[sourdough-starter]].
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable

from .links import LinkGraph
from .note import Note

TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(
    "a an and are as at be but by for from has have in is it its of on or so that the "
    "this to was were will with".split()
)


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


def _document(note: Note) -> list[str]:
    # Name and description are what an agent sees in the index, so they count twice.
    head = tokenize(f"{note.title} {note.description} {' '.join(note.tags)}")
    return head * 2 + tokenize(note.body)


@dataclass(frozen=True)
class Hit:
    name: str
    score: float
    text_score: float
    link_score: float
    snippet: str


class SearchIndex:
    def __init__(self, notes: Iterable[Note], k1: float = 1.5, b: float = 0.75):
        self.notes = {n.name: n for n in notes}
        self.graph = LinkGraph(self.notes.values())
        self.k1, self.b = k1, b
        self._tf = {name: Counter(_document(n)) for name, n in self.notes.items()}
        self._len = {name: sum(tf.values()) for name, tf in self._tf.items()}
        self._avg_len = (sum(self._len.values()) / len(self._len)) if self._len else 0.0
        df: Counter = Counter()
        for tf in self._tf.values():
            df.update(tf.keys())
        n = len(self._tf)
        self._idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def text_scores(self, query: str) -> dict[str, float]:
        terms = tokenize(query)
        scores: dict[str, float] = {}
        for name, tf in self._tf.items():
            norm = self.k1 * (1 - self.b + self.b * self._len[name] / (self._avg_len or 1))
            score = 0.0
            for term in terms:
                f = tf.get(term, 0)
                if f:
                    score += self._idf[term] * f * (self.k1 + 1) / (f + norm)
            if score > 0:
                scores[name] = score
        return scores

    def search(self, query: str, limit: int = 10, link_weight: float = 0.3) -> list[Hit]:
        text = self.text_scores(query)
        hits = []
        for name in self.notes:
            linked = [text[n] for n in self.graph.neighbors(name) if n in text]
            link = link_weight * max(linked) if linked else 0.0
            own = text.get(name, 0.0)
            if own + link > 0:
                hits.append(Hit(name, own + link, own, link, self._snippet(name, query)))
        hits.sort(key=lambda h: (-h.score, h.name))
        return hits[:limit]

    def _snippet(self, name: str, query: str, width: int = 100) -> str:
        terms = set(tokenize(query))
        note = self.notes[name]
        for line in note.body.splitlines():
            if terms & set(tokenize(line)):
                line = line.strip()
                return line if len(line) <= width else line[: width - 3].rstrip() + "..."
        return note.description


def search(notes: Iterable[Note], query: str, limit: int = 10, link_weight: float = 0.3) -> list[Hit]:
    return SearchIndex(notes).search(query, limit, link_weight)
