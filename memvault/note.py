from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Optional, Union

from .links import extract_links

FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n?", re.S)
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
NOTE_TYPES = ("fact", "howto", "decision", "reference", "preference")

Value = Union[str, list]


class NoteError(ValueError):
    pass


@dataclass
class Note:
    name: str
    description: str
    type: str = "fact"
    tags: list = field(default_factory=list)
    updated: Optional[date] = None
    body: str = ""
    path: Optional[Path] = None

    def __post_init__(self) -> None:
        if not NAME_RE.match(self.name):
            raise NoteError(f"bad note name {self.name!r}: use lowercase letters, digits and dashes")
        if not self.description.strip():
            raise NoteError(f"note {self.name!r} needs a one-line description")
        if self.type not in NOTE_TYPES:
            raise NoteError(f"note {self.name!r} has unknown type {self.type!r}")

    @property
    def links(self) -> list[str]:
        return extract_links(self.body)

    @property
    def title(self) -> str:
        return self.name.replace("-", " ")


def _parse_value(raw: str) -> Value:
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        return [_parse_value(item) for item in raw[1:-1].split(",") if item.strip()]
    if raw.startswith('"'):
        return json.loads(raw)
    if raw.startswith("'") and raw.endswith("'"):
        return raw[1:-1]
    return raw


def _render_value(value: Value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(_render_value(v) for v in value) + "]"
    text = str(value)
    if not text or text[0] in "\"'[" or ":" in text or "#" in text or text != text.strip():
        return json.dumps(text, ensure_ascii=False)
    return text


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Split a markdown file into (fields, body). Supports flat `key: value` and `[a, b]` lists."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise NoteError("missing frontmatter block (--- ... ---) at top of file")
    fields: dict = {}
    for lineno, line in enumerate(match.group(1).splitlines(), start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, raw = line.partition(":")
        if not sep or not key.strip():
            raise NoteError(f"line {lineno}: expected `key: value`, got {line!r}")
        fields[key.strip()] = _parse_value(raw)
    return fields, text[match.end():]


def parse_note(text: str, path: Optional[Path] = None) -> Note:
    fields, body = parse_frontmatter(text)
    for required in ("name", "description"):
        if required not in fields:
            raise NoteError(f"frontmatter is missing `{required}`")
    updated = fields.get("updated")
    try:
        updated_date = date.fromisoformat(updated) if updated else None
    except ValueError:
        raise NoteError(f"`updated` must be YYYY-MM-DD, got {updated!r}") from None
    tags = fields.get("tags", [])
    return Note(
        name=fields["name"],
        description=fields["description"],
        type=fields.get("type", "fact"),
        tags=tags if isinstance(tags, list) else [tags],
        updated=updated_date,
        body=body.strip("\n"),
        path=path,
    )


def render_note(note: Note) -> str:
    fields: dict = {"name": note.name, "description": note.description, "type": note.type}
    if note.tags:
        fields["tags"] = list(note.tags)
    if note.updated:
        fields["updated"] = note.updated.isoformat()
    head = "\n".join(f"{k}: {_render_value(v)}" for k, v in fields.items())
    body = note.body.rstrip("\n")
    return f"---\n{head}\n---\n\n{body}\n" if body else f"---\n{head}\n---\n"
