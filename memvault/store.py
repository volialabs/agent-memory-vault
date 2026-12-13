from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Optional

from .links import extract_links
from .note import NOTE_TYPES, Note, NoteError, parse_note, render_note

INDEX_NAME = "index.md"
INDEX_HEADER = "# Index\n\nOne line per note. Regenerate with `memvault index`.\n"


@dataclass(frozen=True)
class LoadError:
    path: Path
    message: str


def atomic_write(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


class Vault:
    """A directory of `<name>.md` notes plus a generated `index.md`."""

    def __init__(self, root: Path | str):
        self.root = Path(root)
        self.index_path = self.root / INDEX_NAME

    @classmethod
    def init(cls, root: Path | str) -> "Vault":
        vault = cls(root)
        vault.root.mkdir(parents=True, exist_ok=True)
        if not vault.index_path.exists():
            atomic_write(vault.index_path, INDEX_HEADER)
        return vault

    def path_for(self, name: str) -> Path:
        return self.root / f"{name}.md"

    def load(self) -> tuple[dict[str, Note], list[LoadError]]:
        notes: dict[str, Note] = {}
        errors: list[LoadError] = []
        for path in sorted(self.root.glob("*.md")):
            if path.name == INDEX_NAME:
                continue
            try:
                note = parse_note(path.read_text(encoding="utf-8"), path=path)
            except (NoteError, UnicodeDecodeError) as exc:
                errors.append(LoadError(path, str(exc)))
                continue
            notes[note.name] = note
        return notes, errors

    def notes(self) -> dict[str, Note]:
        return self.load()[0]

    def get(self, name: str) -> Note:
        path = self.path_for(name)
        if not path.exists():
            raise KeyError(name)
        return parse_note(path.read_text(encoding="utf-8"), path=path)

    def save(self, note: Note, *, overwrite: bool = False, today: Optional[date] = None) -> Path:
        path = self.path_for(note.name)
        if path.exists() and not overwrite:
            raise FileExistsError(f"{path} already exists (pass overwrite=True to replace it)")
        note = replace(note, updated=today or date.today(), path=path)
        atomic_write(path, render_note(note))
        return path

    def link(self, src: str, dst: str, *, today: Optional[date] = None) -> bool:
        """Add [[dst]] to src's `Related:` line. Returns False if the link was already there."""
        note = self.get(src)
        if dst in note.links:
            return False
        lines = note.body.rstrip("\n").split("\n") if note.body.strip() else []
        for i, line in enumerate(lines):
            if line.startswith("Related:"):
                lines[i] = f"{line.rstrip()}, [[{dst}]]"
                break
        else:
            lines += ["", f"Related: [[{dst}]]"] if lines else [f"Related: [[{dst}]]"]
        self.save(replace(note, body="\n".join(lines)), overwrite=True, today=today)
        return True

    def render_index(self, notes: Optional[dict[str, Note]] = None) -> str:
        notes = self.notes() if notes is None else notes
        out = [INDEX_HEADER.rstrip("\n")]
        for note_type in NOTE_TYPES:
            group = sorted((n for n in notes.values() if n.type == note_type), key=lambda n: n.name)
            if group:
                out += ["", f"## {note_type.capitalize()}", ""]
                out += [f"- [[{n.name}]] - {n.description}" for n in group]
        return "\n".join(out) + "\n"

    def write_index(self) -> Path:
        atomic_write(self.index_path, self.render_index())
        return self.index_path

    def indexed_names(self) -> list[str]:
        if not self.index_path.exists():
            return []
        return extract_links(self.index_path.read_text(encoding="utf-8"))
