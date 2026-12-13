from __future__ import annotations

import re
from collections import defaultdict
from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from .note import Note

# [[target]], [[target|label]] and [[target#heading]] all point at "target".
WIKILINK_RE = re.compile(r"\[\[([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|[^\[\]]*)?\]\]")


def extract_links(text: str) -> list[str]:
    """Wikilink targets in order of first appearance, without duplicates."""
    seen: dict[str, None] = {}
    for match in WIKILINK_RE.finditer(text):
        seen.setdefault(match.group(1).strip().lower(), None)
    return list(seen)


class LinkGraph:
    def __init__(self, notes: Iterable[Note]):
        self.names: set[str] = set()
        self._out: dict[str, list[str]] = {}
        self._in: dict[str, set[str]] = defaultdict(set)
        for note in notes:
            self.names.add(note.name)
            self._out[note.name] = note.links
        for src, targets in self._out.items():
            for dst in targets:
                self._in[dst].add(src)

    def outgoing(self, name: str) -> list[str]:
        return list(self._out.get(name, []))

    def backlinks(self, name: str) -> list[str]:
        return sorted(self._in.get(name, ()))

    def neighbors(self, name: str) -> set[str]:
        linked = set(self.outgoing(name)) | set(self.backlinks(name))
        return {n for n in linked if n in self.names and n != name}

    def broken(self) -> list[tuple[str, str]]:
        return sorted(
            (src, dst)
            for src, targets in self._out.items()
            for dst in targets
            if dst not in self.names
        )

    def orphans(self) -> list[str]:
        return sorted(n for n in self.names if not self.neighbors(n))
